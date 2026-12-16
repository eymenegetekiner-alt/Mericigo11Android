"""Shown at start when mirload.exe (the boot loader) was deleted."""
import time
import pygame
from lang import T
from system import ui
from system.ui import W, H


class LoaderMissingScreen:
    def __init__(self, shell):
        self.shell = shell
        self.hits = ui.Hits()

    def reset(self):
        from system.reset import ResetScreen
        self.shell.goto(ResetScreen(self.shell, "confirm"))

    def retry(self):
        from system.boot import BootScreen
        self.shell.goto(BootScreen(self.shell, "boot"))

    def handle(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.hits.click(ev.pos)
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_r:
                from system.reset import ResetScreen
                self.shell.goto(ResetScreen(self.shell, "confirm"))
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                from system.boot import BootScreen
                self.shell.goto(BootScreen(self.shell, "boot"))

    def update(self, dt):
        pass

    def draw(self, surf):
        surf.fill((0, 0, 0))
        g = (200, 200, 200)
        y = 60
        for line in (T("ld_line1"), "", T("ld_line2"), T("ld_line3"), "", T("ld_line4")):
            ui.text(surf, line, (60, y), 18, g, mono=True)
            y += 30
        if int(time.time() * 2) % 2 == 0:
            pygame.draw.rect(surf, g, (60, y + 6, 12, 3))
        # buttons for touch screens (same as R / Enter)
        self.hits.clear()
        for i, (label, act) in enumerate(((T("ld_btn_reset"), self.reset), (T("ld_btn_retry"), self.retry))):
            r = pygame.Rect(60 + i * 260, H - 110, 240, 50)
            pygame.draw.rect(surf, (200, 200, 200), r, 2)
            ui.text(surf, label, r.center, 16, g, anchor="center", mono=True)
            self.hits.add(r, act)
