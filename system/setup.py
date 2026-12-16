"""First-time setup (out-of-box experience), Windows 11 style."""
import math
import time
import pygame
import lang
from lang import T
from system import ui, wallpaper, icons
from system.ui import W, H

REGIONS = ["TR", "US", "GB", "DE", "FR", "AZ", "NL", "JP"]
CARD = pygame.Rect(0, 0, 1040, 600)
CARD.center = (W // 2, H // 2)


class SetupScreen:
    def __init__(self, shell):
        self.shell = shell
        self.step = 0
        self.hits = ui.Hits()
        self.mouse = (0, 0)
        self.lang = lang.current()
        self.region = "TR"
        self.name = ui.TextInput(maxlen=20)
        self.pw1 = ui.TextInput(password=True, maxlen=32)
        self.pw2 = ui.TextInput(password=True, maxlen=32)
        ui.group(self.name, self.pw1, self.pw2)
        self.avatar = 0
        self.error = ""
        self.t_step = 0.0
        self.load_t = 0.0
        self.pick = None          # OWNER badge selection (set of badge ids) or None
        ui.set_theme("light")

    # ------------------------------------------------------------ flow
    def inputs(self):
        return {2: [self.name], 3: [self.pw1, self.pw2]}.get(self.step, [])

    def go(self, step):
        self.step = step
        self.error = ""
        self.t_step = 0.0
        for i in (self.name, self.pw1, self.pw2):
            i.focus = False
        if step == 2:
            self.name.focus_me()
        elif step == 3:
            self.pw1.focus_me()

    def next(self):
        if self.step == 2:
            n = self.name.value.strip()
            if not n:
                self.error = T("err_name_empty")
                return
            self.name.set(n)
        if self.step == 3:
            if not self.pw1.value:
                self.error = T("err_pw_empty")
                return
            if self.pw1.value != self.pw2.value:
                self.error = T("err_pw_mismatch")
                self.pw2.set("")
                self.pw2.focus_me()
                return
        if self.step == 4:
            from system import badges
            if badges.has(badges.HIDDEN) and self.pick is None:
                # OWNER: choose which achievements this PC starts with
                self.pick = set(badges.unlocked())
                self.pick_scroll = 0
                return
            self.go(5)
            self.load_t = 0.0
            return
        self.go(self.step + 1)

    def back(self):
        if self.step > 0:
            self.go(self.step - 1)

    def choose_lang(self, code):
        self.lang = code
        lang.set_lang(code)

    # ------------------------------------------------------------ events
    def handle(self, ev):
        if self.step == 5:
            return
        if self.pick is not None and self.step == 4:
            if ev.type == pygame.MOUSEMOTION:
                self.mouse = ev.pos
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                self.hits.click(ev.pos)
            elif ev.type == pygame.MOUSEWHEEL:
                self.pick_scroll = max(0, self.pick_scroll - ev.y * 60)
            elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.finish_pick()
            return
        if ev.type == pygame.MOUSEMOTION:
            self.mouse = ev.pos
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i in self.inputs():
                i.focus = False
            self.hits.click(ev.pos)
        elif ev.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
            for i in self.inputs():
                if i.focus:
                    r = i.handle(ev)
                    if r == "enter":
                        if i is self.pw1:
                            self.pw2.focus_me()
                        else:
                            self.next()
                    elif r == "tab":
                        lst = self.inputs()
                        lst[(lst.index(i) + 1) % len(lst)].focus_me()
                    if r == "changed":
                        self.error = ""
                    if r is not None:
                        return
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.next()
                elif ev.key in (pygame.K_UP, pygame.K_DOWN):
                    d = -1 if ev.key == pygame.K_UP else 1
                    if self.step == 0:
                        self.choose_lang("en" if self.lang == "tr" else "tr")
                    elif self.step == 1:
                        i = (REGIONS.index(self.region) + d) % len(REGIONS)
                        self.region = REGIONS[i]

    def update(self, dt):
        self.t_step += dt
        if self.step == 5:
            self.load_t += dt
            if self.load_t > 6.5:
                self.shell.finish_setup({
                    "lang": self.lang, "region": self.region, "name": self.name.value.strip(),
                    "pw": self.pw1.value, "avatar": self.avatar,
                })

    # ------------------------------------------------------------ drawing
    def finish_pick(self):
        from system import badges
        badges.apply_selection(self.pick)
        self.go(5)
        self.load_t = 0.0

    def toggle_pick(self, b):
        if b in self.pick:
            self.pick.discard(b)
        else:
            self.pick.add(b)

    def draw_pick(self, surf):
        from system import badges
        surf.blit(wallpaper.blurred(0, dim=110), (0, 0))
        ui.shadow(surf, CARD, 12, 24, 120)
        ui.rrect(surf, (255, 255, 255), CARD, 12)
        x, y = CARD.x + 40, CARD.y + 30
        ui.text(surf, T("setup_badges_title"), (x, y), 26, (26, 26, 26), True)
        ui.text(surf, T("setup_badges_sub", n=len(self.pick)), (x, y + 38), 14, (96, 96, 96))
        allb = badges.visible()
        area = pygame.Rect(CARD.x + 30, CARD.y + 100, CARD.w - 60, CARD.h - 190)
        cols = 2
        rowh = 34
        cw = area.w // cols
        content = ((len(allb) + cols - 1) // cols) * rowh
        self.pick_scroll = max(0, min(self.pick_scroll, max(0, content - area.h)))
        clip = surf.get_clip()
        surf.set_clip(area)
        for i, b in enumerate(allb):
            r = pygame.Rect(area.x + (i % cols) * cw, area.y + (i // cols) * rowh - self.pick_scroll, cw - 8, rowh - 4)
            if not r.colliderect(area):
                continue
            on = b in self.pick
            hov = r.collidepoint(self.mouse)
            ui.rrect(surf, (232, 242, 252) if on else ((244, 244, 244) if hov else (250, 250, 250)), r, 6)
            cb = pygame.Rect(r.x + 8, r.centery - 9, 18, 18)
            ui.rrect(surf, (0, 103, 192) if on else (255, 255, 255), cb, 4)
            ui.rrect(surf, (0, 103, 192) if on else (160, 160, 160), cb, 4, 1)
            if on:
                icons.draw_glyph_line(surf, "check", cb, (255, 255, 255))
            col = badges.RARITY_COLOR.get(badges.rarity(b), (120, 120, 120))
            pygame.draw.circle(surf, col, (r.x + 40, r.centery), 6)
            ui.text(surf, badges.title(b), (r.x + 54, r.centery), 13, (26, 26, 26), anchor="midleft", maxw=r.w - 64)
            self.hits.add(r.clip(area), lambda bb=b: self.toggle_pick(bb))
        surf.set_clip(clip)
        ui.scrollbar(surf, (area.right + 6, area.y, 5, area.h), self.pick_scroll, content, area.h)
        by = CARD.bottom - 70
        self.setup_button(surf, pygame.Rect(CARD.x + 40, by, 150, 40), T("setup_badges_all"), lambda: self.pick.update(allb), False)
        self.setup_button(surf, pygame.Rect(CARD.x + 200, by, 150, 40), T("setup_badges_none"), self.pick.clear, False)
        self.setup_button(surf, pygame.Rect(CARD.right - 50 - 150, by, 150, 40), T("btn_next"), self.finish_pick, True)

    def draw(self, surf):
        self.hits.clear()
        if self.step == 5:
            self.draw_loading(surf)
            return
        if self.pick is not None and self.step == 4:
            self.draw_pick(surf)
            return
        surf.blit(wallpaper.blurred(0, dim=110), (0, 0))
        ui.shadow(surf, CARD, 12, 24, 120)
        ui.rrect(surf, (255, 255, 255), CARD, 12)
        # left illustration panel
        left = pygame.Rect(CARD.x, CARD.y, 420, CARD.h)
        ill = pygame.Surface(left.size, pygame.SRCALPHA)
        for y in range(left.h):
            k = y / left.h
            pygame.draw.line(ill, ui.mix((225, 238, 252), (196, 222, 250), k), (0, y), (left.w, y))
        self.draw_illustration(ill)
        mask = ui.round_mask(left.size, 12)
        ill.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        pygame.draw.rect(ill, (255, 255, 255), (left.w - 12, 0, 12, left.h))
        surf.blit(ill, left.topleft)
        # right content
        x = CARD.x + 470
        y = CARD.y + 70
        cw = CARD.right - x - 50
        dark = (26, 26, 26)
        sub = (96, 96, 96)
        title = [T("setup_lang_title"), T("setup_region_title"), T("setup_name_title"),
                 T("setup_pw_title"), T("setup_avatar_title")][self.step]
        subtitle = [T("setup_lang_sub"), T("setup_region_sub"), T("setup_name_sub"),
                    T("setup_pw_sub"), T("setup_avatar_sub")][self.step]
        y = ui.text_block(surf, title, (x, y), 28, cw, dark, True, 36) + 6
        y = ui.text_block(surf, subtitle, (x, y), 15, cw, sub) + 22

        old = dict(ui.C)
        ui.set_theme("light")
        if self.step == 0:
            for code, label, sl in (("tr", "Türkçe", "Türkiye"), ("en", "English", "English (United States)")):
                r = pygame.Rect(x, y, cw, 58)
                self.list_row(surf, r, label, sl, self.lang == code, lambda c=code: self.choose_lang(c))
                y += 66
        elif self.step == 1:
            for code in REGIONS:
                r = pygame.Rect(x, y, cw, 38)
                self.list_row(surf, r, T("region_" + code), None, self.region == code, lambda c=code: setattr(self, "region", c), small=True)
                y += 41
        elif self.step == 2:
            self.name.placeholder = T("ph_username")
            self.name.draw(surf, (x, y, cw, 44), self.hits, self.mouse, 17)
            y += 56
        elif self.step == 3:
            self.pw1.placeholder = T("ph_password")
            self.pw2.placeholder = T("ph_password2")
            self.pw1.draw(surf, (x, y, cw, 44), self.hits, self.mouse, 17)
            y += 56
            self.pw2.draw(surf, (x, y, cw, 44), self.hits, self.mouse, 17)
            y += 56
            if self.pw2.value:
                ok = self.pw1.value == self.pw2.value
                ui.text(surf, T("pw_match") if ok else T("pw_nomatch"), (x, y), 13, (16, 124, 16) if ok else (196, 43, 28))
                y += 24
        elif self.step == 4:
            ui.avatar(surf, (x + 70, y + 70), 64, ui.AVATAR_COLORS[self.avatar], self.name.value)
            ui.text(surf, self.name.value, (x + 160, y + 50), 22, dark, True)
            ui.text(surf, T("avatar_hint"), (x + 160, y + 82), 14, sub)
            y += 160
            for i, col in enumerate(ui.AVATAR_COLORS):
                c = (x + 26 + i * 60, y + 26)
                if i == self.avatar:
                    pygame.draw.circle(surf, (0, 103, 192), c, 27, 3)
                pygame.draw.circle(surf, col, c, 21)
                self.hits.add((c[0] - 24, c[1] - 24, 48, 48), lambda k=i: setattr(self, "avatar", k))
            y += 60
        ui.C.clear()
        ui.C.update(old)

        if self.error:
            ui.text(surf, self.error, (x, y + 4), 14, (196, 43, 28))
        # buttons
        by = CARD.bottom - 70
        nx = pygame.Rect(CARD.right - 50 - 150, by, 150, 40)
        label = T("btn_next")
        self.setup_button(surf, nx, label, self.next, True)
        if self.step > 0:
            bk = pygame.Rect(nx.x - 160, by, 150, 40)
            self.setup_button(surf, bk, T("btn_back"), self.back, False)
        # step dots
        for i in range(5):
            col = (0, 103, 192) if i == self.step else (200, 205, 215)
            pygame.draw.circle(surf, col, (x + i * 18 + 5, by + 20), 5 if i == self.step else 4)

    def setup_button(self, surf, r, label, action, primary):
        hov = r.collidepoint(self.mouse)
        if primary:
            ui.rrect(surf, (25, 117, 197) if hov else (0, 103, 192), r, 5)
            ui.text(surf, label, r.center, 15, (255, 255, 255), anchor="center")
        else:
            ui.rrect(surf, (235, 235, 235) if hov else (250, 250, 250), r, 5)
            ui.rrect(surf, (205, 205, 205), r, 5, 1)
            ui.text(surf, label, r.center, 15, (26, 26, 26), anchor="center")
        self.hits.add(r, action)

    def list_row(self, surf, r, label, sub, selected, action, small=False):
        hov = r.collidepoint(self.mouse)
        bg = (230, 241, 251) if selected else ((244, 244, 244) if hov else (255, 255, 255))
        ui.rrect(surf, bg, r, 6)
        ui.rrect(surf, (0, 103, 192) if selected else (220, 220, 220), r, 6, 2 if selected else 1)
        if sub:
            ui.text(surf, label, (r.x + 18, r.y + 10), 17, (26, 26, 26), True)
            ui.text(surf, sub, (r.x + 18, r.y + 34), 12, (110, 110, 110))
        else:
            ui.text(surf, label, (r.x + 16, r.centery), 15, (26, 26, 26), anchor="midleft")
        if selected:
            icons.draw_glyph_line(surf, "check", (r.right - 40, r.centery - 10, 20, 20), (0, 103, 192))
        self.hits.add(r, action)

    def draw_illustration(self, s):
        w, h = s.get_size()
        cx, cy = w // 2, h // 2 - 10
        t = time.time()
        bob = math.sin(t * 1.6) * 6
        cy += int(bob)
        blue = (0, 103, 192)
        light = (120, 180, 240)
        pygame.draw.circle(s, (255, 255, 255), (cx, cy), 120)
        pygame.draw.circle(s, (210, 230, 250), (cx, cy), 120, 3)
        if self.step == 0:
            r = 70
            pygame.draw.circle(s, blue, (cx, cy), r, 6)
            pygame.draw.ellipse(s, blue, (cx - r // 2, cy - r, r, r * 2), 5)
            pygame.draw.line(s, blue, (cx - r, cy), (cx + r, cy), 5)
            pygame.draw.line(s, blue, (cx - r + 12, cy - 35), (cx + r - 12, cy - 35), 4)
            pygame.draw.line(s, blue, (cx - r + 12, cy + 35), (cx + r - 12, cy + 35), 4)
            ui.text(s, "Aa", (cx + 70, cy + 70), 30, (255, 255, 255), True, "center")
        elif self.step == 1:
            pygame.draw.circle(s, blue, (cx, cy - 20), 46)
            pygame.draw.polygon(s, blue, [(cx - 40, cy), (cx + 40, cy), (cx, cy + 70)])
            pygame.draw.circle(s, (255, 255, 255), (cx, cy - 20), 18)
            pygame.draw.ellipse(s, light, (cx - 60, cy + 62, 120, 22), 4)
        elif self.step in (2, 4):
            col = ui.AVATAR_COLORS[self.avatar] if self.step == 4 else blue
            pygame.draw.circle(s, col, (cx, cy - 30), 38)
            clip = s.get_clip()
            s.set_clip(pygame.Rect(0, 0, w, cy + 72))
            pygame.draw.ellipse(s, col, (cx - 70, cy + 20, 140, 100))
            s.set_clip(clip)
        elif self.step == 3:
            pygame.draw.rect(s, blue, (cx - 55, cy - 10, 110, 80), border_radius=12)
            pygame.draw.arc(s, blue, (cx - 38, cy - 70, 76, 110), 0, math.pi, 10)
            pygame.draw.circle(s, (255, 255, 255), (cx, cy + 25), 12)
            pygame.draw.rect(s, (255, 255, 255), (cx - 4, cy + 25, 8, 25))
        ui.logo(s, (40, 40), 34)
        ui.text(s, "Mericigo 11", (66, 40), 16, (40, 60, 90), True, "midleft")

    def draw_loading(self, surf):
        t = self.load_t
        k = (math.sin(t * 0.8) + 1) / 2
        surf.fill(ui.mix((0, 50, 120), (60, 20, 110), k))
        msgs = [T("load_1"), T("load_2"), T("load_3")]
        idx = min(len(msgs) - 1, int(t / 2.2))
        local = t - idx * 2.2
        alpha = 255
        if local < 0.4:
            alpha = int(255 * local / 0.4)
        elif local > 1.9 and idx < len(msgs) - 1:
            alpha = int(255 * max(0, (2.2 - local) / 0.3))
        img = ui.font(34).render(msgs[idx], True, (255, 255, 255))
        img.set_alpha(alpha)
        surf.blit(img, img.get_rect(center=(W // 2, H // 2 - 20)))
        ui.text(surf, T("load_dont_turn_off"), (W // 2, H - 90), 16, (210, 220, 240), anchor="center")
        ui.spinner(surf, (W // 2, H // 2 + 70), 18, (255, 255, 255))
