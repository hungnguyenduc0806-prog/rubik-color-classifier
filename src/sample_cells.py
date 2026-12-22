"""Sample the colors of the 9 cells from the 4 corners of a cube face.

WRITTEN BY HAND (CLAUDE.md): homography, warp / inverse mapping, 9 cell centers.
tools/pick_corners.py only calls this function.

Book: Ch 24.4 (rectifying a document), Ch 9.2 (inverse mapping), Ch 8.3.
"""
from config import S
import cv2
import numpy as np

def sample_cells(img, corners):
    """
    In:
        img      BGR uint8 image (H, W, 3). It is a copy - draw on it freely.
        corners  np.float32 of shape (4, 2), (x, y) coordinates on the source
                 image, in order top-left, top-right, bottom-right, bottom-left.

    Out (the contract pick_corners.report() reads - may be changed):
        a (9, 3) array: one representative BGR color per cell,
        order 0-8 left->right, top->bottom (same as detect_face.py).
    """

    #Homography: map corners to a square of size S x S. Then warp the image.
    M = cv2.getPerspectiveTransform(corners, np.array([[0, 0], [S, 0], [S, S], [0, S]], np.float32))
    out = cv2.warpPerspective(img, M, (S, S))


    cell = S/3
    sample_cells = []
    for i in range(9):
        r, c = divmod(i, 3)
        y = cell*r + cell/2
        x = cell*c + cell/2
        frac = 0.4
        half = cell*frac/2
        sample_cells.append(np.median(out[int(y-half):int(y+half), int(x-half):int(x+half)], axis=(0, 1)))
    return np.array(sample_cells)
