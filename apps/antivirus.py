"""Mericigo Antivirus: protection status, manual scan, quarantine, history."""
import random
import time
import pygame
from apps.base import App
from lang import T
from system import ui, icons
from system.antivirus import install_path

PAGES = ["home", "scan", "quarantine", "history"]


def shield(surf, center, size, ok):
    x, y = center
    s = size
    col = (16, 140, 60) if ok else (200, 40, 40)
    pts = [(x, y - s // 2), (x + s * 0.42, y - s * 0.32), (x + s * 0.38, y + s * 0.12), (x, y + s // 2),
           (x - s * 0.38, y + s * 0.12), (x - s * 0.42, y - s * 0.32)]
    pygame.draw.polygon(surf, col, pts)
    w = max(3, s // 12)
    if ok:
        pygame.draw.lines(surf, (255, 255, 255), False, [(x - s * 0.18, y), (x - s * 0.04, y + s * 0.14), (x + s * 0.2, y - s * 0.14)], w)
    else:
        d = s * 0.15
        pygame.draw.line(surf, (255, 255, 255), (x - d, y - d), (x + d, y + d), w)
        pygame.draw.line(surf, (255, 255, 255), (x + d, y - d), (x - d, y + d), w)


class AntivirusApp(App):
    app_id = "antivirus"
    size = (860, 560)
    min_size = (700, 460)
    single_instance = True

    def __init__(self, shell, page="home", **kw):
        super().__init__(shell)
        self.page = page if page in PAGES else "home"
        self.scan_t = None
        self.scan_done = False
        self.results = []
        self.scan_paths = []

    def reopen(self, page=None, **kw):
        if page in PAGES:
            self.page = page

    @property
    def av(self):
        return self.shell.av

    def start_scan(self):
        from system import ownerpack as _op
        _op.event(self.shell, "use:scan")
        self.page = "scan"
        self.scan_t = 0.0
        self.scan_done = False
        self.results = []
        user = self.shell.user.get("name", "user")
        self.scan_paths = [f"C:\\Users\\{user}\\{f}\\" for f in ("Desktop", "Documents", "Downloads")] + \
                          ["C:\\Program Files\\Mericigo\\", "C:\\Program Files\\free.hack\\", "C:\\Mericigo\\System32\\"]

    def update(self, dt):
        if self.scan_t is not None and not self.scan_done:
            self.scan_t += dt
            if self.scan_t >= 4.0:
                self.scan_done = True
                self.results = self.av.threats()
                if self.results and self.av.on:
                    from system import sound
                    sound.alarm()

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        side = pygame.Rect(0, 0, 220, h)
        pygame.draw.rect(s, C["bg"], side)
        shield(s, (34, 34), 30, self.av.on)
        ui.text(s, T("av_name"), (58, 34), 15, bold=True, anchor="midleft")
        for i, p in enumerate(PAGES):
            r = pygame.Rect(10, 76 + i * 40, 200, 36)
            if p == self.page:
                ui.rrect(s, C["hover"], r, 5)
                ui.rrect(s, C["accent"], (r.x, r.y + 9, 3, 18), 2)
            elif r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 5)
            ui.text(s, T("av_page_" + p), (r.x + 16, r.centery), 13, anchor="midleft")
            self.hits.add(r, lambda x=p: setattr(self, "page", x))
        x = side.right + 28
        cw = w - x - 28
        getattr(self, "page_" + self.page)(s, x, 24, cw)

    def card(self, s, x, y, cw, hgt):
        r = pygame.Rect(x, y, cw, hgt)
        ui.rrect(s, ui.C["panel"], r, 8)
        ui.rrect(s, ui.C["border"], r, 8, 1)
        return r

    def switch_row(self, s, x, y, cw, title, sub, on, fn):
        r = self.card(s, x, y, cw, 64)
        ui.text(s, title, (r.x + 18, r.y + 14), 14)
        ui.text(s, sub, (r.x + 18, r.y + 38), 12, ui.C["sub"], maxw=cw - 200)
        ui.toggle(s, self.hits, (r.right - 64, r.centery - 11, 46, 22), on, fn, self.mouse, T("sw_on"), T("sw_off"))
        self.hits.add(r, fn)
        return r.bottom + 10

    # ------------------------------------------------------------ pages
    def page_home(self, s, x, y, cw):
        C = ui.C
        on = self.av.on
        r = self.card(s, x, y, cw, 140)
        shield(s, (r.x + 70, r.centery), 86, on)
        ui.text(s, T("av_protected") if on else T("av_unprotected"), (r.x + 130, r.y + 36), 20, bold=True)
        ui.text_block(s, T("av_protected_sub") if on else T("av_unprotected_sub"), (r.x + 130, r.y + 70), 13, cw - 160, C["sub"])
        if not on:
            self.button(s, (r.right - 170, r.y + 96, 150, 32), T("av_turn_on"), lambda: self.av.set_on(True), "accent", size=13)
        y = r.bottom + 16
        y = self.switch_row(s, x, y, cw, T("av_realtime"), T("av_realtime_sub"), on, lambda: self.av.set_on(not self.av.on))
        y = self.switch_row(s, x, y, cw, T("av_smartscreen"), T("av_smartscreen_sub"), self.av.smartscreen,
                            lambda: self.av.set_smartscreen(not self.av.smartscreen))
        y += 8
        self.button(s, (x, y, 180, 36), T("av_quick_scan"), self.start_scan, "accent")
        n = len(self.av.threats())
        ui.text(s, T("av_threats_now", n=n) if n else T("av_no_threats"), (x + 196, y + 18), 13,
                (200, 40, 40) if n else C["sub"], anchor="midleft")

    def page_scan(self, s, x, y, cw):
        C = ui.C
        ui.text(s, T("av_page_scan"), (x, y), 22, bold=True)
        y += 46
        if self.scan_t is None:
            ui.text_block(s, T("av_scan_intro"), (x, y), 13, cw, C["sub"])
            self.button(s, (x, y + 50, 180, 36), T("av_quick_scan"), self.start_scan, "accent")
            return
        if not self.scan_done:
            p = self.scan_t / 4.0
            path = self.scan_paths[min(len(self.scan_paths) - 1, int(p * len(self.scan_paths)))]
            ui.text(s, T("av_scanning"), (x, y), 15, bold=True)
            ui.text(s, path + "".join(random.choice("abcdefghijklmnop") for _ in range(6)) + ".dll", (x, y + 26), 12, C["sub"])
            bar = pygame.Rect(x, y + 56, cw, 10)
            ui.rrect(s, C["border"], bar, 5)
            ui.rrect(s, C["accent"], (bar.x, bar.y, int(bar.w * p), bar.h), 5)
            ui.text(s, T("av_files_scanned", n=int(p * 4817)), (x, y + 76), 12, C["sub"])
            return
        if not self.results:
            shield(s, (x + 30, y + 26), 44, True)
            ui.text(s, T("av_scan_clean"), (x + 66, y + 26), 16, bold=True, anchor="midleft")
            self.button(s, (x, y + 70, 150, 32), T("av_scan_again"), self.start_scan, size=13)
            return
        ui.text(s, T("av_scan_found", n=len(self.results)), (x, y), 16, (200, 40, 40), True)
        y += 34
        # refresh: a threat may have been removed meanwhile
        cur = self.av.threats()
        self.results = [t for t in self.results if t in cur]
        for vid, where, path in self.results[:7]:
            r = self.card(s, x, y, cw, 54)
            icons.draw_app(s, "v:" + vid, (r.x + 12, r.centery), 30, "midleft")
            ui.text(s, "Trojan:Mericigo/" + vid.capitalize() + ".FAKE", (r.x + 52, r.y + 9), 13, (200, 40, 40), True)
            ui.text(s, path, (r.x + 52, r.y + 30), 11, C["sub"], maxw=cw - 300)
            self.button(s, (r.right - 222, r.centery - 15, 110, 30), T("av_quarantine"), lambda v=vid: self.av.quarantine(v), size=12)
            self.button(s, (r.right - 104, r.centery - 15, 90, 30), T("av_delete"), lambda v=vid: self.av.delete(v), "danger", size=12)
            y += 60
        if not self.results:
            self.scan_t = None

    def page_quarantine(self, s, x, y, cw):
        C = ui.C
        ui.text(s, T("av_page_quarantine"), (x, y), 22, bold=True)
        y += 46
        q = list(self.shell.data.get("quarantine", []))
        if not q:
            ui.text(s, T("av_quarantine_empty"), (x, y), 13, C["sub"])
            return
        for vid in q:
            r = self.card(s, x, y, cw, 54)
            icons.draw_app(s, "v:" + vid, (r.x + 12, r.centery), 30, "midleft")
            ui.text(s, self.av.name(vid), (r.x + 52, r.y + 9), 13, bold=True)
            ui.text(s, install_path(vid), (r.x + 52, r.y + 30), 11, C["sub"], maxw=cw - 300)
            self.button(s, (r.right - 222, r.centery - 15, 110, 30), T("av_restore"), lambda v=vid: self.av.restore(v), size=12)
            self.button(s, (r.right - 104, r.centery - 15, 90, 30), T("av_delete"), lambda v=vid: self.av.delete(v), "danger", size=12)
            y += 60

    def page_history(self, s, x, y, cw):
        C = ui.C
        ui.text(s, T("av_page_history"), (x, y), 22, bold=True)
        y += 46
        hist = self.shell.data.get("av_history", [])
        if not hist:
            ui.text(s, T("av_history_empty"), (x, y), 13, C["sub"])
            return
        for e in hist[:10]:
            r = self.card(s, x, y, cw, 38)
            ui.text(s, time.strftime("%H:%M:%S", time.localtime(e["time"])), (r.x + 14, r.centery), 12, C["sub"], anchor="midleft")
            ui.text(s, self.av.name(e["vid"]), (r.x + 100, r.centery), 13, anchor="midleft")
            ui.text(s, T("av_act_" + e["action"]), (r.right - 14, r.centery), 12, anchor="midright")
            y += 44
