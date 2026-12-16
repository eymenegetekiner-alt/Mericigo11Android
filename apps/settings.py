"""Settings: system, personalization, apps, accounts, time & language."""
import pygame
from apps.base import App
from lang import T
import lang
import apps as registry
from system import ui, icons, storage, wallpaper

PAGES = ["system", "display", "security", "personal", "apps", "accounts", "language"]


class SettingsApp(App):
    app_id = "settings"
    size = (900, 580)
    min_size = (720, 460)
    single_instance = True

    def __init__(self, shell, page="system", **kw):
        super().__init__(shell)
        self.page = page if page in PAGES else "system"
        self.new_name = ui.TextInput(shell.user.get("name", ""), maxlen=20)
        self.cur_pw = ui.TextInput(password=True, maxlen=32)
        self.new_pw = ui.TextInput(password=True, maxlen=32)
        self.new_pw2 = ui.TextInput(password=True, maxlen=32)
        ui.group(self.new_name, self.cur_pw, self.new_pw, self.new_pw2)
        self.msg = ("", True)
        self.confirm_reset = False
        self.scroll = 0

    def reopen(self, page=None, **kw):
        if page in PAGES:
            self.go(page)

    def go(self, page):
        self.page = page
        self.msg = ("", True)
        self.scroll = 0

    def on_event(self, ev):
        if ev.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, self.scroll - ev.y * 40)
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.confirm_reset = False

    def on_enter(self, inp):
        if inp is self.new_name:
            self.save_name()
        else:
            self.save_pw()

    def save_name(self):
        n = self.new_name.value.strip()
        if not n:
            self.msg = (T("err_name_empty"), False)
            return
        self.shell.data["user"]["name"] = n
        self.shell.save()
        self.msg = (T("set_name_saved"), True)

    def save_pw(self):
        if not self.shell.check_password(self.cur_pw.value):
            self.msg = (T("set_pw_wrong_current"), False)
            return
        if not self.new_pw.value:
            self.msg = (T("err_pw_empty"), False)
            return
        if self.new_pw.value != self.new_pw2.value:
            self.msg = (T("err_pw_mismatch"), False)
            return
        storage.set_password(self.shell.data, self.new_pw.value)
        self.shell.save()
        for i in (self.cur_pw, self.new_pw, self.new_pw2):
            i.set("")
        self.msg = (T("set_pw_saved"), True)

    def set_avatar(self, i):
        self.shell.data["user"]["avatar"] = i
        self.shell.save()

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        # sidebar
        side = pygame.Rect(0, 0, 230, h)
        pygame.draw.rect(s, C["bg"], side)
        ui.avatar(s, (36, 40), 22, self.shell.avatar_color(), self.shell.user["name"])
        ui.text(s, self.shell.user["name"], (68, 30), 14, bold=True, maxw=150)
        ui.text(s, T("local_account"), (68, 50), 11, C["sub"])
        glyphs = {"system": "settings", "display": "taskmgr", "security": "antivirus", "personal": "paint", "apps": "installer", "accounts": "browser", "language": "clock"}
        for i, p in enumerate(PAGES):
            r = pygame.Rect(10, 84 + i * 40, 210, 36)
            sel = p == self.page
            if sel:
                ui.rrect(s, C["hover"], r, 5)
                ui.rrect(s, C["accent"], (r.x, r.y + 9, 3, 18), 2)
            elif r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 5)
            icons.draw_app(s, glyphs[p], (r.x + 14, r.centery), 20, "midleft")
            ui.text(s, T("set_" + p), (r.x + 44, r.centery), 13, anchor="midleft")
            self.hits.add(r, lambda x=p: self.go(x))
        # content
        x = side.right + 30
        cw = w - x - 30
        y = 24 - self.scroll
        ui.text(s, T("set_" + self.page), (x, y), 26, bold=True)
        y += 56
        fn = getattr(self, "page_" + self.page)
        clip = s.get_clip()
        s.set_clip(pygame.Rect(side.right, 0, w - side.right, h))
        fn(s, x, y, cw)
        s.set_clip(clip)
        if self.confirm_reset:
            box = self.modal_box(s, 440, 190)
            ui.text(s, T("reset_confirm_title"), (box.x + 22, box.y + 20), 17, bold=True)
            ui.text_block(s, T("reset_confirm_body"), (box.x + 22, box.y + 54), 13, box.w - 44, C["sub"])
            self.button(s, (box.right - 250, box.bottom - 52, 130, 34), T("reset_go"), self.shell.reset_pc, "danger")
            self.button(s, (box.right - 112, box.bottom - 52, 92, 34), T("btn_cancel"), lambda: setattr(self, "confirm_reset", False))

    def card(self, s, x, y, cw, hgt):
        r = pygame.Rect(x, y, cw, hgt)
        ui.rrect(s, ui.C["panel"], r, 6)
        ui.rrect(s, ui.C["border"], r, 6, 1)
        return r

    # ---------------------------------------------------------------- pages
    def page_system(self, s, x, y, cw):
        C = ui.C
        r = self.card(s, x, y, cw, 120)
        ui.logo(s, (r.x + 50, r.centery), 52)
        ui.text(s, "MERICIGO-PC", (r.x + 100, r.y + 26), 18, bold=True)
        ui.text(s, "Mericigo 11 Home  •  " + T("set_version"), (r.x + 100, r.y + 54), 13, C["sub"])
        ui.text(s, T("set_specs"), (r.x + 100, r.y + 78), 13, C["sub"])
        y = r.bottom + 14
        for key, val in (("set_storage", T("set_storage_val", n=sum(len(v) for v in self.shell.data["fs"].values()))),
                         ("set_display", "1280 × 720  •  " + (T("mode_fullscreen") if self.shell.fullscreen else T("mode_windowed"))),
                         ("set_region", T("region_" + self.shell.data.get("region", "TR")))):
            rr = self.card(s, x, y, cw, 52)
            ui.text(s, T(key), (rr.x + 18, rr.centery), 14, anchor="midleft")
            ui.text(s, val, (rr.right - 18, rr.centery), 13, C["sub"], anchor="midright")
            y += 58
        y += 10
        ui.text(s, T("set_recovery"), (x, y), 15, bold=True)
        y += 30
        rr = self.card(s, x, y, cw, 70)
        ui.text(s, T("set_reset"), (rr.x + 18, rr.y + 16), 14)
        ui.text(s, T("set_reset_sub"), (rr.x + 18, rr.y + 40), 12, C["sub"], maxw=cw - 200)
        self.button(s, (rr.right - 150, rr.centery - 17, 134, 34), T("set_reset_btn"), lambda: setattr(self, "confirm_reset", True))

    def page_display(self, s, x, y, cw):
        C = ui.C
        mw, mh = self.shell.monitor_size()
        full = self.shell.fullscreen
        # monitor preview: the 16:9 picture inside the monitor, black bars if needed
        r = self.card(s, x, y, cw, 150)
        scr = pygame.Rect(r.x + 24, r.y + 18, 170, int(170 * mh / max(1, mw)))
        if scr.h > 106:
            scr.h = 106
            scr.w = int(106 * mw / max(1, mh))
        pygame.draw.rect(s, (20, 20, 22), scr.inflate(8, 8), border_radius=6)
        pygame.draw.rect(s, (0, 0, 0), scr)
        if full:
            k = min(scr.w / 16, scr.h / 9)
            pic = pygame.Rect(0, 0, int(16 * k), int(9 * k))
        else:
            pic = pygame.Rect(0, 0, int(scr.w * min(1, 1280 / max(1, mw))), int(scr.w * min(1, 1280 / max(1, mw)) * 9 / 16))
        pic.center = scr.center
        s.blit(wallpaper.thumb(self.shell.data.get("wallpaper", 0), pic.size), pic)
        pygame.draw.rect(s, (60, 60, 64), (scr.centerx - 18, scr.bottom + 4, 36, 8))
        tx = scr.right + 34
        rows = ((T("set_monitor"), f"{mw} × {mh}"), (T("set_resolution"), "1280 × 720 (16:9)"),
                (T("set_mode"), T("mode_fullscreen") if full else T("mode_windowed")))
        for i, (k_, v) in enumerate(rows):
            ui.text(s, k_, (tx, r.y + 30 + i * 34), 13, C["sub"])
            ui.text(s, v, (r.right - 20, r.y + 30 + i * 34), 13, bold=True, anchor="topright")
        y = r.bottom + 14
        if getattr(self.shell, "kiosk", False):
            return      # inside the virtual machine Mericigo is always fullscreen
        for title, sub, on, fn in (
                (T("set_fullscreen"), T("set_fullscreen_sub"), full, self.shell.toggle_fullscreen),
                (T("set_start_fs"), T("set_start_fs_sub"), bool(self.shell.data.get("start_fullscreen")),
                 lambda: self.shell.set_start_fullscreen(not self.shell.data.get("start_fullscreen")))):
            rr = self.card(s, x, y, cw, 64)
            ui.text(s, title, (rr.x + 18, rr.y + 14), 14)
            ui.text(s, sub, (rr.x + 18, rr.y + 38), 12, C["sub"], maxw=cw - 200)
            sw = pygame.Rect(rr.right - 64, rr.centery - 11, 46, 22)
            ui.toggle(s, self.hits, sw, on, fn, self.mouse,
                      T("sw_on"), T("sw_off"))
            self.hits.add(rr, fn)
            y += 72
        ui.text_block(s, T("set_fs_keys"), (x, y + 4), 12, cw, C["sub"])

    def page_security(self, s, x, y, cw):
        C = ui.C
        av = self.shell.av
        from apps.antivirus import shield
        r = self.card(s, x, y, cw, 90)
        shield(s, (r.x + 46, r.centery), 52, av.on)
        ui.text(s, T("av_protected") if av.on else T("av_unprotected"), (r.x + 90, r.y + 24), 16, bold=True)
        ui.text(s, T("av_name"), (r.x + 90, r.y + 52), 12, C["sub"])
        self.button(s, (r.right - 176, r.centery - 17, 160, 34), T("av_open"), lambda: self.shell.open_app("antivirus"), size=13)
        y = r.bottom + 14
        for title, sub, on, fn in (
                (T("av_realtime"), T("av_realtime_sub"), av.on, lambda: av.set_on(not av.on)),
                (T("av_smartscreen"), T("av_smartscreen_sub"), av.smartscreen, lambda: av.set_smartscreen(not av.smartscreen))):
            rr = self.card(s, x, y, cw, 64)
            ui.text(s, title, (rr.x + 18, rr.y + 14), 14)
            ui.text(s, sub, (rr.x + 18, rr.y + 38), 12, C["sub"], maxw=cw - 200)
            ui.toggle(s, self.hits, (rr.right - 64, rr.centery - 11, 46, 22), on, fn, self.mouse, T("sw_on"), T("sw_off"))
            self.hits.add(rr, fn)
            y += 72

    def page_personal(self, s, x, y, cw):
        C = ui.C
        ui.text(s, T("set_wallpaper"), (x, y), 15, bold=True)
        y += 32
        cur = self.shell.data.get("wallpaper", 0)
        tw, th = 150, 84
        for i in range(wallpaper.COUNT):
            px = x + i * (tw + 12)
            r = pygame.Rect(px, y, tw, th)
            s.blit(wallpaper.thumb(i, (tw, th)), r)
            if i == cur:
                pygame.draw.rect(s, C["accent"], r.inflate(6, 6), 3, border_radius=6)
            elif r.collidepoint(self.mouse):
                pygame.draw.rect(s, C["sub"], r.inflate(4, 4), 2, border_radius=6)
            self.hits.add(r, lambda k=i: self.shell.set_wallpaper(k))
        y += th + 30
        ui.text(s, T("set_theme"), (x, y), 15, bold=True)
        y += 32
        theme = self.shell.data.get("theme", "light")
        for i, (name, label) in enumerate((("light", T("theme_light")), ("dark", T("theme_dark")))):
            r = pygame.Rect(x + i * 200, y, 186, 120)
            preview = (243, 243, 243) if name == "light" else (32, 32, 32)
            win = (255, 255, 255) if name == "light" else (45, 45, 45)
            ui.rrect(s, preview, r, 8)
            ui.rrect(s, win, (r.x + 20, r.y + 16, r.w - 40, 60), 6)
            ui.rrect(s, (0, 103, 192) if name == "light" else (76, 194, 255), (r.x + 30, r.y + 56, 50, 10), 3)
            pygame.draw.rect(s, C["accent"] if theme == name else C["border"], r, 3 if theme == name else 1, border_radius=8)
            ui.text(s, label, (r.centerx, r.bottom - 22), 13, (20, 20, 20) if name == "light" else (240, 240, 240), anchor="center")
            self.hits.add(r, lambda n=name: self.shell.set_theme(n))
        # accessibility: reduce flashing (used by the fake viruses)
        y += 140
        on = bool(self.shell.data.get("reduce_flashing"))
        rr = self.card(s, x, y, cw, 64)
        ui.text(s, T("set_reduce_flash"), (rr.x + 18, rr.y + 14), 14)
        ui.text(s, T("set_reduce_flash_sub"), (rr.x + 18, rr.y + 38), 12, C["sub"], maxw=cw - 200)
        sw = pygame.Rect(rr.right - 64, rr.centery - 11, 46, 22)
        ui.toggle(s, self.hits, sw, on, self.toggle_flash, self.mouse, T("sw_on"), T("sw_off"))
        self.hits.add(rr, self.toggle_flash)

    def toggle_flash(self):
        self.shell.data["reduce_flashing"] = not self.shell.data.get("reduce_flashing")
        self.shell.save()

    def page_apps(self, s, x, y, cw):
        C = ui.C
        ui.text(s, T("set_apps_sub"), (x, y - 14), 13, C["sub"])
        y += 16
        for aid in self.shell.installed_apps():
            r = self.card(s, x, y, cw, 54)
            icons.draw_app(s, aid, (r.x + 14, r.centery), 30, "midleft")
            ui.text(s, T("app_" + aid), (r.x + 56, r.y + 10), 14)
            pre = aid in registry.PREINSTALLED
            ui.text(s, T("set_app_system") if pre else T("set_app_downloaded"), (r.x + 56, r.y + 30), 11, C["sub"])
            self.button(s, (r.right - 220, r.centery - 15, 90, 30), T("exp_open"), lambda a=aid: self.shell.open_app(a), size=12)
            if not pre:
                self.button(s, (r.right - 122, r.centery - 15, 108, 30), T("set_uninstall"), lambda a=aid: self.shell.uninstall(a), size=12)
            y += 60
        if len(self.shell.installed_apps()) == len(registry.PREINSTALLED):
            ui.text_block(s, T("set_apps_tip"), (x, y + 10), 13, cw, C["sub"])

    def page_accounts(self, s, x, y, cw):
        C = ui.C
        r = self.card(s, x, y, cw, 110)
        ui.avatar(s, (r.x + 55, r.centery), 38, self.shell.avatar_color(), self.shell.user["name"])
        ui.text(s, self.shell.user["name"], (r.x + 110, r.y + 24), 18, bold=True)
        ui.text(s, T("local_account"), (r.x + 110, r.y + 52), 12, C["sub"])
        for i, col in enumerate(ui.AVATAR_COLORS):
            c = (r.x + 120 + i * 30, r.y + 84)
            if i == self.shell.user.get("avatar", 0):
                pygame.draw.circle(s, C["accent"], c, 13, 2)
            pygame.draw.circle(s, col, c, 9)
            self.hits.add((c[0] - 12, c[1] - 12, 24, 24), lambda k=i: self.set_avatar(k))
        y = r.bottom + 20
        ui.text(s, T("set_change_name"), (x, y), 15, bold=True)
        y += 30
        self.field(s, self.new_name, (x, y, 300, 34), size=14)
        self.button(s, (x + 312, y, 120, 34), T("btn_save"), self.save_name, "accent")
        y += 56
        ui.text(s, T("set_change_pw"), (x, y), 15, bold=True)
        y += 30
        self.cur_pw.placeholder = T("ph_current_pw")
        self.new_pw.placeholder = T("ph_new_pw")
        self.new_pw2.placeholder = T("ph_password2")
        self.field(s, self.cur_pw, (x, y, 300, 34), size=14)
        y += 42
        self.field(s, self.new_pw, (x, y, 300, 34), size=14)
        y += 42
        self.field(s, self.new_pw2, (x, y, 300, 34), size=14)
        self.button(s, (x + 312, y, 120, 34), T("btn_save"), self.save_pw, "accent")
        y += 48
        if self.msg[0]:
            ui.text(s, self.msg[0], (x, y), 13, (16, 140, 60) if self.msg[1] else C["danger"])

    def page_language(self, s, x, y, cw):
        C = ui.C
        ui.text(s, T("set_display_lang"), (x, y), 15, bold=True)
        ui.text(s, T("set_lang_sub"), (x, y + 24), 12, C["sub"])
        y += 56
        for code, label, sub in (("tr", "Türkçe", "Türkiye"), ("en", "English", "United States")):
            r = self.card(s, x, y, cw, 56)
            sel = lang.current() == code
            if sel:
                pygame.draw.rect(s, C["accent"], r, 2, border_radius=6)
            elif r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r.inflate(-2, -2), 6)
            ui.text(s, label, (r.x + 18, r.y + 10), 15, bold=True)
            ui.text(s, sub, (r.x + 18, r.y + 32), 12, C["sub"])
            if sel:
                icons.draw_glyph_line(s, "check", (r.right - 40, r.centery - 10, 20, 20), C["accent"])
            self.hits.add(r, lambda c=code: self.shell.set_language(c))
            y += 64
        y += 16
        ui.text(s, T("set_time"), (x, y), 15, bold=True)
        y += 30
        import time as _t
        now = _t.localtime()
        r = self.card(s, x, y, cw, 56)
        ui.text(s, lang.fmt_date_long(now), (r.x + 18, r.centery), 14, anchor="midleft")
        ui.text(s, lang.fmt_time(now, seconds=True), (r.right - 18, r.centery), 14, C["sub"], anchor="midright")
