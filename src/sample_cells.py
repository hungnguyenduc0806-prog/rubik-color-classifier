"""Sample the colors of the 9 cells from the 4 corners of a cube face.

WRITTEN BY HAND (CLAUDE.md): homography, warp / inverse mapping, 9 cell centers.
tools/pick_corners.py only calls this function.

Book: Ch 24.4 (rectifying a document), Ch 9.2 (inverse mapping), Ch 8.3.
"""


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
    raise NotImplementedError
