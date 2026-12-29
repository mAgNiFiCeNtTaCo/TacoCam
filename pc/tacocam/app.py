"""Taco Cam PC window (tkinter). Talks to the Engine only through the API in CONTRACT section 6."""
import collections
import ctypes
import logging
import os
import subprocess
import sys
import time
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

import queue
import threading

from . import obssetup
from . import precheck
from . import presets as P
from . import shortcuts
from .clips import clips_folder
from . import settings as S
from .hotkeys import GlobalHotkeys
from .obsfollow import ObsFollower
from .link import APPLE_SERVICE_MISSING
from .ui_widgets import (ACCENT, BAD, BG, FG, GOOD, MUTED, PANEL, WARN, Choice, Combo, Control, Slider,
                         Switch, Tooltip, apply_theme)

ROOT_DIR = S.ROOT
PC_DIR = ROOT_DIR / "pc"
INSTALL_BAT = PC_DIR / "vcam" / "Install Taco Cam camera.bat"
FAKE_PHONE = PC_DIR / "tools" / "fake_phone.py"
LOG_PATH = ROOT_DIR / "taco-cam.log"

PREVIEW_MS = 50          # ~20 fps
STATUS_MS = 250
LOST_ALERT_S = 3.0       # picture missing this long while OBS is live = beep
SAVE_DELAY_MS = 600

OUTPUT_CHOICES = [
    ("1080x1920", "Portrait 1080x1920 (your Whatnot canvas)"),
    ("1920x1080", "Landscape 1920x1080"),
    ("1280x720", "Landscape 720p (1280x720)"),
    ("3840x2160", "4K landscape (3840x2160)"),
    ("2160x3840", "4K portrait (2160x3840)"),
]
FPS_CHOICES = [(24, "24"), (25, "25"), (30, "30"), (60, "60")]
ALL_RES = ["720p", "1080p", "4k"]
NO_PHONE_RANGES = {"min_zoom": 0.5, "max_zoom": 15.0, "iso": (32, 3072), "shutter": (0.00002, 0.5)}


# --------------------------------------------------------------------------- helpers

def acquire_single_instance(name="Local\\TacoCamPC"):
    """Named mutex: returns a handle (keep it alive), or None when another copy already runs."""
    if os.name != "nt":
        return True
    k = ctypes.windll.kernel32
    k.CreateMutexW.restype = ctypes.c_void_p
    k.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    handle = k.CreateMutexW(None, False, name)
    if k.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        return None
    return handle or True


def fmt_zoom(v):
    return f"{v:.1f}x" if v < 10 else f"{v:.0f}x"


def turn_image(img, turn):
    """A PIL image turned clockwise by 0 / 90 / 180 / 270 degrees."""
    from PIL import Image
    how = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}.get(turn)
    return img.transpose(how) if how is not None else img


def preview_to_output(nx, ny, turn):
    """A point (0..1) on the picture turned clockwise by `turn` -> the same point on the unturned output."""
    if turn == 90:
        return ny, 1 - nx
    if turn == 180:
        return 1 - nx, 1 - ny
    if turn == 270:
        return 1 - ny, nx
    return nx, ny


def fmt_shutter(s):
    if s >= 0.4:
        return f"{s:.1f} s"
    return f"1/{max(1, round(1 / s))}"


def describe_expiry(expires, now=None):
    """(text, color) for when the sideloaded iPhone app stops opening (STATE app_expires, ISO 8601)."""
    hours = precheck.hours_left(expires, now)
    if hours is None:
        return "", MUTED
    when = datetime.fromisoformat(expires.replace("Z", "+00:00"))
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    local = when.astimezone().strftime("%a %b %d, %I:%M %p").replace(" 0", " ")
    if hours <= 0:
        return "The iPhone app has expired: reinstall it with iloader (it won't open until you do)", BAD
    if hours <= 48:
        left = f"{max(1, round(hours))} h" if hours < 24 else "2 days"
        return f"iPhone app stops opening in {left} ({local}): reinstall it with iloader", (BAD if hours < 12 else WARN)
    return f"iPhone app good until {local}", MUTED


# Apple's "Apple Devices" app in the Microsoft Store: it brings the USB service Windows needs for an iPhone.
APPLE_DEVICES_STORE = "ms-windows-store://pdp/?productid=9NP83LWLPZ9K"


def setup_steps(st, settings):
    """The "Get started" steps: [(key, done, detail text, button text or None)]. Pure, for the window and tests."""
    st = st or {}
    pc = (settings or {}).get("pc") or {}
    android = pc.get("connect") == "android"
    vc_ok = st.get("vcam") == "running" and st.get("vcam_backend") == "unitycapture"
    if vc_ok:
        cam = ("camera", True, 'OBS can see the "Taco Cam" camera.', None)
    else:
        cam = ("camera", False, 'Lets OBS see Taco Cam as a camera. Windows asks for permission once; '
               'afterwards close Taco Cam and open it again.', "Install the camera")
    connected = st.get("link") == "connected"
    if connected:
        phone = ("phone", True, f"Connected to {st.get('device_name') or 'the phone'}.", None)
    elif android:
        steps = ("On the phone: Settings > About phone > tap \"Build number\" 7 times. Then Settings > System > "
                 "Developer options > switch on \"USB debugging\". Plug the phone into this PC and tap \"Allow\". "
                 "Taco Cam then installs its app on the phone and opens it.")
        now = describe_status(st)["conn"] if st.get("transport") == "android" else ""
        phone = ("phone", False, (now + "\n" if now else "") + steps, "Use an iPhone")
    elif st.get("link") == "error" and st.get("error") == APPLE_SERVICE_MISSING:
        phone = ("phone", False, "Windows needs Apple's free Apple Devices app to talk to an iPhone over USB. Click "
                 "Get Apple Devices and install it from the Microsoft Store; Taco Cam finds it by itself. "
                 "(Android phone? Phone tab > Connect by > Android.)", "Get Apple Devices")
    else:
        steps = ("Install Taco Cam on the iPhone from the App Store. Plug the iPhone into this PC, unlock it, tap "
                 "\"Trust\" if it asks, and open Taco Cam on the phone.")
        now = describe_status(st)["conn"] if st.get("transport") == "usb" else ""
        phone = ("phone", False, (now + "\n" if now else "") + steps, "Use an Android phone")
    if pc.get("obs_setup_done"):
        obs = ("obs", True, 'OBS opens on the "Taco Cam Whatnot" profile and scenes. Click again to redo it.',
               "Set up OBS again")
    else:
        obs = ("obs", False, "Makes a Whatnot-ready profile and scene in OBS with the Taco Cam camera already "
               "placed. Close OBS first.", "Set up OBS")
    return [cam, phone, obs]


def describe_status(st, vcam_name="Taco Cam", now=None):
    """Turns eng.get_status() into the texts for the status bar (pure function, tested)."""
    st = st or {}
    phone = st.get("phone") or {}
    link = st.get("link")
    transport = st.get("transport")
    wifi = transport == "wifi"
    way = "Wi-Fi" if wifi else "USB"
    name = st.get("device_name") or "iPhone"
    android = transport == "android"
    if android and not st.get("device_name"):
        name = "the Android phone"
    if link == "connected":
        conn, color = f"Connected to {name} by {way}", GOOD
    elif link == "no_app" and android:
        conn, color = f"Phone found: opening Taco Cam on {name} (unlock the phone)", WARN
    elif link == "no_app":
        conn, color = "iPhone found: open Taco Cam on the phone", WARN
    elif link == "connecting":
        conn, color = f"Connecting to {name}...", WARN
    elif link == "error":
        conn, color = "Problem: " + (st.get("error") or "can't reach the phone"), BAD
    elif android:
        conn, color = "Searching for the Android phone on USB...", MUTED
    else:
        conn, color = ("Searching for iPhone on Wi-Fi..." if wifi else "Searching for iPhone on USB..."), MUTED
    out = {"conn": conn, "conn_color": color}

    bat = phone.get("battery")
    out["battery_color"] = MUTED
    if isinstance(bat, (int, float)):
        out["battery"] = f"Phone battery {round(bat * 100)}%" + (" (charging)" if phone.get("charging") else "")
        if 0 < bat <= 0.30 and not phone.get("charging"):  # 0 = unknown
            if bat <= 0.15:
                out["battery"] += ": NOT charging, plug in the charger now!"
                out["battery_color"] = BAD
            else:
                out["battery"] += ": not charging, plug in the charger"
                out["battery_color"] = WARN
    else:
        out["battery"] = ""
    th = phone.get("thermal")
    if th in ("serious", "critical"):
        out["thermal"] = ("Phone is HOT: it lowers the frame rate. Let it cool down."
                          if th == "serious" else "Phone is VERY HOT: stop and let it cool down!")
        out["thermal_color"] = BAD if th == "critical" else WARN
    else:
        out["thermal"], out["thermal_color"] = "", MUTED
    problem, out["phone_problem_color"] = phone.get("error"), WARN
    paused = precheck.paused_reason(phone) if phone else None
    if paused:
        problem, out["phone_problem_color"] = precheck.interruption_text(paused), BAD
    out["phone_problem"] = problem or ""
    out["expiry"], out["expiry_color"] = describe_expiry(phone.get("app_expires"), now)

    if link == "connected":
        rtt = st.get("rtt_ms")
        stream = phone.get("stream") or {}
        sz = f"{stream.get('width')}x{stream.get('height')} {str(stream.get('codec', '')).upper()}  |  " \
            if stream.get("width") else ""
        out["stats"] = (f"{sz}In {st.get('fps_in', 0):.0f} fps  |  Out {st.get('fps_out', 0):.0f} fps  |  "
                        f"{st.get('bitrate_mbps', 0):.1f} Mbps  |  RTT {'-' if rtt is None else f'{rtt:.0f}'} ms  |  "
                        f"Dropped {st.get('dropped', 0)}")
    else:
        out["stats"] = ""

    vc = st.get("vcam")
    out["vcam_install"] = False
    if vc == "running":
        out["vcam"], out["vcam_color"] = f'Virtual camera "{vcam_name}" ready in OBS', GOOD
        if st.get("vcam_backend") == "obs":
            out["vcam"] = ('Using OBS Virtual Camera (do not also press "Start Virtual Camera" in OBS; '
                           'install the Taco Cam camera to avoid this)')
            out["vcam_color"] = WARN
    elif vc == "not_installed":
        out["vcam"], out["vcam_color"] = f'Virtual camera "{vcam_name}" is not installed', BAD
        out["vcam_install"] = True
    elif vc == "error":
        out["vcam"], out["vcam_color"] = "Virtual camera problem: " + (st.get("error") or "see the Log tab"), BAD
    else:
        out["vcam"], out["vcam_color"] = "Virtual camera starting...", MUTED
    return out


class TextField(Control):
    """Entry + Apply button; commits on Enter / Apply / leaving the box."""

    def __init__(self, parent, title, hint="", **kw):
        super().__init__(parent, title, hint, **kw)
        self.var = tk.StringVar()
        self.entry = ttk.Entry(self.body, textvariable=self.var, width=22)
        self.entry.pack(side="left")
        self.btn = ttk.Button(self.body, text="Apply", command=self.commit)
        self.btn.pack(side="left", padx=(6, 0))
        self.entry.bind("<Return>", lambda _e: self.commit())
        self.entry.bind("<FocusOut>", lambda _e: self.commit())
        self._committed = ""

    def commit(self):
        v = self.var.get().strip()
        if v != self._committed:
            self._committed = v
            self.user_changed(v)

    def value(self):
        return self.var.get().strip()

    def show(self, value):
        self._silent = True
        self.var.set(value or "")
        self._committed = (value or "").strip()
        self._silent = False

    def select(self, value):
        self.var.set(value)
        self.commit()

    def _apply_enabled(self):
        st = ["!disabled"] if self.enabled else ["disabled"]
        self.entry.state(st)
        self.btn.state(st)


# --------------------------------------------------------------------------- the window

class App:
    def __init__(self, root, engine_factory, settings_path=None, autostart=True,
                 install_bat=None, fake_phone=None):
        self.root = root
        self.settings_path = Path(settings_path) if settings_path else S.SETTINGS_PATH
        self.install_bat = Path(install_bat) if install_bat else INSTALL_BAT
        self.fake_phone = Path(fake_phone) if fake_phone else FAKE_PHONE
        self.logger = logging.getLogger("tacocam")
        self.log_lines = collections.deque(maxlen=300)
        self._log_shown = 0
        self.settings, note = S.load(self.settings_path)
        self.ctl = {}
        self.zoom_buttons = []
        self._zoom_lenses = None
        self._save_job = None
        self._closing = False
        self._photo = None
        self._img_box = None
        self._img_turn = 0
        self._focus_job = None
        self._status = {}
        self._test_proc = None
        self.preview_frames = 0
        self.last_status_text = {}
        self.hotkeys = None
        self.obs = None
        self._obs_scene_seen = None
        self.preset_buttons = []
        self._active_preset = None
        self._expiry_logged = None
        self._battery_logged = None
        self._was_charging = None
        self._clip_thread = None
        self._clip_results = queue.Queue()
        self._obs_live = None          # OBS streaming: True / False / None (unknown)
        self._lost_since = None        # picture missing while live, since (monotonic)
        self._lost_alerted = False
        self.check_win = None
        self.setup_win = None
        self._setup_shown = None
        self._nvidia = None            # an NVIDIA card for OBS's NVENC encoder (asked once)
        self._check_shown = None
        self._check_next = 0.0
        self._check_why = ""
        self.autostart_var = tk.BooleanVar(master=root, value=False)
        self.lock_focus = tk.BooleanVar(master=root, value=True)
        self.lock_exposure = tk.BooleanVar(master=root, value=False)
        self.lock_colors = tk.BooleanVar(master=root, value=True)

        self.root.title("Taco Cam")
        apply_theme(root)
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.engine = engine_factory(S.deep_update(S.default_settings(), self.settings), self.log)
        if note:
            self.log(note)
            self.set_hint(note)
        for path, ctl in self.ctl.items():
            v = S.get_path(self.settings, path)
            if v is not None:
                ctl.show(v)
        self.ctl["phone.exposure.iso"].show(100)          # starting points for manual exposure
        self.ctl["phone.exposure.shutter_s"].show(1 / 60)
        self.update_enabled()
        if autostart:
            self.start()
        if self.settings["pc"].get("welcome"):
            self.root.after(300, self.open_setup)

    # ---- lifecycle
    def start(self):
        self.engine.start()
        self._sync_background()
        self._preview_job = self.root.after(PREVIEW_MS, self._preview_tick)
        self._status_job = self.root.after(STATUS_MS, self._status_tick)

    def log(self, line):
        line = str(line)
        self.log_lines.append(line)
        try:
            self.logger.info(line)
        except Exception:
            pass

    def close(self):
        if self._closing:
            return
        self._closing = True
        for job in ("_preview_job", "_status_job", "_save_job", "_focus_job"):
            j = getattr(self, job, None)
            if j:
                try:
                    self.root.after_cancel(j)
                except tk.TclError:
                    pass
        self.flush_save()
        try:
            self.root.withdraw()
        except tk.TclError:
            pass
        self.stop_test_phone()
        for helper in (self.hotkeys, self.obs):
            if helper is not None:
                try:
                    helper.stop()
                except Exception:
                    self.logger.exception("stopping %s failed", helper)
        try:
            self.engine.stop()
        except Exception as e:  # keep closing no matter what
            self.logger.exception("engine.stop failed: %s", e)
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    # ---- building the window
    def _build(self):
        r = self.root
        r.minsize(1100, 700)
        w, h = min(1280, r.winfo_screenwidth() - 40), min(800, r.winfo_screenheight() - 80)
        r.geometry(f"{w}x{h}+{max(0, (r.winfo_screenwidth() - w) // 2)}+{max(0, (r.winfo_screenheight() - h) // 3)}")
        r.columnconfigure(0, weight=1)
        r.rowconfigure(0, weight=1)
        main = ttk.Frame(r, style="Dark.TFrame")
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        # left: preview + zoom bar
        left = ttk.Frame(main, style="Dark.TFrame")
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(left, bg="#000000", highlightthickness=0, width=560, height=520)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Button-1>", self._canvas_click)
        self.canvas.bind("<MouseWheel>", self._canvas_wheel)
        Tooltip(self.canvas, "Click the picture to focus there. Mouse wheel = zoom.", delay=900)
        self._placeholder = self.canvas.create_text(0, 0, text="Waiting for the iPhone...", fill=MUTED,
                                                    font=("Segoe UI", 14))
        self.canvas.bind("<Configure>", self._canvas_resized)
        self.hint_label = ttk.Label(left, text="", style="StatusMuted.TLabel")
        self.hint_label.grid(row=3, column=0, sticky="w", pady=(2, 0))
        self.preset_bar = ttk.Frame(left, style="Dark.TFrame")
        self.preset_bar.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        self.clip_btn = ttk.Button(self.preset_bar, text="Save clip", style="Accent.TButton", command=self.save_clip)
        self.clip_btn.pack(side="right")
        Tooltip(self.clip_btn, "Saves the last seconds of the camera as an MP4 in Videos\\Taco Cam clips "
                               "(Ctrl+Alt+0 from any program).")
        self.check_btn = ttk.Button(self.preset_bar, text="Pre-show check", command=lambda: self.open_check())
        self.check_btn.pack(side="right", padx=(0, 6))
        self.setup_btn = ttk.Button(self.preset_bar, text="Get started", command=lambda: self.open_setup())
        self.setup_btn.pack(side="right", padx=(0, 6))
        Tooltip(self.setup_btn, "The three setup steps: the Taco Cam camera for OBS, the phone, and OBS itself.")
        Tooltip(self.check_btn, "Checks everything before you go live: phone, charger, heat, app expiry, 1080p, "
                                "the OBS camera and the card scanner. Also runs by itself when OBS starts streaming.")

        zoombar = ttk.Frame(left, style="Dark.TFrame")
        zoombar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        zoombar.columnconfigure(1, weight=1)
        self.zoom_btn_frame = ttk.Frame(zoombar, style="Dark.TFrame")
        self.zoom_btn_frame.grid(row=0, column=0, sticky="w")
        zs = Slider(zoombar, "", 0.5, 15.0, fmt=fmt_zoom, step=0.1, log=True, label_width=0,
                    hint="Zoom. 0.5x is the ultra-wide lens (zoomed out).")
        zs.configure(style="Dark.TFrame")
        zs.grid(row=0, column=1, sticky="ew", padx=(12, 0))
        self._register("phone.zoom", zs)
        self._rebuild_zoom_buttons([0.5, 1.0, 3.0])

        # right: tabs
        right = ttk.Frame(main, style="Dark.TFrame")
        right.grid(row=0, column=1, sticky="ns", padx=(4, 8), pady=8)
        self.tabs = ttk.Notebook(right, width=520)
        self.tabs.pack(fill="both", expand=True)
        self._tab_camera()
        self._tab_image()
        self._tab_presets()
        self._tab_output()
        self._tab_phone()
        self._tab_extras()
        self._tab_log()

        # status bar
        bar = ttk.Frame(r, style="Dark.TFrame")
        bar.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))
        bar.columnconfigure(3, weight=1)
        self.conn_label = ttk.Label(bar, text="", style="Status.TLabel", font=("Segoe UI", 10, "bold"))
        self.conn_label.grid(row=0, column=0, sticky="w")
        self.battery_label = ttk.Label(bar, text="", style="StatusMuted.TLabel")
        self.battery_label.grid(row=0, column=1, sticky="w", padx=(18, 0))
        self.thermal_label = ttk.Label(bar, text="", style="Status.TLabel")
        self.thermal_label.grid(row=0, column=2, sticky="w", padx=(18, 0))
        self.stats_label = ttk.Label(bar, text="", style="StatusMuted.TLabel")
        self.stats_label.grid(row=1, column=0, columnspan=3, sticky="w")
        self.expiry_label = ttk.Label(bar, text="", style="Status.TLabel")
        self.expiry_label.grid(row=2, column=0, columnspan=3, sticky="w")
        self.problem_label = ttk.Label(bar, text="", style="Status.TLabel", font=("Segoe UI", 10, "bold"))
        self.problem_label.grid(row=3, column=0, columnspan=4, sticky="w")
        vc = ttk.Frame(bar, style="Dark.TFrame")
        vc.grid(row=0, column=3, rowspan=2, sticky="e")
        self.vcam_label = ttk.Label(vc, text="", style="Status.TLabel")
        self.vcam_label.pack(side="left")
        self.install_btn = ttk.Button(vc, text="Install virtual camera", style="Accent.TButton",
                                     command=self.install_vcam)
        self.install_btn.pack(side="left", padx=(8, 0))
        self.install_btn.pack_forget()
        Tooltip(self.install_btn, "Installs the \"Taco Cam\" camera so OBS can see it (asks for admin once).")

    def _page(self, title):
        f = ttk.Frame(self.tabs, padding=(12, 10))
        self.tabs.add(f, text=title)
        return f

    def _register(self, path, ctl):
        ctl.path = path
        ctl.on_change = self._user_changed
        self.ctl[path] = ctl
        return ctl

    def _add(self, page, path, ctl, pady=3):
        self._register(path, ctl)
        ctl.pack(fill="x", pady=pady)
        return ctl

    def _head(self, page, text):
        ttk.Label(page, text=text, style="Head.TLabel").pack(anchor="w", pady=(10, 2))

    def _tab_camera(self):
        p = self._page("Camera")
        self._add(p, "phone.camera", Choice(p, "Camera", [("back", "Back"), ("front", "Front")],
                  hint="Back camera has the 0.5x ultra-wide; front is the selfie camera."))
        self._add(p, "phone.resolution", Choice(p, "Resolution", [("720p", "720p"), ("1080p", "1080p"), ("4k", "4K")],
                  hint="Picture size from the phone. 1080p is plenty for a stream; 4K needs a strong PC and USB."))
        self._add(p, "phone.fps", Choice(p, "Frame rate (fps)", FPS_CHOICES,
                  hint="Frames per second from the phone. Only rates the camera supports at this resolution."))
        self._add(p, "phone.codec", Choice(p, "Video codec", [("h264", "H.264"), ("hevc", "HEVC (H.265)")],
                  hint="HEVC looks better at the same Mbps; H.264 is the safe choice."))
        self._add(p, "phone.bitrate_mbps", Slider(p, "Bitrate", 2, 80, step=1, fmt=lambda v: f"{v:g} Mbps",
                  hint="Higher = sharper picture but more data. 16 is good for 1080p over USB."))
        self._add(p, "phone.zoom_glide_s", Choice(p, "Zoom speed",
                  [(0, "Instant"), (0.5, "Smooth"), (1, "Slow"), (2, "Very slow")],
                  hint="How the zoom moves when you switch presets, click a zoom button or turn the wheel: "
                       "Smooth glides there in half a second instead of jumping."))
        ttk.Label(p, text="Resolution and fps choices follow what the selected camera can do.",
                  style="Muted.TLabel").pack(anchor="w", pady=(12, 0))

    def _tab_image(self):
        p = self._page("Image")
        self._head(p, "Focus")
        self._add(p, "phone.focus.mode", Choice(p, "Focus", [("auto", "Auto"), ("manual", "Manual")],
                  hint="Auto keeps things sharp. Tip: click the preview to focus on a spot."))
        self._add(p, "phone.focus.position", Slider(p, "Focus distance", 0, 1, step=0.01,
                  fmt=lambda v: f"{v:.2f}", hint="Manual focus: 0 = closest the lens can focus, 1 = far away."))
        self._head(p, "Exposure (brightness)")
        self._add(p, "phone.exposure.mode", Choice(p, "Exposure", [("auto", "Auto"), ("manual", "Manual")],
                  hint="Auto adjusts brightness for you. Manual lets you set ISO and shutter."))
        self._add(p, "phone.exposure.bias", Slider(p, "Brightness (EV)", -3, 3, step=0.1,
                  fmt=lambda v: f"{v:+.1f}", hint="Makes the auto picture brighter or darker."))
        self._add(p, "phone.anti_flicker", Choice(p, "Anti-flicker", [("off", "Off"), ("60hz", "60 Hz (US)"), ("50hz", "50 Hz")],
                  hint="Stops LED / fluorescent lights from banding or flickering: the shutter follows the "
                       "mains frequency (60 Hz in the US), brightness stays automatic."))
        self._add(p, "phone.exposure.iso", Slider(p, "ISO", 32, 3072, step=1, log=True, fmt=lambda v: f"{v:.0f}",
                  hint="Manual exposure: higher ISO = brighter but grainier."))
        self._add(p, "phone.exposure.shutter_s", Slider(p, "Shutter", 0.00002, 0.5, log=True, fmt=fmt_shutter,
                  hint="Manual exposure: slower shutter = brighter but blurrier. 1/60 is normal at 30 fps."))
        self._head(p, "White balance (color)")
        self._add(p, "phone.white_balance.mode", Choice(p, "White balance", [("auto", "Auto"), ("manual", "Manual")],
                  hint="Manual fixes the colors so they don't shift when you move."))
        self._add(p, "phone.white_balance.temperature", Slider(p, "Temperature", 2500, 8000, step=50,
                  fmt=lambda v: f"{v:.0f} K", hint="Low = cooler (blue), high = warmer (orange). Room light is ~4000-5000 K."))
        self._add(p, "phone.white_balance.tint", Slider(p, "Tint", -150, 150, step=1,
                  fmt=lambda v: f"{v:+.0f}", hint="Green to magenta fine tuning."))
        self._head(p, "Extras")
        self._add(p, "phone.torch", Slider(p, "Torch (light)", 0, 1, step=0.05,
                  fmt=lambda v: "Off" if v <= 0 else f"{round(v * 100)}%", hint="The phone's flashlight, back camera only."))
        self._add(p, "phone.stabilization", Choice(p, "Stabilization",
                  [("off", "Off"), ("standard", "Standard"), ("cinematic", "Cinematic")],
                  hint="Steadies a handheld phone but adds delay. Leave off on a tripod."))
        self._add(p, "phone.hdr", Switch(p, "HDR video", "Use HDR", hint="Better highlights where the camera supports it."))
        ttk.Button(p, text="Reset image settings", command=self.reset_image).pack(anchor="w", pady=(12, 0))

    def _tab_output(self):
        p = self._page("Output (OBS)")
        ttk.Label(p, text="What OBS gets from the \"Taco Cam\" camera.", style="Muted.TLabel").pack(anchor="w")
        self._add(p, "pc.output", Combo(p, "Output size", OUTPUT_CHOICES,
                  hint="Pick the size of your OBS canvas. Portrait 1080x1920 is the Whatnot canvas."))
        self._add(p, "pc.fit", Choice(p, "Fit", [("crop", "Crop to fill"), ("fit", "Fit with bars"), ("stretch", "Stretch")],
                  hint="How the phone picture fills the output: cut the edges, add black bars, or stretch."))
        self._add(p, "pc.rotate", Choice(p, "Rotate", [("auto", "Auto"), (0, "0"), (90, "90"), (180, "180"), (270, "270")],
                  hint="Auto turns the picture upright from how the phone is held. Or pick the turn in degrees."))
        self._add(p, "pc.mirror", Switch(p, "Mirror", "Left-right", hint="Flip the picture left to right."))
        self._add(p, "pc.flip", Switch(p, "Flip", "Upside-down", hint="Flip the picture top to bottom."))
        self._add(p, "pc.fps_out", Choice(p, "Output fps", FPS_CHOICES,
                  hint="Frame rate of the camera OBS sees. Match your OBS frame rate."))
        self._add(p, "pc.when_disconnected", Choice(p, "When no phone",
                  [("card", "Waiting card"), ("last", "Last frame"), ("black", "Black")],
                  hint="What OBS shows when the phone is unplugged: a card, the frozen last picture, or black."))
        self._add(p, "pc.preview_turn", Choice(p, "Preview turn", [(0, "0"), (90, "90"), (180, "180"), (270, "270")],
                  hint="Turns the picture in this window only; OBS keeps getting it as it is. Use 90 when your OBS "
                       "scene turns the camera 90 degrees."))

    def _tab_phone(self):
        p = self._page("Phone")
        self._add(p, "phone.screen", Switch(p, "Phone screen", "Dim it (saves battery and heat)", on="dim", off="normal",
                  hint="The phone screen goes black with a small status line. Touch the phone to wake it."))
        self._head(p, "Connection")
        self._add(p, "pc.connect", Choice(p, "Connect by", [("usb", "iPhone (USB)"), ("android", "Android (USB)"),
                                                           ("wifi", "Wi-Fi")],
                  hint="iPhone (USB) and Android (USB) use the cable, the most reliable way. Android: Taco Cam "
                       "installs and opens the phone app by itself; the phone needs USB debugging switched on once "
                       "(see the steps below). Wi-Fi (iPhone only) needs the phone's IP address and pairing code."))
        self._add(p, "pc.wifi_host", TextField(p, "Phone IP address",
                  hint="Only for Wi-Fi: the number shown on the phone, like 192.168.1.23. 127.0.0.1 = the test phone."))
        self._add(p, "pc.wifi_code", TextField(p, "Pairing code",
                  hint="Only for Wi-Fi: on the phone open Taco Cam > Settings > Wi-Fi, switch it on and type the "
                       "code shown there (dashes and small letters are fine). The USB cable needs no code."))
        self._head(p, "Android phone: first time")
        steps = ttk.Label(p, wraplength=520, justify="left", text=(
            "1. On the phone open Settings > About phone and tap \"Build number\" 7 times (Samsung: Settings > "
            "About phone > Software information).\n"
            "2. Go back to Settings, open Developer options (Settings > System on most phones) and switch on "
            "\"USB debugging\".\n"
            "3. Plug the phone into this PC and tap \"Allow\" on \"Allow USB debugging?\" (tick \"Always allow\").\n"
            "Taco Cam then puts its app on the phone and opens it by itself."))
        steps.pack(fill="x", pady=(2, 6))
        self._head(p, "Try without the iPhone")
        row = ttk.Frame(p)
        row.pack(fill="x", pady=3)
        self.test_btn = ttk.Button(row, text="Start test phone", command=self.toggle_test_phone)
        self.test_btn.pack(side="left")
        Tooltip(self.test_btn, "Starts a pretend phone on this PC so you can try the app without the iPhone.")
        self.test_label = ttk.Label(row, text="", style="Muted.TLabel")
        self.test_label.pack(side="left", padx=10)

    def _tab_log(self):
        p = self._page("Log")
        self.log_text = tk.Text(p, height=24, width=60, bg="#15161a", fg=FG, state="disabled", wrap="word",
                                relief="flat", font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)

    def _tab_presets(self):
        p = self._page("Presets")
        ttk.Label(p, text="Save the picture settings you use often (zoom, focus, exposure, colors, light) and switch "
                          "with one click, with Ctrl+Alt+1..9 (also while OBS is in front), or automatically with "
                          "your OBS scenes. Resolution, fps and bitrate are not part of a preset.",
                  style="Muted.TLabel", wraplength=490, justify="left").pack(anchor="w")
        self.preset_list = tk.Listbox(p, height=9, bg="#15161a", fg=FG, selectbackground=ACCENT, relief="flat",
                                      activestyle="none", font=("Segoe UI", 10), exportselection=False)
        self.preset_list.pack(fill="x", pady=(8, 4))
        self.preset_list.bind("<Double-Button-1>", lambda _e: self.apply_selected_preset())
        for buttons in (
                (("Apply", self.apply_selected_preset, "Use the selected preset now (or double-click it)."),
                 ("Save new...", self.save_preset_new, "Save what the camera does now as a new preset."),
                 ("Update", self.update_selected_preset, "Replace the selected preset with what the camera does now.")),
                (("Rename...", self.rename_selected_preset, "Give the selected preset another name."),
                 ("Delete", self.delete_selected_preset, "Remove the selected preset."))):
            row = ttk.Frame(p)
            row.pack(fill="x", pady=(0, 4))
            for text, cmd, tip in buttons:
                b = ttk.Button(row, text=text, command=cmd)
                b.pack(side="left", padx=(0, 6))
                Tooltip(b, tip)
        self._head(p, "When saving, lock at what the camera uses right now")
        for var, text in ((self.lock_focus, "Focus (stops focus hunting when hands move in front of the camera)"),
                          (self.lock_exposure, "Exposure (keeps shiny foil from changing the brightness)"),
                          (self.lock_colors, "Colors / white balance (keeps colors steady)")):
            ttk.Checkbutton(p, text=text, variable=var).pack(anchor="w")
        self._head(p, "OBS scenes")
        self._add(p, "pc.follow_obs", Switch(p, "Follow OBS", "Switch presets with the live OBS scene",
                  hint="Uses OBS's websocket server (Tools > WebSocket Server Settings) only to read which scene "
                       "is live. Link a preset to a scene below."))
        srow = ttk.Frame(p)
        srow.pack(fill="x", pady=3)
        self.scene_combo = ttk.Combobox(srow, state="readonly", width=28, values=[])
        self.scene_combo.pack(side="left")
        ttk.Button(srow, text="Link to selected preset", command=self.link_scene).pack(side="left", padx=(6, 0))
        ttk.Button(srow, text="Unlink", command=lambda: self.link_scene(unlink=True)).pack(side="left", padx=(6, 0))
        self.obs_label = ttk.Label(p, text="", style="Muted.TLabel")
        self.obs_label.pack(anchor="w")
        self._head(p, "Hotkeys")
        self._add(p, "pc.hotkeys", Switch(p, "Hotkeys", "Ctrl+Alt+1..9 apply presets 1..9",
                  hint="Work in any program, also while OBS or Whatnot is in front."))
        self.hotkey_label = ttk.Label(p, text="", style="Muted.TLabel")
        self.hotkey_label.pack(anchor="w")
        self._refresh_presets()

    # ---- presets
    @property
    def presets(self):
        return self.settings.setdefault("presets", [])

    def _selected_preset(self, quiet=False):
        sel = self.preset_list.curselection()
        if sel and sel[0] < len(self.presets):
            return sel[0]
        if not quiet:
            self.set_hint("Pick a preset in the list first")
        return None

    def _refresh_presets(self, select=None):
        lb = self.preset_list
        lb.delete(0, "end")
        for i, pr in enumerate(self.presets):
            desc = P.describe(pr)
            lb.insert("end", f"{i + 1}   {pr['name']}" + (f"   ({desc})" if desc else ""))
        if select is not None and 0 <= select < len(self.presets):
            lb.selection_set(select)
        for b in self.preset_buttons:
            b.destroy()
        self.preset_buttons = []
        if not self.presets:
            lbl = ttk.Label(self.preset_bar, text="Presets: none yet (save some in the Presets tab)",
                            style="StatusMuted.TLabel")
            lbl.pack(side="left")
            self.preset_buttons.append(lbl)
        for i, pr in enumerate(self.presets):
            b = ttk.Button(self.preset_bar, text=f"{i + 1}  {pr['name']}", style="Zoom.TButton",
                           command=lambda i=i: self.apply_preset(i))
            b.pack(side="left", padx=(0, 6))
            Tooltip(b, f"Ctrl+Alt+{i + 1}. " + P.describe(pr))
            self.preset_buttons.append(b)
        if self._active_preset is not None and self._active_preset >= len(self.presets):
            self._active_preset = None
        self._mark_preset_buttons()

    def _mark_preset_buttons(self):
        for i, b in enumerate(self.preset_buttons):
            if isinstance(b, ttk.Button):
                b.configure(style="ZoomOn.TButton" if i == self._active_preset else "Zoom.TButton")

    def apply_preset(self, i, why=""):
        if not 0 <= i < len(self.presets):
            return
        pr = self.presets[i]
        partial = P.to_partial(pr)
        now = time.monotonic()
        for path, ctl in self.ctl.items():
            if path.startswith("phone."):
                v = S.get_path(partial, path)
                if v is not None:
                    ctl.show(v)
                    ctl.touched_at = now
        self.apply(partial)
        self._active_preset = i
        self._mark_preset_buttons()
        self.set_hint(f"Preset {i + 1}: {pr['name']}" + (f"  ({why})" if why else ""))
        self.log(f"Preset {i + 1} \"{pr['name']}\" applied" + (f" ({why})" if why else ""))

    def apply_selected_preset(self):
        i = self._selected_preset()
        if i is not None:
            self.apply_preset(i)

    def _capture(self):
        live = ((self._status or {}).get("phone") or {}).get("live")
        locks = (self.lock_focus.get(), self.lock_exposure.get(), self.lock_colors.get())
        if any(locks) and not live:
            self.set_hint("The phone isn't reporting its current focus/exposure (connect it, or update the "
                          "iPhone app): saved without locking")
        return P.capture(self.settings["phone"], live, *locks)

    def save_preset_new(self):
        if len(self.presets) >= P.MAX_PRESETS:
            messagebox.showinfo("Taco Cam", f"You can have {P.MAX_PRESETS} presets. Delete or update one first.",
                                parent=self.root)
            return
        name = simpledialog.askstring("Save preset", "Name for this preset (for example: Card close-up):",
                                      parent=self.root, initialvalue=f"Preset {len(self.presets) + 1}")
        if not name or not name.strip():
            return
        self.presets.append({"name": name.strip()[:P.NAME_MAX], "phone": self._capture(), "obs_scene": ""})
        self._active_preset = len(self.presets) - 1
        self._refresh_presets(select=len(self.presets) - 1)
        self.schedule_save()

    def update_selected_preset(self):
        i = self._selected_preset()
        if i is None:
            return
        self.presets[i]["phone"] = self._capture()
        self._active_preset = i
        self._refresh_presets(select=i)
        self.schedule_save()
        self.set_hint(f"Preset {i + 1} updated with the current camera settings")

    def rename_selected_preset(self):
        i = self._selected_preset()
        if i is None:
            return
        name = simpledialog.askstring("Rename preset", "New name:", parent=self.root,
                                      initialvalue=self.presets[i]["name"])
        if name and name.strip():
            self.presets[i]["name"] = name.strip()[:P.NAME_MAX]
            self._refresh_presets(select=i)
            self.schedule_save()

    def delete_selected_preset(self):
        i = self._selected_preset()
        if i is None:
            return
        if not messagebox.askyesno("Taco Cam", f"Delete preset \"{self.presets[i]['name']}\"?", parent=self.root):
            return
        del self.presets[i]
        if self._active_preset == i:
            self._active_preset = None
        elif self._active_preset is not None and self._active_preset > i:
            self._active_preset -= 1
        self._refresh_presets()
        self.schedule_save()

    def link_scene(self, unlink=False):
        i = self._selected_preset()
        if i is None:
            return
        scene = "" if unlink else self.scene_combo.get().strip()
        if not unlink and not scene:
            self.set_hint("Pick an OBS scene first (turn on Follow OBS so the list fills)")
            return
        if scene:
            for other in self.presets:  # one preset per scene
                if other.get("obs_scene") == scene:
                    other["obs_scene"] = ""
        self.presets[i]["obs_scene"] = scene
        self._refresh_presets(select=i)
        self.schedule_save()

    # ---- hotkeys + OBS scene follower (background helpers)
    def _sync_background(self):
        pc = self.settings["pc"]
        if pc.get("hotkeys", True) and self.hotkeys is None:
            self.hotkeys = GlobalHotkeys().start()
            if self.hotkeys.failed:
                self.log("Hotkeys " + ", ".join(f"Ctrl+Alt+{n}" for n in self.hotkeys.failed)
                         + " are already used by another program")
        elif not pc.get("hotkeys", True) and self.hotkeys is not None:
            self.hotkeys.stop()
            self.hotkeys = None
        want_obs = bool(pc.get("follow_obs") or pc.get("check_on_live", True))
        if want_obs and self.obs is None:
            self.obs = ObsFollower(log=self.log).start()
        elif not want_obs and self.obs is not None:
            self.obs.stop()
            self.obs = None
            self._obs_live = None
        if not pc.get("follow_obs"):
            self._obs_scene_seen = None
        self._show_background_status()

    def _show_background_status(self, snap=None):
        if self.hotkeys is None:
            hk = "Hotkeys are off"
        elif self.hotkeys.failed:
            hk = "Ctrl+Alt+" + ", ".join(map(str, self.hotkeys.failed)) + " are taken by another program; the others work"
        else:
            hk = "Ctrl+Alt+1..9 (presets) and Ctrl+Alt+0 (save clip) are ready"
        self.hotkey_label.configure(text=hk)
        if self.obs is None or not self.settings["pc"].get("follow_obs"):
            text = "Follow OBS is off"
        else:
            snap = snap or self.obs.snapshot()
            if snap["status"] == "connected":
                text = f"Connected to OBS. Live scene: {snap['scene'] or '-'}"
            elif snap["status"] == "error":
                text = f"OBS: {snap['error']} (trying again)"
            else:
                text = "Connecting to OBS..."
        self.obs_label.configure(text=text)

    def _background_tick(self):
        if self.hotkeys is not None:
            for n in self.hotkeys.pressed():
                if n == 0:
                    self.save_clip()
                else:
                    self.apply_preset(n - 1, f"Ctrl+Alt+{n}")
        while True:
            try:
                ok, what, length = self._clip_results.get_nowait()
            except queue.Empty:
                break
            text = (f"Saved clip: {Path(what).name} ({length:.0f} s) in Videos\\Taco Cam clips" if ok
                    else f"Clip not saved: {what}")
            self.set_hint(text)
            self.clip_label.configure(text=text)
        secs = self.settings["pc"].get("clip_seconds", 30)
        self.clip_btn.configure(text=f"Save last {secs} s")
        self._show_feed_status()
        snap = None
        if self.obs is not None:
            snap = self.obs.snapshot()
            if list(self.scene_combo.cget("values") or ()) != snap["scenes"]:
                self.scene_combo.configure(values=snap["scenes"])
            scene = snap["scene"]
            if scene and scene != self._obs_scene_seen and self.settings["pc"].get("follow_obs"):
                self._obs_scene_seen = scene
                i = P.for_scene(self.presets, scene)
                if i is not None:
                    self.apply_preset(i, f'OBS scene "{scene}"')
            self._watch_live(snap.get("streaming"))
        self._show_background_status(snap)
        if self.check_win is not None and time.monotonic() >= self._check_next:
            self._fill_check()
        if self.setup_win is not None:
            self._fill_setup()

    def _tab_extras(self):
        p = self._page("Extras")
        self._head(p, "Save-the-hit clips")
        ttk.Label(p, text="Ctrl+Alt+0 (from any program) or the Save button under the picture saves the last "
                          "seconds of the camera as an MP4 in Videos\\Taco Cam clips: full phone quality, ready "
                          "for TikTok / Instagram / X. It never touches your stream.",
                  style="Muted.TLabel", wraplength=490, justify="left").pack(anchor="w")
        self._add(p, "pc.clip_seconds", Choice(p, "Clip length", [(15, "15 s"), (30, "30 s"), (60, "60 s")],
                  hint="How far back a clip reaches."))
        self._add(p, "pc.clip_rotate", Choice(p, "Clip / scanner turn", [("auto", "Auto"), (0, "0"), (90, "90"), (180, "180"),
                                                              (270, "270")],
                  hint="Auto = upright for how the phone is held. Or pick the clockwise turn in degrees."))
        row = ttk.Frame(p)
        row.pack(fill="x", pady=4)
        ttk.Button(row, text="Save clip now", command=self.save_clip).pack(side="left")
        ttk.Button(row, text="Open clips folder", command=self.open_clips_folder).pack(side="left", padx=(6, 0))
        self.clip_label = ttk.Label(p, text="", style="Muted.TLabel", wraplength=490, justify="left")
        self.clip_label.pack(anchor="w")
        self._head(p, "Card scanner feed")
        ttk.Label(p, text="The Whatnot card scanner can read the phone's picture straight from Taco Cam (no OBS, no "
                          "JPEG squeeze) while OBS still gets the normal output. Keep the phone at 1080p: that is what "
                          "the scanner is tuned for. It uses the turn above to stand the picture upright.",
                  style="Muted.TLabel", wraplength=490, justify="left").pack(anchor="w")
        self.feed_label = ttk.Label(p, text="", style="Muted.TLabel")
        self.feed_label.pack(anchor="w")
        self._head(p, "Pre-show check")
        ttk.Label(p, text="The Pre-show check button (under the picture) lists what is ready and what isn't. Taco "
                          "Cam also runs it when OBS starts streaming and opens it if something needs a look, and "
                          "beeps if the phone picture stops while you are live. Uses OBS's websocket server only "
                          "to read whether OBS is streaming.",
                  style="Muted.TLabel", wraplength=490, justify="left").pack(anchor="w")
        self._add(p, "pc.check_on_live", Switch(p, "When OBS goes live", "Check and warn me",
                  hint="Run the pre-show check when OBS starts streaming; beep if the picture stops while live."))
        self._head(p, "Start automatically")
        try:
            self.autostart_var.set(shortcuts.startup_shortcut().exists())
        except Exception:
            self.autostart_var.set(False)
        ttk.Checkbutton(p, text="Open Taco Cam (minimized) when I log in to Windows", variable=self.autostart_var,
                        command=self.toggle_autostart).pack(anchor="w")
        ttk.Label(p, text="So it is always ready before you start OBS.", style="Muted.TLabel").pack(anchor="w")
        self._head(p, "Phone battery")
        ttk.Label(p, text="The bottom bar turns orange when the phone is not charging and below 30%, red below 15%, "
                          "and says when the charger gets unplugged.", style="Muted.TLabel", wraplength=490,
                  justify="left").pack(anchor="w")

    # ---- pre-show check
    def run_check(self):
        feed = getattr(self.engine, "feed_in_use", lambda: False)()
        return precheck.run_checks(self._status, self.settings, feed_in_use=feed)

    def open_check(self, why=""):
        """Opens (or refreshes) the pre-show check window and brings it to the front."""
        if self.check_win is None:
            w = tk.Toplevel(self.root)
            w.title("Taco Cam: pre-show check")
            w.configure(bg=PANEL)
            w.resizable(False, False)
            w.protocol("WM_DELETE_WINDOW", self.close_check)
            body = ttk.Frame(w, padding=(16, 12))
            body.pack(fill="both", expand=True)
            self._check_head = ttk.Label(body, text="", font=("Segoe UI", 13, "bold"))
            self._check_head.pack(anchor="w")
            self._check_why_label = ttk.Label(body, text="", style="Muted.TLabel")
            self._check_why_label.pack(anchor="w")
            self._check_rows = ttk.Frame(body)
            self._check_rows.pack(fill="x", pady=(8, 10))
            row = ttk.Frame(body)
            row.pack(fill="x")
            ttk.Button(row, text="Close", command=self.close_check).pack(side="right")
            ttk.Label(row, text="Updates by itself while open.", style="Muted.TLabel").pack(side="left")
            self.check_win = w
            self._check_shown = None
        self._check_why = why
        self._fill_check()
        w = self.check_win
        w.deiconify()
        w.lift()
        w.attributes("-topmost", True)   # in front of OBS / Whatnot when it opens by itself
        w.after(2500, lambda: w.winfo_exists() and w.attributes("-topmost", False))

    def close_check(self):
        w, self.check_win = self.check_win, None
        if w is not None:
            try:
                w.destroy()
            except tk.TclError:
                pass

    def _fill_check(self):
        self._check_next = time.monotonic() + 1.0
        results = self.run_check()
        shown = (results, self._check_why)
        if self.check_win is None or shown == self._check_shown:
            return
        self._check_shown = shown
        worst, todo = precheck.worst(results), len(precheck.problems(results))
        head, color = {precheck.OK: ("Ready to go live", GOOD),
                       precheck.WARN: (f"Almost ready: {todo} thing{'s' if todo != 1 else ''} to look at", WARN),
                       precheck.BAD: ("Not ready: fix the red lines", BAD)}[worst]
        self._check_head.configure(text=head, foreground=color)
        self._check_why_label.configure(text=self._check_why)
        for child in self._check_rows.winfo_children():
            child.destroy()
        marks = {precheck.OK: ("\u2713", GOOD), precheck.INFO: ("\u2022", MUTED),
                 precheck.WARN: ("!", WARN), precheck.BAD: ("\u2717", BAD)}
        for i, (level, text) in enumerate(results):
            mark, c = marks[level]
            ttk.Label(self._check_rows, text=mark, foreground=c, font=("Segoe UI", 11, "bold"),
                      width=2).grid(row=i, column=0, sticky="nw")
            ttk.Label(self._check_rows, text=text, foreground=FG if level != precheck.INFO else MUTED,
                      wraplength=520, justify="left").grid(row=i, column=1, sticky="w", pady=1)

    # ---- "Get started": the three setup steps (opens by itself while pc.welcome is on)
    def open_setup(self):
        if self.setup_win is None:
            w = tk.Toplevel(self.root)
            w.title("Taco Cam: get started")
            w.configure(bg=PANEL)
            w.resizable(False, False)
            w.protocol("WM_DELETE_WINDOW", self.close_setup)
            body = ttk.Frame(w, padding=(18, 14))
            body.pack(fill="both", expand=True)
            ttk.Label(body, text="Get started with Taco Cam", font=("Segoe UI", 14, "bold")).pack(anchor="w")
            ttk.Label(body, text="Do these three steps once. Each turns green when it is done.",
                      style="Muted.TLabel").pack(anchor="w", pady=(0, 8))
            self._setup_rows = {}
            for key, title in (("camera", "1. Install the Taco Cam camera"), ("phone", "2. Connect the phone"),
                               ("obs", "3. Set up OBS")):
                box = ttk.Frame(body, padding=(0, 6))
                box.pack(fill="x")
                mark = ttk.Label(box, text="", font=("Segoe UI", 13, "bold"), width=2)
                mark.grid(row=0, column=0, rowspan=2, sticky="nw")
                ttk.Label(box, text=title, font=("Segoe UI", 11, "bold")).grid(row=0, column=1, sticky="w")
                detail = ttk.Label(box, text="", wraplength=470, justify="left")
                detail.grid(row=1, column=1, sticky="w")
                btn = ttk.Button(box, text="", style="Accent.TButton",
                                 command=lambda k=key: self._setup_action(k))
                btn.grid(row=0, column=2, rowspan=2, sticky="e", padx=(10, 0))
                box.columnconfigure(1, weight=1)
                self._setup_rows[key] = (mark, detail, btn)
            self._encoder_box(body)
            self._setup_done_label = ttk.Label(body, text="", wraplength=520, justify="left")
            self._setup_done_label.pack(anchor="w", pady=(10, 6))
            row = ttk.Frame(body)
            row.pack(fill="x")
            ttk.Button(row, text="Close", command=self.close_setup).pack(side="right")
            self.setup_win = w
            self._setup_shown = None
        self._fill_setup()
        self.setup_win.deiconify()
        self.setup_win.lift()

    def has_nvidia(self):
        if self._nvidia is None:
            self._nvidia = obssetup.has_nvidia()
        return self._nvidia

    def obs_encoder(self):
        """The encoder "Set up OBS" uses: NVENC on an NVIDIA PC unless x264 was picked, else x264."""
        want = self.settings["pc"].get("obs_encoder", "auto")
        return "nvenc" if self.has_nvidia() and want in ("auto", "nvenc") else "x264"

    def _encoder_box(self, body):
        """Under step 3: which encoder OBS streams with. NVIDIA is only offered on a PC with an NVIDIA card."""
        box = ttk.Frame(body, padding=(28, 0, 0, 4))
        box.pack(fill="x")
        self._encoder_buttons = {}
        if not self.has_nvidia():
            ttk.Label(box, text="Stream encoder: Standard (x264). The NVIDIA option needs an NVIDIA graphics card.",
                      style="Muted.TLabel", wraplength=470, justify="left").pack(anchor="w")
            return
        ttk.Label(box, text="Stream encoder for OBS:").pack(anchor="w")
        self._encoder_var = tk.StringVar(value=self.obs_encoder())
        for value, label in (("nvenc", "NVIDIA (NVENC): uses the graphics card, frees the processor"),
                             ("x264", "Standard (x264): works on any PC")):
            b = ttk.Radiobutton(box, text=label, value=value, variable=self._encoder_var, style="Seg.Toolbutton",
                                command=lambda: self.apply({"pc": {"obs_encoder": self._encoder_var.get()}}))
            b.pack(anchor="w", pady=1)
            self._encoder_buttons[value] = b
        ttk.Label(box, text='Whatnot\'s "Update Profile" in Show Tools makes its own x264 profile ("Whatnot Live '
                            '(Recommended)") and switches OBS to it. To use NVIDIA again after that: close OBS, '
                            'then click Re-apply NVIDIA settings.',
                  style="Muted.TLabel", wraplength=470, justify="left").pack(anchor="w", pady=(2, 0))
        ttk.Button(box, text="Re-apply NVIDIA settings", command=self.reapply_nvenc).pack(anchor="w", pady=(4, 0))

    def reapply_nvenc(self):
        """Put the NVENC settings on the profile OBS opens on now (OBS closed). -> its name or None."""
        parent = self.setup_win or self.root
        try:
            name, kbps = obssetup.apply_encoder("nvenc")
        except obssetup.SetupProblem as e:
            messagebox.showwarning("Taco Cam", str(e), parent=parent)
            return None
        except OSError as e:
            messagebox.showerror("Taco Cam", f"OBS could not be changed: {e}", parent=parent)
            return None
        self.log(f'OBS: NVIDIA (NVENC) stream settings put on profile "{name}"')
        messagebox.showinfo("Taco Cam", f'OBS profile "{name}" streams with NVIDIA (NVENC) again: CBR {kbps} kbps, '
                            f"a keyframe every 2 seconds, no B-frames. The old settings were saved next to it "
                            f"(.bak-tacocam).\n\nOpen OBS now.", parent=parent)
        return name

    def close_setup(self):
        w, self.setup_win = self.setup_win, None
        if self.settings["pc"].get("welcome"):
            self.apply({"pc": {"welcome": False}})
        if w is not None:
            try:
                w.destroy()
            except tk.TclError:
                pass

    def _fill_setup(self):
        steps = setup_steps(self._status, self.settings)
        if self.setup_win is None or steps == self._setup_shown:
            return
        self._setup_shown = steps
        for key, done, detail, button in steps:
            mark, label, btn = self._setup_rows[key]
            mark.configure(text="\u2713" if done else "\u2022", foreground=GOOD if done else WARN)
            label.configure(text=detail)
            if button:
                btn.configure(text=button)
                btn.grid()
            else:
                btn.grid_remove()
        if all(done for _k, done, _d, _b in steps):
            self._setup_done_label.configure(
                text="All set. Open OBS, then in Whatnot open Show Tools and click Update Profile before each show. "
                     "The Pre-show check button tells you if anything is missing before you go live.",
                foreground=GOOD)
        else:
            self._setup_done_label.configure(text="")

    def _setup_action(self, key):
        if key == "camera":
            self.install_vcam()
        elif key == "phone":
            button = next((b for k, _d, _t, b in (self._setup_shown or []) if k == "phone"), None)
            if button == "Get Apple Devices":
                os.startfile(APPLE_DEVICES_STORE)
            elif button == "Use an iPhone":
                self.ctl["pc.connect"].select("usb")
            elif self.settings["pc"].get("connect") != "android":
                self.ctl["pc.connect"].select("android")
        elif key == "obs":
            self.setup_obs()

    def setup_obs(self):
        try:
            res = obssetup.setup(encoder=self.obs_encoder())
        except obssetup.SetupProblem as e:
            messagebox.showwarning("Taco Cam", str(e), parent=self.setup_win or self.root)
            return None
        except OSError as e:
            messagebox.showerror("Taco Cam", f"OBS could not be set up: {e}", parent=self.setup_win or self.root)
            return None
        self.apply({"pc": {"obs_setup_done": True}})
        self.log(f'OBS set up: profile and scene collection "{res["profile"]}"')
        enc = res.get("encoder", "x264")
        text = (f'OBS is set up: profile and scene collection "{res["profile"]}", with the Taco Cam camera '
                f"filling the tall Whatnot picture. Stream encoder: {obssetup.ENCODER_NAMES[enc]}.")
        if enc == "nvenc":
            text += ('\n\nWhatnot\'s "Update Profile" makes its own x264 profile and switches OBS to it. To use '
                     "NVIDIA again after that: close OBS, then click Re-apply NVIDIA settings in Get started.")
        text += "\n\nOpen OBS now."
        if res.get("websocket_password"):
            self.root.clipboard_clear()
            self.root.clipboard_append(res["websocket_password"])
            text += (f'\n\nWhatnot\'s Show Tools connects to OBS and asks for OBS\'s password. It is:\n\n'
                     f'    {res["websocket_password"]}\n\n(copied, so you can paste it there; port '
                     f'{res["websocket_port"]}). OBS also shows it under Tools > WebSocket Server Settings.')
            if res.get("websocket_was_open"):
                text += ("\n\nOBS's connection for other programs was switched on without a password, so anyone "
                         "on your network could have controlled OBS. Taco Cam switched the password on. A program "
                         "that connected to OBS before needs this password once.")
        messagebox.showinfo("Taco Cam", text, parent=self.setup_win or self.root)
        self._fill_setup()
        return res

    def _beep(self):
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass

    def _watch_live(self, streaming):
        """OBS streaming went on: run the check. While live: beep once when the phone picture stops."""
        was, self._obs_live = self._obs_live, streaming
        if not self.settings["pc"].get("check_on_live", True):
            self._lost_since, self._lost_alerted = None, False
            return
        if was is False and streaming is True:
            results = self.run_check()
            todo = precheck.problems(results)
            if todo:
                self.log("OBS started streaming: pre-show check found " + "; ".join(t for _l, t in todo))
                self.open_check("OBS just started streaming")
                self._beep()
            else:
                self.log("OBS started streaming: pre-show check all good")
                self.set_hint("OBS started streaming: pre-show check all good")
        if streaming is not True:
            self._lost_since, self._lost_alerted = None, False
            return
        st = self._status or {}
        phone = st.get("phone") or {}
        ok = st.get("link") == "connected" and (st.get("fps_in") or 0) >= 1
        now = time.monotonic()
        if ok:
            if self._lost_alerted:
                self.log("The phone picture is back")
                self.set_hint("The phone picture is back")
            self._lost_since, self._lost_alerted = None, False
        elif self._lost_since is None:
            self._lost_since = now
        elif not self._lost_alerted and now - self._lost_since >= LOST_ALERT_S:
            self._lost_alerted = True
            why = precheck.interruption_text(precheck.paused_reason(phone)) or (
                "the iPhone is not connected" if st.get("link") != "connected" else "no picture from the iPhone")
            self.log(f"While live: the phone picture stopped ({why})")
            self.set_hint(f"LIVE: the phone picture stopped: {why}")
            self._beep()

    # ---- clips
    def _clip_rotation(self):
        r = self.settings["pc"].get("clip_rotate", "auto")
        if r == "auto":
            r = ((self._status or {}).get("phone") or {}).get("rotation_hint", 0)
        return int(r) % 360 if isinstance(r, int) and int(r) % 90 == 0 else 0

    def _show_feed_status(self):
        in_use = getattr(self.engine, "feed_in_use", lambda: False)()
        self.feed_label.configure(text="The card scanner is reading the full-quality picture right now" if in_use
                                  else "Not in use (in the scanner, pick \"Taco Cam (direct)\" as the camera)")

    def save_clip(self):
        save = getattr(self.engine, "save_clip", None)
        if save is None:
            return
        if self._clip_thread is not None and self._clip_thread.is_alive():
            self.set_hint("Still saving the last clip...")
            return
        secs, rot = self.settings["pc"].get("clip_seconds", 30), self._clip_rotation()

        def work():
            try:
                path, length = save(secs, rot)
                self._clip_results.put((True, str(path), length))
            except Exception as e:  # nothing to save yet, disk full, ...
                self._clip_results.put((False, str(e), 0))
        self._clip_thread = threading.Thread(target=work, name="tacocam-clip", daemon=True)
        self._clip_thread.start()
        self.set_hint("Saving clip...")

    def open_clips_folder(self):
        try:
            os.startfile(str(clips_folder()))
        except OSError as e:
            self.set_hint(f"Could not open the clips folder: {e}")

    def toggle_autostart(self):
        try:
            on = shortcuts.set_autostart(self.autostart_var.get())
            self.log("Taco Cam starts with Windows" if on else "Taco Cam no longer starts with Windows")
        except Exception as e:
            on = shortcuts.startup_shortcut().exists()
            self.set_hint(f"Could not change the start-with-Windows shortcut: {e}")
        self.autostart_var.set(on)

    # ---- zoom buttons
    def _rebuild_zoom_buttons(self, lenses):
        for b in self.zoom_buttons:
            b.destroy()
        self.zoom_buttons = []
        self._zoom_lenses = list(lenses)
        for z in self._zoom_lenses:
            b = ttk.Button(self.zoom_btn_frame, text=fmt_zoom(z).replace(".0x", "x"), style="Zoom.TButton",
                           command=lambda z=z: self.set_zoom(z))
            b.pack(side="left", padx=(0, 6))
            b.zoom_value = z
            self.zoom_buttons.append(b)
        self._mark_zoom_buttons()

    def _mark_zoom_buttons(self):
        cur = self.ctl["phone.zoom"].value()
        for b in self.zoom_buttons:
            b.configure(style="ZoomOn.TButton" if abs(b.zoom_value - cur) < 0.06 else "Zoom.TButton")

    def set_zoom(self, z):
        self.ctl["phone.zoom"].select(z)

    # ---- user changes -> settings + engine
    def _user_changed(self, path, value):
        partial = S.nest(path, value)
        c = self.ctl
        if path == "phone.exposure.mode" and value == "manual":
            partial["phone"]["exposure"].update(iso=c["phone.exposure.iso"].value(),
                                                shutter_s=c["phone.exposure.shutter_s"].value())
        elif path == "phone.focus.mode" and value == "manual":
            partial["phone"]["focus"]["position"] = c["phone.focus.position"].value()
        elif path == "phone.white_balance.mode" and value == "manual":
            partial["phone"]["white_balance"].update(temperature=c["phone.white_balance.temperature"].value(),
                                                     tint=c["phone.white_balance.tint"].value())
        elif path == "pc.connect" and value == "wifi" and not self.settings["pc"].get("wifi_host"):
            pass  # nothing to connect to yet: the engine waits for an address
        self.apply(partial)
        if path in ("pc.follow_obs", "pc.hotkeys", "pc.check_on_live"):
            self._sync_background()
        if path.startswith("phone."):
            self._active_preset = None
            self._mark_preset_buttons()

    def apply(self, partial):
        """Remember + send a partial settings dict."""
        S.deep_update(self.settings, partial)
        try:
            self.engine.update_settings(partial)
        except Exception as e:
            self.log(f"update_settings failed: {e}")
        self.schedule_save()
        self.update_enabled()
        self._mark_zoom_buttons()

    def reset_image(self):
        d = S.DEFAULTS["phone"]
        partial = {"phone": {k: d[k] for k in ("focus", "exposure", "white_balance", "torch", "stabilization", "hdr",
                                               "anti_flicker")}}
        partial = S.deep_update({}, partial)
        for path, ctl in self.ctl.items():
            if path.startswith("phone.") and path not in ("phone.zoom", "phone.zoom_glide_s", "phone.camera",
                                                         "phone.resolution",
                                                         "phone.fps", "phone.codec", "phone.bitrate_mbps",
                                                         "phone.screen"):
                v = S.get_path(S.DEFAULTS, path)
                if v is not None:
                    ctl.show(v)
                ctl.touched_at = time.monotonic()
        self.apply(partial)

    # ---- saving
    def schedule_save(self):
        if self._closing:
            return
        if self._save_job:
            try:
                self.root.after_cancel(self._save_job)
            except tk.TclError:
                pass
        self._save_job = self.root.after(SAVE_DELAY_MS, self.flush_save)

    def flush_save(self):
        if self._save_job:
            try:
                self.root.after_cancel(self._save_job)
            except tk.TclError:
                pass
            self._save_job = None
        if not S.save(self.settings, self.settings_path):
            self.log("Could not write settings.json")

    # ---- what the phone can do
    def camera_caps(self):
        phone = (self._status or {}).get("phone") or {}
        cams = phone.get("cameras") or {}
        return cams.get(self.settings["phone"]["camera"])

    def update_enabled(self):
        """Enable/disable controls from the camera's abilities and the current modes."""
        c, ps = self.ctl, self.settings["phone"]
        cam = self.camera_caps()
        known = cam is not None
        cams = (((self._status or {}).get("phone") or {}).get("cameras")) or {}

        def get(key, default):
            return cam.get(key, default) if known else default

        # camera
        front_ok = cams.get("front", {}).get("available", True) if cams else True
        back_ok = cams.get("back", {}).get("available", True) if cams else True
        c["phone.camera"].set_allowed({v for v, ok in (("back", back_ok), ("front", front_ok)) if ok})
        c["phone.resolution"].set_allowed(set(get("resolutions", ALL_RES)))
        fps_map = get("fps", None)
        fps_ok = None
        if isinstance(fps_map, dict):
            fps_ok = set(fps_map.get(ps["resolution"], [24, 25, 30, 60]))
        c["phone.fps"].set_allowed(fps_ok)
        c["phone.stabilization"].set_allowed(set(get("stabilization", ["off", "standard", "cinematic"])))
        # zoom range + quick buttons
        zmin, zmax = float(get("min_zoom", 0.5)), float(get("max_zoom", 15.0))
        c["phone.zoom"].set_range(zmin, max(zmax, zmin + 0.1))
        lenses = get("lens_zooms", None) or ([0.5, 1.0, 3.0] if not known else [1.0])
        if lenses != self._zoom_lenses:
            self._rebuild_zoom_buttons(lenses)
        # focus
        # The back camera's combined 0.5x-1x mode can't take exact values; it can only hold focus /
        # brightness / colors where they are ("Manual" then means hold). Older phone apps don't say: assume yes.
        manual_focus = bool(get("focus_manual", True))
        focus_lock = bool(get("focus_lock", manual_focus))
        c["phone.focus.mode"].set_allowed(None if (manual_focus or focus_lock) else {"auto"})
        self._gate("phone.focus.position", manual_focus and ps["focus"]["mode"] == "manual",
                   ("This camera can only hold its focus: Manual = focus once on the middle, then hold"
                    if focus_lock else "This camera can't focus manually")
                   if not manual_focus else "Switch Focus to Manual first")
        # exposure
        exposure_manual = bool(get("exposure_manual", True))
        self._gate("phone.exposure.bias", ps["exposure"]["mode"] == "auto", "Only in Auto exposure")
        self._gate("phone.anti_flicker", ps["exposure"]["mode"] == "auto" and bool(get("anti_flicker", True)),
                   "Only in Auto exposure" if ps["exposure"]["mode"] != "auto"
                   else "Not possible with the back camera's combined 0.5x-1x lenses (Apple doesn't allow it)")
        for k in ("phone.exposure.iso", "phone.exposure.shutter_s"):
            self._gate(k, ps["exposure"]["mode"] == "manual" and exposure_manual,
                       "Only in Manual exposure" if exposure_manual
                       else "This camera can only hold its brightness: Manual = freeze it where it is")
        iso = get("iso_range", None)
        if iso and iso[1] > iso[0]:
            c["phone.exposure.iso"].set_range(float(iso[0]), float(iso[1]))
        sh = get("shutter_range_s", None)
        if sh and sh[1] > sh[0] > 0:
            c["phone.exposure.shutter_s"].set_range(float(sh[0]), float(sh[1]))
        # white balance
        wb_manual = bool(get("wb_manual", True))
        for k in ("phone.white_balance.temperature", "phone.white_balance.tint"):
            self._gate(k, ps["white_balance"]["mode"] == "manual" and wb_manual,
                       "Only in Manual white balance" if wb_manual
                       else "This camera can only hold its colors: Manual = freeze them where they are")
        # torch, hdr
        has_torch = bool(get("has_torch", ps["camera"] == "back"))
        self._gate("phone.torch", has_torch,
                   "The front camera has no torch" if ps["camera"] == "front" else "This camera has no torch")
        self._gate("phone.hdr", bool(get("hdr", True)), "This camera has no HDR video")
        # wifi address only matters for Wi-Fi
        self._gate("pc.wifi_host", self.settings["pc"]["connect"] == "wifi", "Only when connecting by Wi-Fi")

    def _gate(self, path, ok, reason):
        ctl = self.ctl[path]
        if ctl.enabled != ok or (not ok and ctl._reason != reason):
            ctl.set_enabled(ok, reason)

    # ---- polling the engine
    def refresh_from_status(self, force=False):
        """Pull status from the engine and show the phone's real (clamped) settings. force=True ignores
        the short 'user just touched this' guard."""
        try:
            st = self.engine.get_status() or {}
        except Exception as e:
            self.log(f"get_status failed: {e}")
            st = {}
        self._status = st
        phone = st.get("phone")
        changed = False
        if phone:
            ps = phone.get("settings") or {}
            for path, ctl in self.ctl.items():
                if not path.startswith("phone."):
                    continue
                v = S.get_path(ps, path[len("phone."):])
                if v is None or (not force and ctl.recently_touched()):
                    continue
                ctl.show(v)
                if S.get_path(self.settings, path) != v:
                    S.deep_update(self.settings, S.nest(path, v))
                    changed = True
        if changed:
            self.schedule_save()
        self.update_enabled()
        self._mark_zoom_buttons()
        self._show_status(st)
        return st

    def _show_status(self, st):
        d = describe_status(st, self.settings["pc"].get("vcam_name", "Taco Cam"))
        self.last_status_text = d
        self.conn_label.configure(text=d["conn"], foreground=d["conn_color"])
        self.battery_label.configure(text=d["battery"], foreground=d["battery_color"])
        if d["battery_color"] != MUTED and d["battery_color"] != self._battery_logged:
            self._battery_logged = d["battery_color"]
            self.log("Phone " + d["battery"])
        elif d["battery_color"] == MUTED:
            self._battery_logged = None
        phone = (st or {}).get("phone") or {}
        charging = phone.get("charging") if (st or {}).get("link") == "connected" else None
        if self._was_charging is True and charging is False:
            self.set_hint("The phone's charger was unplugged")
            self.log("The phone's charger was unplugged")
        self._was_charging = charging
        self.thermal_label.configure(text=d["thermal"], foreground=d["thermal_color"])
        self.stats_label.configure(text=d["stats"])
        self.problem_label.configure(text=("Phone: " + d["phone_problem"]) if d["phone_problem"] else "",
                                     foreground=d["phone_problem_color"])
        self.vcam_label.configure(text=d["vcam"], foreground=d["vcam_color"])
        self.expiry_label.configure(text=d["expiry"], foreground=d["expiry_color"])
        if d["expiry_color"] != MUTED and d["expiry"] != self._expiry_logged:
            self._expiry_logged = d["expiry"]
            self.log(d["expiry"])
        if d["vcam_install"]:
            if not self.install_btn.winfo_ismapped():
                self.install_btn.pack(side="left", padx=(8, 0))
        elif self.install_btn.winfo_ismapped():
            self.install_btn.pack_forget()
        # test phone button follows the process
        if self._test_proc is not None and self._test_proc.poll() is not None:
            self._test_proc = None
        self.test_btn.configure(text="Stop test phone" if self._test_proc else "Start test phone")
        self.test_label.configure(text="Test phone is running on this PC" if self._test_proc else "")
        # log tab
        n = len(self.log_lines)
        if n != self._log_shown:
            self._log_shown = n
            self.log_text.configure(state="normal")
            self.log_text.delete("1.0", "end")
            self.log_text.insert("end", "\n".join(self.log_lines))
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

    def _status_tick(self):
        if self._closing:
            return
        try:
            self.refresh_from_status()
            self._background_tick()
        except Exception:
            self.logger.exception("status tick failed")
        self._status_job = self.root.after(STATUS_MS, self._status_tick)

    def set_hint(self, text):
        self.hint_label.configure(text=text)

    # ---- preview
    def _canvas_resized(self, e):
        self.canvas.coords(self._placeholder, e.width // 2, e.height // 2)

    def _preview_tick(self):
        if self._closing:
            return
        try:
            self.draw_preview()
        except Exception:
            self.logger.exception("preview failed")
        self._preview_job = self.root.after(PREVIEW_MS, self._preview_tick)

    def draw_preview(self):
        from PIL import Image, ImageTk
        cw, ch = max(self.canvas.winfo_width(), 16), max(self.canvas.winfo_height(), 16)
        turn = self.settings["pc"].get("preview_turn", 0)
        if getattr(self.engine, "preview_is_card", lambda: False)():
            turn = 0
        frame = self.engine.get_preview(*((ch, cw) if turn in (90, 270) else (cw, ch)))
        if frame is None:
            self._img_box = None
            self.canvas.delete("frame")
            self.canvas.itemconfigure(self._placeholder, state="normal",
                                      text=self.last_status_text.get("conn") or "Waiting for the iPhone...")
            return
        img = turn_image(Image.fromarray(frame), turn)
        w, h = img.size
        if w > cw or h > ch:  # engine should scale, but never overflow the canvas
            s = min(cw / w, ch / h)
            w, h = max(1, int(w * s)), max(1, int(h * s))
            img = img.resize((w, h))
        self._photo = ImageTk.PhotoImage(img)
        x0, y0 = (cw - w) // 2, (ch - h) // 2
        self._img_box, self._img_turn = (x0, y0, w, h), turn
        self.canvas.itemconfigure(self._placeholder, state="hidden")
        self.canvas.delete("frame")
        self.canvas.create_image(x0, y0, image=self._photo, anchor="nw", tags="frame")
        self.canvas.tag_lower("frame")
        self.preview_frames += 1

    def _canvas_click(self, e):
        box = self._img_box
        if not box:
            return
        x0, y0, w, h = box
        if not (x0 <= e.x < x0 + w and y0 <= e.y < y0 + h):
            return
        self.tap_focus(*preview_to_output((e.x - x0) / w, (e.y - y0) / h, self._img_turn), (e.x, e.y))

    def tap_focus(self, nx, ny, at=None):
        try:
            self.engine.tap_focus(nx, ny)
        except Exception as ex:
            self.log(f"tap_focus failed: {ex}")
        if at and self._img_box:
            self.canvas.delete("focus")
            x, y = at
            self.canvas.create_rectangle(x - 28, y - 28, x + 28, y + 28, outline=ACCENT, width=2, tags="focus")
            if self._focus_job:
                self.root.after_cancel(self._focus_job)
            self._focus_job = self.root.after(900, lambda: self.canvas.delete("focus"))

    def _canvas_wheel(self, e):
        z = self.ctl["phone.zoom"]
        if not z.enabled:
            return
        step = 1.08 ** (e.delta / 120.0)
        z.nudge(z.value() * step)

    # ---- virtual camera + test phone
    def install_vcam(self):
        if not self.install_bat.exists():
            messagebox.showerror("Taco Cam", f"The installer was not found:\n{self.install_bat}")
            return
        try:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", str(self.install_bat), None,
                                                str(self.install_bat.parent), 1)
            messagebox.showinfo("Taco Cam", "The installer is running (allow the Windows question).\n\n"
                                "When it says it is done, close Taco Cam and open it again.")
        except Exception as e:
            messagebox.showerror("Taco Cam", f"Could not start the installer: {e}")

    def toggle_test_phone(self):
        if self._test_proc is not None and self._test_proc.poll() is None:
            self.stop_test_phone()
            return
        if not self.fake_phone.exists():
            messagebox.showerror("Taco Cam", f"The test phone was not found:\n{self.fake_phone}")
            return
        try:
            out = open(ROOT_DIR / "fake-phone.log", "ab")
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self._test_proc = subprocess.Popen([sys.executable, str(self.fake_phone)], cwd=str(PC_DIR),
                                               stdout=out, stderr=out, stdin=subprocess.PIPE,  # NUL looks like a console to it
                                               creationflags=flags)
        except OSError as e:
            messagebox.showerror("Taco Cam", f"Could not start the test phone: {e}")
            return
        self.log("Test phone started")
        self.ctl["pc.connect"].select("wifi")
        self.ctl["pc.wifi_host"].select("127.0.0.1")
        self.test_btn.configure(text="Stop test phone")

    def stop_test_phone(self):
        p, self._test_proc = self._test_proc, None
        if p is not None and p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
            self.log("Test phone stopped")
        if not self._closing:
            self.test_btn.configure(text="Start test phone")
