"""Dashboard — quick overview: app status, generator count, recent history, quick actions."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QPushButton, QVBoxLayout, QWidget)

from core.registry import GENERATORS
from core.version import APP_NAME, APP_TAGLINE, APP_VERSION
from database.database_manager import DatabaseManager


class _StatCard(QFrame):
    def __init__(self, title: str, value: str):
        super().__init__()
        self.setObjectName("StatCard")
        self.setFrameShape(QFrame.StyledPanel)
        v = QVBoxLayout(self)
        big = QLabel(value)
        big.setStyleSheet("font-size: 26px; font-weight: 700;")
        small = QLabel(title)
        small.setObjectName("HelpText")
        v.addWidget(big)
        v.addWidget(small)


class DashboardPage(QWidget):
    def __init__(self, db: DatabaseManager, navigate_to, plugin_results=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.navigate_to = navigate_to

        title = QLabel(f"{APP_NAME}")
        title.setObjectName("AppTitle")
        tagline = QLabel(APP_TAGLINE)
        tagline.setObjectName("AppTagline")
        version = QLabel(f"version {APP_VERSION}")
        version.setObjectName("HelpText")

        stats = QHBoxLayout()
        stats.addWidget(_StatCard("Generators loaded", str(len(GENERATORS))))
        stats.addWidget(_StatCard("Sessions in history", str(len(db.list_sessions(limit=100000)))))
        stats.addWidget(_StatCard("Saved presets", str(len(db.list_templates()))))
        n_ok = sum(1 for r in (plugin_results or []) if r.ok)
        n_total = len(plugin_results or [])
        stats.addWidget(_StatCard("Plugins loaded", f"{n_ok}/{n_total}"))

        quick = QLabel("Quick actions")
        quick.setObjectName("SectionTitle")
        grid = QGridLayout()
        for i, gen in enumerate(GENERATORS.all()):
            btn = QPushButton(gen.name)
            btn.clicked.connect(lambda _=False, gid=gen.id: self.navigate_to(gid))
            grid.addWidget(btn, i // 3, i % 3)

        recent_label = QLabel("Recent sessions")
        recent_label.setObjectName("SectionTitle")
        recent_list = QListWidget()
        for row in db.list_sessions(limit=10):
            recent_list.addItem(QListWidgetItem(
                f"{row['generator_id']} — {row['result_count']:,} results"))
        if recent_list.count() == 0:
            recent_list.addItem(QListWidgetItem("No sessions yet — generate something!"))

        if plugin_results:
            plugin_label = QLabel("Plugin status")
            plugin_label.setObjectName("SectionTitle")
            plugin_list = QListWidget()
            for r in plugin_results:
                mark = "✓" if r.ok else "✗"
                plugin_list.addItem(QListWidgetItem(f"{mark} {r.name} ({r.plugin_id}){'' if r.ok else ': ' + r.error.splitlines()[0]}"))

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(tagline)
        layout.addWidget(version)
        layout.addLayout(stats)
        layout.addWidget(quick)
        layout.addLayout(grid)
        layout.addWidget(recent_label)
        layout.addWidget(recent_list)
        if plugin_results:
            layout.addWidget(plugin_label)
            layout.addWidget(plugin_list)
        layout.addStretch(1)
