"""FAKE viruses for virus.store.

SAFETY: everything here only changes what is drawn inside the Mericigo pygame
window, Mericigo's own windows, and Mericigo's own data (data.dll). Nothing touches
the real Windows: no win32/GDI calls, no files outside the project folder, no
registry, no startup entries, no real processes. Closing the window ends it all.

The "GDI-style" effects are pygame post-processing of Mericigo's own screen image.
Flashing effects never switch faster than 2.5 times per second, and with
Settings → "Reduce flashing" they use slow, smooth colour shifts instead."""
import math
import random
import pygame
import lang
from lang import T
from system import ui, icons, sound
from system.ui import W, H, TASKBAR_H

# id: (kind, danger 1-5, crash code or None)
VIRUSES = {
    "tunnel": ("gdi", 5, "VIRU000"),
    "melt": ("gdi", 4, "VIRU001"),
    "invert": ("gdi", 3, "VIRU002"),
    "glitch": ("gdi", 4, "VIRU003"),
    "icons": ("gdi", 3, "VIRU004"),
    "shake": ("gdi", 3, "VIRU005"),
    "popup": ("popup", 2, None),
    "rename": ("rename", 3, None),
    "locker": ("locker", 4, None),
    "prank": ("joke", 1, None),
    "cat": ("joke", 1, None),
    "sallewin": ("gdi", 4, "VIRU006"),   # reward of the "system files" badge
}
ORDER = list(VIRUSES)
REWARD_ONLY = {"sallewin": "sysfiles"}     # virus -> badge needed to see it on free.hack


def visible_order():
    from system import badges
    return [v for v in ORDER if v not in REWARD_ONLY or badges.has(REWARD_ONLY[v])]
DURATION = {"tunnel": 15.0}          # GDI effects build up for this long, then crash
DEFAULT_DURATION = 20.0
FLASH_SLOT = 0.4                     # seconds per flash state -> at most 2.5 flashes/s
POPUP_CAP = 40
RENAME_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghkmnpqrstuvwxyz0123456789#$%&@!?"


def exe_name(vid):
    return T("app_v:" + vid) + ".exe"      # e.g. roblox-hack.exe


def crash_code(vid):
    if vid == "cmd":
        return "MANUALLY_INITIATED_CRASH"
    if vid == "sysfiles":
        return "CRITICAL_PROCESS_DIED"
    code = VIRUSES.get(vid, ("gdi", 0, "VIRU999"))[2] or "VIRU999"
    if vid == "tunnel" and lang.current() == "tr":
        return "V00000"          # as requested for the Turkish tunnel crash text
    return code


def apply_renames(data):
    """Load the Rename.exe overrides (kept in data.dll until a reset)."""
    lang.OVERRIDES.clear()
    for aid, name in data.get("renamed", {}).items():
        lang.OVERRIDES["app_" + aid] = name


class VirusManager:
    def __init__(self, shell):
        self.shell = shell
        self.clear()

    def clear(self):
        """Stop every running effect (restart / shut down / crash)."""
        sound.fan_stop()
        self.gdi = None
        self.t = 0.0
        self.prev = None
        self.melt = None
        self.glitches = []
        self.glitch_t = 0.0
        self.icon_trail = []
        self.spawn_acc = 0.0
        self.win_off = {}
        self.jitter_t = 0.0
        self.shake_off = (0, 0)
        self.popup_on = False
        self.cat_t = None

    def reduce(self):
        return bool(self.shell.data.get("reduce_flashing"))

    # ------------------------------------------------------------ start
    def stop(self, vid):
        """Antivirus removed this virus: stop its effect."""
        if self.gdi == vid:
            self._undo_shake()
            self.gdi = None
            sound.fan_stop()
        if vid == "popup" and self.popup_on:
            self.popup_on = False
            d = self.shell.desktop
            if d:
                for w in d.wm.find_app("errorbox"):
                    d.wm.close(w)
            sound.fan_stop()

    def start(self, vid):
        from system import ownerpack
        ownerpack.event(self.shell, "virus:" + vid)      # OWNER achievements
        kind = VIRUSES[vid][0]
        if kind in ("gdi", "fx", "popup", "locker"):
            sound.fan_start(0.15)          # the PC fan spins up
        if kind in ("gdi", "fx"):
            self._undo_shake()
            self.gdi = vid
            self.t = 0.0
            self.prev = None
            self.melt = None
            self.glitches = []
            self.icon_trail = []
        elif kind == "popup":
            self.popup_on = True
            for _ in range(3):
                self.spawn_popup()
        elif kind == "rename":
            self.rename_everything()
        elif kind == "locker":
            from system.locker import LockerScreen
            self.shell.goto(LockerScreen(self.shell, self.shell.screen_obj))
        elif vid == "prank":
            self.shell.open_app("joke")
        elif vid == "cat":
            self.cat_t = 0.0

    def spawn_popup(self):
        d = self.shell.desktop
        if not d or len(d.wm.find_app("errorbox")) >= POPUP_CAP:
            return
        win = self.shell.open_app("errorbox")
        if win:
            win.rect.x = random.randint(0, W - win.rect.w)
            win.rect.y = random.randint(0, H - TASKBAR_H - win.rect.h)

    def popup_closed(self):
        """Closing a fake error spawns two more (while Popup.exe is active)."""
        if self.popup_on:
            self.spawn_popup()
            self.spawn_popup()

    def rename_everything(self):
        import apps as registry
        rnd = random.Random()

        def junk(n):
            return "".join(rnd.choice(RENAME_CHARS) for _ in range(n))
        data = self.shell.data
        data["renamed"] = {aid: junk(rnd.randint(5, 10)) for aid in registry.REGISTRY
                           if aid not in ("installer", "errorbox", "joke", "avalert", "smartscreen")}
        # desktop files get random names too (keep the extension so they still open)
        from system import storage
        pos = data.setdefault("icon_pos", {})
        for f in storage.files(data, "Desktop"):
            old = f["name"]
            ext = "." + old.rsplit(".", 1)[1] if "." in old else ""
            new = storage.unique_name(data, "Desktop", junk(rnd.randint(6, 10)) + ext)
            if "file:" + old in pos:
                pos["file:" + new] = pos.pop("file:" + old)
            f["name"] = new
        apply_renames(data)
        self.shell.save()

    # ------------------------------------------------------------ update
    def update(self, dt):
        if self.cat_t is not None:
            self.cat_t += dt
            if self.cat_t > 14:
                self.cat_t = None
        if not self.gdi:
            return
        self.t += dt
        k = self.strength()
        sound.fan_volume(0.15 + 0.8 * k)    # fan gets louder as the virus gets stronger
        if self.gdi == "melt":
            if self.melt is None:
                self.melt = [[0.0, random.uniform(0.4, 1.6)] for _ in range(W // 16)]
            for col in self.melt:
                col[0] = min(H, col[0] + col[1] * (8 + 140 * k * k) * dt * random.uniform(0.3, 1.7))
        elif self.gdi == "glitch":
            self.glitch_t -= dt
            if self.glitch_t <= 0:
                self.glitch_t = 1.2 if self.reduce() else FLASH_SLOT
                self.new_glitches(k)
        elif self.gdi == "icons":
            self.spawn_acc += dt * (6 + 70 * k)
            mx, my = pygame.mouse.get_pos()
            spread = 10 + 140 * k
            while self.spawn_acc >= 1:
                self.spawn_acc -= 1
                self.icon_trail.append((mx + random.uniform(-spread, spread) - 16,
                                        my + random.uniform(-spread, spread) - 16, random.random() < 0.55))
            del self.icon_trail[:-1500]
        elif self.gdi == "sallewin":
            # windows bounce up and down, each with its own rhythm
            d = self.shell.desktop
            if d:
                amp = 6 + 50 * k
                for i, w in enumerate(d.wm.windows):
                    ox, oy = self.win_off.get(w.id, (0, 0))
                    ny = int(-abs(math.sin(self.t * 3.0 + i * 0.9)) * amp)
                    w.rect.move_ip(0, ny - oy)
                    self.win_off[w.id] = (0, ny)
        elif self.gdi == "shake":
            amp = 2 + 16 * k
            self.shake_off = (random.randint(-int(amp), int(amp)), random.randint(-int(amp), int(amp)))
            self._shake_windows(int(2 + 8 * k))
            self.jitter_t -= dt
            if self.jitter_t <= 0:
                self.jitter_t = 0.3
                self._jitter_mouse(int(2 + 6 * k))
        if self.t >= self.duration():
            vid = self.gdi
            self._undo_shake()
            if VIRUSES[vid][0] == "fx":          # OWNER effect without a crash: just ends
                self.gdi = None
                sound.fan_stop()
                return
            from system import ownerpack
            end = ownerpack.END.get(vid)
            if end == "mirload":
                self.shell.virus_mirload(vid)
            elif end == "wipe":
                self.shell.virus_wipe(vid)
            else:
                self.shell.virus_crash(vid)

    def duration(self):
        from system import ownerpack
        if self.gdi in ownerpack._BY_ID:
            return ownerpack.FX_DURATION
        return DURATION.get(self.gdi, DEFAULT_DURATION)

    def strength(self):
        return min(1.0, self.t / self.duration())

    def new_glitches(self, k):
        n = int(3 + 40 * k)
        mild = self.reduce()
        self.glitches = []
        for _ in range(n):
            w = random.randint(40, 120 + int(500 * k))
            h = random.randint(6, 30 + int(120 * k))
            x, y = random.randint(0, W - w), random.randint(0, H - h)
            dx, dy = random.randint(-60, 60) * k, random.randint(-20, 20) * k
            if mild:
                tint, mode = random.choice([(235, 235, 255), (255, 235, 235), (235, 255, 240)]), pygame.BLEND_RGB_MULT
            else:
                tint, mode = random.choice([((255, 0, 0), pygame.BLEND_RGB_MULT), ((0, 255, 255), pygame.BLEND_RGB_MULT),
                                            ((90, 0, 120), pygame.BLEND_RGB_ADD), ((0, 120, 60), pygame.BLEND_RGB_ADD),
                                            ((255, 255, 0), pygame.BLEND_RGB_MULT)])
            self.glitches.append((pygame.Rect(x, y, w, h), int(dx), int(dy), tint, mode))

    def _shake_windows(self, amp):
        d = self.shell.desktop
        if not d:
            return
        for w in d.wm.windows:
            ox, oy = self.win_off.get(w.id, (0, 0))
            nx, ny = random.randint(-amp, amp), random.randint(-amp, amp)
            w.rect.move_ip(nx - ox, ny - oy)
            self.win_off[w.id] = (nx, ny)

    def _undo_shake(self):
        d = self.shell.desktop
        if d:
            for w in d.wm.windows:
                ox, oy = self.win_off.get(w.id, (0, 0))
                w.rect.move_ip(-ox, -oy)
        self.win_off = {}
        self.shake_off = (0, 0)

    def _jitter_mouse(self, amp):
        """Nudge the pointer a little, only while it is inside the focused Mericigo window."""
        try:
            if not (pygame.mouse.get_focused() and pygame.key.get_focused()):
                return
            x, y = pygame.mouse.get_pos()
            nx = max(1, min(W - 2, x + random.randint(-amp, amp)))
            ny = max(1, min(H - 2, y + random.randint(-amp, amp)))
            pygame.mouse.set_pos((nx, ny))
        except Exception:
            pass

    # ------------------------------------------------------------ draw
    def apply(self, surf):
        if self.gdi:
            from system import ownerpack
            if self.gdi in ownerpack._BY_ID:
                ownerpack.apply(self, surf, self.gdi, self.strength(), self.t)
            else:
                getattr(self, "fx_" + self.gdi)(surf, self.strength())
        if self.cat_t is not None:
            self.draw_cat(surf)

    def fx_tunnel(self, surf, k):
        # the previous frame is shrunk, rotated and copied into itself -> endless tunnel
        if self.prev is not None:
            small = pygame.transform.smoothscale(self.prev, (W // 2, H // 2))
            rz = pygame.transform.rotozoom(small, 2 + 9 * k, 0.96 - 0.12 * k)
            big = pygame.transform.scale(rz, (rz.get_width() * 2, rz.get_height() * 2))
            big.set_alpha(int(70 + 175 * k))
            surf.blit(big, big.get_rect(center=(W // 2, H // 2)))
        self.prev = surf.copy()

    def fx_melt(self, surf, k):
        if not self.melt:
            return
        snap = surf.copy()
        cw = W // len(self.melt)
        for i, (off, _) in enumerate(self.melt):
            o = int(off)
            if o <= 0:
                continue
            x = i * cw
            surf.fill((0, 0, 0), (x, 0, cw, o))
            surf.blit(snap, (x, o), (x, 0, cw, H - o))

    def _inverted(self, surf):
        inv = pygame.Surface((W, H))
        inv.fill((255, 255, 255))
        inv.blit(surf, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
        return inv

    def fx_invert(self, surf, k):
        if self.reduce():
            # smooth: slowly fade towards the inverted image and back (4 s cycle)
            a = (math.sin(self.t * 2 * math.pi / 4.0) + 1) / 2 * (0.25 + 0.5 * k)
            inv = self._inverted(surf)
            inv.set_alpha(int(255 * a))
            surf.blit(inv, (0, 0))
            return
        slot = int(self.t / FLASH_SLOT)            # changes at most 2.5 times per second
        every = max(1, 4 - int(k * 3.5))           # rarer at the start, every slot at the end
        if slot % (2 * every) == 0:
            surf.blit(self._inverted(surf), (0, 0))

    def fx_glitch(self, surf, k):
        if not self.glitches:
            return
        snap = surf.copy()
        for r, dx, dy, tint, mode in self.glitches:
            piece = snap.subsurface(r).copy()
            piece.fill(tint, special_flags=mode)
            surf.blit(piece, r.move(dx, dy))

    def fx_icons(self, surf, k):
        err, warn = icons.error_icon(32), icons.warning_icon(32)
        for x, y, is_err in self.icon_trail:
            surf.blit(err if is_err else warn, (x, y))

    def fx_sallewin(self, surf, k):
        # the whole screen swings like a pendulum
        ang = math.sin(self.t * 2.2) * (3 + 24 * k)
        snap = pygame.transform.smoothscale(surf, (W // 2, H // 2))
        rot = pygame.transform.rotozoom(snap, ang, 2.0 * (1 + 0.15 * k))
        surf.fill((0, 0, 0))
        surf.blit(rot, rot.get_rect(center=(W // 2, H // 2 - int(20 * k * abs(math.sin(self.t * 2.2))))))

    def fx_shake(self, surf, k):
        dx, dy = self.shake_off
        if dx or dy:
            snap = surf.copy()
            surf.fill((0, 0, 0))
            surf.blit(snap, (dx, dy))

    def draw_cat(self, surf):
        t = self.cat_t
        x = int(W + 120 - t * 110)
        y = H - TASKBAR_H - 60
        step = math.sin(t * 10) * 4
        col = (60, 60, 66)
        pygame.draw.ellipse(surf, col, (x - 50, y - 30, 100, 50))
        pygame.draw.line(surf, col, (x + 45, y - 10), (x + 80, y - 40 + int(step)), 8)
        for lx in (-35, -15, 15, 35):
            pygame.draw.line(surf, col, (x + lx, y + 10), (x + lx + int(step if lx % 2 else -step), y + 32), 7)
        hx, hy = x - 55, y - 30
        pygame.draw.circle(surf, col, (hx, hy), 26)
        pygame.draw.polygon(surf, col, [(hx - 24, hy - 8), (hx - 18, hy - 40), (hx - 4, hy - 20)])
        pygame.draw.polygon(surf, col, [(hx + 24, hy - 8), (hx + 18, hy - 40), (hx + 4, hy - 20)])
        for ex in (-10, 10):
            pygame.draw.circle(surf, (250, 220, 60), (hx + ex, hy - 4), 6)
            pygame.draw.ellipse(surf, (10, 10, 10), (hx + ex - 2, hy - 9, 4, 10))
        pygame.draw.polygon(surf, (240, 140, 160), [(hx - 3, hy + 6), (hx + 3, hy + 6), (hx, hy + 10)])
        # speech bubble
        msg = T("cat_meow")
        bw = ui.text_w(msg, 16) + 30
        b = pygame.Rect(hx - bw // 2, hy - 100, bw, 40)
        ui.rrect(surf, (255, 255, 255), b, 12)
        ui.rrect(surf, (60, 60, 66), b, 12, 2)
        pygame.draw.polygon(surf, (255, 255, 255), [(hx - 6, b.bottom - 2), (hx + 8, b.bottom - 2), (hx, b.bottom + 12)])
        ui.text(surf, msg, b.center, 16, (30, 30, 30), True, "center")


# OWNER pack: 50 more fake viruses (shown on free.hack only after "Set To Owner")
from system import ownerpack as _ownerpack  # noqa: E402
_ownerpack.register()
