"""Mericigo browser. Its own sites (download.app, free.hack ...) are drawn locally.
Real web addresses are shown with the computer's real Chrome (system/realweb.py) when
it is available; otherwise they show the "no connection" page."""
import math
import time
import pygame
from apps.base import App
from lang import T
import lang
import apps as registry
from system import ui, icons

HOME = "mericigo://home"
DL = "download.app"
NEWS = "news.mericigo"
HELP = "help.mericigo"
VS = "free.hack"
KNOWN = {HOME, DL, NEWS, HELP, VS}


class BrowserApp(App):
    app_id = "browser"
    size = (1000, 600)
    min_size = (640, 400)

    def __init__(self, shell, url=None, **kw):
        super().__init__(shell)
        self.history = []
        self.hidx = -1
        self.addr = ui.TextInput(maxlen=120)
        self.search = ui.TextInput(maxlen=60)
        self.scroll = 0
        self.content_h = 0
        self.area = pygame.Rect(0, 0, 1, 1)
        self.loading = 0.0
        self.tab = None           # real Chrome tab (created on first real address)
        self.web_err = None
        self.navigate(url or HOME)

    def reopen(self, url=None, **kw):
        if url:
            self.navigate(url)

    # ------------------------------------------------------------ navigation
    @property
    def url(self):
        return self.history[self.hidx]

    def normalize(self, raw):
        u = raw.strip()
        if u.startswith("web:"):
            return u
        if u.lower().startswith("file:///"):
            return "web:" + u if self.real_ok() else "error:" + u
        low = u.lower()
        for p in ("https://", "http://"):
            if low.startswith(p):
                low = low[len(p):]
        if low.startswith("www."):
            low = low[4:]
        low = low.rstrip("/")
        if low in ("", "home", "start", "mericigo://home", "about:home"):
            return HOME
        if low == "virus.store":          # old name of the site
            return VS
        if low in KNOWN:
            return low
        if low.startswith("search?q="):
            if self.real_ok():
                from urllib.parse import quote_plus
                return "web:https://www.google.com/search?q=" + quote_plus(u.strip()[9:])
            return low
        if "." in low or "://" in low:
            if self.real_ok() and " " not in u:
                full = u if "://" in u else "https://" + u
                return "web:" + full
            return "error:" + low
        if self.real_ok():
            from urllib.parse import quote_plus
            return "web:https://www.google.com/search?q=" + quote_plus(u.strip())
        return "search?q=" + u.strip()

    # ------------------------------------------------------------ real web
    def real_ok(self):
        from system import realweb
        return realweb.available()

    def web_tab(self):
        """The real Chrome tab of this window (started on first use)."""
        if self.tab is not None and not self.tab.dead:
            return self.tab
        from system import realweb
        e = realweb.engine()
        self.tab = e.new_tab(max(200, self.area.w), max(200, self.area.h))
        self.web_err = None if self.tab else (e.error or "nostart")
        return self.tab

    def is_web(self):
        return self.url.startswith("web:")

    def navigate(self, raw, push=True):
        url = self.normalize(raw)
        if push:
            self.history = self.history[:self.hidx + 1]
            self.history.append(url)
            self.hidx = len(self.history) - 1
        self.addr.set(self.display_url(url))
        self.addr.focus = False
        self.scroll = 0
        if url.startswith("web:"):
            self.loading = 0
            tab = self.web_tab()
            if tab:
                tab.navigate(url[4:])
            return
        self.loading = 0.35

    def display_url(self, url):
        if url.startswith("web:"):
            return url[4:]
        if url.startswith("error:"):
            return url[6:]
        if url.startswith("search?q="):
            return HOME + "/search?q=" + url[9:]
        if url in (DL, NEWS, HELP, VS):
            return "https://" + url
        return url

    def back(self):
        if self.is_web() and self.tab and self.tab.can_back:
            self.tab.back()
            return
        if self.hidx > 0:
            self.hidx -= 1
            self.navigate(self.history[self.hidx], push=False)

    def forward(self):
        if self.is_web() and self.tab and self.tab.can_fwd:
            self.tab.forward()
            return
        if self.hidx < len(self.history) - 1:
            self.hidx += 1
            self.navigate(self.history[self.hidx], push=False)

    def reload(self):
        if self.is_web() and self.tab:
            self.tab.reload()
            return
        self.loading = 0.35

    def page_title(self):
        u = self.url
        if u.startswith("web:"):
            if self.tab and self.tab.title:
                return self.tab.title
            return u[4:].split("://", 1)[-1].split("/", 1)[0]
        if u == HOME:
            return T("page_home")
        if u == DL:
            return "download.app"
        if u == VS:
            return T("page_virus")
        if u == NEWS:
            return T("page_news")
        if u == HELP:
            return T("page_help")
        if u.startswith("search?q="):
            return T("page_search", q=u[9:])
        return T("page_error_tab")

    def get_title(self):
        return f"{self.page_title()} - {T('app_browser')}"

    # ------------------------------------------------------------ events
    def on_enter(self, inp):
        if inp is self.addr:
            self.navigate(self.addr.value)
        elif inp is self.search and self.search.value.strip():
            self.navigate("search?q=" + self.search.value.strip())

    def dispatch(self, ev):
        """Real web page: mouse, wheel and keys inside the page go to Chrome."""
        if self.is_web() and self.tab and not self.tab.dead and not getattr(self.tab, "overlay", False):
            if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION) and \
                    self.area.collidepoint(ev.pos):
                x, y = ev.pos[0] - self.area.x, ev.pos[1] - self.area.y
                if ev.type == pygame.MOUSEMOTION:
                    self.tab.mouse("mouseMoved", x, y)
                    return
                if ev.button in (1, 2, 3):
                    btn = {1: "left", 2: "middle", 3: "right"}[ev.button]
                    if ev.type == pygame.MOUSEBUTTONDOWN:
                        self.addr.focus = False
                        now = time.time()
                        double = now - getattr(self, "_last_click", 0) < 0.4
                        self._last_click = now
                        self.tab.mouse("mousePressed", x, y, btn, 2 if double else 1)
                        try:
                            from system import android
                            if android.ANDROID and android.CURRENT is not None:
                                android.CURRENT.auto_open(self)
                        except ImportError:
                            pass
                    else:
                        self.tab.mouse("mouseReleased", x, y, btn, 1)
                    return
            if ev.type == pygame.MOUSEWHEEL and self.area.collidepoint(self.mouse):
                x, y = self.mouse[0] - self.area.x, self.mouse[1] - self.area.y
                self.tab.wheel(x, y, -ev.y * 100)
                return
            if not self.addr.focus:
                if ev.type == pygame.TEXTINPUT:
                    self.tab.text(ev.text)
                    return
                if ev.type == pygame.KEYDOWN:
                    mods = getattr(ev, "mod", 0) or pygame.key.get_mods()
                    if ev.key == pygame.K_F5:
                        self.reload()
                        return
                    if ev.key == pygame.K_LEFT and mods & pygame.KMOD_ALT:
                        self.back()
                        return
                    if self.tab.key(ev.key, mods):
                        return
        super().dispatch(ev)

    @property
    def focus(self):
        """For the phone keyboard: typing into the page while this window is in front."""
        d = getattr(self.shell, "desktop", None)
        try:
            return bool(self.is_web() and d and d.wm.focused() is self.window)
        except Exception:
            return False

    def on_close(self):
        if self.tab:
            self.tab.close()
            self.tab = None

    def on_event(self, ev):
        if ev.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, min(max(0, self.content_h - self.area.h), self.scroll - ev.y * 50))
        elif ev.type == pygame.KEYDOWN:
            mods = getattr(ev, "mod", 0) or pygame.key.get_mods()
            if ev.key == pygame.K_F5:
                self.reload()
            elif ev.key == pygame.K_LEFT and mods & pygame.KMOD_ALT:
                self.back()
            elif ev.key == pygame.K_PAGEDOWN:
                self.scroll = min(max(0, self.content_h - self.area.h), self.scroll + self.area.h - 60)
            elif ev.key == pygame.K_PAGEUP:
                self.scroll = max(0, self.scroll - self.area.h + 60)

    def update(self, dt):
        if self.is_web() and self.tab:
            # keep the address bar and history in step with the real page
            real = self.tab.url
            if real and real != "about:blank" and "web:" + real != self.url:
                self.history[self.hidx] = "web:" + real
                if not self.addr.focus:
                    self.addr.set(real)
        if self.loading > 0:
            self.loading = max(0, self.loading - dt)

    # ------------------------------------------------------------ chrome
    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        # tab strip
        pygame.draw.rect(s, C["title"], (0, 0, w, 38))
        tab = pygame.Rect(8, 6, min(260, w - 60), 32)
        ui.rrect(s, C["panel"], tab, 8)
        pygame.draw.rect(s, C["panel"], (tab.x, tab.y + 16, tab.w, 16))
        icons.draw_app(s, "browser", (tab.x + 10, tab.centery), 16, "midleft")
        ui.text(s, self.page_title(), (tab.x + 34, tab.centery), 12, anchor="midleft", maxw=tab.w - 44)
        # toolbar
        tb = pygame.Rect(0, 38, w, 42)
        pygame.draw.rect(s, C["panel"], tb)
        self.icon_button(s, (8, 44, 30, 30), "back", self.back, C["text"] if self.hidx > 0 else C["border"])
        self.icon_button(s, (40, 44, 30, 30), "fwd", self.forward, C["text"] if self.hidx < len(self.history) - 1 else C["border"])
        self.icon_button(s, (72, 44, 30, 30), "reload", self.reload)
        self.icon_button(s, (104, 44, 30, 30), "home", lambda: self.navigate(HOME))
        ar = pygame.Rect(142, 45, w - 154, 28)
        self.field(s, self.addr, ar, size=13, radius=14)
        # bookmarks bar
        bb = pygame.Rect(0, 80, w, 30)
        pygame.draw.rect(s, C["panel"], bb)
        pygame.draw.line(s, C["border"], (0, bb.bottom - 1), (w, bb.bottom - 1))
        x = 10
        for label, url, glyph in (("download.app", DL, "download"), (T("bm_virus"), VS, "skull"), (T("bm_home"), HOME, "home"),
                                  (T("bm_news"), NEWS, "star"), (T("bm_help"), HELP, "search")):
            tw = ui.text_w(label, 12) + 34
            r = pygame.Rect(x, bb.y + 3, tw, 24)
            if r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 4)
            if glyph == "skull":
                icons.skull(s, (r.x + 14, r.y + 13), 12, (200, 30, 40))
            else:
                icons.draw_glyph_line(s, glyph, (r.x + 4, r.y + 2, 20, 20), C["accent"] if url == DL else C["sub"])
            ui.text(s, label, (r.x + 26, r.centery), 12, anchor="midleft")
            self.hits.add(r, lambda u=url: self.navigate(u))
            x += tw + 6
        # content
        self.area = pygame.Rect(0, bb.bottom, w, h - bb.bottom)
        clip = s.get_clip()
        s.set_clip(self.area)
        page_bg = (255, 255, 255) if not ui.is_dark() else (28, 28, 30)
        s.fill(page_bg, self.area)
        self.hits.block(self.area)
        if self.loading > 0:
            self.content_h = self.area.h
            ui.spinner(s, self.area.center, 16, C["accent"])
        elif self.is_web():
            self.content_h = self.area.h
            self.draw_web(s)
        else:
            u = self.url
            if u == HOME:
                self.content_h = self.page_home(s)
            elif u == DL:
                self.content_h = self.page_download(s)
            elif u == NEWS:
                self.content_h = self.page_news(s)
            elif u == HELP:
                self.content_h = self.page_help(s)
            elif u == VS:
                self.content_h = self.page_virus(s)
            elif u.startswith("search?q="):
                self.content_h = self.page_search(s, u[9:])
            else:
                self.content_h = self.page_error(s, u[6:])
        s.set_clip(clip)
        self.scroll = max(0, min(self.scroll, max(0, self.content_h - self.area.h)))
        ui.scrollbar(s, (w - 8, self.area.y + 4, 5, self.area.h - 8), self.scroll, self.content_h, self.area.h)
        if self.loading > 0:
            p = 1 - self.loading / 0.35
            pygame.draw.rect(s, C["accent"], (0, self.area.y, int(w * p), 2))

    def draw_web(self, s):
        tab = self.tab
        if tab is None or tab.dead:
            self.page_web_error(s)
            return
        if getattr(tab, "overlay", False):
            # Android: the real WebView is drawn by Android on top of this area
            s.fill((255, 255, 255), self.area)
            ui.spinner(s, self.area.center, 16, ui.C["accent"])
            tab.picture()
            win = self.window
            d = getattr(self.shell, "desktop", None)
            visible = bool(win and d and self.shell.screen_obj is d and not win.minimized
                           and d.wm.focused() is win and not (d.start_open or d.notif_open or d.power_open or d.ctx)
                           and not self.shell.viruses.gdi)
            if visible:
                cr = win.content_rect()
                tab.place((cr.x + self.area.x, cr.y + self.area.y, self.area.w, self.area.h), True)
            return
        tab.resize(self.area.w, self.area.h)
        img = tab.picture()
        if img is not None:
            if img.get_size() != self.area.size:
                s.fill((255, 255, 255), self.area)
            s.blit(img, self.area.topleft)
        else:
            ui.spinner(s, self.area.center, 16, ui.C["accent"])
        if tab.loading:
            t = (time.time() * 1.5) % 1.0
            pygame.draw.rect(s, ui.C["accent"], (int(self.area.w * t) - 120, self.area.y, 240, 3))

    def page_web_error(self, s):
        a = self.area
        ui.text(s, T("web_err_title"), (a.centerx, a.y + 120), 22, self.fg(), True, "center")
        key = "web_err_nobrowser" if self.web_err == "nobrowser" else "web_err_nostart"
        ui.text(s, T(key), (a.centerx, a.y + 160), 14, ui.C["sub"], anchor="center", maxw=a.w - 60)
        self.cbtn(s, (a.centerx - 70, a.y + 200, 140, 36), T("web_retry"), self.retry_web, "primary")

    def retry_web(self):
        from system import realweb
        realweb.ENGINE = None
        self.tab = None
        self.navigate(self.url, push=False)

    def chit(self, rect, action):
        r = pygame.Rect(rect).clip(self.area)
        if r.w > 0 and r.h > 0:
            self.hits.add(r, action)

    def cbtn(self, s, rect, label, action, style="normal", size=14, enabled=True):
        rect = pygame.Rect(rect)
        tmp = ui.Hits()
        ui.button(s, tmp, rect, label, action, self.mouse if self.area.collidepoint(self.mouse) else (-1, -1), style, size, enabled)
        if enabled:
            self.chit(rect, action)

    # ------------------------------------------------------------ pages
    def fg(self):
        return (26, 26, 26) if not ui.is_dark() else (235, 235, 235)

    def page_home(self, s):
        a = self.area
        y0 = a.y - self.scroll
        cx = a.centerx
        title_y = y0 + 90
        letters = "Merisearch"
        cols = [(66, 133, 244), (219, 68, 55), (244, 180, 0), (66, 133, 244), (15, 157, 88), (219, 68, 55),
                (66, 133, 244), (244, 180, 0), (15, 157, 88), (219, 68, 55)]
        total = sum(ui.text_w(ch, 48, True) for ch in letters)
        x = cx - total // 2
        for ch, col in zip(letters, cols):
            r = ui.text(s, ch, (x, title_y), 48, col, True)
            x = r.right
        sr = pygame.Rect(0, 0, min(560, a.w - 80), 44)
        sr.center = (cx, title_y + 110)
        self.search.placeholder = T("home_search_ph")
        if self.search not in self.inputs:
            self.inputs.append(self.search)
        self.search.draw(s, sr, ui.Hits(), self.mouse, 15, 22)
        self.chit(sr, self.search.focus_me)
        icons.draw_glyph_line(s, "search", (sr.right - 40, sr.y + 10, 24, 24), ui.C["sub"])
        # shortcut tiles
        tiles = [("download.app", DL, "installer"), (T("bm_news"), NEWS, "weather"), (T("bm_help"), HELP, "settings")]
        tw = 120
        x = cx - (len(tiles) * (tw + 16)) // 2
        ty = sr.bottom + 50
        for label, url, ic in tiles:
            r = pygame.Rect(x, ty, tw, 110)
            if r.collidepoint(self.mouse):
                ui.rrect(s, ui.C["hover"], r, 10)
            icons.draw_app(s, ic, (r.centerx, r.y + 14), 48, "midtop")
            ui.text(s, label, (r.centerx, r.y + 78), 13, self.fg(), anchor="midtop", maxw=tw - 8)
            self.chit(r, lambda u=url: self.navigate(u))
            x += tw + 16
        ui.text(s, T("home_offline_note"), (cx, ty + 160), 12, ui.C["sub"], anchor="center")
        return ty + 200 - y0

    def page_search(self, s, q):
        a = self.area
        y = a.y - self.scroll + 24
        x = a.x + 40
        ui.text(s, T("search_results_for", q=q), (x, y), 20, self.fg(), True)
        y += 44
        results = [
            (DL, "download.app - " + T("dl_tagline"), T("search_dl_desc")),
            (HELP, T("page_help") + " - Mericigo", T("search_help_desc")),
            (NEWS, T("page_news"), T("search_news_desc")),
        ]
        ql = q.lower()
        results.sort(key=lambda r: 0 if any(wd in (r[1] + r[2]).lower() for wd in ql.split()) else 1)
        for url, title, desc in results:
            ui.text(s, "https://" + url, (x, y), 12, (0, 128, 0) if not ui.is_dark() else (120, 200, 120))
            r = ui.text(s, title, (x, y + 18), 18, (26, 13, 171) if not ui.is_dark() else (138, 180, 248))
            if r.collidepoint(self.mouse):
                pygame.draw.line(s, (26, 13, 171), (r.x, r.bottom), (r.right, r.bottom))
            self.chit(r, lambda u=url: self.navigate(u))
            ui.text_block(s, desc, (x, y + 46), 13, min(640, a.w - 80), ui.C["sub"])
            y += 100
        return y + 20 - (a.y - self.scroll)

    def page_error(self, s, site):
        a = self.area
        y = a.y - self.scroll + 80
        x = a.x + max(40, a.w // 2 - 300)
        pygame.draw.rect(s, ui.C["sub"], (x, y, 50, 36), 3, border_radius=4)
        pygame.draw.line(s, ui.C["sub"], (x + 8, y + 8), (x + 42, y + 28), 3)
        ui.text(s, T("err_title"), (x, y + 60), 24, self.fg(), True)
        yy = ui.text_block(s, T("err_body", site=site), (x, y + 100), 14, 560, ui.C["sub"])
        ui.text(s, "ERR_MERICIGO_OFFLINE_SIMULATION", (x, yy + 10), 11, ui.C["sub"])
        self.cbtn(s, (x, yy + 44, 160, 34), "download.app", lambda: self.navigate(DL), "accent")
        return yy + 120 - (a.y - self.scroll)

    def page_news(self, s):
        a = self.area
        y0 = a.y - self.scroll
        pygame.draw.rect(s, (180, 30, 40), (a.x, y0, a.w, 70))
        ui.text(s, T("page_news"), (a.x + 30, y0 + 35), 28, (255, 255, 255), True, "midleft")
        ui.text(s, lang.fmt_date_long(time.localtime()), (a.right - 30, y0 + 35), 13, (255, 230, 230), anchor="midright")
        y = y0 + 96
        for i in range(1, 7):
            col = [(0, 120, 215), (16, 140, 60), (200, 120, 0), (140, 70, 200), (0, 150, 170), (210, 60, 100)][i - 1]
            r = pygame.Rect(a.x + 30, y, a.w - 60, 92)
            ui.rrect(s, col, (r.x, r.y, 130, 92), 6)
            icons.draw_app(s, ["weather", "music", "snake", "browser", "calendar", "paint"][i - 1], (r.x + 65, r.centery), 44, "center")
            ui.text(s, T(f"news_{i}_t"), (r.x + 150, r.y + 8), 17, self.fg(), True, maxw=r.w - 160)
            ui.text_block(s, T(f"news_{i}_b"), (r.x + 150, r.y + 36), 13, r.w - 160, ui.C["sub"], max_lines=2)
            y += 108
        return y - y0 + 20

    def page_help(self, s):
        a = self.area
        y0 = a.y - self.scroll
        x = a.x + 40
        y = y0 + 30
        ui.logo(s, (x + 24, y + 24), 44)
        ui.text(s, T("page_help"), (x + 64, y + 24), 26, self.fg(), True, "midleft")
        y += 80
        for i in range(1, 10):
            ui.text(s, "•", (x, y), 15, ui.C["accent"])
            y = ui.text_block(s, T(f"help_{i}"), (x + 20, y), 14, min(760, a.w - 100), self.fg()) + 10
        return y - y0 + 20

    def page_download(self, s):
        a = self.area
        dm = self.shell.downloads
        y0 = a.y - self.scroll
        fg = self.fg()
        # header
        hdr = pygame.Rect(a.x, y0, a.w, 150)
        for i in range(hdr.h):
            pygame.draw.line(s, ui.mix((60, 40, 170), (0, 140, 220), i / hdr.h), (hdr.x, hdr.y + i), (hdr.right, hdr.y + i))
        for k in range(6):
            pygame.draw.circle(s, ui.mix((90, 70, 200), (40, 170, 240), k / 6), (hdr.right - 80 - k * 60, hdr.y + 40 + (k % 2) * 60), 30 + k * 4, 2)
        lg = pygame.Rect(hdr.x + 36, hdr.y + 36, 64, 64)
        ui.rrect(s, (255, 255, 255), lg, 16)
        icons.draw_glyph_line(s, "download", lg, (60, 60, 190), 2)
        pygame.draw.line(s, (60, 60, 190), (lg.centerx, lg.y + 18), (lg.centerx, lg.y + 36), 4)
        ui.text(s, "download.app", (lg.right + 20, hdr.y + 44), 34, (255, 255, 255), True)
        ui.text(s, T("dl_tagline"), (lg.right + 22, hdr.y + 92), 15, (225, 230, 255))
        y = hdr.bottom + 26
        pad = 30
        ui.text(s, T("dl_all_apps"), (a.x + pad, y), 20, fg, True)
        ui.text(s, T("dl_count", n=len(registry.downloadable())), (a.x + pad, y + 30), 13, ui.C["sub"])
        y += 66
        # cards grid
        cw_avail = a.w - pad * 2
        cols = max(1, min(4, cw_avail // 290))
        gap = 14
        card_w = (cw_avail - gap * (cols - 1)) // cols
        card_h = 168
        card_bg = (248, 249, 252) if not ui.is_dark() else (40, 40, 44)
        for i, aid in enumerate(registry.downloadable()):
            cx = a.x + pad + (i % cols) * (card_w + gap)
            cy = y + (i // cols) * (card_h + gap)
            r = pygame.Rect(cx, cy, card_w, card_h)
            hov = r.collidepoint(self.mouse) and self.area.collidepoint(self.mouse)
            ui.rrect(s, card_bg, r, 10)
            ui.rrect(s, ui.C["accent"] if hov else ui.C["border"], r, 10, 1)
            icons.draw_app(s, aid, (r.x + 16, r.y + 16), 52)
            ui.text(s, T("app_" + aid), (r.x + 82, r.y + 20), 16, fg, True, maxw=card_w - 96)
            ui.text(s, T("dl_meta", v=f"1.{(i * 3) % 9}.{i + 2}"), (r.x + 82, r.y + 44), 11, ui.C["sub"])
            ui.text_block(s, T("desc_" + aid), (r.x + 16, r.y + 80), 12, card_w - 32, ui.C["sub"], max_lines=2)
            br = pygame.Rect(r.right - 136, r.bottom - 44, 122, 32)
            job = dm.downloading(aid)
            if self.shell.is_installed(aid):
                ui.rrect(s, ui.C["hover"], br, 5)
                icons.draw_glyph_line(s, "check", (br.x + 6, br.y + 6, 20, 20), (16, 140, 60))
                ui.text(s, T("dl_btn_installed"), (br.x + 28, br.centery), 13, ui.C["sub"], anchor="midleft")
                self.chit(br, lambda x=aid: self.shell.open_app(x))
            elif job:
                ui.rrect(s, ui.C["hover"], br, 5)
                frac = job.progress if len(job.app_ids) == 1 else max(0, min(1, job.progress * len(job.app_ids) - job.app_ids.index(aid)))
                ui.rrect(s, ui.C["accent"], (br.x, br.y, int(br.w * frac), br.h), 5)
                label = lang.pct(int(frac * 100)) if frac > 0 else T("dl_queued")
                ui.text(s, label, br.center, 13, fg, True, "center")
            elif dm.downloaded(aid):
                self.cbtn(s, br, T("dl_btn_install"), lambda x=aid: self.shell.open_app("installer", app_id=x), "normal", 13)
            else:
                self.cbtn(s, br, T("dl_btn_download"), lambda x=aid: dm.start(x), "accent", 13)
            ui.text(s, T("dl_time_one"), (r.x + 16, r.bottom - 28), 11, ui.C["sub"], anchor="midleft")
        rows = math.ceil(len(registry.downloadable()) / cols)
        y += rows * (card_h + gap) + 20
        # download all
        box = pygame.Rect(a.x + pad, y, cw_avail, 110)
        ui.rrect(s, (236, 242, 255) if not ui.is_dark() else (34, 44, 66), box, 12)
        ui.text(s, T("dl_all_title"), (box.x + 24, box.y + 22), 20, fg, True)
        ui.text_block(s, T("dl_all_body", n=len(registry.downloadable())), (box.x + 24, box.y + 56), 13, box.w - 300, ui.C["sub"])
        btn = pygame.Rect(box.right - 244, box.centery - 24, 220, 48)
        all_job = next((j for j in dm.active() if len(j.app_ids) > 1), None)
        if all_job:
            ui.rrect(s, ui.C["hover"], btn, 8)
            ui.rrect(s, ui.C["accent"], (btn.x, btn.y, int(btn.w * all_job.progress), btn.h), 8)
            ui.text(s, f"{lang.pct(int(all_job.progress * 100))}  •  {T('dl_sec_left', sec=int(math.ceil(all_job.remaining)))}", btn.center, 14, fg, True, "center")
        else:
            self.cbtn(s, btn, T("dl_btn_all"), lambda: dm.start_all(registry.downloadable()), "accent", 16)
        y = box.bottom + 30
        ui.text(s, T("dl_footer"), (a.centerx, y), 12, ui.C["sub"], anchor="midtop")
        return y + 40 - y0

    # ------------------------------------------------------------ virus.store (fake viruses)
    def page_virus(self, s):
        from system import viruses as vz
        a = self.area
        dm = self.shell.downloads
        y0 = a.y - self.scroll
        s.fill((10, 8, 10), a)
        red, dim = (220, 30, 40), (150, 120, 125)
        # header
        hdr = pygame.Rect(a.x, y0, a.w, 140)
        for i in range(hdr.h):
            pygame.draw.line(s, ui.mix((60, 0, 6), (12, 4, 6), i / hdr.h), (hdr.x, hdr.y + i), (hdr.right, hdr.y + i))
        for i in range(0, hdr.h, 3):
            pygame.draw.line(s, (0, 0, 0), (hdr.x, hdr.y + i), (hdr.right, hdr.y + i))
        icons.skull(s, (hdr.x + 66, hdr.y + 72), 54, red)
        ui.text(s, "free.hack", (hdr.x + 116, hdr.y + 36), 38, (60, 255, 90), True, mono=True)
        ui.text(s, T("vs_tagline"), (hdr.x + 120, hdr.y + 90), 14, (220, 170, 170), mono=True)
        y = hdr.bottom + 22
        pad = 30
        order = vz.visible_order()
        ui.text(s, T("vs_count", n=len(order)), (a.x + pad, y), 14, dim, mono=True)
        if self.shell.data.get("reduce_flashing"):
            ui.text(s, T("vs_reduce_on"), (a.right - pad, y), 13, (120, 200, 140), anchor="topright", mono=True)
        y += 34
        cw_avail = a.w - pad * 2
        cols = max(1, min(4, cw_avail // 290))
        gap = 14
        card_w = (cw_avail - gap * (cols - 1)) // cols
        card_h = 178
        for i, vid in enumerate(order):
            aid = "v:" + vid
            cx = a.x + pad + (i % cols) * (card_w + gap)
            cy = y + (i // cols) * (card_h + gap)
            r = pygame.Rect(cx, cy, card_w, card_h)
            hov = r.collidepoint(self.mouse) and self.area.collidepoint(self.mouse)
            ui.rrect(s, (24, 14, 16), r, 8)
            ui.rrect(s, red if hov else (70, 24, 28), r, 8, 1)
            icons.draw_app(s, aid, (r.x + 14, r.y + 14), 50)
            ui.text(s, vz.exe_name(vid), (r.x + 76, r.y + 16), 16, (240, 230, 230), True, mono=True, maxw=card_w - 90)
            danger = vz.VIRUSES[vid][1]
            ui.text(s, T("vs_danger"), (r.x + 76, r.y + 44), 11, dim)
            ui.text(s, T("vs_real", name=T("vname_" + vid)), (r.right - 14, r.y + 44), 10, (120, 90, 95), anchor="topright")
            dx = r.x + 76 + ui.text_w(T("vs_danger"), 11) + 14
            for k in range(5):
                icons.skull(s, (dx + k * 18, r.y + 51), 12, red if k < danger else (60, 40, 44))
            ui.text_block(s, T("desc_" + aid), (r.x + 14, r.y + 80), 12, card_w - 28, (200, 180, 182), max_lines=3)
            br = pygame.Rect(r.right - 136, r.bottom - 42, 122, 30)
            job = dm.downloading(aid)
            if job:
                ui.rrect(s, (50, 20, 24), br, 5)
                ui.rrect(s, red, (br.x, br.y, int(br.w * job.progress), br.h), 5)
                ui.text(s, lang.pct(int(job.progress * 100)), br.center, 13, (255, 255, 255), True, "center")
            elif dm.downloaded(aid):
                bhov = br.collidepoint(self.mouse)
                ui.rrect(s, (70, 30, 34) if bhov else (50, 20, 24), br, 5)
                ui.rrect(s, red, br, 5, 1)
                ui.text(s, T("exp_open"), br.center, 13, (255, 220, 220), anchor="center")
                self.chit(br, lambda x=aid: self.shell.open_app("installer", app_id=x))
            else:
                bhov = br.collidepoint(self.mouse)
                ui.rrect(s, (240, 50, 60) if bhov else red, br, 5)
                ui.text(s, T("dl_btn_download"), br.center, 13, (255, 255, 255), True, "center")
                self.chit(br, lambda x=aid: dm.start(x))
            ui.text(s, "~ 1 s", (r.x + 14, r.bottom - 27), 11, dim, anchor="midleft")
        rows = math.ceil(len(order) / cols)
        y += rows * (card_h + gap) + 16
        y = ui.text_block(s, T("vs_footer"), (a.x + pad, y), 12, cw_avail, (170, 140, 140)) + 30
        # first visit: photosensitivity warning
        if not self.shell.data.get("flash_warned"):
            ui.rrect(s, (0, 0, 0, 170), a, 0)
            self.hits.block(a)
            box = pygame.Rect(0, 0, 480, 220)
            box.center = (a.centerx, a.y + min(a.h, 420) // 2)
            ui.rrect(s, (30, 18, 20), box, 10)
            ui.rrect(s, red, box, 10, 2)
            s.blit(icons.warning_icon(40), (box.x + 22, box.y + 22))
            ui.text(s, T("vs_warn_title"), (box.x + 76, box.y + 32), 18, (255, 230, 230), True)
            ui.text_block(s, T("vs_warn_body"), (box.x + 24, box.y + 78), 14, box.w - 48, (230, 205, 205))
            ok = pygame.Rect(box.right - 124, box.bottom - 52, 104, 36)
            ui.rrect(s, (240, 50, 60) if ok.collidepoint(self.mouse) else red, ok, 6)
            ui.text(s, T("btn_ok"), ok.center, 15, (255, 255, 255), True, "center")
            self.hits.add(ok, self.accept_warning)
        return y - y0

    def accept_warning(self):
        self.shell.data["flash_warned"] = True
        self.shell.save()
