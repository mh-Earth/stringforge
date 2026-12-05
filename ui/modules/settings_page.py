"""Settings — theme, data location, plugin status, generation limits, and app info."""
from __future__ import annotations

from PySide6.QtWidgets import (QComboBox, QFormLayout, QGroupBox, QLabel, QListWidget,
                               QListWidgetItem, QMessageBox, QPushButton, QSpinBox,
                               QVBoxLayout, QWidget)

from core.app_settings import (LARGE_RESULT_THRESHOLD_KEY, MAX_LARGE_RESULT_THRESHOLD,
                               MAX_PREVIEW_SAMPLE_SIZE, MIN_LARGE_RESULT_THRESHOLD,
                               MIN_PREVIEW_SAMPLE_SIZE, PHONE_MAX_OUTPUT_KEY,
                               PREVIEW_SAMPLE_SIZE_KEY, get_large_result_threshold,
                               get_preview_sample_size)
from core.paths import Paths
from core.phone_generator import ABSOLUTE_MAX_OUTPUT, DEFAULT_MAX_OUTPUT
from core.registry import GENERATORS
from core.version import APP_NAME, APP_VERSION, PLUGIN_API_VERSION
from database.database_manager import DatabaseManager

# Kept for backward compatibility with any code importing the old name from here.
PHONE_MAX_OUTPUT_SETTING_KEY = PHONE_MAX_OUTPUT_KEY


class SettingsPage(QWidget):
    def __init__(self, db: DatabaseManager, paths: Paths, apply_theme_fn, plugin_results=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.paths = paths
        self.apply_theme_fn = apply_theme_fn

        title = QLabel("Settings")
        title.setObjectName("SectionTitle")

        form = QFormLayout()
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["hacker", "dark", "light"])
        self.theme_combo.setCurrentText(db.get_setting("theme", "hacker"))
        self.theme_combo.currentTextChanged.connect(self._on_theme_changed)
        form.addRow("Theme:", self.theme_combo)

        info_box = QGroupBox("Appearance")
        info_box.setLayout(form)

        limits_form = QFormLayout()
        self.phone_max_spin = QSpinBox()
        self.phone_max_spin.setRange(1, ABSOLUTE_MAX_OUTPUT)
        phone_gen = GENERATORS.get("phone")
        current = db.get_setting(PHONE_MAX_OUTPUT_SETTING_KEY,
                                 phone_gen.max_output if phone_gen else DEFAULT_MAX_OUTPUT)
        self.phone_max_spin.setValue(int(current))
        self.phone_max_spin.setToolTip(
            f"Maximum number of synthetic phone-format samples the Phone Number Format "
            f"Generator will produce in one run (hard ceiling: {ABSOLUTE_MAX_OUTPUT:,}).")
        self.phone_max_spin.valueChanged.connect(self._on_phone_max_changed)
        limits_form.addRow("Max phone format generate count:", self.phone_max_spin)

        self.threshold_spin = QSpinBox()
        self.threshold_spin.setRange(MIN_LARGE_RESULT_THRESHOLD, MAX_LARGE_RESULT_THRESHOLD)
        self.threshold_spin.setValue(get_large_result_threshold(db))
        self.threshold_spin.setToolTip(
            "Above this many results (or when the size can't be estimated up front), "
            "generation streams straight to a file you choose instead of being held in "
            "memory — this is what prevents very large runs from exhausting RAM and "
            "crashing the app.")
        self.threshold_spin.valueChanged.connect(self._on_threshold_changed)
        limits_form.addRow("Large-result safety threshold:", self.threshold_spin)

        self.preview_spin = QSpinBox()
        self.preview_spin.setRange(MIN_PREVIEW_SAMPLE_SIZE, MAX_PREVIEW_SAMPLE_SIZE)
        self.preview_spin.setValue(get_preview_sample_size(db))
        self.preview_spin.setToolTip(
            "When a run is streamed to a file (see the safety threshold above), this many "
            "results from the start and this many from the end are kept on screen as a "
            "preview; the full result set is always in the file.")
        self.preview_spin.valueChanged.connect(self._on_preview_size_changed)
        limits_form.addRow("Preview sample size (first/last N):", self.preview_spin)

        limits_box = QGroupBox("Generation limits")
        limits_box.setLayout(limits_form)

        paths_box = QGroupBox("Data locations")
        paths_form = QFormLayout()
        paths_form.addRow("Database:", QLabel(str(paths.db)))
        paths_form.addRow("User patterns:", QLabel(str(paths.user_patterns)))
        paths_form.addRow("User plugins:", QLabel(str(paths.user_plugins)))
        paths_box.setLayout(paths_form)

        about_box = QGroupBox("About")
        about_form = QFormLayout()
        about_form.addRow("Application:", QLabel(APP_NAME))
        about_form.addRow("Version:", QLabel(APP_VERSION))
        about_form.addRow("Plugin API version:", QLabel(str(PLUGIN_API_VERSION)))
        about_box.setLayout(about_form)

        plugins_box = QGroupBox("Loaded plugins")
        plugins_list = QListWidget()
        for r in (plugin_results or []):
            mark = "OK" if r.ok else "FAILED"
            item = QListWidgetItem(f"[{mark}] {r.name}  v{r.manifest.version if r.manifest else '?'}  ({r.plugin_id})")
            if not r.ok:
                item.setToolTip(r.error)
            plugins_list.addItem(item)
        plugins_layout = QVBoxLayout()
        plugins_layout.addWidget(plugins_list)
        plugins_box.setLayout(plugins_layout)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(info_box)
        layout.addWidget(limits_box)
        layout.addWidget(paths_box)
        layout.addWidget(about_box)
        layout.addWidget(plugins_box, 1)

    def _on_theme_changed(self, name: str):
        self.db.set_setting("theme", name)
        self.apply_theme_fn(name)

    def _on_phone_max_changed(self, value: int):
        self.db.set_setting(PHONE_MAX_OUTPUT_SETTING_KEY, value)
        phone_gen = GENERATORS.get("phone")
        if phone_gen is not None:
            phone_gen.set_max_output(value)

    def _on_threshold_changed(self, value: int):
        self.db.set_setting(LARGE_RESULT_THRESHOLD_KEY, value)

    def _on_preview_size_changed(self, value: int):
        self.db.set_setting(PREVIEW_SAMPLE_SIZE_KEY, value)
