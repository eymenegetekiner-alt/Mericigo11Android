"""Saving and loading everything in data.dll.

data.dll is NOT a real DLL: it is Mericigo's own data format.
    header "MRCGDATA" + version byte + CRC32 of the payload + payload
    payload = zlib-compressed settings, XOR-scrambled with a key,
so opening it in Notepad only shows unreadable bytes."""
import hashlib
import json
import os
import secrets
import stat
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _data_dir():
    """MERICIGO_DATA_DIR (set by the bootable ISO: the VM's virtual disk) wins.
    Otherwise data.dll lives next to main.py. If that folder is read-only (e.g. Mericigo is
    started from the mounted Mericigo11.iso), use %APPDATA%\\Mericigo11 instead."""
    env = os.environ.get("MERICIGO_DATA_DIR") or os.environ.get("ANDROID_PRIVATE")
    if env:
        os.makedirs(env, exist_ok=True)
        return env
    probe = os.path.join(ROOT, ".mericigo_write_test")
    try:
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        return ROOT
    except OSError:
        base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".mericigo")
        path = os.path.join(base, "Mericigo11")
        os.makedirs(path, exist_ok=True)
        return path


DATA_DIR = _data_dir()
DATA_FILE = os.path.join(DATA_DIR, "data.dll")
TMP_FILE = DATA_FILE + ".tmp"
LEGACY_FILES = [os.path.join(ROOT, n) for n in ("mericigo_data.json", "mericigo_data.json.tmp", "mericigo_data.json.bak")]

MAGIC = b"MRCGDATA"
VERSION = 1
_KEY = hashlib.sha256(b"Mericigo 11 :: data.dll").digest()

FOLDERS = ["Desktop", "Documents", "Downloads"]


class DamagedError(Exception):
    """data.dll exists but can't be read."""


def default_data():
    return {
        "setup_done": False,
        "user": {"name": "", "pw": "", "salt": "", "avatar": 0},
        "lang": "en",
        "region": "TR",
        "theme": "light",
        "wallpaper": 0,
        "start_fullscreen": False,
        "reduce_flashing": False,
        "flash_warned": False,
        "infected": None,
        "renamed": {},
        "av_on": True,
        "smartscreen": True,
        "virus_installed": [],
        "quarantine": [],
        "av_history": [],
        "installed": [],
        "fs": {"Desktop": [], "Documents": [], "Downloads": []},
        "icon_pos": {},
        "calendar": {},
        "highscores": {},
    }


# ---------------- passwords
def new_salt():
    return secrets.token_hex(16)


def hash_pw(pw, salt):
    """Salted SHA-256 (stretched); the plain password is never stored."""
    h = (salt + ":" + pw).encode("utf-8")
    for _ in range(5000):
        h = hashlib.sha256(salt.encode("utf-8") + h).digest()
    return h.hex()


def set_password(d, pw):
    salt = new_salt()
    d["user"]["salt"] = salt
    d["user"]["pw"] = hash_pw(pw, salt)


def check_password(d, pw):
    u = d.get("user", {})
    return bool(u.get("salt")) and secrets.compare_digest(hash_pw(pw, u["salt"]), u.get("pw", ""))


# ---------------- data.dll encoding
def _xor(data):
    k = _KEY
    n = len(k)
    return bytes(b ^ k[i % n] for i, b in enumerate(data))


def encode(d):
    raw = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    payload = _xor(zlib.compress(raw, 9))
    return MAGIC + bytes([VERSION]) + struct.pack("<I", zlib.crc32(payload) & 0xFFFFFFFF) + payload


def decode(blob):
    if len(blob) < 13 or blob[:8] != MAGIC or blob[8] != VERSION:
        raise DamagedError("bad header")
    crc = struct.unpack("<I", blob[9:13])[0]
    payload = blob[13:]
    if zlib.crc32(payload) & 0xFFFFFFFF != crc:
        raise DamagedError("checksum mismatch")
    try:
        d = json.loads(zlib.decompress(_xor(payload)).decode("utf-8"))
    except Exception as e:
        raise DamagedError(str(e))
    if not isinstance(d, dict) or not isinstance(d.get("user"), dict) or not isinstance(d.get("fs"), dict):
        raise DamagedError("missing fields")
    return d


def exists():
    return os.path.exists(DATA_FILE)


def _delete(path):
    """Delete a file, clearing the Windows read-only flag first if needed."""
    try:
        if os.path.exists(path):
            try:
                os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            except OSError:
                pass
            os.remove(path)
    except OSError as e:
        print("Could not delete", path, e)


def remove_legacy():
    """The old JSON save file is no longer used: delete it (no migration)."""
    for f in LEGACY_FILES:
        _delete(f)


def load():
    """Return (data, status): status is "new" (no data.dll), "ok" or "damaged"."""
    d = default_data()
    if not exists():
        return d, "new"
    try:
        with open(DATA_FILE, "rb") as f:
            saved = decode(f.read())
    except (OSError, DamagedError):
        return d, "damaged"
    d.update(saved)
    d["setup_done"] = True
    for folder in FOLDERS:
        d["fs"].setdefault(folder, [])
    return d, "ok"


def save(d):
    """Write data.dll.tmp first, then swap it in, so a crash can't lose data."""
    blob = encode(d)
    with open(TMP_FILE, "wb") as f:
        f.write(blob)
        f.flush()
        os.fsync(f.fileno())
    os.replace(TMP_FILE, DATA_FILE)


def wipe():
    for f in (DATA_FILE, TMP_FILE):
        _delete(f)


# ---------------- virtual file system helpers
def files(d, folder):
    return d["fs"].setdefault(folder, [])


def find(d, folder, name):
    for f in files(d, folder):
        if f["name"].lower() == name.lower():
            return f
    return None


def unique_name(d, folder, name):
    if not find(d, folder, name):
        return name
    base, dot, ext = name.rpartition(".")
    if not dot:
        base, ext = name, ""
    i = 2
    while True:
        cand = f"{base} ({i})" + (("." + ext) if ext else "")
        if not find(d, folder, cand):
            return cand
        i += 1


def add_file(d, folder, entry, replace=False):
    existing = find(d, folder, entry["name"])
    if existing and replace:
        existing.update(entry)
        return existing
    if existing:
        entry["name"] = unique_name(d, folder, entry["name"])
    files(d, folder).append(entry)
    return entry


def delete_file(d, folder, name):
    lst = files(d, folder)
    for i, f in enumerate(lst):
        if f["name"] == name:
            if f.get("type") == "real":       # a real downloaded/dropped file: delete it too
                from system import realweb
                realweb.delete_real(f)
            del lst[i]
            return True
    return False


def file_size(f):
    if "size" in f and f.get("type") != "txt":
        return f["size"]
    if f.get("type") == "exe":
        return f.get("size", 2_400_000)
    return len(f.get("content", "").encode("utf-8"))


def fmt_size(n):
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / 1024 / 1024:.1f} MB"
