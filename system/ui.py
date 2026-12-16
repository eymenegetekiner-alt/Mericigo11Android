"""Drawing helpers, fonts, themes and small widgets used across Mericigo 11."""
import math
import time
import pygame

W, H = 1280, 720
TASKBAR_H = 48

THEMES = {
    "light": dict(
        bg=(243, 243, 243), win=(249, 249, 249), panel=(255, 255, 255), text=(26, 26, 26),
        sub=(96, 96, 96), border=(212, 212, 212), hover=(232, 232, 232), press=(220, 220, 220),
        accent=(0, 103, 192), accent_hover=(25, 117, 197), accent_text=(255, 255, 255),
        title=(240, 240, 240), title_off=(246, 246, 246), taskbar=(238, 238, 242, 235),
        input=(255, 255, 255), menu=(249, 249, 249, 245), shadow=(0, 0, 0), sel=(204, 228, 247),
        danger=(196, 43, 28),
    ),
    "dark": dict(
        bg=(32, 32, 32), win=(39, 39, 39), panel=(45, 45, 45), text=(242, 242, 242),
        sub=(170, 170, 170), border=(68, 68, 68), hover=(58, 58, 58), press=(70, 70, 70),
        accent=(76, 194, 255), accent_hover=(98, 204, 255), accent_text=(0, 0, 0),
        title=(32, 32, 32), title_off=(40, 40, 40), taskbar=(28, 28, 30, 235),
        input=(30, 30, 30), menu=(44, 44, 44, 245), shadow=(0, 0, 0), sel=(40, 70, 100),
        danger=(232, 72, 60),
    ),
}
C = dict(THEMES["light"])
THEME = ["light"]


def set_theme(name):
    if name not in THEMES:
        name = "light"
    THEME[0] = name
    C.clear()
    C.update(THEMES[name])


def is_dark():
    return THEME[0] == "dark"


# ---------------------------------------------------------------- fonts
SANS = ["segoeui", "segoeuivariable", "selawik", "arial", "dejavusans", "liberationsans", "notosans", "freesans"]
MONO = ["consolas", "cascadiamono", "couriernew", "dejavusansmono", "liberationmono", "freemono"]
_paths = {}
_fonts = {}


def _find(names, bold):
    key = (tuple(names), bold)
    if key not in _paths:
        path = None
        for n in names:
            try:
                p = pygame.font.match_font(n, bold=bold)
            except Exception:
                p = None
            if p:
                path = p
                break
        _paths[key] = path
    return _paths[key]


def font(size, bold=False, mono=False):
    key = (size, bold, mono)
    f = _fonts.get(key)
    if f is None:
        path = _find(MONO if mono else SANS, bold)
        regular = _find(MONO if mono else SANS, False)
        try:
            f = pygame.font.Font(path, size)
        except Exception:
            f = pygame.font.Font(None, size)
        if bold and (path is None or path == regular):
            f.set_bold(True)
        _fonts[key] = f
    return f


_tcache = {}


def render(s, size=14, color=None, bold=False, mono=False):
    color = tuple(color or C["text"])
    key = (s, size, color, bold, mono)
    img = _tcache.get(key)
    if img is None:
        if len(_tcache) > 4000:
            _tcache.clear()
        img = font(size, bold, mono).render(s, True, color)
        _tcache[key] = img
    return img


def text_w(s, size=14, bold=False, mono=False):
    return font(size, bold, mono).size(s)[0]


def ellipsize(s, size, maxw, bold=False, mono=False):
    if text_w(s, size, bold, mono) <= maxw:
        return s
    while s and text_w(s + "...", size, bold, mono) > maxw:
        s = s[:-1]
    return s + "..."


def text(surf, s, pos, size=14, color=None, bold=False, anchor="topleft", mono=False, maxw=None):
    s = str(s)
    if maxw:
        s = ellipsize(s, size, maxw, bold, mono)
    img = render(s, size, color, bold, mono)
    r = img.get_rect(**{anchor: pos})
    surf.blit(img, r)
    return r


def wrap(s, size, width, bold=False):
    lines = []
    for para in str(s).split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            t = (cur + " " + w) if cur else w
            if text_w(t, size, bold) <= width:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def text_block(surf, s, pos, size, width, color=None, bold=False, line_h=None, max_lines=None):
    lines = wrap(s, size, width, bold)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = ellipsize(lines[-1] + "...", size, width, bold)
    lh = line_h or int(size * 1.4)
    x, y = pos
    for ln in lines:
        text(surf, ln, (x, y), size, color, bold)
        y += lh
    return y


# ---------------------------------------------------------------- shapes
def rrect(surf, color, rect, r=6, width=0):
    rect = pygame.Rect(rect)
    if rect.w <= 0 or rect.h <= 0:
        return
    if len(color) == 4 and color[3] < 255:
        tmp = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(tmp, color, tmp.get_rect(), width, border_radius=r)
        surf.blit(tmp, rect.topleft)
    else:
        pygame.draw.rect(surf, color[:3], rect, width, border_radius=r)


def circle(surf, color, center, radius, width=0):
    if len(color) == 4 and color[3] < 255:
        tmp = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(tmp, color, (radius + 1, radius + 1), radius, width)
        surf.blit(tmp, (center[0] - radius - 1, center[1] - radius - 1))
    else:
        pygame.draw.circle(surf, color[:3], center, radius, width)


def overlay(surf, color=(0, 0, 0, 120)):
    tmp = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    tmp.fill(color)
    surf.blit(tmp, (0, 0))


_shadow_cache = {}


def shadow(surf, rect, radius=10, spread=14, strength=70):
    rect = pygame.Rect(rect)
    key = (rect.w, rect.h, radius, spread, strength)
    img = _shadow_cache.get(key)
    if img is None:
        if len(_shadow_cache) > 60:
            _shadow_cache.clear()
        small = 4
        sw, sh = (rect.w + spread * 2) // small + 2, (rect.h + spread * 2) // small + 2
        tmp = pygame.Surface((sw, sh), pygame.SRCALPHA)
        inner = pygame.Rect(spread // small, spread // small + 1, rect.w // small, rect.h // small)
        pygame.draw.rect(tmp, (0, 0, 0, strength), inner, border_radius=max(1, radius // small))
        for _ in range(3):
            tmp = pygame.transform.smoothscale(tmp, (max(1, sw // 2), max(1, sh // 2)))
            tmp = pygame.transform.smoothscale(tmp, (sw, sh))
        img = pygame.transform.smoothscale(tmp, (rect.w + spread * 2, rect.h + spread * 2))
        _shadow_cache[key] = img
    ox, oy = rect.x - spread, rect.y - spread + 4
    iw, ih = img.get_size()
    top = spread - 4                      # window top inside the shadow image
    bot = top + rect.h                    # window bottom inside the shadow image
    pieces = ((0, 0, iw, top), (0, bot, iw, ih - bot),
              (0, top, spread, rect.h), (spread + rect.w, top, iw - spread - rect.w, rect.h))
    for (x, y, w, h) in pieces:
        if w > 0 and h > 0:
            surf.blit(img, (ox + x, oy + y), (x, y, w, h))


_mask_cache = {}


def round_mask(size, r):
    key = (size, r)
    m = _mask_cache.get(key)
    if m is None:
        if len(_mask_cache) > 40:
            _mask_cache.clear()
        m = pygame.Surface(size, pygame.SRCALPHA)
        m.fill((255, 255, 255, 0))
        pygame.draw.rect(m, (255, 255, 255, 255), m.get_rect(), border_radius=r)
        _mask_cache[key] = m
    return m


_corner_cache = {}


def blit_rounded(dst, src, pos, r):
    """Blit an opaque surface with rounded corners; only the corners use alpha."""
    w, h = src.get_size()
    x, y = pos
    if r <= 0 or w < 2 * r or h < 2 * r:
        dst.blit(src, pos)
        return
    dst.blit(src, (x, y + r), (0, r, w, h - 2 * r))
    dst.blit(src, (x + r, y), (r, 0, w - 2 * r, r))
    dst.blit(src, (x + r, y + h - r), (r, h - r, w - 2 * r, r))
    masks = _corner_cache.get(r)
    if masks is None:
        full = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        full.fill((255, 255, 255, 0))
        pygame.draw.circle(full, (255, 255, 255, 255), (r, r), r)
        masks = [full.subsurface((cx, cy, r, r)).copy() for cx, cy in ((0, 0), (r, 0), (0, r), (r, r))]
        _corner_cache[r] = masks
    for m, (cx, cy) in zip(masks, ((0, 0), (w - r, 0), (0, h - r), (w - r, h - r))):
        piece = pygame.Surface((r, r), pygame.SRCALPHA)
        piece.blit(src, (0, 0), (cx, cy, r, r))
        piece.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        dst.blit(piece, (x + cx, y + cy))


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def spinner(surf, center, radius=18, color=(255, 255, 255), t=None):
    """Windows-like ring of dots."""
    t = time.time() if t is None else t
    for i in range(5):
        ph = (t * 0.75 - i * 0.08) % 1.0
        a = ph * 2 * math.pi
        a = a + math.sin(a) * 0.6
        x = center[0] + math.cos(a - math.pi / 2) * radius
        y = center[1] + math.sin(a - math.pi / 2) * radius
        pygame.draw.circle(surf, color, (int(x), int(y)), max(2, radius // 7))


def logo(surf, center, size=60):
    """Mericigo logo: four rounded tiles with a gradient feel."""
    g = size // 12
    s = (size - g) // 2
    cols = [(0, 150, 255), (40, 190, 255), (0, 120, 230), (20, 170, 245)]
    x0, y0 = center[0] - size // 2, center[1] - size // 2
    k = 0
    for j in range(2):
        for i in range(2):
            pygame.draw.rect(surf, cols[k], (x0 + i * (s + g), y0 + j * (s + g), s, s), border_radius=max(2, size // 14))
            k += 1


def avatar(surf, center, radius, color, name):
    pygame.draw.circle(surf, color, center, radius)
    hi = mix(color, (255, 255, 255), 0.25)
    pygame.draw.circle(surf, hi, center, radius, max(1, radius // 14))
    initial = (name.strip()[:1] or "?").upper()
    if initial == "I" and name.strip()[:1] == "i":
        initial = "İ"
    text(surf, initial, center, int(radius * 1.0), (255, 255, 255), True, "center")


AVATAR_COLORS = [(0, 120, 212), (232, 17, 35), (16, 137, 62), (255, 140, 0),
                 (136, 23, 152), (0, 153, 188), (194, 57, 179), (73, 92, 104)]


# ---------------------------------------------------------------- hit registry
class Hits:
    def __init__(self):
        self.items = []

    def clear(self):
        self.items = []

    def add(self, rect, action):
        self.items.append((pygame.Rect(rect), action))

    def block(self, rect):
        self.items.append((pygame.Rect(rect), None))

    def click(self, pos):
        for rect, action in reversed(self.items):
            if rect.collidepoint(pos):
                if action:
                    action()
                return True
        return False

    def over(self, pos):
        return any(r.collidepoint(pos) and a for r, a in self.items)


def button(surf, hits, rect, label, action, mouse, style="normal", size=14, enabled=True, radius=5, bold=False):
    rect = pygame.Rect(rect)
    hov = enabled and rect.collidepoint(mouse)
    if style == "accent":
        bg = C["accent_hover"] if hov else C["accent"]
        fg = C["accent_text"]
        if not enabled:
            bg, fg = C["press"], C["sub"]
        rrect(surf, bg, rect, radius)
    elif style == "danger":
        bg = C["danger"] if not hov else mix(C["danger"], (255, 255, 255), 0.15)
        fg = (255, 255, 255)
        rrect(surf, bg, rect, radius)
    elif style == "ghost":
        fg = C["text"] if enabled else C["sub"]
        if hov:
            rrect(surf, C["hover"], rect, radius)
    else:
        bg = C["hover"] if hov else C["panel"]
        fg = C["text"] if enabled else C["sub"]
        rrect(surf, bg, rect, radius)
        rrect(surf, C["border"], rect, radius, 1)
    if label:
        text(surf, label, rect.center, size, fg, bold, "center", maxw=rect.w - 8)
    if enabled and action is not None:
        hits.add(rect, action)
    else:
        hits.block(rect)
    return rect


def toggle(surf, hits, rect, on, action, mouse, label_on="", label_off=""):
    """Windows 11 style on/off switch. rect is the switch itself (about 44x22)."""
    rect = pygame.Rect(rect)
    hov = rect.collidepoint(mouse)
    r = rect.h // 2
    if on:
        rrect(surf, C["accent_hover"] if hov else C["accent"], rect, r)
        pygame.draw.circle(surf, C["accent_text"], (rect.right - r, rect.centery), r - 5)
    else:
        rrect(surf, C["hover"] if hov else C["panel"], rect, r)
        rrect(surf, C["sub"], rect, r, 1)
        pygame.draw.circle(surf, C["sub"], (rect.x + r, rect.centery), r - 6)
    lbl = label_on if on else label_off
    if lbl:
        text(surf, lbl, (rect.x - 12, rect.centery), 13, anchor="midright")
    hits.add(rect, action)
    return rect


# ---------------------------------------------------------------- text input
class TextInput:
    def __init__(self, value="", password=False, maxlen=60, placeholder=""):
        self.value = value
        self.password = password
        self.maxlen = maxlen
        self.placeholder = placeholder
        self.focus = False
        self.cursor = len(value)
        self.group = None

    def set(self, v):
        self.value = v
        self.cursor = len(v)

    def focus_me(self):
        if self.group:
            for g in self.group:
                g.focus = False
        self.focus = True
        from system import android
        if android.ANDROID:
            if android.CURRENT is not None:
                android.CURRENT.auto_open(self)
            return
        try:
            pygame.key.start_text_input()
        except Exception:
            pass

    def handle(self, ev):
        if not self.focus:
            return None
        if ev.type == pygame.TEXTINPUT:
            room = self.maxlen - len(self.value)
            if room > 0:
                t = ev.text[:room]
                self.value = self.value[:self.cursor] + t + self.value[self.cursor:]
                self.cursor += len(t)
            return "changed"
        if ev.type == pygame.KEYDOWN:
            k = ev.key
            if k == pygame.K_BACKSPACE:
                if self.cursor > 0:
                    self.value = self.value[:self.cursor - 1] + self.value[self.cursor:]
                    self.cursor -= 1
                return "changed"
            if k == pygame.K_DELETE:
                self.value = self.value[:self.cursor] + self.value[self.cursor + 1:]
                return "changed"
            if k == pygame.K_LEFT:
                self.cursor = max(0, self.cursor - 1)
            elif k == pygame.K_RIGHT:
                self.cursor = min(len(self.value), self.cursor + 1)
            elif k == pygame.K_HOME:
                self.cursor = 0
            elif k == pygame.K_END:
                self.cursor = len(self.value)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return "enter"
            elif k == pygame.K_TAB:
                return "tab"
            return "key"
        return None

    def draw(self, surf, rect, hits, mouse, size=15, radius=5, dark_box=False):
        rect = pygame.Rect(rect)
        bg = C["input"] if not dark_box else (255, 255, 255)
        fg = C["text"] if not dark_box else (20, 20, 20)
        rrect(surf, bg, rect, radius)
        rrect(surf, C["accent"] if self.focus else C["border"], rect, radius, 1)
        if self.focus:
            pygame.draw.line(surf, C["accent"], (rect.x + 3, rect.bottom - 2), (rect.right - 4, rect.bottom - 2), 2)
        shown = ("•" * len(self.value)) if self.password else self.value
        clip = surf.get_clip()
        surf.set_clip(rect.inflate(-6, 0).clip(clip) if clip else rect.inflate(-6, 0))
        tx = rect.x + 10
        cur_x = text_w(shown[:self.cursor], size)
        if cur_x > rect.w - 24:
            tx -= cur_x - (rect.w - 24)
        if shown:
            text(surf, shown, (tx, rect.centery), size, fg, anchor="midleft")
        elif self.placeholder:
            text(surf, self.placeholder, (rect.x + 10, rect.centery), size, C["sub"] if not dark_box else (120, 120, 120), anchor="midleft")
        if self.focus and int(time.time() * 2) % 2 == 0:
            x = tx + cur_x
            pygame.draw.line(surf, fg, (x, rect.centery - size // 2 - 1), (x, rect.centery + size // 2 + 1), 1)
        surf.set_clip(clip)
        hits.add(rect, self.focus_me)
        return rect


def group(*inputs):
    lst = list(inputs)
    for i in lst:
        i.group = lst
    return lst


def scrollbar(surf, rect, scroll, content_h, view_h):
    if content_h <= view_h:
        return
    rect = pygame.Rect(rect)
    frac = view_h / content_h
    th = max(30, int(rect.h * frac))
    ty = rect.y + int((rect.h - th) * (scroll / max(1, content_h - view_h)))
    rrect(surf, (*C["sub"], 140), (rect.x, ty, rect.w, th), rect.w // 2)
