"""Base class every Mericigo app inherits from."""
import pygame
from system import ui
from lang import T


class App:
    app_id = "app"
    size = (800, 520)
    min_size = (360, 260)
    resizable = True
    single_instance = False

    def __init__(self, shell, **kw):
        self.shell = shell
        self.window = None
        self.hits = ui.Hits()
        self.mouse = (-1, -1)
        self.w, self.h = self.size
        self.inputs = []

    # -------- identity
    def get_title(self):
        return T("app_" + self.app_id)

    @property
    def icon_id(self):
        return self.app_id

    # -------- events
    def dispatch(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i in self.inputs:
                i.focus = False
            if self.hits.click(ev.pos):
                return
        if ev.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
            for i in self.inputs:
                if i.focus:
                    r = i.handle(ev)
                    if r == "enter":
                        self.on_enter(i)
                    elif r == "changed":
                        self.on_input_change(i)
                    if r is not None:
                        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                            break
                        return
        self.on_event(ev)

    def on_event(self, ev):
        pass

    def on_enter(self, inp):
        pass

    def on_input_change(self, inp):
        pass

    def update(self, dt):
        pass

    def render(self, surf):
        self.w, self.h = surf.get_size()
        self.hits.clear()
        surf.fill(ui.C["win"])
        self.draw(surf)

    def draw(self, surf):
        pass

    def on_close(self):
        pass

    # -------- helpers
    def close(self):
        if self.window:
            self.shell.desktop.wm.close(self.window)

    def button(self, surf, rect, label, action, style="normal", **kw):
        return ui.button(surf, self.hits, rect, label, action, self.mouse, style, **kw)

    def icon_button(self, surf, rect, glyph, action, color=None, active=False):
        rect = pygame.Rect(rect)
        if active:
            ui.rrect(surf, ui.C["sel"], rect, 5)
        elif rect.collidepoint(self.mouse):
            ui.rrect(surf, ui.C["hover"], rect, 5)
        from system import icons
        icons.draw_glyph_line(surf, glyph, rect, color or ui.C["text"], 1)
        self.hits.add(rect, action)
        return rect

    def field(self, surf, ti, rect, **kw):
        if ti not in self.inputs:
            self.inputs.append(ti)
        return ti.draw(surf, rect, self.hits, self.mouse, **kw)

    def modal_box(self, surf, w, h):
        """Dim the app area and return a centered panel rect (blocks clicks below)."""
        ui.overlay(surf, (0, 0, 0, 90))
        self.hits.block(surf.get_rect())
        r = pygame.Rect(0, 0, w, h)
        r.center = (self.w // 2, self.h // 2)
        ui.rrect(surf, ui.C["panel"], r, 8)
        ui.rrect(surf, ui.C["border"], r, 8, 1)
        return r
