"""Prank.exe: a harmless joke message."""
import math
import time
import pygame
from apps.base import App
from lang import T
from system import ui, icons


class JokeApp(App):
    app_id = "joke"
    size = (460, 260)
    resizable = False

    def get_title(self):
        return "Prank.exe"

    @property
    def icon_id(self):
        return "v:prank"

    def draw(self, s):
        t = time.time()
        bob = int(math.sin(t * 3) * 6)
        # a big grinning face
        c = (70, 92 + bob)
        pygame.draw.circle(s, (255, 205, 40), c, 44)
        pygame.draw.circle(s, (30, 30, 30), (c[0] - 15, c[1] - 12), 6)
        pygame.draw.circle(s, (30, 30, 30), (c[0] + 15, c[1] - 12), 6)
        pygame.draw.arc(s, (30, 30, 30), (c[0] - 26, c[1] - 14, 52, 42), 3.4, 6.0, 5)
        ui.text(s, T("joke_title"), (140, 40), 22, bold=True)
        ui.text_block(s, T("joke_body"), (140, 76), 14, self.w - 160, ui.C["sub"])
        self.button(s, (self.w - 136, self.h - 50, 120, 34), T("joke_ok"), self.close, "accent")
