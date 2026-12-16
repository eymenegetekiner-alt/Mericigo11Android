"""Tic-Tac-Toe: vs computer or 2 players."""
import random
import pygame
from apps.base import App
from lang import T
from system import ui

LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def winner(b):
    for l in LINES:
        if b[l[0]] and b[l[0]] == b[l[1]] == b[l[2]]:
            return b[l[0]], l
    if all(b):
        return "draw", None
    return None, None


def minimax(b, player):
    w, _ = winner(b)
    if w == "O":
        return 1, None
    if w == "X":
        return -1, None
    if w == "draw":
        return 0, None
    best = (-2, None) if player == "O" else (2, None)
    for i in range(9):
        if not b[i]:
            b[i] = player
            sc, _ = minimax(b, "X" if player == "O" else "O")
            b[i] = ""
            if (player == "O" and sc > best[0]) or (player == "X" and sc < best[0]):
                best = (sc, i)
    return best


class TicTacToeApp(App):
    app_id = "tictactoe"
    size = (520, 600)
    min_size = (420, 500)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.mode = "ai"
        self.score = {"X": 0, "O": 0, "draw": 0}
        self.new()

    def new(self):
        self.board = [""] * 9
        self.turn = "X"
        self.result = None
        self.line = None
        self.ai_wait = 0.0

    def set_mode(self, m):
        self.mode = m
        self.score = {"X": 0, "O": 0, "draw": 0}
        self.new()

    def play(self, i):
        if self.result or self.board[i]:
            return
        if self.mode == "ai" and self.turn == "O":
            return
        self.move(i)

    def move(self, i):
        self.board[i] = self.turn
        w, line = winner(self.board)
        if w:
            self.result = w
            self.line = line
            self.score[w] += 1
            if w == "X":
                from system import ownerpack as _op
                _op.event(self.shell, "win:tictactoe")
            return
        self.turn = "O" if self.turn == "X" else "X"
        if self.mode == "ai" and self.turn == "O":
            self.ai_wait = 0.45

    def update(self, dt):
        if self.ai_wait > 0:
            self.ai_wait -= dt
            if self.ai_wait <= 0 and not self.result:
                empty = [i for i in range(9) if not self.board[i]]
                if random.random() < 0.2:
                    i = random.choice(empty)
                else:
                    _, i = minimax(self.board[:], "O")
                    if i is None:
                        i = random.choice(empty)
                self.move(i)

    def on_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_SPACE, pygame.K_F2):
                self.new()
            elif pygame.K_1 <= ev.key <= pygame.K_9:
                self.play(ev.key - pygame.K_1)

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        self.button(s, (12, 12, 150, 30), T("ttt_vs_ai"), lambda: self.set_mode("ai"), "accent" if self.mode == "ai" else "ghost", size=12)
        self.button(s, (166, 12, 150, 30), T("ttt_2p"), lambda: self.set_mode("2p"), "accent" if self.mode == "2p" else "ghost", size=12)
        self.button(s, (w - 112, 12, 100, 30), T("ttt_new"), self.new, size=12)
        xn = T("ttt_you") if self.mode == "ai" else T("ttt_p1")
        on = T("ttt_cpu") if self.mode == "ai" else T("ttt_p2")
        ui.text(s, f"X  {xn}: {self.score['X']}    {T('ttt_draws')}: {self.score['draw']}    O  {on}: {self.score['O']}",
                (w // 2, 64), 14, C["sub"], anchor="center")
        size = min(w - 60, h - 160)
        cell = size // 3
        ox, oy = (w - cell * 3) // 2, 90
        for i in range(9):
            r = pygame.Rect(ox + (i % 3) * cell + 4, oy + (i // 3) * cell + 4, cell - 8, cell - 8)
            hov = r.collidepoint(self.mouse) and not self.board[i] and not self.result
            ui.rrect(s, C["hover"] if hov else C["panel"], r, 10)
            m = cell // 4
            if self.board[i] == "X":
                pygame.draw.line(s, (0, 120, 215), (r.x + m, r.y + m), (r.right - m, r.bottom - m), 9)
                pygame.draw.line(s, (0, 120, 215), (r.right - m, r.y + m), (r.x + m, r.bottom - m), 9)
            elif self.board[i] == "O":
                pygame.draw.circle(s, (232, 70, 60), r.center, cell // 2 - m, 8)
            self.hits.add(r, lambda k=i: self.play(k))
        if self.line:
            a, b = self.line[0], self.line[2]
            pa = (ox + (a % 3) * cell + cell // 2, oy + (a // 3) * cell + cell // 2)
            pb = (ox + (b % 3) * cell + cell // 2, oy + (b // 3) * cell + cell // 2)
            pygame.draw.line(s, (40, 180, 90), pa, pb, 8)
        y = oy + cell * 3 + 20
        if self.result == "draw":
            msg = T("ttt_draw")
        elif self.result:
            if self.mode == "ai":
                msg = T("ttt_you_win") if self.result == "X" else T("ttt_cpu_wins")
            else:
                msg = T("ttt_wins", p=self.result)
        else:
            if self.mode == "ai":
                msg = T("ttt_your_turn") if self.turn == "X" else T("ttt_thinking")
            else:
                msg = T("ttt_turn", p=self.turn)
        ui.text(s, msg, (w // 2, y + 10), 18, bold=True, anchor="center")
