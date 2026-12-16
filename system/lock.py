"""Lock screen and sign-in screen."""
import math
import time
import pygame
import lang
from lang import T
from system import ui, wallpaper, icons
from system.ui import W, H


class LockScreen:
    def __init__(self, shell):
        self.shell = shell
        self.mode = "clock"      # "clock" -> "signin"
        self.anim = 0.0          # 0..1 slide-up progress
        self.pw = ui.TextInput(password=True, maxlen=32)
        self.hits = ui.Hits()
        self.mouse = (0, 0)
        self.error = ""
        self.shake_t = 0.0
        self.checking = 0.0

    def open_signin(self):
        if self.mode != "signin":
            self.mode = "signin"
            self.pw.set("")
            self.pw.focus_me()

    def submit(self):
        if self.checking > 0:
            return
        if self.shell.check_password(self.pw.value):
            self.checking = 0.7   # short "Welcome" moment
        else:
            self.error = T("wrong_password")
            from system import ownerpack as _op
            _op.event(self.shell, "use:wrongpw")
            self.shake_t = 0.5
            self.pw.set("")

    def handle(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            self.mouse = ev.pos
            return
        if self.mode == "clock":
            if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                self.open_signin()
            return
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.hits.click(ev.pos)
            self.pw.focus = True
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.mode = "clock"
        elif ev.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
            self.pw.focus = True
            r = self.pw.handle(ev)
            if r == "enter":
                self.submit()
            elif r == "changed":
                self.error = ""

    def update(self, dt):
        target = 1.0 if self.mode == "signin" else 0.0
        self.anim += (target - self.anim) * min(1, dt * 12)
        if self.shake_t > 0:
            self.shake_t = max(0, self.shake_t - dt)
        if self.checking > 0:
            self.checking -= dt
            if self.checking <= 0:
                self.shell.start_session()

    def draw(self, surf):
        self.hits.clear()
        idx = self.shell.data.get("wallpaper", 0)
        a = ui.ease_out(self.anim)
        surf.blit(wallpaper.make(idx), (0, 0))
        if a > 0.01:
            b = wallpaper.blurred(idx, dim=80).copy()
            b.set_alpha(int(255 * a))
            surf.blit(b, (0, 0))
        # clock slides up and fades
        now = time.localtime()
        off = int(-a * 260)
        if a < 0.98:
            alpha = int(255 * (1 - a))
            tm = lang.fmt_time(now, big=True)
            img = ui.font(110, True).render(tm, True, (255, 255, 255))
            img.set_alpha(alpha)
            surf.blit(img, img.get_rect(center=(W // 2, 190 + off)))
            dimg = ui.font(26).render(lang.fmt_date_long(now), True, (255, 255, 255))
            dimg.set_alpha(alpha)
            surf.blit(dimg, dimg.get_rect(center=(W // 2, 275 + off)))
            hint = ui.font(15).render(T("lock_hint"), True, (235, 240, 250))
            hint.set_alpha(int(alpha * (0.6 + 0.4 * math.sin(time.time() * 2))))
            surf.blit(hint, hint.get_rect(center=(W // 2, H - 60)))
            # status icons bottom-right
            icons.draw_glyph_line(surf, "wifi", (W - 80, H - 46, 24, 24), (255, 255, 255))
            icons.draw_glyph_line(surf, "volume", (W - 50, H - 46, 24, 24), (255, 255, 255))
        if a > 0.02:
            self.draw_signin(surf, a)

    def draw_signin(self, surf, a):
        layer = pygame.Surface((W, H), pygame.SRCALPHA)
        shake = 0
        if self.shake_t > 0:
            shake = int(math.sin(self.shake_t * 60) * 14 * (self.shake_t / 0.5))
        cx = W // 2
        cy = H // 2 - 60 + int((1 - a) * 60)
        user = self.shell.user
        ui.avatar(layer, (cx, cy - 20), 72, self.shell.avatar_color(), user.get("name", ""))
        ui.text(layer, user.get("name", ""), (cx, cy + 82), 28, (255, 255, 255), anchor="center")
        if self.checking > 0:
            ui.text(layer, T("welcome"), (cx, cy + 140), 20, (255, 255, 255), anchor="center")
            ui.spinner(layer, (cx, cy + 190), 14, (255, 255, 255))
        else:
            box = pygame.Rect(0, 0, 300, 38)
            box.center = (cx + shake, cy + 145)
            self.pw.placeholder = T("ph_password")
            self.pw.draw(layer, box, self.hits, self.mouse, 15, 4, dark_box=True)
            go = pygame.Rect(box.right + 6, box.y, 38, 38)
            hov = go.collidepoint(self.mouse)
            ui.rrect(layer, (255, 255, 255, 90 if hov else 50), go, 4)
            icons.draw_glyph_line(layer, "arrow", go, (255, 255, 255))
            self.hits.add(go, self.submit)
            if self.error:
                ui.text(layer, self.error, (cx, box.bottom + 24), 15, (255, 255, 255), anchor="center")
                ok = pygame.Rect(0, 0, 120, 32)
                ok.center = (cx, box.bottom + 62)
                ui.rrect(layer, (255, 255, 255, 70 if ok.collidepoint(self.mouse) else 40), ok, 4)
                ui.text(layer, T("btn_ok"), ok.center, 14, (255, 255, 255), anchor="center")
                self.hits.add(ok, lambda: setattr(self, "error", ""))
            ui.text(layer, T("signin_esc"), (cx, H - 40), 13, (220, 225, 235), anchor="center")
        layer.set_alpha(int(255 * a))
        surf.blit(layer, (0, 0))
