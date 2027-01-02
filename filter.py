import cv2
import colorsys
import numpy as np
import math

from body import BodyDetector
from keypress import right_shift_held

# background colour grade
TINT_COLOR = (50, 170, 70)  # blue, green, red
TINT_STRENGTH = 1           # 0 is off, 1 is the full blend
SATURATION = 1              # 0 is black and white, 1 is the original colour
CONTRAST = 1.15             # below 1 is hazier, above 1 is punchier

# rainbow after images
RAINBOW_CYCLE = 30          # snapshots needed to go through the whole rainbow
HUE_START = 0               # degrees: 0 red, 120 green, 240 blue
HUE_RANGE = 360             # 360 is the full rainbow; less stays near HUE_START
RAINBOW_SATURATION = 0.5    # 0 is grey, 1 is vivid
RAINBOW_BRIGHTNESS = 1.3    # below 1 is dimmer, above 1 is brighter
COLOR_LIFT = 0.1            # 0 to 1; keeps colour visible on dark clothing
EDGE_TRIM = 2               # pixels shaved off each snapshot's outline
EDGE_WIDTH = 15             # width of the darkened rim, in pixels (odd number)
EDGE_DARKEN = 0.5           # 0 is off, 1 fades the rim to black

AFTERIMAGE_COUNT = 20      
FADE_COUNT = 5              # snapshots that fade out at the end; 0 turns fading off

SAMPLE_EVERY = 2            # take a snapshot every N frames, reduce if lagging

SLIDE_DIRECTION = 180      # degrees: 0 right, 90 up, 180 left, 270 down
SLIDE_SPEED = 30.0          # pixels per frame; 0 keeps afterimages still

class Trail:
    def __init__(self, shape):
        self.shape = shape
        self.pixels = np.zeros(shape, np.uint8)
        self.age = np.full(shape[:2], AFTERIMAGE_COUNT, np.uint8)  # all empty
        self.frames_seen = 0

    def slide(self):
        angle = math.radians(SLIDE_DIRECTION)
        n = self.frames_seen
        dx, dy = (
            round(n * v) - round((n - 1) * v)
            for v in (SLIDE_SPEED * math.cos(angle), -SLIDE_SPEED * math.sin(angle))
        )
        if dx == 0 and dy == 0:
            return
        shift = np.float32([[1, 0, dx], [0, 1, dy]])
        size = (self.shape[1], self.shape[0])
        self.pixels = cv2.warpAffine(self.pixels, shift, size, flags=cv2.INTER_NEAREST)
        self.age = cv2.warpAffine(self.age, shift, size, flags=cv2.INTER_NEAREST, borderValue=AFTERIMAGE_COUNT)

    def draw(self, canvas):
        remaining = AFTERIMAGE_COUNT - np.arange(256, dtype=np.float32) # check for opacity dec
        opacity = np.clip(remaining / (FADE_COUNT + 1), 0, 1).astype(np.float32)
        alpha = cv2.LUT(self.age, opacity)
        np.copyto(canvas, cv2.blendLinear(self.pixels, canvas, alpha, 1 - alpha))

    def update(self, frame, person):
        # person is a uint8 mask: 255 on people, 0 elsewhere.
        if self.frames_seen % SAMPLE_EVERY == 0:
            generation = self.frames_seen // SAMPLE_EVERY
            if EDGE_TRIM:
                size = 2 * EDGE_TRIM + 1
                person = cv2.erode(person, np.ones((size, size), np.uint8))
            snapshot = style_snapshot(frame, person, generation)
            cv2.add(self.age, 1, dst=self.age)  # stops at 255
            cv2.copyTo(snapshot, person, self.pixels)
            cv2.bitwise_and(self.age, cv2.bitwise_not(person), dst=self.age)
        self.frames_seen += 1

# rainbow colouring + some darkening of the outline
def style_snapshot(frame, person, generation):
    position = (generation % RAINBOW_CYCLE) / RAINBOW_CYCLE
    if HUE_RANGE < 360:
        position = 1 - abs(2 * position - 1)  # go there and back, with no jump
    hue = ((HUE_START + position * HUE_RANGE) / 360) % 1
    red, green, blue = colorsys.hsv_to_rgb(hue, RAINBOW_SATURATION, 1.0)

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    colored = cv2.merge([
        cv2.convertScaleAbs(
            gray,
            alpha=c * (1 - COLOR_LIFT) * RAINBOW_BRIGHTNESS,
            beta=c * COLOR_LIFT * 255 * RAINBOW_BRIGHTNESS,
        )
        for c in (blue, green, red)
    ])

    # Blurring the mask gives about 128 at the outline, rising to 255 inside.
    inside = cv2.subtract(cv2.blur(person, (EDGE_WIDTH, EDGE_WIDTH)), 128)
    shade = cv2.convertScaleAbs(inside, alpha=2 * EDGE_DARKEN, beta=255 * (1 - EDGE_DARKEN))
    return cv2.multiply(colored, cv2.merge([shade, shade, shade]), scale=1 / 255)

def _build_lut() -> np.ndarray:
    base = np.arange(256, dtype=np.float32)[:, None] / 255
    base = np.clip((base - 0.5) * CONTRAST + 0.5, 0, 1).repeat(3, axis=1)
    tint = np.array(TINT_COLOR, np.float32) / 255
    blended = (1 - 2 * tint) * base**2 + 2 * tint * base,
    result = base + (blended - base) * TINT_STRENGTH
    return np.clip(result * 255 + 0.5, 0, 255).astype(np.uint8).reshape(256, 1, 3)

_LUT = _build_lut()

def grade_background(frame: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    muted = cv2.addWeighted(frame, SATURATION, gray, 1 - SATURATION, 0)
    return cv2.LUT(muted, _LUT)

_detector = None
_trail = None

# take and return a BGR uint8 frame of shape (height, width, 3)
def apply_filter(frame: np.ndarray) -> np.ndarray:
    global _detector, _trail
    if _detector is None:
        _detector = BodyDetector()

    if not right_shift_held():
        _trail = None
        return frame

    if _trail is None or _trail.shape != frame.shape:
        _trail = Trail(frame.shape)

    mask = cv2.resize(_detector.mask(frame), (frame.shape[1], frame.shape[0]))
    alpha = np.clip((mask - 0.4) / 0.4, 0, 1)

    # layers from back to front: tinted background, afterimages, live people.
    scene = grade_background(frame)
    if SLIDE_SPEED > 0: 
        _trail.slide()
    _trail.draw(scene)
    output = cv2.blendLinear(frame, scene, alpha, 1 - alpha)

    _trail.update(frame, cv2.compare(alpha, 0.5, cv2.CMP_GT))
    return output