"""Mericigo Antivirus (fake, for the fake viruses from free.hack).
It only looks at Mericigo's own virtual files and data.dll."""
import time
from lang import T
from system import storage, sound


def install_path(vid):
    from system.viruses import exe_name
    return "C:\\Program Files\\free.hack\\" + exe_name(vid)


def download_path(shell, vid):
    from system.viruses import exe_name
    return f"C:\\Users\\{shell.user.get('name', 'user')}\\Downloads\\" + exe_name(vid)


class Antivirus:
    def __init__(self, shell):
        self.shell = shell

    @property
    def data(self):
        return self.shell.data

    @property
    def on(self):
        return bool(self.data.get("av_on", True))

    @property
    def smartscreen(self):
        return bool(self.data.get("smartscreen", True))

    def set_on(self, v):
        self.data["av_on"] = bool(v)
        self.shell.save()
        self.shell.notify(T("av_name"), T("av_turned_on") if v else T("av_turned_off"), "antivirus")

    def set_smartscreen(self, v):
        self.data["smartscreen"] = bool(v)
        self.shell.save()

    # ------------------------------------------------------------ threats
    def installed(self):
        return list(self.data.setdefault("virus_installed", []))

    def downloaded(self):
        return [f["app"][2:] for f in storage.files(self.data, "Downloads")
                if f.get("type") == "exe" and str(f.get("app", "")).startswith("v:")]

    def threats(self):
        """What a manual scan finds: installed viruses and virus files in Downloads."""
        out = [(vid, "installed", install_path(vid)) for vid in self.installed()]
        out += [(vid, "download", download_path(self.shell, vid)) for vid in self.downloaded()]
        return out

    def log(self, vid, action):
        h = self.data.setdefault("av_history", [])
        h.insert(0, {"vid": vid, "action": action, "time": time.time()})
        del h[40:]

    def detect(self, vid, where="installed"):
        """Real-time protection found a virus: beep + notification (click it to act)."""
        if not self.on:
            return False
        sound.alarm()
        path = install_path(vid) if where == "installed" else download_path(self.shell, vid)
        self.log(vid, "detected")
        self.shell.save()
        self.shell.notify(T("av_detected_title"), T("av_detected_body", path=path), "antivirus",
                          action=lambda: self.shell.open_app("avalert", vid=vid))
        return True

    def remove_files(self, vid):
        inst = self.data.setdefault("virus_installed", [])
        if vid in inst:
            inst.remove(vid)
        self.data.get("icon_pos", {}).pop("virus:" + vid, None)
        for f in list(storage.files(self.data, "Downloads")):
            if f.get("app") == "v:" + vid:
                storage.delete_file(self.data, "Downloads", f["name"])
        self.shell.viruses.stop(vid)

    def delete(self, vid):
        self.remove_files(vid)
        q = self.data.setdefault("quarantine", [])
        if vid in q:
            q.remove(vid)
        self.log(vid, "deleted")
        self.shell.save()
        self.shell.notify(T("av_name"), T("av_deleted", name=self.name(vid)), "antivirus")

    def quarantine(self, vid):
        self.remove_files(vid)
        q = self.data.setdefault("quarantine", [])
        if vid not in q:
            q.append(vid)
        self.log(vid, "quarantined")
        self.shell.save()
        self.shell.notify(T("av_name"), T("av_quarantined", name=self.name(vid)), "antivirus")

    def restore(self, vid):
        q = self.data.setdefault("quarantine", [])
        if vid in q:
            q.remove(vid)
        inst = self.data.setdefault("virus_installed", [])
        if vid not in inst:
            inst.append(vid)
        self.log(vid, "restored")
        self.shell.save()

    def name(self, vid):
        from system.viruses import exe_name
        return exe_name(vid)
