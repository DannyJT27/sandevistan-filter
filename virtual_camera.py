"""Creates/opens the virtual camera that other programs can select."""

import os
import subprocess
import sys

import pyvirtualcam

LINUX_DEVICE_NUMBER = 10
LINUX_DEVICE_NAME = "Filtered Camera"


def _ensure_linux_device() -> str:
    path = f"/dev/video{LINUX_DEVICE_NUMBER}"
    if not os.path.exists(path):
        print(f"Creating '{LINUX_DEVICE_NAME}' at {path} (sudo may ask for your password)")
        subprocess.run(
            [
                "sudo", "modprobe", "v4l2loopback",
                "devices=1",
                f"video_nr={LINUX_DEVICE_NUMBER}",
                f"card_label={LINUX_DEVICE_NAME}",
                "exclusive_caps=1",
            ],
            check=True,
        )
    if not os.path.exists(path):
        raise RuntimeError(
            f"{path} was not created. If v4l2loopback was already loaded, run "
            "'sudo modprobe -r v4l2loopback' and try again."
        )
    return path


def open_virtual_camera(width: int, height: int, fps: float) -> pyvirtualcam.Camera:
    device = _ensure_linux_device() if sys.platform.startswith("linux") else None
    return pyvirtualcam.Camera(
        width=width,
        height=height,
        fps=fps,
        fmt=pyvirtualcam.PixelFormat.BGR,
        device=device,
    )
