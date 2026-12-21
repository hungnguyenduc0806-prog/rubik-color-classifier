"""Check whether the camera can lock exposure and white balance.

Run all backends:   python tools/check_camera.py
Run just one:       python tools/check_camera.py DSHOW
"""

import sys

import cv2
import numpy as np

CAM_INDEX = 0
WARMUP = 8
SAMPLE = 15

TARGET_BRIGHTNESS = 110.0   # a "just right" brightness for measuring color
MIN_USABLE = 25.0           # below this, color measurement is meaningless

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
    """Center region of the frame. The bright object goes in a CORNER,
    outside this region."""
    h, w = frame.shape[:2]
    rh, rw = int(h * fraction), int(w * fraction)
    r0, c0 = (h - rh) // 2, (w - rw) // 2
    return frame[r0:r0 + rh, c0:c0 + rw]


def sample_roi(cap, warmup=WARMUP, sample=SAMPLE):
    """Return (mean_B, mean_G, mean_R) of the center region, or None on failure."""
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
    print("  opening camera... (Ctrl+C if it takes over 30 seconds)", flush=True)

    cap = cv2.VideoCapture(CAM_INDEX, flag)
    if not cap.isOpened():
        print("  could not open the camera with this backend")
        return
    print("  opened", flush=True)

    try:
        ret, frame = cap.read()
        if not ret:
            print("  opened, but could not read a frame")
            return
        print(f"  resolution: {frame.shape[1]}x{frame.shape[0]}")

        # --- 0. baseline: leave everything on auto ---
        auto_bgr = sample_roi(cap, warmup=15, sample=10)
        auto_b = brightness(auto_bgr) if auto_bgr is not None else -1.0
        print(f"\n  [0] Brightness while STILL on auto: {auto_b:.1f}  (baseline)", flush=True)

        # --- 1. turn off auto exposure ---
        print("\n  [1] Turn off auto exposure", flush=True)
        for val in AUTO_EXPOSURE_OFF:
            accepted = cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, val)
            readback = cap.get(cv2.CAP_PROP_AUTO_EXPOSURE)
            print(f"      set({val:>5}) -> returned {accepted},  reads back {readback}")
            if accepted:
                break

        # --- 2. sweep the exposure range, find a usable level ---
        print("\n  [2] Sweep exposure range", flush=True)
        scan = []
        for exp in EXPOSURE_SCAN:
            cap.set(cv2.CAP_PROP_EXPOSURE, exp)
            bgr = sample_roi(cap, warmup=5, sample=6)
            if bgr is None:
                print("      lost connection to the camera")
                return
            b = brightness(bgr)
            scan.append((exp, b))
            print(f"      exposure {exp:>3} -> brightness {b:6.1f}")

        spread = max(b for _, b in scan) - min(b for _, b in scan)
        print(f"      spread: {spread:.1f}")
        if spread <= 5.0:
            print("      => exposure CANNOT be controlled")
            return
        print("      => exposure CAN be controlled")

        # pick the brightness closest to TARGET -> only then can color be measured
        best_exp, best_b = min(scan, key=lambda t: abs(t[1] - TARGET_BRIGHTNESS))
        cap.set(cv2.CAP_PROP_EXPOSURE, best_exp)
        print(f"      chose exposure {best_exp} (brightness {best_b:.1f}) for the next steps")

        if best_b < MIN_USABLE:
            print(f"\n  [2b] Still dark (<{MIN_USABLE}) -> trying to raise gain", flush=True)
            print(f"      current gain: {cap.get(cv2.CAP_PROP_GAIN)}")
            gain_scan = []
            for g in GAIN_SCAN:
                ok = cap.set(cv2.CAP_PROP_GAIN, g)
                bgr = sample_roi(cap, warmup=5, sample=6)
                if bgr is None:
                    break
                b = brightness(bgr)
                gain_scan.append((g, b))
                print(f"      gain {g:>4} (set {ok}) -> brightness {b:6.1f}")

            if gain_scan:
                best_g, best_b = max(gain_scan, key=lambda t: t[1])
                cap.set(cv2.CAP_PROP_GAIN, best_g)
                print(f"      best: gain {best_g} -> {best_b:.1f}")

        if best_b < MIN_USABLE:
            print(f"\n  [2c] Still dark -> trying CAP_PROP_BRIGHTNESS", flush=True)
            print(f"      current brightness: {cap.get(cv2.CAP_PROP_BRIGHTNESS)}")
            br_scan = []
            for v in BRIGHTNESS_SCAN:
                ok = cap.set(cv2.CAP_PROP_BRIGHTNESS, v)
                bgr = sample_roi(cap, warmup=5, sample=6)
                if bgr is None:
                    break
                b = brightness(bgr)
                br_scan.append((v, b))
                print(f"      brightness {v:>4} (set {ok}) -> brightness {b:6.1f}")
            if br_scan:
                best_v, best_b = max(br_scan, key=lambda t: t[1])
                cap.set(cv2.CAP_PROP_BRIGHTNESS, best_v)
                print(f"      best: brightness {best_v} -> {best_b:.1f}")

        if best_b < MIN_USABLE:
            print(f"\n  Frame still too dark (<{MIN_USABLE}) after trying exposure, gain, brightness.")
            print(f"  For comparison: auto mode gives {auto_b:.1f}")
            if auto_b >= MIN_USABLE:
                print("  => Auto mode CAN get bright, manual mode CANNOT.")
                print("     The driver only allows partial locking. See the note at the end of the run.")
            else:
                print("  => Auto mode is dark too. The room lacks light or the camera is covered.")
            return

        # --- 3. turn off auto white balance ---
        print("\n  [3] Turn off auto white balance", flush=True)
        wb_accepted = cap.set(cv2.CAP_PROP_AUTO_WB, 0)
        print(f"      AUTO_WB  set -> {wb_accepted},  reads back {cap.get(cv2.CAP_PROP_AUTO_WB)}")
        t_accepted = cap.set(cv2.CAP_PROP_WB_TEMPERATURE, 4500)
        print(f"      WB_TEMP  set -> {t_accepted},  reads back {cap.get(cv2.CAP_PROP_WB_TEMPERATURE)}")

        if not wb_accepted:
            print("      => this backend CANNOT turn off white balance")

        # --- 4. measure brightness and color drift, on the CENTER region only ---
        print("\n  [4] Measure brightness/color drift (CENTER region of the frame only)", flush=True)
        print("      Point the camera at a fixed scene. Keep camera and scene still.")
        input("      Press Enter for measurement 1...")
        base = sample_roi(cap)
        print(f"      run 1:  B={base[0]:6.1f}  G={base[1]:6.1f}  R={base[2]:6.1f}"
              f"   (brightness {brightness(base):.1f})")

        if min(base) < 10.0:
            print("\n      One color channel is near 0 -> the ratio measurement is unreliable.")
            print("      Turn on more light and rerun this step.")
            return

        print("\n      Now bring a bright object (white paper, phone flashlight) into ONE CORNER,")
        print("      WITHOUT covering the center of the frame.")
        input("      Press Enter for measurement 2...")
        after = sample_roi(cap)
        print(f"      run 2:  B={after[0]:6.1f}  G={after[1]:6.1f}  R={after[2]:6.1f}"
              f"   (brightness {brightness(after):.1f})")

        # 4a. is exposure still automatic? the center scene did not change -> brightness must stay the same
        d_bright = abs(brightness(after) - brightness(base))
        pct = 100.0 * d_bright / max(brightness(base), 1e-6)
        print(f"\n      center brightness changed by {d_bright:.1f} ({pct:.1f}%)")
        if pct > 8.0:
            print("      => EXPOSURE IS STILL AUTOMATIC")
        else:
            print("      => exposure is locked")

        # 4b. is white balance still automatic? compare the RATIO between channels
        rb_before = base[2] / base[0]
        rb_after = after[2] / after[0]
        rel = abs(rb_after - rb_before) / rb_before
        print(f"      R/B ratio: {rb_before:.3f} -> {rb_after:.3f}  (off by {100 * rel:.1f}%)")
        if rel > 0.05:
            print("      => WHITE BALANCE IS STILL AUTOMATIC")
        else:
            print("      => white balance is locked")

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
            print("\n  -> skipping this backend", flush=True)
        except Exception as e:
            print(f"  error: {type(e).__name__}: {e}", flush=True)
