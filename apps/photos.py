"""Photos: shows a real picture file (downloaded or dragged into Mericigo)."""
import pygame
from apps.base import App
from lang import T
from system import ui


class PhotosApp(App):
    app_id = "photos"
    size = (900, 600)
    min_size = (360, 280)

    def __init__(self, shell, path=None, name=None, **kw):
        super().__init__(shell)
        self.img = None
        self.name = ""
        self.zoom = 1.0           # 1.0 = fit to the window
        self.err = False
        self._scaled = None
        if path:
            self.load(path, name)

    def load(self, path, name=None):
        import os
        self.name = name or os.path.basename(path)
        self.zoom = 1.0
        self._scaled = None
        try:
            self.img = pygame.image.load(path).convert_alpha()
            self.err = False
        except Exception:
            self.img = None
            self.err = True

    def reopen(self, path=None, name=None, **kw):
        if path:
            self.load(path, name)

    def get_title(self):
        return f"{self.name} - {T('app_photos')}" if self.name else T("app_photos")

    def on_event(self, ev):
        if ev.type == pygame.MOUSEWHEEL:
            self.set_zoom(self.zoom * (1.15 if ev.y > 0 else 1 / 1.15))
        elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
            self.set_zoom(self.zoom * 1.25)
        elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.set_zoom(self.zoom / 1.25)
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_0:
            self.set_zoom(1.0)

    def set_zoom(self, z):
        self.zoom = max(0.2, min(8.0, z))
        self._scaled = None

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        s.fill((24, 24, 26))
        area = pygame.Rect(0, 0, w, h - 44)
        if self.err or self.img is None:
            ui.text(s, T("ph_cant_open"), area.center, 16, (230, 230, 230), anchor="center")
        else:
            iw, ih = self.img.get_size()
            fit = min(area.w / iw, area.h / ih, 1.0)
            scale = fit * self.zoom
            size = (max(1, int(iw * scale)), max(1, int(ih * scale)))
            if self._scaled is None or self._scaled.get_size() != size:
                self._scaled = pygame.transform.smoothscale(self.img, size) if scale < 4 else pygame.transform.scale(self.img, size)
            clip = s.get_clip()
            s.set_clip(area)
            s.blit(self._scaled, self._scaled.get_rect(center=area.center))
            s.set_clip(clip)
        bar = pygame.Rect(0, h - 44, w, 44)
        pygame.draw.rect(s, C["panel"], bar)
        ui.text(s, self.name, (14, bar.centery), 13, anchor="midleft", maxw=w - 260)
        if self.img is not None:
            iw, ih = self.img.get_size()
            ui.text(s, f"{iw} × {ih}   {int(self.zoom * 100)}%", (w - 150, bar.centery), 12, C["sub"], anchor="midright")
        self.button(s, (w - 136, bar.y + 7, 36, 30), "−", lambda: self.set_zoom(self.zoom / 1.25), "ghost", size=16)
        self.button(s, (w - 96, bar.y + 7, 36, 30), "+", lambda: self.set_zoom(self.zoom * 1.25), "ghost", size=16)
        self.button(s, (w - 56, bar.y + 7, 44, 30), "1:1", lambda: self.set_zoom(1.0), "ghost", size=12)
