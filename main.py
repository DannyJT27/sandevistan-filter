"""Capture -> filter -> web preview + virtual camera."""

import argparse
import sys
import cv2
from reloader import apply_filter
from virtual_camera import open_virtual_camera

# some stuff to make OBS work
def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera", default="0", help="input camera index or video path (default: 0)")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)

    return p.parse_args()

def open_input(args) -> cv2.VideoCapture:
    source = int(args.camera) if args.camera.isdigit() else args.camera
    backend = cv2.CAP_DSHOW if sys.platform == "win32" and isinstance(source, int) else cv2.CAP_ANY
    cap = cv2.VideoCapture(source, backend)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    return cap

def main():
    args = parse_args()

    cap = open_input(args)
    ok, frame = cap.read()
    if not ok:
        sys.exit(f"Could not read from camera '{args.camera}'. Try --camera 1, and check "
                 "camera permissions and that no other program is holding it.")

    # The camera may not honour the requested size, so use what it actually sends.
    height, width = frame.shape[:2]
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not 1 <= fps <= 120:
        fps = 30

    try:
        vcam = open_virtual_camera(width, height, fps)
    except Exception as e:
        cap.release()
        sys.exit(f"Virtual camera unavailable: {e}")

    print(f"Virtual camera: {vcam.device}  (Ctrl+C to stop)")

    try:
        while ok:
            vcam.send(apply_filter(frame))
            ok, frame = cap.read()
        print("Input stopped sending frames.")
    except KeyboardInterrupt:
        pass
    finally:
        vcam.close()
        cap.release()


if __name__ == "__main__":
    main()