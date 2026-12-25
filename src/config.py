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

# MEASURED 2026-12-25 under the white LED (eval/results/wb_sweep_2026-12-25_22*.csv):
#   S of the white cell, 5 runs each, always coming up from 4500:
#   6400 -> median 21.9 (20.5-23.3)   6500 -> median 19.0 (17.5-19.0)
#   4500 (the old value) -> median 72
#   6500 is the ceiling of this camera: higher values are refused.
# The color depends on the PREVIOUS value: 6000 gives two different colors when
# reached from below or from above. 6500 can only be reached from below.
# Note: measured under ONE light only (white LED). Not valid for yellow light.
# Rules and full results: NOTES.md.
WB_TEMPERATURE = 6500

# MEASURED 2026-12-08 under the white LED, ceiling light off
# (snapshot_b*_led_white.png), at WB_TEMPERATURE = 4500:
#   BRIGHTNESS      128    144    160
#   mean S          161    143    139
#   pixels >= 250   0.32%  1.20%  4.62%
#   => 144 and 160 are rejected (clipped pixels >= 1%); 128 has the highest S.
# Replaces the 2026-12-06 scan (160/192/224/255, yellow light), which did not
# try 128.
# Note: measured under ONE light only, and not measured again at 6500.
# Criterion and full table: NOTES.md.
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
