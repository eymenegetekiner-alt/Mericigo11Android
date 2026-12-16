"""Window manager: moving, focusing, minimizing, maximizing, resizing and closing windows."""
import time
import pygame
from system import ui, icons
from system.ui import W, H, TASKBAR_H

TITLE_H = 34
BTN_W = 46
EDGE = 6


class Window:
    _next_id = 1

    def __init__(self, app, rect):
        self.id = Window._next_id
        Window._next_id += 1
        self.app = app
        app.window = self
        self.rect = pygame.Rect(rect)
        self.minimized = False
        self.maximized = False
        self.restore_rect = None
        self.opened_at = time.time()
        self._surf = None
        self.flash = 0

    @property
    def title(self):
        return self.app.get_title()

    def content_rect(self):
        return pygame.Rect(self.rect.x, self.rect.y + TITLE_H, self.rect.w, self.rect.h - TITLE_H)

    def title_rect(self):
        return pygame.Rect(self.rect.x, self.rect.y, self.rect.w, TITLE_H)

    def btn_rects(self):
        r = self.rect
        close = pygame.Rect(r.right - BTN_W, r.y, BTN_W, TITLE_H)
        mx = pygame.Rect(r.right - BTN_W * 2, r.y, BTN_W, TITLE_H)
        mn = pygame.Rect(r.right - BTN_W * 3, r.y, BTN_W, TITLE_H)
        return close, mx, mn

    def toggle_max(self):
        if not self.app.resizable:
            return
        if self.maximized:
            self.maximized = False
            if self.restore_rect:
                self.rect = self.restore_rect.copy()
        else:
            self.restore_rect = self.rect.copy()
            self.maximized = True
            self.rect = pygame.Rect(0, 0, W, H - TASKBAR_H)

    def local(self, pos):
        c = self.content_rect()
        return (pos[0] - c.x, pos[1] - c.y)


class WindowManager:
    def __init__(self, shell):
        self.shell = shell
        self.windows = []
        self.drag = None          # (window, offset)
        self.resize = None        # (window, edge, start_mouse, start_rect)
        self.capture = None       # window receiving mouse events while button held
        self.last_title_click = (0, None)
        self.mouse = (0, 0)

    # ---------------------------------------------------------- management
    def open(self, app):
        w, h = app.size
        n = len([x for x in self.windows if not x.minimized])
        x = (W - w) // 2 - 120 + (n % 6) * 30 + 60
        y = (H - TASKBAR_H - h) // 2 - 40 + (n % 6) * 28
        x = max(0, min(W - w, x))
        y = max(0, min(H - TASKBAR_H - h, y))
        win = Window(app, (x, y, w, h))
        self.windows.append(win)
        return win

    def close(self, win):
        if win in self.windows:
            try:
                win.app.on_close()
            except Exception:
                pass
            self.windows.remove(win)
        if self.capture is win:
            self.capture = None

    def focused(self):
        for w in reversed(self.windows):
            if not w.minimized:
                return w
        return None

    def focus(self, win):
        if win in self.windows:
            self.windows.remove(win)
            self.windows.append(win)
            win.minimized = False

    def minimize(self, win):
        win.minimized = True
        # move to bottom so focus passes on
        self.windows.remove(win)
        self.windows.insert(0, win)

    def show_desktop(self):
        if all(w.minimized for w in self.windows):
            for w in self.windows:
                w.minimized = False
        else:
            for w in self.windows:
                w.minimized = True

    def find_app(self, app_id):
        return [w for w in self.windows if w.app.app_id == app_id]

    def window_at(self, pos):
        for w in reversed(self.windows):
            if not w.minimized and w.rect.collidepoint(pos):
                return w
        return None

    def _edge(self, win, pos):
        if win.maximized or not win.app.resizable:
            return None
        r = win.rect
        right = r.right - EDGE <= pos[0] <= r.right
        bottom = r.bottom - EDGE <= pos[1] <= r.bottom
        if right and bottom:
            return "rb"
        if right and pos[1] > r.y + TITLE_H:
            return "r"
        if bottom:
            return "b"
        return None

    # ---------------------------------------------------------- events
    def _forward(self, win, ev, **extra):
        d = dict(ev.dict)
        if "pos" in d:
            d["pos"] = win.local(d["pos"])
        d.update(extra)
        try:
            win.app.dispatch(pygame.event.Event(ev.type, d))
        except Exception as e:  # keep the OS alive even if an app misbehaves
            self.shell.app_crashed(win, e)

    def handle(self, ev):
        t = ev.type
        if t == pygame.MOUSEMOTION:
            self.mouse = ev.pos
            if self.drag:
                win, off = self.drag
                if win.maximized:
                    rw = win.restore_rect.w if win.restore_rect else win.rect.w
                    win.toggle_max()
                    win.rect.w = rw
                    off = (rw // 2, off[1])
                    self.drag = (win, off)
                win.rect.x = ev.pos[0] - off[0]
                win.rect.y = max(0, min(H - TASKBAR_H - 30, ev.pos[1] - off[1]))
                return True
            if self.resize:
                win, edge, sm, sr = self.resize
                dx, dy = ev.pos[0] - sm[0], ev.pos[1] - sm[1]
                mw, mh = win.app.min_size
                if "r" in edge:
                    win.rect.w = max(mw, sr.w + dx)
                if "b" in edge:
                    win.rect.h = max(mh, min(H - TASKBAR_H - win.rect.y, sr.h + dy))
                return True
            target = self.capture or self.focused()
            if target:
                self._forward(target, ev)
            self._cursor(ev.pos)
            return False

        if t == pygame.MOUSEBUTTONDOWN:
            if ev.button in (4, 5):
                return self.window_at(ev.pos) is not None
            win = self.window_at(ev.pos)
            if not win:
                return False
            self.focus(win)
            edge = self._edge(win, ev.pos) if ev.button == 1 else None
            if edge:
                self.resize = (win, edge, ev.pos, win.rect.copy())
                return True
            if win.title_rect().collidepoint(ev.pos):
                if ev.button != 1:
                    return True
                close, mx, mn = win.btn_rects()
                if close.collidepoint(ev.pos):
                    self.close(win)
                elif mx.collidepoint(ev.pos):
                    win.toggle_max()
                elif mn.collidepoint(ev.pos):
                    self.minimize(win)
                else:
                    now = time.time()
                    if self.last_title_click[1] is win and now - self.last_title_click[0] < 0.4:
                        win.toggle_max()
                        self.last_title_click = (0, None)
                    else:
                        self.last_title_click = (now, win)
                        self.drag = (win, (ev.pos[0] - win.rect.x, ev.pos[1] - win.rect.y))
                return True
            self.capture = win
            self._forward(win, ev)
            return True

        if t == pygame.MOUSEBUTTONUP:
            if self.drag:
                win = self.drag[0]
                self.drag = None
                if ev.pos[1] <= 2 and not win.maximized and win.app.resizable:
                    win.rect.y = 40
                    win.rect.x = max(0, min(W - win.rect.w, win.rect.x))
                    win.toggle_max()
                return True
            if self.resize:
                self.resize = None
                return True
            target = self.capture
            self.capture = None
            if target and target in self.windows:
                self._forward(target, ev)
                return True
            return False

        if t == pygame.MOUSEWHEEL:
            win = self.window_at(self.mouse)
            if win:
                self._forward(win, ev, pos=win.local(self.mouse))
                return True
            return False

        if t in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT):
            win = self.focused()
            if win:
                self._forward(win, ev)
                return True
        return False

    def _cursor(self, pos):
        cur = pygame.SYSTEM_CURSOR_ARROW
        win = self.window_at(pos)
        if win:
            e = self._edge(win, pos)
            if e == "rb":
                cur = pygame.SYSTEM_CURSOR_SIZENWSE
            elif e == "r":
                cur = pygame.SYSTEM_CURSOR_SIZEWE
            elif e == "b":
                cur = pygame.SYSTEM_CURSOR_SIZENS
        try:
            pygame.mouse.set_cursor(cur)
        except Exception:
            pass

    # ---------------------------------------------------------- update / draw
    def update(self, dt):
        for w in list(self.windows):
            w.app.mouse = w.local(self.mouse) if (not w.minimized and self.window_at(self.mouse) is w) or self.capture is w else (-1, -1)
            try:
                w.app.update(dt)
            except Exception as e:
                self.shell.app_crashed(w, e)

    def draw(self, surf):
        top = self.focused()
        for w in self.windows:
            if w.minimized:
                continue
            self.draw_window(surf, w, w is top)

    def draw_window(self, surf, win, focused):
        r = win.rect
        if win._surf is None or win._surf.get_size() != r.size:
            win._surf = pygame.Surface(r.size).convert()
        fs = win._surf
        # title bar
        tb = pygame.Rect(0, 0, r.w, TITLE_H)
        pygame.draw.rect(fs, ui.C["title"] if focused else ui.C["title_off"], tb)
        icons.draw_app(fs, win.app.icon_id, (12, TITLE_H // 2), 18, "midleft")
        tcol = ui.C["text"] if focused else ui.C["sub"]
        ui.text(fs, win.title, (38, TITLE_H // 2), 13, tcol, anchor="midleft", maxw=r.w - 38 - BTN_W * 3 - 10)
        m = self.mouse
        close, mx, mn = win.btn_rects()
        for rect, kind in ((close, "close"), (mx, "restore" if win.maximized else "max"), (mn, "min")):
            lr = rect.move(-r.x, -r.y)
            hov = rect.collidepoint(m) and self.window_at(m) is win
            col = tcol
            if hov:
                if kind == "close":
                    pygame.draw.rect(fs, (196, 43, 28), lr)
                    col = (255, 255, 255)
                else:
                    pygame.draw.rect(fs, ui.C["hover"], lr)
            if kind in ("max", "restore") and not win.app.resizable:
                col = ui.C["border"]
            icons.draw_glyph_line(fs, kind, lr, col, 1)
        # content
        cr = pygame.Rect(0, TITLE_H, r.w, r.h - TITLE_H)
        content = fs.subsurface(cr)
        try:
            win.app.render(content)
        except Exception as e:
            self.shell.app_crashed(win, e)
            return
        # rounded corners + border
        radius = 0 if win.maximized else 8
        if radius:
            ui.shadow(surf, r, 8, 16, 90 if focused else 50)
        bcol = ui.C["accent"] if (focused and win.flash > 0) else ui.C["border"]
        # opening animation
        age = time.time() - win.opened_at
        if age < 0.16:
            k = ui.ease_out(age / 0.16)
            sc = 0.94 + 0.06 * k
            img = pygame.transform.smoothscale(fs, (max(1, int(r.w * sc)), max(1, int(r.h * sc))))
            img.set_alpha(int(255 * k))
            surf.blit(img, img.get_rect(center=r.center))
            return
        ui.blit_rounded(surf, fs, r.topleft, radius)
        pygame.draw.rect(surf, bcol, r, 1, border_radius=radius)
