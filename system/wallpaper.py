"""Procedurally generated wallpapers (no image files needed)."""
import math
import pygame

PALETTES = [
    # (top-left, bottom-right, bloom colors)
    ((12, 40, 110), (90, 170, 245), [(40, 120, 255), (110, 190, 255), (20, 80, 220)]),
    ((40, 18, 70), (220, 110, 160), [(255, 120, 170), (170, 80, 230), (255, 170, 120)]),
    ((8, 50, 40), (110, 200, 150), [(60, 200, 140), (170, 240, 190), (20, 140, 110)]),
    ((70, 30, 10), (250, 180, 80), [(255, 150, 60), (255, 210, 120), (220, 90, 40)]),
    ((14, 14, 22), (60, 66, 90), [(90, 110, 200), (60, 160, 220), (140, 90, 220)]),
]
COUNT = len(PALETTES)
_cache = {}


def up(surf, size):
    """Upscale in 2x steps: one big smoothscale jump leaves a visible grid."""
    w, h = surf.get_size()
    while w * 2 < size[0] and h * 2 < size[1]:
        w, h = w * 2, h * 2
        surf = pygame.transform.smoothscale(surf, (w, h))
    return pygame.transform.smoothscale(surf, size)


def _gradient(size, c1, c2):
    sw, sh = 32, 18
    s = pygame.Surface((sw, sh))
    for y in range(sh):
        for x in range(sw):
            t = (x / sw * 0.6 + y / sh * 0.4)
            s.set_at((x, y), tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    return up(s, size)


def make(idx, size=(1280, 720)):
    key = (idx, size)
    if key in _cache:
        return _cache[key]
    c1, c2, blooms = PALETTES[idx % COUNT]
    w, h = size
    # Everything is composed on a small opaque canvas and upscaled once at the
    # end: upscaling semi-transparent layers leaves a visible pixel grid.
    sw, sh = w // 2, h // 2
    base = _gradient((sw, sh), c1, c2)
    layer = pygame.Surface((sw, sh), pygame.SRCALPHA)
    cx, cy = sw * 0.55, sh * 0.62
    for i in range(14):
        ang = i / 14 * math.pi * 1.2 - 0.3
        col = blooms[i % len(blooms)]
        petal = pygame.Surface((sw // 2, sh // 5), pygame.SRCALPHA)
        pygame.draw.ellipse(petal, (*col, 70), petal.get_rect())
        pygame.draw.ellipse(petal, (255, 255, 255, 25), petal.get_rect().inflate(-petal.get_width() // 3, -petal.get_height() // 2))
        rot = pygame.transform.rotate(petal, math.degrees(ang))
        r = rot.get_rect(center=(cx + math.cos(ang) * sw * 0.12, cy - math.sin(ang) * sh * 0.12))
        layer.blit(rot, r)
    base.blit(layer, (0, 0))
    # soft radial glows (stacked translucent circles, no scaling needed)
    for (gx, gy, gr, col, a) in ((0.2, 0.25, sh / 2.6, (255, 255, 255), 4), (0.85, 0.2, sh / 3.2, blooms[1], 5)):
        glow = pygame.Surface((sw, sh), pygame.SRCALPHA)
        for k in range(10):
            rr = int(gr * (1 - k * 0.08))
            pygame.draw.circle(glow, (*col, a), (int(sw * gx), int(sh * gy)), rr)
        base.blit(glow, (0, 0))
    # soften (opaque surfaces scale cleanly)
    soft = up(pygame.transform.smoothscale(base, (sw // 3, sh // 3)), (sw, sh))
    out = up(soft, size)
    _cache[key] = out.convert() if pygame.display.get_surface() else out
    return _cache[key]


def blurred(idx, size=(1280, 720), dim=90):
    key = ("blur", idx, size, dim)
    if key in _cache:
        return _cache[key]
    src = make(idx, size)
    small = pygame.transform.smoothscale(src, (size[0] // 24, size[1] // 24))
    out = up(small, size)
    shade = pygame.Surface(size, pygame.SRCALPHA)
    shade.fill((0, 0, 0, dim))
    out.blit(shade, (0, 0))
    _cache[key] = out
    return out


def thumb(idx, size=(160, 90)):
    key = ("thumb", idx, size)
    if key not in _cache:
        _cache[key] = pygame.transform.smoothscale(make(idx), size)
    return _cache[key]
