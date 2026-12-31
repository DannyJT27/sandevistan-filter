# detects person in frame

import time
import urllib.request
import cv2
import mediapipe as mpipe
import numpy as np
from pathlib import Path
from mediapipe.tasks.python import BaseOptions, vision

MODEL = "heavy"  # "lite", "full" or "heavy": larger is more accurate but slower
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    f"pose_landmarker_{MODEL}/float16/latest/pose_landmarker_{MODEL}.task"
)
MODEL_PATH = Path(__file__).with_name(f"pose_landmarker_{MODEL}.task")

MAX_PEOPLE = 2
INPUT_WIDTH = 640  # frames are shrunk to this width before detection
SMOOTHING = 0.4  # 0 is off; higher is steadier but lags more


def _download_model():
    print("Downloading the pose model (first run only)...")
    partial = MODEL_PATH.with_suffix(".part")
    urllib.request.urlretrieve(MODEL_URL, partial)
    partial.replace(MODEL_PATH)


class BodyDetector:
    def __init__(self):
        if not MODEL_PATH.exists():
            _download_model()
        options = vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
            running_mode=vision.RunningMode.VIDEO,
            num_poses=MAX_PEOPLE,
            output_segmentation_masks=True,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._landmarker = vision.PoseLandmarker.create_from_options(options)
        self._last_ms = -1
        self._previous = None

    # return a float32 mask (0 to 1) of all people, at detection size
    def mask(self, frame: np.ndarray) -> np.ndarray:
        height, width = frame.shape[:2]
        scale = min(1.0, INPUT_WIDTH / width)
        small = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        image = mpipe.Image(image_format=mpipe.ImageFormat.SRGB, data=rgb)

        # VIDEO mode needs timestamps that always increase.
        self._last_ms = max(int(time.monotonic() * 1000), self._last_ms + 1)
        result = self._landmarker.detect_for_video(image, self._last_ms)

        combined = np.zeros(small.shape[:2], np.float32)
        for person in result.segmentation_masks or []:
            np.maximum(combined, np.squeeze(person.numpy_view()), out=combined)
        if self._previous is not None and self._previous.shape == combined.shape:
            combined = cv2.addWeighted(combined, 1 - SMOOTHING, self._previous, SMOOTHING, 0)
        self._previous = combined
        return combined