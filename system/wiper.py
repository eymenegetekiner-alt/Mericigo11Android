"""OWNER "wiper" viruses: the fake PC is wiped (only the data inside data.dll),
then a black screen says the only way out is deleting data.dll.
Nothing outside Mericigo is touched: the user deletes data.dll by hand,
Mericigo notices (or starts fresh next time) and runs setup again."""
import random
import time
import pygame
from lang import T
from system import ui, storage
from system.ui import W, H

WIPE_TIME = 9.0


class WiperScreen:
    def __init__(self, shell, vid, wiping=True):
        self.shell = shell
        self.vid = vid
        self.t = 0.0 if wiping else WIPE_TIME
        self.lines = []
        self.wiped = not wiping
        name = shell.data.get("user", {}).get("name", "User")
        files = [f["name"] for folder in shell.data.get("fs", {}).values() for f in folder if isinstance(f, dict) and "name" in f]
        base = ["Desktop", "Documents", "Downloads", "Pictures", "Music", "AppData", "Windows", "System32"]
        rnd = random.Random(vid)
        self.queue = [f"C:\\Users\\{name}\\{rnd.choice(base[:5])}\\{n}" for n in files]
        self.queue += [f"C:\\Users\\{name}\\{b}\\{rnd.choice(['cache', 'temp', 'config', 'save'])}{i}.dat"
                       for i, b in enumerate(base * 4)]
        self.queue += [f"C:\\Windows\\System32\\{n}" for n in ("kernel32.dll", "hal.dll", "winload.exe", "drivers", "config")]
        self.qi = 0

    def wipe_data(self):
        """Delete the fake PC's files and apps (inside data.dll only)."""
        d = self.shell.data
        for k in list(d.get("fs", {})):
            d["fs"][k] = []
        d["installed"] = []
        d["virus_installed"] = []
        d["infected"] = "wipe:" + self.vid
        self.shell.save()

    def handle(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_r and self.wiped:
            pass   # no way out from here: data.dll must be deleted

    def update(self, dt):
        if self.wiped:
            self.t += dt
            return
        self.t += dt
        want = int(len(self.queue) * min(1.0, self.t / (WIPE_TIME - 1)))
        while self.qi < want:
            self.lines.append(self.queue[self.qi])
            self.qi += 1
        self.lines = self.lines[-22:]
        if self.t >= WIPE_TIME:
            self.wiped = True
            self.wipe_data()

    def draw(self, surf):
        surf.fill((8, 0, 0))
        red = (230, 40, 40)
        if not self.wiped:
            ui.text(surf, T("wipe_title"), (60, 40), 26, red, True, mono=True)
            p = min(1.0, self.t / (WIPE_TIME - 1))
            ui.text(surf, T("wipe_progress", p=int(p * 100)), (60, 84), 16, (240, 200, 200), mono=True)
            bar = pygame.Rect(60, 114, W - 120, 14)
            pygame.draw.rect(surf, (80, 10, 10), bar)
            pygame.draw.rect(surf, red, (bar.x, bar.y, int(bar.w * p), bar.h))
            y = 150
            for ln in self.lines:
                ui.text(surf, T("wipe_deleted") + "  " + ln, (60, y), 14, (170, 120, 120), mono=True, maxw=W - 120)
                y += 24
            return
        # skull + message
        cx = W // 2
        pygame.draw.circle(surf, (220, 220, 220), (cx, 150), 62)
        pygame.draw.rect(surf, (220, 220, 220), (cx - 36, 190, 72, 46), border_radius=8)
        for dx in (-24, 24):
            pygame.draw.circle(surf, (8, 0, 0), (cx + dx, 145), 17)
        pygame.draw.polygon(surf, (8, 0, 0), [(cx, 168), (cx - 9, 186), (cx + 9, 186)])
        for dx in (-20, 0, 20):
            pygame.draw.line(surf, (8, 0, 0), (cx + dx, 212), (cx + dx, 236), 4)
        ui.text(surf, T("wipe_done"), (cx, 290), 30, red, True, "center")
        ui.text(surf, T("wipe_how1"), (cx, 345), 19, (240, 240, 240), True, "center")
        from system import android
        if android.ANDROID:
            # a phone has no file to delete by hand: clearing the app's data deletes data.dll
            ui.text(surf, T("wipe_how2_phone"), (cx, 385), 16, (200, 200, 200), anchor="center")
            ui.text(surf, T("wipe_path_phone"), (cx, 420), 15, (255, 210, 90), anchor="center", maxw=W - 80)
        else:
            ui.text(surf, T("wipe_how2"), (cx, 385), 16, (200, 200, 200), anchor="center")
            ui.text(surf, storage.DATA_FILE, (cx, 420), 14, (255, 210, 90), anchor="center", mono=True, maxw=W - 80)
        ui.text(surf, T("wipe_how3"), (cx, 460), 15, (170, 170, 170), anchor="center")
        if int(self.t * 1.5) % 2 == 0:       # slow blink (< 3 per second)
            ui.text(surf, T("wipe_code", v=self.vid.upper()), (cx, 640), 13, (140, 60, 60), anchor="center", mono=True)
