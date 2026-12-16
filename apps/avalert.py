"""Antivirus threat alert: delete the virus or turn the antivirus off."""
import pygame
from apps.base import App
from lang import T
from system import ui
from system.antivirus import install_path
from apps.antivirus import shield


class AvAlertApp(App):
    app_id = "avalert"
    size = (500, 250)
    resizable = False

    def __init__(self, shell, vid="tunnel", **kw):
        super().__init__(shell)
        self.vid = vid

    def get_title(self):
        return T("av_name")

    @property
    def icon_id(self):
        return "antivirus"

    def do_delete(self):
        self.shell.av.delete(self.vid)
        self.close()

    def turn_off(self):
        self.shell.av.set_on(False)
        self.close()

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        pygame.draw.rect(s, (200, 40, 40), (0, 0, w, 6))
        shield(s, (50, 62), 56, False)
        ui.text(s, T("av_detected_title"), (96, 30), 18, bold=True)
        y = ui.text_block(s, "Trojan:Mericigo/" + self.vid.capitalize() + ".FAKE", (96, 58), 12, w - 116, (200, 40, 40))
        y = ui.text_block(s, install_path(self.vid), (96, y + 2), 12, w - 116, C["sub"])
        ui.text_block(s, T("av_ask_delete"), (96, y + 8), 14, w - 116)
        pygame.draw.rect(s, C["panel"], (0, h - 58, w, 58))
        self.button(s, (w - 116, h - 46, 100, 34), T("av_delete"), self.do_delete, "danger")
        self.button(s, (w - 296, h - 46, 170, 34), T("av_turn_off"), self.turn_off)
        self.button(s, (16, h - 46, 100, 34), T("av_ignore"), self.close, "ghost")
