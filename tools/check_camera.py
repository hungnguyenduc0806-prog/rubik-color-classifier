"""Kiem tra camera co khoa duoc phoi sang va can bang trang khong.

Chay tat ca backend:   python tools/check_camera.py
Chay rieng mot cai:    python tools/check_camera.py DSHOW
"""

import sys

import cv2
import numpy as np

CAM_INDEX = 0
WARMUP = 8
SAMPLE = 15

TARGET_BRIGHTNESS = 110.0   # muc sang "vua" de do mau
MIN_USABLE = 25.0           # duoi muc nay thi phep do mau vo nghia

BACKENDS = [
    ("DSHOW", cv2.CAP_DSHOW),
    ("MSMF", cv2.CAP_MSMF),
    ("ANY", cv2.CAP_ANY),
]

AUTO_EXPOSURE_OFF = [0.25, 0.0, 1.0]
EXPOSURE_SCAN = [-1, -2, -3, -4, -5, -6, -7, -8]
GAIN_SCAN = [0, 16, 32, 64, 128, 200, 255]
BRIGHTNESS_SCAN = [64, 128, 192, 255]


def center_roi(frame, fraction=0.34):
    """Vung giua khung hinh. Vat sang se duoc dat o GOC, ngoai vung nay."""
    h, w = frame.shape[:2]
    rh, rw = int(h * fraction), int(w * fraction)
    r0, c0 = (h - rh) // 2, (w - rw) // 2
    return frame[r0:r0 + rh, c0:c0 + rw]


def sample_roi(cap, warmup=WARMUP, sample=SAMPLE):
    """Tra ve (mean_B, mean_G, mean_R) cua vung giua, hoac None neu loi."""
    for _ in range(warmup):
        cap.read()

    acc = np.zeros(3, dtype=np.float64)
    n = 0
    for _ in range(sample):
        ret, frame = cap.read()
        if ret:
            acc += center_roi(frame).reshape(-1, 3).mean(axis=0)
            n += 1
    return acc / n if n else None


def brightness(bgr):
    return float(np.mean(bgr))


def check_backend(name, flag):
    print(f"\n{'=' * 52}\nBACKEND: {name}\n{'=' * 52}", flush=True)
    print("  dang mo camera... (Ctrl+C neu qua 30 giay)", flush=True)

    cap = cv2.VideoCapture(CAM_INDEX, flag)
    if not cap.isOpened():
        print("  khong mo duoc camera voi backend nay")
        return
    print("  mo xong", flush=True)

    try:
        ret, frame = cap.read()
        if not ret:
            print("  mo duoc nhung khong doc duoc khung hinh")
            return
        print(f"  do phan giai: {frame.shape[1]}x{frame.shape[0]}")

        # --- 0. moc so sanh: de nguyen tu dong ---
        auto_bgr = sample_roi(cap, warmup=15, sample=10)
        auto_b = brightness(auto_bgr) if auto_bgr is not None else -1.0
        print(f"\n  [0] Do sang khi VAN CON tu dong: {auto_b:.1f}  (moc so sanh)", flush=True)

        # --- 1. tat tu dong phoi sang ---
        print("\n  [1] Tat tu dong phoi sang", flush=True)
        for val in AUTO_EXPOSURE_OFF:
            accepted = cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, val)
            readback = cap.get(cv2.CAP_PROP_AUTO_EXPOSURE)
            print(f"      set({val:>5}) -> tra ve {accepted},  doc lai {readback}")
            if accepted:
                break

        # --- 2. quet dai phoi sang, tim muc dung duoc ---
        print("\n  [2] Quet dai phoi sang", flush=True)
        scan = []
        for exp in EXPOSURE_SCAN:
            cap.set(cv2.CAP_PROP_EXPOSURE, exp)
            bgr = sample_roi(cap, warmup=5, sample=6)
            if bgr is None:
                print("      mat ket noi camera")
                return
            b = brightness(bgr)
            scan.append((exp, b))
            print(f"      exposure {exp:>3} -> do sang {b:6.1f}")

        spread = max(b for _, b in scan) - min(b for _, b in scan)
        print(f"      bien do: {spread:.1f}")
        if spread <= 5.0:
            print("      => KHONG dieu khien duoc phoi sang")
            return
        print("      => DIEU KHIEN DUOC phoi sang")

        # chon muc sang gan TARGET nhat -> moi do mau duoc
        best_exp, best_b = min(scan, key=lambda t: abs(t[1] - TARGET_BRIGHTNESS))
        cap.set(cv2.CAP_PROP_EXPOSURE, best_exp)
        print(f"      chon exposure {best_exp} (do sang {best_b:.1f}) cho cac buoc sau")

        if best_b < MIN_USABLE:
            print(f"\n  [2b] Van toi (<{MIN_USABLE}) -> thu nang gain", flush=True)
            print(f"      gain hien tai: {cap.get(cv2.CAP_PROP_GAIN)}")
            gain_scan = []
            for g in GAIN_SCAN:
                ok = cap.set(cv2.CAP_PROP_GAIN, g)
                bgr = sample_roi(cap, warmup=5, sample=6)
                if bgr is None:
                    break
                b = brightness(bgr)
                gain_scan.append((g, b))
                print(f"      gain {g:>4} (set {ok}) -> do sang {b:6.1f}")

            if gain_scan:
                best_g, best_b = max(gain_scan, key=lambda t: t[1])
                cap.set(cv2.CAP_PROP_GAIN, best_g)
                print(f"      tot nhat: gain {best_g} -> {best_b:.1f}")

        if best_b < MIN_USABLE:
            print(f"\n  [2c] Van toi -> thu CAP_PROP_BRIGHTNESS", flush=True)
            print(f"      brightness hien tai: {cap.get(cv2.CAP_PROP_BRIGHTNESS)}")
            br_scan = []
            for v in BRIGHTNESS_SCAN:
                ok = cap.set(cv2.CAP_PROP_BRIGHTNESS, v)
                bgr = sample_roi(cap, warmup=5, sample=6)
                if bgr is None:
                    break
                b = brightness(bgr)
                br_scan.append((v, b))
                print(f"      brightness {v:>4} (set {ok}) -> do sang {b:6.1f}")
            if br_scan:
                best_v, best_b = max(br_scan, key=lambda t: t[1])
                cap.set(cv2.CAP_PROP_BRIGHTNESS, best_v)
                print(f"      tot nhat: brightness {best_v} -> {best_b:.1f}")

        if best_b < MIN_USABLE:
            print(f"\n  Khung hinh van qua toi (<{MIN_USABLE}) sau khi thu exposure, gain, brightness.")
            print(f"  So sanh: che do tu dong cho {auto_b:.1f}")
            if auto_b >= MIN_USABLE:
                print("  => Tu dong SANG duoc, thu cong thi KHONG.")
                print("     Driver chi cho khoa mot phan. Xem ghi chu cuoi phan chay.")
            else:
                print("  => Ca che do tu dong cung toi. Phong thieu sang hoac camera bi che.")
            return

        # --- 3. tat tu dong can bang trang ---
        print("\n  [3] Tat tu dong can bang trang", flush=True)
        wb_accepted = cap.set(cv2.CAP_PROP_AUTO_WB, 0)
        print(f"      AUTO_WB  set -> {wb_accepted},  doc lai {cap.get(cv2.CAP_PROP_AUTO_WB)}")
        t_accepted = cap.set(cv2.CAP_PROP_WB_TEMPERATURE, 4500)
        print(f"      WB_TEMP  set -> {t_accepted},  doc lai {cap.get(cv2.CAP_PROP_WB_TEMPERATURE)}")

        if not wb_accepted:
            print("      => backend nay KHONG tat duoc can bang trang")

        # --- 4. do troi sang va troi mau, chi tren vung GIUA khung hinh ---
        print("\n  [4] Do troi sang/troi mau (chi do VUNG GIUA khung hinh)", flush=True)
        print("      Chia camera vao mot canh co dinh. Giu camera va canh dung yen.")
        input("      Nhan Enter de do lan 1...")
        base = sample_roi(cap)
        print(f"      lan 1:  B={base[0]:6.1f}  G={base[1]:6.1f}  R={base[2]:6.1f}"
              f"   (sang {brightness(base):.1f})")

        if min(base) < 10.0:
            print("\n      Mot kenh mau gan bang 0 -> phep do ty le khong tin duoc.")
            print("      Bat them den roi chay lai buoc nay.")
            return

        print("\n      Gio dua vat sang (to giay trang, den dien thoai) vao MOT GOC,")
        print("      KHONG che vung giua khung hinh.")
        input("      Nhan Enter de do lan 2...")
        after = sample_roi(cap)
        print(f"      lan 2:  B={after[0]:6.1f}  G={after[1]:6.1f}  R={after[2]:6.1f}"
              f"   (sang {brightness(after):.1f})")

        # 4a. phoi sang con tu dong khong: vung giua khong doi canh -> do sang phai giu nguyen
        d_bright = abs(brightness(after) - brightness(base))
        pct = 100.0 * d_bright / max(brightness(base), 1e-6)
        print(f"\n      do sang vung giua doi {d_bright:.1f} ({pct:.1f}%)")
        if pct > 8.0:
            print("      => PHOI SANG VAN TU DONG CHAY")
        else:
            print("      => phoi sang da khoa")

        # 4b. can bang trang con tu dong khong: so TY LE giua cac kenh
        rb_before = base[2] / base[0]
        rb_after = after[2] / after[0]
        rel = abs(rb_after - rb_before) / rb_before
        print(f"      ty le R/B: {rb_before:.3f} -> {rb_after:.3f}  (lech {100 * rel:.1f}%)")
        if rel > 0.05:
            print("      => CAN BANG TRANG VAN TU DONG CHAY")
        else:
            print("      => can bang trang da khoa")

    finally:
        cap.release()


if __name__ == "__main__":
    wanted = sys.argv[1].upper() if len(sys.argv) > 1 else None
    for name, flag in BACKENDS:
        if wanted and name != wanted:
            continue
        try:
            check_backend(name, flag)
        except KeyboardInterrupt:
            print("\n  -> bo qua backend nay", flush=True)
        except Exception as e:
            print(f"  loi: {type(e).__name__}: {e}", flush=True)
