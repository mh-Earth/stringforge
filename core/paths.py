"""Per-user data locations. User data (database, patterns, plugins) never lives in the
application directory, so updating the application can never overwrite it."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _app_dir() -> Path:
    """The application's own install directory — where patterns/builtin and
    plugins/examples,installed ship from. Path(__file__) only works when running from
    source; a PyInstaller (or similar) frozen build loads modules from inside a
    bundle/temp dir, so __file__ no longer points at a real on-disk project root. In a
    frozen build, PyInstaller sets sys.frozen and either sys._MEIPASS (--onefile: a
    temp extraction dir) or the folder next to the executable (--onedir)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", None) or Path(sys.executable).resolve().parent)
    return Path(__file__).resolve().parent.parent


APP_DIR = _app_dir()


def data_dir() -> Path:
    override = os.environ.get("STRINGFORGE_HOME")
    if override:
        base = Path(override).expanduser()
    elif sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "STRINGFORGE"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "STRINGFORGE"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "stringforge"
    base.mkdir(parents=True, exist_ok=True)
    return base


class Paths:
    """Resolved locations for one running application instance."""

    def __init__(self, base: Path | None = None):
        self.base = Path(base) if base else data_dir()
        self.base.mkdir(parents=True, exist_ok=True)
        self.db = self.base / "stringforge.db"
        self.user_patterns = self.base / "patterns" / "user"
        self.user_plugins = self.base / "plugins"
        self.backups = self.base / "backups"
        self.log = self.base / "stringforge.log"
        # The app's own install directory (source checkout, or frozen bundle/exe
        # folder) — exposed on the instance so callers that need an app-shipped
        # resource outside of patterns/plugins (e.g. assets/icon/ for the window
        # icon) can build on it instead of re-deriving their own __file__-based path.
        self.app_dir = APP_DIR
        self.builtin_patterns = APP_DIR / "patterns" / "builtin"
        self.app_plugins = APP_DIR / "plugins" / "installed"
        self.example_plugins = APP_DIR / "plugins" / "examples"
        for p in (self.user_patterns, self.user_plugins, self.backups):
            p.mkdir(parents=True, exist_ok=True)