"""Real web pages in the Mericigo browser on Android (tablet / phone).

Android's own web engine (WebView) is placed exactly over the content area of the
Mericigo browser window. It is shown only while that window is in front; menus,
other windows and virus effects hide it. Downloads go into Mericigo's Downloads.
Downloaded programs are never started (Android cannot run .exe anyway).
"""
import os
import queue
import threading
import time
import uuid

from system import storage

ANDROID = False
try:
    from jnius import autoclass, PythonJavaClass, java_method
    ANDROID = True
except Exception:          # PC / no pyjnius
    PythonJavaClass = object

    def java_method(sig):
        return lambda f: f

VISIBLE, INVISIBLE, GONE = 0, 4, 8
_keep = []                 # Java callbacks must stay alive until they ran


class _Runnable(PythonJavaClass):
    __javainterfaces__ = ["java/lang/Runnable"]
    __javacontext__ = "app"

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    @java_method("()V")
    def run(self):
        try:
            self.fn()
        except Exception as e:
            print("androidweb ui error:", e)
        finally:
            try:
                _keep.remove(self)
            except ValueError:
                pass


def activity():
    return autoclass("org.kivy.android.PythonActivity").mActivity


def ui(fn):
    """Run fn on Android's UI thread (all view changes must happen there)."""
    r = _Runnable(fn)
    _keep.append(r)
    activity().runOnUiThread(r)


class _Downloads(PythonJavaClass):
    __javainterfaces__ = ["android/webkit/DownloadListener"]
    __javacontext__ = "app"

    def __init__(self, engine):
        super().__init__()
        self.engine = engine

    @java_method("(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;J)V")
    def onDownloadStart(self, url, user_agent, disposition, mime, length):
        try:
            name = autoclass("android.webkit.URLUtil").guessFileName(url, disposition, mime)
            cookie = autoclass("android.webkit.CookieManager").getInstance().getCookie(url)
        except Exception:
            name, cookie = os.path.basename(url.split("?")[0]) or "download", None
        self.engine.download(url, name, user_agent, cookie)


class AndroidEngine:
    """Same interface as realweb.Engine, backed by Android WebViews."""
    def __init__(self):
        self.events = queue.Queue()
        self.error = None
        self.tabs = []
        self.listener = None

    def available(self):
        return ANDROID

    def start(self):
        return ANDROID

    def stop(self):
        for t in list(self.tabs):
            t.close()

    def poll(self):
        out = []
        while True:
            try:
                out.append(self.events.get_nowait())
            except queue.Empty:
                return out

    def new_tab(self, w, h):
        if not ANDROID:
            self.error = "nobrowser"
            return None
        try:
            if self.listener is None:
                self.listener = _Downloads(self)
            tab = AndroidTab(self)
            self.tabs.append(tab)
            return tab
        except Exception as e:
            print("androidweb new_tab error:", e)
            self.error = "nostart"
            return None

    def download(self, url, name, user_agent, cookie):
        guid = uuid.uuid4().hex
        self.events.put(("dl_begin", guid, name))

        def work():
            import urllib.request
            from system import realweb
            dst_dir = os.path.join(realweb.files_dir(), ".incoming")
            os.makedirs(dst_dir, exist_ok=True)
            try:
                if not url.startswith(("http://", "https://")):
                    raise ValueError("unsupported url")
                req = urllib.request.Request(url, headers={"User-Agent": user_agent or "Mozilla/5.0"})
                if cookie:
                    req.add_header("Cookie", cookie)
                with urllib.request.urlopen(req, timeout=60) as r, open(os.path.join(dst_dir, guid), "wb") as f:
                    while True:
                        chunk = r.read(256 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                self.events.put(("dl_completed", guid, name))
            except Exception as e:
                print("androidweb download error:", e)
                self.events.put(("dl_canceled", guid, name))
        threading.Thread(target=work, daemon=True).start()


class AndroidTab:
    overlay = True            # drawn by Android over the Mericigo picture

    def __init__(self, engine):
        self.engine = engine
        self.view = None
        self.url = "about:blank"
        self.title = ""
        self.loading = False
        self.dead = False
        self.can_back = False
        self.can_fwd = False
        self.placed = None       # (x, y, w, h) in screen pixels
        self.shown = False
        self.want = False        # asked to be visible in this frame
        self.poll_t = 0.0
        self.pending_url = None
        ui(self._create)

    # ---------------- runs on the UI thread
    def _create(self):
        act = activity()
        WebView = autoclass("android.webkit.WebView")
        wv = WebView(act)
        s = wv.getSettings()
        s.setJavaScriptEnabled(True)
        s.setDomStorageEnabled(True)
        s.setMediaPlaybackRequiresUserGesture(False)
        s.setAllowFileAccess(True)
        s.setUseWideViewPort(True)
        s.setLoadWithOverviewMode(True)
        s.setBuiltInZoomControls(True)
        s.setDisplayZoomControls(False)
        wv.setWebViewClient(autoclass("android.webkit.WebViewClient")())
        wv.setWebChromeClient(autoclass("android.webkit.WebChromeClient")())
        wv.setDownloadListener(self.engine.listener)
        LP = autoclass("android.view.ViewGroup$LayoutParams")
        act.addContentView(wv, LP(10, 10))
        wv.setVisibility(GONE)
        self.view = wv
        if self.pending_url:
            wv.loadUrl(self.pending_url)
            self.pending_url = None

    # ---------------- navigation (any thread)
    def navigate(self, url):
        self.url = url
        self.loading = True

        def go():
            if self.view is None:
                self.pending_url = url
            else:
                self.view.loadUrl(url)
        ui(go)

    def back(self):
        ui(lambda: self.view and self.view.canGoBack() and self.view.goBack())

    def forward(self):
        ui(lambda: self.view and self.view.canGoForward() and self.view.goForward())

    def reload(self):
        ui(lambda: self.view and self.view.reload())

    def close(self):
        if self.dead:
            return
        self.dead = True
        try:
            self.engine.tabs.remove(self)
        except ValueError:
            pass

        def gone():
            if self.view is not None:
                parent = self.view.getParent()
                if parent is not None:
                    parent.removeView(self.view)
                self.view.destroy()
                self.view = None
        ui(gone)

    # ---------------- picture / placement
    def resize(self, w, h, force=False):
        pass

    def picture(self):
        """Poll title / address / progress now and then (from the UI thread)."""
        now = time.time()
        if now - self.poll_t > 0.4 and self.view is not None:
            self.poll_t = now

            def read():
                v = self.view
                if v is None:
                    return
                self.title = v.getTitle() or self.title
                self.url = v.getUrl() or self.url
                self.loading = v.getProgress() < 100
                self.can_back = bool(v.canGoBack())
                self.can_fwd = bool(v.canGoForward())
            ui(read)
        return None

    def place(self, rect_logical, visible):
        """Show the WebView over this part of Mericigo's 1280x720 picture."""
        self.want = bool(visible)
        if not visible:
            return
        try:
            deco = activity().getWindow().getDecorView()
            sw, sh = deco.getWidth(), deco.getHeight()
        except Exception:
            return
        if sw <= 0 or sh <= 0:
            return
        sc = min(sw / 1280.0, sh / 720.0)
        ox, oy = (sw - 1280 * sc) / 2.0, (sh - 720 * sc) / 2.0
        x, y, w, h = rect_logical
        px = (int(ox + x * sc), int(oy + y * sc), max(1, int(w * sc)), max(1, int(h * sc)))
        if px != self.placed:
            self.placed = px

            def move():
                if self.view is None:
                    return
                LP = autoclass("android.view.ViewGroup$LayoutParams")
                self.view.setLayoutParams(LP(px[2], px[3]))
                self.view.setX(float(px[0]))
                self.view.setY(float(px[1]))
            ui(move)

    def end_frame(self):
        if self.want != self.shown:
            self.shown = self.want
            vis = VISIBLE if self.want else GONE

            def show():
                if self.view is not None:
                    self.view.setVisibility(vis)
                    if vis == VISIBLE:
                        self.view.requestFocus()
            ui(show)
        self.want = False


ENGINE = None


def engine():
    global ENGINE
    if ENGINE is None:
        ENGINE = AndroidEngine()
    return ENGINE


def end_frame():
    """Called once per frame after drawing: hide every WebView not shown this frame."""
    if ENGINE is not None:
        for t in list(ENGINE.tabs):
            t.end_frame()
