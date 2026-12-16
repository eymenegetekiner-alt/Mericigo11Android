"""Terminal with a few simple commands."""
import time
import pygame
from apps.base import App
from lang import T
import lang
import apps as registry
from system import ui, storage

FS = 14
LH = 19
GREEN = (204, 204, 204)
BONUS = ["color", "tree", "matrix", "ping", "systeminfo", "tasklist", "taskkill"]   # "Mühendislik Harikası" reward
PALETTE = {"0": (12, 12, 12), "1": (0, 55, 218), "2": (19, 161, 14), "3": (58, 150, 221), "4": (197, 15, 31),
           "5": (136, 23, 152), "6": (193, 156, 0), "7": (204, 204, 204), "8": (118, 118, 118), "9": (59, 120, 255),
           "a": (22, 198, 12), "b": (97, 214, 214), "c": (231, 72, 86), "d": (180, 0, 158), "e": (249, 241, 165),
           "f": (242, 242, 242)}


class TerminalApp(App):
    app_id = "terminal"
    size = (760, 460)
    min_size = (420, 260)

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.cwd = "Desktop"
        self.lines = [("Mericigo 11 [" + T("term_version") + "]", None),
                      ("(c) Mericigo Corporation. " + T("term_rights"), None), ("", None),
                      (T("term_help_hint"), (120, 200, 255)), ("", None)]
        self.cur = ""
        self.cpos = 0
        self.hist = []
        self.hidx = 0
        self.scroll = 0
        self.pending = None
        self.bg, self.fg = PALETTE["0"], PALETTE["7"]
        self.matrix = None

    def prompt(self):
        user = self.shell.user.get("name", "user")
        return f"C:\\Users\\{user}\\{self.cwd}>"

    def c_virus(self, arg):
        """virus <name.exe> /download | /delete | /block | /unblock"""
        from system import viruses as vz
        sh = self.shell
        parts = arg.split()
        act = next((p.lower() for p in parts if p.startswith("/")), "")
        names = [p for p in parts if not p.startswith("/")]
        if not names or act not in ("/download", "/delete", "/block", "/unblock"):
            self.out(T("vc_usage"), (255, 200, 120))
            self.out("  virus doom_clock.exe /download", (200, 200, 200))
            return
        key = names[0].lower().replace("_", "-")
        key = key[:-4] if key.endswith(".exe") else key
        vid = None
        for v in vz.visible_order():
            if key in (v, vz.exe_name(v).lower()[:-4], T("vname_" + v).lower().replace(" ", "-")):
                vid = v
                break
        if vid is None:
            self.out(T("vc_notfound", n=names[0]), (255, 120, 120))
            return
        exe = vz.exe_name(vid)
        blocked = sh.data.setdefault("blocked_viruses", [])
        if act == "/download":
            if vid in blocked:
                self.out(T("vc_isblocked", n=exe), (255, 120, 120))
                return
            sh.downloads.start("v:" + vid)
            self.out(T("vc_downloading", n=exe), (120, 230, 120))
        elif act == "/delete":
            if sh.viruses.gdi == vid:
                sh.stop_virus_effects()
            inst = sh.data.setdefault("virus_installed", [])
            was = vid in inst or any(f.get("app") == "v:" + vid for fs in sh.data.get("fs", {}).values() for f in fs)
            if vid in inst:
                inst.remove(vid)
            for k in sh.data.get("fs", {}):
                sh.data["fs"][k] = [f for f in sh.data["fs"][k] if f.get("app") != "v:" + vid]
            sh.data.get("icon_pos", {}).pop("virus:" + vid, None)
            q = sh.data.get("quarantine", [])
            if vid in q:
                q.remove(vid)
            sh.save()
            self.out(T("vc_deleted" if was else "vc_nothing", n=exe), (120, 230, 120) if was else (200, 200, 200))
        elif act == "/block":
            if vid not in blocked:
                blocked.append(vid)
            if sh.viruses.gdi == vid:
                sh.stop_virus_effects()
            sh.save()
            self.out(T("vc_blocked", n=exe), (255, 200, 120))
        else:
            if vid in blocked:
                blocked.remove(vid)
            sh.save()
            self.out(T("vc_unblocked", n=exe), (120, 230, 120))

    def out(self, s="", col=None):
        for ln in str(s).split("\n"):
            self.lines.append((ln, col))
        self.lines = self.lines[-500:]

    def run(self, cmdline):
        self.out(self.prompt() + cmdline)
        if cmdline.strip():
            self.hist.append(cmdline)
        self.hidx = len(self.hist)
        parts = cmdline.strip().split(" ", 1)
        cmd = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""
        if not cmd:
            return
        from system import badges
        badges.unlock(self.shell, "engineer")       # installed Terminal + typed a command
        bonus = badges.has("engineer")
        if cmd in BONUS and bonus:
            return getattr(self, "c_" + cmd)(arg)
        if cmd == "appdelete" and badges.has("bluescreen"):
            return self.c_appdelete(arg)
        if cmd == "virus":
            return self.c_virus(arg)
        from system import ownerpack, ownercmds
        if ownerpack.is_owner():
            ownerpack.event(self.shell, "cmd:" + cmd)
            if cmd in ownercmds.COMMANDS:
                try:
                    ownercmds.COMMANDS[cmd](self, arg)
                except Exception as e:
                    self.out(f"{cmd}: {e}", (255, 120, 120))
                return
            if cmd == "help" and arg.strip().lower() == "owner":
                self.out("OWNER: " + str(len(ownercmds.COMMANDS)), (255, 215, 0))
                names = sorted(ownercmds.COMMANDS)
                for i in range(0, len(names), 6):
                    self.out("  " + "  ".join(f"{n:11s}" for n in names[i:i + 6]), (255, 230, 160))
                return
        if cmd == "help":
            for c in ("help", "dir", "cls", "echo", "cd", "type", "start", "date", "time", "ver", "whoami", "shutdown", "bluescreen", "exit"):
                self.out(f"  {c.upper():10s} {T('term_h_' + c)}")
            if bonus:
                self.out()
                self.out("  " + T("term_bonus_title"), (255, 210, 90))
                for c in BONUS:
                    self.out(f"  {c.upper():10s} {T('term_h_' + c)}", (255, 230, 160))
            if badges.has("bluescreen"):
                self.out(f"  {'APPDELETE':10s} {T('term_h_appdelete')}", (120, 190, 255))
            self.out(f"  {'VIRUS':10s} {T('vc_usage')}", (255, 200, 120))
            from system import ownerpack as _op
            if _op.is_owner():
                self.out("  " + T("term_owner_help"), (255, 215, 0))
        elif cmd == "dir":
            self.out(" " + T("term_dir_of", path=f"C:\\Users\\{self.shell.user.get('name')}\\{self.cwd}"))
            self.out()
            fl = storage.files(self.shell.data, self.cwd)
            total = 0
            for f in fl:
                sz = storage.file_size(f)
                total += sz
                self.out(f"{time.strftime('%d.%m.%Y  %H:%M')}    {sz:>12,}  {f['name']}")
            self.out(f"{len(fl):>16} {T('term_files')}  {total:,} bytes")
        elif cmd == "cls":
            self.lines = []
        elif cmd == "echo":
            self.out(arg if arg else T("term_echo_on"))
        elif cmd == "cd":
            names = {f.lower(): f for f in storage.FOLDERS}
            target = arg.strip("\\/ ").lower()
            if not arg:
                self.out(f"C:\\Users\\{self.shell.user.get('name')}\\{self.cwd}")
            elif target == "..":
                self.out(T("term_cd_root"))
            elif target in names:
                self.cwd = names[target]
            else:
                self.out(T("term_no_path"), (255, 120, 120))
        elif cmd == "type":
            f = storage.find(self.shell.data, self.cwd, arg) if arg else None
            if not f:
                self.out(T("term_no_file"), (255, 120, 120))
            elif f.get("type") == "exe":
                self.out(T("term_binary"))
            else:
                self.out(f.get("content", ""))
        elif cmd == "start":
            a = arg.lower()
            target = None
            for aid in registry.REGISTRY:
                if a in (aid, T("app_" + aid).lower(), T("app_" + aid).lower().replace(" ", "")):
                    target = aid
            if target and self.shell.is_installed(target):
                self.shell.open_app(target)
            elif target:
                self.out(T("term_not_installed", name=T("app_" + target)), (255, 200, 100))
            else:
                self.out(T("term_unknown_app"), (255, 120, 120))
        elif cmd == "date":
            self.out(lang.fmt_date_long(time.localtime()))
        elif cmd == "time":
            self.out(lang.fmt_time(time.localtime(), seconds=True))
        elif cmd == "ver":
            self.out("Mericigo 11 [" + T("term_version") + "]")
        elif cmd == "whoami":
            self.out("mericigo-pc\\" + self.shell.user.get("name", "user").lower())
        elif cmd == "bluescreen":
            self.bluescreen(arg)
        elif cmd == "shutdown":
            a = arg.lower()
            if "/r" in a:
                self.out(T("term_restarting"), (255, 200, 100))
                self.pending = ("restart", 1.2)
            elif "/l" in a:
                self.pending = ("lock", 0.6)
            elif "/s" in a or not a:
                self.out(T("term_shutting"), (255, 200, 100))
                self.pending = ("shutdown", 1.2)
            else:
                self.out(T("term_shutdown_usage"))
        elif cmd == "exit":
            self.close()
        else:
            self.out(T("term_unknown", cmd=parts[0]), (255, 120, 120))
        self.out()

    def bluescreen(self, arg):
        """bluescreen /r <how many> /t <seconds>   |   bluescreen /a (cancel)"""
        parts = arg.lower().replace("/r", " /r ").replace("/t", " /t ").replace("/a", " /a ").split()
        if "/a" in parts:
            if self.shell.bsod_plan:
                self.shell.cancel_bsod()
                self.out(T("term_bsod_cancel"), (120, 220, 120))
            else:
                self.out(T("term_bsod_none"))
            return
        count, secs = 1, 0
        try:
            i = 0
            while i < len(parts):
                if parts[i] == "/r":
                    count = int(parts[i + 1]); i += 2
                elif parts[i] == "/t":
                    secs = int(parts[i + 1]); i += 2
                else:
                    raise ValueError(parts[i])
            if not (1 <= count <= 20 and 0 <= secs <= 3600):
                raise ValueError("range")
        except (ValueError, IndexError):
            self.out(T("term_bsod_usage"), (255, 200, 100))
            return
        self.shell.schedule_bsod(count, secs)
        self.out(T("term_bsod_scheduled", n=count, t=secs), (255, 200, 100))

    # ------------------------------------------------------------ bonus commands
    def c_color(self, arg):
        a = arg.strip().lower()
        if not a:
            self.bg, self.fg = PALETTE["0"], PALETTE["7"]
            return
        if len(a) == 1:
            a = "0" + a
        if len(a) != 2 or a[0] not in PALETTE or a[1] not in PALETTE or a[0] == a[1]:
            self.out(T("term_color_usage"), (255, 200, 100))
            return
        self.bg, self.fg = PALETTE[a[0]], PALETTE[a[1]]

    def c_tree(self, arg):
        user = self.shell.user.get("name", "user")
        self.out(f"C:\\Users\\{user}")
        for i, folder in enumerate(storage.FOLDERS):
            last = i == len(storage.FOLDERS) - 1
            self.out(("└───" if last else "├───") + folder)
            fl = storage.files(self.shell.data, folder)
            for j, f in enumerate(fl):
                self.out(("    " if last else "│   ") + ("└── " if j == len(fl) - 1 else "├── ") + f["name"])

    def c_matrix(self, arg):
        self.matrix = 0.0 if self.matrix is None else None

    def c_ping(self, arg):
        import random
        host = arg.strip().lower() or "localhost"
        known = {"localhost": "127.0.0.1", "download.app": "10.11.0.2", "free.hack": "10.66.6.6",
                 "news.mericigo": "10.11.0.3", "help.mericigo": "10.11.0.4", "mericigo-pc": "127.0.0.1"}
        if host not in known:
            self.out(T("term_ping_nohost", host=host), (255, 120, 120))
            return
        ip = known[host]
        self.out(T("term_ping_head", host=host, ip=ip))
        times = [random.randint(1, 40) for _ in range(4)]
        for t in times:
            self.out(T("term_ping_reply", ip=ip, ms=t))
        self.out(T("term_ping_stats", ip=ip, mn=min(times), mx=max(times), avg=sum(times) // 4))

    def c_systeminfo(self, arg):
        from system import badges
        d = self.shell.data
        rows = [("Host Name", "MERICIGO-PC"), ("OS Name", "Mericigo 11 Home"), ("OS Version", "11.0.24H2"),
                ("Registered Owner", self.shell.user.get("name", "")), ("System Locale", lang.current()),
                ("Total Physical Memory", "16.384 MB"), ("Apps", str(len(self.shell.installed_apps()))),
                ("Antivirus", "ON" if self.shell.av.on else "OFF"), ("Badges", f"{len(badges.unlocked())}/{len(badges.ORDER)}")]
        for k, v in rows:
            self.out(f"{k + ':':28s}{v}")

    def c_tasklist(self, arg):
        wins = self.shell.desktop.wm.windows if self.shell.desktop else []
        self.out(f"{'Image Name':28s}{'PID':>8s}  Mem Usage")
        self.out("=" * 27 + " " + "=" * 8 + "  " + "=" * 10)
        self.out(f"{'mirload.exe':28s}{4:>8d}  {'1.204 K':>10s}")
        self.out(f"{'mericigo-kernel.exe':28s}{8:>8d}  {'48.112 K':>10s}")
        for w in wins:
            name = w.app.app_id + ".exe"
            self.out(f"{name:28s}{1000 + w.id * 4:>8d}  {str(20 + w.id * 7) + '.512 K':>10s}")

    def c_taskkill(self, arg):
        parts = arg.lower().replace("/f", "").split()
        if len(parts) < 2 or parts[0] != "/im":
            self.out(T("term_taskkill_usage"), (255, 200, 100))
            return
        name = parts[1].replace(".exe", "")
        d = self.shell.desktop
        wins = [w for w in (d.wm.windows if d else []) if w.app.app_id == name]
        if not wins:
            self.out(T("term_taskkill_none", name=parts[1]), (255, 120, 120))
            return
        for w in wins:
            self.out(T("term_taskkill_ok", name=w.app.app_id + ".exe", pid=1000 + w.id * 4))
        for w in wins:
            d.wm.close(w)

    def _match(self, name, pool):
        n = name.lower().replace(".exe", "").replace(" ", "")
        for aid in pool:
            if n in (aid, T("app_" + aid).lower().replace(" ", "")):
                return aid
        return None

    def c_appdelete(self, arg):
        """appdelete /app <name|*>   /download <name|*>   /systemapp <name|*>"""
        import apps as registry
        parts = arg.split(None, 1)
        if len(parts) < 2 or parts[0].lower() not in ("/app", "/download", "/systemapp"):
            self.out(T("term_appdel_usage"), (255, 200, 100))
            return
        mode, name = parts[0].lower(), parts[1].strip()
        downloaded = [a for a in self.shell.data.get("installed", [])]
        system = [a for a in registry.PREINSTALLED if a not in self.shell.data.get("removed_apps", [])]
        loader = [] if self.shell.data.get("mirload_missing") else ["mirload"]
        pool = {"/app": downloaded + system + loader, "/download": downloaded, "/systemapp": system + loader}[mode]
        targets = list(pool) if name == "*" else [a for a in [self._match(name, pool)] if a]
        if not targets:
            self.out(T("term_appdel_none", name=name), (255, 120, 120))
            return
        closing_self = "terminal" in targets
        targets = [t for t in targets if t != "terminal"] + (["terminal"] if closing_self else [])
        for aid in targets:
            label = "mirload.exe" if aid == "mirload" else T("app_" + aid)
            self.out(T("term_appdel_ok", name=label), (255, 160, 120))
            self.shell.remove_app(aid)
        if "mirload" in targets:
            self.out(T("term_appdel_mirload"), (255, 90, 90))

    def update(self, dt):
        if self.matrix is not None:
            self.matrix += dt
        if self.pending:
            what, t = self.pending
            t -= dt
            if t <= 0:
                self.pending = None
                getattr(self.shell, what)()
            else:
                self.pending = (what, t)

    @property
    def focus(self):
        """For the phone keyboard: Terminal is 'typing' while its window is in front."""
        d = getattr(self.shell, "desktop", None)
        try:
            return bool(d and self.window in d.wm.windows and d.wm.focused() is self.window)
        except Exception:
            return False

    def on_event(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and getattr(ev, "button", 1) == 1:
            from system import android
            if android.ANDROID and android.CURRENT is not None:
                android.CURRENT.auto_open(self)
        if self.matrix is not None and ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.matrix = None          # any key leaves the matrix rain
            return
        if ev.type == pygame.TEXTINPUT:
            self.cur = self.cur[:self.cpos] + ev.text + self.cur[self.cpos:]
            self.cpos += len(ev.text)
            self.scroll = 0
        elif ev.type == pygame.KEYDOWN:
            k = ev.key
            mods = getattr(ev, "mod", 0) or pygame.key.get_mods()
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                c = self.cur
                self.cur, self.cpos = "", 0
                self.run(c)
                self.scroll = 0
            elif k == pygame.K_BACKSPACE and self.cpos > 0:
                self.cur = self.cur[:self.cpos - 1] + self.cur[self.cpos:]
                self.cpos -= 1
            elif k == pygame.K_DELETE:
                self.cur = self.cur[:self.cpos] + self.cur[self.cpos + 1:]
            elif k == pygame.K_LEFT:
                self.cpos = max(0, self.cpos - 1)
            elif k == pygame.K_RIGHT:
                self.cpos = min(len(self.cur), self.cpos + 1)
            elif k == pygame.K_UP and self.hist:
                self.hidx = max(0, self.hidx - 1)
                self.cur = self.hist[self.hidx]
                self.cpos = len(self.cur)
            elif k == pygame.K_DOWN and self.hist:
                self.hidx = min(len(self.hist), self.hidx + 1)
                self.cur = self.hist[self.hidx] if self.hidx < len(self.hist) else ""
                self.cpos = len(self.cur)
            elif k == pygame.K_ESCAPE:
                self.cur, self.cpos = "", 0
        elif ev.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, self.scroll + ev.y * 3)

    def draw(self, s):
        w, h = self.w, self.h
        s.fill(self.bg)
        if self.matrix is not None:
            self.draw_matrix(s)
            return
        rows = (h - 12) // LH
        all_lines = list(self.lines) + [(self.prompt() + self.cur, None)]
        max_scroll = max(0, len(all_lines) - rows)
        self.scroll = min(self.scroll, max_scroll)
        start = max(0, len(all_lines) - rows - self.scroll)
        vis = all_lines[start:start + rows]
        y = 6
        for i, (ln, col) in enumerate(vis):
            if ln:
                ui.text(s, ln, (8, y), FS, col or self.fg, mono=True, maxw=w - 16)
            if start + i == len(all_lines) - 1 and int(time.time() * 2) % 2 == 0:
                cx = 8 + ui.text_w(self.prompt() + self.cur[:self.cpos], FS, mono=True)
                pygame.draw.rect(s, self.fg, (cx, y + LH - 5, 9, 2))
            y += LH

    def draw_matrix(self, s):
        import random
        w, h = self.w, self.h
        rnd = random.Random(7)
        cols = w // 14
        for c in range(cols):
            speed = 60 + rnd.random() * 140
            start = rnd.random() * h
            head = (start + self.matrix * speed) % (h + 200) - 100
            for k in range(14):
                y = int(head - k * 16)
                if 0 <= y < h:
                    ch = chr(0x30 + (c * 7 + k * 13 + int(self.matrix * 8)) % 42)
                    g = max(40, 255 - k * 18)
                    ui.text(s, ch, (c * 14 + 2, y), 14, (180, 255, 180) if k == 0 else (0, g, 60), mono=True)
        ui.text(s, T("term_matrix_exit"), (w - 10, h - 20), 11, (0, 160, 60), anchor="topright", mono=True)
