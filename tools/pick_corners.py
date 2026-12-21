"""Click the 4 corners of a cube face on an image, save them, call sample_cells().

    python tools/pick_corners.py                                    # default image
    python tools/pick_corners.py data/snapshot_b128_led_white.png

Click order (clockwise, as seen in the image):
    0 top-left -> 1 top-right -> 2 bottom-right -> 3 bottom-left

Keys:
    left click        add a corner (at most 4)
    right click / u   remove the last corner
    r                 start over
    Enter / Space     confirm: print table, save to data/corners.csv,
                      call sample_cells()
    q / Esc           quit (closing the window with X also works)

This file is boilerplate only: window, mouse, drawing, saving, printing.
Homography + the 9 cell centers live in src/sample_cells.py - written by hand.
"""

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

# Paths are computed from this file's location, NOT from the current working
# directory, so running from rubik/ or from rubik/tools/ hits the same files.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from sample_cells import sample_cells  # noqa: E402  (must come after sys.path)

DEFAULT_IMAGE = ROOT / "data" / "snapshot_b128_led_white.png"
CORNERS_CSV = ROOT / "data" / "corners.csv"

WINDOW = "pick corners"
CORNER_NAMES = ["top-left", "top-right", "bottom-right", "bottom-left"]

KEY_ENTER = (13, 10)
KEY_SPACE = 32
KEY_ESC = 27

FONT = cv2.FONT_HERSHEY_SIMPLEX
COLOR_POINT = (0, 0, 255)       # red  (BGR)
COLOR_LINE = (255, 0, 255)      # magenta - matches no sticker color on the cube
COLOR_CROSS = (255, 255, 0)     # cyan

MAG_RADIUS = 10                 # magnifier: 21x21 source pixels around the cursor
MAG_ZOOM = 8                    # each source pixel becomes 8x8 -> 168 px magnifier


# ---------------------------------------------------------------
# Mouse-click state
# ---------------------------------------------------------------

class CornerPicker:
    """Holds the clicked corners. The window shows the source image 1:1,
    so window coordinates ARE source image coordinates."""

    def __init__(self):
        self.corners = []        # [(x, y), ...] float, at most 4
        self.hover = None        # mouse position in the window, for the crosshair

    def on_mouse(self, event, x, y, flags, param):
        # OpenCV calls this on every mouse event in the window.
        # x, y are integer pixel coordinates; OpenCV puts the center of
        # pixel (i, j) at (i, j), so a click lands on a pixel center.
        if event == cv2.EVENT_MOUSEMOVE:
            self.hover = (x, y)
        elif event == cv2.EVENT_LBUTTONDOWN and len(self.corners) < 4:
            self.corners.append((float(x), float(y)))
        elif event == cv2.EVENT_RBUTTONDOWN and self.corners:
            self.corners.pop()


# ---------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------

def put_label(img, text, org, scale=0.5):
    """White text on a dark filled rectangle: readable on any background.

    (Not the 'thick black text, then thin white text on top' trick - on
    OpenCV 5 the two strokes have different glyph widths, so they drift
    apart and produce ghost letters.)
    """
    (tw, th), base = cv2.getTextSize(text, FONT, scale, 1)
    x, y = org
    cv2.rectangle(img, (x - 3, y - th - 3), (x + tw + 3, y + base + 1),
                  (0, 0, 0), -1)
    cv2.putText(img, text, org, FONT, scale, (255, 255, 255), 1, cv2.LINE_AA)


def draw_magnifier(vis, img_pad, picker):
    """Magnifier: (2R+1)x(2R+1) SOURCE pixels around the cursor, enlarged
    MAG_ZOOM times. The center square = the pixel that a click would pick."""
    if picker.hover is None:
        return
    size = (2 * MAG_RADIUS + 1) * MAG_ZOOM
    h, w = vis.shape[:2]
    if size + 20 > min(h, w):
        return                                   # image too small, skip it

    ix, iy = picker.hover
    # img_pad has a MAG_RADIUS-pixel border on every side, so source pixel
    # (ix, iy) sits at (ix + R, iy + R) in img_pad -> the slice starts at ix.
    patch = img_pad[iy:iy + 2 * MAG_RADIUS + 1, ix:ix + 2 * MAG_RADIUS + 1]
    if patch.shape[:2] != (2 * MAG_RADIUS + 1, 2 * MAG_RADIUS + 1):
        return                                   # cursor is outside the image
    zoom = cv2.resize(patch, None, fx=MAG_ZOOM, fy=MAG_ZOOM,
                      interpolation=cv2.INTER_NEAREST)
    c0 = MAG_RADIUS * MAG_ZOOM
    cv2.rectangle(zoom, (c0, c0), (c0 + MAG_ZOOM - 1, c0 + MAG_ZOOM - 1),
                  COLOR_CROSS, 1)

    # Place it in the half of the image WITHOUT the cursor, so the magnifier
    # never covers the spot being clicked.
    top = 40                                     # below the instruction line
    left = 10 if picker.hover[0] > w // 2 else w - size - 10
    vis[top:top + size, left:left + size] = zoom
    cv2.rectangle(vis, (left - 1, top - 1), (left + size, top + size),
                  (255, 255, 255), 1)
    put_label(vis, f"({ix}, {iy})", (left, top + size + 16))


def render(img, img_pad, picker):
    """Build the frame to display. Draws on a COPY, never on the source image."""
    vis = img.copy()
    h, w = vis.shape[:2]

    if picker.hover is not None:
        hx, hy = picker.hover
        cv2.line(vis, (hx, 0), (hx, h - 1), COLOR_CROSS, 1)
        cv2.line(vis, (0, hy), (w - 1, hy), COLOR_CROSS, 1)

    pts = [(int(round(x)), int(round(y))) for x, y in picker.corners]

    if len(pts) >= 2:
        poly = np.array(pts, dtype=np.int32).reshape(-1, 1, 2)
        cv2.polylines(vis, [poly], isClosed=(len(pts) == 4),
                      color=COLOR_LINE, thickness=1, lineType=cv2.LINE_AA)

    for i, (px, py) in enumerate(pts):
        cv2.circle(vis, (px, py), 3, COLOR_POINT, -1, cv2.LINE_AA)
        put_label(vis, str(i), (px + 6, py - 6))

    n = len(picker.corners)
    if n < 4:
        msg = f"click corner {n}: {CORNER_NAMES[n]}   (u: undo, r: reset)"
    else:
        msg = "Enter: confirm   u: undo corner 3   r: reset"
    put_label(vis, msg, (10, 25))

    draw_magnifier(vis, img_pad, picker)
    return vis


# ---------------------------------------------------------------
# Printing, saving, reporting
# ---------------------------------------------------------------

def project_relative(path):
    """Path relative to the project root, with '/' separators, so the CSV is
    identical on every machine. Files outside the project keep their
    absolute path."""
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(Path(path).resolve())


def print_corners(corners):
    print("\n  #  corner             x        y   (source image coordinates)")
    for i, ((x, y), name) in enumerate(zip(corners, CORNER_NAMES)):
        print(f"  {i}  {name:<12}  {x:7.1f}  {y:7.1f}")


def append_corners(csv_path, image_path, corners):
    """Append ONE row to the CSV. Never overwrites existing rows.

    Saving the corners lets sample_cells() be re-run later on the exact same
    image without clicking again - it makes the measurement repeatable.
    """
    image_rel = project_relative(image_path)

    new_file = not csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["image", "x0", "y0", "x1", "y1",
                             "x2", "y2", "x3", "y3", "clicked_at"])
        flat = [f"{v:.2f}" for xy in corners for v in xy]
        writer.writerow([image_rel, *flat,
                         datetime.now().isoformat(timespec="seconds")])
    print(f"  -> appended to {project_relative(csv_path)}")


def report(result):
    """Print the sample_cells() result as a BGR + HSV table for the 9 cells.

    Default contract: a (9, 3) BGR array, order 0-8 left->right, top->bottom.
    If you change the contract, this function just prints the raw result.
    """
    arr = np.asarray(result, dtype=np.float64)
    if arr.shape != (9, 3):
        print(f"\n  sample_cells returned shape {arr.shape}, not (9, 3):")
        print(result)
        return

    # cvtColor on uint8 -> H 0-179, S/V 0-255 (same scale as config.py).
    # Passing float would give H 0-360, S/V 0-1 - the trap recorded in NOTES.
    bgr_u8 = np.clip(np.rint(arr), 0, 255).astype(np.uint8).reshape(1, 9, 3)
    hsv = cv2.cvtColor(bgr_u8, cv2.COLOR_BGR2HSV).reshape(9, 3)

    print("\n  cell    B    G    R  |   H    S    V   (H 0-179)")
    for i in range(9):
        b, g, r = bgr_u8[0, i]
        hh, ss, vv = hsv[i]
        print(f"  {i:>4}  {b:3d}  {g:3d}  {r:3d}  | {hh:3d}  {ss:3d}  {vv:3d}")


# ---------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------

def resolve_image(arg):
    """Look the image up relative to cwd first, then the project root."""
    p = Path(arg)
    return p if p.exists() else ROOT / arg


def main():
    ap = argparse.ArgumentParser(description="Click the 4 corners of a Rubik's cube face.")
    ap.add_argument("image", nargs="?", default=str(DEFAULT_IMAGE))
    args = ap.parse_args()

    image_path = resolve_image(args.image)
    img = cv2.imread(str(image_path))
    if img is None:
        # imread does NOT raise on a bad path - it returns None.
        sys.exit(f"Could not read image: {image_path}")

    # Black border around the image for the magnifier: with the cursor at the
    # very edge the 21x21 slice is still complete.
    img_pad = cv2.copyMakeBorder(img, MAG_RADIUS, MAG_RADIUS,
                                 MAG_RADIUS, MAG_RADIUS,
                                 cv2.BORDER_CONSTANT, value=(0, 0, 0))

    print(f"Image: {image_path.name}  {img.shape[1]}x{img.shape[0]}")
    print("Click in this order: " + " -> ".join(
        f"{i} {n}" for i, n in enumerate(CORNER_NAMES)))

    picker = CornerPicker()
    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(WINDOW, picker.on_mouse)

    try:
        while True:
            cv2.imshow(WINDOW, render(img, img_pad, picker))
            key = cv2.waitKey(20) & 0xFF   # no key: -1 & 0xFF = 255

            # Closing the window with X: waitKey never notices,
            # so without this check the loop would run forever.
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break

            if key in (ord("q"), KEY_ESC):
                break
            elif key == ord("u") and picker.corners:
                picker.corners.pop()
            elif key == ord("r"):
                picker.corners.clear()
            elif key in (*KEY_ENTER, KEY_SPACE):
                if len(picker.corners) != 4:
                    print(f"  Only {len(picker.corners)}/4 corners so far.")
                    continue

                # float32 (4, 2): the form cv2.getPerspectiveTransform needs.
                corners = np.array(picker.corners, dtype=np.float32)
                print_corners(corners)
                append_corners(CORNERS_CSV, image_path, corners)

                try:
                    # Pass a COPY: if sample_cells draws on the image for
                    # debugging, the next measurement is not contaminated
                    # by the drawn strokes.
                    result = sample_cells(img.copy(), corners)
                except NotImplementedError:
                    print("  sample_cells() not written yet - see src/sample_cells.py")
                else:
                    report(result)

                picker.corners.clear()      # ready for the next round
    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
