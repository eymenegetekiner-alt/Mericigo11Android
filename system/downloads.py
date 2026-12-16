"""Fake download manager. Nothing touches the real internet: files are only
entries in the virtual Downloads folder."""
from system import storage
from lang import T

SINGLE_TIME = 1.0
ALL_TIME = 30.0


class Job:
    def __init__(self, app_ids, duration, label):
        self.app_ids = list(app_ids)
        self.duration = duration
        self.elapsed = 0.0
        self.done_count = 0
        self.label = label
        self.finished = False
        self.finished_at = None

    @property
    def progress(self):
        return min(1.0, self.elapsed / self.duration)

    @property
    def remaining(self):
        return max(0.0, self.duration - self.elapsed)


class DownloadManager:
    def __init__(self, shell):
        self.shell = shell
        self.jobs = []
        self.clock = 0.0

    def active(self):
        return [j for j in self.jobs if not j.finished]

    def visible(self):
        return [j for j in self.jobs if not j.finished or self.clock - j.finished_at < 4.0]

    def downloading(self, app_id):
        for j in self.active():
            if app_id in j.app_ids[j.done_count:]:
                return j
        return None

    def downloaded(self, app_id):
        return any(f.get("type") == "exe" and f.get("app") == app_id
                   for f in storage.files(self.shell.data, "Downloads"))

    def start(self, app_id):
        if self.downloading(app_id):
            return
        if app_id.startswith("v:") and app_id[2:] in self.shell.data.get("blocked_viruses", []):
            from system.viruses import exe_name
            self.shell.notify(T("vc_block_title"), T("vc_isblocked", n=exe_name(app_id[2:])), "antivirus")
            return
        self.jobs.append(Job([app_id], SINGLE_TIME, T("app_" + app_id)))

    def start_all(self, app_ids):
        todo = [a for a in app_ids if not self.downloading(a)]
        if not todo:
            return
        self.jobs.append(Job(todo, ALL_TIME, T("dl_all_label", n=len(todo))))

    def update(self, dt):
        self.clock += dt
        for j in self.active():
            j.elapsed += dt
            n = len(j.app_ids)
            should = n if j.progress >= 1 else int(j.progress * n)
            while j.done_count < should:
                self._make_file(j.app_ids[j.done_count])
                j.done_count += 1
                from system import ownerpack as _op
                _op.stat(self.shell, "downloads")
            if j.progress >= 1:
                j.finished = True
                j.finished_at = self.clock
                if n == 1:
                    self.shell.notify(T("dl_done_title"), T("dl_done_one", name=self.exe_name(j.app_ids[0])), "installer")
                else:
                    self.shell.notify(T("dl_done_title"), T("dl_done_all", n=n), "installer")
        # forget old finished jobs
        self.jobs = [j for j in self.jobs if not j.finished or self.clock - j.finished_at < 10]

    def give(self, app_id):
        """Reward: put a file in Downloads straight away (no download needed)."""
        self._make_file(app_id)

    def exe_name(self, app_id):
        if app_id.startswith("v:"):            # fake virus from virus.store
            from system.viruses import exe_name
            return exe_name(app_id[2:])
        return T("app_" + app_id).replace(" ", "") + ".exe"

    def _make_file(self, app_id):
        d = self.shell.data
        # replace an older download of the same app
        for f in list(storage.files(d, "Downloads")):
            if f.get("type") == "exe" and f.get("app") == app_id:
                storage.delete_file(d, "Downloads", f["name"])
        size = 1_500_000 + (sum(ord(c) for c in app_id) * 7919) % 3_000_000
        storage.add_file(d, "Downloads", {"name": self.exe_name(app_id), "type": "exe", "app": app_id, "size": size})
        self.shell.save()
        # badge: every game on download.app downloaded
        from system import badges
        got = {f.get("app") for f in storage.files(d, "Downloads")}
        if all(g in got for g in badges.GAMES):
            badges.unlock(self.shell, "allgames")
