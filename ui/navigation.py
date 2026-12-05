"""Left sidebar navigation list. Pure view: emits the chosen page key."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QVBoxLayout, QWidget, QLabel

from core.version import APP_NAME, APP_TAGLINE


class Sidebar(QWidget):
    navigated = Signal(str)

    def __init__(self, items: list[tuple[str, str]], parent=None):
        """items: list of (key, display_label)"""
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(260)

        title = QLabel(APP_NAME)
        title.setObjectName("AppTitle")
        title.setWordWrap(True)
        tagline = QLabel(APP_TAGLINE)
        tagline.setObjectName("AppTagline")
        tagline.setWordWrap(True)  # the tagline's letter-spacing makes it wider than it
        # looks; without wrapping it silently overflows past the sidebar's right edge

        self.list = QListWidget()
        self.list.setObjectName("NavList")
        self._keys = []
        for key, label in items:
            self.list.addItem(QListWidgetItem(label))
            self._keys.append(key)
        self.list.currentRowChanged.connect(self._on_row_changed)
        self.list.setCurrentRow(0)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(title)
        layout.addWidget(tagline)
        layout.addWidget(self.list, 1)

    def _on_row_changed(self, row: int):
        if 0 <= row < len(self._keys):
            self.navigated.emit(self._keys[row])

    def select(self, key: str):
        if key in self._keys:
            self.list.setCurrentRow(self._keys.index(key))
