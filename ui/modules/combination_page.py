"""Combination Generator — combine multiple named input lists via product/zip/cycle,
through one or more separators, with ordering, de-dup, and output limits/estimation."""
from __future__ import annotations

from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton,
                               QSpinBox, QSplitter, QVBoxLayout, QWidget)

from core.base_generator import GenerationError
from core.combination_engine import CombinationSpec, parse_lists
from database.database_manager import DatabaseManager
from ui.guarded_generation import GuardedGenerationController
from ui.results_panel import ResultsPanel


class CombinationPage(QWidget):
    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        title = QLabel("Combination Generator")
        title.setObjectName("SectionTitle")
        help_label = QLabel("Define up to 4 named input lists (comma separated items). "
                            "They'll be combined using the chosen method and separators.")
        help_label.setObjectName("HelpText")
        help_label.setWordWrap(True)

        form = QFormLayout()
        self.list_names = []
        self.list_edits = []
        for i, default_name in enumerate(["TEXT", "YEARS", "LIST3", "LIST4"]):
            name_edit = QLineEdit(default_name)
            name_edit.setFixedWidth(90)
            val_edit = QLineEdit("" if i > 1 else ("Alex, John, David" if i == 0 else "2020, 2021, 2022"))
            row = QHBoxLayout()
            row.addWidget(name_edit)
            row.addWidget(val_edit, 1)
            form.addRow(f"List {i + 1}:", row)
            self.list_names.append(name_edit)
            self.list_edits.append(val_edit)

        self.separators_edit = QLineEdit("_,-,.")
        self.method_combo = QComboBox()
        self.method_combo.addItems(["product", "zip", "cycle"])
        self.unique_check = QCheckBox("Remove duplicates")
        self.unique_check.setChecked(True)
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(0, 10_000_000)
        self.limit_spin.setValue(0)
        self.limit_spin.setSpecialValueText("No limit")

        form.addRow("Separators (comma separated):", self.separators_edit)
        form.addRow("Combination method:", self.method_combo)
        form.addRow("Output limit:", self.limit_spin)
        form.addRow("", self.unique_check)

        form_box = QGroupBox("Combination settings")
        form_box.setLayout(form)

        self.estimate_label = QLabel("Estimated output: —")
        self.estimate_label.setObjectName("HelpText")

        btn_estimate = QPushButton("Estimate")
        btn_preview = QPushButton("Preview")
        btn_generate = QPushButton("Generate")
        btn_generate.setObjectName("Primary")
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setEnabled(False)
        btn_estimate.clicked.connect(self._estimate)
        btn_preview.clicked.connect(self._do_preview)
        btn_generate.clicked.connect(self._do_generate)
        btn_cancel.clicked.connect(lambda: self._controller.cancel())
        self._btn_generate = btn_generate
        self._btn_cancel = btn_cancel
        action_row = QHBoxLayout()
        for b in (btn_estimate, btn_preview, btn_generate, btn_cancel):
            action_row.addWidget(b)
        action_row.addStretch(1)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.status_label = QLabel("")
        self.status_label.setObjectName("HelpText")

        left = QVBoxLayout()
        left.addWidget(title)
        left.addWidget(help_label)
        left.addWidget(form_box)
        left.addWidget(self.estimate_label)
        left.addLayout(action_row)
        left.addWidget(self.progress)
        left.addWidget(self.status_label)
        left.addStretch(1)
        left_widget = QWidget()
        left_widget.setLayout(left)

        self.results = ResultsPanel()
        self._controller = GuardedGenerationController(
            parent=self, db=self.db, results_panel=self.results, progress_bar=self.progress,
            status_label=self.status_label, generate_button=self._btn_generate,
            cancel_button=self._btn_cancel, generator_id="combination")

        splitter = QSplitter()
        splitter.addWidget(left_widget)
        splitter.addWidget(self.results)
        splitter.setSizes([420, 700])
        outer = QVBoxLayout(self)
        outer.addWidget(splitter)

    def _build_spec(self) -> CombinationSpec | None:
        lists = {}
        order = []
        for name_edit, val_edit in zip(self.list_names, self.list_edits):
            name = name_edit.text().strip()
            items = parse_lists(val_edit.text())
            if name and items:
                lists[name] = items
                order.append(name)
        if not lists:
            QMessageBox.warning(self, "No input", "Define at least one non-empty list.")
            return None
        seps = [s.strip() for s in self.separators_edit.text().split(",")] or [""]
        seps = seps or [""]
        limit = self.limit_spin.value() or None
        try:
            return CombinationSpec(lists, separators=seps, method=self.method_combo.currentText(),
                                   order=order, unique_only=self.unique_check.isChecked(), limit=limit)
        except GenerationError as exc:
            QMessageBox.warning(self, "Invalid combination", str(exc))
            return None

    def _estimate(self):
        spec = self._build_spec()
        if not spec:
            return
        n = spec.estimate()
        self.estimate_label.setText(f"Estimated output: {n:,}")

    def _do_preview(self):
        """A 20-item preview is inherently cheap and safe — no need for the guard."""
        spec = self._build_spec()
        if not spec:
            return
        values = []
        for i, s in enumerate(spec.iterate()):
            if i >= 20:
                break
            values.append(s)
        self.results.set_all(values)

    def _do_generate(self):
        spec = self._build_spec()
        if not spec:
            return
        total = spec.estimate()
        # Routed through the same memory-safety guard as every other generator: a huge
        # combination (e.g. several large lists with 'product') streams to a file
        # instead of being collected in memory.
        self._controller.start(total, spec.iterate, history_params={
            "lists": {n: spec.lists[n] for n in spec.names},
            "method": spec.method, "separators": spec.separators})
