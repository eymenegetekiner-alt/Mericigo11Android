"""Locker.exe: a JOKE "your files are locked" screen. Nothing is encrypted.
Any 4-digit code unlocks it, and so does Escape followed by R."""
import time
import pygame
from lang import T
from system import ui, icons
from system.ui import W, H


class LockerScreen:
    def __init__(self, shell, back_to):
        self.shell = shell
        self.back_to = back_to
        self.code = ""
        self.t = 0.0
        self.esc_at = -10.0
        self.error = 0.0
        self.unlocked = False

    def unlock(self):
        if not self.unlocked:
            self.unlocked = True
            if not self.shell.viruses.gdi and not self.shell.viruses.popup_on:
                from system import sound
                sound.fan_stop()
            target = self.back_to if self.back_to is not None else self.shell.desktop
            if target is None:
                self.shell.after_boot()
            else:
                self.shell.goto(target)
                self.shell.notify(T("lk_unlocked_title"), T("lk_unlocked_body"), "v:locker")

    @property
    def focus(self):
        """For the phone keyboard: typing while this lock screen is shown."""
        return self.shell.screen_obj is self

    def handle(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN:
            from system import android
            if android.ANDROID and android.CURRENT is not None:
                android.CURRENT.auto_open(self)
        if ev.type == pygame.TEXTINPUT:
            for ch in ev.text:
                if ch.isdigit() and len(self.code) < 4:
                    self.code += ch
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.esc_at = self.t
            elif ev.key == pygame.K_r and (self.t - self.esc_at < 2.0 or pygame.key.get_pressed()[pygame.K_ESCAPE]):
                self.unlock()
            elif ev.key == pygame.K_BACKSPACE:
                self.code = self.code[:-1]
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if len(self.code) == 4:
                    self.unlock()
                else:
                    self.error = 1.5

    def update(self, dt):
        self.t += dt
        self.error = max(0, self.error - dt)

    def draw(self, surf):
        surf.fill((14, 4, 6))
        for i in range(0, H, 4):        # scanlines
            pygame.draw.line(surf, (24, 6, 10), (0, i), (W, i))
        cx = W // 2
        # padlock (pulses slowly, no flashing)
        pulse = 0.85 + 0.15 * abs(((self.t * 0.5) % 2) - 1)
        red = (int(200 * pulse), 20, 30)
        pygame.draw.rect(surf, red, (cx - 45, 110, 90, 70), border_radius=10)
        pygame.draw.arc(surf, red, (cx - 32, 60, 64, 90), 0, 3.1416, 10)
        pygame.draw.circle(surf, (14, 4, 6), (cx, 140), 10)
        ui.text(surf, T("lk_title"), (cx, 220), 34, (255, 70, 70), True, "center", mono=True)
        ui.text_block(surf, T("lk_body"), (cx - 330, 262), 16, 660, (230, 200, 200))
        # fake countdown
        left = max(0, 24 * 3600 - int(self.t))
        tm = f"{left // 3600:02d}:{left // 60 % 60:02d}:{left % 60:02d}"
        ui.text(surf, T("lk_timer"), (cx, 360), 14, (200, 150, 150), anchor="center")
        ui.text(surf, tm, (cx, 396), 46, (255, 90, 90), True, "center", mono=True)
        # code boxes
        ui.text(surf, T("lk_enter"), (cx, 460), 15, (230, 210, 210), anchor="center")
        for i in range(4):
            r = pygame.Rect(cx - 106 + i * 54, 482, 46, 54)
            ui.rrect(surf, (40, 10, 14), r, 6)
            ui.rrect(surf, (255, 70, 70) if i == len(self.code) else (110, 30, 36), r, 6, 2)
            if i < len(self.code):
                ui.text(surf, self.code[i], r.center, 28, (255, 255, 255), True, "center", mono=True)
        if self.error > 0:
            ui.text(surf, T("lk_need4"), (cx, 556), 14, (255, 120, 120), anchor="center")
        ui.text(surf, T("lk_joke"), (cx, H - 40), 13, (150, 110, 110), anchor="center")
