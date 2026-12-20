"""Chup anh mau voi cau hinh da khoa, de kiem tra bang mat.

    python tools/snapshot.py                        # quet nhieu muc brightness
    python tools/snapshot.py 160                    # mot muc
    python tools/snapshot.py 160 warm_lamp_1        # mot muc + nhan dieu kien

Nhan dieu kien duoc gan vao ten file. KHONG bao gio ghi de: neu ten da ton tai,
file moi duoc them hau to _2, _3...  Mat mot anh da chup la mat du lieu.
"""

import os
import sys

import cv2
import numpy as np

OUT_DIR = "data"
BRIGHTNESS_LEVELS = [160, 192, 224, 255]


def open_locked(brightness):
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise RuntimeError("Khong mo duoc camera")
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
    cap.set(cv2.CAP_PROP_EXPOSURE, -1)
    cap.set(cv2.CAP_PROP_AUTO_WB, 0)
    cap.set(cv2.CAP_PROP_WB_TEMPERATURE, 4500)
    cap.set(cv2.CAP_PROP_BRIGHTNESS, brightness)
    return cap


def grab(cap, warmup=25):
    for _ in range(warmup):
        cap.read()
    ret, frame = cap.read()
    if not ret:
        raise RuntimeError("Khong doc duoc khung hinh")
    return frame


def unique_path(path):
    """Tra ve duong dan chua ton tai, them _2, _3... neu can."""
    if not os.path.exists(path):
        return path
    stem, ext = os.path.splitext(path)
    n = 2
    while os.path.exists(f"{stem}_{n}{ext}"):
        n += 1
    return f"{stem}_{n}{ext}"


def main():
    levels = [int(sys.argv[1])] if len(sys.argv) > 1 else BRIGHTNESS_LEVELS
    label = sys.argv[2] if len(sys.argv) > 2 else None

    for b in levels:
        cap = open_locked(b)
        try:
            frame = grab(cap)
        finally:
            cap.release()

        suffix = f"_{label}" if label else ""
        path = unique_path(f"{OUT_DIR}/snapshot_b{b}{suffix}.png")
        cv2.imwrite(path, frame)

        mean = frame.reshape(-1, 3).mean(axis=0)
        print(f"brightness {b:>3} -> {path}")
        print(f"    B={mean[0]:6.1f}  G={mean[1]:6.1f}  R={mean[2]:6.1f}"
              f"   sang {frame.mean():6.1f}")
        print(f"    min={frame.min():3d}  max={frame.max():3d}"
              f"  do lech chuan {frame.std():5.1f}")

    print("\nXong. Mo cac file trong data/ de xem.")


if __name__ == "__main__":
    main()
