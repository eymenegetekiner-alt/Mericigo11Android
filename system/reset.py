"""'Reset this PC': confirmation + a 60-second Windows-style reset screen.

Once the progress screen has started it can't be cancelled (Escape is ignored).
At 100% data.dll and any leftover save files are deleted, then setup starts again."""
import random
import pygame
import lang
from lang import T
from system import ui
from system.ui import W, H

DURATION = 60.0
BG = (0, 40, 104)


def make_timeline(duration=DURATION, rng=None):
    """Keyframes (time, percent): rises smoothly with a few short random pauses and
    reaches 100 exactly at `duration`."""
    rng = rng or random.Random()
    n_pause = rng.randint(5, 8)
    pause_total = duration * rng.uniform(0.15, 0.25)
    raw = [rng.uniform(0.5, 1.5) for _ in range(n_pause)]
    pauses = [p / sum(raw) * pause_total for p in raw]
    stops = sorted(rng.uniform(4, 96) for _ in range(n_pause))
    # rising stretches between stops, each with a slightly different speed
    marks = [0.0] + stops + [100.0]
    weights = [(marks[i + 1] - marks[i]) * rng.uniform(0.7, 1.4) for i in range(len(marks) - 1)]
    rise_total = duration - pause_total
    t = 0.0
    keys = [(0.0, 0.0)]
    for i in range(len(marks) - 1):
        t += weights[i] / sum(weights) * rise_total
        keys.append((t, marks[i + 1]))
        if i < n_pause:
            t += pauses[i]
            keys.append((t, marks[i + 1]))
    # floating-point tidy-up: the last key is exactly (duration, 100)
    keys[-1] = (duration, 100.0)
    return keys


def percent_at(keys, t):
    if t <= 0:
        return 0.0
    if t >= keys[-1][0]:
        return 100.0
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            if t1 == t0:
                return p1
            return p0 + (p1 - p0) * (t - t0) / (t1 - t0)
    return 100.0


class ResetScreen:
    def __init__(self, shell, stage="confirm"):
        self.shell = shell
        self.stage = stage
        self.hits = ui.Hits()
        self.mouse = (0, 0)
        self.t = 0.0
        self.keys = make_timeline()
        self.done = False
        self.hold = 0.0
        self.alt_down = False      # secret: hold Alt for 10 s -> "Set To Owner and Reset"
        self.alt_t = 0.0
        self.owner_btn = False
        if stage == "progress":
            self.start()

    # ------------------------------------------------------------ flow
    def start(self):
        self.stage = "progress"
        self.t = 0.0
        # stop every open app so nothing saves while the reset runs
        if self.shell.desktop:
            self.shell.desktop.close_menus()
        self.shell.end_session()

    def cancel(self):
        if self.stage == "confirm":
            self.shell.after_boot()     # continue the normal boot

    def percent(self):
        return int(percent_at(self.keys, self.t))

    def handle(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            self.mouse = ev.pos
        if self.stage != "confirm":
            return                      # progress can't be cancelled
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_LALT, pygame.K_RALT):
            self.alt_down = True
        elif ev.type == pygame.KEYUP and ev.key in (pygame.K_LALT, pygame.K_RALT):
            self.alt_down = False
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.hits.click(ev.pos)
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.cancel()
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.start()

    def set_owner(self):
        from system import badges
        badges.unlock(self.shell, badges.HIDDEN)
        self.start()

    def update(self, dt):
        if self.stage == "confirm" and not self.owner_btn:
            held = self.alt_down
            try:
                held = held or bool(pygame.key.get_mods() & pygame.KMOD_ALT)
                # phone: keep a finger on the screen (not on a button) for 10 s
                if pygame.mouse.get_pressed()[0] and not any(r.collidepoint(pygame.mouse.get_pos()) for r, _ in self.hits.items):
                    held = True
            except Exception:
                pass
            self.alt_t = self.alt_t + dt if held else 0.0
            if self.alt_t >= 10.0:
                self.owner_btn = True
        if self.stage != "progress":
            return
        if self.done:
            # keep "100% complete" on screen for a moment, then the boot logo
            self.hold -= dt
            if self.hold <= 0:
                self.shell.after_reset()
            return
        self.t += dt
        if self.t >= DURATION:
            self.t = DURATION
            self.done = True
            self.hold = 0.8
            self.shell.wipe_for_reset()     # data is deleted exactly at 100%

    # ------------------------------------------------------------ draw
    def draw(self, surf):
        self.hits.clear()
        surf.fill(BG)
        if self.stage == "confirm":
            self.draw_confirm(surf)
        else:
            self.draw_progress(surf)

    def draw_confirm(self, surf):
        card = pygame.Rect(0, 0, 560, 250)
        card.center = (W // 2, H // 2)
        ui.shadow(surf, card, 10, 20, 120)
        ui.rrect(surf, (255, 255, 255), card, 10)
        ui.logo(surf, (card.x + 46, card.y + 52), 34)
        ui.text(surf, T("rst_title"), (card.x + 80, card.y + 52), 22, (26, 26, 26), True, "midleft")
        ui.text_block(surf, T("rst_body"), (card.x + 30, card.y + 100), 15, card.w - 60, (80, 80, 80))
        by = card.bottom - 66
        go = pygame.Rect(card.right - 30 - 150 - 12 - 150, by, 150, 40)
        cancel = pygame.Rect(card.right - 30 - 150, by, 150, 40)
        for r, label, act, primary in ((go, T("rst_go"), self.start, True), (cancel, T("btn_cancel"), self.cancel, False)):
            hov = r.collidepoint(self.mouse)
            if primary:
                ui.rrect(surf, (210, 50, 40) if hov else (196, 43, 28), r, 6)
                ui.text(surf, label, r.center, 15, (255, 255, 255), True, "center")
            else:
                ui.rrect(surf, (232, 232, 232) if hov else (246, 246, 246), r, 6)
                ui.rrect(surf, (200, 200, 200), r, 6, 1)
                ui.text(surf, label, r.center, 15, (26, 26, 26), anchor="center")
            self.hits.add(r, act)
        if self.alt_t > 1.0 and not self.owner_btn:
            # a thin gold line quietly fills while Alt is held
            pygame.draw.rect(surf, (230, 180, 40), (card.x + 10, card.bottom - 6, int((card.w - 20) * min(1, self.alt_t / 10)), 2))
        if self.owner_btn:
            ob = pygame.Rect(0, 0, 300, 46)
            ob.midtop = (card.centerx, card.bottom + 24)
            hov = ob.collidepoint(self.mouse)
            ui.rrect(surf, (255, 205, 60) if hov else (230, 175, 30), ob, 8)
            ui.rrect(surf, (120, 80, 0), ob, 8, 2)
            ui.text(surf, "Set To Owner and Reset", ob.center, 16, (40, 25, 0), True, "center")
            self.hits.add(ob, self.set_owner)

    def draw_progress(self, surf):
        ui.spinner(surf, (W // 2, H // 2 - 60), 24, (255, 255, 255))
        ui.text(surf, T("rst_progress", pct=lang.pct(self.percent())), (W // 2, H // 2 + 20), 28, (255, 255, 255), anchor="center")
        ui.text(surf, T("rst_dont_off"), (W // 2, H // 2 + 64), 17, (200, 215, 240), anchor="center")
