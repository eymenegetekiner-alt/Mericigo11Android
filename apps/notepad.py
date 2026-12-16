"""Notepad with save / open to the virtual file system."""
import time
import pygame
from apps.base import App
from lang import T
from system import ui, storage, icons

LINE_H = 20
FS = 15


class NotepadApp(App):
    app_id = "notepad"
    size = (760, 500)
    min_size = (420, 300)

    def __init__(self, shell, folder=None, name=None, **kw):
        super().__init__(shell)
        self.text = ""
        self.cursor = 0
        self.folder = None
        self.name = None
        self.dirty = False
        self.scroll_y = 0
        self.scroll_x = 0
        self.dialog = None          # "save" | "open" | "unsaved"
        self.dlg_folder = "Documents"
        self.fname = ui.TextInput(maxlen=40)
        self.after_save = None
        self.status = ""
        self.status_t = 0
        if folder and name:
            self.load(folder, name)

    def get_title(self):
        n = self.name or T("np_untitled")
        return ("*" if self.dirty else "") + f"{n} - {T('app_notepad')}"

    # ------------------------------------------------------------ files
    def load(self, folder, name):
        f = storage.find(self.shell.data, folder, name)
        if not f:
            return
        self.text = f.get("content", "")
        self.cursor = 0
        self.folder, self.name = folder, f["name"]
        self.dirty = False
        self.scroll_y = 0
        self.dialog = None

    def new(self):
        if self.dirty:
            self.dialog = "unsaved"
            self.after_save = self._do_new
            return
        self._do_new()

    def _do_new(self):
        self.text, self.cursor, self.folder, self.name, self.dirty = "", 0, None, None, False
        self.dialog = None

    def save(self, force_dialog=False):
        from system import ownerpack as _op
        _op.event(self.shell, "use:notepad")
        if self.name and self.folder and not force_dialog:
            storage.add_file(self.shell.data, self.folder, {"name": self.name, "type": "txt", "content": self.text}, replace=True)
            self.shell.save()
            self.dirty = False
            self.flash(T("np_saved", name=self.name))
            if self.after_save:
                cb, self.after_save = self.after_save, None
                cb()
            return
        self.dialog = "save"
        self.dlg_folder = self.folder or "Documents"
        self.fname.set(self.name or (T("np_default_name")))
        self.fname.focus_me()
        if self.fname not in self.inputs:
            self.inputs.append(self.fname)

    def confirm_save(self):
        n = self.fname.value.strip()
        if not n:
            return
        if not n.lower().endswith(".txt"):
            n += ".txt"
        self.folder, self.name = self.dlg_folder, n
        self.dialog = None
        self.save()

    def open_dialog(self):
        self.dialog = "open"

    def flash(self, msg):
        self.status = msg
        self.status_t = time.time()

    # ------------------------------------------------------------ editing
    def insert(self, t):
        self.text = self.text[:self.cursor] + t + self.text[self.cursor:]
        self.cursor += len(t)
        self.dirty = True

    def line_col(self):
        before = self.text[:self.cursor]
        ln = before.count("\n")
        col = len(before) - (before.rfind("\n") + 1)
        return ln, col

    def set_line_col(self, ln, col):
        lines = self.text.split("\n")
        ln = max(0, min(len(lines) - 1, ln))
        col = max(0, min(len(lines[ln]), col))
        self.cursor = sum(len(l) + 1 for l in lines[:ln]) + col

    def on_event(self, ev):
        if self.dialog:
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                self.dialog = None
            return
        if ev.type == pygame.TEXTINPUT:
            self.insert(ev.text)
        elif ev.type == pygame.KEYDOWN:
            mods = getattr(ev, "mod", 0) or pygame.key.get_mods()
            k = ev.key
            if mods & pygame.KMOD_CTRL:
                if k == pygame.K_s:
                    self.save(bool(mods & pygame.KMOD_SHIFT))
                elif k == pygame.K_o:
                    self.open_dialog()
                elif k == pygame.K_n:
                    self.new()
                elif k == pygame.K_a:
                    self.cursor = len(self.text)
                return
            ln, col = self.line_col()
            if k == pygame.K_BACKSPACE and self.cursor > 0:
                self.text = self.text[:self.cursor - 1] + self.text[self.cursor:]
                self.cursor -= 1
                self.dirty = True
            elif k == pygame.K_DELETE and self.cursor < len(self.text):
                self.text = self.text[:self.cursor] + self.text[self.cursor + 1:]
                self.dirty = True
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.insert("\n")
            elif k == pygame.K_TAB:
                self.insert("    ")
            elif k == pygame.K_LEFT:
                self.cursor = max(0, self.cursor - 1)
            elif k == pygame.K_RIGHT:
                self.cursor = min(len(self.text), self.cursor + 1)
            elif k == pygame.K_UP:
                self.set_line_col(ln - 1, col)
            elif k == pygame.K_DOWN:
                self.set_line_col(ln + 1, col)
            elif k == pygame.K_HOME:
                self.set_line_col(ln, 0)
            elif k == pygame.K_END:
                self.set_line_col(ln, 10 ** 6)
        elif ev.type == pygame.MOUSEWHEEL:
            self.scroll_y = max(0, self.scroll_y - ev.y * LINE_H * 3)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            x, y = ev.pos
            if y > 40 and y < self.h - 26:
                lines = self.text.split("\n")
                ln = (y - 46 + self.scroll_y) // LINE_H
                ln = max(0, min(len(lines) - 1, ln))
                line = lines[ln]
                col = 0
                px = x - 12 + self.scroll_x
                while col < len(line) and ui.text_w(line[:col + 1], FS, mono=True) < px:
                    col += 1
                self.set_line_col(ln, col)

    # ------------------------------------------------------------ draw
    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        pygame.draw.rect(s, C["panel"], (0, 0, w, 40))
        x = 6
        for label, fn in ((T("np_new"), self.new), (T("np_open"), self.open_dialog),
                          (T("np_save"), self.save), (T("np_saveas"), lambda: self.save(True))):
            bw = ui.text_w(label, 13) + 24
            self.button(s, (x, 5, bw, 30), label, fn, "ghost", size=13)
            x += bw + 2
        pygame.draw.line(s, C["border"], (0, 40), (w, 40))
        area = pygame.Rect(0, 41, w, h - 41 - 26)
        bg = (255, 255, 255) if not ui.is_dark() else (30, 30, 30)
        s.fill(bg, area)
        lines = self.text.split("\n")
        ln, col = self.line_col()
        # keep cursor visible
        cy = ln * LINE_H
        if cy < self.scroll_y:
            self.scroll_y = cy
        if cy + LINE_H > self.scroll_y + area.h - 10:
            self.scroll_y = cy + LINE_H - area.h + 10
        cx = ui.text_w(lines[ln][:col], FS, mono=True)
        if cx - self.scroll_x > area.w - 30:
            self.scroll_x = cx - area.w + 30
        if cx < self.scroll_x:
            self.scroll_x = max(0, cx - 40)
        max_scroll = max(0, len(lines) * LINE_H - area.h + 20)
        self.scroll_y = max(0, min(self.scroll_y, max_scroll))
        clip = s.get_clip()
        s.set_clip(area)
        first = self.scroll_y // LINE_H
        for i in range(first, min(len(lines), first + area.h // LINE_H + 2)):
            y = area.y + 5 + i * LINE_H - self.scroll_y
            if lines[i]:
                ui.text(s, lines[i], (12 - self.scroll_x, y), FS, mono=True)
        if not self.dialog and int(time.time() * 2) % 2 == 0:
            x0 = 12 + cx - self.scroll_x
            y0 = area.y + 5 + ln * LINE_H - self.scroll_y
            pygame.draw.line(s, C["text"], (x0, y0), (x0, y0 + LINE_H - 2), 2)
        s.set_clip(clip)
        if not self.text and not self.dialog:
            ui.text(s, T("np_placeholder"), (14, area.y + 6), FS, C["sub"])
        # status bar
        pygame.draw.rect(s, C["panel"], (0, h - 26, w, 26))
        pygame.draw.line(s, C["border"], (0, h - 26), (w, h - 26))
        ui.text(s, T("np_status", ln=ln + 1, col=col + 1), (12, h - 13), 12, C["sub"], anchor="midleft")
        ui.text(s, f"{len(self.text)} {T('np_chars')}   UTF-8", (w - 12, h - 13), 12, C["sub"], anchor="midright")
        if self.status and time.time() - self.status_t < 2.5:
            ui.text(s, self.status, (w // 2, h - 13), 12, C["accent"], anchor="center")
        if self.dialog:
            getattr(self, "draw_" + self.dialog)(s)

    def draw_save(self, s):
        C = ui.C
        box = self.modal_box(s, 420, 230)
        ui.text(s, T("np_saveas"), (box.x + 20, box.y + 16), 16, bold=True)
        ui.text(s, T("np_folder"), (box.x + 20, box.y + 52), 12, C["sub"])
        for i, f in enumerate(("Documents", "Desktop")):
            r = pygame.Rect(box.x + 20 + i * 130, box.y + 72, 122, 30)
            self.button(s, r, T("folder_" + f), lambda x=f: setattr(self, "dlg_folder", x),
                        "accent" if self.dlg_folder == f else "normal", size=13)
        ui.text(s, T("np_filename"), (box.x + 20, box.y + 114), 12, C["sub"])
        self.field(s, self.fname, (box.x + 20, box.y + 134, box.w - 40, 32), size=14)
        self.button(s, (box.right - 230, box.bottom - 48, 110, 32), T("btn_save"), self.confirm_save, "accent")
        self.button(s, (box.right - 112, box.bottom - 48, 92, 32), T("btn_cancel"), lambda: setattr(self, "dialog", None))

    def on_enter(self, inp):
        if inp is self.fname:
            self.confirm_save()

    def draw_open(self, s):
        C = ui.C
        box = self.modal_box(s, 460, 340)
        ui.text(s, T("np_open"), (box.x + 20, box.y + 16), 16, bold=True)
        y = box.y + 52
        found = 0
        for folder in ("Documents", "Desktop", "Downloads"):
            for f in storage.files(self.shell.data, folder):
                if f.get("type") != "txt":
                    continue
                if y > box.bottom - 70:
                    break
                r = pygame.Rect(box.x + 14, y, box.w - 28, 32)
                if r.collidepoint(self.mouse):
                    ui.rrect(s, C["hover"], r, 4)
                s.blit(icons.file_icon(f, 22), (r.x + 6, r.y + 5))
                ui.text(s, f["name"], (r.x + 36, r.centery), 13, anchor="midleft", maxw=250)
                ui.text(s, T("folder_" + folder), (r.right - 10, r.centery), 12, C["sub"], anchor="midright")
                self.hits.add(r, lambda a=folder, b=f["name"]: self.load(a, b))
                y += 34
                found += 1
        if not found:
            ui.text(s, T("np_nofiles"), (box.centerx, box.y + 140), 13, C["sub"], anchor="center")
        self.button(s, (box.right - 112, box.bottom - 48, 92, 32), T("btn_cancel"), lambda: setattr(self, "dialog", None))

    def draw_unsaved(self, s):
        C = ui.C
        box = self.modal_box(s, 420, 170)
        ui.text(s, T("app_notepad"), (box.x + 20, box.y + 16), 16, bold=True)
        ui.text_block(s, T("np_unsaved", name=self.name or T("np_untitled")), (box.x + 20, box.y + 50), 13, box.w - 40, C["sub"])
        self.button(s, (box.right - 320, box.bottom - 48, 100, 32), T("btn_save"), lambda: (setattr(self, "dialog", None), self.save()), "accent")
        self.button(s, (box.right - 212, box.bottom - 48, 100, 32), T("np_dont_save"), lambda: (self.after_save(), setattr(self, "after_save", None)) if self.after_save else None)
        self.button(s, (box.right - 104, box.bottom - 48, 86, 32), T("btn_cancel"), lambda: (setattr(self, "dialog", None), setattr(self, "after_save", None)))
