"""Real web pages inside the Mericigo browser (PC version).

The computer's own Chrome (or Edge) is started hidden ("headless") with a separate,
Mericigo-only profile. Its picture is streamed into the Mericigo browser window and
clicks, scrolling and typing are sent back to it (Chrome DevTools Protocol).

- Nothing is installed: the websocket connection to Chrome is written here with the
  Python standard library.
- Downloads go only into Mericigo's own "files" folder (next to data.dll).
- Downloaded programs (.exe ...) are never started.
- Closing Mericigo closes the hidden Chrome as well.
"""
import atexit
import base64
import io
import json
import os
import queue
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time

import pygame

from system import storage

EXE_CANDIDATES_WIN = [
    r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
    r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
    r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
    r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
]
EXE_CANDIDATES_NIX = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]

BLOCKED_EXT = {"exe", "msi", "bat", "cmd", "com", "scr", "ps1", "vbs", "js", "jar", "apk", "reg", "lnk", "pif", "hta", "dll", "sys"}
AUDIO_EXT = {"mp3", "mp2", "ogg", "wav", "flac", "oga", "opus"}
IMAGE_EXT = {"png", "jpg", "jpeg", "gif", "bmp", "webp", "tga"}


def is_android():
    return hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ


def find_browser():
    if is_android():
        return None
    if os.name == "nt":
        for c in EXE_CANDIDATES_WIN:
            p = os.path.expandvars(c)
            if os.path.isfile(p):
                return p
        return None
    for c in EXE_CANDIDATES_NIX:
        p = shutil.which(c)
        if p:
            return p
    return None


def files_dir():
    d = os.path.join(storage.DATA_DIR, "files")
    os.makedirs(d, exist_ok=True)
    return d


def ext_of(name):
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


# ---------------------------------------------------------------- tiny websocket client
class WebSocket:
    def __init__(self, host, port, path):
        self.sock = socket.create_connection((host, port), timeout=10)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("websocket handshake failed")
            buf += chunk
        head, self.rest = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError("websocket handshake refused")
        self.sock.settimeout(None)
        self.lock = threading.Lock()

    def _read(self, n):
        out = b""
        if self.rest:
            out, self.rest = self.rest[:n], self.rest[n:]
        while len(out) < n:
            chunk = self.sock.recv(max(65536, n - len(out)))
            if not chunk:
                raise ConnectionError("closed")
            out += chunk
        if len(out) > n:
            self.rest = out[n:] + self.rest
            out = out[:n]
        return out

    def send(self, text):
        data = text.encode("utf-8")
        head = bytearray([0x81])
        n = len(data)
        if n < 126:
            head.append(0x80 | n)
        elif n < 65536:
            head.append(0x80 | 126)
            head += struct.pack(">H", n)
        else:
            head.append(0x80 | 127)
            head += struct.pack(">Q", n)
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        with self.lock:
            self.sock.sendall(bytes(head) + mask + masked)

    def _send_raw(self, opcode, payload=b""):
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        with self.lock:
            self.sock.sendall(bytes([0x80 | opcode, 0x80 | len(payload)]) + mask + masked)

    def recv(self):
        """Return the next text message (str), or None when closed."""
        parts = []
        while True:
            b1, b2 = self._read(2)
            fin, op = b1 & 0x80, b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            if b2 & 0x80:
                m = self._read(4)
                payload = bytes(c ^ m[i % 4] for i, c in enumerate(self._read(n)))
            else:
                payload = self._read(n)
            if op == 8:
                return None
            if op == 9:
                self._send_raw(10, payload)
                continue
            if op == 10:
                continue
            parts.append(payload)
            if fin:
                return b"".join(parts).decode("utf-8", "replace")

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


# ---------------------------------------------------------------- the hidden browser
class Engine:
    def __init__(self):
        self.exe = find_browser()
        self.proc = None
        self.ws = None
        self.next_id = 0
        self.callbacks = {}
        self.waiters = {}
        self.tabs = {}            # sessionId -> Tab
        self.by_target = {}       # targetId -> Tab
        self.popups = {}          # popup targetId -> opener Tab
        self.events = queue.Queue()   # for the main thread (downloads)
        self.downloads = {}       # guid -> name
        self.error = None
        self.started = False

    def available(self):
        return self.exe is not None

    # ---------------- start / stop
    def start(self):
        if self.started:
            return self.ws is not None
        self.started = True
        if not self.exe:
            self.error = "nobrowser"
            return False
        try:
            profile = os.path.join(storage.DATA_DIR, "web_profile")
            os.makedirs(profile, exist_ok=True)
            port_file = os.path.join(profile, "DevToolsActivePort")
            if os.path.exists(port_file):
                os.remove(port_file)
            args = [self.exe, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={profile}",
                    "--no-first-run", "--no-default-browser-check", "--disable-features=Translate",
                    "--autoplay-policy=no-user-gesture-required", "--window-size=1280,720", "about:blank"]
            if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0:
                args.insert(1, "--no-sandbox")
            flags = 0x08000000 if os.name == "nt" else 0       # CREATE_NO_WINDOW
            self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                         stdin=subprocess.DEVNULL, creationflags=flags)
            atexit.register(self.stop)
            t0 = time.time()
            port = path = None
            while time.time() - t0 < 20:
                if os.path.exists(port_file):
                    try:
                        lines = open(port_file).read().split()
                        if len(lines) >= 2:
                            port, path = int(lines[0]), lines[1]
                            break
                    except (OSError, ValueError):
                        pass
                if self.proc.poll() is not None:
                    break
                time.sleep(0.1)
            if not port:
                self.error = "nostart"
                self.stop()
                return False
            self.ws = WebSocket("127.0.0.1", port, path)
            threading.Thread(target=self._reader, daemon=True).start()
            self.call("Target.setDiscoverTargets", {"discover": True})
            incoming = os.path.join(files_dir(), ".incoming")
            os.makedirs(incoming, exist_ok=True)
            self.call("Browser.setDownloadBehavior", {"behavior": "allowAndName", "downloadPath": incoming,
                                                      "eventsEnabled": True})
            return True
        except Exception as e:      # never crash Mericigo because of the real browser
            self.error = "nostart"
            self.err_text = str(e)
            self.stop()
            return False

    def stop(self):
        try:
            if self.ws:
                self.ws.close()
        except Exception:
            pass
        self.ws = None
        p = self.proc
        self.proc = None
        if p and p.poll() is None:
            try:
                p.terminate()
                p.wait(timeout=3)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass

    # ---------------- protocol
    def call(self, method, params=None, session=None, callback=None, wait=False, timeout=10):
        if not self.ws:
            return None
        self.next_id += 1
        mid = self.next_id
        msg = {"id": mid, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        ev = None
        if callback:
            self.callbacks[mid] = callback
        if wait:
            ev = threading.Event()
            self.waiters[mid] = [ev, None]
        try:
            self.ws.send(json.dumps(msg))
        except Exception:
            return None
        if wait:
            ev.wait(timeout)
            return self.waiters.pop(mid, [None, None])[1]
        return None

    def _reader(self):
        while True:
            try:
                raw = self.ws.recv() if self.ws else None
            except Exception:
                raw = None
            if raw is None:
                for tab in list(self.tabs.values()):
                    tab.dead = True
                return
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            try:
                self._handle(msg)
            except Exception:
                pass

    def _handle(self, msg):
        if "id" in msg:
            mid = msg["id"]
            res = msg.get("result", {})
            if mid in self.waiters:
                self.waiters[mid][1] = res
                self.waiters[mid][0].set()
            cb = self.callbacks.pop(mid, None)
            if cb:
                cb(res)
            return
        method = msg.get("method", "")
        params = msg.get("params", {})
        sid = msg.get("sessionId")
        if sid and sid in self.tabs:
            self.tabs[sid].on_event(method, params)
            return
        if method == "Target.targetCreated":
            info = params.get("targetInfo", {})
            opener = info.get("openerId")
            if info.get("type") == "page" and opener in self.by_target:
                self.popups[info["targetId"]] = self.by_target[opener]
                self._maybe_popup(info)
        elif method == "Target.targetInfoChanged":
            info = params.get("targetInfo", {})
            tid = info.get("targetId")
            if tid in self.by_target:
                tab = self.by_target[tid]
                tab.title = info.get("title") or tab.title
                tab.url = info.get("url") or tab.url
            elif tid in self.popups:
                self._maybe_popup(info)
        elif method == "Browser.downloadWillBegin":
            name = os.path.basename(params.get("suggestedFilename") or "download")
            self.downloads[params.get("guid")] = name
            self.events.put(("dl_begin", params.get("guid"), name))
        elif method == "Browser.downloadProgress":
            state = params.get("state")
            guid = params.get("guid")
            if state in ("completed", "canceled"):
                self.events.put(("dl_" + state, guid, self.downloads.pop(guid, "download")))

    def _maybe_popup(self, info):
        """A page opened a new window: show it in the same Mericigo tab instead."""
        url = info.get("url", "")
        if not url or url == "about:blank":
            return
        tab = self.popups.pop(info["targetId"], None)
        self.call("Target.closeTarget", {"targetId": info["targetId"]})
        if tab and not tab.dead:
            tab.navigate(url)

    # ---------------- tabs
    def new_tab(self, w, h):
        if not self.start():
            return None
        res = self.call("Target.createTarget", {"url": "about:blank"}, wait=True)
        if not res or "targetId" not in res:
            return None
        tid = res["targetId"]
        res = self.call("Target.attachToTarget", {"targetId": tid, "flatten": True}, wait=True)
        if not res or "sessionId" not in res:
            return None
        tab = Tab(self, tid, res["sessionId"])
        self.tabs[tab.session] = tab
        self.by_target[tid] = tab
        tab.setup(w, h)
        return tab

    def close_tab(self, tab):
        self.tabs.pop(tab.session, None)
        self.by_target.pop(tab.target, None)
        self.call("Target.closeTarget", {"targetId": tab.target})

    def poll(self):
        out = []
        while True:
            try:
                out.append(self.events.get_nowait())
            except queue.Empty:
                return out


KEYMAP = {
    pygame.K_RETURN: ("Enter", "Enter", 13, "\r"), pygame.K_KP_ENTER: ("Enter", "NumpadEnter", 13, "\r"),
    pygame.K_BACKSPACE: ("Backspace", "Backspace", 8, None), pygame.K_TAB: ("Tab", "Tab", 9, None),
    pygame.K_ESCAPE: ("Escape", "Escape", 27, None), pygame.K_DELETE: ("Delete", "Delete", 46, None),
    pygame.K_LEFT: ("ArrowLeft", "ArrowLeft", 37, None), pygame.K_UP: ("ArrowUp", "ArrowUp", 38, None),
    pygame.K_RIGHT: ("ArrowRight", "ArrowRight", 39, None), pygame.K_DOWN: ("ArrowDown", "ArrowDown", 40, None),
    pygame.K_HOME: ("Home", "Home", 36, None), pygame.K_END: ("End", "End", 35, None),
    pygame.K_PAGEUP: ("PageUp", "PageUp", 33, None), pygame.K_PAGEDOWN: ("PageDown", "PageDown", 34, None),
    pygame.K_SPACE: (" ", "Space", 32, None),
}


class Tab:
    def __init__(self, engine, target, session):
        self.engine = engine
        self.target = target
        self.session = session
        self.url = "about:blank"
        self.title = ""
        self.loading = False
        self.dead = False
        self.size = (0, 0)
        self.jpeg = None          # newest frame from Chrome (bytes), decoded in the main thread
        self.frame = None
        self.lock = threading.Lock()
        self.last_move = 0.0
        self.can_back = False
        self.can_fwd = False
        self.title_t = 0.0

    def poll_title(self):
        """Ask the page for its title now and then (Chrome does not always report it)."""
        now = time.time()
        if now - self.title_t < 0.7:
            return
        self.title_t = now

        def got(res):
            v = (res.get("result") or {}).get("value")
            if isinstance(v, list) and len(v) == 2:
                if v[0]:
                    self.title = v[0]
                if v[1]:
                    self.url = v[1]
        self.call("Runtime.evaluate", {"expression": "[document.title, location.href]", "returnByValue": True}, callback=got)

    def call(self, method, params=None, **kw):
        return self.engine.call(method, params, session=self.session, **kw)

    def setup(self, w, h):
        self.call("Page.enable")
        self.resize(w, h, force=True)

    def resize(self, w, h, force=False):
        w, h = max(100, int(w)), max(100, int(h))
        if (w, h) == self.size and not force:
            return
        self.size = (w, h)
        self.call("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False})
        self.call("Page.stopScreencast")
        self.call("Page.startScreencast", {"format": "jpeg", "quality": 80, "maxWidth": w, "maxHeight": h, "everyNthFrame": 1})

    def on_event(self, method, p):
        if method == "Page.screencastFrame":
            self.call("Page.screencastFrameAck", {"sessionId": p.get("sessionId")})
            with self.lock:
                self.jpeg = p.get("data")
        elif method == "Page.frameStartedLoading" and p.get("frameId") == self.target:
            self.loading = True
        elif method == "Page.frameStoppedLoading" and p.get("frameId") == self.target:
            self.loading = False
            self.refresh_history()
        elif method == "Page.frameNavigated":
            fr = p.get("frame", {})
            if not fr.get("parentId"):
                self.url = fr.get("url", self.url)
                self.refresh_history()
        elif method == "Page.navigatedWithinDocument" and p.get("frameId") == self.target:
            self.url = p.get("url", self.url)

    def refresh_history(self):
        def got(res):
            entries = res.get("entries") or []
            i = res.get("currentIndex", 0)
            self.can_back = i > 0
            self.can_fwd = i < len(entries) - 1
        self.call("Page.getNavigationHistory", callback=got)

    def picture(self):
        """Newest frame as a pygame Surface (decoded here, in the main thread)."""
        self.poll_title()
        with self.lock:
            data, self.jpeg = self.jpeg, None
        if data:
            try:
                self.frame = pygame.image.load(io.BytesIO(base64.b64decode(data)), "frame.jpg").convert()
            except Exception:
                pass
        return self.frame

    # ---------------- navigation
    def navigate(self, url):
        self.url = url
        self.loading = True
        self.call("Page.navigate", {"url": url})

    def _go(self, step):
        def got(res):
            entries = res.get("entries") or []
            i = res.get("currentIndex", 0) + step
            if 0 <= i < len(entries):
                self.loading = True
                self.call("Page.navigateToHistoryEntry", {"entryId": entries[i]["id"]})
        self.call("Page.getNavigationHistory", callback=got)

    def back(self):
        self._go(-1)

    def forward(self):
        self._go(1)

    def reload(self):
        self.call("Page.reload")

    def close(self):
        if not self.dead:
            self.dead = True
            self.engine.close_tab(self)

    # ---------------- input
    def mouse(self, kind, x, y, button="left", clicks=1, mods=0):
        if kind == "mouseMoved":
            now = time.time()
            if now - self.last_move < 1 / 30:
                return
            self.last_move = now
            button = "none"
            clicks = 0
        self.call("Input.dispatchMouseEvent", {"type": kind, "x": int(x), "y": int(y), "button": button,
                                               "clickCount": clicks, "modifiers": mods})

    def wheel(self, x, y, dy):
        self.call("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": int(x), "y": int(y), "deltaX": 0,
                                               "deltaY": float(dy)})

    def text(self, s):
        self.call("Input.insertText", {"text": s})

    def key(self, ev_key, mods):
        cdp_mods = (1 if mods & pygame.KMOD_ALT else 0) | (2 if mods & pygame.KMOD_CTRL else 0) | \
                   (4 if mods & pygame.KMOD_META else 0) | (8 if mods & pygame.KMOD_SHIFT else 0)
        if ev_key in KEYMAP:
            key, code, vk, txt = KEYMAP[ev_key]
            if ev_key == pygame.K_SPACE and not (cdp_mods & 2):
                return False          # the space itself arrives as text
        elif cdp_mods & 2 and pygame.K_a <= ev_key <= pygame.K_z:
            ch = chr(ev_key)
            key, code, vk, txt = ch, "Key" + ch.upper(), ord(ch.upper()), None
        else:
            return False
        down = {"type": "keyDown" if not txt else "keyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk,
                "nativeVirtualKeyCode": vk, "modifiers": cdp_mods}
        if txt:
            down["text"] = txt
            down["unmodifiedText"] = txt
        if cdp_mods & 2 and key in ("a", "c", "v", "x", "z", "y"):
            cmd = {"a": "selectAll", "c": "copy", "v": "paste", "x": "cut", "z": "undo", "y": "redo"}[key]
            down["commands"] = [cmd]
        self.call("Input.dispatchKeyEvent", down)
        self.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk,
                                             "nativeVirtualKeyCode": vk, "modifiers": cdp_mods})
        return True


ENGINE = None


def engine():
    global ENGINE
    if ENGINE is None:
        if is_android():
            from system import androidweb      # tablet / phone: Android WebView
            ENGINE = androidweb.engine()
        else:
            ENGINE = Engine()
    return ENGINE


def available():
    try:
        return engine().available()
    except Exception:
        return False


def shutdown():
    if ENGINE is not None:
        ENGINE.stop()


# ---------------------------------------------------------------- downloads -> Mericigo
def store_file(src_path, name, move=True):
    """Put a real file into Mericigo's files folder; returns the stored file name."""
    base = os.path.basename(name) or "file"
    base = "".join(c for c in base if c not in '<>:"/\\|?*').strip() or "file"
    dst_dir = files_dir()
    stored = base
    n = 1
    while os.path.exists(os.path.join(dst_dir, stored)):
        n += 1
        root, dot, ext = base.rpartition(".")
        stored = f"{root} ({n}).{ext}" if dot else f"{base} ({n})"
    dst = os.path.join(dst_dir, stored)
    if move:
        shutil.move(src_path, dst)
    else:
        shutil.copyfile(src_path, dst)
    return stored


def real_path(f):
    return os.path.join(files_dir(), f.get("file", ""))


def delete_real(f):
    try:
        os.remove(real_path(f))
    except OSError:
        pass


def wipe_all():
    """Reset / data.dll deleted: remove downloaded files and the browser profile too."""
    shutdown()
    global ENGINE
    ENGINE = None
    for d in ("files", "web_profile"):
        shutil.rmtree(os.path.join(storage.DATA_DIR, d), ignore_errors=True)
