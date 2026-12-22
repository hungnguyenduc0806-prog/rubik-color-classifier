"""All thresholds, constants and paths live here.

Every value records its ORIGIN: measured or guessed.
Do not delete these comments - they are what tells a number backed by
evidence apart from a number that merely sounds reasonable.
"""

import cv2

CAM_INDEX = 0

# MEASURED 2026-12-06 (tools/check_camera.py):
#   DSHOW : AUTO_WB set -> True,  reads back 0.0   <- can be turned off
#   MSMF  : AUTO_WB set -> False, reads back -1.0  <- CANNOT be turned off
#   ANY   : AUTO_WB set -> False, reads back -1.0  <- CANNOT be turned off
BACKEND = cv2.CAP_DSHOW

# MEASURED 2026-12-06: set(0.25) -> True. Brightness follows EXPOSURE
# => manual mode is in effect. Reads back -1.0 (driver does not allow reading),
#    so it CANNOT be verified with cap.get(), only with images.
AUTO_EXPOSURE_MANUAL = 0.25
AUTO_EXPOSURE_AUTO = 0.75      # to restore when needed

# MEASURED 2026-12-06: scanned -1 to -8.
#   -1,-2,-3 give the same result (~12.8) => saturated at the ceiling, capped by 30 fps
#   -4 and below get progressively darker
# Chose -1. Note: -1,-2,-3 are equivalent on this machine.
EXPOSURE = -1

# MEASURED 2026-12-06: set -> True, reads back 0.0 (DSHOW only)
AUTO_WB_OFF = 0

# !!! NOT VERIFIED !!!
# 4500 is a default taken from an example; no other value has been tried.
# Evidence says IT IS WRONG: the white cell in snapshot_b160.png measured
# S = 97, should be near 0. The image has a yellow/orange cast (incandescent light).
# TODO: scan WB_TEMPERATURE, pick the value that minimizes the white cell's S.
WB_TEMPERATURE = 4500

# MEASURED 2026-12-06: scanned 160/192/224/255 on snapshot_b*.png
#   mean S over 9 cells:  168 / 78 / 76 / 63
#   => the brighter, the more washed out. 160 keeps saturation best.
# Note: measured under ONE lighting condition only (yellow ceiling light, dark room).
#       Unknown whether this value holds under other conditions.
BRIGHTNESS = 128

# ---------------------------------------------------------------
# Performance
# ---------------------------------------------------------------

# MEASURED 2026-12-06: fps_loop steady at 30.0 => cap.read() blocks at 30 fps
TARGET_FPS = 30.0
BUDGET_MS = 1000.0 / TARGET_FPS     # 33.3 ms per frame

FPS_SMOOTH_N = 30

# ---------------------------------------------------------------
# Color
# ---------------------------------------------------------------

COLOR_LABELS = ["W", "Y", "R", "O", "G", "B"]

# MEASURED 2026-12-06 on snapshot_b160.png (Hue scale 0-179):
#   red    H = 1      orange H = 4      <- only 3 apart, TOO CLOSE
#   yellow H = 16-17  blue   H = 125-128
# => Hue alone CANNOT separate red from orange. Another dimension is needed.
#    For reference: V of red = 133, V of orange = 152 (19 apart).

# ---------------------------------------------------------------
# Cell sampling
# ---------------------------------------------------------------

# Side (px) of the canonical square a cube face is warped to; each cell is S/3.
# MEASURED 2026-12-22 on snapshot_b128_led_white.png (face ~113 px wide),
# sampling the central 40% of each cell, compared with S = 300:
#   S = 60 to 3000 -> colors differ by at most 1 level
#   S = 15 -> 12.5 levels, S = 9 -> 126 levels (too few pixels per cell)
# Note: measured on ONE image only.
S = 300
