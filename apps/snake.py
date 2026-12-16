"""Snake game."""
import random
import pygame
from apps.base import App
from lang import T
from system import ui

N = 20


class SnakeApp(App):
    app_id = "snake"
    size = (560, 600)
    min_size = (420, 470)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.reset()
        self.state = "ready"

    def best(self):
        return self.shell.data.setdefault("highscores", {}).get("snake", 0)

    def reset(self):
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.dir = (1, 0)
        self.queue = []
        self.score = 0
        self.acc = 0.0
        self.food = self.spawn()
        self.state = "play"

    def spawn(self):
        free = [(x, y) for x in range(N) for y in range(N) if (x, y) not in self.snake]
        return random.choice(free) if free else (0, 0)

    def on_event(self, ev):
        if ev.type != pygame.KEYDOWN:
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.state != "play":
                self.reset()
            return
        k = ev.key
        dirs = {pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
                pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0)}
        if k in (pygame.K_SPACE, pygame.K_RETURN):
            if self.state in ("ready", "over"):
                self.reset()
            elif self.state == "play":
                self.state = "pause"
            elif self.state == "pause":
                self.state = "play"
        elif k in dirs and self.state == "play":
            last = self.queue[-1] if self.queue else self.dir
            d = dirs[k]
            if d != (-last[0], -last[1]) and d != last and len(self.queue) < 3:
                self.queue.append(d)

    def update(self, dt):
        if self.state != "play":
            return
        self.acc += dt
        step = max(0.055, 0.13 - self.score * 0.002)
        while self.acc >= step:
            self.acc -= step
            if self.queue:
                self.dir = self.queue.pop(0)
            hx, hy = self.snake[0]
            nh = (hx + self.dir[0], hy + self.dir[1])
            if not (0 <= nh[0] < N and 0 <= nh[1] < N) or nh in self.snake[:-1]:
                self.state = "over"
                hs = self.shell.data.setdefault("highscores", {})
                if self.score > hs.get("snake", 0):
                    hs["snake"] = self.score
                    self.shell.save()
                return
            self.snake.insert(0, nh)
            if nh == self.food:
                self.score += 1
                from system import ownerpack as _op
                _op.stat(self.shell, "snake", value=self.score)
                self.food = self.spawn()
            else:
                self.snake.pop()

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        s.fill((20, 26, 20))
        ui.text(s, T("sn_score", n=self.score), (16, 14), 16, (230, 240, 230), True)
        ui.text(s, T("sn_best", n=max(self.best(), self.score)), (w - 16, 14), 14, (170, 200, 170), anchor="topright")
        cell = max(8, min((w - 32) // N, (h - 70) // N))
        bw = cell * N
        ox = (w - bw) // 2
        oy = 50 + (h - 60 - bw) // 2
        board = pygame.Rect(ox, oy, bw, bw)
        pygame.draw.rect(s, (30, 40, 30), board, border_radius=6)
        for y in range(N):
            for x in range(N):
                if (x + y) % 2 == 0:
                    pygame.draw.rect(s, (34, 46, 34), (ox + x * cell, oy + y * cell, cell, cell))
        fx, fy = self.food
        pygame.draw.circle(s, (235, 60, 60), (ox + fx * cell + cell // 2, oy + fy * cell + cell // 2), cell // 2 - 1)
        pygame.draw.line(s, (60, 170, 60), (ox + fx * cell + cell // 2, oy + fy * cell + 2), (ox + fx * cell + cell // 2 + 3, oy + fy * cell - 2), 2)
        n = len(self.snake)
        for i, (x, y) in enumerate(self.snake):
            col = ui.mix((120, 230, 90), (40, 140, 50), i / max(1, n))
            pygame.draw.rect(s, col, (ox + x * cell + 1, oy + y * cell + 1, cell - 2, cell - 2), border_radius=cell // 3)
        hx, hy = self.snake[0]
        ex = ox + hx * cell + cell // 2 + self.dir[0] * cell // 5
        ey = oy + hy * cell + cell // 2 + self.dir[1] * cell // 5
        for side in (-1, 1):
            px = ex + (self.dir[1] * side * cell // 4)
            py = ey + (self.dir[0] * side * cell // 4)
            pygame.draw.circle(s, (255, 255, 255), (px, py), max(2, cell // 7))
            pygame.draw.circle(s, (0, 0, 0), (px, py), max(1, cell // 14))
        if self.state != "play":
            ui.rrect(s, (0, 0, 0, 160), board, 6)
            msg = {"ready": T("sn_start"), "over": T("sn_over"), "pause": T("sn_paused")}[self.state]
            ui.text(s, msg, (board.centerx, board.centery - 20), 26, (255, 255, 255), True, "center")
            ui.text(s, T("sn_hint"), (board.centerx, board.centery + 20), 14, (200, 220, 200), anchor="center")
