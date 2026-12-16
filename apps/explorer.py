"""File Explorer for the virtual file system."""
import time
import pygame
from apps.base import App
from lang import T
from system import ui, icons, storage, sysdrive


class ExplorerApp(App):
    app_id = "explorer"
    size = (860, 520)
    min_size = (560, 320)

    def __init__(self, shell, folder="Downloads", **kw):
        super().__init__(shell)
        self.folder = folder if (folder in storage.FOLDERS or sysdrive.is_sys(folder)) else "Documents"
        self.selected = None
        self.last_click = (0, None)
        self.scroll = 0
        self.confirm = None
        self.history = [self.folder]

    def folder_title(self):
        if sysdrive.is_sys(self.folder):
            return sysdrive.title(self.folder)
        return T("folder_" + self.folder)

    def get_title(self):
        return f"{self.folder_title()} - {T('app_explorer')}"

    def reopen(self, folder=None, **kw):
        if folder:
            self.go(folder)

    def go(self, folder):
        if folder != self.folder:
            self.history.append(folder)
        self.folder = folder
        self.selected = None
        self.scroll = 0

    def back(self):
        if len(self.history) > 1:
            self.history.pop()
            self.folder = self.history[-1]
            self.selected = None

    def files(self):
        if sysdrive.is_sys(self.folder):
            return sysdrive.entries(self.shell, self.folder)
        return storage.files(self.shell.data, self.folder)

    def find(self, name):
        for f in self.files():
            if f["name"] == name:
                return f
        return None

    def open_sel(self, name=None):
        name = name or self.selected
        f = self.find(name) if name else None
        if not f:
            return
        t = f.get("type")
        if t == "dir":
            self.go(f["path"])
        elif t == "link":
            self.go(f["target"])
        elif t == "sysapp":
            self.shell.open_app(f["app"])
        elif t == "sysvirus":
            self.shell.run_virus(f["app"][2:])
        elif t == "sys":
            self.shell.notify(T("app_explorer"), T("sys_file_open", name=f["name"]), "explorer")
        else:
            self.shell.open_file(self.folder, f)

    def ask_delete(self):
        if self.selected:
            f = self.find(self.selected)
            if f and f.get("type") == "link":
                return                      # the user's own folders can't be deleted
            self.confirm = self.selected

    def do_delete(self):
        if self.confirm and sysdrive.is_sys(self.folder):
            f = self.find(self.confirm)
            self.confirm = None
            self.selected = None
            if f:
                self.shell.delete_system_entry(f)
            return
        if self.confirm:
            storage.delete_file(self.shell.data, self.folder, self.confirm)
            if self.folder == "Desktop":
                self.shell.data.get("icon_pos", {}).pop("file:" + self.confirm, None)
            self.shell.save()
        self.confirm = None
        self.selected = None

    def new_txt(self):
        if sysdrive.is_sys(self.folder):
            return
        d = self.shell.data
        name = storage.unique_name(d, self.folder, T("new_txt_name"))
        storage.add_file(d, self.folder, {"name": name, "type": "txt", "content": ""})
        self.shell.save()
        self.selected = name

    def on_event(self, ev):
        if ev.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, self.scroll - ev.y * 30)
        elif ev.type == pygame.KEYDOWN:
            if self.confirm:
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.do_delete()
                elif ev.key == pygame.K_ESCAPE:
                    self.confirm = None
                return
            if ev.key == pygame.K_DELETE:
                self.ask_delete()
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.open_sel()
            elif ev.key == pygame.K_BACKSPACE:
                self.back()
            elif ev.key in (pygame.K_UP, pygame.K_DOWN):
                names = [f["name"] for f in self.files()]
                if names:
                    i = names.index(self.selected) if self.selected in names else -1
                    i = max(0, min(len(names) - 1, i + (1 if ev.key == pygame.K_DOWN else -1)))
                    self.selected = names[i]

    def click_file(self, name):
        now = time.time()
        if self.last_click[1] == name and now - self.last_click[0] < 0.45:
            self.last_click = (0, None)
            self.open_sel(name)
        else:
            self.last_click = (now, name)
            self.selected = name

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        # toolbar
        pygame.draw.rect(s, C["panel"], (0, 0, w, 48))
        pygame.draw.line(s, C["border"], (0, 48), (w, 48))
        self.icon_button(s, (8, 8, 32, 32), "back", self.back)
        x = 52
        r = self.button(s, (x, 9, 132, 30), "+ " + T("exp_new_txt"), self.new_txt, "ghost", size=13)
        x = r.right + 6
        self.button(s, (x, 9, 90, 30), T("exp_open"), self.open_sel, "ghost", size=13, enabled=bool(self.selected))
        x += 96
        self.button(s, (x, 9, 90, 30), T("exp_delete"), self.ask_delete, "ghost", size=13, enabled=bool(self.selected))
        # address bar
        ab = pygame.Rect(x + 106, 9, w - x - 118, 30)
        ui.rrect(s, C["input"], ab, 5)
        ui.rrect(s, C["border"], ab, 5, 1)
        crumb = sysdrive.crumbs(self.folder) if sysdrive.is_sys(self.folder) else f"{T('this_pc')}  >  {T('folder_' + self.folder)}"
        ui.text(s, crumb, (ab.x + 12, ab.centery), 13, anchor="midleft", maxw=ab.w - 20)
        # sidebar
        sb = pygame.Rect(0, 49, 190, h - 49 - 26)
        pygame.draw.rect(s, C["win"], sb)
        pygame.draw.line(s, C["border"], (sb.right, sb.y), (sb.right, sb.bottom))
        ui.text(s, T("quick_access"), (16, 62), 12, C["sub"], bold=True)
        for i, folder in enumerate(storage.FOLDERS):
            r = pygame.Rect(8, 84 + i * 36, 174, 34)
            sel = folder == self.folder
            if sel:
                ui.rrect(s, C["sel"], r, 5)
            elif r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 5)
            s.blit(icons.special_folder_icon(folder, 22), (r.x + 8, r.y + 6))
            ui.text(s, T("folder_" + folder), (r.x + 38, r.centery), 13, anchor="midleft")
            self.hits.add(r, lambda f=folder: self.go(f))
        r = pygame.Rect(8, 84 + len(storage.FOLDERS) * 36 + 22, 174, 34)
        ui.text(s, T("this_pc"), (16, r.y - 18), 12, C["sub"], bold=True)
        if sysdrive.is_sys(self.folder):
            ui.rrect(s, C["sel"], r, 5)
        elif r.collidepoint(self.mouse):
            ui.rrect(s, C["hover"], r, 5)
        pygame.draw.rect(s, (110, 120, 135), (r.x + 9, r.y + 10, 20, 14), border_radius=3)
        pygame.draw.rect(s, (60, 200, 120), (r.x + 12, r.y + 19, 5, 2))
        ui.text(s, T("local_disk"), (r.x + 38, r.centery), 13, anchor="midleft")
        self.hits.add(r, lambda: self.go(sysdrive.ROOT))
        # header row
        lx = sb.right + 1
        lw = w - lx
        hy = 50
        ui.text(s, T("col_name"), (lx + 46, hy + 8), 12, C["sub"])
        ui.text(s, T("col_type"), (lx + lw - 280, hy + 8), 12, C["sub"])
        ui.text(s, T("col_size"), (lx + lw - 110, hy + 8), 12, C["sub"])
        pygame.draw.line(s, C["border"], (lx, hy + 30), (w, hy + 30))
        # list
        area = pygame.Rect(lx, hy + 31, lw, h - hy - 31 - 26)
        files = self.files()
        content_h = len(files) * 34
        self.scroll = max(0, min(self.scroll, max(0, content_h - area.h)))
        clip = s.get_clip()
        s.set_clip(area)
        self.hits.block(area)   # click on empty space clears selection below
        self.hits.items[-1] = (area, lambda: setattr(self, "selected", None))
        y = area.y - self.scroll
        for f in files:
            r = pygame.Rect(lx + 6, y + 1, lw - 14, 32)
            if f["name"] == self.selected:
                ui.rrect(s, C["sel"], r, 4)
            elif r.collidepoint(self.mouse) and area.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 4)
            ft = f.get("type")
            if ft in ("dir", "link"):
                s.blit(icons.special_folder_icon(f.get("target"), 24) if ft == "link" else icons.folder_icon(24), (r.x + 8, r.y + 4))
            elif ft in ("sysapp", "sysvirus"):
                icons.draw_app(s, f["app"], (r.x + 10, r.y + 6), 20)
            else:
                s.blit(icons.file_icon(f, 24), (r.x + 8, r.y + 4))
            ui.text(s, f["name"], (lx + 46, r.centery), 13, anchor="midleft", maxw=lw - 340)
            typ = {"exe": T("type_exe"), "dir": T("type_dir"), "link": T("type_dir"), "sys": T("type_sys"),
                   "sysapp": T("type_app"), "sysvirus": T("type_app")}.get(ft, T("type_txt"))
            ui.text(s, typ, (lx + lw - 280, r.centery), 13, C["sub"], anchor="midleft")
            if ft not in ("dir", "link"):
                ui.text(s, storage.fmt_size(storage.file_size(f)), (lx + lw - 110, r.centery), 13, C["sub"], anchor="midleft")
            if area.collidepoint(r.center) or area.colliderect(r):
                self.hits.add(r.clip(area), lambda n=f["name"]: self.click_file(n))
            y += 34
        s.set_clip(clip)
        if not files:
            ui.text(s, T("folder_empty"), area.center, 14, C["sub"], anchor="center")
        ui.scrollbar(s, (w - 8, area.y + 2, 5, area.h - 4), self.scroll, content_h, area.h)
        # status bar
        pygame.draw.line(s, C["border"], (0, h - 26), (w, h - 26))
        ui.text(s, T("items_count", n=len(files)), (12, h - 13), 12, C["sub"], anchor="midleft")
        if self.folder == "Downloads" and any(f.get("type") == "exe" for f in files):
            ui.text(s, T("exp_hint_exe"), (w - 12, h - 13), 12, C["sub"], anchor="midright")
        # confirm dialog
        if self.confirm:
            box = self.modal_box(s, 440, 190)
            ui.text(s, T("delete_title"), (box.x + 20, box.y + 18), 16, bold=True)
            warn = T("delete_sys_body", name=self.confirm) if sysdrive.is_sys(self.folder) else T("delete_body", name=self.confirm)
            ui.text_block(s, warn, (box.x + 20, box.y + 50), 13, box.w - 40, C["danger"] if sysdrive.is_sys(self.folder) else C["sub"])
            self.button(s, (box.right - 220, box.bottom - 48, 100, 32), T("btn_yes"), self.do_delete, "accent")
            self.button(s, (box.right - 112, box.bottom - 48, 92, 32), T("btn_no"), lambda: setattr(self, "confirm", None))
