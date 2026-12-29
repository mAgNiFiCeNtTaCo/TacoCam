"""Connection to the phone (CONTRACT sections 1 and 2): finds it, connects, keeps it alive, reconnects forever.

usb:  first USB iPhone that usbmuxd lists, its port 47777 (refused = status "no_app", retry every 1 s).
wifi: TCP to host:47777 ("host:port" also accepted, used by tests and the fake phone on another port).
android: first Android phone adb sees over USB (adb.py): installs / updates the Taco Cam app on it, opens it, reads
      its pairing code over the cable and connects through `adb forward`; every connection proves the code.
Handshake: PC HELLO -> phone HELLO + STATE -> PC sends one SET with all phone settings -> VIDEO.
PING every 1 s; nothing from the phone for 5 s = dead, reconnect.
Pairing (CONTRACT section 2): over Wi-Fi the phone answers the PC's HELLO with an AUTH challenge; the PC proves the
pairing code, the phone proves it back, and only then is its HELLO (or anything else it sends) accepted. A Wi-Fi
address that is not this PC itself is never trusted without that proof.

Callbacks (all called on the link's reader thread, keep them quick):
  on_hello(dict), on_state(dict), on_video(flags, pts_us, data, nbytes), on_log(str),
  on_connected(), on_disconnected(), get_phone_settings() -> dict (full phone settings for the first SET)
"""
import hmac
import ipaddress
import queue
import select
import socket
import struct
import threading
import time

from . import adb as adbmod
from . import protocol, usbmux

PING_INTERVAL = 1.0
DEAD_AFTER = 5.0
RETRY = 1.0
PAIR_RETRY = 30.0     # after a failed pairing: wait this long (or for new settings) before trying again
ANDROID_PAIR_RETRY = 2.0   # Android: the code is read again over the cable, so try again soon

NEED_CODE = "Wi-Fi needs the pairing code: on the iPhone open Taco Cam > Settings > Wi-Fi, and type the code here"
ANDROID_PLUG = ("Plug the Android phone into this PC with a USB cable. First time: switch on USB debugging "
                "(see the Phone tab)")
ANDROID_ALLOW = "On the phone, tap Allow on \"Allow USB debugging?\" (tick \"Always allow from this computer\")"
# Windows talks to an iPhone over USB only through Apple's service (Apple Devices or iTunes); app.py's Get
# started window looks for this text.
APPLE_SERVICE_MISSING = ("Apple Mobile Device Service is not running (install Apple Devices or iTunes)")
ANDROID_DROPS = ("The phone keeps dropping off right after connecting: try another USB cable (one that copies files), "
                 "plugged straight into the PC, not through a hub")
QUICK_DROP = 3.0       # an Android session shorter than this counts as a drop; 3 in a row -> ANDROID_DROPS


def other_adb_text(names):
    who = " and ".join(names)
    return (f"{who} also talks to Android phones and keeps pushing Taco Cam's connection out: quit {who} (by the "
            f"clock: right-click its icon > Quit), then unplug the phone and plug it in again")


ANDROID_NOT_READY = ("The phone is plugged in but not ready: unplug it and plug it in again, and set the USB mode "
                     "to \"File transfer\" if the phone asks")


class PairingFailed(Exception):
    """The other side did not prove the pairing code (or refused ours): drop the connection."""


def needs_pairing(host):
    """Wi-Fi to anything but this PC itself (the test phone on 127.0.0.1) must prove the pairing code."""
    try:
        return not ipaddress.ip_address((host or "").strip()).is_loopback
    except ValueError:
        return True


def split_host(text, default_port=protocol.PORT):
    text = (text or "").strip()
    if not text:
        return "", default_port
    if text.startswith("["):                       # [ipv6]:port
        host, _, rest = text[1:].partition("]")
        port = rest[1:] if rest.startswith(":") else ""
    elif text.count(":") == 1:
        host, port = text.split(":")
    else:
        host, port = text, ""
    try:
        port = int(port) if port else default_port
    except ValueError:
        port = default_port
    return host.strip(), port


class Link:
    def __init__(self, connect="usb", wifi_host="", port=protocol.PORT, usbmux_address=None,
                 log=None, wifi_code="", adb=None, **callbacks):
        self._lock = threading.Lock()
        self._connect = connect
        self._wifi_host = wifi_host
        self._wifi_code = wifi_code or ""
        self.port = port
        self.usbmux_address = usbmux_address
        self.log = log or (lambda s: None)
        self.cb = callbacks
        self._stop = threading.Event()
        self._retarget = threading.Event()
        self._thread = None
        self._sock = None
        self._out = None                 # queue of bytes for the writer thread, per session
        # status (read by the engine)
        self.state = "searching"
        self.transport = None
        self.device_name = None
        self.error = None
        self.rtt_ms = None
        self.hello = None
        self._last_logged = None
        self._adb = adb                  # adb.Adb (tests pass a fake); made on first use
        self._checked = set()            # Android phones whose app version was checked since they were plugged in
        self._quick_drops = 0            # Android sessions in a row that ended within QUICK_DROP seconds

    # -- public ----------------------------------------------------------------------------------
    def start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="tacocam-link", daemon=True)
        self._thread.start()
        return self

    def signal_stop(self):
        """Ask the thread to end (closes the socket) without waiting for it."""
        self._stop.set()
        self._retarget.set()
        self._close_sock()

    def stop(self, timeout=1.5):
        self.signal_stop()
        if self._thread is not None:
            self._thread.join(timeout)
            self._thread = None

    def set_target(self, connect=None, wifi_host=None, wifi_code=None):
        """Change usb/wifi, the phone address or the pairing code: drops the current connection and reconnects."""
        with self._lock:
            changed = False
            if connect is not None and connect != self._connect:
                self._connect, changed = connect, True
            if wifi_host is not None and wifi_host != self._wifi_host:
                self._wifi_host = wifi_host
                changed = changed or self._connect == "wifi"
            if wifi_code is not None and wifi_code != self._wifi_code:
                self._wifi_code = wifi_code
                changed = changed or self._connect == "wifi"
        if changed:
            self._retarget.set()
            self._close_sock()

    def send(self, mtype, payload=b""):
        """Queue one message for the phone. Returns False when not connected (nothing sent)."""
        out = self._out
        if out is None or self.state != "connected":
            return False
        out.put(protocol.encode(mtype, payload))
        return True

    def send_json(self, mtype, obj):
        out = self._out
        if out is None or self.state != "connected":
            return False
        out.put(protocol.encode_json(mtype, obj))
        return True

    def send_set(self, phone_settings):
        return self.send_json(protocol.SET, phone_settings)

    def send_keyframe(self):
        return self.send(protocol.KEYFRAME)

    def send_focus(self, x, y):
        return self.send_json(protocol.FOCUS_POINT, {"x": round(float(x), 5), "y": round(float(y), 5)})

    # -- internals -------------------------------------------------------------------------------
    def _call(self, name, *args):
        fn = self.cb.get(name)
        if fn is not None:
            try:
                return fn(*args)
            except Exception as e:  # a callback bug must not kill the link
                self.log(f"Internal error in {name}: {e!r}")
        return None

    def _set_state(self, state, transport=None, device_name=None, error=None, say=None):
        self.state = state
        self.transport = transport
        self.device_name = device_name
        self.error = error
        if say and say != self._last_logged:
            self._last_logged = say
            self.log(say)

    def _close_sock(self):
        s = self._sock
        if s is not None:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                s.close()
            except OSError:
                pass

    def _wait(self, seconds):
        """Sleep, but wake at once for stop() or a target change. True = keep going."""
        self._retarget.wait(seconds)
        self._retarget.clear()
        return not self._stop.is_set()

    def _run(self):
        while not self._stop.is_set():
            with self._lock:
                mode, host_text, code = self._connect, self._wifi_host, protocol.pair_normalize(self._wifi_code)
            sock, transport, name = None, None, None
            must_prove = False
            if mode == "wifi":
                host, port = split_host(host_text, self.port)
                if not host:
                    self._set_state("error", "wifi", None, "Wi-Fi mode needs the iPhone's IP address",
                                    say="Wi-Fi mode: type the iPhone's IP address (shown in the Taco Cam app)")
                    if not self._wait(RETRY):
                        break
                    continue
                must_prove = needs_pairing(host)
                if must_prove and len(code) != protocol.PAIR_CODE_LEN:
                    self._set_state("error", "wifi", None, NEED_CODE, say=NEED_CODE)
                    if not self._wait(RETRY):
                        break
                    continue
                self._set_state("searching", "wifi", None, None, say=f"Looking for the iPhone at {host}:{port}")
                try:
                    sock = socket.create_connection((host, port), timeout=1.0)
                    transport, name = "wifi", host
                except ConnectionRefusedError:
                    self._set_state("no_app", "wifi", host, None,
                                    say=f"{host} answers but Taco Cam is not open there")
                except OSError:
                    self._set_state("searching", "wifi", None, None)
            elif mode == "android":
                found = self._android()
                if found is not None:
                    sock, name, code = found
                    transport, must_prove = "android", True
            else:
                try:
                    devices = usbmux.usb_devices(self.usbmux_address, timeout=1.0)
                except usbmux.UsbmuxError as e:
                    self._set_state("error", "usb", None, APPLE_SERVICE_MISSING,
                                    say=f"Cannot reach Apple's USB service: {e}")
                    devices = None
                if devices == []:
                    self._set_state("searching", "usb", None, None,
                                    say="Waiting for an iPhone on USB")
                for dev in devices or []:
                    short = usbmux.short_serial(dev["serial"]) or f"device {dev['id']}"
                    try:
                        sock = usbmux.connect(dev["id"], self.port, self.usbmux_address, timeout=1.5)
                        transport, name = "usb", short
                        break
                    except usbmux.ConnectRefused:
                        self._set_state("no_app", "usb", short, None,
                                        say=f"iPhone {short} found; open the Taco Cam app on it")
                    except usbmux.UsbmuxError as e:
                        self._set_state("error", "usb", short, str(e), say=f"USB connect failed: {e}")
            if sock is None:
                if not self._wait(RETRY):
                    break
                continue
            started = time.monotonic()
            problem = self._session(sock, transport, name, code, must_prove)
            if self._stop.is_set():
                break
            if transport == "android" and not problem:
                self._quick_drops = self._quick_drops + 1 if time.monotonic() - started < QUICK_DROP else 0
                if self._quick_drops >= 3:
                    self._set_state("error", "android", name, ANDROID_DROPS, say=ANDROID_DROPS)
            if problem:      # pairing failed: say so and do not hammer the phone (it locks out after wrong codes)
                self._set_state("error", transport, name, problem)
                self._wait(ANDROID_PAIR_RETRY if transport == "android" else PAIR_RETRY)
            else:
                self._wait(0.2)
        self._set_state("searching", None, None, None)

    def _android(self):
        """Find the Android phone, make sure the Taco Cam app is on it and open, and open the cable connection.
        Returns (socket, phone name, pairing code), or None after setting the state that says why not."""
        if self._adb is None:
            self._adb = adbmod.Adb()
        adb = self._adb
        try:
            devices = adb.devices()
            ready = [d for d in devices if d["state"] == "device"]
            self._checked &= {d["serial"] for d in ready}        # unplugged phones are checked again next time
            if not ready:
                others = adbmod.other_adb_programs(getattr(adb, "path", None))
                if others:
                    text = other_adb_text(others)
                    self._set_state("error", "android", None, text, say=text)
                elif self._quick_drops >= 3:
                    self._set_state("error", "android", None, ANDROID_DROPS, say=ANDROID_DROPS)
                elif any(d["state"] == "unauthorized" for d in devices):
                    self._set_state("error", "android", None, ANDROID_ALLOW, say=ANDROID_ALLOW)
                elif devices:
                    self._set_state("error", "android", None, ANDROID_NOT_READY, say=ANDROID_NOT_READY)
                else:
                    self._set_state("searching", "android", None, None, say=ANDROID_PLUG)
                return None
            dev = sorted(ready, key=lambda d: not d["usb"])[0]
            serial, model = dev["serial"], dev["model"]
            if serial not in self._checked:
                apk, version = adbmod.find_apk()
                have = adb.installed_version(serial)
                if apk and (have is None or (version is not None and have < version)):
                    self._set_state("connecting", "android", model, None,
                                    say=f"Installing the Taco Cam app on the {model} (about 10 seconds)...")
                    problem = adb.install(serial, apk)
                    if problem:
                        self._set_state("error", "android", model, problem, say=f"Android phone: {problem}")
                        self._wait(5.0)
                        return None
                    self.log(f"Taco Cam app {'updated' if have else 'installed'} on the {model}")
                elif have is None:
                    msg = "the Taco Cam app isn't on the phone and this PC has no copy of it to install"
                    self._set_state("error", "android", model, msg, say=f"Android phone: {msg}")
                    return None
                self._checked.add(serial)
            if not adb.running(serial):
                self._set_state("no_app", "android", model, None, say=f"Opening Taco Cam on the {model}...")
                adb.launch(serial)
                self._wait(1.5)
                return None
            code = adb.read_code(serial)
            if not code:
                self._set_state("no_app", "android", model, None,
                                say=f"Waiting for Taco Cam to start on the {model} (unlock the phone if needed)")
                adb.launch(serial)
                return None
            port = adb.forward(serial)
        except adbmod.AdbError as e:
            self._set_state("error", "android", None, str(e), say=f"Android phone: {e}")
            return None
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=2.0)
        except OSError:
            self._set_state("no_app", "android", model, None)
            return None
        return sock, model, code

    def _session(self, sock, transport, name, code="", must_prove=False):
        """One connection, until it ends. Returns None, or a sentence when it ended because pairing failed."""
        self._sock = sock
        expect = None                    # the proof the phone owes us, once it has sent its challenge
        proved = False
        problem = None
        out = queue.Queue()
        word = "phone" if transport == "android" else "iPhone"
        self._set_state("connecting", transport, name, None, say=f"Connecting to the {word} ({transport})")
        writer = threading.Thread(target=self._writer, args=(sock, out), name="tacocam-link-writer", daemon=True)
        writer.start()
        self._out = out
        reader = protocol.FrameReader()
        connected = False
        sent_set = False
        hello_at = None
        last_rx = time.monotonic()
        last_ping = 0.0
        reason = "connection closed"
        try:
            sock.settimeout(None)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
            out.put(protocol.encode_json(protocol.HELLO, protocol.PC_HELLO))
            while not self._stop.is_set() and not self._retarget.is_set():
                now = time.monotonic()
                if connected and now - last_ping >= PING_INTERVAL:
                    last_ping = now
                    out.put(protocol.encode(protocol.PING, struct.pack(">Q", time.monotonic_ns())))
                if now - last_rx > DEAD_AFTER:
                    reason = f"no answer from the {word} for 5 s"
                    break
                if connected and not sent_set and hello_at is not None and now - hello_at > 2.0:
                    sent_set = self._send_all_settings(out)  # phone sent HELLO but no STATE: send anyway
                readable, _, _ = select.select([sock], [], [], 0.2)
                if not readable:
                    continue
                data = sock.recv(1 << 20)
                if not data:
                    break
                last_rx = time.monotonic()
                for mtype, payload in reader.feed(data):
                    if mtype == protocol.AUTH:
                        auth = protocol.decode_json(payload)
                        if expect is None:           # the phone's challenge: prove our code, ask for its proof
                            phone_nonce = protocol.pair_unhex(auth.get("nonce"), protocol.PAIR_NONCE_LEN)
                            if phone_nonce is None:
                                raise PairingFailed("the device sent a pairing question this PC does not understand")
                            if len(code) != protocol.PAIR_CODE_LEN:
                                raise PairingFailed(NEED_CODE)
                            pc_nonce = protocol.pair_nonce()
                            expect = protocol.pair_mac(code, "phone", phone_nonce, pc_nonce)
                            out.put(protocol.encode_json(protocol.AUTH, {
                                "nonce": pc_nonce.hex(),
                                "mac": protocol.pair_mac(code, "pc", phone_nonce, pc_nonce).hex()}))
                        elif not proved:             # the phone's own proof
                            mac = protocol.pair_unhex(auth.get("mac"))
                            if mac is None or not hmac.compare_digest(mac, expect):
                                raise PairingFailed("the device there did not prove the pairing code: "
                                                    "it is not your iPhone")
                            proved = True
                        continue
                    if (must_prove or expect is not None) and not proved:
                        if mtype == protocol.HELLO:
                            raise PairingFailed("the device there answered without proving the pairing code "
                                                "(not your iPhone, or an old Taco Cam app on it)")
                        continue                     # nothing is taken from a device that has not proved the code
                    if mtype == protocol.VIDEO:
                        flags, pts, bitstream = protocol.decode_video(payload)
                        self._call("on_video", flags, pts, bitstream, len(payload) + 5)
                    elif mtype == protocol.STATE:
                        state = protocol.decode_json(payload)
                        self._call("on_state", state)
                        if connected and not sent_set:
                            sent_set = self._send_all_settings(out)
                    elif mtype == protocol.PONG:
                        if len(payload) == 8:
                            (t0,) = struct.unpack(">Q", payload)
                            rtt = (time.monotonic_ns() - t0) / 1e6
                            if 0 <= rtt < 60000:
                                self.rtt_ms = rtt if self.rtt_ms is None else self.rtt_ms * 0.7 + rtt * 0.3
                    elif mtype == protocol.HELLO:
                        hello = protocol.decode_json(payload)
                        self.hello = hello
                        if hello.get("proto") != 1:
                            self.log(f"The iPhone app speaks protocol {hello.get('proto')}, this PC 1: "
                                     "update the app or the PC program")
                        dev = hello.get("device") or name
                        connected, hello_at = True, time.monotonic()
                        system = (f"Android {hello.get('android', '?')}" if hello.get("platform") == "android"
                                  else f"iOS {hello.get('ios', '?')}")
                        self._set_state("connected", transport, str(dev), None,
                                        say=f"Connected to {dev} ({transport}, Taco Cam {hello.get('version', '?')}"
                                            f", {system})")
                        self._call("on_hello", hello)
                        self._call("on_connected")
                    elif mtype == protocol.LOG:
                        text = bytes(payload).decode("utf-8", "replace").strip()
                        self._call("on_log", text)
                    # other types: ignored (forward compatibility)
        except PairingFailed as e:
            reason = problem = str(e)
        except protocol.ProtocolError as e:
            reason = f"protocol error: {e}"
        except (OSError, ValueError) as e:  # ValueError: select() on a socket closed by stop()
            if not self._stop.is_set():
                reason = f"connection lost ({e})"
        finally:
            if expect is not None and not proved and problem is None and not self._retarget.is_set():
                reason = problem = ("the iPhone did not accept the pairing code: check it against the one in "
                                    "Taco Cam > Settings > Wi-Fi on the phone")
            self._out = None
            out.put(None)
            self._close_sock()
            self._sock = None
            writer.join(1.0)
            self.rtt_ms = None
            self.hello = None
            if connected:
                self._call("on_disconnected")
            if not self._stop.is_set():
                self.log(f"{'Phone' if transport == 'android' else 'iPhone'} disconnected: {reason}")
                self._last_logged = None
                self._set_state("searching", transport, None, None)
        return problem

    def _send_all_settings(self, out):
        settings = self._call("get_phone_settings")
        if isinstance(settings, dict):
            out.put(protocol.encode_json(protocol.SET, settings))
        return True

    @staticmethod
    def _writer(sock, out):
        while True:
            data = out.get()
            if data is None:
                return
            try:
                sock.sendall(data)
            except OSError:
                try:
                    sock.close()  # wakes the reader, which ends the session
                except OSError:
                    pass
                return
