"""Phone support (only active when running as an Android APK).
- a small keyboard button (bottom-right) opens/closes the phone keyboard
- Android Back button = Escape (never quits Mericigo)
- long press (0.6 s, finger not moving) = right click
"""
import os
import sys
import time
import pygame

ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ

KB_RECT = pygame.Rect(1280 - 58, 720 - 96, 48, 40)   # above the taskbar clock
ALT_RECT = pygame.Rect(1280 - 64, 8, 56, 34)          # top-right: hold = Alt key held
DEL_RECT = pygame.Rect(1280 - 64 - 8 - 190, 8, 190, 34)  # left of Alt: delete data.dll (tap twice)
CONFIRM_TIME = 3.0
CURRENT = None        # the running Touch helper
LONG_PRESS = 0.6


class Touch:
    def __init__(self):
        global CURRENT
        CURRENT = self
        self.kb_on = False
        self.down_at = None
        self.down_pos = None
        self.fired = False
        self.alt = False              # finger is on the Alt button
        self.del_ask = 0.0            # >0: waiting for the second tap on "delete data.dll"
        self.shell = None
        self.auto_kb = None           # the text box that opened the keyboard by itself
        self.scroll_y = None          # finger y while scrolling
        self.scroll_acc = 0.0
        self.last_input = time.time()
        self._font = None
        self.comp = ""                # Samsung/Gboard "composing" word not yet committed

    def auto_open(self, box):
        """A text box got focus: show the keyboard (closes again by itself)."""
        self.auto_kb = box
        if not self.kb_on:
            self.keyboard(True)

    def keyboard(self, on):
        self.kb_on = on
        try:
            if on:
                pygame.key.start_text_input()
            else:
                pygame.key.stop_text_input()
        except Exception:
            pass

    def filter(self, events):
        """Turn phone events into what Mericigo expects."""
        out = []
        if events:
            self.last_input = time.time()
        for ev in events:
            # phone keyboards send a word as "composing" text first (TEXTEDITING) and
            # commit it later: type each letter straight away instead
            if ev.type == pygame.TEXTEDITING:
                new = ev.text or ""
                p = 0
                while p < min(len(new), len(self.comp)) and new[p] == self.comp[p]:
                    p += 1
                for _ in range(len(self.comp) - p):
                    out.append(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, mod=0, unicode="\b", scancode=0))
                if new[p:]:
                    out.append(pygame.event.Event(pygame.TEXTINPUT, text=new[p:]))
                self.comp = new
                continue
            if ev.type == pygame.TEXTINPUT and self.comp:
                if ev.text == self.comp:          # already typed letter by letter
                    self.comp = ""
                    continue
                for _ in range(len(self.comp)):
                    out.append(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, mod=0, unicode="\b", scancode=0))
                self.comp = ""
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.comp = ""
            if ev.type == pygame.KEYDOWN and ev.key == getattr(pygame, "K_AC_BACK", -1):
                out.append(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode="\x1b", scancode=0))
                continue
            if ev.type == pygame.KEYUP and ev.key == getattr(pygame, "K_AC_BACK", -1):
                continue
            if ev.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
                continue                          # SDL also sends mouse events for touches
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and DEL_RECT.collidepoint(ev.pos):
                self.swallow_up = True
                if self.del_ask > time.time():
                    self.del_ask = 0.0
                    self.delete_data()
                else:
                    self.del_ask = time.time() + CONFIRM_TIME
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and ALT_RECT.collidepoint(ev.pos):
                self.alt = True
                out.append(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LALT, mod=pygame.KMOD_LALT, unicode="", scancode=0))
                continue
            if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.alt:
                self.alt = False
                out.append(pygame.event.Event(pygame.KEYUP, key=pygame.K_LALT, mod=0, unicode="", scancode=0))
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if KB_RECT.collidepoint(ev.pos):
                    self.keyboard(not self.kb_on)
                    self.swallow_up = True
                    continue
                self.down_at, self.down_pos, self.fired = time.time(), ev.pos, False
                self.scroll_y, self.scroll_acc = ev.pos[1], 0.0
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                if getattr(self, "swallow_up", False):
                    self.swallow_up = False
                    continue
                self.down_at = None
                self.scroll_y = None
                if self.fired:            # long press already sent a right click
                    self.fired = False
                    continue
            elif ev.type == pygame.MOUSEMOTION and self.down_pos:
                if abs(ev.pos[0] - self.down_pos[0]) + abs(ev.pos[1] - self.down_pos[1]) > 14:
                    self.down_at = None   # moving: a drag, not a long press
                # finger drag up/down = mouse wheel (unless a window or icon is being dragged)
                if self.scroll_y is not None and pygame.mouse.get_pressed()[0] and not self.dragging_something():
                    self.scroll_acc += ev.pos[1] - self.scroll_y
                    self.scroll_y = ev.pos[1]
                    steps = int(self.scroll_acc / 30)
                    if steps:
                        self.scroll_acc -= steps * 30
                        out.append(ev)
                        out.append(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=steps, flipped=False, which=0))
                        continue
            out.append(ev)
        if self.down_at and not self.fired and time.time() - self.down_at >= LONG_PRESS:
            self.fired = True
            p = self.down_pos
            out.append(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=p, button=1))
            out.append(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=p, button=3))
            out.append(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=p, button=3))
        return out

    def dragging_something(self):
        d = getattr(self.shell, "desktop", None) if self.shell else None
        if d is None or self.shell.screen_obj is not d:
            return False
        return bool(d.wm.drag or d.wm.resize or getattr(d, "icon_drag", False))

    def after_events(self):
        """Close the keyboard when the text box that opened it lost focus."""
        if self.auto_kb is not None and not self.auto_kb.focus:
            self.auto_kb = None
            self.keyboard(False)

    def fps(self, busy):
        """Phone: 30 frames a second, 15 when nothing has been touched for 2 s."""
        if busy or time.time() - self.last_input < 2.0:
            return 30
        return 15

    def delete_data(self):
        """Phone: there is no file manager for the app's own folder, so this button
        deletes data.dll (only that file and its .tmp). Mericigo then starts setup."""
        from system import storage
        sh = self.shell
        if sh is not None and sh.data_status == "ok" and sh.data.get("setup_done"):
            sh.data_lost()          # deletes data.dll and goes to setup
        else:
            storage.wipe()

    def draw(self, surf):
        from lang import T
        asking = self.del_ask > time.time()
        d = pygame.Surface(DEL_RECT.size, pygame.SRCALPHA)
        pygame.draw.rect(d, (200, 40, 40, 235) if asking else (30, 30, 30, 170), d.get_rect(), border_radius=8)
        if self._font is None:
            self._font = (pygame.font.Font(None, 21), pygame.font.Font(None, 24))
        f = self._font[0]
        t = f.render(T("and_del_sure") if asking else T("and_del"), True, (240, 240, 240))
        d.blit(t, t.get_rect(center=d.get_rect().center))
        surf.blit(d, DEL_RECT.topleft)
        a = pygame.Surface(ALT_RECT.size, pygame.SRCALPHA)
        pygame.draw.rect(a, (0, 103, 192, 230) if self.alt else (30, 30, 30, 170), a.get_rect(), border_radius=8)
        f = self._font[1]
        t = f.render("Alt", True, (240, 240, 240))
        a.blit(t, t.get_rect(center=a.get_rect().center))
        surf.blit(a, ALT_RECT.topleft)
        r = KB_RECT
        s = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (30, 30, 30, 170) if not self.kb_on else (0, 103, 192, 220), s.get_rect(), border_radius=8)
        for row in range(3):
            n = 6 if row < 2 else 4
            w = 4
            x0 = (r.w - (n * (w + 2) - 2)) // 2
            for i in range(n):
                pygame.draw.rect(s, (235, 235, 235), (x0 + i * (w + 2), 9 + row * 8, w, 5), border_radius=1)
        surf.blit(s, r.topleft)
