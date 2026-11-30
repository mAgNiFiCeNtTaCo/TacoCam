<div align="center">

<img src="ios/TacoCam/Assets.xcassets/AppIcon.appiconset/icon-1024.png" width="112" alt="Taco Cam icon">

# Taco Cam

**Your phone as a USB webcam for OBS, with the 0.5x ultra-wide lens.**

[![iPhone app](https://github.com/mAgNiFiCeNtTaCo/TacoCam/actions/workflows/ios.yml/badge.svg)](https://github.com/mAgNiFiCeNtTaCo/TacoCam/actions/workflows/ios.yml)
[![Android app](https://github.com/mAgNiFiCeNtTaCo/TacoCam/actions/workflows/android.yml/badge.svg)](https://github.com/mAgNiFiCeNtTaCo/TacoCam/actions/workflows/android.yml)
[![Download](https://img.shields.io/github/v/release/mAgNiFiCeNtTaCo/TacoCam?label=download&color=e8730c)](https://github.com/mAgNiFiCeNtTaCo/TacoCam/releases/latest)

<img src="docs/images/window.png" width="820" alt="The Taco Cam window: the camera picture on the left, zoom and preset buttons under it, camera settings on the right">

<sub>The PC window, here with a test picture instead of a real camera.</sub>

</div>

Taco Cam turns your iPhone or Android phone into a webcam for OBS, like Iriun Webcam does, and adds a
**0.5x zoom-out** (the ultra-wide lens). It works mainly over the USB cable. It is made for a **portrait 1080x1920** OBS
canvas (your Whatnot box breaks), but landscape works too.

<p align="center">
<img src="docs/images/zoom.webp" width="300" alt="A table of trading cards filmed by a phone: the wide 0.5x view zooms in on a box of packs, holds, and zooms back out">
<br>
<sub>Ctrl+Alt+1 and Ctrl+Alt+2 on the PC: the 0.5x wide table, a close-up, and back. Saved with Ctrl+Alt+0 from an iPhone 11.</sub>
</p>

## What it does

- **0.5x to zoomed in**: big buttons for every lens the phone has, a zoom slider, and a smooth glide between them.
- **Every camera setting from the PC**: click the picture to focus (the phone also refocuses after every zoom);
  exposure, white balance, torch, stabilization, HDR.
- **Presets with hotkeys**: save "Wide table" and "Card close-up", switch with **Ctrl+Alt+1..9** from any program,
  or let them follow your OBS scenes.
- **Save the hit**: **Ctrl+Alt+0** saves the last 30 seconds as an MP4 at full phone quality.
- **Pre-show check**: one list of everything that matters before you go live, and a beep if the picture stops
  while you stream.
- **USB only by default**: the phone only talks over the cable; Wi-Fi needs a pairing code.
- **A copy for a friend**: one zip for a friend's PC with an Android phone. It installs the phone app and sets up OBS
  in three steps ([how](#android-phones-and-giving-taco-cam-to-a-friend)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/how-it-works-dark.svg">
  <img src="docs/images/how-it-works-light.svg" width="100%" alt="How it works: the phone's Taco Cam app sends the picture over the USB cable to the PC window, which gives OBS a camera called Taco Cam in a 1080x1920 scene, and OBS streams it to Whatnot">
</picture>

Two parts:

- **The phone app** (Taco Cam for iPhone in `ios/`, for Android in `android/`) sends the camera picture.
- **The PC window** (this folder) shows the picture, lets you change every camera setting, and gives OBS a
  camera called **Taco Cam**.

You need an iPhone 11 or newer (older iPhones have no 0.5x lens), or an Android phone with Android 11 or newer.

| Tested on | How |
|---|---|
| iPhone 11 (iOS 27) | Used for Whatnot shows since 2026-10-25: 1080p, 0.5x and 1.3x presets, over USB |
| Samsung Galaxy S20+ (Android 13) | 2026-11-29: 1080p at 30 fps over USB, 0.5x / 1x / 2x, no dropped frames |
| Android 14 emulator | On GitHub after every change to the Android app: install, connect, picture, zoom |

## One-time setup

1. **Python packages.** Open a terminal in this folder and run:
   `pip install --user -r pc/requirements.txt`
2. **The virtual camera.** Double-click `pc\vcam\Install Taco Cam camera.bat` and say **Yes** to the Windows
   question. Then restart OBS. (The app also has an **Install virtual camera** button in the bottom bar that
   does the same, if the camera is missing.)
3. **The iPhone app.** Follow `docs/INSTALL_IPHONE.md` (it explains iloader step by step).
4. Install **iTunes or Apple Devices** from the Microsoft Store if you haven't: Windows needs Apple's USB
   driver to talk to the iPhone.

## Android phones and giving Taco Cam to a friend

**Download it from the [Releases page](https://github.com/mAgNiFiCeNtTaCo/TacoCam/releases)**: two ways to get the
same Taco Cam onto a Windows PC with an Android phone (Android 11 or newer).

- **TacoCam.zip** (no warnings): unzip it and double-click **Start Taco Cam**.
- **TacoCam-Setup-1.0.exe** (an installer, with Start menu and desktop icons and an uninstaller): Windows shows
  "Windows protected your PC" once, because the installer isn't signed with a paid certificate; click
  **More info**, then **Run anyway**.

<img src="docs/images/window-android.png" width="640" alt="The Taco Cam window connected to a Samsung SM-G986U by USB, with 0.5x, 1x and 2x zoom buttons, 1920x1080 at 30 fps and no dropped frames">

<sub>With an Android phone (a test picture stands in for the camera). Samsung phones keep the 0.5x lens as a
camera of its own: Taco Cam switches to it below 1x, and the picture pauses for about a second when it does.</sub>

Either way a **Get started** window walks through three steps, each one button:

<img src="docs/images/get-started.png" width="520" alt="The Get started window: three steps, each with a tick when done, and under Set up OBS the choice between NVIDIA (NVENC) and Standard (x264)">

1. **Install the camera** (the "Taco Cam" camera for OBS; Windows asks for permission once).
2. **Connect the phone**: USB debugging switched on once on the phone, then plug in and tap Allow. Taco Cam
   installs its app on the phone, opens it and connects by itself, every time. USB debugging lets an allowed PC
   install apps on the phone and read its files, so allow it only on your own PC.
3. **Set up OBS**: a "Taco Cam Whatnot" profile and scene collection like yours (1080x1920, Whatnot's stream
   settings, the camera turned to fill the picture, the microphone), and OBS's connection for Whatnot's Show
   Tools. On a PC with an NVIDIA graphics card it streams with the card's encoder (NVENC), so the processor stays
   free; Standard (x264) works on any PC. Whatnot's Update Profile switches OBS back to x264: close OBS and click
   **Re-apply NVIDIA settings**.

The zip holds python.org's signed Python, Google's signed adb, the phone app and our own code as plain text,
so antivirus programs don't flag it the way they flag a new unsigned .exe. The friend's step-by-step guide is
`docs/How to set up Taco Cam.html` (also inside the zip and the installer). Both start with your settings for
Whatnot: 1080p, 0.5x, OBS output 1920x1080 not turned, the Wide Table and Close UP presets, 30 fps. The installer
puts Taco Cam in `%LOCALAPPDATA%\Programs\Taco Cam` for that Windows user only, and an update keeps the settings.

`python pc/tools/build_portable.py` builds both into `dist\` and tests them (the installer with Inno Setup 6,
`installer/TacoCam.iss`). It needs the Android tools in `D:\DevTools\Android` and the app's signing key from
`python android/make_keystore.py` (`D:\DevTools\tacocam-release.jks` + `.properties`: back both up; an
Android phone only takes an update signed with the same key).

## Shortcuts with the Taco Cam icon (optional)

Run `python pc/tools/make_shortcuts.py` once: it puts a **Taco Cam** shortcut (orange camera icon) on your
Desktop and in the Start menu. Right-click it > Pin to taskbar if you like. `--remove` takes them away.

## Daily use

1. Plug the iPhone into the PC with the cable. If it asks **Trust This Computer?**, tap **Trust**.
2. Open **Taco Cam** on the iPhone and leave it open (the screen stays on; you can dim it, see below).
3. Double-click **`Taco Cam.bat`** (or the **Taco Cam** shortcut on your Desktop / Start menu). The window
   opens and the picture appears within a few seconds.
4. In OBS, use the **Taco Cam** camera (next section).

Only one Taco Cam window can run at a time. Closing the window stops everything cleanly.

## Adding "Taco Cam" in OBS

1. In OBS: **Sources > + > Video Capture Device**. Name it, press OK.
2. **Device:** `Taco Cam`.
3. **Resolution/FPS Type:** `Custom`, then **Resolution:** the same size as the Output size in Taco Cam
   (for your portrait canvas: **1080x1920**). Set FPS to match.
4. Press OK. Resize the source to fill the canvas if needed.

If you also use OBS's own "Start Virtual Camera" button, note that Taco Cam avoids it: it uses its own
camera. Only when the Taco Cam camera isn't installed does it fall back to OBS's, and then the bottom bar tells
you not to press OBS's button.

## The window

**Left:** the live picture (exactly what OBS gets).

- **Click** the picture to focus on that spot (a small orange square shows where). The phone also focuses on the
  middle again by itself after each zoom change. Some 0.5x lenses can't focus at all (the iPhone 11's can't): at 0.5x,
  things very close to the phone stay soft. Zoom in a little (1x or more) for close-ups.
- **Mouse wheel** on the picture zooms.
- Under it: big **zoom buttons** (0.5x, 1x, 3x... whatever lenses your phone has) and a **zoom slider**.

<p align="center">
<img src="docs/images/compare.jpg" width="560" alt="The same table filmed twice: at 0.5x the whole table with stacks of cards and boxes, at 1.6x one box of packs fills the picture">
<br>
<sub>The two presets from the clip above, on an iPhone 11: 0.5x shows the whole table, 1.6x one box.</sub>
</p>

- Under those: your preset buttons, **Pre-show check** and **Save last 30 s**.

**Bottom bar:** connection ("Searching for iPhone on USB", "iPhone found: open Taco Cam on the phone",
"Connected to ..."), phone battery, a warning if the phone gets hot, picture speed (in/out fps, Mbps, delay,
dropped frames), and whether the "Taco Cam" camera is ready for OBS. When the phone is connected but its camera
stopped, a red line says why (Taco Cam in the background, another app such as FaceTime took the camera, split
screen, phone too hot).

Greyed-out controls are things the current camera can't do; the little orange text says why. The window
always shows the value the phone really uses (it may adjust what you ask for). Click a tab name below to see
what each setting does.

<details>
<summary><b>Camera tab</b></summary>

<img src="docs/images/tab-camera.png" width="440" alt="The Camera tab: back or front camera, resolution, frame rate, codec, bitrate and zoom speed">

| Control | What it does |
|---|---|
| Camera | Back (has the 0.5x lens) or front. |
| Resolution | 720p, 1080p or 4K from the phone. 1080p is plenty. |
| Frame rate | 24 / 25 / 30 / 60, only what the camera supports. |
| Video codec | H.264 (safe) or HEVC (sharper at the same Mbps). |
| Bitrate | How much data per second. Higher = sharper. 16 Mbps is good for 1080p. |
| Zoom speed | How the zoom moves when you switch presets, click a zoom button or turn the wheel: **Smooth** (default) glides there in half a second instead of jumping; Slow / Very slow take 1 / 2 s; Instant jumps. Focus / brightness / color holds of a preset start once the glide has ended. |

</details>

<details>
<summary><b>Image tab</b></summary>

<img src="docs/images/tab-image.png" width="440" alt="The Image tab: focus, exposure, anti-flicker, ISO, shutter, white balance, torch and stabilization">

| Control | What it does |
|---|---|
| Focus | Auto, or Manual with a distance slider. |
| Exposure | Auto with a brightness (EV) slider, or Manual with ISO and shutter. |
| Anti-flicker | **60 Hz (US)** stops LED / fluorescent room lights from banding or flickering on the picture (great on foil). The shutter follows the lights, brightness stays automatic. Auto exposure only. Not available on the back camera's combined 0.5x-1x lenses (Apple doesn't allow a fixed shutter there): greyed out then. |
| White balance | Auto, or Manual with temperature (cool to warm) and tint. |
| Torch | The phone's flashlight (back camera). |
| Stabilization | Off / Standard / Cinematic. Adds a little delay. Off is best on a tripod. |
| HDR video | Better bright areas, where supported. |
| Reset image settings | Puts focus, exposure, anti-flicker, white balance, torch, stabilization and HDR back to normal. |

</details>

<details>
<summary><b>Presets tab</b></summary>

<img src="docs/images/tab-presets.png" width="440" alt="The Presets tab: the Wide Table and Close UP presets with Apply, Save new, Update, Rename and Delete, what to lock when saving, OBS scene links and hotkeys">

Save the picture settings you switch between during a show (zoom, focus, exposure, colors, light,
anti-flicker), for example **Wide table** (0.5x) and **Card close-up** (zoomed in, focus locked).
Resolution, fps and bitrate are not part of a preset (changing those restarts the video).

| Control | What it does |
|---|---|
| Save new... | Saves what the camera does now (on the back camera a lock means *hold*: focus once on the middle of the picture and stay there, freeze brightness / colors). The **lock** boxes turn auto focus / exposure / colors into fixed values at what the camera uses right now, so the focus doesn't hunt when your hands move and foil doesn't change the brightness. |
| Apply / double-click | Uses that preset. The buttons under the preview do the same (the lit one is in use; it goes dark when you change a camera setting by hand). |
| Update / Rename / Delete | Change the selected preset. Up to 9 presets. |
| Hotkeys | **Ctrl+Alt+1..9** apply presets 1..9 from any program, also while OBS is in front. |
| Follow OBS | Applies the preset linked to the live OBS scene whenever you switch scenes. Pick a scene, then **Link to selected preset**. It only reads the scene name through OBS's websocket server (Tools > WebSocket Server Settings) and never changes OBS. |

</details>

<details>
<summary><b>Output (OBS) tab</b></summary>

<img src="docs/images/tab-output.png" width="440" alt="The Output (OBS) tab: output size, fit, rotate, mirror, flip, output fps, what to show with no phone, and the preview turn">

| Control | What it does |
|---|---|
| Output size | Portrait 1080x1920 (your Whatnot canvas), Landscape 1920x1080, 720p, 4K landscape or portrait. |
| Fit | **Crop to fill** (cuts the edges, no bars), **Fit with bars**, or **Stretch**. |
| Rotate | Auto (follows how you hold the phone) or 0 / 90 / 180 / 270 degrees. |
| Mirror / Flip | Turn the picture left-right / upside-down. |
| Output fps | Frame rate OBS sees. Match OBS. |
| When no phone | What OBS shows if the phone is unplugged: a "waiting" card, the last picture, or black. |
| Preview turn | Turns the picture in the Taco Cam window only. It doesn't change what OBS gets. Pick 90 if your OBS scene turns the camera 90 degrees. |

</details>

<details>
<summary><b>Extras tab</b></summary>

<img src="docs/images/tab-extras.png" width="440" alt="The Extras tab: save-the-hit clips, the card scanner feed, the pre-show check, start with Windows and phone battery warnings">

| Control | What it does |
|---|---|
| Clip length / Save clip now | **Ctrl+Alt+0** or the **Save last 30 s** button saves the last 15/30/60 s of the camera as an MP4 in `Videos\Taco Cam clips` (full phone quality, no re-encoding, upright). |
| Clip / scanner turn | Which way clips and the scanner feed are turned upright. Auto follows how the phone is held. |
| Card scanner feed | The Whatnot card scanner can read Taco Cam's picture directly, without OBS and without JPEG (pick **Taco Cam (direct, full quality)** in the scanner). 1080p is what the scanner wants; it shrinks a 4K picture to 1080p. |
| Pre-show check | When OBS goes live: **Check and warn me** (on by default) runs the pre-show check the moment OBS starts streaming. All good: a short note under the picture. Something off: the check window pops up with a beep. While live it also beeps once if the phone picture stops for 3 seconds. Uses OBS's websocket server only to read whether OBS is streaming. |
| Open Taco Cam when I log in | Starts Taco Cam minimized with Windows. |

The bottom bar's phone battery text turns orange (not charging, under 30%) or red (under 15%), and says when
the charger is unplugged.

</details>

### Bottom bar: the iPhone app's 7-day limit
With a free Apple ID the iPhone app stops opening 7 days after you install it. The bottom bar shows
"iPhone app good until ..." and turns orange two days before (red on the last day). Reinstall it with
iloader (`docs/INSTALL_IPHONE.md`) to get another 7 days.

### Pre-show check
<img src="docs/images/precheck.png" width="440" alt="The pre-show check window: Ready to go live, with a green tick for each line, from iPhone connected by USB to OBS gets 1920x1080">

The **Pre-show check** button under the picture opens a list of everything that matters before a show, green
when fine, orange or red when not: phone connected by USB, picture coming in, phone camera at 1080p, charger
plugged in, phone not hot, days left on the iPhone app, the "Taco Cam" camera ready for OBS, OBS getting
1920x1080 without a turn (the Whatnot scene turns it), and whether the card scanner is reading. It updates by
itself while open, so you can watch lines turn green as you fix them. Tip: turn on **Do Not Disturb** on the
iPhone during a show: a FaceTime call takes the camera away.

<details>
<summary><b>Phone tab</b></summary>

<img src="docs/images/tab-phone.png" width="440" alt="The Phone tab: dim the phone screen, connect by iPhone USB, Android USB or Wi-Fi, and the Android first-time steps">

| Control | What it does |
|---|---|
| Phone screen | **Dim** turns the phone screen black to save battery and heat. Touch the phone to wake it. |
| Connect by | **iPhone (USB)** (default), **Android (USB)** or **Wi-Fi** (iPhone). The iPhone only listens to the USB cable unless you switch on **Allow Wi-Fi connections** in the phone app's Settings. It then shows its IP address and a **pairing code**: type both here once. Without the code nothing on the Wi-Fi can see or control the camera. Android: Taco Cam installs, opens and connects to the phone app over the cable by itself; the phone needs **USB debugging** on (the steps are under this setting). |
| Get started (button under the picture) | The three setup steps: the camera for OBS, the phone, and OBS itself. Opens by itself the first time on a friend's copy. |
| Start test phone | Starts a pretend phone on this PC (address 127.0.0.1) so you can try the app without the iPhone. |

</details>

### Log tab
The last messages from the program. Useful if you ask for help. The same lines go to `taco-cam.log`.

Your choices are saved automatically in `settings.json` and come back next time. If that file ever gets
damaged, Taco Cam starts with the normal settings and keeps the broken one as `settings.bad.json`.

## Troubleshooting

- **"iPhone found: open Taco Cam on the phone"**: the phone is connected but the app isn't open. Open Taco Cam
  on the iPhone and keep it on screen.
- **"Searching for iPhone on USB" for a long time**: check the cable (use a data cable), unlock the phone and
  tap **Trust This Computer** when asked, and make sure iTunes / Apple Devices is installed.
- **The app was working and now won't open on the iPhone (about 7 days later)**: apps installed with a free
  Apple ID expire after 7 days. Plug in the phone and install the app again with iloader (see
  `docs/INSTALL_IPHONE.md`).
- **OBS doesn't list "Taco Cam"**: run `pc\vcam\Install Taco Cam camera.bat` (Yes to the Windows question) and
  restart OBS.
- **Picture is sideways or upside down**: Output tab > Rotate, or hold the phone steadier and leave Rotate on Auto.
- **Picture is laggy or choppy**: lower Resolution or Bitrate, turn Stabilization off, use the USB cable
  instead of Wi-Fi.
- **Phone is warm**: use **Dim** on the Phone tab, lower to 1080p/30, keep it charging and out of the sun.
- **"Another app on the iPhone took the camera"**: FaceTime or another camera app is using it. Close that app
  and open Taco Cam again. Do Not Disturb during shows prevents it.
- **Android: "Plug the Android phone into this PC"** while it is plugged in: try another cable (some only
  charge), pick **File transfer** in the phone's USB message, check USB debugging is on. Samsung may need
  Samsung's USB driver on the PC.
- **Android: "tap Allow on Allow USB debugging?"**: unlock the phone and tap Allow (tick Always allow).
- **Android: "... keeps pushing Taco Cam's connection out: quit Iriun Webcam"**: another webcam app (Iriun,
  DroidCam) runs its own adb, and two adb versions keep shutting each other down. Quit that app, then unplug
  the phone and plug it in again.
- **Android: connects, then drops off again and again** ("try another USB cable"): the cable can't carry the
  picture. A Samsung that dropped every time worked at once with another cable, plugged straight into the PC.
- **Taco Cam says it is already running**: look for its window in the taskbar.
- **The window won't open at all**: double-click `Taco Cam (console).bat` to see the error, and check
  `taco-cam.log`. A message about packages means step 1 of the setup needs to be run.

## For the curious

`pc/tacocam/` is the PC program (`app.py` is this window, `engine.py` does the connection, decoding and
virtual camera, `adb.py` the Android phone over USB). `ios/` is the iPhone app, `android/` the Android app.
`CONTRACT.md` describes how they talk to each other. Tests: `python -m pytest pc/tests -q`; the Android app's own
tests: `gradlew testDebugUnitTest` in `android/`; on GitHub, `.github/workflows/android.yml` runs the app on an
Android emulator with the PC engine connected to it (`pc/tools/android_e2e.py`).

## License

MIT (see `LICENSE`). The virtual camera files in `pc/vcam/` are the Unity Capture DirectShow filter by
Bernhard Schelling, also MIT: see `pc/vcam/LICENSE-UnityCapture.txt`.
