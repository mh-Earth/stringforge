"""Per-user data locations. User data (database, patterns, plugins) never lives in the
application directory, so updating the application can never overwrite it."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent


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
        self.builtin_patterns = APP_DIR / "patterns" / "builtin"
        self.app_plugins = APP_DIR / "plugins" / "installed"
        self.example_plugins = APP_DIR / "plugins" / "examples"
        for p in (self.user_patterns, self.user_plugins, self.backups):
            p.mkdir(parents=True, exist_ok=True)
