#keyboard listener for Right Shift

from pynput import keyboard

_held = False # global

TOGGLE_KEY = keyboard.Key.shift_r # change for different toggle
CONSTANT_TOGGLE = False # set to true if you want the effect constantly on

def _on_press(key):
    global _held
    if key == TOGGLE_KEY:
        _held = True

def _on_release(key):
    global _held
    if key == TOGGLE_KEY:
        _held = False

keyboard.Listener(on_press=_on_press, on_release=_on_release, daemon=True).start()

def right_shift_held() -> bool:
    return _held or CONSTANT_TOGGLE