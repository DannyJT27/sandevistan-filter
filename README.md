# Sandevistan Camera Filter from Cyberpunk: Edgerunners
Real-time toggleable video feed filter inspired by David Martinez's Sandevistan effect in Cyberpunk: Edgerunners Season 1. When enabled, it generates colourful after-images behind the detected person to mimic the way the Sandevistan is animated.

An example of this effect can be seen in this [official clip from Episode 2](https://www.youtube.com/watch?v=PzkEqhVByw4&t=41s) (0:41).

'Cyberpunk: Edgerunners' is an anime by Studio Trigger and CD Projekt Red, being based on the game 'Cyberpunk 2077'. This is a fan project that is not affiliated with or endorsed by CD Projekt Red, Studio Trigger or Netflix. No assets from the anime or game are included in this repository. All related names and trademarks belong to their owners.

## Setup

*Please note that this project is **designed for Windows** and will potentially require some adjustments for support with other operating systems.*

To setup this project and use it yourself:

1. Install [OBS Studio](https://obsproject.com). The project is rendered in **OBS Virtual Camera**.
2. Install [uv](https://docs.astral.sh/uv/).
3. Within the project folder, run:

        uv run main.py

4. Once running, swap to **OBS Virtual Camera** and hold the default keybind **Right Shift** to enable the effect.

Required packages are automatically installed on the first run. The pose detection model is also fetched on the first run. An internet connection will be required only on the first run in order to download these dependencies.

You can make adjustments to the configuration within each respective .py file:
- body.py: Settings for body detection. Adjust if the process is lagging or your body is not being detected properly (although this may be a lighting/camera issue instead).
- filters.py: Settings for the effect being displayed. Adjust to customise the appearance. If the process is lagging, you can also lower the sampling rate of the afterimages by increasing 'SAMPLE_EVERY'. Changes made to this file will update instantly whilst running through use of 'reloader.py'
- keypress.py: Settings for the toggle key. Adjust if you wish to change the keybind or remove it entirely (effect stays on without a keypress).

## Packages

[MediaPipe](https://github.com/google-ai-edge/mediapipe) - Body detection

[OpenCV](https://github.com/opencv/opencv-python) - Video capture and image processing

[NumPy](https://numpy.org) - Modifying frame data

[pyvirtualcam](https://github.com/letmaik/pyvirtualcam) - Connection to the virtual camera and writing to its output

[pynput](https://github.com/moses-palmer/pynput) - Keybind listener