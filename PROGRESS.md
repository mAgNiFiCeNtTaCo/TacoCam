# Webcam (Taco Cam): progress log

Taco Cam: our own iPhone-as-USB-webcam app (what Iriun Webcam does, every feature, plus a 0.5x ultra-wide
zoom-out). An iPhone app sends H.264/HEVC over the USB cable; a PC window shows it and feeds OBS through a
DirectShow camera called "Taco Cam". Used for the user's Whatnot box-break stream.

## Where it stands (2026-12-29)
- **App Store** (2026-12-29): Apple Developer account; Taco Cam 1.0 (build 4.1) submitted for review,
  installed from TestFlight on the user's iPhone 17 Pro Max (lasts 90 days, no more iloader). Upload:
  `gh workflow run ios-appstore.yml`; screenshots: `ios-screenshots.yml` + `ios/tools/appstore_shots.py`.
- **In use**: iPhone 11 (iOS 27.0.1) over USB into OBS (Whatnot scene) and into the Whatnot card scanner.
- iPhone app: GitHub Actions build (last green run 40258964830), `dist/TacoCam.ipa` (gitignored) installed with
  **iloader**; reinstalled 2026-11-08, so 7 days runs to ~2026-11-15 (bottom bar shows the date, orange 2 days
  ahead). Sideloadly is broken (-80046).
- PC: starts with Windows (Startup shortcut, minimized); also Desktop / Start menu shortcuts. Tests
  `python -m pytest pc/tests -q` (303). Repo public (MIT): https://github.com/mAgNiFiCeNtTaCo/TacoCam.
- Settings for Whatnot: back camera **1080p** (the user was asked to switch back from 4K), 30 fps, H.264,
  20 Mbps; PC output 1920x1080 @ 30, rotate 0 (OBS turns the source 90 degrees). Presets 1 Wide Table (0.5x)
  and 2 Close UP (1.6x, focus + colors held; exposure lock suggested), Ctrl+Alt+1/2; Ctrl+Alt+0 saves a clip
  to Videos\Taco Cam clips.
- Scanner feed (shared memory "TacoCamFeed2", CONTRACT section 8) feeds the Whatnot scanner, whose camera is set
  to "Taco Cam (direct, full quality)".
- OBS's stream output is Whatnot's required WHIP setup: leave it alone.
- Not possible on this phone's back camera: anti-flicker, exact focus/ISO/shutter/white balance ("manual" = hold).
- 2026-10-26: smooth zoom (Zoom speed, default 0.5 s), Pre-show check button + check when OBS goes live (beep
  if the picture stops while live), red status line naming why the phone camera paused. iPhone build 40406780074
  in `dist/TacoCam.ipa`.
- 2026-11-08: Preview turn (Output tab) stands the picture upright in the window only; set to 90, window restarted
  on the new code. OBS still gets 1920x1080 rotate 0.
- 2026-11-17: Android phone app (`android/`, Android 11+) and PC "Android (USB)" mode; a friend's copy
  `dist/TacoCam.zip` (`python pc/tools/build_portable.py`) with a Get started window and one-click OBS setup.
  Emulator test on GitHub passes; not yet tried on a real Android phone. PC tests 340.
- 2026-11-26: GitHub release v1.0 (pre-release, https://github.com/mAgNiFiCeNtTaCo/TacoCam/releases/tag/v1.0) with
  `TacoCam.zip` and the installer `TacoCam-Setup-1.0.exe` (Inno Setup, unsigned: SmartScreen warns once). README with
  icon, build badges, screenshots and a zoom demo clip; share picture uploaded. GitHub Support ticket sent for the
  old commits (awaiting reply). PC tests 354.
- 2026-11-28: OBS step offers NVIDIA (NVENC) or x264, with Re-apply after Whatnot's Update Profile; friend's copy rebuilt
  and re-uploaded to v1.0; README has a diagram, a zoom comparison and a picture per settings tab.
- 2026-11-29: iPhone focus fix (fresh focus on click and after each zoom change), build 46236838944 in
  `dist/TacoCam.ipa`, installed and confirmed working by the user (2026-11-29). Same day: first real Android phone
  (Samsung S20+) works; Android focus fix + 0.5x on Samsung; release v1.0 is now a full release and brings
  Microsoft's C++ runtime file (fresh PCs). PC tests 376.
- Open: confirm the turned preview by eye; test glide / pause reasons on the real phone; front camera /
  upright check (`docs/QA.md`); scanner card finding on a busy background (54 failed frames in Whatnot
  `data/debug` to tune against) if Test mode shows it's still unreliable.

## Log
### 2026-12-29: Apple Developer account, TestFlight, App Store submission, iPhone path in the friend's copy
- **Apple Developer Program** bought by the user (individual; approved 2026-12-29, so the seller name on the store is
  the user's legal name). App ID `com.tacogabs.tacocam` registered, app record "Taco Cam" created (Apple ID
  6853448717), App Store Connect API key "GitHub upload" (Admin) made. Repository secrets: APPLE_TEAM_ID,
  ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8 (the .p8 itself in `D:\DevTools\AuthKey_<id>.p8`, sent by the user with a
  one-off .bat; never opened here).
- **iPhone app App Store prep** (f1a31e0): `PrivacyInfo.xcprivacy` (no tracking, no data, UserDefaults CA92.1),
  `ITSAppUsesNonExemptEncryption = false` (pairing is HMAC only), `PRIVACY.md` (neither app ever connects to the
  internet: checked, no URLs in either app).
- **Upload workflow** `.github/workflows/ios-appstore.yml` (manual): newest Xcode on the runner, archive unsigned,
  `xcodebuild -exportArchive` with method app-store-connect + destination upload + the API key signs and uploads.
  What it took: (1) GitHub's Apple-chip Macs ("macos-15") were repeatedly not available for 15 min ("not acquired
  by Runner"): moved to `macos-15-intel`; (2) automatic signing during archive wanted a development profile ("Your
  team has no devices"): archive unsigned, sign in the export step; (3) Apple refused the iOS 18.5 SDK: uploads
  need Xcode 26+ (Xcode 27 from April 2027; Apple's ITMS-90725 warning email says so), the job now picks the newest
  Xcode (26.3). Build 4.1 uploaded (run 52449810731), installed by the user through TestFlight on an **iPhone 17 Pro
  Max** (iOS 27.2.1) and confirmed working with the PC (1080p at 60 fps over USB).
- **Store listing**: `docs/appstore/LISTING.md` (subtitle, description, keywords, URLs, reviewer notes; slop scan
  clean); `dist/appstore/copy-paste.html` (gitignored) gives each field a Copy button.
- **Review video** `dist/appstore/taco-cam-review-demo.mp4` (gitignored): 36 s of the Taco Cam window (PrintWindow
  frames) with the real phone picture, switching presets with Ctrl+Alt+1/2; preset left on Close UP as found.
- **Screenshots** (user chose the real table picture over the drawn test picture): two frames from a "Save last 30 s"
  clip (deleted afterwards), monitor blurred. The phone UI comes from the iOS Simulator: simulator-only demo mode
  (`DemoMode.swift`, `#if targetEnvironment(simulator)`, launch args -demo/-demoZoom/-demoSettings; lenses 0.5/1/4)
  and `.github/workflows/ios-screenshots.yml` shoot each screen on black, then white after a Darwin notification
  (`notifyutil -p com.tacogabs.tacocam.demo.white`) in the same launch; `ios/tools/appstore_shots.py` works out each
  pixel's see-through amount from the pair and lays the UI over the camera picture. Separate launches didn't match on
  the slow Intel simulator. App Store Connect wanted **1206x2622** ("iPhone with Dynamic Island, medium display"),
  not 6.9" 1320x2868. Files `dist/appstore/1-wide.png`, `2-close.png`, `3-settings.png`.
- **Submitted for review** 2026-12-29 00:10 (version 1.0, build 4.1, manual release; China mainland suggested to be
  left out: it needs a security assessment + AIGC filing). Status: Waiting for Review.
- **Friend's copy for iPhone users** (a63f236): Get started's phone step in iPhone mode says App Store, plug in,
  Trust, open Taco Cam (with the live status); without Apple's USB service it shows **Get Apple Devices** (Microsoft
  Store 9NP83LWLPZ9K, `app.APPLE_DEVICES_STORE`; `link.APPLE_SERVICE_MISSING`); Android mode offers **Use an iPhone**.
  Guide: iPhone in What you need, a Step 2 for iPhone, two iPhone troubleshooting entries. PC tests 378.
- **C++ runtime** (1db64df): Windows Update moved System32 to 14.52 while Python ships 14.51 vcruntime140; the build
  stopped by design. Now it copies System32's vcruntime140*.dll too (same version, Microsoft-signed).
- **Release v1.0 re-uploaded** (user's OK): zip 47983793..., installer 31c0ee94..., notes cover iPhones and say the
  iPhone app is with Apple for review.
- Open: Apple's review; on approval click Release This Version, then put the App Store link in README, release notes
  and `docs/INSTALL_IPHONE.md`; the regular `ios.yml` (sideload IPA) still builds with the runner's default Xcode.

### 2026-11-29 (evening): README update, TacoGuard handover, C++ runtime in the friend's copy
- **README** (ed92014): orange "download v1.0" badge (shields.io, latest release), a "Tested on" table (iPhone 11,
  Samsung S20+, Android 14 emulator), `docs/images/window-android.png` (pretend engine + test picture with the
  Samsung's caps 0.5x / 1x / 2x, script `shot_android.py` in the scratchpad), refocus after zoom in the features.
- **TacoGuard false alarm handed over** to the Antivirus session (antivirus-71) by cross-session message: Google's
  signed AdbWinApi.dll on MalwareBazaar's list; suggested a signature check before trusting hash-list hits. Nothing
  changed in that project from here. The Antivirus session fixed it (hash-list hits alone are only suspicious,
  validly signed files don't count) and installed it ~20:40; rescan of the current zip + installer: 0 suspicious,
  0 malware.
- **Missing C++ runtime** (b9d1b11), found when the user asked whether the installers bring everything: pyvirtualcam's
  `_native_windows_unity_capture` / `_native_windows_obs` import MSVCP140.dll, which the embeddable Python lacks;
  this PC has it in System32, so every test passed. On a PC without Microsoft's Visual C++ runtime, OBS would get no
  Taco Cam camera. `build_portable.py` now reads every bundled .dll/.pyd's import table (`pe_imports`, stdlib),
  copies missing runtime DLLs from System32 (`add_cpp_runtime`: signed by Microsoft, version <= Python's
  vcruntime140, 14.51.36247.0 here) and stops if any is still missing (`missing_cpp_runtime`). Checked: the
  unzipped copy loads msvcp140 / vcruntime140 / vcruntime140_1 from its own python folder. Unity Capture's DLLs
  and cv2 need no runtime; numpy brings its own renamed msvcp140. Tests: test_build_checks 15.
- **Release v1.0 re-uploaded** (user's OK): zip 9b3bdf7b..., installer 19e7db9d..., notes list the fix. VirusTotal
  was run on the previous files (0/63, 0/65); the new ones differ by the Microsoft-signed MSVCP140.dll.
- What a friend still installs: OBS Studio (guide step 1); Samsung's USB driver only if Windows doesn't.

### 2026-11-29: First real Android phone (Samsung S20+), Android focus + 0.5x, release v1.0 final
- **Real phone test** (user's Samsung Galaxy SM-G986U = S20+ 5G, Android 13), test copy `build/friend-test/`, the
  user's own window closed for it, Get started step 3 (OBS) skipped. Works: 1080p H.264, in 29-30 / out 30 fps,
  6.5-15.8 Mbps, RTT 2-3 ms, 0 dropped. The app installed itself over USB.
- **What got in the way first** (an hour): (1) Iriun Webcam was running its own older adb
  (`C:\Program Files (x86)\Iriun Webcam\adb.exe`); two adb versions shut each other's server down, so the phone
  flapped in `adb devices`. The user quit Iriun (left closed). (2) The real cause of the drops: the cable. Each
  session ended 20-30 ms after HELLO with adb "AdbUsbConnection: terminated (data) / read failed". An 80 MB
  `adb push` worked (29.8 MB/s), `adb pull` killed the link, so phone->PC traffic broke it. A back port gave
  "Device Descriptor Request Failed" (VID_0000 PID_0002). Another cable, back on the same Genesys USB 2.0 hub:
  push 84 MB/s, pull 101 MB/s, stable. adb's own log: `%TEMP%\adb*.log`.
- **Android focus** (fd1ece6): a click sent AF_TRIGGER_START in CONTINUOUS_VIDEO, which locks the lens at once
  until a cancel, so a click froze the focus. Now: AF mode AUTO + trigger (one scan), `watchScan` in liveCallback
  goes back to continuous once AF_STATE is locked (after an ACTIVE_SCAN or 0.4 s; 2.5 s cap); hold stays locked.
  After each zoom change `refocus` (glide + 0.35 s, debounced) scans the middle. The user confirmed on the Samsung.
- **0.5x on Samsung** (b8036b1, user chose it): every logical back camera has zoom range 1-8 and the 2.2 mm
  ultra-wide is camera id 2. `pickWide()` takes a back camera whose view (focal / sensor diagonal) is 0.3-0.8 of
  the main one when the main can't go below 1x; caps min_zoom = its scale (0.5); a zoom across 1x reopens the
  camera (about 1 s pause); only when the ultra-wide does the chosen resolution + fps. The user checked 0.5/1/2x.
- **PC warnings** (036d751): `adb.other_adb_programs()` (Toolhelp process list, identical adb copies skipped by
  SHA-256) -> "quit Iriun Webcam ... then unplug the phone and plug it in again"; 3 Android sessions in a row under
  3 s -> "try another USB cable ... not through a hub". Guide + README troubleshooting. Tests 374.
- **Installer popup during builds** (4158ec7, the user saw it several times): `NextButtonClick` also runs in a
  silent install and a plain MsgBox ignores /SUPPRESSMSGBOXES, so the build's used-folder refusal test showed
  "That folder already has other files in it" and waited for a click. Now SuppressibleMsgBox; test 17 s.
- **The user's settings**: their `settings.json` through the new `settings.sanitize`: identical (both presets,
  usb, encoder auto). Their window restarted on the new code at 19:44 (iPhone mode).
- **Release v1.0** (user's OK): zip c4e4f259... and installer dc8cbcb2... uploaded with `--clobber`, title "Taco Cam
  1.0 for Android", pre-release label removed, notes list the 2026-11-29 changes and the Samsung test (slop 0).
  GitHub Android CI green for fd1ece6 and b8036b1.
- **Virus scan of release v1.0** (user's OK): VirusTotal 0/65 for `TacoCam-Setup-1.0.exe` and 0/63 for
  `TacoCam.zip` (uploaded by the user). The user's TacoGuard (Antivirus project) flagged
  `platform-tools\AdbWinApi.dll` in the zip as "MalwareBazaar: known malware": a false alarm. It is Google's
  file (valid Google LLC signature, v2.0.0.0, sha256 c1d65303..., the same bytes as `D:\DevTools\Android\platform-tools`),
  VirusTotal 0/70; malware often bundles adb, so the clean file sits in sample collections. Everything else in
  the zip and the installer: clean.
- Resources 2026-11-29 19:49: Webcam 2 processes, CPU 159% of a core (5.0% of the PC), RAM 327 MB, disk 788 MB;
  whole PC CPU 25% of 32 threads, RAM 24.9 of 64 GB, GPU 38%.
### 2026-11-29: iPhone focus fix (fresh focus on click and after each zoom change)
- User: "webcam sometimes has issues focusing, sometimes it takes a bit for focus to work and sometimes it doesnt
  work at all". Both presets use Focus Auto (checked in settings.json), phone is the iPhone 11.
- **Cause 1, click did nothing**: `CameraController.focus(at:)` set the point and `.continuousAutoFocus`; when
  continuous is already on that often starts no new search. Now a click runs one `.autoFocus` scan at the point
  (`beginScan`), a watcher (`watchScan`, 0.1 s steps, waits for `isAdjustingFocus` up to 2.5 s) puts continuous
  back on when it is done, if Focus is still Auto. `applyNow` leaves a running scan alone (`focusScanning`).
- **Cause 2, slow after a zoom change** (Wide Table 0.5x -> Close UP 1.3x moves to the other lens): `refocus()` runs
  one scan on the middle after every zoom or camera change, glide + 0.35 s later (waits while the zoom still
  ramps; `refocusGen` makes a slider drag focus once at the end). With focus held (Manual on the combined camera)
  it focuses once more and holds that; before, it kept the focus of the lens it left.
- Not fixable: the iPhone 11's 0.5x (ultra-wide) lens has no autofocus, so close things stay soft at 0.5x. Said in
  the README (click line) and to the user. Android untouched: it already triggers AF on a click (AF_TRIGGER_START);
  it does not refocus after a zoom (continuous video AF, left as is).
- iPhone build 46236838944 green; `dist/TacoCam.ipa` is the new build, the old one kept as
  `dist/TacoCam-before-focus-2026-11-29.ipa`. Commit e9676e4 (pushed). CONTRACT FOCUS_POINT row updated. Slop check
  of the README lines: 0. The user installed it (iloader) and confirmed on 2026-11-29: "focus now works".
- Resources 2026-11-29 18:34: Webcam 2 processes, CPU 66% of a core (2.1% of the PC), RAM 336 MB, disk 794 MB;
  whole PC CPU 19% of 32 threads, RAM 24.8 of 64 GB, GPU 37%.
### 2026-11-28: Security fixes from the audit of 2026-11-28 (seven findings, by the Security_Agent_Audit session)
Owner: "fix webcam". Report: `Security_Agent_Audit/reports/2026-11-28-Webcam-2.md` (5 low, 2 info).
- **-01, the builder's Windows user name inside the zip and the installer** (584 files of release v1.0: pip's
  compiled `.pyc` files and three launcher programs). `pc/tools/build_portable.py`: pip runs with `--no-compile`,
  `site-packages/bin` is deleted, and `must_be_clean()` stops the build when any file holds this PC's user folder
  (as text or UTF-16); the zip test checks the unzipped copy again. The new zip has 1478 files (was 2062).
- **-05, the uninstaller deleted whole `pc` and `python` folders.** `pc/tacocam/__init__.py` sends Python's compiled
  files to ONE folder, `<Taco Cam>\tacocam-cache` (only in a copy that brings its own Python). `installer/TacoCam.iss`
  removes that folder and `pc\tacocam\__pycache__`, then folders only when empty, and the setup refuses a folder
  that already holds other files (the folder page and a silent install). The build tests both: uninstalling leaves
  nothing, and a folder with somebody's `python\keep.txt` is refused with the file still there.
- **-02, another app on an Android phone could keep the PC out.** `StreamServer.java`: no lock-out any more; a
  wrong code is answered after 1 s and closes only that connection; up to 8 unproven connections wait side by
  side (3 s each) and the first that proves the code becomes the PC. Three new tests in `StreamServerTest.java`.
  `CONTRACT.md` section 1 says so. The iPhone app is unchanged (its Wi-Fi lock-out is per address and Wi-Fi is off
  by default). versionCode 2, so the PC updates a phone that has the old app.
- **-03, the build's signer checks.** `must_be_signed` compares the signature's `O=` field exactly (`SIGNERS`),
  python.org's zip is compared with a known SHA-256 (`EMBED_SHA256`: a new Python version on this PC needs its
  line), the phone app is judged by the release key's fingerprint (`APK_CERT_SHA256`, public). `make_keystore.py`
  and `adb.py` never take a tool from the current folder, and a new key's password goes to keytool through its
  environment.
- **-04, OBS's remote control left without a password.** `obssetup._websocket` now also sets a password when the
  server was on with authentication off; the result carries `websocket_was_open` and the window says so.
- **-06 and -07**: the guide says what USB debugging allows and no longer says every program is signed;
  `.gitignore` covers `*keystore*.properties` and `*.p12`.
- Tests: 369 pass (`pc/tests/test_build_checks.py` is new, two more in `test_obssetup.py`); the Android unit tests
  pass in the Gradle build; zip test and installer test PASSED. All six proofs of the audit print safe.
- **Release v1.0 replaced** (the owner ran `gh release upload --clobber` and `gh release edit`, 2026-11-28): both
  files online are the clean rebuild (zip SHA-256 b76c1e4d..., Setup 195cb105..., equal to GitHub's digests) and
  the notes carry those two lines. GitHub's Android emulator run 46180296367 is green with the new phone app.
  The running Taco Cam window keeps its old code until it is next restarted (only the Get started OBS step and
  the adb fallback changed there).

### 2026-11-28: Encoder choice (x264 / NVENC), friend's copy rebuilt, README visuals
- **iPhone not answering** (11:50-11:55): the window saw the iPhone on USB but the app refused the connection; the
  user swiped Taco Cam closed and reopened it, connected 11:55:21. Not the 7-day expiry.
- **Stream encoder choice** (asked by the Random Questions session for the user, 2e777cd + 017f5f2): Get started's
  "Set up OBS" offers NVIDIA (NVENC) or Standard (x264). `obssetup.ENCODERS`: x264 = the Whatnot setup as before;
  nvenc = `obs_nvenc_h264_tex` + {CBR 3500, keyint 2, preset2 p5, tune hq, multipass qres, main, bf 0, no
  lookahead, psycho_aq}. `has_nvidia()` = an NVIDIA name under the display-adapter registry class +
  `System32\nvEncodeAPI64.dll` (finds the RTX 3080 Ti here); NVIDIA is shown and picked only on such a PC.
  "Re-apply NVIDIA settings" (`apply_encoder`) rewrites the active profile after Whatnot's Update Profile: OBS
  closed, basic.ini + streamEncoder.json backed up, service.json never touched. Whatnot's profile is in OBS's Simple
  output mode, which has no NVENC keyframe setting (its 2 s keyframe is in the x264-only x264Settings; NVENC would
  default to ~8 s), so Re-apply moves it to Advanced with Opus, its VBitrate (capped 8500) and ABitrate. Key names
  checked in the installed OBS (obs64.exe, obs-webrtc forces bf=0). The user's own OBS untouched (Random Questions
  fixes it). Guide and CLAUDE.md rule updated. Tests 354.
- **Friend's copy rebuilt** (user's "rebuild"): zip + installer PASS, uploaded over v1.0 with `gh release upload
  --clobber` (worked this time), notes updated; zip 0994cc72..., installer 2087922a...; GitHub's digests match.
  Test copy `build/friend-test/` refreshed with it.
- **README visuals** (bac8f08): how-it-works diagram (light + dark SVG in `<picture>`), 0.5x vs 1.6x still from the
  user's clip (`compare.jpg`), a picture in each settings tab's fold-out, the Pre-show check, Get started with the
  encoder choice. Made with a pretend engine. A screen grab caught the user's real camera window on top and was
  thrown away; captures now use PrintWindow (scratch `winshot.py`), which can't show other windows. Slop check: 0.
- Resources 2026-11-28 12:42: Webcam 2 processes, CPU 194% of a core (6.0% of the PC), RAM 337 MB, disk 816 MB;
  whole PC CPU 24% of 32 threads, RAM 31.8 of 64 GB, GPU 34%.
- 2026-11-26: demo zoom clip in the README (`docs/images/zoom.webp`, 9 s animated WebP, 360 px, 3.8 MB, cut with ffmpeg
  from the user's own Ctrl+Alt+0 clip `Videos\Taco Cam clips\Taco Cam 2026-11-26 13-40-31.mp4`, seconds 21.5-30.5;
  GIF was 6-7.5 MB, so WebP). The PC monitor in the shot is unreadable at that size. Slop check third pass: 0 hits.
  Commit 9cc4d2a.
- 2026-11-26: the user uploaded `docs/images/social-preview.png` as the repo's share picture (GraphQL
  `usesCustomOpenGraphImage` true).
- 2026-11-26: the user's own window was restarted by the user at 13:37 (for the clip), so it now runs the current code.
- Android phone test: `build/friend-test/Taco Cam/` refreshed from today's `dist/TacoCam.zip`; steps given (USB
  debugging, close the user's own window when not live, plug in, Allow). Not run yet: on 2026-11-28 adb lists no
  phone and the test copy has no log. Next: the user reports brand/model, then `adb devices` check, then Start Taco Cam
  in the test folder (skip Get started step 3).
- Resources 2026-11-28 11:51: Webcam 2 processes, CPU 65% of a core (2.0% of the PC), RAM 135 MB, disk 815 MB; whole
  PC CPU 10% of 32 threads, RAM 30.2 of 64 GB, GPU 32%.

### 2026-11-26: GitHub page, Windows installer, release v1.0, Support request
- **GitHub page** (badd4ef): README with the app icon, the two live build badges (iPhone, Android), a window
  screenshot and the Get started screenshot (`docs/images/`, made with a pretend engine and a test picture, never the
  real camera), a "What it does" list, Android 11+ in the requirements, the six settings tables folded. Repo
  description and topics set, empty Projects tab turned off. Social preview picture made
  (`docs/images/social-preview.png`, 1280x640); GitHub only takes it by upload on the website: the user's to do.
- **Windows installer** (b4b1808): `installer/TacoCam.iss` (Inno Setup 6, per-user, no admin, Start menu + optional
  desktop icon, keeps the friend's settings.json on update, uninstaller removes everything it put there, removes the
  Startup shortcut only if it points into its own folder, asks before removing the camera, default No).
  `pc/tools/build_portable.py` now builds and tests both: zip PASS; installer PASS (silent install, start, connect to
  a test phone, silent uninstall, nothing left; the user's own shortcuts untouched). `--no-installer` skips it.
  Unsigned, so SmartScreen says "Windows protected your PC" once; the guide, README and release notes say so and how
  to get past it. The zip has no such warning.
- **Bug fixed**: on a friend's copy "Open Taco Cam when I log in" pointed at the wrong Python (the embedded copy is
  now detected by its `python3*._pth` file, `shortcuts.pythonw()`). 3 new tests; 343 pass.
- **Release v1.0** published 2026-11-26 as a pre-release (the user ran `gh release create` after the auto-mode check
  blocked it): both files uploaded, GitHub's SHA-256 matches the local builds (zip fe445cc2..., installer
  cc9ef505...). Pre-release until a real Android phone has worked.
- **GitHub Support** ticket sent 2026-11-26 by the user (form: Repository features > Branches, then the ticket page)
  asking to purge the old commits 99059ad, 2eec4af, 182a8ae, 7f2b8de (all still reachable on 2026-11-26). The
  "Deletes" option is for deleting the whole repo: never pick it for this. When Support replies, check with
  `gh api repos/mAgNiFiCeNtTaCo/TacoCam/commits/99059ad` (404 = gone).
- Slop check (AI_SlopAgent `reports/2026-11-26-Webcam.md`, two passes): 4 static badges removed, two slogan labels
  made plain; release notes and installer text clean.
- Later the same day: demo zoom clip in the README (`docs/images/zoom.webp`, 9 s from the user's Ctrl+Alt+0 clip,
  9cc4d2a); social preview picture uploaded by the user (GitHub confirms a custom picture).
- Still open: real Android phone test (`build/friend-test/`), antivirus check, restarting the user's own window on the new code (ask first).
- Resources 2026-11-26 13:24: Webcam 0 processes (window not running at that moment), disk 808 MB; whole PC CPU 6% of
  32 threads, RAM 26.8 of 64 GB, GPU 30%.

### 2026-11-23: Real Android phone test set up (not run yet)
- 2026-11-18: the user has an Android phone to test with. `dist/TacoCam.zip` unzipped to
  `build/friend-test/Taco Cam/` (gitignored) so the test uses exactly the friend's copy, with its own settings.json
  (the user's settings and OBS untouched). Steps given: Build number x7 + USB debugging, close the user's own window
  (not while live), Start Taco Cam, Get started steps 1-2, **skip step 3** (it would switch the user's OBS to the
  friend's profile; test it separately without touching their OBS).
- 2026-11-23: not started yet (no log in the test folder, settings unchanged). The user's own window still runs the
  code from 2026-11-16, before Android; restarting it after the test picks up the new code.
- To report back: phone brand/model, whether the picture shows, what the window said if stuck, whether 0.5x is wide.
- Side job 2026-11-18 (another project, no code): `Network_Setup` set to Opus (`.claude/settings.json`).
- Resources 2026-11-23 00:50: Webcam 2 processes, CPU 71% of a core (2.2% of the PC), RAM 126 MB, GPU 0%; whole PC
  CPU 20% of 32 threads, RAM 25.4 of 64 GB, GPU 34%.

### 2026-11-17: Android phone app + a friend's copy (TacoCam.zip)
- The user's ask: "build this out same as we did for OBS Doctor": a copy a friend can install without virus /
  unsafe-program warnings, with the user's profile built in, for an Android phone connected and installed in one
  click. Choices (asked): Taco Cam + OBS setup, phone brand unknown (all brands), a zip like OBS Doctor.
- **Android app** (`android/`, plain Java, Camera2 + MediaCodec, minSdk 30, AGP 9.4.1, Gradle 9.8.2): same protocol
  as the iPhone (CONTRACT), widest camera for 0.5x, SPS/PPS before every keyframe, no B-frames. Server on the phone's
  loopback only and pairing always on; the code is written to the app's own folder where only `adb shell` can read it.
  16 unit tests. Release key `D:\DevTools\tacocam-release.jks` + `tacocam-keystore.properties` (secrets, never
  committed; back them up, or updates won't install over the friend's copy).
- **PC "Android (USB)" mode** (`pc/tacocam/adb.py`, `link.py`): finds the phone with adb, installs or updates the app
  (`install -r -g`), grants the camera, opens it, reads the code and forwards the port. Waiting cards and pre-show
  check words say "phone"/Android.
- **Get started window** (`app.py`, opens by itself on a friend's copy): install camera, connect phone, set up OBS.
  **`obssetup.py`**: with OBS closed, writes the "Taco Cam Whatnot" profile (1080x1920, x264 CBR 3500, keyframe 2 s,
  veryfast/zerolatency, no B-frames, Opus, WHIP service with no key) and scene (Taco Cam turned 90 + mic), switches
  OBS to them, turns obs-websocket on with a new password if it was off; backs up replaced files. Never reads
  service.json. The user's own OBS was not touched.
- **`pc/tools/build_portable.py`** -> `dist/TacoCam.zip` (117.7 MB): python.org's signed embeddable Python 3.14.7 +
  tkinter, the packages, Google's adb, the release-signed APK, `friend_settings.json`, `Start Taco Cam.cmd`, the guide
  `docs/How to set up Taco Cam.html`. No new .exe; every program's signature is checked; the unzipped copy is tested.
- Friend's settings: 1080p, 30 fps (not the user's 60: unknown PC), H.264 16 Mbps, auto white balance, presets Wide
  Table 0.5x and Close UP 1.6x.
- **Tests:** GitHub `android.yml` builds the app and runs an emulator end to end (install, connect with pairing,
  720p H.264 decoded, zoom round trip): PASS, final run 44171623445. PC tests 340 pass; zip test PASSED.
  `/slop-check Webcam diff`: 0 scanner hits, 2 spots fixed by reading (AI_SlopAgent/reports/2026-11-17-Webcam.md).
- Bugs on the way: unquoted colon in a workflow step name (0 s failure, adbfec3); `_tkinter` needed libtommath.dll +
  zlib1.dll; gradlew.bat needs its full path (NoDefaultCurrentDirectoryInExePath); no local emulator (no hardware
  acceleration here), so the emulator runs only on GitHub.
- Commits 4470c6d, adbfec3, 88e37f7, pushed.
- Side jobs for the user (other projects, no code changed): Claude Code model set to Opus for `Random Questions` and
  `BabyG_Discord` (`.claude/settings.json` in each, `"model": "opus"`; the user default stays Fable).
- Resources 2026-11-18 00:12: Webcam 2 processes, CPU 60% of a core (1.9% of the PC), RAM 339 MB, GPU 0%; whole PC
  CPU 6% of 32 threads, RAM 23.9 of 64 GB, GPU 25%.
- Open: a real Android phone (brand unknown; Samsung may need its USB driver); an antivirus scan of the zip (Defender
  is off on this PC; VirusTotal only with the user's OK, it shares the file); the friend's OBS version and Whatnot
  "Update Profile" flow.

### 2026-11-11: USB only by default, Wi-Fi with a pairing code (security fix)
- Done by a Security_Agent_Audit session (1b98f3aa, fix round for the 2026-10-28 audit), on the user's "do it";
  logged here by the Webcam session. Commit a13b7a6, pushed; iPhone build GitHub run 43106745840 green (Swift
  compiled, unit tests pass). Findings: WEBCAM-20261028-02 and -05 fixed, -01 (high) and -04 partly fixed (until seen
  on the phone), -03 open (GitHub Support request for the old commits, the user's to send).
- Phone (`StreamServer.swift`, `Protocol.swift`, `AppModel.swift`, `SettingsView.swift`): a connection from the phone's
  own loopback address (the USB cable) is let in as before; anything else is refused unless Settings > Wi-Fi > "Allow
  Wi-Fi connections" is on, and then has to prove a 16-character code shown on the phone (HMAC-SHA256 challenge both
  ways, 5 wrong codes = 60 s wait). A connected PC is no longer pushed out by a new connection. Bonjour advertisement
  removed (Info.plist). CONTRACT sections 1 and 2.
- PC: Phone tab "Pairing code" box (`pc.wifi_code`); no Wi-Fi connection without a code, and the device must prove the
  code back (`link.py`, `protocol.py`). fake_phone takes `code=` (None = USB-like) and refuses a second PC.
- Camera install / uninstall scripts copy the two Unity Capture DLLs to Program Files, check their SHA-256 and register
  them from there. `ios.yml` pins its actions to commit ids and XcodeGen to a checked download.
- `/slop-check Webcam diff` (by that session): 0 scanner hits, four stale doc lines fixed.
- New `dist/TacoCam.ipa`; the last build before this change is kept as `dist/TacoCam-old-before-2026-11-11.ipa`
  (reinstall it if USB fails with the new one).
- Checked by this session: PC tests 317 pass (2026-11-11).
- Resources 2026-11-11 16:21 (OBS open, window on the 2026-11-08 code): Webcam 2 processes, CPU 184% of a core (5.7% of
  the PC), RAM 324 MB, GPU 0%; whole PC CPU 22% of 32 threads, RAM 29.1 of 64 GB, GPU 33%.
- Open (the user's): install the new IPA and run docs/QA.md "Who may connect" once, not right before a show (the
  Swift was never run on a phone); restart the Taco Cam window (still running the code from 2026-11-08); run the new
  "Install Taco Cam camera.bat" as admin with OBS closed; GitHub Support request for the old commits.

### 2026-11-10: Whatnot page showed the camera, not the OBS stream
- During a Testing show the Whatnot dashboard player showed the plain sideways Taco Cam picture, center-cropped,
  with no overlays. OBS was fine (program scene "Live" upright, sending 1080x1920 @ 60, 0 skipped frames; read
  only over the websocket while live). `tasklist /m UnityCaptureFilter64.dll` listed opera.exe: the Whatnot tab
  was using the Taco Cam camera directly.
- Fix (user, confirmed working): block Camera for whatnot.com in Opera and reload. No code change.
- Checked first: Taco Cam's window (Preview turn 90) and OBS's program scene showed the same upright picture
  (window captured with PrintWindow, OBS with GetSourceScreenshot), so the turn added 2026-11-08 is right.
- User then asked for the border and side sprites to show on viewers' phones, with a placement slider. That is
  Whatnot_Borders' work (its `phoneview` setting from 2026-11-10 already moves the sprites 110 px in; the frame
  lines stay at the edge and the margin is fixed). User: "we will handle this in correct project folder".
  Nothing changed there from this session.
- Resources 2026-11-10 01:20 (OBS live, Whatnot Testing show): Webcam 2 processes, CPU 208% of a core (6.5% of
  the PC), RAM 285 MB, GPU 0%; whole PC CPU 31% of 32 threads, RAM 26.2 of 64 GB, GPU 61%.

### 2026-11-08: Preview turn (window only)
- **Asked for**: the picture upright in the Taco Cam window without changing what OBS gets.
- **New setting `pc.preview_turn`** (0 | 90 | 180 | 270 clockwise, default 0; Output (OBS) tab "Preview turn"). The turn
  happens only in `App.draw_preview` (`turn_image`), so the 1920x1080 rotate-0 output, clips and the scanner feed are
  untouched. Value for this setup is 90: the saved OBS scenes (Whatnot_2, Whatnot_New; scene "Live") hold the Taco Cam
  source at rot 90.0.
- Click-to-focus on a turned picture is mapped back to the output (`preview_to_output`, `_img_turn`). The "waiting" card
  isn't turned, so its text stays readable (`Engine.preview_is_card`).
- Decided against: an "auto" turn from the phone's orientation hint. OBS's turn is a fixed 90, and the hint would be
  wrong for an overhead or flat phone mount.
- Tests: 303 pass (8 new: turn direction, click mapping at each turn, window-only update, card flag on the engine, plus the
  control round trip). `/slop-check Webcam diff`: 1 phrase fixed in the README row ("as before"), 3 CODE-001 false alarms
  on older code (`AI_SlopAgent/reports/2026-11-08-Webcam.md`).
- Window restarted on the new code at 19:39 on 2026-11-08 (not by this session) and `settings.json` holds
  `preview_turn` 90, rotate 0, output 1920x1080. Not yet confirmed by eye with the real phone picture.
- iPhone: the user reinstalled the expired app on 2026-11-08 and got iOS's "Untrusted Developer" alert; the fix is
  Settings > General > VPN & Device Management > Trust. Not checked which build went on the phone.
- Resources 2026-11-08 21:15 (OBS closed): Webcam 2 processes, CPU 181% of a core (5.7% of the PC), RAM 243 MB, GPU 0%,
  disk 4 MB; whole PC CPU 22% of 32 threads, RAM 38.8 of 64 GB.
- Open: confirm the turned preview looks right and click-to-focus lands where clicked; glide and pause reasons on the real
  phone if the new IPA is the one installed.

### 2026-10-26: Smooth zoom, pre-show check, phone pause reasons
- **Smooth zoom** (iPhone + PC): new phone setting `zoom_glide_s` (0..3 s, PC default 0.5, Camera tab "Zoom speed":
  Instant / Smooth / Slow / Very slow). The phone ramps with `ramp(toVideoZoomFactor:withRate:)`, rate =
  log2(to/from) / seconds; a camera switch or a stopped camera jumps. Holds of a preset (focus once / freeze
  brightness / colors on the combined back camera) wait until the glide ends (started halfway they would lock on
  the lens being left); AppModel applies once more glide + 0.15 s later. Applies to every zoom change (presets,
  zoom buttons, wheel, slider), not only presets.
- **Pause reasons**: STATE `interrupted` ("background" | "other_app" | "split_screen" | "too_hot" | "other") from
  AVCaptureSession interruption notifications; the phone clears it itself on its 2 s heartbeat when the session
  runs again (iOS doesn't always post "interruption ended"). PC: red "Phone: ..." line in the status bar; phone
  screen shows it too. The PC counts a pause only while no picture arrives (fps_in < 1), so a stale flag can't
  raise alarms.
- **Pre-show check** (`pc/tacocam/precheck.py`, pure; window in `app.py`): button under the picture; lists USB,
  picture coming in, 1080p, charging, heat, iPhone app days left, Taco Cam camera, OBS output 1920x1080 turn 0,
  scanner reading, Dim tip, Do Not Disturb reminder; refreshes every second while open. Runs by itself when OBS
  starts streaming (`pc.check_on_live`, Extras tab, default on): all good = a note, problems = window + beep.
  While live it beeps once when the picture is gone for 3 s (LOST_ALERT_S).
- `obsfollow.py` also polls `GetStreamStatus` (read-only); the watcher now runs for Follow OBS **or** the live
  check, and presets follow scenes only with Follow OBS on (changed `test_window_follows_obs_scene`). Checked
  against the real OBS: websocket on, outputActive False, scene "Scene".
- Tests: 295 pass (11 new in `test_showready.py`, zoom_glide_s round trip in test_engine_e2e). conftest swaps
  `app.ObsFollower` for `QuietObs` so test windows never talk to the real OBS. Fake phone: `zoom_glide_s`,
  `interrupted` + `set_interrupted()`, console `pause [reason]` / `resume`.
- iPhone build: GitHub run 40406780074 green; new `dist/TacoCam.ipa` downloaded (old one kept as
  `dist/TacoCam-previous.ipa`). Not yet installed on the phone; the PC window still runs the old code until it
  is restarted (not restarted: OBS might be live).
- Decided against: an "interrupted" card on the OBS output (viewers would see it; the normal waiting card shows
  after 3 s as before); a separate zoom speed for the phone-screen pinch.
- Same session, outside the project: a `fixterm` command (`%USERPROFILE%\.local\bin\fixterm.cmd`) + user skill
  `/fix-terminal` for terminals that type mouse codes after a crashed TUI (shared lesson in the brain).
- Open: install the new IPA with iloader (also renews the 7 days; the current copy expires ~2026-11-01), restart
  the window, then check on the real phone that the glide looks smooth and that FaceTime shows "Another app ...".

### 2026-10-25 (late): clips, start with Windows, battery warning, scanner feed
- **Save-the-hit clips** (`clips.py`): ring buffer of the phone's own H.264/HEVC packets (65 s, 400 MB cap), MP4
  without re-encoding, upright via the tkhd display matrix (bytes taken from ffmpeg's `-display_rotation`);
  Ctrl+Alt+0 / Save button; Extras tab (15/30/60 s, turn). Live test: 30 s, 908 frames, upright. HEVC clips use
  the "hev1" tag: PyAV 19 writes undecodable "hvc1" files from these packets (ffmpeg's own remux works).
- **Start with Windows**: `shortcuts.py` (COM code moved from `tools/make_shortcuts.py`) makes a Startup shortcut
  with `--minimized`; turned on for the user. **Battery warning**: orange <30% / red <15% when not charging,
  "charger unplugged" message.
- **Scanner feed** (`framefeed.py`, CONTRACT section 8): v1 (one slot, RGB) gave the scanner ~20 pictures/s,
  reading in place dropped to 5/s (reads collided with writes). v2: two slots, Taco Cam stores BGR already upright,
  readers only copy: 25 pictures/s at 4K. Tests use their own feed name (TACOCAM_FEED_NAME) so they never touch
  the running Taco Cam's feed.
- **4K was a mistake for the scanner**: its card finder works in pixels tuned at 1080p (DETECT_MAX effectively
  off) and cards are read at 420x612: on tonight's failed frames it found 0/12 at 4K vs 4/12 at 1080p, 2.5x
  slower. The scanner now shrinks to 1080p; the phone should stay at 1080p. Remaining misses: a very sparkly
  card in front of a busy background (cases, top-loaders, packs) and the easel ledge hiding the bottom edge.
- A bash heredoc wrote real NUL bytes into `clips.py` (rb"\x00..." became binary): fixed with a Write-tool script;
  all later patches were script files (the shared CLAUDE.md rule).
- Whatnot project (with the user's OK): "Taco Cam (direct, full quality)" camera, Card Scanner desktop shortcut
  + icon; see its PROGRESS.md.

### 2026-10-25 (evening): Public repo, own icon, presets, expiry warning, back-camera holds
- Repo made **public** with an MIT license; history rewritten first to replace the Windows user path in
  `specs/*.md` with `%APPDATA%` (old build run deleted; old commit 99059ad may stay reachable by SHA).
- Window icon: Windows grouped the Tk window with other pythonw apps (BabyG panel's gabsugc icon). Fixed with
  AppUserModelID `TacoCam.PC` + `pc/tacocam/assets/taco-cam.ico` (drawn by `pc/tools/make_icon.py`). Using
  `iconbitmap` and `iconphoto` together gave a blank icon (tested), so only `iconbitmap`.
- `pc/tools/make_shortcuts.py`: Desktop + Start menu shortcuts carrying the same AppUserModelID (plain COM via
  ctypes, no pywin32), so a pinned shortcut and the window share one taskbar button.
- Presets (`pc/tacocam/presets.py`, Presets tab, buttons under the preview): picture settings only (zoom,
  focus, exposure, colors, light, anti-flicker), lock boxes use the phone's new STATE `live` values, global
  Ctrl+Alt+1..9 (`hotkeys.py`, RegisterHotKey thread), optional Follow OBS (`obsfollow.py` polls
  GetCurrentProgramScene once a second via `obsws.py`, copied from Whatnot; read-only; tested against the real
  OBS: scene "Scene").
- iPhone: STATE `app_expires` (from embedded.mobileprovision) + phone-screen warning; STATE `live`;
  `anti_flicker` (fixed flicker-safe shutter, ISO steered from the meter). CONTRACT.md updated.
- Found on the real phone: the back camera (Dual Wide virtual device) refuses a lens position, custom exposure
  and custom white-balance gains, so locks and anti-flicker were refused. Fix: "manual" falls back to holding
  (one-shot autofocus on the middle, then locked; exposure / white balance locked); caps flags `focus_lock`,
  `exposure_manual`, `wb_manual`, `anti_flicker`; the PC greys out what can't work. Verified: no refusals, close-up
  frame sharp in the middle. Anti-flicker on this back camera would need single-lens mode (lens-switch pause):
  not built, only if the user sees flicker.
- Fixed the focus distance tip (lens position 0 = closest). 262 tests. `docs/INSTALL_IPHONE.md` now iloader.
- Open: front camera + upright check; anti-flicker via single-lens mode only if flicker shows up.

### 2026-10-25: Team build, first iPhone build, first real-phone run
- Nodeterm team (orchestrator + iPhone, PC engine, PC app stations; details in `WORKFLOW.md`) wrote
  `CONTRACT.md`, the iPhone app (`ios/`), the engine + fake phone + virtual camera (`pc/tacocam`,
  `pc/tools/fake_phone.py`, `pc/vcam/`) and the window (`app.py`, `README.md`). The user ran the vcam
  install script; the engine station proved the "Taco Cam" camera bit-exact with ffmpeg.
- The iPhone station stopped at the push: GitHub refused `.github/workflows/ios.yml` because the gh login
  lacked the `workflow` scope. Fixed by the user with `gh auth refresh -h github.com -s workflow`.
- Checker work (the Checker station never started; done in session 24137721): line-by-line Swift vs
  contract/PC check, all matched (`docs/QA.md`). Four iOS fixes before the first build: `inputPriority`
  session preset so the chosen format sticks; AVCaptureSession notification names as raw strings (Swift
  spellings differ between SDKs); iOS 16 front-camera rotation uses the same table as the back camera;
  screen stays awake whenever the app is open.
- First GitHub build green in under a minute; IPA downloaded. Sideloadly failed with -80046 (Apple-side
  change, affects all Sideloadly users since 2026-10-21); iloader v2.4.0 (official GitHub release, SHA-256
  checked, saved in `Downloads\iloader`) worked. A free Apple ID that isn't signed in on the phone is fine;
  Developer Mode must be on.
- Real phone: HELLO/STATE correct (iPhone 11, Back Dual Wide Camera, zoom 0.5-5, lenses [0.5, 1]).
- 4K lag explained (measured on this PC): 4K portrait **output** costs ~30 ms/frame (rotation 23 ms), too slow
  for 60 fps; 1080x1920 output is ~6 ms (13 ms from a 4K phone picture). No 2K: iPhone cameras only offer
  720p/1080p/4K at 16:9, and 2K gains nothing on a 1080x1920 canvas. Decided not to add it.
- Frame-rate "reverting to 60" was the user's own clicks; the phone obeys SET fps immediately (tested). Added
  `pc/tests/test_app_phone_memory.py`: saved PC settings beat the phone's remembered values on connect.
- Decided against changing OBS (NVENC, 6000 kbps): Whatnot's Show Tools applies required settings, and
  Amazon IVS disconnects streams with B-frames (NVENC default). Upload measured ~71 Mbps.
- One full test run had a MemoryError in Pillow's Tk image code (`test_app_real.py`); the file passed 3 runs
  alone. Watch for it.
- GitHub repo made **public** at the user's request (MIT license). Before that, history was rewritten to replace
  the Windows user path in `specs/*.md` with `%APPDATA%` (backup bundle kept in the session scratchpad only),
  force-pushed, and the old build run deleted. Mac build minutes are free for public repos.
- Open: check upright picture with the phone held upright, front camera and the rest of `docs/QA.md`;
  reinstall with iloader every 7 days; update `docs/INSTALL_IPHONE.md` to iloader (still says Sideloadly).
