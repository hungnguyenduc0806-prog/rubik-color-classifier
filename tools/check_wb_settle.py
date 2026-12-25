"""Measure how long the camera color needs to settle after WB_TEMPERATURE changes.

Usage: python check_wb_settle.py WHITE_CELL      (cell index 0-8)

Holds 6000, jumps to 6500, returns to 6000, and logs all nine cells once per
second. Uses the last row of data/corners.csv. Saves numbers only, no photos.
Cube, camera and light must not move during the run (about 2.5 minutes).
"""
import csv
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from capture import open_camera  # locks every setting from config.py
from sample_cells import sample_cells

PHASES = [("A", 6000, 60), ("B", 6500, 20), ("C", 6000, 60)]  # name, WB, seconds
TAIL = 10          # seconds at the end of a phase that define its final level
BAND = 2.0         # settled = stays this close to the final level (choice: half
                   # of the measured repeatability of 4 units)
MAX_WHITE_S = 100  # sweeps 2026-12-24/25 at 6000: white S <= 64, colors >= 142


def last_corners():
    with open(ROOT / "data" / "corners.csv", encoding="utf-8") as f:
        row = list(csv.reader(f))[-1]
    print("corners from:", row[0], row[9])
    return np.float32([float(v) for v in row[1:9]]).reshape(4, 2)


def saturation(cells):
    hi, lo = cells.max(axis=-1), cells.min(axis=-1)
    return 255 * (hi - lo) / np.maximum(hi, 1)


def one_second(cap, corners):
    """Mean color of the nine cells over all frames read in one second."""
    end = time.monotonic() + 1.0
    shots = []
    while not shots or time.monotonic() < end:
        ret, frame = cap.read()
        if not ret:
            raise RuntimeError("Could not read a frame")
        shots.append(sample_cells(frame, corners))
    return np.mean(shots, axis=0), len(shots)


def settle_time(s):
    """First second after which S never leaves the band around its final level."""
    final = float(np.median(s[-TAIL:]))
    outside = np.flatnonzero(np.abs(np.array(s) - final) > BAND)
    return final, 0 if outside.size == 0 else int(outside[-1]) + 1


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in list("012345678"):
        sys.exit("Usage: python check_wb_settle.py WHITE_CELL   (0-8)")
    white = int(sys.argv[1])
    corners = last_corners()
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    out = ROOT / "eval" / "results" / f"wb_settle_{stamp}.csv"

    rows, curve = [], {name: [] for name, _, _ in PHASES}
    cap = open_camera()
    opened = time.monotonic()
    try:
        for name, wb, seconds in PHASES:
            ok = cap.set(cv2.CAP_PROP_WB_TEMPERATURE, wb)
            print(f"\nphase {name}: WB={wb} set={ok}, {seconds} s")
            for sec in range(seconds):
                cells, n = one_second(cap, corners)
                sat = saturation(cells)
                if not rows and sat[white] > MAX_WHITE_S:
                    sys.exit(f"Cell {white} has S={sat[white]:.0f}: not a white cell. "
                             f"S of all cells: {sat.round().astype(int).tolist()}")
                since_open = time.monotonic() - opened
                for i in range(9):
                    rows.append([name, wb, ok, sec, round(since_open, 1), n, i,
                                 i == white, *cells[i].round(2), round(sat[i], 2)])
                curve[name].append(sat[white])
                if sec < 5 or sec % 5 == 4:
                    b, g, r = cells[white]
                    print(f"  {sec + 1:3d} s  B={b:.1f} G={g:.1f} R={r:.1f}  "
                          f"S={sat[white]:.1f}  frames={n}")
    finally:
        cap.release()

    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["phase", "wb_temperature", "set_ok", "second", "since_open_s",
                    "frames", "cell", "is_white_ref", "B", "G", "R", "S"])
        w.writerows(rows)

    print("\nphase  first S  final S  settled after")
    final = {}
    for name, _, _ in PHASES:
        final[name], t = settle_time(curve[name])
        print(f"  {name}    {curve[name][0]:6.1f}   {final[name]:6.1f}   {t} s")
    print(f"final S at 6000, C - A = {final['C'] - final['A']:+.1f}")
    print("saved", out)


if __name__ == "__main__":
    main()
