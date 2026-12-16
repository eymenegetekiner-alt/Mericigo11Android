"""Tuğla Kırma / Breakout - reward of the "all games" badge."""
import math
import random
import pygame
from apps.base import App
from lang import T
from system import ui

COLS, ROWS = 10, 6
ROW_COL = [(239, 71, 111), (255, 140, 66), (255, 209, 102), (6, 214, 160), (17, 138, 178), (120, 90, 220)]


class BreakoutApp(App):
    app_id = "breakout"
    size = (640, 560)
    min_size = (480, 440)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.level = 1
        self.score = 0
        self.lives = 3
        self.new_level()
        self.state = "ready"

    def best(self):
        return self.shell.data.setdefault("highscores", {}).get("breakout", 0)

    def new_level(self):
        self.bricks = {(i, j) for i in range(COLS) for j in range(ROWS)}
        self.reset_ball()

    def reset_ball(self):
        self.px = 0.5            # paddle centre (0..1 of play width)
        self.bx, self.by = 0.5, 0.0
        self.vx, self.vy = 0.0, 0.0
        self.stuck = True

    def launch(self):
        if self.stuck:
            sp = 0.55 + 0.06 * self.level
            a = random.uniform(-0.6, 0.6)
            self.vx, self.vy = math.sin(a) * sp, -math.cos(a) * sp
            self.stuck = False

    def geom(self):
        top = 44
        w, h = self.w, self.h
        return pygame.Rect(10, top, w - 20, h - top - 10)

    def on_event(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            g = self.geom()
            self.px = min(1, max(0, (ev.pos[0] - g.x) / g.w))
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_SPACE):
            if self.state in ("ready", "over", "won"):
                if self.state != "ready":
                    self.level, self.score, self.lives = 1, 0, 3
                    self.new_level()
                self.state = "play"
            elif self.state == "play":
                self.launch()

    def update(self, dt):
        if self.state != "play":
            return
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            self.px = max(0, self.px - dt * 1.2)
        if keys[pygame.K_RIGHT]:
            self.px = min(1, self.px + dt * 1.2)
        g = self.geom()
        pw = 0.16
        if self.stuck:
            self.bx, self.by = self.px, 0.9
            return
        steps = 4
        for _ in range(steps):
            self.bx += self.vx * dt / steps
            self.by += self.vy * dt / steps * (g.w / g.h)
            if self.bx < 0 or self.bx > 1:
                self.vx = -self.vx
                self.bx = min(1, max(0, self.bx))
            if self.by < 0:
                self.vy = abs(self.vy)
            # paddle
            if self.vy > 0 and 0.89 <= self.by <= 0.92 and abs(self.bx - self.px) < pw / 2 + 0.01:
                off = (self.bx - self.px) / (pw / 2)
                sp = math.hypot(self.vx, self.vy)
                a = off * 1.0
                self.vx, self.vy = math.sin(a) * sp, -abs(math.cos(a) * sp)
            # bricks
            bw, bh = 1 / COLS, 0.045
            i, j = int(self.bx / bw), int((self.by - 0.08) / bh)
            if 0 <= j < ROWS and (i, j) in self.bricks:
                self.bricks.discard((i, j))
                self.vy = -self.vy
                self.score += 10 * (ROWS - j)
                if not self.bricks:
                    self.level += 1
                    from system import ownerpack as _op
                    _op.stat(self.shell, "breakout", value=self.level)
                    if self.level > 5:
                        self.finish("won")
                        return
                    self.new_level()
                    return
            if self.by > 1.0:
                self.lives -= 1
                if self.lives <= 0:
                    self.finish("over")
                    return
                self.reset_ball()
                return

    def finish(self, state):
        self.state = state
        hs = self.shell.data.setdefault("highscores", {})
        if self.score > hs.get("breakout", 0):
            hs["breakout"] = self.score
            self.shell.save()

    def draw(self, s):
        s.fill((18, 16, 32))
        ui.text(s, T("bo_score", n=self.score), (14, 12), 15, (240, 240, 255), True)
        ui.text(s, T("bo_level", n=self.level), (self.w // 2, 12), 15, (200, 200, 230), anchor="midtop")
        ui.text(s, T("bo_lives", n=self.lives), (self.w - 14, 12), 15, (255, 120, 140), anchor="topright")
        g = self.geom()
        pygame.draw.rect(s, (28, 26, 48), g, border_radius=6)
        bw = g.w / COLS
        bh = g.h * 0.045
        for (i, j) in self.bricks:
            r = pygame.Rect(g.x + i * bw + 2, g.y + g.h * 0.08 + j * bh + 2, bw - 4, bh - 4)
            pygame.draw.rect(s, ROW_COL[j], r, border_radius=4)
        pw = 0.16 * g.w
        pr = pygame.Rect(g.x + self.px * g.w - pw / 2, g.y + g.h * 0.92, pw, 10)
        pygame.draw.rect(s, (230, 230, 255), pr, border_radius=5)
        bx, by = g.x + self.bx * g.w, g.y + self.by * g.h
        if self.stuck:
            by = pr.y - 8
        pygame.draw.circle(s, (255, 255, 255), (int(bx), int(by)), 7)
        if self.state != "play" or self.stuck:
            msg = {"ready": T("bo_title"), "over": T("bo_over"), "won": T("bo_won"), "play": ""}[self.state]
            if msg:
                ui.text(s, msg, (g.centerx, g.centery - 20), 30, (255, 255, 255), True, "center")
            ui.text(s, T("bo_hint"), (g.centerx, g.centery + 22), 14, (190, 190, 220), anchor="center")
            ui.text(s, T("sn_best", n=max(self.best(), self.score)), (g.centerx, g.centery + 50), 13, (160, 160, 200), anchor="center")
