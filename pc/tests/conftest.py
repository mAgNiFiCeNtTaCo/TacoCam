import gc
import os
import sys
import time
import tkinter as tk
from pathlib import Path

import pytest

PC = Path(__file__).resolve().parents[1]
for p in (str(PC), str(PC / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

# Engines started by tests get their own scanner-feed memory, never the running Taco Cam's.
os.environ["TACOCAM_FEED_NAME"] = f"TacoCamFeedTest{os.getpid()}"


def pump(root, seconds=0.0, until=None, step=0.02):
    """Run Tk's event loop for a while (or until `until()` is true). Returns the last `until()` value."""
    end = time.monotonic() + seconds
    while True:
        root.update()
        if until is not None and until():
            return True
        if time.monotonic() >= end:
            return bool(until()) if until is not None else True
        time.sleep(step)


class QuietObs:
    """Stands in for the OBS watcher in windows made by tests, so they never talk to the real OBS."""

    def __init__(self, *a, **kw):
        pass

    def start(self):
        return self

    def stop(self):
        pass

    def snapshot(self):
        return {"status": "connecting", "scene": None, "scenes": [], "streaming": None, "error": None}


@pytest.fixture(autouse=True)
def quiet_obs(monkeypatch, tmp_path):
    from tacocam import app, obssetup
    monkeypatch.setattr(app, "ObsFollower", QuietObs)
    # No test sees this PC's graphics card (tests that want NVIDIA set it) or writes the real %APPDATA%\obs-studio.
    monkeypatch.setattr(obssetup, "has_nvidia", lambda: False)
    monkeypatch.setattr(obssetup, "obs_dir", lambda: tmp_path / "no-real-obs")
    # Nor this PC's running adb programs (Iriun Webcam...): tests that want some set them.
    from tacocam import adb as adbmod
    monkeypatch.setattr(adbmod, "_running_adb_paths", lambda: [])


@pytest.fixture
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError as e:
        pytest.skip(f"no Tk display: {e}")
    root.withdraw()
    yield root
    try:
        root.destroy()
    except tk.TclError:
        pass
    del root
    gc.collect()      # free leftover Tk objects here, never inside an engine thread


@pytest.fixture
def stub_app(tk_root, tmp_path):
    from stub_engine import StubEngine
    from tacocam.app import App
    app = App(tk_root, StubEngine, settings_path=tmp_path / "settings.json")
    tk_root.withdraw()
    yield app
    if not app._closing:
        app.close()
