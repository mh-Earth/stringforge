"""Custom Pattern Builder — the most important module per spec: free-form templates with
placeholders like {TEXT}{YEAR}, user-defined variables, preview/validate, save/load,
import/export as pattern packs. Never uses eval(); see core/pattern_engine.py."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPlainTextEdit, QProgressBar,
                               QPushButton, QSplitter, QVBoxLayout, QWidget)

from core.custom_pattern import (PLACEHOLDER_HELP, CustomPatternDef, export_pack,
                                 import_pack, load_patterns, save_pattern)
from core.pattern_engine import TemplateError
from database.database_manager import DatabaseManager
from ui.guarded_generation import GuardedGenerationController
from ui.results_panel import ResultsPanel


class CustomPatternPage(QWidget):
    def __init__(self, patterns_dir: Path, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.patterns_dir = Path(patterns_dir)
        self.db = db

        title = QLabel("Custom Pattern Builder")
        title.setObjectName("SectionTitle")

        help_lines = "   ".join(f"{{{k}}} – {v}" for k, v in PLACEHOLDER_HELP.items())
        help_label = QLabel("Placeholders: " + help_lines + "\nFilters: {VAR|upper}, {NUMBER|pad:4}, "
                            "{TEXT|leet}, {TEXT|repeat:2} … Define a variable per line below: "
                            "NAME = type:args  (list:a|b|c, range:1:100:1:3, chars:@lower+@digits:4:8, fixed:value)")
        help_label.setObjectName("HelpText")
        help_label.setWordWrap(True)

        form = QFormLayout()
        self.name_edit = QLineEdit("My Pattern")
        self.template_edit = QLineEdit("{TEXT}{YEAR}")
        self.variables_edit = QPlainTextEdit("TEXT = list:Alex|John|David\nYEAR = range:2020:2022")
        self.variables_edit.setFixedHeight(120)
        form.addRow("Pattern name:", self.name_edit)
        form.addRow("Template:", self.template_edit)
        form.addRow("Variables:", self.variables_edit)

        form_box = QGroupBox("Define pattern")
        form_box.setLayout(form)

        self.estimate_label = QLabel("Estimated output: —")
        self.estimate_label.setObjectName("HelpText")

        btn_validate = QPushButton("Validate")
        btn_preview = QPushButton("Preview")
        btn_generate = QPushButton("Generate")
        btn_generate.setObjectName("Primary")
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setEnabled(False)
        btn_validate.clicked.connect(self._validate)
        btn_preview.clicked.connect(self._preview)
        btn_generate.clicked.connect(self._generate)
        btn_cancel.clicked.connect(lambda: self._controller.cancel())
        self._btn_generate = btn_generate
        self._btn_cancel = btn_cancel
        action_row = QHBoxLayout()
        for b in (btn_validate, btn_preview, btn_generate, btn_cancel):
            action_row.addWidget(b)
        action_row.addStretch(1)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.status_label = QLabel("")
        self.status_label.setObjectName("HelpText")

        # saved patterns list
        self.saved_list = QListWidget()
        btn_load = QPushButton("Load selected")
        btn_delete = QPushButton("Delete selected")
        btn_save = QPushButton("Save pattern")
        btn_export = QPushButton("Export pack…")
        btn_import = QPushButton("Import pack…")
        btn_load.clicked.connect(self._load_selected)
        btn_delete.clicked.connect(self._delete_selected)
        btn_save.clicked.connect(self._save)
        btn_export.clicked.connect(self._export_pack)
        btn_import.clicked.connect(self._import_pack)

        saved_row = QHBoxLayout()
        for b in (btn_save, btn_load, btn_delete, btn_export, btn_import):
            saved_row.addWidget(b)

        saved_box = QGroupBox("Saved patterns")
        saved_layout = QVBoxLayout()
        saved_layout.addWidget(self.saved_list)
        saved_layout.addLayout(saved_row)
        saved_box.setLayout(saved_layout)

        left = QVBoxLayout()
        left.addWidget(title)
        left.addWidget(help_label)
        left.addWidget(form_box)
        left.addWidget(self.estimate_label)
        left.addLayout(action_row)
        left.addWidget(self.progress)
        left.addWidget(self.status_label)
        left.addWidget(saved_box, 1)
        left_widget = QWidget()
        left_widget.setLayout(left)

        self.results = ResultsPanel()
        self._controller = GuardedGenerationController(
            parent=self, db=self.db, results_panel=self.results, progress_bar=self.progress,
            status_label=self.status_label, generate_button=self._btn_generate,
            cancel_button=self._btn_cancel, generator_id="custom_pattern")

        splitter = QSplitter()
        splitter.addWidget(left_widget)
        splitter.addWidget(self.results)
        splitter.setSizes([420, 700])

        outer = QVBoxLayout(self)
        outer.addWidget(splitter)

        self._refresh_saved()

    # -- helpers -------------------------------------------------------------
    def _current_def(self) -> CustomPatternDef:
        variables = {}
        for line in self.variables_edit.toPlainText().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, _, spec = line.partition("=")
            variables[name.strip().upper()] = spec.strip()
        return CustomPatternDef(name=self.name_edit.text().strip() or "Untitled",
                                template=self.template_edit.text(), variables=variables)

    def _validate(self) -> CustomPatternDef | None:
        pat = self._current_def()
        tmpl, sources, errors = pat.compile()
        if errors:
            QMessageBox.warning(self, "Pattern has issues", "\n".join(f"• {e}" for e in errors))
            return None
        n = pat.estimate()
        self.estimate_label.setText(f"Estimated output: {n:,}" if n is not None else "Estimated output: unknown")
        QMessageBox.information(self, "Valid", "This pattern is valid.")
        return pat

    def _preview(self):
        pat = self._current_def()
        try:
            sample = pat.preview(20)
        except TemplateError as exc:
            QMessageBox.warning(self, "Cannot preview", str(exc))
            return
        self.results.set_all(sample)
        n = pat.estimate()
        self.estimate_label.setText(f"Estimated output: {n:,}" if n is not None else "Estimated output: unknown")

    def _generate(self):
        pat = self._current_def()
        tmpl, sources, errors = pat.compile()
        if errors:
            QMessageBox.warning(self, "Cannot generate", "\n".join(errors))
            return
        total = pat.estimate()

        def factory():
            return pat.iterate(mode="sequential")

        # Routed through the same memory-safety guard as every other generator: a huge
        # or unbounded pattern streams to a file instead of being collected in memory.
        self._controller.start(total, factory, history_params={"template": pat.template,
                                                                "variables": pat.variables})

    def _refresh_saved(self):
        self.saved_list.clear()
        for pat in load_patterns(self.patterns_dir):
            item = QListWidgetItem(f"{pat.name}  —  {pat.template}")
            item.setData(256, pat)  # Qt.UserRole == 256
            self.saved_list.addItem(item)

    def _save(self):
        pat = self._current_def()
        tmpl, sources, errors = pat.compile()
        if errors:
            if QMessageBox.question(self, "Pattern has issues",
                                    "\n".join(errors) + "\n\nSave anyway?") != QMessageBox.Yes:
                return
        save_pattern(self.patterns_dir, pat)
        self._refresh_saved()

    def _load_selected(self):
        item = self.saved_list.currentItem()
        if not item:
            return
        pat: CustomPatternDef = item.data(256)
        self.name_edit.setText(pat.name)
        self.template_edit.setText(pat.template)
        self.variables_edit.setPlainText("\n".join(f"{k} = {v}" for k, v in pat.variables.items()))

    def _delete_selected(self):
        item = self.saved_list.currentItem()
        if not item:
            return
        pat: CustomPatternDef = item.data(256)
        safe = "".join(c for c in pat.name if c.isalnum() or c in " _-").strip() or "pattern"
        p = self.patterns_dir / f"{safe}.json"
        if p.exists():
            p.unlink()
        self._refresh_saved()

    def _export_pack(self):
        patterns = load_patterns(self.patterns_dir)
        if not patterns:
            QMessageBox.information(self, "Nothing to export", "No saved patterns yet.")
            return
        path_str, _ = QFileDialog.getSaveFileName(self, "Export pattern pack", "patterns.json", "*.json")
        if not path_str:
            return
        export_pack(self.patterns_dir, patterns, Path(path_str))
        QMessageBox.information(self, "Exported", f"Exported {len(patterns)} pattern(s) to {path_str}")

    def _import_pack(self):
        path_str, _ = QFileDialog.getOpenFileName(self, "Import pattern pack", "", "*.json")
        if not path_str:
            return
        try:
            imported = import_pack(Path(path_str), self.patterns_dir)
        except (TemplateError, ValueError) as exc:
            QMessageBox.critical(self, "Import failed", str(exc))
            return
        QMessageBox.information(self, "Imported", f"Imported {len(imported)} pattern(s).")
        self._refresh_saved()
