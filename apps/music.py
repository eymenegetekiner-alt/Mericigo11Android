"""Music player: the built-in playlist is fake (no audio); a real music file
(downloaded or dragged into Mericigo: mp3, mp2, ogg, wav ...) really plays."""
import math
import random
import pygame
from apps.base import App
from lang import T
from system import ui, icons

SONGS = [
    ("Neon Skyline", "The Pixel Drivers", 214, (230, 60, 120)),
    ("Bosphorus Breeze", "Mavi Dalga", 187, (0, 140, 210)),
    ("Midnight Compiler", "Byte Theory", 242, (90, 60, 200)),
    ("Kahve ve Yağmur", "Sonbahar Kulübü", 199, (160, 100, 60)),
    ("Lo-Fi Desktop", "Taskbar Kids", 165, (40, 160, 120)),
    ("Blue Screen Blues", "Error 404", 228, (0, 90, 180)),
    ("Anadolu Ekspresi", "Demiryolu", 256, (220, 120, 30)),
    ("Snake Charmer", "8-Bit Bazaar", 176, (60, 170, 60)),
]


class MusicApp(App):
    app_id = "music"
    size = (820, 520)
    min_size = (660, 440)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.idx = 0
        self.pos = 0.0
        self.playing = False
        self.volume = 0.7
        self.shuffle = False
        self.bars = [0.0] * 32
        self.t = 0.0
        self.dragging = None
        self.real = None          # (path, name) of a real music file
        self.real_err = False
        self.real_len = 0.0
        if kw.get("real"):
            self.open_real(kw["real"], kw.get("name") or "")

    # ---------------- real music file
    def open_real(self, path, name):
        import os
        self.real = (path, name or os.path.basename(path))
        self.real_err = False
        self.pos = 0.0
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(self.volume)
            pygame.mixer.music.play()
            self.playing = True
            try:
                self.real_len = pygame.mixer.Sound(path).get_length() if os.path.getsize(path) < 40 * 1024 * 1024 else 0.0
            except Exception:
                self.real_len = 0.0
        except Exception:
            self.real_err = True
            self.playing = False

    def reopen(self, real=None, name=None, **kw):
        if real:
            self.open_real(real, name)

    def real_toggle(self):
        if self.real_err:
            return
        if self.playing:
            pygame.mixer.music.pause()
        else:
            if pygame.mixer.music.get_busy() or self.pos > 0:
                pygame.mixer.music.unpause()
            else:
                pygame.mixer.music.play()
        self.playing = not self.playing

    def real_seek(self, f):
        if self.real_len > 0 and not self.real_err:
            self.pos = f * self.real_len
            try:
                pygame.mixer.music.play(start=self.pos)
                if not self.playing:
                    pygame.mixer.music.pause()
            except Exception:
                pass

    def leave_real(self):
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass
        self.real = None
        self.playing = False
        self.pos = 0.0

    def on_close(self):
        if self.real:
            self.leave_real()

    def get_title(self):
        if self.real:
            return f"{self.real[1]} - {T('app_music')}"
        if self.playing:
            return f"{SONGS[self.idx][0]} - {T('app_music')}"
        return T("app_music")

    def play(self, i=None):
        if self.real:
            if i is None:
                return self.real_toggle()
            self.leave_real()
        if i is not None:
            if i != self.idx:
                self.pos = 0
            self.idx = i
            self.playing = True
        else:
            self.playing = not self.playing

    def nxt(self, d=1):
        if self.shuffle and d > 0:
            self.idx = random.choice([i for i in range(len(SONGS)) if i != self.idx])
        else:
            self.idx = (self.idx + d) % len(SONGS)
        self.pos = 0

    def update(self, dt):
        self.t += dt
        if self.real:
            if self.playing:
                self.pos += dt
                if not pygame.mixer.music.get_busy():
                    self.playing = False          # song finished
                    self.pos = 0.0
            for i in range(len(self.bars)):
                target = ((0.35 + 0.65 * abs(math.sin(self.t * (2 + i * 0.37) + i))) * (0.5 + 0.5 * random.random()) * self.volume
                          if self.playing else 0.04)
                self.bars[i] += (target - self.bars[i]) * min(1, dt * 12)
            return
        if self.playing:
            self.pos += dt
            if self.pos >= SONGS[self.idx][2]:
                self.nxt()
        for i in range(len(self.bars)):
            if self.playing:
                target = (0.35 + 0.65 * abs(math.sin(self.t * (2 + i * 0.37) + i))) * (0.5 + 0.5 * random.random()) * self.volume
            else:
                target = 0.04
            self.bars[i] += (target - self.bars[i]) * min(1, dt * 12)

    def on_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_SPACE:
                self.play()
            elif ev.key == pygame.K_RIGHT:
                self.nxt()
            elif ev.key == pygame.K_LEFT:
                self.nxt(-1)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self._drag(ev.pos, start=True)
        elif ev.type == pygame.MOUSEMOTION and self.dragging:
            self._drag(ev.pos)
        elif ev.type == pygame.MOUSEBUTTONUP:
            self.dragging = None

    def _drag(self, pos, start=False):
        for name, r in getattr(self, "_sliders", {}).items():
            if (start and r.inflate(0, 14).collidepoint(pos)) or (not start and self.dragging == name):
                self.dragging = name
                f = max(0.0, min(1.0, (pos[0] - r.x) / r.w))
                if name == "seek":
                    if self.real:
                        self.real_seek(f)
                    else:
                        self.pos = f * SONGS[self.idx][2]
                else:
                    self.volume = f
                    if self.real:
                        pygame.mixer.music.set_volume(f)

    def draw(self, s):
        if self.real:
            return self.draw_real(s)
        C = ui.C
        w, h = self.w, self.h
        list_w = 300
        # playlist
        pygame.draw.rect(s, C["bg"], (0, 0, list_w, h - 90))
        ui.text(s, T("mu_playlist"), (16, 14), 15, bold=True)
        y = 44
        for i, (title, artist, dur, col) in enumerate(SONGS):
            r = pygame.Rect(8, y, list_w - 16, 44)
            if i == self.idx:
                ui.rrect(s, C["sel"], r, 5)
            elif r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 5)
            ui.rrect(s, col, (r.x + 6, r.y + 6, 32, 32), 4)
            icons.draw_glyph_line(s, "pause" if (i == self.idx and self.playing) else "play", (r.x + 6, r.y + 6, 32, 32), (255, 255, 255))
            ui.text(s, title, (r.x + 48, r.y + 6), 13, bold=i == self.idx, maxw=r.w - 100)
            ui.text(s, artist, (r.x + 48, r.y + 24), 11, C["sub"], maxw=r.w - 100)
            ui.text(s, f"{dur // 60}:{dur % 60:02d}", (r.right - 8, r.centery), 11, C["sub"], anchor="midright")
            self.hits.add(r, lambda k=i: self.play(k))
            y += 46
        # now playing
        title, artist, dur, col = SONGS[self.idx]
        ax = list_w + 30
        aw = w - ax - 30
        art = pygame.Rect(ax, 24, min(220, aw // 2), min(220, aw // 2))
        for k in range(art.h):
            pygame.draw.line(s, ui.mix(col, (20, 20, 30), k / art.h * 0.7), (art.x, art.y + k), (art.right, art.y + k))
        pygame.draw.circle(s, ui.mix(col, (255, 255, 255), 0.3), art.center, art.w // 3, 3)
        pygame.draw.circle(s, (255, 255, 255), art.center, art.w // 10)
        icons.draw_app(s, "music", (art.right - 40, art.bottom - 40), 32)
        tx = art.right + 24
        ui.text(s, T("mu_now") if self.playing else T("mu_paused"), (tx, art.y + 10), 12, C["accent"], True)
        ui.text(s, title, (tx, art.y + 34), 24, bold=True, maxw=w - tx - 20)
        ui.text(s, artist, (tx, art.y + 70), 15, C["sub"], maxw=w - tx - 20)
        ui.text(s, T("mu_fake_note"), (tx, art.y + 100), 11, C["sub"], maxw=w - tx - 20)
        # visualizer
        vz = pygame.Rect(tx, art.y + 130, w - tx - 30, art.bottom - art.y - 130)
        bw = max(2, vz.w // len(self.bars) - 2)
        for i, b in enumerate(self.bars):
            bh = max(2, int(vz.h * b))
            pygame.draw.rect(s, ui.mix(col, C["accent"], i / len(self.bars)), (vz.x + i * (bw + 2), vz.bottom - bh, bw, bh), border_radius=2)
        # bottom controls
        bar_y = h - 90
        pygame.draw.rect(s, C["panel"], (0, bar_y, w, 90))
        pygame.draw.line(s, C["border"], (0, bar_y), (w, bar_y))
        seek = pygame.Rect(90, bar_y + 18, w - 180, 6)
        ui.text(s, f"{int(self.pos) // 60}:{int(self.pos) % 60:02d}", (seek.x - 12, seek.centery), 12, C["sub"], anchor="midright")
        ui.text(s, f"{dur // 60}:{dur % 60:02d}", (seek.right + 12, seek.centery), 12, C["sub"], anchor="midleft")
        ui.rrect(s, C["border"], seek, 3)
        f = self.pos / dur
        ui.rrect(s, C["accent"], (seek.x, seek.y, int(seek.w * f), seek.h), 3)
        pygame.draw.circle(s, C["accent"], (seek.x + int(seek.w * f), seek.centery), 7)
        cx = w // 2
        cy = bar_y + 58
        self.icon_button(s, (cx - 100, cy - 18, 36, 36), "prev", lambda: self.nxt(-1))
        pr = pygame.Rect(cx - 22, cy - 22, 44, 44)
        pygame.draw.circle(s, C["accent"], pr.center, 22)
        icons.draw_glyph_line(s, "pause" if self.playing else "play", pr, C["accent_text"])
        self.hits.add(pr, self.play)
        self.icon_button(s, (cx + 64, cy - 18, 36, 36), "next", self.nxt)
        self.button(s, (20, cy - 15, 90, 30), T("mu_shuffle"), lambda: setattr(self, "shuffle", not self.shuffle),
                    "accent" if self.shuffle else "ghost", size=12)
        vol = pygame.Rect(w - 150, cy - 3, 120, 6)
        icons.draw_glyph_line(s, "volume", (vol.x - 32, cy - 12, 24, 24), C["text"])
        ui.rrect(s, C["border"], vol, 3)
        ui.rrect(s, C["accent"], (vol.x, vol.y, int(vol.w * self.volume), vol.h), 3)
        pygame.draw.circle(s, C["accent"], (vol.x + int(vol.w * self.volume), vol.centery), 7)
        self._sliders = {"seek": seek, "vol": vol}


    def draw_real(self, s):
        """A real music file: big cover, title, play/pause, seek and volume."""
        C = ui.C
        w, h = self.w, self.h
        col = (0, 120, 212)
        name = self.real[1]
        self.button(s, (16, 14, 170, 30), T("mu_back_list"), self.leave_real, "ghost", size=12)
        art = pygame.Rect(40, 64, min(240, h - 200), min(240, h - 200))
        for k in range(art.h):
            pygame.draw.line(s, ui.mix(col, (20, 20, 30), k / max(1, art.h) * 0.7), (art.x, art.y + k), (art.right, art.y + k))
        icons.draw_app(s, "music", art.center, art.w // 2, "center")
        tx = art.right + 30
        state = T("mu_cant_play") if self.real_err else (T("mu_now") if self.playing else T("mu_paused"))
        ui.text(s, state, (tx, art.y + 10), 12, (200, 40, 40) if self.real_err else C["accent"], True)
        ui.text(s, name, (tx, art.y + 34), 22, bold=True, maxw=w - tx - 20)
        ui.text(s, T("mu_real_note"), (tx, art.y + 68), 12, C["sub"], maxw=w - tx - 20)
        vz = pygame.Rect(tx, art.y + 100, w - tx - 30, art.bottom - art.y - 100)
        bw = max(2, vz.w // len(self.bars) - 2)
        for i, b in enumerate(self.bars):
            bh = max(2, int(vz.h * b))
            pygame.draw.rect(s, ui.mix(col, C["accent"], i / len(self.bars)), (vz.x + i * (bw + 2), vz.bottom - bh, bw, bh), border_radius=2)
        bar_y = h - 90
        pygame.draw.rect(s, C["panel"], (0, bar_y, w, 90))
        pygame.draw.line(s, C["border"], (0, bar_y), (w, bar_y))
        seek = pygame.Rect(90, bar_y + 18, w - 180, 6)
        ln = self.real_len
        p = min(self.pos, ln) if ln else self.pos
        ui.text(s, f"{int(p) // 60}:{int(p) % 60:02d}", (seek.x - 12, seek.centery), 12, C["sub"], anchor="midright")
        ui.text(s, f"{int(ln) // 60}:{int(ln) % 60:02d}" if ln else "--:--", (seek.right + 12, seek.centery), 12, C["sub"], anchor="midleft")
        ui.rrect(s, C["border"], seek, 3)
        f = (p / ln) if ln else 0
        ui.rrect(s, C["accent"], (seek.x, seek.y, int(seek.w * f), seek.h), 3)
        pygame.draw.circle(s, C["accent"], (seek.x + int(seek.w * f), seek.centery), 7)
        cy = bar_y + 58
        pr = pygame.Rect(w // 2 - 22, cy - 22, 44, 44)
        pygame.draw.circle(s, C["accent"], pr.center, 22)
        icons.draw_glyph_line(s, "pause" if self.playing else "play", pr, C["accent_text"])
        self.hits.add(pr, self.real_toggle)
        vol = pygame.Rect(w - 150, cy - 3, 120, 6)
        icons.draw_glyph_line(s, "volume", (vol.x - 32, cy - 12, 24, 24), C["text"])
        ui.rrect(s, C["border"], vol, 3)
        ui.rrect(s, C["accent"], (vol.x, vol.y, int(vol.w * self.volume), vol.h), 3)
        pygame.draw.circle(s, C["accent"], (vol.x + int(vol.w * self.volume), vol.centery), 7)
        self._sliders = {"seek": seek, "vol": vol}
