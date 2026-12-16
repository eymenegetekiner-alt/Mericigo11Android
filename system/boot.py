"""Boot, restart and shut-down animations.

While the boot logo is shown (start-up or restart) and saved data exists, a small
"Reset" button and a "Press R to reset" hint appear for about 5 seconds."""
import pygame
from lang import T
from system import ui, storage
from system.ui import W, H

BLUE = (0, 70, 150)
OFFER_TIME = 5.0


class BootScreen:
    def __init__(self, shell, mode):
        self.shell = shell
        self.mode = mode
        self.t = 0.0
        # offer the reset only when there is something to reset
        self.offer = mode in ("boot", "restart", "crashboot") and storage.exists() \
            and not str(shell.data.get("infected", "")).startswith("wipe:")  # wiper: only deleting data.dll helps
        self.no_loader = mode in ("boot", "restart", "crashboot") and bool(shell.data.get("mirload_missing"))
        if self.no_loader:
            self.offer = False      # no boot loader -> no logo; the error screen offers the reset
        logo_time = OFFER_TIME if self.offer else 2.2
        if mode == "boot":
            self.phases = [("black", 0.4), ("logo", logo_time)]
        elif mode == "restart":
            self.phases = [("msg", 2.2), ("black", 0.7), ("logo", logo_time)]
        elif mode == "crashboot":       # a fake virus "crashed" Mericigo
            self.phases = [("black", 1.0), ("logo", logo_time)]
        elif mode == "shutdown":
            self.phases = [("msg", 2.2), ("black", 0.8)]
        else:  # "postreset": short logo after a reset, then setup
            self.phases = [("black", 0.6), ("logo", 1.8)]
        if self.no_loader:            # no boot loader: no logo, straight to the error screen
            self.phases = [p for p in self.phases if p[0] != "logo"] + [("black", 1.2)]
        self.idx = 0
        self.ended = False
        self.hits = ui.Hits()
        self.mouse = (0, 0)
        if mode in ("restart", "shutdown") and shell.desktop:
            shell.desktop.close_menus()

    def offering(self):
        return self.offer and not self.ended and self.phases[self.idx][0] == "logo"

    def open_reset(self):
        if not self.offering():
            return
        self.ended = True
        from system.reset import ResetScreen
        self.shell.goto(ResetScreen(self.shell, "confirm"))

    def handle(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            self.mouse = ev.pos
        if not self.offering():
            return
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_r:
            self.open_reset()
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.hits.click(ev.pos)

    def update(self, dt):
        if self.ended:
            return
        self.t += dt
        kind, dur = self.phases[self.idx]
        if self.t >= dur:
            self.t = 0.0
            if kind == "msg" and self.mode in ("restart", "shutdown"):
                self.shell.end_session()
            self.idx += 1
            if self.idx >= len(self.phases):
                self.finish()
                self.idx = len(self.phases) - 1

    def finish(self):
        if self.ended:
            return
        self.ended = True
        if self.mode == "shutdown":
            self.shell.running = False
        else:
            self.shell.after_boot()

    def draw(self, surf):
        self.hits.clear()
        kind, dur = self.phases[self.idx]
        if kind == "black":
            surf.fill((0, 0, 0))
        elif kind == "logo":
            surf.fill((0, 0, 0))
            ui.logo(surf, (W // 2, H // 2 - 70), 110)
            ui.text(surf, "Mericigo 11", (W // 2, H // 2 + 20), 26, (240, 240, 240), anchor="center")
            ui.spinner(surf, (W // 2, H // 2 + 130), 20, (255, 255, 255))
            if self.offering():
                self.draw_offer(surf, dur)
        elif kind == "msg":
            surf.fill(BLUE)
            ui.spinner(surf, (W // 2, H // 2 - 30), 22, (255, 255, 255))
            msg = T("restarting") if self.mode == "restart" else T("shutting_down")
            ui.text(surf, msg, (W // 2, H // 2 + 40), 26, (255, 255, 255), anchor="center")

    def draw_offer(self, surf, dur):
        label = T("boot_reset_btn")
        bw = max(110, ui.text_w(label, 14) + 36)
        r = pygame.Rect(W // 2 - bw // 2, H - 96, bw, 34)
        hov = r.collidepoint(self.mouse)
        ui.rrect(surf, (70, 70, 76) if hov else (40, 40, 44), r, 6)
        ui.rrect(surf, (110, 110, 118), r, 6, 1)
        ui.text(surf, label, r.center, 14, (240, 240, 240), anchor="center")
        self.hits.add(r, self.open_reset)
        ui.text(surf, T("boot_reset_hint"), (W // 2, r.bottom + 18), 13, (170, 170, 176), anchor="center")
        # thin bar showing how long the offer stays
        left = max(0.0, 1 - self.t / dur)
        pygame.draw.rect(surf, (60, 60, 66), (r.x, r.bottom + 34, r.w, 2))
        pygame.draw.rect(surf, (150, 150, 160), (r.x, r.bottom + 34, int(r.w * left), 2))
