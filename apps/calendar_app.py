"""Calendar with notes per day (saved in JSON)."""
import calendar
import datetime
import pygame
from apps.base import App
from lang import T
import lang
from system import ui


class CalendarApp(App):
    app_id = "calendar"
    size = (820, 560)
    min_size = (640, 460)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        today = datetime.date.today()
        self.year, self.month = today.year, today.month
        self.sel = today
        self.note = ui.TextInput(maxlen=80)
        self.load_note()

    def notes(self):
        return self.shell.data.setdefault("calendar", {})

    def load_note(self):
        self.note.set(self.notes().get(self.sel.isoformat(), ""))

    def save_note(self):
        v = self.note.value.strip()
        n = self.notes()
        if v:
            n[self.sel.isoformat()] = v
        else:
            n.pop(self.sel.isoformat(), None)
        self.shell.save()
        self.note.focus = False

    def on_enter(self, inp):
        self.save_note()

    def shift(self, d):
        m = self.month + d
        self.year += (m - 1) // 12
        self.month = (m - 1) % 12 + 1

    def today(self):
        t = datetime.date.today()
        self.year, self.month, self.sel = t.year, t.month, t
        self.load_note()

    def pick(self, day):
        self.sel = day
        self.load_note()

    def on_event(self, ev):
        if ev.type == pygame.MOUSEWHEEL:
            self.shift(-1 if ev.y > 0 else 1)
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_PAGEUP:
                self.shift(-1)
            elif ev.key == pygame.K_PAGEDOWN:
                self.shift(1)

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        side_w = 260
        gx = 16
        gw = w - side_w - 32
        ui.text(s, f"{lang.month_name(self.month)} {self.year}", (gx, 18), 24, bold=True)
        self.icon_button(s, (gx + gw - 150, 16, 34, 32), "back", lambda: self.shift(-1))
        self.icon_button(s, (gx + gw - 112, 16, 34, 32), "fwd", lambda: self.shift(1))
        self.button(s, (gx + gw - 72, 16, 72, 32), T("cal_today"), self.today, size=12)
        days = lang.days_short()
        cw = gw // 7
        for i, d in enumerate(days):
            ui.text(s, d, (gx + i * cw + cw // 2, 70), 12, C["sub"], anchor="center")
        weeks = calendar.Calendar(0).monthdatescalendar(self.year, self.month)
        ch = (h - 90 - 16) // len(weeks)
        today = datetime.date.today()
        notes = self.notes()
        for j, wk in enumerate(weeks):
            for i, day in enumerate(wk):
                r = pygame.Rect(gx + i * cw + 2, 86 + j * ch + 2, cw - 4, ch - 4)
                inmonth = day.month == self.month
                if day == self.sel:
                    ui.rrect(s, C["sel"], r, 6)
                elif r.collidepoint(self.mouse):
                    ui.rrect(s, C["hover"], r, 6)
                else:
                    ui.rrect(s, C["panel"] if inmonth else C["win"], r, 6)
                col = C["text"] if inmonth else C["border"]
                if day == today:
                    pygame.draw.circle(s, C["accent"], (r.x + 16, r.y + 16), 12)
                    col = C["accent_text"]
                ui.text(s, str(day.day), (r.x + 16, r.y + 16), 13, col, day == today, "center")
                nt = notes.get(day.isoformat())
                if nt:
                    ui.rrect(s, C["accent"], (r.x + 6, r.y + 32, r.w - 12, 18), 4)
                    ui.text(s, nt, (r.x + 10, r.y + 41), 11, C["accent_text"], anchor="midleft", maxw=r.w - 20)
                self.hits.add(r, lambda d=day: self.pick(d))
        # side panel
        sx = w - side_w - 8
        side = pygame.Rect(sx, 12, side_w, h - 24)
        ui.rrect(s, C["panel"], side, 8)
        ui.rrect(s, C["border"], side, 8, 1)
        ui.text(s, lang.fmt_date_long(self.sel.timetuple()), (side.x + 16, side.y + 18), 15, bold=True, maxw=side_w - 32)
        ui.text(s, T("cal_note"), (side.x + 16, side.y + 56), 12, C["sub"])
        self.note.placeholder = T("cal_note_ph")
        self.field(s, self.note, (side.x + 16, side.y + 76, side_w - 32, 34), size=13)
        self.button(s, (side.x + 16, side.y + 120, 100, 32), T("btn_save"), self.save_note, "accent", size=13)
        self.button(s, (side.x + 124, side.y + 120, 100, 32), T("exp_delete"),
                    lambda: (self.note.set(""), self.save_note()), size=13)
        ui.text(s, T("cal_upcoming"), (side.x + 16, side.y + 176), 13, bold=True)
        y = side.y + 202
        upcoming = sorted(k for k in notes if k >= today.isoformat())[:6]
        if not upcoming:
            ui.text(s, T("cal_none"), (side.x + 16, y), 12, C["sub"])
        for k in upcoming:
            d = datetime.date.fromisoformat(k)
            ui.text(s, f"{d.day} {lang.month_name(d.month)[:3]}", (side.x + 16, y), 12, C["accent"], True)
            ui.text(s, notes[k], (side.x + 76, y), 12, maxw=side_w - 92)
            y += 24
