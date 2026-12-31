# this arch is to allow the filter to update without needing to restart running the venv

import importlib
import os
import traceback
import filter

_last_mtime = os.stat(filter.__file__).st_mtime_ns
_failed = False

def apply_filter(frame):
    global _last_mtime, _failed
    try:
        mtime = os.stat(filter.__file__).st_mtime_ns
        if mtime != _last_mtime:
            _last_mtime = mtime
            _failed = False
            importlib.reload(filter)
            print("Reloaded filters.py")
    except Exception:
        traceback.print_exc()  # the previous version keeps running

    try:
        return filter.apply_filter(frame.copy())
    except Exception:
        if not _failed:  # print once per saved version, not once per frame
            traceback.print_exc()
            _failed = True
        return frame