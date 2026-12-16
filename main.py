"""Mericigo 11 - a fake Windows-like operating system simulation.

Run with:  python main.py
Everything is virtual: nothing is downloaded from the internet and no real
.exe files are created.
"""
import os
import sys
import traceback

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
# Smooth (not blocky) scaling when the 1280x720 picture is stretched to the
# monitor in fullscreen. Must be set before pygame creates the window.
os.environ.setdefault("PYGAME_FORCE_SCALE", "photo")
os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "1")
if hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ:
    # phone/tablet: always blend pixels when stretching 1280x720 to the big screen
    os.environ["PYGAME_FORCE_SCALE"] = "photo"
    os.environ["SDL_RENDER_SCALE_QUALITY"] = "linear"

import pygame  # noqa: E402

import lang  # noqa: E402
from lang import T  # noqa: E402
from system import ui, storage, wallpaper, icons  # noqa: E402
from system.ui import W, H  # noqa: E402
from system.downloads import DownloadManager  # noqa: E402
import apps  # noqa: E402


class Shell:
    def __init__(self, headless=False):
        pygame.init()
        storage.remove_legacy()
        from system import badges
        badges.badge_dir()          # __badges__ exists from the first start
        self.data, self.data_status = storage.load()
        self.fullscreen = False
        self.fs_hint_t = 0.0
        # bootable ISO (VirtualBox): always fullscreen; warn if nothing can be saved
        self.kiosk = os.environ.get("MERICIGO_KIOSK") == "1"
        self.no_persist = os.environ.get("MERICIGO_NO_PERSIST") == "1"
        self.persist_warn_t = 14.0 if self.no_persist else 0.0
        self.apply_display(self.kiosk or bool(self.data.get("start_fullscreen")))
        self.clock = pygame.time.Clock()
        self.running = True
        import time as _time
        self.started_at = _time.time()
        # before setup: the saved language, or English if nothing is saved
        lang.set_lang(self.data.get("lang", "en") if self.data_status == "ok" else "en")
        ui.set_theme(self.data.get("theme", "light"))
        self.lang_after_reset = None
        from system.viruses import VirusManager, apply_renames
        self.viruses = VirusManager(self)
        from system.antivirus import Antivirus
        self.av = Antivirus(self)
        apply_renames(self.data)
        self.watch_t = 0.0
        self.bsod_plan = None          # [count, seconds left] from the Terminal "bluescreen" command
        self.downloads = DownloadManager(self)
        self.desktop = None
        self.notifications = []
        self.pending_toasts = []       # shown when the desktop opens (e.g. a badge won on a blue screen)
        self.sys_crash_t = 0.0
        self.screen_obj = None
        from system.boot import BootScreen
        self.goto(BootScreen(self, "boot"))

    # ------------------------------------------------------------ state
    def goto(self, scr):
        self.screen_obj = scr

    def after_boot(self):
        """data.dll missing -> setup, readable -> lock screen, unreadable -> error screen."""
        if storage.exists():
            self.data, self.data_status = storage.load()
        else:
            self.data, self.data_status = storage.default_data(), "new"
        if self.data_status == "ok":
            lang.set_lang(self.data.get("lang", "en"))
        else:
            # setup after a reset keeps the language that was saved; otherwise English
            lang.set_lang(self.lang_after_reset or "en")
        ui.set_theme(self.data.get("theme", "light"))
        from system.viruses import apply_renames
        apply_renames(self.data)
        if self.data_status == "damaged":
            from system.damaged import DamagedScreen
            self.goto(DamagedScreen(self))
        elif self.data_status == "ok" and self.data.get("mirload_missing"):
            # the boot loader was deleted: nothing starts until the PC is reset
            from system.loader import LoaderMissingScreen
            self.goto(LoaderMissingScreen(self))
        elif self.data_status == "ok" and str(self.data.get("infected", "")).startswith("wipe:"):
            # OWNER wiper virus: stays until data.dll is deleted by hand
            from system.wiper import WiperScreen
            self.goto(WiperScreen(self, self.data["infected"][5:], wiping=False))
        elif self.data_status == "ok" and self.data.get("infected"):
            # a fake virus crashed Mericigo: crash screen on every start until a reset
            from system.crash import CrashScreen
            self.goto(CrashScreen(self, self.data["infected"]))
        elif self.data_status == "ok":
            from system.lock import LockScreen
            self.goto(LockScreen(self))
        else:
            from system.setup import SetupScreen
            self.goto(SetupScreen(self))

    def save(self, create=False):
        # data.dll is only created when setup finishes; never overwrite a damaged one
        if not self.data.get("setup_done") or self.data_status == "damaged":
            return
        if not create and not storage.exists():
            # data.dll was deleted while running: the user data is gone, don't write it back
            self.data_lost()
            return
        try:
            storage.save(self.data)
        except Exception as e:
            print("Save failed:", e)

    @property
    def user(self):
        return self.data["user"]

    def avatar_color(self):
        return ui.AVATAR_COLORS[self.user.get("avatar", 0) % len(ui.AVATAR_COLORS)]

    def wallpaper(self):
        return wallpaper.make(self.data.get("wallpaper", 0))

    # ------------------------------------------------------------ setup / session
    def finish_setup(self, info):
        d = self.data
        d["setup_done"] = True
        self.data_status = "ok"
        d["lang"] = info["lang"]
        d["region"] = info["region"]
        d["user"] = {"name": info["name"], "avatar": info["avatar"]}
        storage.set_password(d, info["pw"])
        storage.files(d, "Documents")[:] = [
            {"name": T("readme_name"), "type": "txt", "content": T("readme_body", name=info["name"])}
        ]
        self.save(create=True)
        self.start_session()

    def check_password(self, pw):
        return storage.check_password(self.data, pw)

    def start_session(self):
        from system.desktop import Desktop
        if self.desktop is None:
            self.desktop = Desktop(self)
        self.goto(self.desktop)
        for n in self.pending_toasts:
            self.notifications.insert(0, n)
            self.desktop.toast(n["title"], n["body"], n["icon"], n["action"])
        self.pending_toasts = []

    def lock(self):
        from system import ownerpack as _op
        _op.event(self, "use:lock")
        if not self.data.get("setup_done"):
            return
        if self.desktop:
            self.desktop.close_menus()
        from system.lock import LockScreen
        self.goto(LockScreen(self))

    def restart(self):
        from system.boot import BootScreen
        self.goto(BootScreen(self, "restart"))

    def shutdown(self):
        from system.boot import BootScreen
        self.goto(BootScreen(self, "shutdown"))

    def end_session(self):
        """Called by restart/shutdown animations: close every window, stop every effect."""
        self.viruses.clear()
        self.desktop = None
        self.downloads = DownloadManager(self)
        self.notifications = []

    def reset_pc(self):
        """Settings / damaged screen: straight to the 1-minute reset screen."""
        from system.reset import ResetScreen
        self.goto(ResetScreen(self, "progress"))

    def wipe_for_reset(self):
        """Reset screen reached 100%: delete data.dll and leftovers, forget everything."""
        self.lang_after_reset = lang.current()
        storage.wipe()
        storage.remove_legacy()
        from system import realweb
        realweb.wipe_all()            # downloaded files + browser profile
        self.data, self.data_status = storage.default_data(), "new"
        self.bsod_plan = None
        self.sys_crash_t = 0.0
        import lang as _l
        _l.OVERRIDES.clear()
        self.end_session()

    def data_lost(self):
        """data.dll disappeared while running (deleted by hand): delete all user data
        from memory too, close everything and start setup again."""
        if self.data_status != "ok":
            return
        self.lang_after_reset = lang.current()
        storage.wipe()          # remove a leftover data.dll.tmp too
        from system import realweb
        realweb.wipe_all()
        self.data, self.data_status = storage.default_data(), "new"
        self.bsod_plan = None
        lang.OVERRIDES.clear()
        self.end_session()
        self.after_reset()

    def schedule_bsod(self, count, secs):
        self.bsod_plan = [int(count), float(secs)]

    def cancel_bsod(self):
        self.bsod_plan = None

    def manual_crash(self, count):
        """Terminal 'bluescreen': show the crash screen `count` times, then boot normally.
        These never trigger the automatic reset and never delete data."""
        if self.data_status != "ok" or not self.data.get("setup_done"):
            return
        self.data["infected"] = "cmd"
        self.data["cmd_crashes_left"] = int(count)
        self.save()
        self.end_session()
        from system.crash import CrashScreen
        self.goto(CrashScreen(self, "cmd"))

    def virus_crash(self, vid):
        """A fake GDI virus finished: Mericigo 'crashes' -> boot logo -> crash screen."""
        self.data["infected"] = vid
        self.save()
        if self.data_status != "ok":
            return
        self.end_session()
        from system.boot import BootScreen
        self.goto(BootScreen(self, "crashboot"))

    def virus_mirload(self, vid):
        """OWNER virus: deletes the (fake) mirload.exe -> the PC won't start until reset."""
        self.remove_app("mirload")
        self.stop_virus_effects()
        if self.data_status != "ok":
            return
        self.end_session()
        from system.boot import BootScreen
        self.goto(BootScreen(self, "crashboot"))

    def virus_wipe(self, vid):
        """OWNER virus: wipes the fake PC; only deleting data.dll gets rid of it."""
        self.stop_virus_effects()
        self.data["infected"] = "wipe:" + vid
        self.save()
        if self.data_status != "ok":
            return
        self.end_session()
        from system.wiper import WiperScreen
        self.goto(WiperScreen(self, vid))

    def stop_virus_effects(self):
        try:
            self.viruses.gdi = None
            self.viruses._undo_shake()
        except Exception:
            pass
        try:
            from system import sound
            sound.fan_stop()
        except Exception:
            pass

    def after_reset(self):
        """Short boot logo, then setup from the first step."""
        ui.set_theme("light")
        from system.boot import BootScreen
        self.goto(BootScreen(self, "postreset"))

    # ------------------------------------------------------------ preferences
    def set_language(self, code):
        from system import ownerpack as _op
        _op.event(self, "use:lang")
        lang.set_lang(code)
        self.data["lang"] = code
        self.save()

    def set_theme(self, name):
        from system import ownerpack as _op
        if name == "dark":
            _op.event(self, "use:dark")
        ui.set_theme(name)
        self.data["theme"] = name
        self.save()

    def set_wallpaper(self, idx):
        from system import ownerpack as _op
        _op.event(self, "use:wallpaper")
        self.data["wallpaper"] = idx
        self.save()

    # ------------------------------------------------------------ apps
    def installed_apps(self):
        removed = self.data.get("removed_apps", [])
        inst = [a for a in apps.downloadable() if a in self.data.get("installed", [])]
        return [a for a in apps.PREINSTALLED + inst if a not in removed]

    def is_installed(self, app_id):
        if app_id in self.data.get("removed_apps", []):
            return False          # deleted with the appdelete command
        return app_id in apps.PREINSTALLED or app_id in self.data.get("installed", [])

    def install(self, app_id):
        from system import ownerpack as _op
        if app_id not in self.data.get("installed", []):
            _op.stat(self, "installs")
        inst = self.data.setdefault("installed", [])
        if app_id not in inst:
            inst.append(app_id)
        self.save()
        self.notify(T("installed_title"), T("installed_body", name=T("app_" + app_id)), app_id)

    def uninstall(self, app_id):
        if app_id in apps.PREINSTALLED:
            return
        inst = self.data.setdefault("installed", [])
        if app_id in inst:
            inst.remove(app_id)
        if self.desktop:
            for w in self.desktop.wm.find_app(app_id):
                self.desktop.wm.close(w)
        self.data.get("icon_pos", {}).pop("app:" + app_id, None)
        self.save()
        self.notify(T("uninstalled_title"), T("uninstalled_body", name=T("app_" + app_id)), "settings")

    def open_app(self, aid, **kw):
        from system import ownerpack as _op
        _op.event(self, "app:" + aid)
        if not self.desktop:
            return None
        if aid not in apps.SYSTEM_ONLY and not self.is_installed(aid):
            self.notify(T("not_installed_title"), T("not_installed_body", name=T("app_" + aid)), "browser")
            return None
        existing = self.desktop.wm.find_app(aid)
        app = apps.create(aid, self, **kw)
        if app.single_instance and existing:
            win = existing[0]
            self.desktop.wm.focus(win)
            if hasattr(win.app, "reopen"):
                win.app.reopen(**kw)
            return win
        self.desktop.close_menus()
        return self.desktop.wm.open(app)

    # ------------------------------------------------------------ real files
    def add_real_file(self, folder, stored, name):
        from system import realweb
        size = 0
        try:
            size = os.path.getsize(os.path.join(realweb.files_dir(), stored))
        except OSError:
            pass
        entry = storage.add_file(self.data, folder, {"name": name, "type": "real", "file": stored, "size": size})
        self.save()
        return entry

    def web_downloads(self):
        """Files downloaded on real web pages land in Mericigo's Downloads folder."""
        from system import realweb
        if realweb.ENGINE is None:
            return
        for kind, guid, name in realweb.ENGINE.poll():
            if kind == "dl_begin":
                self.notify(T("web_dl_begin"), name, "browser")
            elif kind == "dl_canceled":
                self.notify(T("web_dl_fail"), name, "browser")
            elif kind == "dl_completed" and self.data_status == "ok":
                src = os.path.join(realweb.files_dir(), ".incoming", guid)
                if not os.path.exists(src):
                    continue
                try:
                    stored = realweb.store_file(src, name)
                except OSError:
                    continue
                entry = self.add_real_file("Downloads", stored, name)
                from system import ownerpack
                ownerpack.stat(self, "downloads")
                self.notify(T("dl_done_title"), T("web_dl_done", name=entry["name"]), "browser",
                            action=lambda: self.open_app("explorer", folder="Downloads"))

    def import_dropped(self, path):
        """PC: a real file dropped onto the Mericigo window is copied to the Desktop."""
        from system import realweb
        if not self.desktop or self.data_status != "ok" or not os.path.isfile(path):
            if os.path.isdir(path) and self.desktop:
                self.notify(T("drop_title"), T("drop_folder"), "explorer")
            return
        try:
            if os.path.getsize(path) > 2 * 1024 ** 3:
                self.notify(T("drop_title"), T("drop_big"), "explorer")
                return
            name = os.path.basename(path)
            stored = realweb.store_file(path, name, move=False)
        except OSError:
            return
        entry = self.add_real_file("Desktop", stored, name)
        self.notify(T("drop_title"), T("drop_done", name=entry["name"]), "explorer")

    def open_real(self, folder, f):
        from system import realweb
        ext = realweb.ext_of(f["name"])
        path = realweb.real_path(f)
        if not os.path.exists(path):
            self.notify(T("real_missing_title"), f["name"], "explorer")
            return None
        if ext in realweb.BLOCKED_EXT:
            self.notify(T("real_blocked_title"), T("real_blocked", name=f["name"]), "antivirus")
            return None
        if ext in realweb.IMAGE_EXT:
            return self.open_app("photos", path=path, name=f["name"])
        if ext in realweb.AUDIO_EXT:
            return self.open_app("music", real=path, name=f["name"])
        # video, pdf, html and others: the real browser opens them
        if realweb.available():
            from pathlib import Path
            return self.open_app("browser", url="file:///" + Path(path).as_posix().lstrip("/"))
        self.notify(T("no_app_title"), T("real_noapp", name=f["name"]), "explorer")
        return None

    def open_file(self, folder, f):
        ftype = f.get("type")
        if ftype == "real":
            return self.open_real(folder, f)
        if ftype == "exe":
            aid = str(f.get("app"))
            if aid.startswith("v:") and self.av.smartscreen:
                return self.open_app("smartscreen", vid=aid[2:])     # unrecognized app warning
            return self.open_app("installer", app_id=aid)
        if ftype == "txt":
            if self.is_installed("notepad"):
                return self.open_app("notepad", folder=folder, name=f["name"])
            self.notify(T("no_app_title"), T("no_app_txt"), "notepad")
        return None

    def notify(self, title, body, icon="settings", action=None):
        import time
        self.notifications.insert(0, {"title": title, "body": body, "icon": icon, "time": time.time(), "action": action})
        del self.notifications[30:]
        if self.desktop:
            self.desktop.toast(title, body, icon, action)
        elif icon == "badges":
            self.pending_toasts.append(self.notifications[0])

    # ------------------------------------------------------------ C: drive, appdelete
    def delete_system_entry(self, f):
        """Delete something on the virtual C: drive (from File Explorer)."""
        from system import sysdrive, badges
        t = f.get("type")
        if t == "sysapp":
            self.remove_app(f["app"])
            return
        if t == "sysvirus":
            self.av.remove_files(f["app"][2:])
            self.save()
            return
        path = f["path"]
        dl = sysdrive.deleted(self)
        if path not in dl:
            dl.append(path)
        if path == sysdrive.MIRLOAD:
            self.data["mirload_missing"] = True
            self.notify(T("app_explorer"), T("mirload_deleted"), "explorer")
        self.save()
        if path in sysdrive.CRITICAL:
            badges.unlock(self, "sysfiles")
            self.sys_crash_t = 2.5          # Windows/System32 gone: blue screen in a moment

    def remove_app(self, aid):
        """appdelete: remove any app, even system apps (until the PC is reset)."""
        if aid == "mirload":
            from system import sysdrive
            dl = sysdrive.deleted(self)
            if sysdrive.MIRLOAD not in dl:
                dl.append(sysdrive.MIRLOAD)
            self.data["mirload_missing"] = True
            self.save()
            return True
        if aid in apps.PREINSTALLED:
            rem = self.data.setdefault("removed_apps", [])
            if aid not in rem:
                rem.append(aid)
        elif aid in self.data.get("installed", []):
            self.data["installed"].remove(aid)
        else:
            return False
        self.data.get("icon_pos", {}).pop("app:" + aid, None)
        if self.desktop:
            for w in self.desktop.wm.find_app(aid):
                self.desktop.wm.close(w)
        self.save()
        return True

    def system_crash(self):
        """Windows / System32 deleted: blue screen now, every start, until a reset."""
        if self.data_status != "ok":
            return
        self.data["infected"] = "sysfiles"
        self.save()
        self.end_session()
        from system.crash import CrashScreen
        self.goto(CrashScreen(self, "sysfiles"))

    # ------------------------------------------------------------ fake viruses (free.hack)
    def install_virus(self, vid):
        """Setup finished: the virus goes to C:\\Program Files\\free.hack and gets a desktop
        icon. It does NOT start by itself; the antivirus (if on) detects it now."""
        inst = self.data.setdefault("virus_installed", [])
        if vid not in inst:
            inst.append(vid)
        self.save()
        self.av.detect(vid, "installed")

    def run_virus(self, vid):
        """Double-click on an installed virus."""
        if vid in self.data.get("blocked_viruses", []):
            from system.viruses import exe_name
            self.notify(T("vc_block_title"), T("vc_blocked", n=exe_name(vid)), "antivirus")
            return
        if self.av.on:
            from system import sound
            sound.alarm()
            self.av.log(vid, "blocked")
            self.save()
            self.open_app("avalert", vid=vid)
            return
        self.viruses.start(vid)

    def app_crashed(self, win, e):
        traceback.print_exc()
        if self.desktop and win in self.desktop.wm.windows:
            self.desktop.wm.close(win)
            self.notify(T("crash_title"), T("crash_body", name=win.title), "settings")

    # ------------------------------------------------------------ loop
    def _make_window(self, fullscreen):
        """Create (or recreate) the window. SCALED keeps the logical size at
        1280x720: in fullscreen SDL stretches it to the whole monitor, keeps
        16:9 with black bars and maps mouse positions back to 1280x720."""
        from system import android
        if android.ANDROID:
            fullscreen = True                  # a phone app is always fullscreen
        flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0)
        try:
            return pygame.display.set_mode((W, H), flags)
        except pygame.error:
            pass
        # Some drivers can't rebuild a SCALED renderer in place: restart the
        # display subsystem and try again.
        try:
            pygame.display.quit()
            pygame.display.init()
            return pygame.display.set_mode((W, H), flags)
        except pygame.error:
            pass
        return pygame.display.set_mode((W, H), pygame.FULLSCREEN if fullscreen else 0)

    def apply_display(self, fullscreen):
        self.screen = self._make_window(fullscreen)
        try:
            self.fullscreen = bool(pygame.display.is_fullscreen())
        except Exception:
            self.fullscreen = fullscreen
        pygame.display.set_caption("Mericigo 11")
        try:
            ic = pygame.Surface((32, 32), pygame.SRCALPHA)
            ui.logo(ic, (16, 16), 28)
            pygame.display.set_icon(ic)
        except Exception:
            pass
        try:
            from system import android
            if android.ANDROID:
                pygame.key.stop_text_input()     # phone: keyboard only when typing
            else:
                pygame.key.start_text_input()
            pygame.key.set_repeat(400, 35)
        except Exception:
            pass
        # mouse position may have jumped: let hover states refresh
        try:
            pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=pygame.mouse.get_pos(), rel=(0, 0), buttons=(0, 0, 0)))
        except Exception:
            pass
        if self.fullscreen and not getattr(self, "kiosk", False):
            self.fs_hint_t = 3.5

    def set_fullscreen(self, on):
        if bool(on) != self.fullscreen:
            self.apply_display(bool(on))

    def toggle_fullscreen(self):
        from system import ownerpack as _op
        _op.event(self, "use:fullscreen")
        if getattr(self, "kiosk", False):
            return          # inside the virtual machine Mericigo is the whole screen
        self.set_fullscreen(not self.fullscreen)

    def set_start_fullscreen(self, on):
        self.data["start_fullscreen"] = bool(on)
        self.save()

    def monitor_size(self):
        try:
            return pygame.display.get_desktop_sizes()[0]
        except Exception:
            info = pygame.display.Info()
            return (info.current_w, info.current_h)

    def draw_persist_warning(self, surf):
        a = min(1.0, self.persist_warn_t / 0.5)
        msg = T("nopersist_warn")
        w = ui.text_w(msg, 14) + 40
        box = pygame.Surface((w, 40), pygame.SRCALPHA)
        pygame.draw.rect(box, (190, 30, 30, 235), box.get_rect(), border_radius=20)
        ui.text(box, msg, (w // 2, 20), 14, (255, 255, 255), anchor="center")
        box.set_alpha(int(255 * a))
        surf.blit(box, (W // 2 - w // 2, H - 100))

    def draw_fs_hint(self, surf):
        if self.fs_hint_t <= 0 or not self.fullscreen:
            return
        a = min(1.0, self.fs_hint_t / 0.4)
        msg = T("fs_hint")
        w = ui.text_w(msg, 15) + 40
        box = pygame.Surface((w, 44), pygame.SRCALPHA)
        pygame.draw.rect(box, (20, 20, 24, 220), box.get_rect(), border_radius=22)
        ui.text(box, msg, (w // 2, 22), 15, (255, 255, 255), anchor="center")
        box.set_alpha(int(255 * a))
        surf.blit(box, (W // 2 - w // 2, 24))

    def step(self, events, dt):
        from system import android
        if android.ANDROID:
            if not hasattr(self, "touch"):
                self.touch = android.CURRENT or android.Touch()
                self.touch.shell = self
            events = self.touch.filter(events)
        for ev in events:
            if ev.type == pygame.QUIT:
                self.running = False
                continue
            if ev.type == getattr(pygame, "DROPFILE", -1):
                self.import_dropped(ev.file)      # a real file dragged onto the window
                continue
            if ev.type == pygame.KEYDOWN:
                # F11 or Alt+Enter toggle fullscreen. Escape is left to the apps.
                mods = getattr(ev, "mod", 0) or pygame.key.get_mods()
                if ev.key == pygame.K_F11 or (ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and mods & pygame.KMOD_ALT):
                    self.toggle_fullscreen()
                    continue
            self.screen_obj.handle(ev)
        if android.ANDROID:
            self.touch.after_events()
        self.downloads.update(dt)
        self.web_downloads()
        if self.sys_crash_t > 0:
            self.sys_crash_t -= dt
            if self.sys_crash_t <= 0:
                self.system_crash()
        # a blue screen planned with the Terminal "bluescreen" command
        if self.bsod_plan:
            self.bsod_plan[1] -= dt
            if self.bsod_plan[1] <= 0:
                count = self.bsod_plan[0]
                self.bsod_plan = None
                self.manual_crash(count)
        # watch for data.dll being deleted by hand while Mericigo runs
        self.watch_t += dt
        if self.watch_t >= 1.0:
            self.watch_t = 0.0
            if self.data_status == "ok" and self.data.get("setup_done") and not storage.exists():
                from system.reset import ResetScreen
                if not isinstance(self.screen_obj, ResetScreen):
                    self.data_lost()
        if self.desktop and self.screen_obj is not self.desktop:
            self.desktop.update(dt, background=True)
        self.screen_obj.update(dt)
        self.screen_obj.draw(self.screen)
        self.viruses.update(dt)
        self.viruses.apply(self.screen)
        if self.fs_hint_t > 0:
            self.fs_hint_t -= dt
            self.draw_fs_hint(self.screen)
        if self.persist_warn_t > 0:
            self.persist_warn_t -= dt
            self.draw_persist_warning(self.screen)
        if android.ANDROID:
            self.touch.draw(self.screen)
            try:
                from system import androidweb
                androidweb.end_frame()
            except Exception:
                pass

    def run(self):
        while self.running:
            from system import android
            if android.ANDROID and hasattr(self, "touch"):
                busy = bool(self.viruses.gdi) or bool(self.downloads.active())
                dt = self.clock.tick(self.touch.fps(busy)) / 1000.0
            else:
                dt = self.clock.tick(60) / 1000.0
            dt = min(dt, 0.1)
            self.step(pygame.event.get(), dt)
            pygame.display.flip()
        self.save()
        from system import realweb
        realweb.shutdown()            # close the hidden Chrome
        pygame.quit()


def main():
    try:
        shell = Shell()
        shell.run()
    except Exception:
        # Write a log next to main.py so problems can be reported even when
        # started without a console (START.bat uses pythonw).
        with open(os.path.join(storage.DATA_DIR, "mericigo_error.log"), "w", encoding="utf-8") as f:
            traceback.print_exc(file=f)
        raise


if __name__ == "__main__":
    main()
