"""OWNER pack: unlocked by the secret "Set To Owner" button on the reset screen
(hold Alt for 10 seconds). Adds 50 fake viruses, 70 achievements (and 109 Terminal
commands, see ownercmds.py). Owner status is kept in __badges__, so it survives resets.

All viruses are FAKE: pygame effects inside the Mericigo window only.
No effect flashes: colours change slowly and smoothly."""
import math
import random
import pygame
import lang
from system.ui import W, H

# ---------------------------------------------------------------- 50 viruses
# id, exe name, effects, crash?, danger
VIRUSES = [
    ("o01", "robux-generator", ["rotate"], True, 4), ("o02", "discord-nitro-free", ["tint", "wave"], True, 3),
    ("o03", "steam-wallet-hack", ["pixel"], True, 3), ("o04", "pubg-uc-free", ["zoom", "tint"], True, 3),
    ("o05", "brawl-gems", ["jelly"], True, 3), ("o06", "clash-gems", ["kaleido"], True, 4),
    ("o07", "valorant-points", ["scan", "noise"], True, 3), ("o08", "free-netflix", ["fade"], True, 2),
    ("o09", "spotify-premium", ["wave"], False, 2), ("o10", "youtube-premium", ["mirror"], False, 2),
    ("o11", "windows12-beta", ["upside"], True, 3), ("o12", "gta6-full", ["blackhole"], True, 5),
    ("o13", "minecraft-2", ["pixel", "wave"], True, 4), ("o14", "fortnite-skins", ["tint", "rotate"], True, 4),
    ("o15", "csgo-skins", ["shake", "scan"], True, 3), ("o16", "tiktok-followers", ["ghost"], False, 2),
    ("o17", "instagram-likes", ["snow"], False, 1), ("o18", "free-wifi-password", ["noise"], True, 3),
    ("o19", "ram-doubler", ["zoom"], False, 2), ("o20", "ssd-booster", ["jelly", "tint"], True, 3),
    ("o21", "cpu-overclock", ["thermal", "shake"], True, 4), ("o22", "battery-saver", ["fade", "scan"], True, 2),
    ("o23", "phone-unlock", ["kaleido", "rotate"], True, 5), ("o24", "pc-cleaner-pro", ["melt"], True, 4),
    ("o25", "driver-updater", ["upside", "wave"], True, 3), ("o26", "free-vpn", ["night"], False, 2),
    ("o27", "hackerman", ["night", "scan"], True, 3), ("o28", "matrix-real", ["night", "melt"], True, 4),
    ("o29", "rainbow-screen", ["tint"], False, 1), ("o30", "upside-down", ["upside"], False, 1),
    ("o31", "mirror-world", ["mirror", "tint"], False, 2), ("o32", "pixel-party", ["pixel", "tint"], False, 2),
    ("o33", "wave-maker", ["wave", "jelly"], True, 3), ("o34", "zoom-zoom", ["zoom", "rotate"], True, 4),
    ("o35", "color-cycle", ["tint", "ghost"], False, 2), ("o36", "snow-fall", ["snow", "fade"], False, 1),
    ("o37", "disco-lights", ["tint", "zoom"], True, 3), ("o38", "earthquake", ["shake", "jelly"], True, 4),
    ("o39", "blackhole-pro", ["blackhole", "rotate"], True, 5), ("o40", "kaleido-pro", ["kaleido", "tint"], True, 4),
    ("o41", "glitch-pro", ["noise", "pixel"], True, 4), ("o42", "melt-pro", ["melt", "thermal"], True, 5),
    ("o43", "tunnel-pro", ["ghost", "zoom", "rotate"], True, 5), ("o44", "spin-cycle", ["rotate", "jelly"], True, 4),
    ("o45", "jelly-screen", ["jelly", "wave"], False, 2), ("o46", "old-tv", ["scan", "noise", "fade"], True, 3),
    ("o47", "night-vision", ["night"], False, 1), ("o48", "thermal-cam", ["thermal"], False, 1),
    ("o49", "ghost-mode", ["ghost", "fade"], True, 3), ("o50", "doom-clock", ["fade", "shake", "blackhole"], True, 5),
]
VIRUS_IDS = [v[0] for v in VIRUSES]
_BY_ID = {v[0]: v for v in VIRUSES}
FX_DURATION = 18.0

FX_NAMES = {
    "rotate": ("dönme", "spinning"), "tint": ("renk kayması", "colour shift"), "wave": ("dalga", "waves"),
    "pixel": ("pikselleşme", "pixelation"), "zoom": ("yakınlaşma", "zooming"), "jelly": ("jöle", "jelly wobble"),
    "kaleido": ("kaleydoskop", "kaleidoscope"), "scan": ("eski TV çizgileri", "old-TV lines"), "noise": ("parazit", "static"),
    "fade": ("kararma", "fading"), "mirror": ("ayna", "mirror"), "upside": ("ters dönme", "upside-down"),
    "blackhole": ("kara delik", "black hole"), "shake": ("sarsıntı", "shaking"), "ghost": ("hayalet izler", "ghost trails"),
    "snow": ("kar", "snow"), "thermal": ("termal kamera", "thermal camera"), "night": ("gece görüşü", "night vision"),
    "melt": ("erime", "melting"),
}


def is_owner():
    from system import badges
    return badges.has("owner")


# what happens when the effect ends: crash (blue screen), mirload (boot loader deleted),
# wipe (PC wiped -> "delete data.dll" screen); fx viruses just stop
END = {v: "mirload" for v in ("o07", "o13", "o21", "o34", "o41")}
END.update({v: "wipe" for v in ("o08", "o15", "o24", "o38", "o46", "o50")})


def register():
    """Put the owner viruses into the virus table and their texts into lang."""
    from system import viruses as vz
    from system import icons
    for vid, name, fx, crash, danger in VIRUSES:
        vz.VIRUSES[vid] = ("gdi" if crash else "fx", danger, f"VIRU{100 + int(vid[1:]):03d}" if crash else None)
        if vid not in vz.ORDER:
            vz.ORDER.append(vid)
        vz.REWARD_ONLY[vid] = "owner"
        tr_fx = " + ".join(FX_NAMES[f][0] for f in fx)
        en_fx = " + ".join(FX_NAMES[f][1] for f in fx)
        e = END.get(vid, "crash" if crash else "fx")
        tr_end = {"crash": "Sonunda Mericigo çöker.", "fx": "18 saniye sürer, çökme yok.",
                  "mirload": "Sonunda mirload.exe'yi siler: bilgisayar açılmaz.",
                  "wipe": "Sonunda bilgisayarı siler! Kurtulmak için data.dll'yi silmen gerekir."}[e]
        en_end = {"crash": "Then Mericigo crashes.", "fx": "Lasts 18 seconds, no crash.",
                  "mirload": "Then it deletes mirload.exe: the PC won't start.",
                  "wipe": "Then it wipes the PC! To get rid of it you must delete data.dll."}[e]
        for code, fxs, end in (("tr", tr_fx, tr_end), ("en", en_fx, en_end)):
            lang.STRINGS[code]["app_v:" + vid] = name
            lang.STRINGS[code]["vname_" + vid] = name
            lang.STRINGS[code]["desc_v:" + vid] = ("OWNER virüsü: " if code == "tr" else "OWNER virus: ") + fxs + ". " + end
        rnd = random.Random(vid)
        icons.VIRUS_COLORS[vid] = (rnd.randint(40, 220), rnd.randint(20, 160), rnd.randint(60, 230))


# ---------------------------------------------------------------- effects
class FxState:
    def __init__(self):
        self.prev = None
        self.melt = None
        self.flakes = None


def apply(mgr, surf, vid, k, t):
    st = getattr(mgr, "_ofx", None)
    if st is None or getattr(mgr, "_ofx_vid", None) != vid:
        st = mgr._ofx = FxState()
        mgr._ofx_vid = vid
    for fx in _BY_ID[vid][2]:
        globals()["fx_" + fx](surf, k, t, st)


def _rot(surf, ang, scale=1.0):
    small = pygame.transform.smoothscale(surf, (W // 2, H // 2))
    r = pygame.transform.rotozoom(small, ang, 2.0 * scale)
    surf.fill((0, 0, 0))
    surf.blit(r, r.get_rect(center=(W // 2, H // 2)))


def fx_rotate(s, k, t, st):
    _rot(s, t * (10 + 60 * k), 1.0 + 0.25 * k)


def fx_tint(s, k, t, st):
    c = [int(160 + 95 * math.sin(t * 0.8 + p)) for p in (0, 2.1, 4.2)]     # slow, smooth hue cycle
    layer = pygame.Surface((W, H))
    layer.fill(c)
    layer.set_alpha(int(60 + 120 * k))
    s.blit(layer, (0, 0), special_flags=0)


def fx_wave(s, k, t, st):
    snap = s.copy()
    amp = 4 + 40 * k
    for y in range(0, H, 8):
        dx = int(math.sin(y / 40 + t * 3) * amp)
        s.blit(snap, (dx, y), (0, y, W, 8))


def fx_jelly(s, k, t, st):
    snap = s.copy()
    amp = 3 + 30 * k
    for x in range(0, W, 10):
        dy = int(math.sin(x / 60 + t * 4) * amp)
        s.blit(snap, (x, dy), (x, 0, 10, H))


def fx_pixel(s, k, t, st):
    b = max(1, int(2 + 22 * k))
    small = pygame.transform.scale(s, (max(1, W // b), max(1, H // b)))
    s.blit(pygame.transform.scale(small, (W, H)), (0, 0))


def fx_zoom(s, k, t, st):
    z = 1.0 + (0.1 + 0.5 * k) * (0.5 + 0.5 * math.sin(t * 1.5))
    w, h = int(W * z), int(H * z)
    big = pygame.transform.smoothscale(s, (w, h))
    s.blit(big, ((W - w) // 2, (H - h) // 2))


def fx_kaleido(s, k, t, st):
    q = s.subsurface((0, 0, W // 2, H // 2)).copy()
    s.blit(q, (0, 0))
    s.blit(pygame.transform.flip(q, True, False), (W // 2, 0))
    s.blit(pygame.transform.flip(q, False, True), (0, H // 2))
    s.blit(pygame.transform.flip(q, True, True), (W // 2, H // 2))


def fx_scan(s, k, t, st):
    layer = pygame.Surface((W, H), pygame.SRCALPHA)
    a = int(40 + 100 * k)
    for y in range(0, H, 4):
        pygame.draw.line(layer, (0, 0, 0, a), (0, y), (W, y))
    bar = int((t * 120) % (H + 80)) - 40
    pygame.draw.rect(layer, (255, 255, 255, 25), (0, bar, W, 40))
    s.blit(layer, (0, 0))


def fx_noise(s, k, t, st):
    rnd = random.Random(int(t * 3))           # pattern changes 3 times a second at most
    for _ in range(int(20 + 400 * k)):
        x, y = rnd.randrange(W), rnd.randrange(H)
        g = rnd.randint(60, 200)
        s.fill((g, g, g), (x, y, rnd.randint(2, 6), rnd.randint(1, 3)))


def fx_fade(s, k, t, st):
    layer = pygame.Surface((W, H))
    layer.fill((0, 0, 0))
    layer.set_alpha(int(30 + 200 * k))
    s.blit(layer, (0, 0))


def fx_mirror(s, k, t, st):
    half = s.subsurface((0, 0, W // 2, H)).copy()
    s.blit(pygame.transform.flip(half, True, False), (W // 2, 0))


def fx_upside(s, k, t, st):
    s.blit(pygame.transform.flip(s.copy(), False, True), (0, 0))


def fx_blackhole(s, k, t, st):
    _rot(s, t * 25 * k, 1.0 - 0.3 * k)
    r = int(10 + 260 * k)
    pygame.draw.circle(s, (0, 0, 0), (W // 2, H // 2), r)
    pygame.draw.circle(s, (120, 60, 200), (W // 2, H // 2), r + 4, 3)


def fx_shake(s, k, t, st):
    a = int(2 + 18 * k)
    snap = s.copy()
    s.fill((0, 0, 0))
    s.blit(snap, (random.randint(-a, a), random.randint(-a, a)))


def fx_ghost(s, k, t, st):
    if st.prev is not None:
        st.prev.set_alpha(int(120 + 110 * k))
        s.blit(st.prev, (2, 1))
    st.prev = s.copy()


def fx_snow(s, k, t, st):
    if st.flakes is None:
        st.flakes = [[random.uniform(0, W), random.uniform(0, H), random.uniform(30, 90)] for _ in range(260)]
    for f in st.flakes:
        f[1] += f[2] / 60
        f[0] += math.sin(t + f[2]) * 0.4
        if f[1] > H:
            f[1] = -4
        pygame.draw.circle(s, (255, 255, 255), (int(f[0]) % W, int(f[1])), 2)
    pygame.draw.rect(s, (245, 248, 255), (0, H - int(80 * k), W, int(80 * k)))


def _mult(s, col, k):
    layer = pygame.Surface((W, H))
    m = [int(255 - (255 - c) * min(1, 0.4 + k)) for c in col]
    layer.fill(m)
    s.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def fx_thermal(s, k, t, st):
    _mult(s, (255, 110, 40), k)


def fx_night(s, k, t, st):
    _mult(s, (70, 255, 90), k)


def fx_melt(s, k, t, st):
    if st.melt is None:
        st.melt = [0.0] * (W // 16)
    snap = s.copy()
    for i in range(len(st.melt)):
        st.melt[i] = min(H, st.melt[i] + random.uniform(0, 4) * (0.3 + 3 * k))
        o = int(st.melt[i])
        x = i * 16
        s.fill((0, 0, 0), (x, 0, 16, o))
        s.blit(snap, (x, o), (x, 0, 16, H - o))


# ---------------------------------------------------------------- 70 achievements
APPS = ["explorer", "browser", "settings", "antivirus", "badges", "calculator", "notepad", "paint", "clock",
        "calendar", "music", "snake", "minesweeper", "tictactoe", "taskmgr", "terminal", "weather", "breakout"]
BASE_VIRUSES = ["tunnel", "melt", "invert", "glitch", "icons", "shake", "popup", "rename", "locker", "prank", "cat", "sallewin"]
CMD_BADGES = ["joke", "fortune", "coin", "dice", "rps", "cowsay", "banner", "sl", "hack", "portscan",
              "decrypt", "trace", "calc", "fib", "prime", "theme", "wallpaper", "install", "virus", "sudo"]
MISC = [
    # id, rarity, TR, EN, TR how, EN how, (stat, target) or event
    ("dl5", "common", "Koleksiyoncu", "Collector", "5 dosya indir.", "Download 5 files.", ("downloads", 5)),
    ("dl25", "rare", "İndirme Canavarı", "Download Monster", "25 dosya indir.", "Download 25 files.", ("downloads", 25)),
    ("inst5", "common", "Kurulum Ustası", "Setup Master", "5 uygulama kur.", "Install 5 apps.", ("installs", 5)),
    ("inst12", "rare", "Tam Paket", "Full Package", "12 uygulama kur.", "Install 12 apps.", ("installs", 12)),
    ("snake10", "common", "Aç Yılan", "Hungry Snake", "Yılan'da 10 puan yap.", "Score 10 in Snake.", ("snake", 10)),
    ("snake25", "epic", "Anakonda", "Anaconda", "Yılan'da 25 puan yap.", "Score 25 in Snake.", ("snake", 25)),
    ("mines", "rare", "Mayın Uzmanı", "Bomb Squad", "Mayın Tarlası'nı kazan.", "Win Minesweeper.", "win:minesweeper"),
    ("ttt", "common", "XOX Şampiyonu", "Tic-Tac-Champ", "XOX'u kazan.", "Win Tic-Tac-Toe.", "win:tictactoe"),
    ("brk2", "rare", "Tuğla Ustası", "Brick Breaker", "Tuğla Kırma'da 2. bölüme geç.", "Reach level 2 in Breakout.", ("breakout", 2)),
    ("calc", "common", "Matematikçi", "Mathematician", "Hesap Makinesi'nde = tuşuna bas.", "Press = in Calculator.", "use:calc"),
    ("note", "common", "Yazar", "Writer", "Not Defteri'nde bir dosya kaydet.", "Save a file in Notepad.", "use:notepad"),
    ("fill", "common", "Ressam", "Painter", "Paint'te kova aracını kullan.", "Use the Paint fill tool.", "use:fill"),
    ("wall", "common", "Dekoratör", "Decorator", "Duvar kâğıdını değiştir.", "Change the wallpaper.", "use:wallpaper"),
    ("dark", "common", "Karanlık Taraf", "Dark Side", "Koyu temayı aç.", "Turn on the dark theme.", "use:dark"),
    ("lang", "common", "Çift Dilli", "Bilingual", "Dili değiştir.", "Switch the language.", "use:lang"),
    ("full", "common", "Büyük Ekran", "Big Screen", "Tam ekrana geç.", "Go fullscreen.", "use:fullscreen"),
    ("lock", "common", "Güvenlik Önce", "Safety First", "Bilgisayarı kilitle.", "Lock the PC.", "use:lock"),
    ("wrongpw", "common", "Unutkan", "Forgetful", "Yanlış parola gir.", "Type a wrong password.", "use:wrongpw"),
    ("scan", "rare", "Avcı", "Hunter", "Antivirüste tarama yap.", "Run an antivirus scan.", "use:scan"),
    ("owner10", "legendary", "Virüs Koleksiyoneri", "Virus Collector", "10 farklı OWNER virüsü çalıştır.", "Run 10 different OWNER viruses.", ("ownerviruses", 10)),
]
RARITY_OF_APP = "common"


def all_badges():
    """[(id, rarity, tr, en, how_tr, how_en)] for the 70 owner achievements."""
    out = []
    for a in APPS:
        out.append(("app_" + a, RARITY_OF_APP, None, None, None, None))
    for v in BASE_VIRUSES:
        out.append(("vir_" + v, "rare" if v in ("tunnel", "sallewin", "locker") else "common", None, None, None, None))
    for c in CMD_BADGES:
        out.append(("cmd_" + c, "epic" if c in ("hack", "sudo", "virus") else "common", None, None, None, None))
    for m in MISC:
        out.append((m[0], m[1], m[2], m[3], m[4], m[5]))
    return out


BADGE_IDS = ["o_" + b[0] for b in all_badges()]
_MISC = {m[0]: m for m in MISC}


def badge_text(bid):
    """(title, how) in the current language for an owner badge id like 'o_app_paint'."""
    tr = lang.current() == "tr"
    key = bid[2:]
    T = lang.T
    if key.startswith("app_"):
        a = key[4:]
        return (f"{T('app_' + a)} {'kâşifi' if tr else 'explorer'}",
                f"{T('app_' + a)} {'uygulamasını aç.' if tr else ': open the app.'}")
    if key.startswith("vir_"):
        v = key[4:]
        name = T("app_v:" + v)
        return (f"{name} {'kurbanı' if tr else 'victim'}", f"{name}.exe {'virüsünü çalıştır.' if tr else ': run the virus.'}")
    if key.startswith("cmd_"):
        c = key[4:]
        return ((f"Komut: {c}" if tr else f"Command: {c}"),
                (f"Terminal'de {c} komutunu kullan." if tr else f"Use the {c} command in Terminal."))
    m = _MISC[key]
    return (m[2], m[4]) if tr else (m[3], m[5])


def badge_rarity(bid):
    key = bid[2:]
    for b in all_badges():
        if b[0] == key:
            return b[1]
    return "common"


# ---------------------------------------------------------------- events
def event(shell, key):
    """Called from around Mericigo, e.g. event(shell, 'app:paint'), 'virus:melt', 'cmd:joke', 'use:lock'."""
    if not is_owner():
        return
    from system import badges
    kind, _, val = key.partition(":")
    if kind == "app":
        badges.unlock(shell, "o_app_" + val)
    elif kind == "virus":
        if val in _BY_ID:
            seen = shell.data.setdefault("stats", {}).setdefault("ownerviruses_set", [])
            if val not in seen:
                seen.append(val)
                stat(shell, "ownerviruses", 1)
        else:
            badges.unlock(shell, "o_vir_" + val)
    elif kind == "cmd":
        if val in CMD_BADGES:
            badges.unlock(shell, "o_cmd_" + val)
    else:
        for m in MISC:
            if m[6] == key:
                badges.unlock(shell, "o_" + m[0])


def stat(shell, name, inc=1, value=None):
    """Counters (downloads, installs, snake score...)."""
    st = shell.data.setdefault("stats", {})
    if value is not None:
        st[name] = max(st.get(name, 0), value)
    else:
        st[name] = st.get(name, 0) + inc
    if not is_owner():
        return
    from system import badges
    for m in MISC:
        if isinstance(m[6], tuple) and m[6][0] == name and st[name] >= m[6][1]:
            badges.unlock(shell, "o_" + m[0])
