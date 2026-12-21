import time
from collections import deque
import cv2
import config

WINDOW = "FPS Demo"
SMOOTH_N = config.FPS_SMOOTH_N
BUDGET_MS = config.BUDGET_MS
TARGET_FPS = config.TARGET_FPS

def open_camera():
    cap = cv2.VideoCapture(config.CAM_INDEX, config.BACKEND)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {config.CAM_INDEX}")

    settings = [
        ("AUTO_EXPOSURE",  cv2.CAP_PROP_AUTO_EXPOSURE,  config.AUTO_EXPOSURE_MANUAL),
        ("EXPOSURE",       cv2.CAP_PROP_EXPOSURE,       config.EXPOSURE),
        ("AUTO_WB",        cv2.CAP_PROP_AUTO_WB,        config.AUTO_WB_OFF),
        ("WB_TEMPERATURE", cv2.CAP_PROP_WB_TEMPERATURE, config.WB_TEMPERATURE),
        ("BRIGHTNESS",     cv2.CAP_PROP_BRIGHTNESS,     config.BRIGHTNESS),
    ]

    for name, prop, value in settings:
        if not cap.set(prop, value):
            print(f"  Warning: driver refused {name} = {value}")

    for _ in range(25):
        cap.read()

    return cap

def harmonic_fps(dts):
    total = sum(dts)
    if total <= 0.0:
        return 0.0
    return len(dts) / total

def main():
    cap = open_camera()
    if not cap.isOpened():
        raise RuntimeError("Could not open camera.")

    dts_proc = deque(maxlen=SMOOTH_N)  # processing time
    dts_loop = deque(maxlen=SMOOTH_N)  # time between loops
    t_prev = None

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            now = time.perf_counter()
            if t_prev is not None:
                dt_loop = now - t_prev
                dts_loop.append(dt_loop)
            t_prev = now

            t0 = time.perf_counter()
            # Image processing would go here, but we are not doing any in this demo.
            t1 = time.perf_counter()
            dt_proc = t1 - t0
            dts_proc.append(dt_proc)

            ms_proc = 1000.0 * sum(dts_proc) / len(dts_proc)
            pct = 100.0 * ms_proc / BUDGET_MS
            fps_loop = harmonic_fps(dts_loop)

            cv2.putText(
                frame,
                f"ms_proc: {ms_proc:.5f}, pct: {pct:.1f}%, FPS (loop): {fps_loop:.1f}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2,
            )

            cv2.imshow(WINDOW, frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()