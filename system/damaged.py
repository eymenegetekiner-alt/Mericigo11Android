"""Blue error screen shown when data.dll exists but can't be read."""
import pygame
import lang
from system import ui, icons
from system.ui import W, H

BLUE = (0, 90, 170)


class DamagedScreen:
    def __init__(self, shell):
        self.shell = shell
        self.hits = ui.Hits()
        self.mouse = (0, 0)

    def handle(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            self.mouse = ev.pos
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.hits.click(ev.pos)

    def update(self, dt):
        pass

    def t(self, key, code):
        return lang.STRINGS[code][key]

    def btn(self, surf, rect, label, action, primary):
        rect = pygame.Rect(rect)
        hov = rect.collidepoint(self.mouse)
        if primary:
            ui.rrect(surf, (255, 255, 255) if not hov else (225, 235, 250), rect, 6)
            ui.text(surf, label, rect.center, 16, BLUE, True, "center")
        else:
            ui.rrect(surf, (255, 255, 255, 40 if hov else 20), rect, 6)
            ui.rrect(surf, (255, 255, 255), rect, 6, 1)
            ui.text(surf, label, rect.center, 16, (255, 255, 255), anchor="center")
        self.hits.add(rect, action)

    def draw(self, surf):
        self.hits.clear()
        surf.fill(BLUE)
        cur = lang.current()
        other = "en" if cur == "tr" else "tr"
        x = 150
        ui.text(surf, ":(", (x, 90), 110, (255, 255, 255))
        y = 250
        y = ui.text_block(surf, self.t("dmg_title", cur), (x, y), 28, W - 2 * x, (255, 255, 255), True, 36) + 10
        y = ui.text_block(surf, self.t("dmg_body", cur), (x, y), 16, W - 2 * x, (225, 235, 250)) + 6
        y = ui.text_block(surf, self.t("dmg_note", cur), (x, y), 14, W - 2 * x, (200, 215, 240)) + 24
        self.btn(surf, (x, y, 260, 46), self.t("dmg_reset", cur), self.shell.reset_pc, True)
        self.btn(surf, (x + 276, y, 180, 46), self.t("dmg_shutdown", cur), self.shell.shutdown, False)
        # the user's language is unknown (it was inside data.dll), so repeat it in the other one
        y += 90
        pygame.draw.line(surf, (60, 130, 200), (x, y), (W - x, y))
        y = ui.text_block(surf, self.t("dmg_title", other), (x, y + 18), 16, W - 2 * x, (210, 225, 245), True) + 2
        ui.text_block(surf, self.t("dmg_body", other) + " " + self.t("dmg_note", other), (x, y), 13, W - 2 * x, (190, 205, 235))
