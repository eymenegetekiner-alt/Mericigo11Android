"""Weather app with fake (deterministic) data."""
import datetime
import math
import random
import pygame
from apps.base import App
from lang import T
import lang
from system import ui

CITIES = [("İstanbul", 15), ("Ankara", 9), ("İzmir", 17), ("Antalya", 19), ("Trabzon", 12),
          ("London", 8), ("New York", 6), ("Tokyo", 11), ("Berlin", 5), ("Dubai", 27)]
CONDS = ["sunny", "partly", "cloudy", "rain", "storm", "snow"]


def forecast(city, base, day):
    rnd = random.Random(f"{city}-{day.isoformat()}")
    temp = base + rnd.randint(-5, 5)
    weights = [4, 4, 3, 2, 1, 1 if base < 12 else 0]
    cond = rnd.choices(CONDS, weights)[0]
    if cond == "snow" and temp > 3:
        temp = rnd.randint(-3, 2)
    return {"temp": temp, "hi": temp + rnd.randint(1, 4), "lo": temp - rnd.randint(2, 6), "cond": cond,
            "hum": rnd.randint(35, 90), "wind": rnd.randint(3, 35), "feels": temp - rnd.randint(0, 3),
            "uv": rnd.randint(0, 8), "rain": rnd.randint(0, 100) if cond in ("rain", "storm") else rnd.randint(0, 20)}


def draw_cond(s, cond, c, size):
    x, y = c
    u = size / 40

    def cloud(cx, cy, col):
        for dx, dy, r in ((-10, 3, 9), (0, -3, 12), (11, 3, 9)):
            pygame.draw.circle(s, col, (int(cx + dx * u), int(cy + dy * u)), int(r * u))
        pygame.draw.rect(s, col, (cx - 18 * u, cy + 2 * u, 36 * u, 10 * u), border_radius=int(4 * u))

    if cond in ("sunny", "partly"):
        sx, sy = (x, y) if cond == "sunny" else (x - 8 * u, y - 8 * u)
        for i in range(8):
            a = i * math.pi / 4
            pygame.draw.line(s, (255, 196, 30), (sx + math.cos(a) * 14 * u, sy + math.sin(a) * 14 * u),
                             (sx + math.cos(a) * 19 * u, sy + math.sin(a) * 19 * u), max(1, int(2.5 * u)))
        pygame.draw.circle(s, (255, 205, 40), (int(sx), int(sy)), int(10 * u))
        if cond == "partly":
            cloud(x + 5 * u, y + 6 * u, (235, 240, 248))
    else:
        col = (200, 208, 220) if cond in ("cloudy", "snow") else (150, 160, 178)
        cloud(x, y - 4 * u, col)
        if cond == "rain":
            for dx in (-10, 0, 10):
                pygame.draw.line(s, (60, 140, 240), (x + dx * u, y + 12 * u), (x + (dx - 3) * u, y + 20 * u), max(1, int(2 * u)))
        elif cond == "storm":
            pygame.draw.polygon(s, (255, 200, 0), [(x, y + 8 * u), (x - 6 * u, y + 18 * u), (x, y + 17 * u), (x - 3 * u, y + 26 * u), (x + 7 * u, y + 13 * u), (x + 1 * u, y + 14 * u)])
        elif cond == "snow":
            for dx in (-10, 0, 10):
                pygame.draw.circle(s, (255, 255, 255), (int(x + dx * u), int(y + 17 * u)), max(1, int(2.5 * u)))
                pygame.draw.circle(s, (170, 190, 220), (int(x + dx * u), int(y + 17 * u)), max(1, int(2.5 * u)), 1)


class WeatherApp(App):
    app_id = "weather"
    size = (900, 560)
    min_size = (720, 480)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.city = 0 if shell.data.get("region", "TR") == "TR" else 5

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        name, base = CITIES[self.city]
        today = datetime.date.today()
        cur = forecast(name, base, today)
        # sidebar
        side = 200
        pygame.draw.rect(s, C["bg"], (0, 0, side, h))
        ui.text(s, T("we_cities"), (16, 14), 14, bold=True)
        for i, (cn, cb) in enumerate(CITIES):
            r = pygame.Rect(8, 42 + i * 38, side - 16, 34)
            if i == self.city:
                ui.rrect(s, C["sel"], r, 5)
            elif r.collidepoint(self.mouse):
                ui.rrect(s, C["hover"], r, 5)
            f = forecast(cn, cb, today)
            ui.text(s, cn, (r.x + 10, r.centery), 13, anchor="midleft")
            ui.text(s, f"{f['temp']}°", (r.right - 10, r.centery), 13, C["sub"], anchor="midright")
            self.hits.add(r, lambda k=i: setattr(self, "city", k))
        # hero
        hx = side + 20
        hw = w - hx - 20
        hero = pygame.Rect(hx, 16, hw, 190)
        top_col = {"sunny": (40, 140, 230), "partly": (70, 140, 210), "cloudy": (110, 130, 155),
                   "rain": (70, 90, 130), "storm": (50, 55, 85), "snow": (140, 170, 210)}[cur["cond"]]
        for i in range(hero.h):
            pygame.draw.line(s, ui.mix(top_col, (20, 40, 80), i / hero.h * 0.6), (hero.x, hero.y + i), (hero.right, hero.y + i))
        mask = ui.round_mask(hero.size, 12)
        sub = s.subsurface(hero)
        tmp = sub.copy().convert_alpha()
        tmp.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        pygame.draw.rect(s, C["win"], hero)
        s.blit(tmp, hero.topleft)
        ui.text(s, name, (hero.x + 24, hero.y + 18), 22, (255, 255, 255), True)
        ui.text(s, lang.fmt_date_long(today.timetuple()), (hero.x + 24, hero.y + 50), 13, (220, 230, 245))
        draw_cond(s, cur["cond"], (hero.x + 80, hero.y + 120), 70)
        ui.text(s, f"{cur['temp']}°C", (hero.x + 150, hero.y + 82), 56, (255, 255, 255), True)
        ui.text(s, T("we_" + cur["cond"]), (hero.x + 154, hero.y + 150), 16, (230, 238, 250))
        dx = hero.right - 230
        for i, (k, v) in enumerate(((T("we_feels"), f"{cur['feels']}°"), (T("we_humidity"), f"%{cur['hum']}" if lang.current() == "tr" else f"{cur['hum']}%"),
                                    (T("we_wind"), f"{cur['wind']} km/h"), (T("we_rain"), f"%{cur['rain']}" if lang.current() == "tr" else f"{cur['rain']}%"))):
            ui.text(s, k, (dx, hero.y + 30 + i * 36), 12, (215, 225, 240))
            ui.text(s, v, (hero.right - 24, hero.y + 30 + i * 36), 14, (255, 255, 255), True, "topright")
        # hourly chart
        ch = pygame.Rect(hx, hero.bottom + 14, hw, 120)
        ui.rrect(s, C["panel"], ch, 10)
        ui.text(s, T("we_hourly"), (ch.x + 16, ch.y + 10), 13, bold=True)
        rnd = random.Random(f"{name}-{today}-h")
        temps = [cur["temp"] + int(3 * math.sin((hr - 9) / 24 * 2 * math.pi)) + rnd.randint(-1, 1) for hr in range(0, 24, 3)]
        lo, hi = min(temps) - 1, max(temps) + 1
        g = pygame.Rect(ch.x + 30, ch.y + 40, ch.w - 60, 50)
        pts = [(g.x + i * g.w / (len(temps) - 1), g.bottom - (t - lo) / (hi - lo) * g.h) for i, t in enumerate(temps)]
        pygame.draw.lines(s, (255, 160, 40), False, pts, 3)
        for i, (p, t) in enumerate(zip(pts, temps)):
            pygame.draw.circle(s, (255, 160, 40), (int(p[0]), int(p[1])), 4)
            ui.text(s, f"{t}°", (p[0], p[1] - 8), 11, anchor="midbottom")
            ui.text(s, f"{i * 3:02d}:00", (p[0], ch.bottom - 10), 11, C["sub"], anchor="midbottom")
        # 7-day
        dy = ch.bottom + 14
        dw = (hw - 6 * 8) // 7
        days = lang.days_short()
        for i in range(7):
            d = today + datetime.timedelta(days=i)
            f = forecast(name, base, d)
            r = pygame.Rect(hx + i * (dw + 8), dy, dw, h - dy - 16)
            ui.rrect(s, C["sel"] if i == 0 else C["panel"], r, 10)
            ui.text(s, T("we_today") if i == 0 else days[d.weekday()], (r.centerx, r.y + 12), 13, bold=True, anchor="midtop")
            draw_cond(s, f["cond"], (r.centerx, r.y + 62), 34)
            ui.text(s, f"{f['hi']}°", (r.centerx, r.bottom - 44), 15, bold=True, anchor="midtop")
            ui.text(s, f"{f['lo']}°", (r.centerx, r.bottom - 24), 13, C["sub"], anchor="midtop")
        ui.text(s, T("we_fake"), (w - 12, 4), 10, C["sub"], anchor="topright")
