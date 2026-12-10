#!/usr/bin/env python3
"""STRINGFORGE — ENGINEER YOUR STRINGS.

Entry point. Run with:  python main.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ICON_PATH = Path(__file__).resolve().parent / "assets" / "icon" / "icon_256.png"


def main() -> int:
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from core.paths import Paths
    from ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("STRINGFORGE")
    if ICON_PATH.exists():
        # Sets the taskbar/dock icon. On Windows, a packaged .exe should also be built
        # with assets/icon/icon.ico (e.g. PyInstaller's --icon flag) so the icon shows
        # up before Qt even starts; on macOS, bundlers consume assets/icon/icon.icns
        # the same way — those files exist for packaging tools, this one is for
        # the window/taskbar icon while running from source.
        app.setWindowIcon(QIcon(str(ICON_PATH)))
    window = MainWindow(app, Paths())
    # Opens maximized: several of the generator pages (parameters panel + results panel
    # side by side) need real width, and a non-maximized default window has clipped the
    # right-hand results panel on some screens. The user can still un-maximize freely.
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
