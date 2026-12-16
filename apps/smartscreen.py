"""Mericigo SmartScreen: warns before running an unrecognized (virus) setup file."""
import pygame
from apps.base import App
from lang import T
from system import ui


class SmartScreenApp(App):
    app_id = "smartscreen"
    size = (560, 330)
    resizable = False

    def __init__(self, shell, vid="tunnel", **kw):
        super().__init__(shell)
        self.vid = vid
        self.more = False

    def get_title(self):
        return "Mericigo SmartScreen"

    @property
    def icon_id(self):
        return "antivirus"

    def run_anyway(self):
        self.close()
        self.shell.open_app("installer", app_id="v:" + self.vid)

    def render(self, surf):
        self.w, self.h = surf.get_size()
        self.hits.clear()
        surf.fill((0, 90, 158))
        self.draw(surf)

    def draw(self, s):
        w, h = self.w, self.h
        white = (255, 255, 255)
        y = ui.text_block(s, T("ss_title"), (30, 26), 26, w - 60, white, True, 34)
        y = ui.text_block(s, T("ss_body"), (30, y + 14), 14, w - 60, (225, 235, 250))
        if not self.more:
            r = ui.text(s, T("ss_more"), (30, y + 12), 14, white)
            pygame.draw.line(s, white, (r.x, r.bottom), (r.right, r.bottom))
            self.hits.add(r, lambda: setattr(self, "more", True))
        else:
            from system.viruses import exe_name
            ui.text(s, T("ss_app", name=exe_name(self.vid)), (30, y + 12), 14, white)
            ui.text(s, T("ss_publisher"), (30, y + 36), 14, white)
        by = h - 56
        if self.more:
            r = pygame.Rect(w - 300, by, 140, 36)
            ui.rrect(s, (255, 255, 255, 40) if r.collidepoint(self.mouse) else (255, 255, 255, 20), r, 4)
            ui.rrect(s, white, r, 4, 1)
            ui.text(s, T("ss_run"), r.center, 14, white, anchor="center")
            self.hits.add(r, self.run_anyway)
        r = pygame.Rect(w - 150, by, 130, 36)
        ui.rrect(s, (230, 238, 250) if r.collidepoint(self.mouse) else white, r, 4)
        ui.text(s, T("ss_dont"), r.center, 14, (0, 70, 140), True, "center")
        self.hits.add(r, self.close)
