"""Sweep WB_TEMPERATURE under a fixed light, cube and camera.

Usage: python sweep_wb.py START STOP STEP
Uses the last row of data/corners.csv. Saves numbers only, no photos.
The CSV has one row per shot and cell; the first value is shot twice.
"""
import csv
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from capture import open_camera  # locks every setting from config.py
from sample_cells import sample_cells

WHITE = 6  # plain white cell of the wb_fixed2 setup, chosen before the sweep


def last_corners():
    with open(ROOT / "data" / "corners.csv", encoding="utf-8") as f:
        row = list(csv.reader(f))[-1]
    print("corners from:", row[0], row[9])
    return np.float32([float(v) for v in row[1:9]]).reshape(4, 2)


def grab_at(cap, t, warmup=75):
    ok = cap.set(cv2.CAP_PROP_WB_TEMPERATURE, t)
    for _ in range(warmup):      # drop frames taken with the old setting
        cap.read()
    ret, frame = cap.read()
    if not ret:
        raise RuntimeError("Could not read a frame")
    return ok, frame


def main():
    if len(sys.argv) != 4:
        sys.exit("Usage: python sweep_wb.py START STOP STEP")
    start, stop, step = (int(a) for a in sys.argv[1:4])
    temps = list(range(start, stop, step)) + [stop]
    temps.append(temps[0])       # repeat the first value to detect drift
    corners = last_corners()
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    out = ROOT / "eval" / "results" / f"wb_sweep_{stamp}.csv"

    rows = []
    cap = open_camera()
    try:
        for shot, t in enumerate(temps):
            ok, frame = grab_at(cap, t)
            cells = sample_cells(frame, corners)
            hi, lo = cells.max(axis=1), cells.min(axis=1)
            sat = 255 * (hi - lo) / np.maximum(hi, 1)
            bgr = cells.round().astype(np.uint8).reshape(1, 9, 3)
            hue = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)[0, :, 0]
            clipped = 100 * (frame.max(axis=2) >= 250).mean()
            for i in range(9):
                rows.append([shot, t, ok, round(clipped, 2), i, i == WHITE,
                             *cells[i], hue[i], round(sat[i], 1)])
            b, g, r = cells[WHITE]
            s = sat[WHITE]
            print(f"{t}  set={ok}  B={b:.0f} G={g:.0f} R={r:.0f}  "
                  f"S={s:.1f}  clipped={clipped:.2f}%")
    finally:
        cap.release()

    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["shot", "wb_temperature", "set_ok", "clipped_pct", "cell",
                    "is_white_ref", "B", "G", "R", "H", "S"])
        w.writerows(rows)
    print("saved", out)


if __name__ == "__main__":
    main()
