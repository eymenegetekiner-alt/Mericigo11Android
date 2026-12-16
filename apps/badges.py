"""Achievements (Başarımlar): badges, rarity, rewards. Stored in __badges__."""
import time
import pygame
from apps.base import App
from lang import T
from system import ui, badges


def medal(s, center, r, color, locked):
    if locked:
        color = (150, 150, 155)
    x, y = center
    rib = ui.mix(color, (0, 0, 0), 0.3)
    # V-shaped ribbon above the medal
    pygame.draw.polygon(s, rib, [(x - r * 0.75, y - r - 16), (x - r * 0.25, y - r - 16), (x + r * 0.15, y - r + 8), (x - r * 0.35, y - r + 8)])
    pygame.draw.polygon(s, ui.mix(rib, (255, 255, 255), 0.15), [(x + r * 0.75, y - r - 16), (x + r * 0.25, y - r - 16), (x - r * 0.15, y - r + 8), (x + r * 0.35, y - r + 8)])
    pygame.draw.circle(s, color, center, r)
    pygame.draw.circle(s, ui.mix(color, (255, 255, 255), 0.35), center, r - 5, 3)
    if locked:
        pygame.draw.rect(s, (90, 90, 95), (center[0] - 8, center[1] - 2, 16, 12), border_radius=2)
        pygame.draw.arc(s, (90, 90, 95), (center[0] - 6, center[1] - 12, 12, 16), 0, 3.15, 3)
    else:
        pts = []
        import math
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r * 0.5 if i % 2 == 0 else r * 0.22
            pts.append((center[0] + math.cos(a) * rr, center[1] + math.sin(a) * rr))
        pygame.draw.polygon(s, (255, 255, 255), pts)


class BadgesApp(App):
    app_id = "badges"
    size = (760, 540)
    min_size = (620, 460)
    single_instance = True

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.scroll = 0

    def on_event(self, ev):
        if ev.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, self.scroll - ev.y * 60)

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        allb = badges.visible()            # the secret OWNER badge is never listed
        got = [b for b in allb if badges.has(b)]
        ui.text(s, T("app_badges"), (24, 18), 24, bold=True)
        ui.text(s, T("bd_progress", n=len(got), total=len(allb)), (24, 54), 13, C["sub"])
        bar = pygame.Rect(24, 76, w - 48, 8)
        ui.rrect(s, C["border"], bar, 4)
        ui.rrect(s, (220, 170, 30), (bar.x, bar.y, int(bar.w * len(got) / max(1, len(allb))), bar.h), 4)
        area = pygame.Rect(0, 96, w, h - 96 - 30)
        rowh = 100
        content = len(allb) * rowh
        self.scroll = max(0, min(self.scroll, max(0, content - area.h)))
        clip = s.get_clip()
        s.set_clip(area)
        y = area.y + 4 - self.scroll
        for bid in allb:
            if y > area.bottom or y + rowh < area.y:
                y += rowh
                continue
            rar = badges.rarity(bid)
            col = badges.RARITY_COLOR.get(rar, (120, 120, 120))
            ok = bid in got
            r = pygame.Rect(24, y, w - 48, 92)
            ui.rrect(s, C["panel"], r, 8)
            ui.rrect(s, col if ok else C["border"], r, 8, 2 if ok else 1)
            medal(s, (r.x + 48, r.centery + 6), 26, col, not ok)
            tag = T("bd_rarity_" + rar)
            tw = ui.text_w(tag, 11, True) + 16
            ui.rrect(s, col, (r.x + 92, r.y + 12, tw, 20), 10)
            ui.text(s, tag, (r.x + 92 + tw // 2, r.y + 22), 11, (255, 255, 255), True, "center")
            ui.text(s, badges.title(bid), (r.x + 100 + tw, r.y + 12), 15, bold=True, maxw=r.w - tw - 260)
            ui.text(s, badges.how(bid), (r.x + 92, r.y + 40), 12, C["sub"], maxw=r.w - 110)
            rw = badges.reward(bid)
            if rw:
                ui.text(s, T("bd_reward") + ": " + rw, (r.x + 92, r.y + 62), 12, (16, 140, 60) if ok else C["sub"], maxw=r.w - 110)
            when = badges.unlocked_at(bid) if ok else None
            ui.text(s, time.strftime("%d.%m.%Y %H:%M", time.localtime(when)) if when else T("bd_locked"),
                    (r.right - 14, r.y + 14), 11, C["sub"], anchor="topright")
            y += rowh
        s.set_clip(clip)
        ui.scrollbar(s, (w - 10, area.y, 5, area.h), self.scroll, content, area.h)
        ui.text(s, T("bd_folder"), (24, h - 22), 11, C["sub"])
