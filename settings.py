"""Global configuration for SKY ASSAULT."""
import os
import sys
from pathlib import Path

WIDTH, HEIGHT = 1280, 720
FPS = 60
TITLE = "SKY ASSAULT"
BG = (7, 18, 35)
CYAN = (69, 224, 240)
WHITE = (235, 246, 255)
GOLD = (255, 202, 82)
RED = (255, 83, 91)
GREEN = (83, 232, 153)
SAVE_FILE = "saves/highscore.json"


def get_save_file_path():
    """Return a writable high-score path in development and packaged builds."""
    if not getattr(sys, "frozen", False):
        return SAVE_FILE

    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    save_dir = base / "SkyAssault" / "saves"
    save_dir.mkdir(parents=True, exist_ok=True)
    return str(save_dir / "highscore.json")
