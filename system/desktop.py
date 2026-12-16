"""Desktop: wallpaper, icons, taskbar, Start menu, notifications, downloads panel."""
import math
import time
import pygame
import lang
from lang import T
from system import ui, icons, storage, wallpaper
from system.ui import W, H, TASKBAR_H
from system.wm import WindowManager
import apps

GRID_X, GRID_Y = 92, 100
PINNED = ["explorer", "browser", "settings"]


class Desktop:
    def __init__(self, shell):
        self.shell = shell
        self.wm = WindowManager(shell)
        self.hits = ui.Hits()          # overlay hits (taskbar, menus)
        self.icon_hits = []            # (rect, key)
        self.mouse = (0, 0)
        self.start_open = False
        self.start_anim = 0.0
        self.power_open = False
        self.notif_open = False
        self.ctx = None                # (x, y, items)
        self.search = ui.TextInput(maxlen=30)
        self.selected = None
        self.icon_press = None         # (key, start_pos, offset)
        self.icon_drag = False
        self.last_click = (0.0, None)
        self.toasts = []
        self.win_down = False
        self.win_combo = False
        self.rename = None

    # ------------------------------------------------------------ helpers
    def close_menus(self):
        self.start_open = False
        self.power_open = False
        self.notif_open = False
        self.ctx = None
        self.search.focus = False

    def toast(self, title, body, icon, action=None):
        self.toasts.append({"title": title, "body": body, "icon": icon, "t": 0.0, "action": action})
        self.toasts = self.toasts[-4:]

    def desktop_items(self):
        items = []
        for a in self.shell.installed_apps():
            items.append(("app:" + a, T("app_" + a), a, None))
        for f in storage.files(self.shell.data, "Desktop"):
            items.append(("file:" + f["name"], f["name"], None, f))
        from system.viruses import exe_name
        for vid in self.shell.data.get("virus_installed", []):
            items.append(("virus:" + vid, exe_name(vid), "v:" + vid, None))
        return items

    def icon_positions(self):
        pos = self.shell.data.setdefault("icon_pos", {})
        items = self.desktop_items()
        used = {tuple(v) for k, v in pos.items() if k in {i[0] for i in items}}
        rows = (H - TASKBAR_H - 10) // GRID_Y
        out = []
        for key, label, app_id, f in items:
            if key not in pos:
                slot = 0
                while True:
                    cell = [8 + (slot // rows) * GRID_X, 8 + (slot % rows) * GRID_Y]
                    if tuple(cell) not in used:
                        break
                    slot += 1
                pos[key] = cell
                used.add(tuple(cell))
            out.append((key, label, app_id, f, pygame.Rect(pos[key][0], pos[key][1], GRID_X - 6, GRID_Y - 6)))
        return out

    def open_item(self, key):
        for k, label, app_id, f, r in self.icon_positions():
            if k == key:
                if app_id and app_id.startswith("v:"):
                    self.shell.run_virus(app_id[2:])
                elif app_id:
                    self.shell.open_app(app_id)
                elif f:
                    self.shell.open_file("Desktop", f)

    def snap(self, key, x, y):
        rows = (H - TASKBAR_H - 10) // GRID_Y
        cols = W // GRID_X
        col = max(0, min(cols - 1, round((x - 8) / GRID_X)))
        row = max(0, min(rows - 1, round((y - 8) / GRID_Y)))
        pos = self.shell.data["icon_pos"]
        target = [8 + col * GRID_X, 8 + row * GRID_Y]
        valid = {i[0] for i in self.desktop_items()}
        for k, v in pos.items():
            if k != key and k in valid and list(v) == target:
                pos[k] = list(pos[key])   # swap
        pos[key] = target
        self.shell.save()

    # ------------------------------------------------------------ taskbar layout
    def taskbar_items(self):
        items = ["start"] + list(PINNED)
        for w in self.wm.windows:
            aid = w.app.app_id
            if aid not in items:
                items.append(aid)
        return items

    def taskbar_rects(self):
        items = self.taskbar_items()
        bw = 44
        total = len(items) * (bw + 4)
        x = W // 2 - total // 2
        out = []
        for it in items:
            out.append((it, pygame.Rect(x, H - TASKBAR_H + 4, bw, 40)))
            x += bw + 4
        return out

    def taskbar_click(self, app_id):
        if app_id == "start":
            self.start_open = not self.start_open
            self.power_open = False
            self.notif_open = False
            self.search.set("")
            if self.start_open:
                from system import android
                if android.ANDROID:
                    # phone: no keyboard yet; it opens when the search box is tapped
                    self.search.focus = True
                else:
                    self.search.focus_me()
            return
        self.close_menus()
        wins = self.wm.find_app(app_id)
        if not wins:
            self.shell.open_app(app_id)
            return
        top = self.wm.focused()
        if top and top.app.app_id == app_id:
            others = [w for w in wins if w is not top]
            if others:
                self.wm.focus(others[0])
            else:
                self.wm.minimize(top)
        else:
            # most recently used window of this app
            for w in reversed(self.wm.windows):
                if w.app.app_id == app_id:
                    self.wm.focus(w)
                    break

    # ------------------------------------------------------------ events
    def handle(self, ev):
        t = ev.type
        if t == pygame.MOUSEMOTION:
            self.mouse = ev.pos
        # Windows key + L, Ctrl+L lock; Win alone toggles Start
        if t == pygame.KEYDOWN:
            mods = getattr(ev, "mod", 0) or pygame.key.get_mods()
            if ev.key in (pygame.K_LGUI, pygame.K_RGUI):
                self.win_down = True
                self.win_combo = False
                return
            if ev.key == pygame.K_l and (mods & pygame.KMOD_GUI or self.win_down or mods & pygame.KMOD_CTRL):
                self.win_combo = True
                self.shell.lock()
                return
            if self.win_down:
                self.win_combo = True
                if ev.key == pygame.K_d:
                    self.wm.show_desktop()
                    return
                if ev.key == pygame.K_e:
                    self.shell.open_app("explorer")
                    return
                if ev.key == pygame.K_i:
                    self.shell.open_app("settings")
                    return
            if ev.key == pygame.K_F4 and mods & pygame.KMOD_ALT:
                w = self.wm.focused()
                if w:
                    self.wm.close(w)
                return
        if t == pygame.KEYUP and ev.key in (pygame.K_LGUI, pygame.K_RGUI):
            if self.win_down and not self.win_combo:
                self.taskbar_click("start")
            self.win_down = False
            return

        # ---- Start menu typing
        if self.start_open and t in (pygame.KEYDOWN, pygame.TEXTINPUT):
            if t == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                self.close_menus()
                return
            self.search.focus = True
            r = self.search.handle(ev)
            if r == "enter":
                res = self.start_results()
                if res:
                    self.shell.open_app(res[0])
                    self.close_menus()
            return

        if t == pygame.MOUSEBUTTONDOWN:
            if ev.button in (4, 5):
                self.wm.handle(ev)
                return
            if self.rename is not None and ev.button == 1:
                if not self.hits.click(ev.pos):
                    self.rename = None
                return
            # overlay hits first (menus, taskbar, panels)
            if ev.button == 1 and self.hits.click(ev.pos):
                return
            in_overlay = self.hits.over(ev.pos) or ev.pos[1] >= H - TASKBAR_H
            if in_overlay:
                return
            if self.start_open or self.notif_open or self.ctx or self.power_open:
                self.close_menus()
                return
            if self.wm.handle(ev):
                return
            self.desktop_mouse_down(ev)
            return
        if t == pygame.MOUSEBUTTONUP:
            if self.icon_press:
                self.desktop_mouse_up(ev)
                return
        if t == pygame.MOUSEMOTION and self.icon_press:
            key, start, off = self.icon_press
            if abs(ev.pos[0] - start[0]) + abs(ev.pos[1] - start[1]) > 5:
                self.icon_drag = True
            return
        self.wm.handle(ev)

    def desktop_mouse_down(self, ev):
        hit = None
        for key, label, app_id, f, r in self.icon_positions():
            if r.collidepoint(ev.pos):
                hit = (key, r)
        if ev.button == 3:
            self.selected = hit[0] if hit else None
            self.open_context(ev.pos, hit[0] if hit else None)
            return
        if not hit:
            self.selected = None
            return
        key, r = hit
        now = time.time()
        if self.last_click[1] == key and now - self.last_click[0] < 0.45:
            self.last_click = (0.0, None)
            self.open_item(key)
            return
        self.last_click = (now, key)
        self.selected = key
        self.icon_press = (key, ev.pos, (ev.pos[0] - r.x, ev.pos[1] - r.y))
        self.icon_drag = False

    def desktop_mouse_up(self, ev):
        key, start, off = self.icon_press
        if self.icon_drag:
            self.snap(key, ev.pos[0] - off[0], ev.pos[1] - off[1])
        self.icon_press = None
        self.icon_drag = False

    def open_context(self, pos, key):
        items = []
        if key and key.startswith("file:"):
            name = key[5:]
            f = storage.find(self.shell.data, "Desktop", name)
            items = [(T("ctx_open"), lambda: self.open_item(key)),
                     (T("ctx_delete"), lambda: self.delete_desktop_file(name))]
        elif key and key.startswith("virus:"):
            vid = key[6:]
            items = [(T("ctx_open"), lambda: self.open_item(key)),
                     (T("ctx_delete"), lambda: self.shell.av.delete(vid))]
        elif key:
            items = [(T("ctx_open"), lambda: self.open_item(key))]
            aid = key[4:]
            if aid not in apps.PREINSTALLED:
                items.append((T("ctx_uninstall"), lambda: self.shell.uninstall(aid)))
        else:
            items = [(T("ctx_new_txt"), self.new_text_file),
                     (T("ctx_refresh"), lambda: None),
                     (T("ctx_personalize"), lambda: self.shell.open_app("settings", page="personal")),
                     (T("ctx_settings"), lambda: self.shell.open_app("settings"))]
        self.ctx = (pos[0], pos[1], items)

    def delete_desktop_file(self, name):
        storage.delete_file(self.shell.data, "Desktop", name)
        self.shell.data["icon_pos"].pop("file:" + name, None)
        self.shell.save()

    def new_text_file(self):
        d = self.shell.data
        name = storage.unique_name(d, "Desktop", T("new_txt_name"))
        storage.add_file(d, "Desktop", {"name": name, "type": "txt", "content": ""})
        self.shell.save()
        self.selected = "file:" + name

    # ------------------------------------------------------------ update
    def update(self, dt, background=False):
        self.wm.update(dt)
        target = 1.0 if self.start_open else 0.0
        self.start_anim += (target - self.start_anim) * min(1, dt * 14)
        for tst in self.toasts:
            tst["t"] += dt
        self.toasts = [t for t in self.toasts if t["t"] < 5.0]

    # ------------------------------------------------------------ draw
    def draw(self, surf):
        self.hits.clear()
        surf.blit(self.shell.wallpaper(), (0, 0))
        self.draw_icons(surf)
        self.wm.draw(surf)
        self.draw_downloads(surf)
        self.draw_toasts(surf)
        if self.start_anim > 0.02:
            self.draw_start(surf)
        if self.notif_open:
            self.draw_notif(surf)
        self.draw_taskbar(surf)
        if self.ctx:
            self.draw_ctx(surf)

    def draw_icons(self, surf):
        dragging = self.icon_press and self.icon_drag
        for key, label, app_id, f, r in self.icon_positions():
            if dragging and key == self.icon_press[0]:
                continue
            self.draw_icon(surf, key, label, app_id, f, r)
        if dragging:
            key = self.icon_press[0]
            off = self.icon_press[2]
            for k, label, app_id, f, r in self.icon_positions():
                if k == key:
                    rr = r.copy()
                    rr.topleft = (self.mouse[0] - off[0], self.mouse[1] - off[1])
                    self.draw_icon(surf, k, label, app_id, f, rr, ghost=True)

    def draw_icon(self, surf, key, label, app_id, f, r, ghost=False):
        hov = r.collidepoint(self.mouse) and not self.wm.window_at(self.mouse)
        if key == self.selected:
            ui.rrect(surf, (255, 255, 255, 70), r, 4)
            ui.rrect(surf, (255, 255, 255, 120), r, 4, 1)
        elif hov:
            ui.rrect(surf, (255, 255, 255, 40), r, 4)
        s = 46
        ix = r.centerx - s // 2
        iy = r.y + 6
        if app_id:
            surf.blit(icons.app_icon(app_id, s), (ix, iy))
        else:
            surf.blit(icons.file_icon(f, s), (ix, iy))
        lines = ui.wrap(label, 12, r.w - 6)[:2]
        y = iy + s + 4
        for ln in lines:
            ln = ui.ellipsize(ln, 12, r.w - 4)
            ui.text(surf, ln, (r.centerx + 1, y + 1), 12, (0, 0, 0), anchor="midtop")
            ui.text(surf, ln, (r.centerx, y), 12, (255, 255, 255), anchor="midtop")
            y += 15

    def draw_taskbar(self, surf):
        bar = pygame.Rect(0, H - TASKBAR_H, W, TASKBAR_H)
        key = ui.C["taskbar"]
        if getattr(self, "_tb_key", None) != key:
            self._tb_key = key
            self._tb_img = pygame.Surface(bar.size, pygame.SRCALPHA)
            self._tb_img.fill(key)
        surf.blit(self._tb_img, bar.topleft)
        pygame.draw.line(surf, ui.C["border"], bar.topleft, bar.topright)
        self.hits.block(bar)
        top = self.wm.focused()
        for it, r in self.taskbar_rects():
            hov = r.collidepoint(self.mouse)
            active = (it == "start" and self.start_open) or (top and top.app.app_id == it)
            if hov or active:
                ui.rrect(surf, ui.C["hover"] if not active else ui.C["press"], r, 5)
            if it == "start":
                ui.logo(surf, r.center, 24)
            else:
                icons.draw_app(surf, it, r.center, 26, "center")
                wins = self.wm.find_app(it)
                if wins:
                    is_top = top and top.app.app_id == it
                    lw = 16 if is_top else 6
                    col = ui.C["accent"] if is_top else ui.C["sub"]
                    ui.rrect(surf, col, (r.centerx - lw // 2, r.bottom - 3, lw, 3), 2)
            self.hits.add(r, lambda a=it: self.taskbar_click(a))
            if hov and it != "start":
                tip = T("app_" + it)
                tw = ui.text_w(tip, 12) + 16
                tr = pygame.Rect(r.centerx - tw // 2, r.y - 36, tw, 26)
                ui.rrect(surf, ui.C["panel"], tr, 4)
                ui.rrect(surf, ui.C["border"], tr, 4, 1)
                ui.text(surf, tip, tr.center, 12, anchor="center")
        # tray
        now = time.localtime()
        clock_r = pygame.Rect(W - 112, H - TASKBAR_H + 4, 100, 40)
        if clock_r.collidepoint(self.mouse) or self.notif_open:
            ui.rrect(surf, ui.C["hover"], clock_r, 5)
        ui.text(surf, lang.fmt_time(now), (clock_r.right - 10, clock_r.y + 11), 12, anchor="midright")
        ui.text(surf, lang.fmt_date_short(now), (clock_r.right - 10, clock_r.y + 29), 12, anchor="midright")
        if self.shell.notifications:
            pygame.draw.circle(surf, ui.C["accent"], (clock_r.right - 4, clock_r.y + 6), 3)
        self.hits.add(clock_r, self.toggle_notif)
        sys_r = pygame.Rect(clock_r.x - 70, H - TASKBAR_H + 4, 66, 40)
        if sys_r.collidepoint(self.mouse):
            ui.rrect(surf, ui.C["hover"], sys_r, 5)
        icons.draw_glyph_line(surf, "wifi", (sys_r.x + 6, sys_r.y + 8, 24, 24), ui.C["text"])
        icons.draw_glyph_line(surf, "volume", (sys_r.x + 34, sys_r.y + 8, 24, 24), ui.C["text"])
        self.hits.add(sys_r, lambda: self.shell.notify("Wi-Fi", T("wifi_fake"), "settings"))
        av_r = pygame.Rect(sys_r.x - 40, H - TASKBAR_H + 4, 36, 40)
        if av_r.collidepoint(self.mouse):
            ui.rrect(surf, ui.C["hover"], av_r, 5)
        from apps.antivirus import shield
        shield(surf, av_r.center, 20, self.shell.av.on)
        self.hits.add(av_r, lambda: self.shell.open_app("antivirus"))
        sys_r = av_r
        lang_r = pygame.Rect(sys_r.x - 44, H - TASKBAR_H + 4, 40, 40)
        if lang_r.collidepoint(self.mouse):
            ui.rrect(surf, ui.C["hover"], lang_r, 5)
        ui.text(surf, lang.current().upper(), lang_r.center, 12, bold=True, anchor="center")
        self.hits.add(lang_r, lambda: self.shell.set_language("en" if lang.current() == "tr" else "tr"))
        x = lang_r.x
        if self.shell.downloads.active():
            dr = pygame.Rect(x - 40, H - TASKBAR_H + 4, 36, 40)
            icons.draw_glyph_line(surf, "download", dr, ui.C["accent"])
            p = self.shell.downloads.active()[0].progress
            pygame.draw.rect(surf, ui.C["border"], (dr.x + 6, dr.bottom - 6, 24, 3))
            pygame.draw.rect(surf, ui.C["accent"], (dr.x + 6, dr.bottom - 6, int(24 * p), 3))
        # show-desktop sliver
        sd = pygame.Rect(W - 8, H - TASKBAR_H, 8, TASKBAR_H)
        if sd.collidepoint(self.mouse):
            pygame.draw.line(surf, ui.C["sub"], (W - 6, H - TASKBAR_H + 10), (W - 6, H - 10))
        self.hits.add(sd, self.wm.show_desktop)

    def toggle_notif(self):
        self.notif_open = not self.notif_open
        self.start_open = False
        self.power_open = False

    # ------------------------------------------------------------ start menu
    def start_results(self):
        q = self.search.value.strip().lower()
        res = self.shell.installed_apps()
        if q:
            res = [a for a in res if q in T("app_" + a).lower() or q in a]
        return res

    def draw_start(self, surf):
        a = ui.ease_out(self.start_anim)
        sw, sh = 620, 560
        rect = pygame.Rect(W // 2 - sw // 2, H - TASKBAR_H - 12 - sh + int((1 - a) * 40), sw, sh)
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        lr = layer.get_rect()
        ui.rrect(layer, ui.C["menu"], lr, 10)
        ui.rrect(layer, ui.C["border"], lr, 10, 1)
        hits = ui.Hits()
        mouse = (self.mouse[0] - rect.x, self.mouse[1] - rect.y)
        # search
        self.search.placeholder = T("start_search")
        self.search.draw(layer, (32, 28, sw - 64, 38), hits, mouse, 14, 19)
        icons.draw_glyph_line(layer, "search", (sw - 66, 35, 24, 24), ui.C["sub"])
        q = self.search.value.strip()
        ui.text(layer, T("start_results") if q else T("start_pinned"), (48, 90), 14, bold=True)
        res = self.start_results()
        cols = 6
        cw, ch = 88, 86
        gx = (sw - cols * cw) // 2
        for i, aid in enumerate(res):
            r = pygame.Rect(gx + (i % cols) * cw, 120 + (i // cols) * ch, cw - 4, ch - 4)
            if r.collidepoint(mouse):
                ui.rrect(layer, ui.C["hover"], r, 6)
            icons.draw_app(layer, aid, (r.centerx, r.y + 10), 36, "midtop")
            ui.text(layer, T("app_" + aid), (r.centerx, r.y + 54), 12, anchor="midtop", maxw=cw - 8)
            hits.add(r, lambda x=aid: (self.shell.open_app(x), self.close_menus()))
        if not res:
            ui.text(layer, T("start_noresults"), (sw // 2, 200), 14, ui.C["sub"], anchor="center")
        if q == "" and len(self.shell.installed_apps()) <= 3:
            ui.text_block(layer, T("start_tip"), (48, 230), 13, sw - 96, ui.C["sub"])
        # bottom bar
        bb = pygame.Rect(0, sh - 64, sw, 64)
        pygame.draw.line(layer, ui.C["border"], (0, bb.y), (sw, bb.y))
        ur = pygame.Rect(40, bb.y + 12, 220, 40)
        if ur.collidepoint(mouse):
            ui.rrect(layer, ui.C["hover"], ur, 6)
        ui.avatar(layer, (ur.x + 22, ur.centery), 15, self.shell.avatar_color(), self.shell.user["name"])
        ui.text(layer, self.shell.user["name"], (ur.x + 46, ur.centery), 13, anchor="midleft", maxw=160)
        hits.add(ur, lambda: (self.shell.open_app("settings", page="accounts"), self.close_menus()))
        pr = pygame.Rect(sw - 76, bb.y + 12, 40, 40)
        if pr.collidepoint(mouse) or self.power_open:
            ui.rrect(layer, ui.C["hover"], pr, 6)
        icons.draw_glyph_line(layer, "power", pr, ui.C["text"])
        hits.add(pr, lambda: setattr(self, "power_open", not self.power_open))
        # fullscreen button next to the power button (not inside the VM: always fullscreen there)
        full = self.shell.fullscreen
        kiosk = getattr(self.shell, "kiosk", False)
        fs_label = T("power_exit_fullscreen") if full else T("power_fullscreen")
        fr = pygame.Rect(pr.x - 48, pr.y, 40, 40) if not kiosk else pygame.Rect(-100, -100, 1, 1)
        if fr.collidepoint(mouse):
            ui.rrect(layer, ui.C["hover"], fr, 6)
            tw = ui.text_w(fs_label, 12) + 16
            tip = pygame.Rect(fr.centerx - tw // 2, fr.y - 32, tw, 26)
            ui.rrect(layer, ui.C["panel"], tip, 4)
            ui.rrect(layer, ui.C["border"], tip, 4, 1)
            ui.text(layer, fs_label, tip.center, 12, anchor="center")
        if not kiosk:
            icons.draw_glyph_line(layer, "exitfs" if full else "fullscreen", fr, ui.C["text"])
            hits.add(fr, lambda: (self.close_menus(), self.shell.toggle_fullscreen()))
        if self.power_open:
            items = ([] if kiosk else [("exitfs" if full else "fullscreen", fs_label, lambda: (self.close_menus(), self.shell.toggle_fullscreen()))]) + [
                     ("lock", T("power_lock"), self.shell.lock),
                     ("power", T("power_shutdown"), self.shell.shutdown),
                     ("restart", T("power_restart"), self.shell.restart)]
            pm = pygame.Rect(sw - 220, bb.y - 12 - len(items) * 40 - 8, 200, len(items) * 40 + 8)
            ui.rrect(layer, ui.C["panel"], pm, 8)
            ui.rrect(layer, ui.C["border"], pm, 8, 1)
            hits.block(pm)
            for i, (g, label, fn) in enumerate(items):
                r = pygame.Rect(pm.x + 4, pm.y + 4 + i * 40, pm.w - 8, 38)
                if r.collidepoint(mouse):
                    ui.rrect(layer, ui.C["hover"], r, 5)
                icons.draw_glyph_line(layer, g, (r.x + 8, r.y + 7, 24, 24), ui.C["text"])
                ui.text(layer, label, (r.x + 42, r.centery), 13, anchor="midleft")
                hits.add(r, fn)
        layer.set_alpha(int(255 * a))
        surf.blit(layer, rect.topleft)
        if self.start_open:
            # translate local hits into screen space
            self.hits.block(rect)
            for r, act in hits.items:
                self.hits.items.append((r.move(rect.x, rect.y), act))

    # ------------------------------------------------------------ notifications
    def draw_notif(self, surf):
        pw, ph = 370, 560
        rect = pygame.Rect(W - pw - 12, H - TASKBAR_H - 12 - ph, pw, ph)
        ui.shadow(surf, rect, 10, 14, 70)
        ui.rrect(surf, ui.C["menu"], rect, 10)
        ui.rrect(surf, ui.C["border"], rect, 10, 1)
        self.hits.block(rect)
        ui.text(surf, T("notif_title"), (rect.x + 18, rect.y + 16), 15, bold=True)
        if self.shell.notifications:
            cr = pygame.Rect(rect.right - 110, rect.y + 10, 96, 28)
            ui.button(surf, self.hits, cr, T("notif_clear"), lambda: self.shell.notifications.clear(), self.mouse, "ghost", 12)
        y = rect.y + 50
        if not self.shell.notifications:
            ui.text(surf, T("notif_none"), (rect.centerx, rect.y + 120), 13, ui.C["sub"], anchor="center")
        for n in self.shell.notifications[:5]:
            card = pygame.Rect(rect.x + 12, y, pw - 24, 62)
            ui.rrect(surf, ui.C["panel"], card, 6)
            icons.draw_app(surf, n["icon"], (card.x + 10, card.y + 12), 20)
            ui.text(surf, n["title"], (card.x + 40, card.y + 10), 13, bold=True, maxw=card.w - 50)
            ui.text(surf, n["body"], (card.x + 40, card.y + 32), 12, ui.C["sub"], maxw=card.w - 50)
            if n.get("action"):
                if card.collidepoint(self.mouse):
                    ui.rrect(surf, ui.C["accent"], card, 6, 1)
                self.hits.add(card, lambda a=n["action"]: (self.close_menus(), a()))
            y += 68
        # mini calendar
        cal = pygame.Rect(rect.x + 12, rect.bottom - 220, pw - 24, 208)
        ui.rrect(surf, ui.C["panel"], cal, 6)
        now = time.localtime()
        ui.text(surf, lang.fmt_date_long(now), (cal.x + 12, cal.y + 10), 13, bold=True)
        import calendar as _cal
        days = lang.days_short()
        for i, dname in enumerate(days):
            ui.text(surf, dname, (cal.x + 26 + i * 47, cal.y + 40), 11, ui.C["sub"], anchor="center")
        weeks = _cal.Calendar(0).monthdayscalendar(now.tm_year, now.tm_mon)
        for j, wk in enumerate(weeks):
            for i, dd in enumerate(wk):
                if not dd:
                    continue
                c = (cal.x + 26 + i * 47, cal.y + 66 + j * 24)
                if dd == now.tm_mday:
                    pygame.draw.circle(surf, ui.C["accent"], c, 11)
                    ui.text(surf, str(dd), c, 12, ui.C["accent_text"], anchor="center")
                else:
                    ui.text(surf, str(dd), c, 12, anchor="center")

    # ------------------------------------------------------------ toasts / downloads
    def draw_toasts(self, surf):
        base_y = H - TASKBAR_H - 12
        dl = self.shell.downloads.visible()
        if dl:
            base_y -= self.dl_panel_h(dl) + 10
        y = base_y
        for tst in reversed(self.toasts):
            t = tst["t"]
            slide = ui.ease_out(min(1, t / 0.25))
            if t > 4.6:
                slide = 1 - (t - 4.6) / 0.4
            r = pygame.Rect(W - 12 - 360 + int((1 - slide) * 380), y - 84, 360, 84)
            ui.shadow(surf, r, 8, 10, 60)
            ui.rrect(surf, ui.C["menu"], r, 8)
            ui.rrect(surf, ui.C["border"], r, 8, 1)
            icons.draw_app(surf, tst["icon"], (r.x + 14, r.y + 14), 24)
            ui.text(surf, tst["title"], (r.x + 50, r.y + 14), 14, bold=True, maxw=r.w - 64)
            ui.text_block(surf, tst["body"], (r.x + 50, r.y + 38), 12, r.w - 64, ui.C["sub"], max_lines=2)
            self.hits.add(r, lambda x=tst: self.click_toast(x))
            y -= 94

    def click_toast(self, tst):
        if tst in self.toasts:
            self.toasts.remove(tst)
        if tst.get("action"):
            tst["action"]()

    def dl_panel_h(self, jobs):
        return 46 + len(jobs) * 64

    def draw_downloads(self, surf):
        jobs = self.shell.downloads.visible()
        if not jobs:
            return
        ph = self.dl_panel_h(jobs)
        r = pygame.Rect(W - 12 - 360, H - TASKBAR_H - 12 - ph, 360, ph)
        ui.shadow(surf, r, 8, 12, 70)
        ui.rrect(surf, ui.C["menu"], r, 8)
        ui.rrect(surf, ui.C["border"], r, 8, 1)
        self.hits.block(r)
        icons.draw_glyph_line(surf, "download", (r.x + 10, r.y + 10, 24, 24), ui.C["accent"])
        ui.text(surf, T("dl_panel_title"), (r.x + 40, r.y + 22), 14, bold=True, anchor="midleft")
        ui.button(surf, self.hits, (r.right - 120, r.y + 8, 108, 28), T("dl_open_folder"),
                  lambda: self.shell.open_app("explorer", folder="Downloads"), self.mouse, "ghost", 12)
        y = r.y + 46
        for j in jobs:
            ui.text(surf, j.label, (r.x + 14, y), 13, maxw=220)
            pct = int(j.progress * 100)
            if j.finished:
                status = T("dl_completed")
            else:
                status = T("dl_status", pct=pct, sec=int(math.ceil(j.remaining)))
            ui.text(surf, status, (r.right - 14, y), 12, ui.C["sub"], anchor="topright")
            bar = pygame.Rect(r.x + 14, y + 26, r.w - 28, 6)
            ui.rrect(surf, ui.C["border"], bar, 3)
            ui.rrect(surf, (16, 140, 60) if j.finished else ui.C["accent"], (bar.x, bar.y, int(bar.w * j.progress), bar.h), 3)
            if len(j.app_ids) > 1:
                ui.text(surf, T("dl_files", done=j.done_count, n=len(j.app_ids)), (r.x + 14, y + 36), 11, ui.C["sub"])
            y += 64

    # ------------------------------------------------------------ context menu
    def draw_ctx(self, surf):
        x, y, items = self.ctx
        w = 220
        h = len(items) * 34 + 8
        x = min(x, W - w - 4)
        y = min(y, H - TASKBAR_H - h - 4)
        r = pygame.Rect(x, y, w, h)
        ui.shadow(surf, r, 8, 10, 60)
        ui.rrect(surf, ui.C["panel"], r, 8)
        ui.rrect(surf, ui.C["border"], r, 8, 1)
        self.hits.block(r)
        for i, (label, fn) in enumerate(items):
            ir = pygame.Rect(x + 4, y + 4 + i * 34, w - 8, 32)
            if ir.collidepoint(self.mouse):
                ui.rrect(surf, ui.C["hover"], ir, 5)
            ui.text(surf, label, (ir.x + 12, ir.centery), 13, anchor="midleft")
            self.hits.add(ir, lambda f=fn: (setattr(self, "ctx", None), f()))
