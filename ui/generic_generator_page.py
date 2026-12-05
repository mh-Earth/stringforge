"""A fully functional generator page built from a BaseGenerator's declared Params.

Every built-in generator (Name & Text, Number, Phone, Date, Alphanumeric, Password) and
every plugin generator gets a real, working interface this way: the form fields, the
Preview/Estimate/Generate/Cancel buttons, progress reporting, save/load presets (backed
by SQLite) and the shared Results panel are all wired up from the generator's own
`get_params()` / `validate()` / `estimate()` / `iterate()` — no per-generator UI code is
required, though specific modules may still subclass this for extra widgets.
"""
from __future__ import annotations

import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
                               QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSpinBox,
                               QSplitter, QVBoxLayout, QWidget)

from core.base_generator import BaseGenerator, GenerationError, Param
from database.database_manager import DatabaseManager
from ui.guarded_generation import GuardedGenerationController
from ui.results_panel import ResultsPanel


def _choice_label(choice: str) -> str:
    """A blank/whitespace-only choice (e.g. the 'no separator' option) renders with
    nothing to click on or read, so give it a readable stand-in label."""
    if choice == "":
        return "(none)"
    if choice.strip() == "" and choice != "":
        return "(space)"
    return str(choice)


class CheckboxGroup(QWidget):
    """A vertical stack of QCheckBox widgets for a 'multichoice' Param.

    Replaces an earlier QListWidget-with-checkable-items implementation: that widget
    needed a hand-picked fixed height that didn't match real item/font sizes, so it
    either clipped the last options behind an internal scrollbar or clipped long option
    text behind a horizontal one. A plain checkbox stack has no such guesswork — it
    sizes itself exactly to however many options there are, every option's full text is
    always visible, and it only scrolls (via the optional max_visible cap) when a
    generator genuinely has a long list of choices.
    """

    def __init__(self, choices: tuple, checked: set, max_visible: int = 10, parent=None):
        super().__init__(parent)
        self._boxes: list[tuple[str, QCheckBox]] = []
        inner = QWidget()
        inner_layout = QVBoxLayout(inner)
        inner_layout.setContentsMargins(4, 4, 4, 4)
        inner_layout.setSpacing(2)
        for choice in choices:
            cb = QCheckBox(_choice_label(choice))
            cb.setChecked(choice in checked)
            inner_layout.addWidget(cb)
            self._boxes.append((choice, cb))
        inner_layout.addStretch(1)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        if len(choices) > max_visible:
            # Long option lists (rare) get a scroll area instead of growing unbounded;
            # short ones (the common case) are simply sized to fit everything.
            scroll = QScrollArea()
            scroll.setWidget(inner)
            scroll.setWidgetResizable(True)
            scroll.setFixedHeight(max_visible * 26)
            outer.addWidget(scroll)
        else:
            outer.addWidget(inner)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

    def checked_values(self) -> list[str]:
        return [choice for choice, cb in self._boxes if cb.isChecked()]

    def set_checked_values(self, values) -> None:
        chosen = set(values or [])
        for choice, cb in self._boxes:
            cb.setChecked(choice in chosen)


class ParamWidget:
    """Wraps one Qt widget + the logic to get/set it, keyed by the Param it represents."""

    def __init__(self, param: Param, widget):
        self.param = param
        self.widget = widget

    def value(self):
        p, w = self.param, self.widget
        if p.type == "bool":
            return w.isChecked()
        if p.type == "int":
            return w.value()
        if p.type == "choice":
            return w.currentText()
        if p.type == "multichoice":
            return w.checked_values()
        if p.type == "text":
            return w.toPlainText()
        return w.text()

    def set_value(self, value):
        p, w = self.param, self.widget
        if p.type == "bool":
            w.setChecked(bool(value))
        elif p.type == "int":
            w.setValue(int(value))
        elif p.type == "choice":
            idx = w.findText(str(value))
            if idx >= 0:
                w.setCurrentIndex(idx)
        elif p.type == "multichoice":
            w.set_checked_values(value)
        elif p.type == "text":
            w.setPlainText(str(value or ""))
        else:
            w.setText(str(value if value is not None else ""))


def build_param_widget(param: Param) -> ParamWidget:
    if param.type == "bool":
        w = QCheckBox()
        w.setChecked(bool(param.default))
    elif param.type == "int":
        w = QSpinBox()
        w.setMinimum(param.min if param.min is not None else -1_000_000_000)
        w.setMaximum(param.max if param.max is not None else 1_000_000_000)
        w.setValue(int(param.default) if param.default else 0)
    elif param.type == "choice":
        w = QComboBox()
        w.addItems([str(c) for c in param.choices])
        if param.default:
            idx = w.findText(str(param.default))
            if idx >= 0:
                w.setCurrentIndex(idx)
    elif param.type == "multichoice":
        w = CheckboxGroup(param.choices, set(param.default or []))
    elif param.type == "text":
        w = QPlainTextEdit()
        w.setPlainText(str(param.default or ""))
        w.setMinimumHeight(70)
    else:
        w = QLineEdit()
        w.setText(str(param.default or ""))
    if param.help:
        w.setToolTip(param.help)
    return ParamWidget(param, w)


class GenericGeneratorPage(QWidget):
    def __init__(self, generator: BaseGenerator, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.generator = generator
        self.db = db
        self._param_widgets: dict[str, ParamWidget] = {}
        title = QLabel(generator.name)
        title.setObjectName("SectionTitle")
        desc = QLabel(generator.description)
        desc.setObjectName("HelpText")
        desc.setWordWrap(True)

        form_box = QGroupBox("Parameters")
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft | Qt.AlignTop)
        form.setFormAlignment(Qt.AlignTop)
        form.setVerticalSpacing(10)
        for p in generator.get_params():
            pw = build_param_widget(p)
            self._param_widgets[p.key] = pw
            label = QLabel(p.label + ":")
            label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            form.addRow(label, pw.widget)
        form_box.setLayout(form)

        preset_row = QHBoxLayout()
        self.preset_combo = QComboBox()
        btn_load_preset = QPushButton("Load")
        btn_save_preset = QPushButton("Save as preset")
        btn_delete_preset = QPushButton("Delete")
        preset_row.addWidget(QLabel("Presets:"))
        preset_row.addWidget(self.preset_combo, 1)
        preset_row.addWidget(btn_load_preset)
        preset_row.addWidget(btn_save_preset)
        preset_row.addWidget(btn_delete_preset)
        btn_load_preset.clicked.connect(self._load_preset)
        btn_save_preset.clicked.connect(self._save_preset)
        btn_delete_preset.clicked.connect(self._delete_preset)
        self._refresh_presets()

        self.estimate_label = QLabel("Estimated output: —")
        self.estimate_label.setObjectName("HelpText")

        btn_preview = QPushButton("Preview")
        btn_estimate = QPushButton("Estimate")
        btn_generate = QPushButton("Generate")
        btn_generate.setObjectName("Primary")
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setEnabled(False)
        btn_preview.clicked.connect(self._do_preview)
        btn_estimate.clicked.connect(self._do_estimate)
        btn_generate.clicked.connect(self._do_generate)
        btn_cancel.clicked.connect(self._do_cancel)
        self._btn_generate = btn_generate
        self._btn_cancel = btn_cancel

        action_row = QHBoxLayout()
        for b in (btn_preview, btn_estimate, btn_generate, btn_cancel):
            action_row.addWidget(b)
        action_row.addStretch(1)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.status_label = QLabel("")
        self.status_label.setObjectName("HelpText")

        left = QVBoxLayout()
        left.addWidget(title)
        left.addWidget(desc)
        left.addLayout(preset_row)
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
            parent=self, db=db, results_panel=self.results, progress_bar=self.progress,
            status_label=self.status_label, generate_button=self._btn_generate,
            cancel_button=self._btn_cancel, generator_id=generator.id)

        splitter = QSplitter()
        splitter.addWidget(left_widget)
        splitter.addWidget(self.results)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([380, 700])

        outer = QVBoxLayout(self)
        outer.addWidget(splitter)

    # -- param collection -----------------------------------------------------
    def _collect_params(self) -> dict:
        raw = {k: pw.value() for k, pw in self._param_widgets.items()}
        return self.generator.normalize(raw)

    def _check(self, params) -> bool:
        errs = self.generator.validate(params)
        if errs:
            QMessageBox.warning(self, "Check your parameters", "\n".join(f"• {e}" for e in errs))
            return False
        return True

    # -- presets (SQLite-backed, per generator) --------------------------------
    def _refresh_presets(self):
        self.preset_combo.clear()
        self.preset_combo.addItem("— select —", None)
        for row in self.db.list_templates(self.generator.id):
            self.preset_combo.addItem(row["name"], row["id"])

    def _save_preset(self):
        name, ok = QInputDialog.getText(self, "Save preset", "Preset name:")
        if not ok or not name.strip():
            return
        params = self._collect_params()
        self.db.save_template(name.strip(), self.generator.id, params)
        self._refresh_presets()

    def _load_preset(self):
        import json
        tid = self.preset_combo.currentData()
        if not tid:
            return
        for row in self.db.list_templates(self.generator.id):
            if row["id"] == tid:
                params = json.loads(row["params_json"])
                for k, pw in self._param_widgets.items():
                    if k in params:
                        pw.set_value(params[k])
                return

    def _delete_preset(self):
        tid = self.preset_combo.currentData()
        if tid:
            self.db.delete_template(tid)
            self._refresh_presets()

    # -- actions -----------------------------------------------------------
    def _do_preview(self):
        params = self._collect_params()
        if not self._check(params):
            return
        try:
            sample = self.generator.preview(params, limit=20)
        except GenerationError as exc:
            QMessageBox.warning(self, "Cannot preview", str(exc))
            return
        self.results.set_all(sample)
        self.status_label.setText(f"Preview: first {len(sample)} result(s).")

    def _do_estimate(self):
        params = self._collect_params()
        if not self._check(params):
            return
        n = self.generator.estimate(params)
        self.estimate_label.setText(f"Estimated output: {n:,}" if n is not None else "Estimated output: unknown")

    def _do_generate(self):
        params = self._collect_params()
        if not self._check(params):
            return
        total = self.generator.estimate(params)
        gen = self.generator

        def factory():
            return gen.iterate(gen.normalize(params), rng=random.Random())

        # GuardedGenerationController decides, from `total` and the configured
        # safety threshold (Settings -> Generation limits), whether this run is
        # collected in memory or streamed straight to a file with only a head/tail
        # preview kept on screen — see ui/guarded_generation.py.
        self._controller.start(total, factory, history_params=params)

    def _do_cancel(self):
        self._controller.cancel()
