"""App registry for Mericigo 11."""
import importlib

# app_id -> (module, class)
REGISTRY = {
    "explorer": ("apps.explorer", "ExplorerApp"),
    "antivirus": ("apps.antivirus", "AntivirusApp"),
    "browser": ("apps.browser", "BrowserApp"),
    "settings": ("apps.settings", "SettingsApp"),
    "installer": ("apps.installer", "InstallerApp"),
    "calculator": ("apps.calculator", "CalculatorApp"),
    "notepad": ("apps.notepad", "NotepadApp"),
    "paint": ("apps.paint", "PaintApp"),
    "clock": ("apps.clock", "ClockApp"),
    "calendar": ("apps.calendar_app", "CalendarApp"),
    "music": ("apps.music", "MusicApp"),
    "snake": ("apps.snake", "SnakeApp"),
    "minesweeper": ("apps.minesweeper", "MinesweeperApp"),
    "tictactoe": ("apps.tictactoe", "TicTacToeApp"),
    "taskmgr": ("apps.taskmgr", "TaskManagerApp"),
    "terminal": ("apps.terminal", "TerminalApp"),
    "weather": ("apps.weather", "WeatherApp"),
    "breakout": ("apps.breakout", "BreakoutApp"),     # reward of the "all games" badge
    "badges": ("apps.badges", "BadgesApp"),
    "errorbox": ("apps.errorbox", "ErrorBoxApp"),     # used by the fake Popup.exe virus
    "joke": ("apps.joke", "JokeApp"),                 # used by the fake Prank.exe virus
    "avalert": ("apps.avalert", "AvAlertApp"),        # antivirus threat alert
    "smartscreen": ("apps.smartscreen", "SmartScreenApp"),
    "photos": ("apps.photos", "PhotosApp"),           # opens real pictures
}
SYSTEM_ONLY = ["installer", "errorbox", "joke", "avalert", "smartscreen", "photos"]

PREINSTALLED = ["explorer", "browser", "settings", "antivirus", "badges"]
DOWNLOADABLE = ["calculator", "notepad", "paint", "clock", "calendar", "music",
                "snake", "minesweeper", "tictactoe", "taskmgr", "terminal", "weather"]


def downloadable():
    """Apps on download.app. Tuğla Kırma appears after the "all games" badge."""
    from system import badges
    return DOWNLOADABLE + (["breakout"] if badges.has("allgames") else [])


def create(aid, shell, **kw):
    mod_name, cls_name = REGISTRY[aid]
    mod = importlib.import_module(mod_name)
    return getattr(mod, cls_name)(shell, **kw)
