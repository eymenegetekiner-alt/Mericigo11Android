"""Vector-drawn icons for apps and files (no image files needed)."""
import math
import pygame

COLORS = {
    "explorer": (240, 180, 30), "browser": (0, 120, 215), "settings": (90, 100, 115),
    "calculator": (60, 70, 85), "notepad": (40, 150, 200), "paint": (230, 90, 60),
    "clock": (20, 110, 190), "calendar": (0, 140, 110), "music": (215, 50, 110),
    "snake": (60, 160, 60), "minesweeper": (110, 120, 135), "tictactoe": (140, 70, 200),
    "taskmgr": (30, 130, 90), "terminal": (30, 30, 36), "weather": (30, 150, 230),
    "installer": (0, 100, 180), "antivirus": (16, 120, 70), "badges": (200, 150, 20), "breakout": (60, 50, 120),
    "photos": (0, 150, 170),
}

_cache = {}
WHITE = (255, 255, 255)


def _tile(color, s):
    key = ("tile", color, s)
    t = _cache.get(key)
    if t is None:
        t = pygame.Surface((s, s), pygame.SRCALPHA)
        top = tuple(min(255, c + 45) for c in color)
        for y in range(s):
            k = y / max(1, s - 1)
            col = tuple(int(top[i] + (color[i] - top[i]) * k) for i in range(3))
            pygame.draw.line(t, col, (0, y), (s, y))
        mask = pygame.Surface((s, s), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, s, s), border_radius=max(3, s // 5))
        t.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        _cache[key] = t
    return t


def _glyph(g, app_id, s, bg):
    """Draw a white glyph for app_id onto g (size s x s)."""
    u = s / 48.0
    W_ = WHITE

    def P(x, y):
        return (int(x * u), int(y * u))

    def L(w):
        return max(1, int(w * u))

    if app_id == "explorer":
        pygame.draw.polygon(g, (255, 236, 170), [P(9, 14), P(20, 14), P(24, 18), P(39, 18), P(39, 36), P(9, 36)])
        pygame.draw.rect(g, (255, 250, 230), (*P(9, 21), int(30 * u), int(15 * u)), border_radius=L(2))
    elif app_id == "browser":
        c = P(24, 24)
        r = int(14 * u)
        pygame.draw.circle(g, W_, c, r, L(2.5))
        pygame.draw.ellipse(g, W_, (c[0] - r // 2, c[1] - r, r, r * 2), L(2))
        pygame.draw.line(g, W_, (c[0] - r, c[1]), (c[0] + r, c[1]), L(2))
        pygame.draw.line(g, W_, (c[0] - r + L(3), c[1] - r // 2), (c[0] + r - L(3), c[1] - r // 2), L(1.5))
        pygame.draw.line(g, W_, (c[0] - r + L(3), c[1] + r // 2), (c[0] + r - L(3), c[1] + r // 2), L(1.5))
    elif app_id == "settings":
        c = P(24, 24)
        for i in range(8):
            a = i * math.pi / 4
            pts = []
            for da, rr in ((-0.22, 10), (0.22, 10), (0.16, 15), (-0.16, 15)):
                pts.append((c[0] + math.cos(a + da) * rr * u, c[1] + math.sin(a + da) * rr * u))
            pygame.draw.polygon(g, W_, pts)
        pygame.draw.circle(g, W_, c, int(11 * u))
        pygame.draw.circle(g, bg, c, int(5 * u))
    elif app_id == "calculator":
        pygame.draw.rect(g, W_, (*P(13, 8), int(22 * u), int(32 * u)), L(2), border_radius=L(3))
        pygame.draw.rect(g, W_, (*P(17, 12), int(14 * u), int(7 * u)), border_radius=L(1))
        for j in range(3):
            for i in range(3):
                pygame.draw.circle(g, W_, P(18 + i * 6, 24 + j * 5.5), L(1.8))
    elif app_id == "notepad":
        pygame.draw.rect(g, W_, (*P(12, 8), int(24 * u), int(32 * u)), border_radius=L(2))
        for k in range(5):
            pygame.draw.line(g, bg, P(16, 15 + k * 5), P(32 if k % 2 == 0 else 27, 15 + k * 5), L(1.6))
    elif app_id == "paint":
        pygame.draw.ellipse(g, W_, (*P(8, 10), int(32 * u), int(28 * u)))
        pygame.draw.circle(g, bg, P(28, 30), int(4 * u))
        for (x, y), col in zip([(16, 18), (23, 15), (31, 18), (15, 26)], [(230, 40, 40), (40, 160, 230), (250, 200, 30), (60, 180, 80)]):
            pygame.draw.circle(g, col, P(x, y), int(3.2 * u))
    elif app_id == "clock":
        c = P(24, 24)
        pygame.draw.circle(g, W_, c, int(15 * u), L(2.5))
        pygame.draw.line(g, W_, c, P(24, 14), L(2.5))
        pygame.draw.line(g, W_, c, P(31, 27), L(2.5))
        pygame.draw.circle(g, W_, c, L(2))
    elif app_id == "calendar":
        pygame.draw.rect(g, W_, (*P(10, 11), int(28 * u), int(27 * u)), border_radius=L(3))
        pygame.draw.rect(g, (255, 210, 210), (*P(10, 11), int(28 * u), int(7 * u)), border_top_left_radius=L(3), border_top_right_radius=L(3))
        for j in range(3):
            for i in range(4):
                pygame.draw.rect(g, bg, (*P(13.5 + i * 5.7, 21 + j * 5.2), L(3), L(3)))
    elif app_id == "photos":
        pygame.draw.rect(g, W_, (*P(9, 12), int(30 * u), int(24 * u)), L(2.5), border_radius=L(3))
        pygame.draw.circle(g, W_, P(31, 19), L(3))
        pygame.draw.polygon(g, W_, [P(11, 34), P(20, 22), P(27, 30), P(31, 26), P(37, 34)])
    elif app_id == "music":
        pygame.draw.line(g, W_, P(20, 12), P(20, 32), L(2.5))
        pygame.draw.line(g, W_, P(34, 9), P(34, 29), L(2.5))
        pygame.draw.polygon(g, W_, [P(19, 11), P(35, 7), P(35, 13), P(19, 17)])
        pygame.draw.ellipse(g, W_, (*P(12, 29), int(10 * u), int(7 * u)))
        pygame.draw.ellipse(g, W_, (*P(26, 26), int(10 * u), int(7 * u)))
    elif app_id == "snake":
        pts = [P(10, 34), P(16, 34), P(16, 24), P(30, 24), P(30, 14), P(38, 14)]
        pygame.draw.lines(g, W_, False, pts, L(5))
        for p in pts[1:-1]:
            pygame.draw.circle(g, W_, p, L(2.4))
        pygame.draw.circle(g, (255, 90, 90), P(38, 33), L(3.2))
    elif app_id == "minesweeper":
        c = P(24, 25)
        for i in range(8):
            a = i * math.pi / 4
            pygame.draw.line(g, W_, c, (c[0] + math.cos(a) * 14 * u, c[1] + math.sin(a) * 14 * u), L(2.5))
        pygame.draw.circle(g, (25, 25, 30), c, int(10 * u))
        pygame.draw.circle(g, W_, P(21, 22), L(2.5))
    elif app_id == "tictactoe":
        for k in (19, 29):
            pygame.draw.line(g, W_, P(k, 9), P(k, 39), L(2))
            pygame.draw.line(g, W_, P(9, k), P(39, k), L(2))
        pygame.draw.line(g, W_, P(11, 11), P(17, 17), L(2.2))
        pygame.draw.line(g, W_, P(17, 11), P(11, 17), L(2.2))
        pygame.draw.circle(g, W_, P(24, 24), L(3.2), L(2))
        pygame.draw.circle(g, W_, P(34, 34), L(3.2), L(2))
    elif app_id == "taskmgr":
        pygame.draw.rect(g, W_, (*P(9, 10), int(30 * u), int(28 * u)), L(2), border_radius=L(3))
        pygame.draw.lines(g, W_, False, [P(12, 30), P(18, 30), P(22, 18), P(27, 34), P(31, 24), P(36, 24)], L(2.4))
    elif app_id == "terminal":
        pygame.draw.lines(g, (120, 220, 120), False, [P(12, 16), P(20, 24), P(12, 32)], L(3))
        pygame.draw.line(g, W_, P(23, 33), P(36, 33), L(3))
    elif app_id == "weather":
        pygame.draw.circle(g, (255, 215, 60), P(19, 19), int(8 * u))
        for i in range(8):
            a = i * math.pi / 4
            pygame.draw.line(g, (255, 215, 60), (19 * u + math.cos(a) * 11 * u, 19 * u + math.sin(a) * 11 * u),
                             (19 * u + math.cos(a) * 14 * u, 19 * u + math.sin(a) * 14 * u), L(2))
        for (x, y, r) in ((24, 31, 7), (32, 28, 8), (38, 32, 6)):
            pygame.draw.circle(g, W_, P(x, y), int(r * u))
        pygame.draw.rect(g, W_, (*P(20, 31), int(22 * u), int(7 * u)), border_radius=L(3))
    elif app_id == "installer":
        pygame.draw.rect(g, W_, (*P(10, 22), int(28 * u), int(17 * u)), border_radius=L(2))
        pygame.draw.line(g, W_, P(24, 7), P(24, 22), L(3))
        pygame.draw.polygon(g, W_, [P(17, 16), P(31, 16), P(24, 24)])
        pygame.draw.line(g, bg, P(10, 28), P(38, 28), L(1.5))
    elif app_id == "badges":
        pygame.draw.polygon(g, W_, [P(14, 10), P(34, 10), P(32, 22), P(24, 28), P(16, 22)])
        pygame.draw.arc(g, W_, (*P(8, 11), int(8 * u), int(10 * u)), 1.5, 4.7, L(2.5))
        pygame.draw.arc(g, W_, (*P(32, 11), int(8 * u), int(10 * u)), -1.6, 1.6, L(2.5))
        pygame.draw.rect(g, W_, (*P(22, 27), int(4 * u), int(6 * u)))
        pygame.draw.rect(g, W_, (*P(16, 33), int(16 * u), int(5 * u)), border_radius=L(1.5))
    elif app_id == "breakout":
        cols = [(255, 90, 90), (255, 200, 60), (90, 220, 120)]
        for j in range(3):
            for i in range(4):
                pygame.draw.rect(g, cols[j], (*P(9 + i * 7.8, 10 + j * 5.5), int(6.6 * u), int(4.2 * u)), border_radius=L(1))
        pygame.draw.circle(g, W_, P(27, 30), L(3))
        pygame.draw.rect(g, W_, (*P(16, 36), int(16 * u), int(3.5 * u)), border_radius=L(1.5))
    elif app_id == "antivirus":
        pts = [P(24, 8), P(37, 13), P(36, 26), P(24, 40), P(12, 26), P(11, 13)]
        pygame.draw.polygon(g, W_, pts)
        pygame.draw.lines(g, bg, False, [P(18, 24), P(22.5, 29), P(31, 19)], L(3))
    elif app_id.startswith("v:"):
        # fake virus: a skull
        pygame.draw.circle(g, W_, P(24, 21), int(12 * u))
        pygame.draw.rect(g, W_, (*P(17, 27), int(14 * u), int(10 * u)), border_radius=L(2))
        for ex in (19.5, 28.5):
            pygame.draw.circle(g, bg, P(ex, 21), int(3.6 * u))
        pygame.draw.polygon(g, bg, [P(24, 25), P(22.3, 28.5), P(25.7, 28.5)])
        for tx in (20, 24, 28):
            pygame.draw.line(g, bg, P(tx, 31), P(tx, 37), L(1.4))
    elif app_id == "error":
        pygame.draw.circle(g, W_, P(24, 24), int(14 * u))
        pygame.draw.line(g, bg, P(18, 18), P(30, 30), L(4))
        pygame.draw.line(g, bg, P(30, 18), P(18, 30), L(4))
    else:
        pygame.draw.rect(g, W_, (*P(12, 12), int(24 * u), int(24 * u)), L(2), border_radius=L(3))


VIRUS_COLORS = {"tunnel": (110, 0, 150), "melt": (190, 70, 0), "invert": (40, 40, 170), "glitch": (0, 140, 110),
                "icons": (170, 20, 20), "shake": (150, 110, 0), "popup": (200, 40, 60), "rename": (90, 90, 100),
                "locker": (120, 0, 0), "prank": (220, 120, 0), "cat": (210, 100, 150),
                "sallewin": (0, 90, 200)}


def app_icon(app_id, s):
    key = ("app", app_id, s)
    img = _cache.get(key)
    if img is None:
        color = COLORS.get(app_id) or (VIRUS_COLORS.get(app_id[2:], (130, 0, 0)) if app_id.startswith("v:") else None) \
            or ((200, 30, 30) if app_id == "error" else (80, 80, 90))
        img = _tile(color, s).copy()
        _glyph(img, app_id, s, color)
        _cache[key] = img
    return img


def draw_app(surf, app_id, pos, s=40, anchor="topleft"):
    img = app_icon(app_id, s)
    r = img.get_rect(**{anchor: pos})
    surf.blit(img, r)
    return r


REAL_KIND = {}


def real_kind(name):
    e = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if e in ("mp3", "mp2", "ogg", "wav", "flac", "oga", "opus", "m4a", "aac"):
        return "audio", "music"
    if e in ("png", "jpg", "jpeg", "gif", "bmp", "webp", "tga"):
        return "image", "photos"
    if e in ("mp4", "webm", "mkv", "mov", "avi"):
        return "video", "browser"
    if e in ("exe", "msi", "bat", "cmd", "com", "scr", "ps1", "vbs", "jar", "apk"):
        return "program", None
    return "doc", None


def file_icon(f, s):
    ftype = f.get("type")
    if ftype == "real":
        kind, app = real_kind(f.get("name", ""))
        key = ("realfile", kind, s)
        img = _cache.get(key)
        if img is None:
            img = pygame.Surface((s, s), pygame.SRCALPHA)
            u = s / 48.0
            pts = [(10 * u, 5 * u), (30 * u, 5 * u), (40 * u, 15 * u), (40 * u, 43 * u), (10 * u, 43 * u)]
            pygame.draw.polygon(img, (255, 255, 255), pts)
            pygame.draw.polygon(img, (150, 155, 165), pts, max(1, int(1.5 * u)))
            pygame.draw.polygon(img, (200, 205, 215), [(30 * u, 5 * u), (30 * u, 15 * u), (40 * u, 15 * u)])
            if kind == "program":
                pygame.draw.rect(img, (110, 110, 120), (int(14 * u), int(20 * u), int(22 * u), int(16 * u)), border_radius=int(2 * u))
                pygame.draw.line(img, (220, 40, 40), (16 * u, 22 * u), (34 * u, 34 * u), max(2, int(3 * u)))
                pygame.draw.line(img, (220, 40, 40), (34 * u, 22 * u), (16 * u, 34 * u), max(2, int(3 * u)))
            elif app:
                small = app_icon(app, int(22 * u))
                img.blit(small, (int(14 * u), int(17 * u)))
            else:
                for k in range(5):
                    pygame.draw.line(img, (120, 140, 170), (15 * u, (20 + k * 4.5) * u), ((35 if k % 2 == 0 else 29) * u, (20 + k * 4.5) * u), max(1, int(1.3 * u)))
            _cache[key] = img
        return img
    key = ("file", ftype, f.get("app"), s)
    img = _cache.get(key)
    if img is None:
        img = pygame.Surface((s, s), pygame.SRCALPHA)
        u = s / 48.0
        if ftype == "exe":
            # installer-package look with the app's small icon on top
            pygame.draw.rect(img, (225, 230, 240), (int(6 * u), int(10 * u), int(36 * u), int(32 * u)), border_radius=int(4 * u))
            pygame.draw.rect(img, (150, 160, 180), (int(6 * u), int(10 * u), int(36 * u), int(32 * u)), max(1, int(1.5 * u)), border_radius=int(4 * u))
            pygame.draw.rect(img, (0, 103, 192), (int(6 * u), int(10 * u), int(36 * u), int(7 * u)), border_top_left_radius=int(4 * u), border_top_right_radius=int(4 * u))
            small = app_icon(f.get("app") or "installer", int(22 * u))
            img.blit(small, (int(13 * u), int(19 * u)))
        else:
            pts = [(10 * u, 5 * u), (30 * u, 5 * u), (40 * u, 15 * u), (40 * u, 43 * u), (10 * u, 43 * u)]
            pygame.draw.polygon(img, (255, 255, 255), pts)
            pygame.draw.polygon(img, (150, 155, 165), pts, max(1, int(1.5 * u)))
            pygame.draw.polygon(img, (200, 205, 215), [(30 * u, 5 * u), (30 * u, 15 * u), (40 * u, 15 * u)])
            for k in range(5):
                pygame.draw.line(img, (120, 140, 170), (15 * u, (20 + k * 4.5) * u), ((35 if k % 2 == 0 else 29) * u, (20 + k * 4.5) * u), max(1, int(1.3 * u)))
        _cache[key] = img
    return img


def folder_icon(s):
    key = ("folder", s)
    img = _cache.get(key)
    if img is None:
        img = pygame.Surface((s, s), pygame.SRCALPHA)
        u = s / 48.0
        pygame.draw.polygon(img, (230, 170, 30), [(4 * u, 10 * u), (18 * u, 10 * u), (22 * u, 14 * u), (44 * u, 14 * u), (44 * u, 40 * u), (4 * u, 40 * u)])
        pygame.draw.rect(img, (255, 205, 70), (int(4 * u), int(18 * u), int(40 * u), int(22 * u)), border_radius=int(3 * u))
        _cache[key] = img
    return img


def special_folder_icon(name, s):
    """Folder icon with a small badge for Desktop / Documents / Downloads."""
    key = ("sfolder", name, s)
    img = _cache.get(key)
    if img is None:
        img = folder_icon(s).copy()
        u = s / 48.0
        cx, cy = int(24 * u), int(29 * u)
        col = (40, 100, 200)
        if name == "Downloads":
            pygame.draw.line(img, col, (cx, cy - 7 * u), (cx, cy + 3 * u), max(1, int(2.5 * u)))
            pygame.draw.polygon(img, col, [(cx - 5 * u, cy), (cx + 5 * u, cy), (cx, cy + 6 * u)])
        elif name == "Documents":
            pygame.draw.rect(img, (255, 255, 255), (cx - 6 * u, cy - 7 * u, 12 * u, 14 * u))
            for k in range(3):
                pygame.draw.line(img, col, (cx - 4 * u, cy - 4 * u + k * 4 * u), (cx + 4 * u, cy - 4 * u + k * 4 * u), max(1, int(u)))
        elif name == "Desktop":
            pygame.draw.rect(img, col, (cx - 8 * u, cy - 6 * u, 16 * u, 10 * u), border_radius=max(1, int(u)))
            pygame.draw.line(img, col, (cx, cy + 4 * u), (cx, cy + 7 * u), max(1, int(2 * u)))
        _cache[key] = img
    return img


def draw_glyph_line(surf, kind, rect, color, width=1):
    """Tiny line icons used in chrome: minimize, maximize, close, back, etc."""
    r = pygame.Rect(rect)
    cx, cy = r.center
    if kind == "min":
        pygame.draw.line(surf, color, (cx - 5, cy), (cx + 5, cy), width)
    elif kind == "max":
        pygame.draw.rect(surf, color, (cx - 5, cy - 5, 10, 10), width, border_radius=2)
    elif kind == "restore":
        pygame.draw.rect(surf, color, (cx - 5, cy - 3, 8, 8), width, border_radius=1)
        pygame.draw.lines(surf, color, False, [(cx - 3, cy - 5), (cx + 5, cy - 5), (cx + 5, cy + 3)], width)
    elif kind == "close":
        pygame.draw.line(surf, color, (cx - 5, cy - 5), (cx + 5, cy + 5), width)
        pygame.draw.line(surf, color, (cx + 5, cy - 5), (cx - 5, cy + 5), width)
    elif kind == "back":
        pygame.draw.lines(surf, color, False, [(cx + 2, cy - 6), (cx - 4, cy), (cx + 2, cy + 6)], 2)
        pygame.draw.line(surf, color, (cx - 4, cy), (cx + 6, cy), 2)
    elif kind == "fwd":
        pygame.draw.lines(surf, color, False, [(cx - 2, cy - 6), (cx + 4, cy), (cx - 2, cy + 6)], 2)
        pygame.draw.line(surf, color, (cx + 4, cy), (cx - 6, cy), 2)
    elif kind == "reload":
        pygame.draw.arc(surf, color, (cx - 6, cy - 6, 12, 12), 0.6, 5.6, 2)
        pygame.draw.polygon(surf, color, [(cx + 6, cy - 7), (cx + 7, cy - 1), (cx + 1, cy - 2)])
    elif kind == "home":
        pygame.draw.lines(surf, color, False, [(cx - 7, cy), (cx, cy - 7), (cx + 7, cy)], 2)
        pygame.draw.rect(surf, color, (cx - 5, cy - 1, 10, 8), 2)
    elif kind == "power":
        pygame.draw.arc(surf, color, (cx - 7, cy - 6, 14, 14), 2.1, 7.3, 2)
        pygame.draw.line(surf, color, (cx, cy - 8), (cx, cy), 2)
    elif kind == "lock":
        pygame.draw.rect(surf, color, (cx - 6, cy - 1, 12, 9), border_radius=2)
        pygame.draw.arc(surf, color, (cx - 4, cy - 8, 8, 12), 0, math.pi, 2)
    elif kind == "restart":
        pygame.draw.arc(surf, color, (cx - 7, cy - 7, 14, 14), 0.3, 5.3, 2)
        pygame.draw.polygon(surf, color, [(cx + 7, cy - 6), (cx + 8, cy + 1), (cx + 2, cy - 1)])
    elif kind == "search":
        pygame.draw.circle(surf, color, (cx - 2, cy - 2), 6, 2)
        pygame.draw.line(surf, color, (cx + 2, cy + 2), (cx + 7, cy + 7), 2)
    elif kind == "download":
        pygame.draw.line(surf, color, (cx, cy - 7), (cx, cy + 3), 2)
        pygame.draw.lines(surf, color, False, [(cx - 5, cy - 2), (cx, cy + 3), (cx + 5, cy - 2)], 2)
        pygame.draw.line(surf, color, (cx - 7, cy + 7), (cx + 7, cy + 7), 2)
    elif kind == "wifi":
        for i, rr in enumerate((10, 6)):
            pygame.draw.arc(surf, color, (cx - rr, cy - rr + 3, rr * 2, rr * 2), math.pi * 0.25, math.pi * 0.75, 2)
        pygame.draw.circle(surf, color, (cx, cy + 4), 2)
    elif kind == "volume":
        pygame.draw.polygon(surf, color, [(cx - 7, cy - 3), (cx - 3, cy - 3), (cx + 2, cy - 7), (cx + 2, cy + 7), (cx - 3, cy + 3), (cx - 7, cy + 3)])
        pygame.draw.arc(surf, color, (cx - 2, cy - 5, 10, 10), -1.0, 1.0, 2)
    elif kind == "bell":
        pygame.draw.arc(surf, color, (cx - 6, cy - 7, 12, 14), 0, math.pi, 2)
        pygame.draw.line(surf, color, (cx - 6, cy), (cx - 6, cy + 3), 2)
        pygame.draw.line(surf, color, (cx + 6, cy), (cx + 6, cy + 3), 2)
        pygame.draw.line(surf, color, (cx - 8, cy + 4), (cx + 8, cy + 4), 2)
        pygame.draw.circle(surf, color, (cx, cy + 7), 2)
    elif kind == "arrow":
        pygame.draw.line(surf, color, (cx - 7, cy), (cx + 6, cy), 2)
        pygame.draw.lines(surf, color, False, [(cx + 1, cy - 5), (cx + 6, cy), (cx + 1, cy + 5)], 2)
    elif kind == "plus":
        pygame.draw.line(surf, color, (cx - 6, cy), (cx + 6, cy), 2)
        pygame.draw.line(surf, color, (cx, cy - 6), (cx, cy + 6), 2)
    elif kind == "trash":
        pygame.draw.rect(surf, color, (cx - 5, cy - 4, 10, 11), 2, border_radius=1)
        pygame.draw.line(surf, color, (cx - 7, cy - 5), (cx + 7, cy - 5), 2)
        pygame.draw.line(surf, color, (cx - 2, cy - 7), (cx + 2, cy - 7), 2)
    elif kind == "play":
        pygame.draw.polygon(surf, color, [(cx - 5, cy - 7), (cx + 7, cy), (cx - 5, cy + 7)])
    elif kind == "pause":
        pygame.draw.rect(surf, color, (cx - 6, cy - 7, 4, 14))
        pygame.draw.rect(surf, color, (cx + 2, cy - 7, 4, 14))
    elif kind == "next":
        pygame.draw.polygon(surf, color, [(cx - 6, cy - 6), (cx + 3, cy), (cx - 6, cy + 6)])
        pygame.draw.rect(surf, color, (cx + 4, cy - 6, 3, 12))
    elif kind == "prev":
        pygame.draw.polygon(surf, color, [(cx + 6, cy - 6), (cx - 3, cy), (cx + 6, cy + 6)])
        pygame.draw.rect(surf, color, (cx - 7, cy - 6, 3, 12))
    elif kind == "check":
        pygame.draw.lines(surf, color, False, [(cx - 6, cy), (cx - 2, cy + 4), (cx + 6, cy - 5)], 2)
    elif kind in ("fullscreen", "exitfs"):
        d = 7
        L = 4
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            px, py = cx + sx * d, cy + sy * d
            if kind == "fullscreen":   # corners pointing outwards
                pygame.draw.line(surf, color, (px, py), (px - sx * L, py), 2)
                pygame.draw.line(surf, color, (px, py), (px, py - sy * L), 2)
            else:                      # corners pointing inwards
                qx, qy = cx + sx * 3, cy + sy * 3
                pygame.draw.line(surf, color, (qx, qy), (qx + sx * L, qy), 2)
                pygame.draw.line(surf, color, (qx, qy), (qx, qy + sy * L), 2)
    elif kind == "star":
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = 8 if i % 2 == 0 else 3.5
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        pygame.draw.polygon(surf, color, pts, 0 if width > 1 else 1)


def warning_icon(s):
    key = ("warning", s)
    img = _cache.get(key)
    if img is None:
        img = pygame.Surface((s, s), pygame.SRCALPHA)
        u = s / 32.0
        pygame.draw.polygon(img, (255, 200, 0), [(16 * u, 2 * u), (31 * u, 29 * u), (1 * u, 29 * u)])
        pygame.draw.polygon(img, (120, 80, 0), [(16 * u, 2 * u), (31 * u, 29 * u), (1 * u, 29 * u)], max(1, int(u)))
        pygame.draw.rect(img, (20, 20, 20), (14.5 * u, 10 * u, 3 * u, 11 * u))
        pygame.draw.rect(img, (20, 20, 20), (14.5 * u, 23 * u, 3 * u, 3 * u))
        _cache[key] = img
    return img


def error_icon(s):
    key = ("erroricon", s)
    img = _cache.get(key)
    if img is None:
        img = pygame.Surface((s, s), pygame.SRCALPHA)
        c = s // 2
        pygame.draw.circle(img, (220, 30, 30), (c, c), c - 1)
        pygame.draw.circle(img, (140, 0, 0), (c, c), c - 1, max(1, s // 24))
        d = s // 4
        pygame.draw.line(img, (255, 255, 255), (c - d, c - d), (c + d, c + d), max(2, s // 9))
        pygame.draw.line(img, (255, 255, 255), (c + d, c - d), (c - d, c + d), max(2, s // 9))
        _cache[key] = img
    return img


def skull(surf, center, size, color):
    """Small skull used for danger levels on virus.store."""
    x, y = center
    r = size // 2
    pygame.draw.circle(surf, color, (x, y - r // 4), r)
    pygame.draw.rect(surf, color, (x - r * 2 // 3, y, r * 4 // 3, r * 2 // 3), border_radius=2)
    for ex in (-r // 2.4, r // 2.4):
        pygame.draw.circle(surf, (10, 10, 12), (int(x + ex), y - r // 4), max(1, r // 3))
