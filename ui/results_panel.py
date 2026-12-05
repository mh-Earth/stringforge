"""Reusable Results component shared by every generator page.

Uses a QAbstractTableModel so large result sets (hundreds of thousands of rows) stay
responsive — rows are not re-wrapped into widgets, and the view only renders what's
visible. Supports search/filter, copy (selected/all), select-all, de-duplicate, clear,
and export to TXT/CSV/JSON.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QMessageBox, QPushButton, QTableView,
                               QVBoxLayout, QWidget)

from core.export_manager import export as export_items


class ResultsModel(QAbstractTableModel):
    def __init__(self):
        super().__init__()
        self._all: list[str] = []
        self._view: list[str] = []

    # -- Qt model interface ---------------------------------------------------
    def rowCount(self, parent=QModelIndex()):
        return len(self._view)

    def columnCount(self, parent=QModelIndex()):
        return 2

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role != Qt.DisplayRole or orientation != Qt.Horizontal:
            return None
        return "#" if section == 0 else "Value"

    def data(self, index, role=Qt.DisplayRole):
        if role != Qt.DisplayRole or not index.isValid():
            return None
        row = index.row()
        if index.column() == 0:
            return row + 1
        return self._view[row]

    # -- data management --------------------------------------------------------
    def add_chunk(self, items: list[str]):
        start = len(self._all)
        self._all.extend(items)
        if not self._filter_text:
            self.beginInsertRows(QModelIndex(), len(self._view), len(self._view) + len(items) - 1)
            self._view.extend(items)
            self.endInsertRows()
        else:
            self._reapply_filter()

    def clear(self):
        self.beginResetModel()
        self._all = []
        self._view = []
        self.endResetModel()

    def set_all(self, items: list[str]):
        self.beginResetModel()
        self._all = list(items)
        self._view = list(items)
        self.endResetModel()

    _filter_text = ""

    def apply_filter(self, text: str):
        self._filter_text = text
        self._reapply_filter()

    def _reapply_filter(self):
        self.beginResetModel()
        if self._filter_text:
            needle = self._filter_text.lower()
            self._view = [s for s in self._all if needle in s.lower()]
        else:
            self._view = list(self._all)
        self.endResetModel()

    def dedupe(self) -> int:
        before = len(self._all)
        self.beginResetModel()
        self._all = list(dict.fromkeys(self._all))
        self._reapply_filter_silent()
        self.endResetModel()
        return before - len(self._all)

    def _reapply_filter_silent(self):
        if self._filter_text:
            needle = self._filter_text.lower()
            self._view = [s for s in self._all if needle in s.lower()]
        else:
            self._view = list(self._all)

    def all_values(self) -> list[str]:
        return self._all

    def visible_values(self) -> list[str]:
        return self._view


class ResultsPanel(QWidget):
    exported = Signal(str, int)  # (file_path, row_count)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.model = ResultsModel()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter results…")
        self.search.textChanged.connect(self.model.apply_filter)
        self.search.textChanged.connect(self._update_count)

        self.count_label = QLabel("0 results")

        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 60)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)

        btn_select_all = QPushButton("Select all")
        btn_copy_sel = QPushButton("Copy selected")
        btn_copy_all = QPushButton("Copy all")
        btn_dedupe = QPushButton("Remove duplicates")
        btn_clear = QPushButton("Clear")
        btn_clear.setObjectName("Danger")
        btn_export_txt = QPushButton("Export TXT")
        btn_export_csv = QPushButton("Export CSV")
        btn_export_json = QPushButton("Export JSON")

        btn_select_all.clicked.connect(self.table.selectAll)
        btn_copy_sel.clicked.connect(self.copy_selected)
        btn_copy_all.clicked.connect(self.copy_all)
        btn_dedupe.clicked.connect(self.remove_duplicates)
        btn_clear.clicked.connect(self.clear)
        btn_export_txt.clicked.connect(lambda: self.export("txt"))
        btn_export_csv.clicked.connect(lambda: self.export("csv"))
        btn_export_json.clicked.connect(lambda: self.export("json"))

        top = QHBoxLayout()
        top.addWidget(self.search, 1)
        top.addWidget(self.count_label)

        row1 = QHBoxLayout()
        for b in (btn_select_all, btn_copy_sel, btn_copy_all, btn_dedupe, btn_clear):
            row1.addWidget(b)
        row1.addStretch(1)

        row2 = QHBoxLayout()
        for b in (btn_export_txt, btn_export_csv, btn_export_json):
            row2.addWidget(b)
        row2.addStretch(1)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.table, 1)
        layout.addLayout(row1)
        layout.addLayout(row2)

        self.model.modelReset.connect(self._update_count)
        self.model.rowsInserted.connect(self._update_count)

    def _update_count(self, *_):
        total = len(self.model.all_values())
        shown = len(self.model.visible_values())
        self.count_label.setText(f"{shown:,} shown / {total:,} total")

    # -- public API used by generator pages --------------------------------
    def add_chunk(self, items: list[str]):
        self.model.add_chunk(items)

    def set_all(self, items: list[str]):
        self.model.set_all(items)

    def clear(self):
        self.model.clear()

    def remove_duplicates(self):
        removed = self.model.dedupe()
        if removed:
            QMessageBox.information(self, "Duplicates removed", f"Removed {removed:,} duplicate value(s).")

    def copy_selected(self):
        idxs = sorted({i.row() for i in self.table.selectionModel().selectedIndexes()})
        vals = self.model.visible_values()
        text = "\n".join(vals[i] for i in idxs if 0 <= i < len(vals))
        QGuiApplication.clipboard().setText(text)

    def copy_all(self):
        QGuiApplication.clipboard().setText("\n".join(self.model.visible_values()))

    def export(self, fmt: str):
        values = self.model.all_values()
        if not values:
            QMessageBox.warning(self, "Nothing to export", "There are no results yet.")
            return
        path_str, _ = QFileDialog.getSaveFileName(self, f"Export {fmt.upper()}", f"results.{fmt}",
                                                   f"*.{fmt}")
        if not path_str:
            return
        try:
            n = export_items(values, Path(path_str), fmt)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        self.exported.emit(path_str, n)
        QMessageBox.information(self, "Export complete", f"Wrote {n:,} rows to:\n{path_str}")
