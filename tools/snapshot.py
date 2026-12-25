"""Capture sample images with the locked settings, for visual inspection.

    python tools/snapshot.py                        # sweep several brightness levels
    python tools/snapshot.py 160                    # one level
    python tools/snapshot.py 160 warm_lamp_1        # one level + condition label

The condition label is appended to the filename. NEVER overwrites: if the name
already exists, the new file gets a _2, _3... suffix. Losing a captured image
is losing data.
"""

import os
import sys
from pathlib import Path

import cv2
import numpy as np

# Paths come from this file's location, not the current directory: config.py is
# in src/, and cv2.imwrite returns False (no error) if the folder does not exist.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import config  # noqa: E402  (must come after sys.path)

OUT_DIR = ROOT / "data"
BRIGHTNESS_LEVELS = [160, 192, 224, 255]


def open_locked(brightness):
    cap = cv2.VideoCapture(config.CAM_INDEX, config.BACKEND)
    if not cap.isOpened():
        raise RuntimeError("Could not open the camera")
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, config.AUTO_EXPOSURE_MANUAL)
    cap.set(cv2.CAP_PROP_EXPOSURE, config.EXPOSURE)
    cap.set(cv2.CAP_PROP_AUTO_WB, config.AUTO_WB_OFF)
    cap.set(cv2.CAP_PROP_WB_TEMPERATURE, config.WB_TEMPERATURE)
    cap.set(cv2.CAP_PROP_BRIGHTNESS, brightness)
    return cap


def grab(cap, warmup=25):
    for _ in range(warmup):
        cap.read()
    ret, frame = cap.read()
    if not ret:
        raise RuntimeError("Could not read a frame")
    return frame


def unique_path(path):
    """Return a path that does not exist yet, adding _2, _3... if needed."""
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
        if not cv2.imwrite(path, frame):
            raise RuntimeError(f"Could not write {path}")

        mean = frame.reshape(-1, 3).mean(axis=0)
        print(f"brightness {b:>3} -> {path}")
        print(f"    B={mean[0]:6.1f}  G={mean[1]:6.1f}  R={mean[2]:6.1f}"
              f"   brightness {frame.mean():6.1f}")
        print(f"    min={frame.min():3d}  max={frame.max():3d}"
              f"  std dev {frame.std():5.1f}")

    print("\nDone. Open the files in data/ to inspect them.")


if __name__ == "__main__":
    main()
