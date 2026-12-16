"""Clock: analog/digital clock, stopwatch and timer."""
import math
import time
import pygame
from apps.base import App
from lang import T
import lang
from system import ui


def fmt_sw(t):
    m = int(t // 60)
    s = int(t % 60)
    cs = int((t * 100) % 100)
    return f"{m:02d}:{s:02d},{cs:02d}" if lang.current() == "tr" else f"{m:02d}:{s:02d}.{cs:02d}"


class ClockApp(App):
    app_id = "clock"
    size = (620, 480)
    min_size = (520, 420)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.tab = "clock"
        self.sw_t = 0.0
        self.sw_run = False
        self.laps = []
        self.tm_set = 300
        self.tm_left = 300.0
        self.tm_run = False
        self.ringing = 0.0

    def update(self, dt):
        if self.sw_run:
            self.sw_t += dt
        if self.tm_run:
            self.tm_left -= dt
            if self.tm_left <= 0:
                self.tm_left = 0
                self.tm_run = False
                self.ringing = 6.0
                self.shell.notify(T("app_clock"), T("ck_timer_done"), "clock")
        if self.ringing > 0:
            self.ringing = max(0, self.ringing - dt)

    def adj(self, d):
        if not self.tm_run:
            self.tm_set = max(5, min(99 * 60 + 59, self.tm_set + d))
            self.tm_left = float(self.tm_set)

    def on_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_SPACE:
            if self.tab == "stopwatch":
                self.sw_run = not self.sw_run
            elif self.tab == "timer":
                self.toggle_timer()

    def toggle_timer(self):
        if self.tm_left <= 0:
            self.tm_left = float(self.tm_set)
        self.tm_run = not self.tm_run
        self.ringing = 0

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        tabs = [("clock", T("ck_clock")), ("stopwatch", T("ck_stopwatch")), ("timer", T("ck_timer"))]
        tw = 150
        x0 = w // 2 - len(tabs) * tw // 2
        for i, (k, label) in enumerate(tabs):
            r = pygame.Rect(x0 + i * tw, 12, tw - 6, 34)
            self.button(s, r, label, lambda x=k: setattr(self, "tab", x), "accent" if self.tab == k else "ghost", size=13)
        getattr(self, "draw_" + self.tab)(s)

    def draw_clock(self, s):
        C = ui.C
        w, h = self.w, self.h
        now = time.localtime()
        frac = time.time() % 1
        cx, cy = w // 2 - 120, 70 + (h - 70) // 2
        R = min(150, (h - 110) // 2)
        pygame.draw.circle(s, C["panel"], (cx, cy), R)
        pygame.draw.circle(s, C["border"], (cx, cy), R, 2)
        for i in range(60):
            a = i / 60 * 2 * math.pi
            r1 = R - (14 if i % 5 == 0 else 7)
            pygame.draw.line(s, C["text"] if i % 5 == 0 else C["sub"],
                             (cx + math.sin(a) * r1, cy - math.cos(a) * r1),
                             (cx + math.sin(a) * (R - 4), cy - math.cos(a) * (R - 4)), 3 if i % 5 == 0 else 1)
        sec = now.tm_sec + frac
        mn = now.tm_min + sec / 60
        hr = (now.tm_hour % 12) + mn / 60
        for val, ln, wd, col in ((hr / 12, R * 0.5, 6, C["text"]), (mn / 60, R * 0.75, 4, C["text"]), (sec / 60, R * 0.85, 2, (232, 17, 35))):
            a = val * 2 * math.pi
            pygame.draw.line(s, col, (cx, cy), (cx + math.sin(a) * ln, cy - math.cos(a) * ln), wd)
        pygame.draw.circle(s, (232, 17, 35), (cx, cy), 5)
        tx = cx + R + 50
        ui.text(s, lang.fmt_time(now, seconds=True), (tx, cy - 40), 40, bold=True)
        ui.text(s, lang.fmt_date_long(now), (tx, cy + 16), 15, C["sub"])
        ui.text(s, "Europe/Istanbul" if self.shell.data.get("region") == "TR" else time.strftime("%Z"), (tx, cy + 44), 12, C["sub"])

    def draw_stopwatch(self, s):
        C = ui.C
        w, h = self.w, self.h
        ui.text(s, fmt_sw(self.sw_t), (w // 2, 120), 64, bold=True, anchor="center")
        bw = 120
        y = 180
        self.button(s, (w // 2 - bw * 3 // 2 - 10, y, bw, 38), T("ck_stop") if self.sw_run else T("ck_start"),
                    lambda: setattr(self, "sw_run", not self.sw_run), "accent")
        self.button(s, (w // 2 - bw // 2, y, bw, 38), T("ck_lap"),
                    lambda: self.laps.insert(0, self.sw_t) if self.sw_run else None, enabled=self.sw_run)
        self.button(s, (w // 2 + bw // 2 + 10, y, bw, 38), T("ck_reset"),
                    lambda: (setattr(self, "sw_t", 0.0), setattr(self, "sw_run", False), self.laps.clear()))
        y += 60
        for i, lap in enumerate(self.laps[:8]):
            n = len(self.laps) - i
            prev = self.laps[i + 1] if i + 1 < len(self.laps) else 0
            ui.text(s, T("ck_lap_n", n=n), (w // 2 - 160, y), 14, C["sub"])
            ui.text(s, fmt_sw(lap - prev), (w // 2, y), 14, anchor="midtop")
            ui.text(s, fmt_sw(lap), (w // 2 + 160, y), 14, anchor="topright")
            y += 24

    def draw_timer(self, s):
        C = ui.C
        w, h = self.w, self.h
        cx, cy = w // 2, 70 + (h - 140) // 2
        R = min(120, (h - 200) // 2)
        frac = self.tm_left / max(1, self.tm_set)
        pygame.draw.circle(s, C["border"], (cx, cy), R, 8)
        if frac > 0:
            rect = pygame.Rect(cx - R, cy - R, R * 2, R * 2)
            pygame.draw.arc(s, C["accent"], rect, math.pi / 2, math.pi / 2 + frac * 2 * math.pi, 8)
        left = int(math.ceil(self.tm_left))
        col = (232, 17, 35) if self.ringing > 0 and int(self.ringing * 4) % 2 == 0 else C["text"]
        ui.text(s, f"{left // 60:02d}:{left % 60:02d}", (cx, cy), 44, col, True, "center")
        if not self.tm_run:
            for i, (lbl, d) in enumerate((("-1m", -60), ("-10s", -10), ("+10s", 10), ("+1m", 60))):
                bx = cx - R - 172 + i * 76 if i < 2 else cx + R + 20 + (i - 2) * 76
                self.button(s, (bx, cy - 16, 70, 32), lbl, lambda x=d: self.adj(x), size=12)
        by = cy + R + 26
        self.button(s, (cx - 130, by, 120, 38), T("ck_pause") if self.tm_run else T("ck_start"), self.toggle_timer, "accent")
        self.button(s, (cx + 10, by, 120, 38), T("ck_reset"),
                    lambda: (setattr(self, "tm_run", False), setattr(self, "tm_left", float(self.tm_set)), setattr(self, "ringing", 0)))
        if not self.tm_run:
            for i, m in enumerate((1, 3, 5, 10)):
                self.button(s, (cx - 170 + i * 86, by + 52, 80, 28), T("ck_min", n=m),
                            lambda x=m: (setattr(self, "tm_set", x * 60), setattr(self, "tm_left", float(x * 60))), "ghost", size=12)
