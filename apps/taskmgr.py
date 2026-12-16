"""Task Manager: lists open windows and can end them."""
import math
import random
import pygame
from apps.base import App
from lang import T
import lang
from system import ui, icons


class TaskManagerApp(App):
    app_id = "taskmgr"
    size = (780, 540)
    min_size = (600, 420)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.sel = None
        self.cpu_hist = [10.0] * 60
        self.mem_hist = [40.0] * 60
        self.t = 0.0
        self.acc = 0.0
        self.stats = {}

    def windows(self):
        return list(self.shell.desktop.wm.windows) if self.shell.desktop else []

    def update(self, dt):
        self.t += dt
        self.acc += dt
        if self.acc >= 0.5:
            self.acc = 0
            wins = self.windows()
            for wdw in wins:
                st = self.stats.setdefault(wdw.id, {"cpu": 0.0, "mem": random.randint(30, 160)})
                busy = 6 if wdw.app.app_id in ("snake", "music", "paint", "browser") else 1.5
                st["cpu"] = max(0.0, min(40.0, random.gauss(busy, busy / 2)))
                st["mem"] = max(10, st["mem"] + random.randint(-3, 4))
            cpu = 4 + sum(self.stats.get(wd.id, {}).get("cpu", 0) for wd in wins) + random.random() * 4
            mem = 28 + sum(self.stats.get(wd.id, {}).get("mem", 0) for wd in wins) / 80 + random.random()
            self.cpu_hist = self.cpu_hist[1:] + [min(100, cpu)]
            self.mem_hist = self.mem_hist[1:] + [min(100, mem)]

    def end_task(self):
        for wdw in self.windows():
            if wdw.id == self.sel:
                self.shell.desktop.wm.close(wdw)
                self.sel = None
                return

    def on_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_DELETE:
            self.end_task()

    def graph(self, s, r, hist, col, label, value):
        C = ui.C
        ui.rrect(s, C["panel"], r, 6)
        ui.rrect(s, C["border"], r, 6, 1)
        ui.text(s, label, (r.x + 12, r.y + 10), 13, bold=True)
        ui.text(s, value, (r.right - 12, r.y + 10), 13, C["sub"], anchor="topright")
        g = pygame.Rect(r.x + 12, r.y + 34, r.w - 24, r.h - 44)
        for k in range(1, 4):
            y = g.y + g.h * k // 4
            pygame.draw.line(s, C["border"], (g.x, y), (g.right, y))
        pts = [(g.x + i * g.w / (len(hist) - 1), g.bottom - g.h * v / 100) for i, v in enumerate(hist)]
        poly = [(px - g.x, py - g.y) for px, py in pts] + [(g.w, g.h), (0, g.h)]
        tmp = pygame.Surface(g.size, pygame.SRCALPHA)
        pygame.draw.polygon(tmp, (*col, 50), poly)
        s.blit(tmp, g.topleft)
        pygame.draw.lines(s, col, False, pts, 2)

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        gw = (w - 36) // 2
        self.graph(s, pygame.Rect(12, 12, gw, 130), self.cpu_hist, (0, 120, 215), T("tm_cpu"), lang.pct(f"{self.cpu_hist[-1]:.0f}"))
        self.graph(s, pygame.Rect(24 + gw, 12, gw, 130), self.mem_hist, (140, 70, 200), T("tm_mem"),
                   f"{self.mem_hist[-1] * 0.16:.1f} / 16 GB")
        y = 158
        ui.text(s, T("tm_processes"), (14, y), 15, bold=True)
        self.button(s, (w - 140, y - 6, 126, 30), T("tm_end"), self.end_task, "accent", size=13, enabled=self.sel is not None)
        y += 34
        cols = [(T("col_name"), 46), (T("tm_status"), w - 380), (T("tm_cpu"), w - 220), (T("tm_mem_short"), w - 110)]
        for label, x in cols:
            ui.text(s, label, (x, y), 12, C["sub"])
        pygame.draw.line(s, C["border"], (12, y + 22), (w - 12, y + 22))
        y += 28
        wins = self.windows()
        if not any(wd.id == self.sel for wd in wins):
            self.sel = None
        for wdw in reversed(wins):
            if y > h - 30:
                break
            r = pygame.Rect(8, y, w - 16, 32)
            if wdw.id == self.sel:
                ui.rrect(s, C["sel"], r, 4)
            elif r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 4)
            icons.draw_app(s, wdw.app.icon_id, (18, r.centery), 20, "midleft")
            ui.text(s, wdw.title, (46, r.centery), 13, anchor="midleft", maxw=w - 450)
            ui.text(s, T("tm_minimized") if wdw.minimized else T("tm_running"), (w - 380, r.centery), 13, C["sub"], anchor="midleft")
            st = self.stats.get(wdw.id, {"cpu": 0, "mem": 50})
            ui.text(s, lang.pct(f"{st['cpu']:.1f}"), (w - 220, r.centery), 13, anchor="midleft")
            ui.text(s, f"{st['mem']:.0f} MB", (w - 110, r.centery), 13, anchor="midleft")
            self.hits.add(r, lambda k=wdw.id: setattr(self, "sel", k))
            y += 34
        ui.text(s, T("tm_count", n=len(wins)), (14, h - 14), 12, C["sub"], anchor="midleft")
