"""Minesweeper."""
import random
import time
import pygame
from apps.base import App
from lang import T
from system import ui

LEVELS = {"easy": (9, 9, 10), "medium": (16, 16, 40)}
NUM_COL = {1: (25, 118, 210), 2: (56, 142, 60), 3: (211, 47, 47), 4: (123, 31, 162),
           5: (255, 143, 0), 6: (0, 151, 167), 7: (66, 66, 66), 8: (120, 120, 120)}


class MinesweeperApp(App):
    app_id = "minesweeper"
    size = (520, 600)
    min_size = (420, 500)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.level = "easy"
        self.new()

    def new(self, level=None):
        if level:
            self.level = level
        self.cols, self.rows, self.mines_n = LEVELS[self.level]
        self.mines = set()
        self.open = set()
        self.flags = set()
        self.state = "ready"
        self.start_t = None
        self.end_t = None
        self.boom = None

    def neighbors(self, c):
        x, y = c
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (dx or dy) and 0 <= x + dx < self.cols and 0 <= y + dy < self.rows:
                    yield (x + dx, y + dy)

    def count(self, c):
        return sum(1 for n in self.neighbors(c) if n in self.mines)

    def place(self, safe):
        cells = [(x, y) for x in range(self.cols) for y in range(self.rows)
                 if (x, y) != safe and (x, y) not in set(self.neighbors(safe))]
        self.mines = set(random.sample(cells, self.mines_n))

    def reveal(self, c):
        if self.state in ("won", "lost") or c in self.flags or c in self.open:
            return
        if self.state == "ready":
            self.place(c)
            self.state = "play"
            self.start_t = time.time()
        if c in self.mines:
            self.state = "lost"
            self.boom = c
            self.end_t = time.time()
            return
        stack = [c]
        while stack:
            cur = stack.pop()
            if cur in self.open or cur in self.flags:
                continue
            self.open.add(cur)
            if self.count(cur) == 0:
                stack.extend(n for n in self.neighbors(cur) if n not in self.open)
        if len(self.open) == self.cols * self.rows - self.mines_n:
            self.state = "won"
            from system import ownerpack as _op
            _op.event(self.shell, "win:minesweeper")
            self.end_t = time.time()
            self.flags = set(self.mines)

    def chord(self, c):
        if c in self.open:
            n = self.count(c)
            if n and sum(1 for k in self.neighbors(c) if k in self.flags) == n:
                for k in self.neighbors(c):
                    if k not in self.flags and k not in self.open:
                        self.reveal(k)

    def toggle_flag(self, c):
        if self.state in ("won", "lost") or c in self.open:
            return
        if c in self.flags:
            self.flags.discard(c)
        else:
            self.flags.add(c)

    def geom(self):
        top = 96
        cell = max(16, min((self.w - 24) // self.cols, (self.h - top - 14) // self.rows))
        bw, bh = cell * self.cols, cell * self.rows
        return cell, (self.w - bw) // 2, top + (self.h - top - 10 - bh) // 2

    def on_event(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button in (1, 3):
            cell, ox, oy = self.geom()
            x, y = (ev.pos[0] - ox) // cell, (ev.pos[1] - oy) // cell
            if 0 <= x < self.cols and 0 <= y < self.rows and ev.pos[0] >= ox and ev.pos[1] >= oy:
                if ev.button == 3:
                    self.toggle_flag((x, y))
                elif (x, y) in self.open:
                    self.chord((x, y))
                else:
                    self.reveal((x, y))
        elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_F2, pygame.K_SPACE):
            self.new()

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        self.button(s, (12, 12, 90, 30), T("ms_easy"), lambda: self.new("easy"), "accent" if self.level == "easy" else "ghost", size=12)
        self.button(s, (106, 12, 90, 30), T("ms_medium"), lambda: self.new("medium"), "accent" if self.level == "medium" else "ghost", size=12)
        # counters + face
        pr = pygame.Rect(12, 52, w - 24, 38)
        ui.rrect(s, C["panel"], pr, 6)
        left = self.mines_n - len(self.flags)
        ui.text(s, T("ms_mines", n=left), (pr.x + 14, pr.centery), 14, (211, 47, 47), True, "midleft")
        el = 0
        if self.start_t:
            el = int((self.end_t or time.time()) - self.start_t)
        ui.text(s, T("ms_time", n=el), (pr.right - 14, pr.centery), 14, bold=True, anchor="midright")
        face = pygame.Rect(0, 0, 34, 34)
        face.center = pr.center
        pygame.draw.circle(s, (255, 205, 40), face.center, 15)
        pygame.draw.circle(s, (180, 130, 0), face.center, 15, 1)
        fx, fy = face.center
        if self.state == "lost":
            for ex in (-5, 5):
                pygame.draw.line(s, (0, 0, 0), (fx + ex - 2, fy - 6), (fx + ex + 2, fy - 2), 2)
                pygame.draw.line(s, (0, 0, 0), (fx + ex + 2, fy - 6), (fx + ex - 2, fy - 2), 2)
            pygame.draw.arc(s, (0, 0, 0), (fx - 6, fy + 3, 12, 8), 0.2, 2.9, 2)
        else:
            if self.state == "won":
                pygame.draw.rect(s, (0, 0, 0), (fx - 10, fy - 6, 20, 5), border_radius=2)
            else:
                pygame.draw.circle(s, (0, 0, 0), (fx - 5, fy - 4), 2)
                pygame.draw.circle(s, (0, 0, 0), (fx + 5, fy - 4), 2)
            pygame.draw.arc(s, (0, 0, 0), (fx - 7, fy - 4, 14, 12), 3.5, 5.9, 2)
        self.hits.add(face, self.new)
        cell, ox, oy = self.geom()
        hidden = (192, 200, 214) if not ui.is_dark() else (80, 86, 98)
        hidden_hi = (208, 216, 230) if not ui.is_dark() else (96, 102, 116)
        opened = (238, 240, 244) if not ui.is_dark() else (44, 46, 52)
        for y in range(self.rows):
            for x in range(self.cols):
                c = (x, y)
                r = pygame.Rect(ox + x * cell, oy + y * cell, cell - 1, cell - 1)
                show_mine = self.state == "lost" and c in self.mines
                if c in self.open or show_mine:
                    pygame.draw.rect(s, (230, 80, 70) if c == self.boom else opened, r)
                    if c in self.mines:
                        pygame.draw.circle(s, (20, 20, 20), r.center, cell // 3)
                        pygame.draw.circle(s, (255, 255, 255), (r.centerx - cell // 9, r.centery - cell // 9), max(1, cell // 12))
                    else:
                        n = self.count(c)
                        if n:
                            ui.text(s, str(n), r.center, int(cell * 0.62), NUM_COL[n], True, "center")
                else:
                    hov = r.collidepoint(self.mouse) and self.state in ("ready", "play")
                    pygame.draw.rect(s, hidden_hi if hov else hidden, r, border_radius=3)
                    if c in self.flags:
                        px, py = r.centerx - cell // 8, r.y + cell // 5
                        pygame.draw.line(s, (40, 40, 40), (px, py), (px, r.bottom - cell // 5), 2)
                        pygame.draw.polygon(s, (220, 40, 40), [(px, py), (px + cell // 3, py + cell // 7), (px, py + cell // 3.5)])
                        if self.state == "lost" and c not in self.mines:
                            pygame.draw.line(s, (0, 0, 0), r.topleft, r.bottomright, 2)
        if self.state in ("won", "lost"):
            msg = T("ms_won") if self.state == "won" else T("ms_lost")
            br = pygame.Rect(0, 0, 260, 40)
            br.center = (w // 2, oy + cell * self.rows // 2)
            ui.rrect(s, (0, 0, 0, 170), br, 8)
            ui.text(s, msg, br.center, 16, (255, 255, 255), True, "center")
