"""Paint: brush, eraser, line, rectangle, ellipse, colors and sizes."""
import math
import pygame
from apps.base import App
from lang import T
from system import ui, icons

PALETTE = [(0, 0, 0), (127, 127, 127), (136, 0, 21), (237, 28, 36), (255, 127, 39), (255, 242, 0),
           (34, 177, 76), (0, 162, 232), (63, 72, 204), (163, 73, 164),
           (255, 255, 255), (195, 195, 195), (185, 122, 87), (255, 174, 201), (255, 201, 14), (239, 228, 176),
           (181, 230, 29), (153, 217, 234), (112, 146, 190), (200, 191, 231)]
SIZES = [2, 5, 10, 20]
TOOLS = ["brush", "eraser", "line", "rect", "ellipse", "fill"]
TOP = 84


class PaintApp(App):
    app_id = "paint"
    size = (960, 600)
    min_size = (720, 420)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.canvas = pygame.Surface((1280, 720))
        self.canvas.fill((255, 255, 255))
        self.color = (0, 0, 0)
        self.size_i = 1
        self.tool = "brush"
        self.drawing = False
        self.last = None
        self.start = None
        self.undo = []

    def push_undo(self):
        self.undo.append(self.canvas.copy())
        self.undo = self.undo[-15:]

    def do_undo(self):
        if self.undo:
            self.canvas = self.undo.pop()

    def clear(self):
        self.push_undo()
        self.canvas.fill((255, 255, 255))

    def cpos(self, pos):
        return (pos[0] - 8, pos[1] - TOP - 8)

    def stroke(self, a, b):
        col = (255, 255, 255) if self.tool == "eraser" else self.color
        r = SIZES[self.size_i] * (2 if self.tool == "eraser" else 1)
        dist = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1])))
        for i in range(0, dist + 1, max(1, r // 3)):
            t = i / dist
            p = (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t))
            pygame.draw.circle(self.canvas, col, p, r // 2 + 1)
        pygame.draw.circle(self.canvas, col, b, r // 2 + 1)

    def shape(self, surf, a, b, final=False):
        x0, y0 = min(a[0], b[0]), min(a[1], b[1])
        rect = pygame.Rect(x0, y0, abs(b[0] - a[0]) + 1, abs(b[1] - a[1]) + 1)
        wdt = SIZES[self.size_i]
        if self.tool == "line":
            pygame.draw.line(surf, self.color, a, b, wdt)
        elif self.tool == "rect":
            pygame.draw.rect(surf, self.color, rect, wdt)
        elif self.tool == "ellipse" and rect.w > 2 and rect.h > 2:
            pygame.draw.ellipse(surf, self.color, rect, min(wdt, rect.w // 2, rect.h // 2) or 1)

    def flood(self, p):
        from system import ownerpack as _op
        _op.event(self.shell, "use:fill")
        w, h = self.canvas.get_size()
        if not (0 <= p[0] < w and 0 <= p[1] < h):
            return
        target = self.canvas.get_at(p)
        if tuple(target[:3]) == tuple(self.color):
            return
        m = pygame.mask.from_threshold(self.canvas, target, (1, 1, 1, 255))
        region = m.connected_component(p)
        img = region.to_surface(setcolor=(*self.color, 255), unsetcolor=(0, 0, 0, 0))
        self.canvas.blit(img, (0, 0))

    def on_event(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and ev.pos[1] > TOP:
            p = self.cpos(ev.pos)
            self.push_undo()
            if self.tool == "fill":
                self.flood(p)
                return
            self.drawing = True
            self.last = p
            self.start = p
            if self.tool in ("brush", "eraser"):
                self.stroke(p, p)
        elif ev.type == pygame.MOUSEMOTION and self.drawing:
            p = self.cpos(ev.pos)
            if self.tool in ("brush", "eraser"):
                self.stroke(self.last, p)
            self.last = p
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.drawing:
            self.drawing = False
            if self.tool in ("line", "rect", "ellipse"):
                self.shape(self.canvas, self.start, self.cpos(ev.pos), True)
        elif ev.type == pygame.KEYDOWN:
            mods = getattr(ev, "mod", 0) or pygame.key.get_mods()
            if ev.key == pygame.K_z and mods & pygame.KMOD_CTRL:
                self.do_undo()

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        pygame.draw.rect(s, C["panel"], (0, 0, w, TOP))
        pygame.draw.line(s, C["border"], (0, TOP - 1), (w, TOP - 1))
        # tools
        x = 8
        labels = {"brush": T("pt_brush"), "eraser": T("pt_eraser"), "line": T("pt_line"),
                  "rect": T("pt_rect"), "ellipse": T("pt_ellipse"), "fill": T("pt_fill")}
        for t in TOOLS:
            bw = max(64, ui.text_w(labels[t], 12) + 18)
            r = pygame.Rect(x, 8, bw, 30)
            self.button(s, r, labels[t], lambda k=t: setattr(self, "tool", k), "accent" if self.tool == t else "ghost", size=12)
            x += bw + 4
        self.button(s, (8, 46, 70, 30), T("pt_undo"), self.do_undo, "ghost", size=12)
        self.button(s, (82, 46, 70, 30), T("pt_clear"), self.clear, "ghost", size=12)
        # sizes
        sx = 166
        ui.text(s, T("pt_size"), (sx, 61), 12, C["sub"], anchor="midleft")
        sx += ui.text_w(T("pt_size"), 12) + 10
        for i, sz in enumerate(SIZES):
            r = pygame.Rect(sx + i * 34, 46, 30, 30)
            if i == self.size_i:
                ui.rrect(s, C["sel"], r, 5)
            elif r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 5)
            pygame.draw.circle(s, C["text"], r.center, max(2, sz // 2 + 1))
            self.hits.add(r, lambda k=i: setattr(self, "size_i", k))
        # palette
        px = max(x + 20, w - 10 * 26 - 60)
        cur = pygame.Rect(px, 10, 40, 40)
        pygame.draw.rect(s, self.color, cur, border_radius=6)
        pygame.draw.rect(s, C["border"], cur, 1, border_radius=6)
        for i, col in enumerate(PALETTE):
            r = pygame.Rect(px + 50 + (i % 10) * 26, 10 + (i // 10) * 26, 22, 22)
            pygame.draw.rect(s, col, r, border_radius=11)
            pygame.draw.rect(s, C["border"], r, 1, border_radius=11)
            if col == self.color:
                pygame.draw.rect(s, C["accent"], r.inflate(4, 4), 2, border_radius=13)
            self.hits.add(r, lambda c=col: (setattr(self, "color", c), self.tool == "eraser" and setattr(self, "tool", "brush")))
        # canvas area
        area = pygame.Rect(0, TOP, w, h - TOP)
        s.fill((200, 205, 215) if not ui.is_dark() else (24, 24, 26), area)
        view = pygame.Rect(8, TOP + 8, w - 16, h - TOP - 16)
        s.blit(self.canvas, view.topleft, pygame.Rect(0, 0, view.w, view.h))
        if self.drawing and self.tool in ("line", "rect", "ellipse"):
            clip = s.get_clip()
            s.set_clip(view)
            a = (self.start[0] + 8, self.start[1] + TOP + 8)
            b = (self.last[0] + 8, self.last[1] + TOP + 8)
            self.shape(s, a, b)
            s.set_clip(clip)
        if view.collidepoint(self.mouse) and self.tool in ("brush", "eraser"):
            r = SIZES[self.size_i] * (2 if self.tool == "eraser" else 1)
            pygame.draw.circle(s, (120, 120, 120), self.mouse, r // 2 + 2, 1)
