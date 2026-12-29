# Webcam (Taco Cam)

Our own iPhone-as-webcam app (like Iriun, plus a 0.5x ultra-wide zoom-out; an Android app since 2026-11-17 for a
friend's copy, `dist/TacoCam.zip`), used over the USB cable to feed
OBS for the user's Whatnot box-break stream (portrait 1080x1920 canvas). The user isn't a programmer:
explain in plain words and finish jobs end to end.

## Read first
- `PROGRESS.md` (log + where it stands), `WORKFLOW.md` (who built what). `WORKFLOW.html` is the picture of how
  the project was built, drawn from `workflow.json` by `_brain/workflow.py` on each /save-progress: edit the
  JSON, never the HTML.
- `CONTRACT.md`: the binding phone <-> PC protocol and Engine API. `specs/NOTES.md`: team notes.
- `docs/QA.md` (checks + first-run checklist), `docs/INSTALL_IPHONE.md`, `README.md` (the window explained).

## Layout
- `ios/`: Swift app (XcodeGen `project.yml`), built only on GitHub Actions (`.github/workflows/ios.yml`).
- `android/`: Android app (plain Java, Camera2 + MediaCodec, Android 11+), same protocol; `.github/workflows/android.yml`
  builds it, runs its tests and an emulator end-to-end test (`pc/tools/android_e2e.py`). PC side: `pc/tacocam/adb.py`
  (install, open, read the code, forward) and connect mode "android" in `link.py`.
- Friend's copy: `python pc/tools/build_portable.py` -> `dist/TacoCam.zip` + `dist/TacoCam-Setup-<ver>.exe` (Inno
  Setup 6, `installer/TacoCam.iss`, per-user, unsigned so SmartScreen warns once), both tested by the script (signed
  embeddable Python + tkinter, Google's adb, release-signed APK, `pc/tools/friend_settings.json`, guide
  `docs/How to set up Taco Cam.html`). Published as GitHub releases (`gh release`). README pictures in `docs/images/`
  (made with a pretend engine and a test picture, never the real camera). Its Get started
  window (`app.py`) and `pc/tacocam/obssetup.py` make the "Taco Cam Whatnot" OBS profile + scene (OBS closed).
- `pc/tacocam/`: engine (protocol, usbmux, link, decoder, pipeline, vcam, engine) + window (app, settings, ui_widgets).
- `pc/tacocam/assets/taco-cam.ico`: window/taskbar icon, drawn by `pc/tools/make_icon.py`. `__main__.py` sets the
  AppUserModelID `TacoCam.PC` (else Windows groups it with other pythonw apps) and uses only `iconbitmap`
  (adding `iconphoto` too gives a blank icon).
- `pc/tacocam/clips.py` (save-the-hit MP4s), `framefeed.py` (scanner feed, shared memory TacoCamFeed2),
  `shortcuts.py` (Desktop/Start menu/Startup .lnk with the AppUserModelID).
- `pc/tacocam/presets.py` (camera presets), `hotkeys.py` (global Ctrl+Alt+1..9), `obsfollow.py` + `obsws.py`
  (read-only: which OBS scene is live and whether OBS streams; obsws copied from the Whatnot project).
- `pc/tacocam/precheck.py`: the pre-show check (pure function over get_status + settings); `app.py` shows it in
  a window from its button or when OBS starts streaming (`pc.check_on_live`) and beeps if the picture stops live.
- `pc/tools/fake_phone.py`: test iPhone on 127.0.0.1:47777 (`code=` for a phone with Wi-Fi pairing on). `pc/vcam/`:
  Unity Capture DLLs + admin install scripts (copy to Program Files, SHA-256 check, register from there).
- `dist/TacoCam.ipa` (gitignored; `TacoCam-old-before-2026-11-11.ipa` = last build before pairing,
  `TacoCam-before-focus-2026-11-29.ipa` = last build before the focus fix), `settings.json` (gitignored, written by the window), `taco-cam.log`.

## Commands
- Run: `Taco Cam.bat` (or `Taco Cam (console).bat`), or the Desktop/Start menu shortcuts made by
  `python pc/tools/make_shortcuts.py` (carry AppUserModelID TacoCam.PC). Tests: `python -m pytest pc/tests -q`.
- iPhone build: push `ios/` to `main` (public repo mAgNiFiCeNtTaCo/TacoCam, push allowed), `gh run watch <id>`,
  `gh run download <id> -n TacoCam-ipa -D dist`.
- App Store / TestFlight (since 2026-12-29, Apple Developer account): bump `MARKETING_VERSION` in `ios/project.yml`
  for a new store version, push, then `gh workflow run ios-appstore.yml` (signs with the API key secrets, uploads;
  build number = run number.attempt). It reaches the user's phone through TestFlight (tester group "Me").
  Store screenshots: `gh workflow run ios-screenshots.yml`, download artifact `appstore-ui`, then
  `python ios/tools/appstore_shots.py <ui> <wide.png> <close.png> dist/appstore` (1206x2622). Listing text:
  `docs/appstore/LISTING.md`; privacy policy `PRIVACY.md`.
- Old way (sideload): iloader (`Downloads\iloader`), Import IPA. Sideloadly login is broken (-80046).

## Rules
- Never read `%APPDATA%\obs-studio\basic\profiles\*\service.json` (Whatnot bearer token).
- App Store Connect API key: `D:\DevTools\AuthKey_<id>.p8` + repository secrets APPLE_TEAM_ID, ASC_KEY_ID,
  ASC_ISSUER_ID, ASC_KEY_P8 (secret: never open, print or commit the .p8).
- Android release key: `D:\DevTools\tacocam-release.jks` + `tacocam-keystore.properties` (secrets: never open, print
  or commit; the build reads them through `TACOCAM_KEYSTORE`). Losing them means updates won't install over a
  friend's copy.
- Don't change the user's own OBS stream output settings from here: they are Whatnot's required WHIP setup (CBR
  3500, keyframe 2 s, no B-frames, Opus; x264 veryfast/zerolatency, or NVENC since the user's 2026-11-28 choice, which
  the Random Questions project handles). Amazon IVS drops streams with B-frames or over 8.5 Mbps. Get started's
  "Set up OBS" offers x264 or NVENC (NVIDIA PCs only, `obssetup.ENCODERS`) and "Re-apply NVIDIA settings" rewrites
  the active profile's encoder (only on the user's click, OBS closed, never service.json). Whatnot's "Update Profile"
  profile is in Simple output mode, which has no NVENC keyframe setting: Re-apply moves it to Advanced (Opus, its
  VBitrate/ABitrate, keyint 2 s). Tests patch
  `obssetup.has_nvidia` and `obs_dir` (conftest).
- The window saves `settings.json` on close: close it (WM_CLOSE) before editing the file, then reopen. Ask before
  restarting it (OBS may be live).
- Only one PC client at a time: since 2026-11-11 a connected PC is not pushed out, so a probe is refused while the
  window is connected (and a probe must never be left connected). Wi-Fi needs "Allow Wi-Fi connections" on the
  phone plus the pairing code (`pc.wifi_code`); USB (loopback on the phone) needs none. CONTRACT sections 1-2.
- Keep the PC output at 1920x1080, rotate 0: the OBS scene rotates the source 90 degrees itself. To stand the picture
  up in the window, use `pc.preview_turn` (90 here): it turns the window's picture only.
- The GitHub repo is PUBLIC (MIT): never commit settings.json, logs, the IPA, personal paths (use %APPDATA%)
  or names. Swift is only compiled on GitHub: read it carefully before each push.

## Gotchas
- The friend's copy must hold nothing of this PC: `build_portable.py` stops when a file holds the Windows user
  folder (`must_be_clean`); pip runs with `--no-compile` there. In that copy Python's compiled files go to
  `<Taco Cam>\tacocam-cache` (`pc/tacocam/__init__.py`), so the uninstaller never deletes `pc` or `python` whole.
  A new Python version on this PC needs its checksum in `EMBED_SHA256` before the build runs.
- Real Android test phone: the user's Samsung S20+ (Android 13, 2026-11-29). Samsung keeps the ultra-wide as its
  own camera: `pickWide()` switches below 1x. If the phone flaps or drops right after connecting: another
  program's adb (Iriun Webcam) or the cable (`adb pull` of a big file shows it); adb log in `%TEMP%\adb*.log`.
  Inno: code that runs in silent installs uses SuppressibleMsgBox (MsgBox ignores /SUPPRESSMSGBOXES).
- GitHub Macs: `macos-15` (Apple-chip) often wasn't available (15 min, "not acquired by Runner"); the App Store
  workflows use `macos-15-intel` and the newest Xcode there (Apple needs Xcode 26+, 27 from April 2027).
  `DemoMode.swift` and its hooks compile only for the simulator: keep them inside `#if targetEnvironment(simulator)`.
- The friend's copy must carry every Microsoft C++ runtime DLL its modules import (pyvirtualcam needs MSVCP140.dll):
  `build_portable.add_cpp_runtime` / `missing_cpp_runtime` read the import tables; tests on this PC can't show a
  gap because System32 has the runtime.
- No Android emulator on this PC (no hardware acceleration): the end-to-end test runs only on GitHub. Gradle: call
  `android\gradlew.bat` by full path (NoDefaultCurrentDirectoryInExePath). Embeddable Python's `_tkinter` also needs
  `libtommath.dll` + `zlib1.dll`. Defender is off here, so the zip can't be virus-scanned locally.
- The Whatnot scanner is tuned for 1080p: keep the phone at 1080p (it shrinks 4K, which found no cards).
- Tests must never use the real feed name: conftest sets TACOCAM_FEED_NAME per test run. Windows made by tests
  must never talk to the real OBS: conftest swaps app.ObsFollower for QuietObs.
- The iPhone back camera is a virtual device (Dual Wide / Triple): no lens position, custom ISO/shutter,
  custom white-balance gains or anti-flicker. "manual" there means hold (CONTRACT section 5 caps flags).
- Focus on iOS: a click or zoom change needs one `.autoFocus` scan then continuous (`beginScan` / `refocus` in
  `CameraController.swift`); re-setting continuous with a new point often starts no search. The iPhone 11's
  0.5x lens has no autofocus at all.
- The `gh` token needs the `workflow` scope to push `.github/workflows/*`.
- 4K output (2160x3840) is too slow in Python at 60 fps (~30 ms/frame); 1080p output is fine.
- iOS stops the camera in the background: the phone app must stay open on screen (Dim mode saves battery).
- Free Apple ID: the app stops opening after 7 days; reinstall with iloader. Developer Mode must be on. "Untrusted
  Developer" after a reinstall: Settings > General > VPN & Device Management > Trust.
- Whatnot's web page showed a sideways, zoomed picture with no overlays while OBS was fine: the page was
  using the Taco Cam camera itself in the browser (Opera had the Unity Capture filter loaded; camera icon in
  the address bar). Fix: block Camera for whatnot.com in the browser and reload; the page then shows OBS's
  stream. Never "fix" it by turning Taco Cam's output, which would make OBS sideways.
- One full pytest run hit a MemoryError in Pillow's Tk image code (`test_app_real.py`); passes on rerun.
