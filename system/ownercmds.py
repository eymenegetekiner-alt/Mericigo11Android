"""OWNER pack: 109 extra Terminal commands (unlocked with "Set To Owner")."""
import math
import random
import time
import lang
from system import storage

TR = lambda: lang.current() == "tr"


def L(tr, en):
    return tr if TR() else en


JOKES = [("Programcı neden gözlük takar? Çünkü C# göremez.", "Why do programmers wear glasses? Because they can't C#."),
         ("Bilgisayarım neden üşüdü? Windows açık kalmış.", "Why was the computer cold? It left its Windows open."),
         ("Bir byte ile bir bit kavga etmiş, bit kaybetmiş.", "A byte and a bit had a fight. The bit lost."),
         ("Mericigo'nun en sevdiği müzik? Algo-ritim.", "Mericigo's favourite music? Algo-rhythm.")]
FORTUNES = [("Bugün bir bug bulacaksın.", "You will find a bug today."),
            ("Şanslı sayın: 404.", "Your lucky number is 404."),
            ("Bir virüs kapıyı çalacak, antivirüsü açık tut.", "A virus will knock. Keep your antivirus on."),
            ("Yeni bir başarım yakında.", "A new achievement is near.")]
QUOTES = [("\"Önce çalıştır, sonra güzelleştir.\"", "\"Make it work, then make it pretty.\""),
          ("\"Her sorun yeni bir komuttur.\"", "\"Every problem is a new command.\"")]
RIDDLES = [("Ne kadar çok alırsan o kadar büyür? (cevap: çukur)", "The more you take, the bigger it gets? (answer: a hole)"),
           ("Klavyesi var ama kapısı yok? (cevap: bilgisayar)", "It has keys but no locks? (answer: a keyboard)")]


def _app(term, name):
    import apps as registry
    n = name.lower().replace(".exe", "").replace(" ", "")
    for aid in registry.REGISTRY:
        if n in (aid, lang.T("app_" + aid).lower().replace(" ", "")):
            return aid
    return None


def _file(term, name):
    return storage.find(term.shell.data, term.cwd, name)


def _hackbar(term, label):
    for p in (10, 35, 60, 85, 100):
        term.out(f"{label} [{'#' * (p // 5):20s}] {p}%", (120, 255, 120))


# each command: function(term, arg) -> None
def c_joke(t, a): t.out(L(*random.choice(JOKES)))
def c_fortune(t, a): t.out(L(*random.choice(FORTUNES)), (255, 220, 120))
def c_quote(t, a): t.out(L(*random.choice(QUOTES)))
def c_riddle(t, a): t.out(L(*random.choice(RIDDLES)))
def c_coin(t, a): t.out(random.choice([L("Yazı", "Heads"), L("Tura", "Tails")]))
def c_dice(t, a): t.out(L("Zar: ", "Dice: ") + str(random.randint(1, 6)))
def c_rand(t, a):
    try:
        lo, hi = (int(x) for x in a.split()) if a.strip() else (1, 100)
    except ValueError:
        lo, hi = 1, 100
    t.out(str(random.randint(min(lo, hi), max(lo, hi))))
def c_rps(t, a):
    opts = {"tas": 0, "taş": 0, "rock": 0, "kagit": 1, "kağıt": 1, "paper": 1, "makas": 2, "scissors": 2}
    if a.strip().lower() not in opts:
        t.out(L("Kullanım: rps taş|kağıt|makas", "Usage: rps rock|paper|scissors")); return
    me, cpu = opts[a.strip().lower()], random.randint(0, 2)
    names = [L("taş", "rock"), L("kağıt", "paper"), L("makas", "scissors")]
    res = [L("Berabere", "Draw"), L("Kazandın!", "You win!"), L("Kaybettin", "You lose")][(me - cpu) % 3]
    t.out(f"{names[me]} vs {names[cpu]}: {res}")
def c_reverse(t, a): t.out(a[::-1])
def c_upper(t, a): t.out(a.upper())
def c_lower(t, a): t.out(a.lower())
def c_length(t, a): t.out(str(len(a)))
def c_repeat(t, a):
    p = a.split(" ", 1)
    try:
        n = max(1, min(20, int(p[0])))
        for _ in range(n): t.out(p[1] if len(p) > 1 else "")
    except ValueError:
        t.out(L("Kullanım: repeat 3 metin", "Usage: repeat 3 text"))
def c_banner(t, a):
    txt = (a or "MERICIGO").upper()[:14]
    t.out("#" * (len(txt) * 2 + 6)); t.out("#  " + " ".join(txt) + "  #"); t.out("#" * (len(txt) * 2 + 6))
def c_cowsay(t, a):
    msg = a or "Moo!"
    t.out(" " + "_" * (len(msg) + 2)); t.out(f"< {msg} >"); t.out(" " + "-" * (len(msg) + 2))
    for ln in ("        \\   ^__^", "         \\  (oo)\\_______", "            (__)\\       )\\/\\", "                ||----w |", "                ||     ||"):
        t.out(ln)
def c_catsay(t, a):
    t.out(f"< {a or 'Miyav!'} >"); t.out("   \\  /\\_/\\"); t.out("     ( o.o )"); t.out("      > ^ <")
def c_sl(t, a):
    for ln in ("      ====        ________", "  _D _|  |_______/        \\__I_I_____", "   |(_)---  |   H\\________/ |   |", "   /     |  |   H  |  |     |   |", "  |      |  |   H  |__-----------------|", "  | ________|___H__/__|_____/[][]~\\_____|", "  |/ |   |-----------I_____I [][] []  D |", "__/ =| o |=-~~\\  /~~\\  /~~\\  /~~\\ ____Y___", " |/-=|___|=    ||    ||    ||    |_____/~\\", "  \\_/      \\O=====O=====O=====O_/      \\_/"):
        t.out(ln, (220, 220, 220))
def c_rainbow(t, a):
    cols = [(255, 80, 80), (255, 170, 60), (255, 240, 80), (90, 220, 110), (80, 170, 255), (170, 110, 255)]
    for i, c in enumerate(cols): t.out((a or "Mericigo 11") + "  " + "█" * (i + 3), c)
def c_face(t, a): t.out(random.choice(["(^_^)", "(>_<)", "(o_O)", "(-_-) zzz", "\\(^o^)/", "(T_T)", "(¬‿¬)"]))
def c_ascii(t, a):
    for ln in ("  __  __           _       _", " |  \\/  | ___ _ __(_) ___ (_) __ _  ___", " | |\\/| |/ _ \\ '__| |/ __|| |/ _` |/ _ \\", " | |  | |  __/ |  | | (__ | | (_| | (_) |", " |_|  |_|\\___|_|  |_|\\___||_|\\__, |\\___/", "                              |___/"):
        t.out(ln, (120, 200, 255))
def c_calc(t, a):
    allowed = set("0123456789+-*/().% ")
    if not a or not set(a) <= allowed:
        t.out(L("Kullanım: calc 2+3*4", "Usage: calc 2+3*4")); return
    try:
        t.out(str(eval(a, {"__builtins__": {}}, {})))
    except Exception:
        t.out(L("Hatalı ifade", "Invalid expression"))
def _num(t, a, f, usage):
    try:
        t.out(str(f(float(a.strip()))))
    except (ValueError, OverflowError):
        t.out(usage)
def c_sqrt(t, a): _num(t, a, lambda x: round(math.sqrt(abs(x)), 6), "sqrt 16")
def c_pow(t, a):
    try:
        b, e = (float(x) for x in a.split()); t.out(str(b ** min(e, 64)))
    except ValueError:
        t.out("pow 2 10")
def c_fact(t, a): _num(t, a, lambda x: math.factorial(int(min(max(x, 0), 30))), "fact 5")
def c_fib(t, a):
    try: n = max(1, min(30, int(a or 10)))
    except ValueError: n = 10
    f = [0, 1]
    while len(f) < n: f.append(f[-1] + f[-2])
    t.out(" ".join(map(str, f[:n])))
def c_prime(t, a):
    try: n = int(a)
    except ValueError:
        t.out("prime 97"); return
    p = n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))
    t.out(f"{n}: " + (L("asal", "prime") if p else L("asal değil", "not prime")))
def c_bin(t, a): _num(t, a, lambda x: bin(int(x)), "bin 10")
def c_hex(t, a): _num(t, a, lambda x: hex(int(x)), "hex 255")
def c_avg(t, a):
    try:
        v = [float(x) for x in a.split()]; t.out(str(round(sum(v) / len(v), 4)))
    except (ValueError, ZeroDivisionError):
        t.out("avg 1 2 3")
def c_pi(t, a): t.out("3.14159265358979323846")
def c_uptime(t, a):
    s = int(time.time() - t.shell.started_at); t.out(L(f"Açık kalma süresi: {s // 60} dk {s % 60} sn", f"Up for {s // 60} min {s % 60} s"))
def c_now(t, a): t.out(lang.fmt_date_long(time.localtime()) + "  " + lang.fmt_time(time.localtime(), seconds=True))
def c_year(t, a): t.out(str(time.localtime().tm_year))
def c_cal(t, a):
    import calendar
    lt = time.localtime()
    t.out(f"   {lang.month_name(lt.tm_mon)} {lt.tm_year}")
    t.out(" ".join(d[:2] for d in lang.days_short()))
    for wk in calendar.Calendar(0).monthdayscalendar(lt.tm_year, lt.tm_mon):
        t.out(" ".join(f"{d:2d}" if d else "  " for d in wk))
def c_hostname(t, a): t.out("MERICIGO-PC")
def c_ipconfig(t, a):
    for ln in ("Ethernet adapter Mericigo-Net:", "   IPv4 Address. . . : 10.11.0.42", "   Subnet Mask . . . : 255.255.255.0", "   Default Gateway . : 10.11.0.1"):
        t.out(ln)
def c_netstat(t, a):
    t.out("  Proto  Local Address        Foreign Address      State")
    for host in ("download.app:443", "free.hack:443", "news.mericigo:80"):
        t.out(f"  TCP    10.11.0.42:{random.randint(49152, 65000)}     {host:20s} ESTABLISHED")
def c_drives(t, a): t.out("C:\\  Mericigo 11   256 GB  (" + L("boş: 191 GB", "free: 191 GB") + ")")
def c_mem(t, a): t.out(L(f"Bellek: {random.randint(3, 6)},{random.randint(0, 9)} GB / 16 GB kullanılıyor", f"Memory: {random.randint(3, 6)}.{random.randint(0, 9)} GB / 16 GB in use"))
def c_cpu(t, a): t.out(f"Mericigo Virtual CPU @ 3.20GHz  -  {random.randint(3, 40)}%")
def c_gpu(t, a): t.out("Mericigo Pixel Engine 11  -  1280x720 @ 60 Hz")
def c_battery(t, a): t.out(L("Pil: %100 (fişe takılı)", "Battery: 100% (plugged in)"))
def c_users(t, a): t.out(t.shell.user.get("name", "user") + L("  (yönetici, OWNER)", "  (administrator, OWNER)"))
def c_env(t, a):
    for k, v in (("USERNAME", t.shell.user.get("name")), ("OS", "Mericigo_11"), ("LANG", lang.current()), ("OWNER", "1")):
        t.out(f"{k}={v}")
def c_path(t, a): t.out("C:\\Windows\\System32;C:\\Windows;C:\\Program Files\\Mericigo")
def c_open(t, a):
    aid = _app(t, a)
    if aid and t.shell.is_installed(aid): t.shell.open_app(aid)
    else: t.out(L("Uygulama bulunamadı veya yüklü değil.", "App not found or not installed."))
def c_close(t, a):
    aid = _app(t, a); d = t.shell.desktop
    wins = d.wm.find_app(aid) if (aid and d) else []
    for w in wins: d.wm.close(w)
    t.out(L(f"{len(wins)} pencere kapatıldı.", f"{len(wins)} window(s) closed."))
def c_lock(t, a): t.pending = ("lock", 0.5)
def c_restart(t, a): t.pending = ("restart", 0.8)
def c_theme(t, a):
    m = a.strip().lower()
    if m in ("dark", "koyu"): t.shell.set_theme("dark")
    elif m in ("light", "açık", "acik"): t.shell.set_theme("light")
    else: t.out("theme dark|light")
def c_wallpaper(t, a):
    try: t.shell.set_wallpaper(int(a) % 5); t.out("OK")
    except ValueError: t.out("wallpaper 0-4")
def c_lang(t, a):
    if a.strip() in ("tr", "en"): t.shell.set_language(a.strip())
    else: t.out("lang tr|en")
def c_fullscreen(t, a): t.shell.toggle_fullscreen()
def c_notify(t, a): t.shell.notify("Terminal", a or "Merhaba!", "terminal")
def c_av(t, a):
    if a.strip() in ("on", "off"): t.shell.av.set_on(a.strip() == "on")
    else: t.out("av on|off")
def c_smartscreen(t, a):
    if a.strip() in ("on", "off"): t.shell.av.set_smartscreen(a.strip() == "on"); t.out("OK")
    else: t.out("smartscreen on|off")
def c_apps(t, a):
    for aid in t.shell.installed_apps(): t.out("  " + lang.T("app_" + aid))
def c_install(t, a):
    import apps as registry
    aid = _app(t, a)
    if aid in registry.downloadable(): t.shell.install(aid); t.out(L("Kuruldu: ", "Installed: ") + lang.T("app_" + aid))
    else: t.out(L("download.app'te böyle bir uygulama yok.", "No such app on download.app."))
def c_uninstall(t, a):
    aid = _app(t, a)
    if aid and aid in t.shell.data.get("installed", []): t.shell.uninstall(aid)
    else: t.out(L("Kurulu değil.", "Not installed."))
def c_download(t, a):
    import apps as registry
    aid = _app(t, a)
    if aid in registry.downloadable(): t.shell.downloads.start(aid); t.out(L("İndiriliyor...", "Downloading..."))
    else: t.out(L("Bulunamadı.", "Not found."))
def c_viruses(t, a):
    from system import viruses as vz
    for v in vz.visible_order(): t.out(f"  {vz.exe_name(v):30s} {vz.VIRUSES[v][1] * '☠'}")
def c_virus(t, a):
    from system import viruses as vz
    n = a.strip().lower().replace(".exe", "")
    for v in vz.visible_order():
        if n in (v, lang.T("app_v:" + v).lower()):
            t.out(L("Çalıştırılıyor: ", "Running: ") + vz.exe_name(v), (255, 120, 120)); t.shell.viruses.start(v); return
    t.out(L("Virüs bulunamadı. Liste: viruses", "Virus not found. List: viruses"))
def c_badges(t, a):
    from system import badges
    got = badges.unlocked()
    t.out(L(f"{len(got)} başarım kazanıldı.", f"{len(got)} achievements unlocked."))
def c_ls(t, a): t.run("dir")
def c_cat(t, a): t.run("type " + a)
def c_touch(t, a):
    if not a: t.out("touch dosya.txt"); return
    n = a if a.endswith(".txt") else a + ".txt"
    storage.add_file(t.shell.data, t.cwd, {"name": n, "type": "txt", "content": ""}); t.shell.save(); t.out("OK")
def c_write(t, a):
    p = a.split(" ", 1)
    if len(p) < 2: t.out("write dosya.txt metin"); return
    n = p[0] if p[0].endswith(".txt") else p[0] + ".txt"
    storage.add_file(t.shell.data, t.cwd, {"name": n, "type": "txt", "content": p[1]}, replace=True); t.shell.save(); t.out("OK")
def c_append(t, a):
    p = a.split(" ", 1); f = _file(t, p[0]) if p else None
    if not f or f.get("type") != "txt" or len(p) < 2: t.out("append dosya.txt metin"); return
    f["content"] = f.get("content", "") + "\n" + p[1]; t.shell.save(); t.out("OK")
def c_del(t, a):
    if storage.delete_file(t.shell.data, t.cwd, a): t.shell.save(); t.out(L("Silindi.", "Deleted."))
    else: t.out(L("Dosya bulunamadı.", "File not found."))
def c_ren(t, a):
    p = a.split()
    f = _file(t, p[0]) if len(p) == 2 else None
    if not f: t.out("ren eski.txt yeni.txt"); return
    f["name"] = storage.unique_name(t.shell.data, t.cwd, p[1]); t.shell.save(); t.out("OK")
def c_copy(t, a):
    p = a.split(); f = _file(t, p[0]) if len(p) == 2 else None
    dest = {x.lower(): x for x in storage.FOLDERS}.get(p[1].lower()) if len(p) == 2 else None
    if not f or not dest: t.out("copy dosya.txt Documents"); return
    storage.add_file(t.shell.data, dest, dict(f)); t.shell.save(); t.out("OK")
def c_move(t, a):
    p = a.split(); c_copy(t, a)
    if len(p) == 2: storage.delete_file(t.shell.data, t.cwd, p[0]); t.shell.save()
def c_find(t, a):
    n = 0
    for folder in storage.FOLDERS:
        for f in storage.files(t.shell.data, folder):
            if a.lower() in f["name"].lower() or a.lower() in f.get("content", "").lower():
                t.out(f"  {folder}\\{f['name']}"); n += 1
    t.out(L(f"{n} sonuç", f"{n} result(s)"))
def c_wc(t, a):
    f = _file(t, a)
    if not f: t.out("wc dosya.txt"); return
    c = f.get("content", ""); t.out(f"{c.count(chr(10)) + 1} {len(c.split())} {len(c)}  {f['name']}")
def c_head(t, a):
    f = _file(t, a)
    if not f: t.out("head dosya.txt"); return
    for ln in f.get("content", "").split("\n")[:5]: t.out(ln)
def c_hack(t, a):
    _hackbar(t, L("Hackleniyor", "Hacking") + f" {a or 'mericigo-pc'}")
    t.out(L("ERİŞİM VERİLDİ (şaka, hiçbir şey olmadı)", "ACCESS GRANTED (just kidding, nothing happened)"), (120, 255, 120))
def c_portscan(t, a):
    for p in (21, 22, 80, 443, 3389): t.out(f"  {p}/tcp  {'open' if p in (80, 443) else 'closed'}")
def c_decrypt(t, a):
    _hackbar(t, L("Şifre çözülüyor", "Decrypting")); t.out((a or "MERICIGO")[::-1] + "  ->  " + (a or "MERICIGO"))
def c_trace(t, a):
    for i, h in enumerate(("10.11.0.1", "10.11.4.8", "77.22.1.9", a or "free.hack"), 1):
        t.out(f"  {i}   {random.randint(1, 30)} ms   {h}")
def c_sudo(t, a): t.out(L("Sen zaten OWNER'sın. sudo'ya gerek yok :)", "You are already OWNER. No need for sudo :)"), (255, 220, 120))
def c_whois(t, a): t.out(f"{a or 'mericigo.com'}: Mericigo Corporation, Istanbul" )
def c_nslookup(t, a): t.out(f"{a or 'download.app'}  ->  10.11.0.{random.randint(2, 99)}")
def c_ssh(t, a): t.out(L("ssh: bağlantı reddedildi (sanal ağ)", "ssh: connection refused (virtual network)"))
def c_hackerman(t, a): t.matrix = 0.0
def c_firewall(t, a): t.out(L("Güvenlik duvarı: AÇIK  •  0 tehdit engellendi", "Firewall: ON  •  0 threats blocked"))
def c_beep(t, a):
    from system import sound
    sound.alarm()
def c_owner(t, a):
    t.out("OWNER MODE  •  109 commands  •  50 viruses  •  70 achievements", (255, 215, 0))
def c_credits(t, a):
    for ln in ("Mericigo 11", L("Fikir: Tekin", "Idea: Tekin"), L("Kod: Claude", "Code: Claude")): t.out(ln, (200, 200, 255))
def c_clear(t, a): t.lines = []
def c_history(t, a):
    for i, h in enumerate(t.hist[-15:], 1): t.out(f"  {i}  {h}")
def c_alias(t, a): t.out(L("ls=dir  cat=type  clear=cls", "ls=dir  cat=type  clear=cls"))
def c_title(t, a): t.custom_title = a or None
def c_echo2(t, a): t.out(a, (255, 200, 120))
def c_sleep(t, a): t.out(L("Zzz... (Mericigo uyumaz)", "Zzz... (Mericigo never sleeps)"))
def c_weather(t, a):
    from apps.weather import CITIES, forecast
    import datetime
    for name, base in CITIES[:5]:
        f = forecast(name, base, datetime.date.today()); t.out(f"  {name:10s} {f['temp']:>3d}°C  {lang.T('we_' + f['cond'])}")
def c_snakescore(t, a): t.out(L("Yılan rekoru: ", "Snake best: ") + str(t.shell.data.get("highscores", {}).get("snake", 0)))
def c_stats(t, a):
    for k, v in t.shell.data.get("stats", {}).items():
        if not isinstance(v, list): t.out(f"  {k:15s} {v}")
def c_tip(t, a): t.out(L("İpucu: Sıfırlama ekranında Alt'ı 10 sn basılı tut...", "Tip: hold Alt for 10 s on the reset screen..."))
def c_selfdestruct(t, a):
    t.out(L("Kendini imha 3... 2... 1... şaka!", "Self-destruct in 3... 2... 1... just kidding!"), (255, 90, 90))
def c_mirror(t, a): t.out(a + " | " + a[::-1])
def c_count(t, a): t.out(" ".join(str(i) for i in range(1, max(2, min(30, int(a) if a.isdigit() else 10)) + 1)))
def c_morse(t, a):
    M = {"A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--", "Z": "--.."}
    t.out(" ".join(M.get(ch, "/") for ch in (a or "SOS").upper()))
def c_binary(t, a): t.out(" ".join(format(ord(ch), "08b") for ch in (a or "Hi")[:12]))
def c_password(t, a):
    import string
    t.out("".join(random.choice(string.ascii_letters + string.digits + "!@#$%") for _ in range(16)))
def c_age(t, a):
    try: t.out(L(f"{2026 - int(a)} yaşındasın.", f"You are {2026 - int(a)}."))
    except ValueError: t.out("age 2010")
def c_shout(t, a): t.out((a or "MERICIGO").upper() + "!!!", (255, 120, 120))
def c_whisper(t, a): t.out((a or "mericigo").lower() + "...", (140, 140, 140))
def c_ver2(t, a): t.out("Mericigo 11 OWNER Edition  -  build 11.0.24H2.OWNER", (255, 215, 0))
def c_party(t, a):
    t.shell.viruses.cat_t = 0.0; t.out("🎉" if False else L("Parti başladı! Kedi geliyor...", "Party time! Here comes the cat..."))

EXTRA = []
COMMANDS = {n[2:]: f for n, f in list(globals().items()) if n.startswith("c_") and callable(f) and n[2:] not in EXTRA}
# 'del'/'ver2' names already end up as keys above; Python keywords are avoided.
assert len(COMMANDS) == 109, len(COMMANDS)
