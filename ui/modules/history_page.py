"""History — reopen, edit (via preset load in the originating generator), delete and
reuse previous generation sessions and exports, all backed by SQLite."""
from __future__ import annotations

import json
from datetime import datetime

from PySide6.QtWidgets import (QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton,
                               QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
                               QWidget)

from database.database_manager import DatabaseManager


def _fmt_time(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


def _configure_header(table: QTableWidget, stretch_column: int) -> None:
    """Every header column gets at least enough width for its own label (instead of
    an across-the-board ~100px default that was clipping headers like 'Generator'),
    and the given column absorbs any extra space instead of leaving it blank."""
    header = table.horizontalHeader()
    header.setMinimumSectionSize(70)
    header.setStretchLastSection(False)
    for col in range(table.columnCount()):
        header.setSectionResizeMode(col, QHeaderView.Stretch if col == stretch_column
                                    else QHeaderView.ResizeToContents)


class HistoryPage(QWidget):
    def __init__(self, db: DatabaseManager, navigate_to, parent=None):
        super().__init__(parent)
        self.db = db
        self.navigate_to = navigate_to

        title = QLabel("History")
        title.setObjectName("SectionTitle")

        tabs = QTabWidget()
        tabs.addTab(self._build_sessions_tab(), "Generation sessions")
        tabs.addTab(self._build_templates_tab(), "Saved templates")
        tabs.addTab(self._build_exports_tab(), "Export history")

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(tabs)

    def _build_sessions_tab(self) -> QWidget:
        w = QWidget()
        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels(["When", "Generator", "Results", "Params"])
        _configure_header(table, stretch_column=3)
        self._fill_sessions(table)

        btn_open = QPushButton("Open generator")
        btn_delete = QPushButton("Delete")
        btn_delete.setObjectName("Danger")
        btn_refresh = QPushButton("Refresh")

        def open_selected():
            row = table.currentRow()
            if row < 0:
                return
            gid = table.item(row, 1).data(256)
            self.navigate_to(gid)

        def delete_selected():
            row = table.currentRow()
            if row < 0:
                return
            sid = table.item(row, 0).data(256)
            if QMessageBox.question(self, "Delete session", "Delete this history entry?") == QMessageBox.Yes:
                self.db.delete_session(sid)
                self._fill_sessions(table)

        btn_open.clicked.connect(open_selected)
        btn_delete.clicked.connect(delete_selected)
        btn_refresh.clicked.connect(lambda: self._fill_sessions(table))

        row = QHBoxLayout()
        row.addWidget(btn_open)
        row.addWidget(btn_delete)
        row.addWidget(btn_refresh)
        row.addStretch(1)
        layout = QVBoxLayout(w)
        layout.addWidget(table)
        layout.addLayout(row)
        return w

    def _fill_sessions(self, table: QTableWidget):
        rows = self.db.list_sessions(limit=500)
        table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            when_item = QTableWidgetItem(_fmt_time(r["created_at"]))
            when_item.setData(256, r["id"])
            gen_item = QTableWidgetItem(r["generator_id"])
            gen_item.setData(256, r["generator_id"])
            table.setItem(i, 0, when_item)
            table.setItem(i, 1, gen_item)
            table.setItem(i, 2, QTableWidgetItem(f"{r['result_count']:,}"))
            table.setItem(i, 3, QTableWidgetItem(r["params_json"][:120]))
        table.resizeColumnsToContents()

    def _build_templates_tab(self) -> QWidget:
        w = QWidget()
        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels(["Name", "Generator", "Updated"])
        _configure_header(table, stretch_column=0)
        rows = self.db.list_templates()
        table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            table.setItem(i, 0, QTableWidgetItem(r["name"]))
            table.setItem(i, 1, QTableWidgetItem(r["generator_id"]))
            table.setItem(i, 2, QTableWidgetItem(_fmt_time(r["updated_at"])))
        table.resizeColumnsToContents()
        layout = QVBoxLayout(w)
        layout.addWidget(table)
        return w

    def _build_exports_tab(self) -> QWidget:
        w = QWidget()
        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels(["When", "File", "Format", "Rows"])
        _configure_header(table, stretch_column=1)
        rows = self.db.list_exports()
        table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            table.setItem(i, 0, QTableWidgetItem(_fmt_time(r["created_at"])))
            table.setItem(i, 1, QTableWidgetItem(r["file_path"]))
            table.setItem(i, 2, QTableWidgetItem(r["format"]))
            table.setItem(i, 3, QTableWidgetItem(f"{r['row_count']:,}"))
        table.resizeColumnsToContents()
        layout = QVBoxLayout(w)
        layout.addWidget(table)
        return w
