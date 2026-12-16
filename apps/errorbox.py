"""Popup.exe: a fake error window. Closing it spawns two more (while the virus runs)."""
import random
import pygame
from apps.base import App
from lang import T
from system import ui, icons


class ErrorBoxApp(App):
    app_id = "errorbox"
    size = (380, 170)
    resizable = False

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.msg = T("pop_msg_%d" % random.randint(1, 6))

    def get_title(self):
        return T("pop_title")

    @property
    def icon_id(self):
        return "error"

    def on_close(self):
        self.shell.viruses.popup_closed()

    def on_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.close()

    def draw(self, s):
        s.blit(icons.error_icon(40), (20, 22))
        ui.text_block(s, self.msg, (76, 26), 14, self.w - 96)
        pygame.draw.rect(s, ui.C["panel"], (0, self.h - 52, self.w, 52))
        self.button(s, (self.w - 108, self.h - 42, 92, 30), T("btn_ok"), self.close, "accent")
