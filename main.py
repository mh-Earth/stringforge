#!/usr/bin/env python3
"""STRINGFORGE — ENGINEER YOUR STRINGS.

Entry point. Run with:  python main.py
"""
from __future__ import annotations

import sys


def main() -> int:
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from core.paths import Paths
    from ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("STRINGFORGE")

    paths = Paths()
    # Resolved via Paths.APP_DIR (core/paths.py), not a local Path(__file__) lookup:
    # APP_DIR already knows how to find the app's own install directory whether
    # running from source or frozen by PyInstaller (--onefile or --onedir). A
    # __file__-based path computed here would instead point at wherever this module
    # conceptually "is" inside a frozen bundle, which commonly isn't a real file on
    # disk — the icon would then silently fail to load (the .exists() check below is
    # what keeps that failure silent rather than crashing).
    icon_path = paths.app_dir / "assets" / "icon" / "icon_256.png"
    if icon_path.exists():
        # Sets the taskbar/dock icon while running from source or in a frozen build.
        # On Windows, a packaged .exe should also be built with assets/icon/icon.ico
        # (STRINGFORGE.spec's `icon=` argument) so the icon shows on the .exe file
        # itself and in the taskbar before Qt even starts; on macOS, bundlers consume
        # assets/icon/icon.icns the same way. Those files are for packaging tools —
        # this one is the runtime window/taskbar icon.
        app.setWindowIcon(QIcon(str(icon_path)))
    window = MainWindow(app, paths)
    # Opens maximized: several of the generator pages (parameters panel + results panel
    # side by side) need real width, and a non-maximized default window has clipped the
    # right-hand results panel on some screens. The user can still un-maximize freely.
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())