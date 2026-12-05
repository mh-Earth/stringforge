#!/usr/bin/env python3
"""STRINGFORGE — ENGINEER YOUR STRINGS.

Entry point. Run with:  python main.py
"""
from __future__ import annotations

import sys


def main() -> int:
    from PySide6.QtWidgets import QApplication

    from core.paths import Paths
    from ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("STRINGFORGE")
    window = MainWindow(app, Paths())
    # Opens maximized: several of the generator pages (parameters panel + results panel
    # side by side) need real width, and a non-maximized default window has clipped the
    # right-hand results panel on some screens. The user can still un-maximize freely.
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
