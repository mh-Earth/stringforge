"""Main window: assembles the sidebar + stacked pages, discovers generators and plugins
on startup, and wires the Dashboard's quick-action buttons to real navigation."""
from __future__ import annotations

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMainWindow, QStackedWidget, QWidget, QHBoxLayout, QStatusBar

from core.paths import Paths
from core.registry import GENERATORS, discover_builtin_generators
from core.version import APP_NAME, APP_TAGLINE
from database.database_manager import DatabaseManager
from plugins.plugin_manager import PluginManager
from ui.dashboard import DashboardPage
from ui.generic_generator_page import GenericGeneratorPage
from ui.modules.combination_page import CombinationPage
from ui.modules.custom_pattern_page import CustomPatternPage
from ui.modules.history_page import HistoryPage
from ui.modules.settings_page import SettingsPage
from ui.navigation import Sidebar
from ui.theme import apply_theme

DASHBOARD = "__dashboard__"
CUSTOM_PATTERN = "__custom_pattern__"
COMBINATION = "__combination__"
HISTORY = "__history__"
SETTINGS = "__settings__"


class MainWindow(QMainWindow):
    def __init__(self, app, paths: Paths | None = None):
        super().__init__()
        self.app = app
        self.paths = paths or Paths()
        self.setWindowTitle(f"{APP_NAME} — {APP_TAGLINE}")
        # Resolved via self.paths.app_dir, not a local Path(__file__) lookup — see the
        # comment on the equivalent line in main.py for why that distinction matters
        # once the app is frozen by PyInstaller.
        icon_path = self.paths.app_dir / "assets" / "icon" / "icon_256.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        self.setMinimumSize(1100, 700)
        self.resize(1400, 860)

        self.db = DatabaseManager(self.paths.db)

        # 1. Discover built-in generators (importing core/*_generator.py registers them).
        discover_builtin_generators()

        # Apply any saved generation-limit settings before building pages, so a page's
        # widgets (e.g. the Phone generator's "count" spin box maximum) reflect the
        # user's configured limit from the very first render, not the hardcoded default.
        self._apply_saved_generation_limits()

        # 2. Discover & load plugins. A broken/incompatible plugin is skipped, never fatal.
        self.plugin_manager = PluginManager([self.paths.app_plugins, self.paths.example_plugins,
                                             self.paths.user_plugins])
        self.plugin_results = self.plugin_manager.discover_and_load()

        # 3. Build navigation + pages.
        self.stack = QStackedWidget()
        self._page_index: dict[str, int] = {}

        nav_items = [(DASHBOARD, "Dashboard")]
        self._add_page(DASHBOARD, DashboardPage(self.db, self.navigate_to, self.plugin_results))

        for gen in GENERATORS.all():
            nav_items.append((gen.id, gen.name))
            self._add_page(gen.id, GenericGeneratorPage(gen, self.db))

        nav_items.append((CUSTOM_PATTERN, "Custom Pattern Builder"))
        self._add_page(CUSTOM_PATTERN, CustomPatternPage(self.paths.user_patterns, self.db))

        nav_items.append((COMBINATION, "Combination Generator"))
        self._add_page(COMBINATION, CombinationPage(self.db))

        nav_items.append((HISTORY, "History"))
        self._add_page(HISTORY, HistoryPage(self.db, self.navigate_to))

        nav_items.append((SETTINGS, "Settings"))
        self._add_page(SETTINGS, SettingsPage(self.db, self.paths, self._apply_theme, self.plugin_results))

        self.sidebar = Sidebar(nav_items)
        self.sidebar.navigated.connect(self._show_page)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.sidebar)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self.setStatusBar(QStatusBar())
        failed = [r for r in self.plugin_results if not r.ok]
        if failed:
            self.statusBar().showMessage(
                f"{len(failed)} plugin(s) failed to load — see Settings for details.", 8000)

        self._apply_theme(self.db.get_setting("theme", "hacker"))

    def _apply_saved_generation_limits(self):
        from ui.modules.settings_page import PHONE_MAX_OUTPUT_SETTING_KEY
        from core.phone_generator import DEFAULT_MAX_OUTPUT

        phone_gen = GENERATORS.get("phone")
        if phone_gen is not None:
            saved = self.db.get_setting(PHONE_MAX_OUTPUT_SETTING_KEY, DEFAULT_MAX_OUTPUT)
            phone_gen.set_max_output(saved)

    def _add_page(self, key: str, widget: QWidget):
        self._page_index[key] = self.stack.addWidget(widget)

    def _show_page(self, key: str):
        if key in self._page_index:
            self.stack.setCurrentIndex(self._page_index[key])

    def navigate_to(self, key: str):
        self._show_page(key)
        self.sidebar.select(key)

    def _apply_theme(self, name: str):
        apply_theme(self.app, name)

    def closeEvent(self, event):
        self.db.close()
        super().closeEvent(event)