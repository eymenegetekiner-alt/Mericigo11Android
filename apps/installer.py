"""Fake setup wizard shown when an .exe from Downloads is opened."""
import pygame
from apps.base import App
from lang import T
import lang
from system import ui, icons


class InstallerApp(App):
    app_id = "installer"
    size = (560, 400)
    resizable = False

    def __init__(self, shell, app_id="calculator", **kw):
        super().__init__(shell)
        self.target = app_id
        self.step = 0          # 0 welcome, 1 ready, 2 installing, 3 done
        self.progress = 0.0
        self.launch = True
        self.status_i = 0

    def get_title(self):
        return T("inst_title", name=T("app_" + self.target))

    @property
    def icon_id(self):
        return "installer"

    def next(self):
        if self.step == 0:
            self.step = 1
        elif self.step == 1:
            self.step = 2
            self.progress = 0.0
        elif self.step == 3:
            self.finish()

    @property
    def is_virus(self):
        return self.target.startswith("v:")

    def finish(self):
        target = self.target
        self.close()
        if self.is_virus:
            self.shell.install_virus(target[2:])     # installed; starts only when opened
        elif self.launch:
            self.shell.open_app(target)

    def update(self, dt):
        if self.step == 2:
            self.progress += dt / 2.2
            if self.progress >= 1:
                self.progress = 1
                self.step = 3
                if not self.is_virus:
                    self.shell.install(self.target)

    def on_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.step != 2:
            self.next()

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        name = T("app_" + self.target)
        # left banner
        banner = pygame.Rect(0, 0, 170, h - 60)
        top, bot = ((90, 0, 10), (20, 0, 4)) if self.is_virus else ((0, 84, 166), (60, 160, 240))
        for y in range(banner.h):
            pygame.draw.line(s, ui.mix(top, bot, y / banner.h), (0, y), (banner.w, y))
        icons.draw_app(s, self.target, (banner.centerx, 60), 72, "midtop")
        ui.text(s, name, (banner.centerx, 150), 14, (255, 255, 255), True, "midtop", maxw=150)
        ui.text(s, "Mericigo Setup", (banner.centerx, banner.bottom - 30), 11, (210, 225, 245), anchor="center")
        x = banner.right + 26
        cw = w - x - 26
        if self.step == 0:
            y = ui.text_block(s, T("inst_welcome", name=name), (x, 28), 20, cw, C["text"], True, 28)
            y = ui.text_block(s, T("inst_welcome_body", name=name), (x, y + 12), 13, cw, C["sub"])
            if self.is_virus:
                ui.text_block(s, T("inst_virus_note"), (x, y + 14), 12, cw, C["danger"])
        elif self.step == 1:
            y = ui.text_block(s, T("inst_ready"), (x, 28), 20, cw, C["text"], True, 28)
            y = ui.text_block(s, T("inst_ready_body", name=name), (x, y + 12), 13, cw, C["sub"])
            ui.text(s, T("inst_location"), (x, y + 18), 12, C["sub"])
            loc = pygame.Rect(x, y + 38, cw, 30)
            ui.rrect(s, C["input"], loc, 4)
            ui.rrect(s, C["border"], loc, 4, 1)
            if self.is_virus:
                from system.antivirus import install_path
                path = install_path(self.target[2:])
            else:
                path = "C:\\Program Files\\Mericigo\\" + name.replace(" ", "")
            ui.text(s, path, (loc.x + 8, loc.centery), 12, anchor="midleft", maxw=loc.w - 16)
            ui.text(s, T("inst_space", mb=12 + len(name) * 3), (x, loc.bottom + 10), 12, C["sub"])
        elif self.step == 2:
            y = ui.text_block(s, T("inst_installing", name=name), (x, 28), 20, cw, C["text"], True, 28)
            steps = [T("inst_s1"), T("inst_s2"), T("inst_s3"), T("inst_s4")]
            cur = steps[min(len(steps) - 1, int(self.progress * len(steps)))]
            ui.text(s, cur, (x, y + 30), 13, C["sub"])
            bar = pygame.Rect(x, y + 60, cw, 14)
            ui.rrect(s, C["border"], bar, 7)
            ui.rrect(s, C["accent"], (bar.x, bar.y, max(14, int(bar.w * self.progress)), bar.h), 7)
            ui.text(s, lang.pct(int(self.progress * 100)), (bar.right, bar.bottom + 8), 12, C["sub"], anchor="topright")
        elif self.is_virus:
            y = ui.text_block(s, T("inst_done", name=name), (x, 28), 20, cw, C["text"], True, 28)
            ui.text_block(s, T("inst_virus_done", name=name), (x, y + 12), 13, cw, C["danger"])
        else:
            y = ui.text_block(s, T("inst_done", name=name), (x, 28), 20, cw, C["text"], True, 28)
            y = ui.text_block(s, T("inst_done_body", name=name), (x, y + 12), 13, cw, C["sub"])
            cb = pygame.Rect(x, y + 20, 20, 20)
            ui.rrect(s, C["accent"] if self.launch else C["input"], cb, 4)
            ui.rrect(s, C["accent"] if self.launch else C["border"], cb, 4, 1)
            if self.launch:
                from system import icons as ic
                ic.draw_glyph_line(s, "check", cb, C["accent_text"])
            ui.text(s, T("inst_launch", name=name), (cb.right + 10, cb.centery), 13, anchor="midleft")
            self.hits.add(pygame.Rect(cb.x, cb.y, cw, 22), lambda: setattr(self, "launch", not self.launch))
        # bottom bar
        pygame.draw.rect(s, C["panel"], (0, h - 60, w, 60))
        pygame.draw.line(s, C["border"], (0, h - 60), (w, h - 60))
        bw = 110
        label = {0: T("btn_next"), 1: T("btn_install"), 2: T("btn_install"), 3: T("btn_finish")}[self.step]
        self.button(s, (w - bw - 16, h - 46, bw, 32), label, self.next, "accent", enabled=self.step != 2)
        if self.step in (0, 1):
            self.button(s, (w - bw * 2 - 26, h - 46, bw, 32), T("btn_cancel"), self.close)
        if self.step == 1:
            self.button(s, (16, h - 46, bw, 32), T("btn_back"), lambda: setattr(self, "step", 0))
