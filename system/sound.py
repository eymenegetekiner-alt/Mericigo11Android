"""Tiny generated sounds (no sound files). Plays only inside Mericigo; if there is
no audio device it silently does nothing."""
import array
import math
import time
import pygame

_cache = {}
PLAYED = []          # for tests: how many beeps were requested


def _tone_pattern(beeps=3, freq=1046, on=0.11, off=0.09, volume=0.35):
    init = pygame.mixer.get_init()
    if not init:
        pygame.mixer.init()
        init = pygame.mixer.get_init()
    rate, size, channels = init
    samples = array.array("h")
    amp = int(32767 * volume)
    for b in range(beeps):
        n_on = int(rate * on)
        for i in range(n_on):
            # short fade in/out avoids clicks
            env = min(1.0, i / 200, (n_on - i) / 200)
            v = int(amp * env * math.sin(2 * math.pi * freq * i / rate))
            for _ in range(channels):
                samples.append(v)
        for i in range(int(rate * off)):
            for _ in range(channels):
                samples.append(0)
    return pygame.mixer.Sound(buffer=samples.tobytes())


def chime():
    """Achievement sound: three rising notes."""
    PLAYED.append("chime")
    try:
        if "chime" not in _cache:
            snds = [_tone_pattern(1, f, 0.12, 0.02, 0.3) for f in (784, 988, 1319)]
            _cache["chime"] = snds
        import threading

        def play():
            for s in _cache["chime"]:
                s.play()
                time.sleep(0.13)
        threading.Thread(target=play, daemon=True).start()
    except Exception:
        pass


def alarm():
    """'dıt dıt dıt' - three short beeps."""
    PLAYED.append("alarm")
    try:
        if "alarm" not in _cache:
            _cache["alarm"] = _tone_pattern()
        _cache["alarm"].play()
    except Exception:
        pass


# ---------------------------------------------------------------- PC fan noise
_fan = {"ch": None}


def _fan_sound():
    """2-second seamless loop: brown noise (air rush) + a low motor hum."""
    import random
    init = pygame.mixer.get_init()
    if not init:
        pygame.mixer.init()
        init = pygame.mixer.get_init()
    rate, size, channels = init
    n = rate * 2
    rnd = random.Random(7)
    vals = []
    b = 0.0
    for i in range(n):
        b = (b + 0.035 * rnd.uniform(-1, 1)) / 1.035          # brown noise
        hum = 0.25 * math.sin(2 * math.pi * 92 * i / rate) + 0.12 * math.sin(2 * math.pi * 184 * i / rate)
        vals.append(b * 9 + hum)
    # cross-fade the ends so the loop has no click
    fade = rate // 20
    for i in range(fade):
        k = i / fade
        vals[i] = vals[i] * k + vals[n - fade + i] * (1 - k)
    vals = vals[:n - fade]
    peak = max(1e-6, max(abs(v) for v in vals))
    amp = 32767 * 0.8 / peak
    samples = array.array("h")
    for v in vals:
        s = int(v * amp)
        for _ in range(channels):
            samples.append(s)
    return pygame.mixer.Sound(buffer=samples.tobytes())


def fan_start(volume=0.15):
    PLAYED.append("fan")
    try:
        if _fan["ch"] and _fan["ch"].get_busy():
            _fan["ch"].set_volume(volume)
            return
        if "fan" not in _cache:
            _cache["fan"] = _fan_sound()
        _fan["ch"] = _cache["fan"].play(loops=-1, fade_ms=800)
        if _fan["ch"]:
            _fan["ch"].set_volume(volume)
    except Exception:
        pass


def fan_volume(volume):
    try:
        if _fan["ch"]:
            _fan["ch"].set_volume(max(0.0, min(1.0, volume)))
    except Exception:
        pass


def fan_stop():
    try:
        if _fan["ch"]:
            _fan["ch"].fadeout(600)
    except Exception:
        pass
    _fan["ch"] = None


def fan_on():
    return _fan["ch"] is not None
