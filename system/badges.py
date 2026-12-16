"""Achievements (badges). Kept in the __badges__ folder next to data.dll, so they
survive "Reset this PC" (which only deletes data.dll). Rewards come with the badge."""
import os
import time
from lang import T
from system import storage

# id: (rarity, reward key)
BADGES = {
    "sysfiles": ("common", "sallewin"),     # delete Windows / System32
    "engineer": ("common", "commands"),     # install Terminal and run a command
    "allgames": ("common", "newgame"),      # download every game on download.app
    "bluescreen": ("rare", "appdelete"),    # see a blue screen (any way)
}
ORDER = list(BADGES)
GAMES = ["snake", "minesweeper", "tictactoe"]
RARITY_COLOR = {"common": (120, 140, 160), "rare": (40, 120, 230), "epic": (150, 60, 210),
                "legendary": (230, 150, 20), "secret": (20, 20, 20)}
HIDDEN = "owner"          # secret badge: never listed in the Achievements app


def owner_ids():
    from system import ownerpack
    return list(ownerpack.BADGE_IDS)


def visible():
    """Badges shown in the Achievements app (the 4 base ones + 70 after OWNER)."""
    return list(ORDER) + (owner_ids() if has(HIDDEN) else [])


def rarity(bid):
    if bid in BADGES:
        return BADGES[bid][0]
    from system import ownerpack
    return ownerpack.badge_rarity(bid)


def title(bid):
    if bid in BADGES:
        return T("bd_" + bid)
    from system import ownerpack
    return ownerpack.badge_text(bid)[0]


def how(bid):
    if bid in BADGES:
        return T("bd_how_" + bid)
    from system import ownerpack
    return ownerpack.badge_text(bid)[1]


def reward(bid):
    return T("bd_reward_" + bid) if bid in BADGES else ""


def remove(bid):
    try:
        os.remove(os.path.join(badge_dir(), bid + ".badge"))
    except OSError:
        pass


def write(bid):
    with open(os.path.join(badge_dir(), bid + ".badge"), "w", encoding="utf-8") as f:
        f.write(f"Mericigo 11 badge\nid={bid}\nrarity={rarity(bid) if bid != HIDDEN else 'secret'}\ntime={time.time()}\n")


def apply_selection(selected):
    """Setup (OWNER only): keep exactly the chosen badges; OWNER itself always stays."""
    for b in visible():
        if b in selected and not has(b):
            write(b)
        elif b not in selected and has(b):
            remove(b)


def badge_dir():
    path = os.path.join(storage.DATA_DIR, "__badges__")
    os.makedirs(path, exist_ok=True)
    return path


def has(bid):
    return os.path.exists(os.path.join(badge_dir(), bid + ".badge"))


def unlocked():
    return [b for b in visible() if has(b)]


def unlocked_at(bid):
    try:
        with open(os.path.join(badge_dir(), bid + ".badge"), encoding="utf-8") as f:
            for line in f:
                if line.startswith("time="):
                    return float(line[5:].strip())
    except OSError:
        pass
    return None


def unlock(shell, bid):
    """Give a badge once: write the file, play a chime, show a notification."""
    if has(bid) or not (bid in BADGES or bid == HIDDEN or bid in owner_ids()):
        return False
    try:
        write(bid)
    except OSError:
        return False
    from system import sound
    sound.chime()
    if bid == HIDDEN:
        shell.notify("OWNER", T("bd_owner_body"), "badges", action=lambda: shell.open_app("badges"))
        return True
    rw = reward(bid)
    shell.notify(T("bd_unlocked", rarity=T("bd_rarity_" + rarity(bid))), title(bid) + (("  •  " + rw) if rw else ""), "badges",
                 action=lambda: shell.open_app("badges"))
    if bid == "sysfiles":        # reward: a copy of sallewin.exe lands in Downloads
        shell.downloads.give("v:sallewin")
    return True
