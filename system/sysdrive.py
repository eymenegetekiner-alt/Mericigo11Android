"""The virtual C: drive shown in File Explorer (Windows, System32, mirload.exe...).
Only what is listed in data["sys_deleted"] changes; everything else is fixed."""
from lang import T
from system import storage

ROOT = "C:"
WIN = "C:\\Windows"
SYS32 = "C:\\Windows\\System32"
MIRLOAD = "C:\\mirload.exe"
CRITICAL = {WIN, SYS32}          # deleting these breaks Mericigo right away

_STATIC = {
    ROOT: [("Windows", "dir"), ("Program Files", "dir"), ("Users", "dir"), ("mirload.exe", "sys")],
    WIN: [("System32", "dir"), ("explorer.exe", "sys"), ("regedit.exe", "sys"), ("win.ini", "sys"), ("Fonts", "dir")],
    SYS32: [("cmd.exe", "sys"), ("hal.dll", "sys"), ("kernel32.dll", "sys"), ("mericigo-kernel.exe", "sys"),
            ("taskmgr.exe", "sys"), ("user32.dll", "sys"), ("winlogon.exe", "sys")],
    WIN + "\\Fonts": [("segoeui.ttf", "sys"), ("consola.ttf", "sys")],
    "C:\\Program Files": [("Mericigo", "dir"), ("free.hack", "dir")],
    "C:\\Users": [],
}
SIZES = {"mirload.exe": 412_160, "hal.dll": 1_029_120, "kernel32.dll": 811_520, "mericigo-kernel.exe": 11_534_336}


def is_sys(path):
    return path == ROOT or path.startswith("C:\\")


def deleted(shell):
    return shell.data.setdefault("sys_deleted", [])


def exists(shell, path):
    dl = deleted(shell)
    return not any(path == p or path.startswith(p + "\\") for p in dl)


def entries(shell, path):
    """List the folder as Explorer entries (dicts like the virtual files)."""
    if not exists(shell, path):
        return []
    out = []
    user = shell.user.get("name", "user")
    if path == "C:\\Users":
        items = [(user, "dir")]
    elif path == "C:\\Users\\" + user:
        return [{"name": T("folder_" + f), "type": "link", "target": f, "size": 0} for f in storage.FOLDERS]
    elif path == "C:\\Program Files\\Mericigo":
        items = [(T("app_" + a).replace(" ", "") + ".exe", "app:" + a) for a in shell.installed_apps()]
    elif path == "C:\\Program Files\\free.hack":
        from system.viruses import exe_name
        items = [(exe_name(v), "virus:" + v) for v in shell.data.get("virus_installed", [])]
    else:
        items = _STATIC.get(path, [])
    for name, kind in items:
        full = (path + "\\" + name) if path != ROOT else "C:\\" + name
        if not exists(shell, full):
            continue
        e = {"name": name, "path": full, "size": SIZES.get(name, 64_000)}
        if kind == "dir":
            e["type"] = "dir"
        elif kind.startswith("app:"):
            e.update(type="sysapp", app=kind[4:], size=2_400_000)
        elif kind.startswith("virus:"):
            e.update(type="sysvirus", app="v:" + kind[6:], size=3_100_000)
        else:
            e["type"] = "sys"
        out.append(e)
    return out


def title(path):
    if path == ROOT:
        return T("local_disk")
    return path.rsplit("\\", 1)[-1]


def crumbs(path):
    parts = [T("this_pc"), T("local_disk")]
    if path != ROOT:
        parts += path[3:].split("\\")
    return "  >  ".join(parts)
