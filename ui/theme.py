"""Three themes, selectable in Settings -> Appearance:
  - hacker: black background, neon green monospace terminal look (the default)
  - dark:   a conventional neutral dark UI (slate grays, blue accent) for people who
            want a normal-looking dark mode without the green terminal aesthetic
  - light:  a plain light theme
"""
from __future__ import annotations

HACKER_QSS = """
* { font-family: "JetBrains Mono", "Fira Code", "Consolas", monospace; }
QMainWindow, QWidget { background-color: #050806; color: #39ff6a; }
QWidget#Sidebar { background-color: #03100a; border-right: 1px solid #0f3d24; }
QListWidget#NavList { background-color: #03100a; border: none; color: #39ff6a; font-size: 13px; outline: none; }
QListWidget#NavList::item { padding: 10px 14px; border-left: 3px solid transparent; }
QListWidget#NavList::item:selected { background-color: #0c2416; border-left: 3px solid #39ff6a; color: #baffc9; }
QListWidget#NavList::item:hover:!selected { background-color: #081a10; }
QLabel#AppTitle { color: #39ff6a; font-size: 20px; font-weight: 700; letter-spacing: 2px; padding: 16px 14px 0 14px; }
QLabel#AppTagline { color: #1fae4a; font-size: 10px; letter-spacing: 1px; padding: 0 14px 14px 14px; }
QLabel#SectionTitle { color: #7CFC9B; font-size: 16px; font-weight: 600; padding: 4px 0; }
QLabel#HelpText { color: #2fae60; font-size: 11px; }
QGroupBox { border: 1px solid #124a28; border-radius: 4px; margin-top: 10px; padding-top: 10px; color:#39ff6a; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QComboBox, QListView {
    background-color: #06120c; color: #c9ffd6; border: 1px solid #1c5a33; border-radius: 3px; padding: 4px;
    selection-background-color: #1fae4a; selection-color: #04120a;
}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #39ff6a; }
QCheckBox { color: #baffc9; spacing: 6px; }
QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #1c5a33; background: #06120c; }
QCheckBox::indicator:checked { background-color: #39ff6a; border: 1px solid #39ff6a; }
QPushButton {
    background-color: #0c2416; color: #39ff6a; border: 1px solid #39ff6a; border-radius: 3px; padding: 7px 16px;
}
QPushButton:hover { background-color: #163a22; }
QPushButton:pressed { background-color: #1fae4a; color: #04120a; }
QPushButton:disabled { color: #2b6b43; border-color: #124a28; }
QPushButton#Primary { background-color: #1fae4a; color: #03100a; font-weight: 700; }
QPushButton#Primary:hover { background-color: #39ff6a; }
QPushButton#Danger { border-color: #ff5a5a; color: #ff8a8a; }
QTableView, QTreeView {
    background-color: #06120c; alternate-background-color: #081a10; color: #d7ffe1;
    gridline-color: #12351f; border: 1px solid #124a28; selection-background-color: #1fae4a; selection-color: #03100a;
}
QHeaderView::section { background-color: #0c2416; color: #39ff6a; border: none; padding: 6px; }
QTabWidget::pane { border: 1px solid #124a28; }
QTabBar::tab { background: #0c2416; color: #39ff6a; padding: 8px 14px; }
QTabBar::tab:selected { background: #1fae4a; color: #03100a; }
QProgressBar { border: 1px solid #1c5a33; border-radius: 3px; text-align: center; color: #d7ffe1; background: #06120c; }
QProgressBar::chunk { background-color: #39ff6a; }
QStatusBar { background: #03100a; color: #2fae60; }
QScrollBar:vertical { background: #06120c; width: 10px; }
QScrollBar::handle:vertical { background: #1c5a33; border-radius: 4px; }
QToolTip { background-color: #0c2416; color: #baffc9; border: 1px solid #39ff6a; }
"""

DARK_QSS = """
* { font-family: "Segoe UI", "Inter", "Helvetica Neue", "Noto Sans", sans-serif; }
QMainWindow, QWidget { background-color: #0d1117; color: #c9d1d9; }
QWidget#Sidebar { background-color: #010409; border-right: 1px solid #21262d; }
QListWidget#NavList { background-color: #010409; border: none; color: #c9d1d9; font-size: 13px; outline: none; }
QListWidget#NavList::item { padding: 10px 14px; border-left: 3px solid transparent; }
QListWidget#NavList::item:selected { background-color: #161b22; border-left: 3px solid #58a6ff; color: #ffffff; }
QListWidget#NavList::item:hover:!selected { background-color: #0d1117; }
QLabel#AppTitle { color: #e6edf3; font-size: 20px; font-weight: 700; letter-spacing: 1px; padding: 16px 14px 0 14px; }
QLabel#AppTagline { color: #8b949e; font-size: 10px; letter-spacing: 1px; padding: 0 14px 14px 14px; }
QLabel#SectionTitle { color: #e6edf3; font-size: 16px; font-weight: 600; padding: 4px 0; }
QLabel#HelpText { color: #8b949e; font-size: 11px; }
QGroupBox { border: 1px solid #30363d; border-radius: 6px; margin-top: 10px; padding-top: 10px; color: #c9d1d9; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #8b949e; }
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QComboBox, QListView {
    background-color: #161b22; color: #e6edf3; border: 1px solid #30363d; border-radius: 6px; padding: 4px;
    selection-background-color: #1f6feb; selection-color: #ffffff;
}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #58a6ff; }
QCheckBox { color: #c9d1d9; spacing: 6px; }
QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #30363d; background: #161b22; border-radius: 3px; }
QCheckBox::indicator:checked { background-color: #1f6feb; border: 1px solid #1f6feb; }
QPushButton {
    background-color: #21262d; color: #c9d1d9; border: 1px solid #30363d; border-radius: 6px; padding: 7px 16px;
}
QPushButton:hover { background-color: #30363d; border-color: #8b949e; }
QPushButton:pressed { background-color: #1f6feb; color: #ffffff; }
QPushButton:disabled { color: #484f58; border-color: #21262d; }
QPushButton#Primary { background-color: #238636; color: #ffffff; border: 1px solid #2ea043; font-weight: 700; }
QPushButton#Primary:hover { background-color: #2ea043; }
QPushButton#Danger { border-color: #f85149; color: #ff7b72; }
QTableView, QTreeView {
    background-color: #0d1117; alternate-background-color: #161b22; color: #c9d1d9;
    gridline-color: #21262d; border: 1px solid #30363d; selection-background-color: #1f6feb; selection-color: #ffffff;
}
QHeaderView::section { background-color: #161b22; color: #c9d1d9; border: none; padding: 6px; }
QTabWidget::pane { border: 1px solid #30363d; }
QTabBar::tab { background: #161b22; color: #8b949e; padding: 8px 14px; }
QTabBar::tab:selected { background: #1f6feb; color: #ffffff; }
QProgressBar { border: 1px solid #30363d; border-radius: 6px; text-align: center; color: #c9d1d9; background: #161b22; }
QProgressBar::chunk { background-color: #1f6feb; }
QStatusBar { background: #010409; color: #8b949e; }
QScrollBar:vertical { background: #0d1117; width: 10px; }
QScrollBar::handle:vertical { background: #30363d; border-radius: 4px; }
QToolTip { background-color: #161b22; color: #e6edf3; border: 1px solid #30363d; }
"""

LIGHT_QSS = """
* { font-family: "Segoe UI", "Helvetica Neue", sans-serif; }
QMainWindow, QWidget { background-color: #f6f7f9; color: #1b1f24; }
QWidget#Sidebar { background-color: #ffffff; border-right: 1px solid #dfe3e8; }
QListWidget#NavList { background-color: #ffffff; border: none; color: #1b1f24; font-size: 13px; outline: none; }
QListWidget#NavList::item { padding: 10px 14px; border-left: 3px solid transparent; }
QListWidget#NavList::item:selected { background-color: #e8f0ff; border-left: 3px solid #2f6fed; color: #14305e; }
QListWidget#NavList::item:hover:!selected { background-color: #f1f4f8; }
QLabel#AppTitle { color: #14305e; font-size: 20px; font-weight: 700; padding: 16px 14px 0 14px; }
QLabel#AppTagline { color: #5b6673; font-size: 10px; letter-spacing: 1px; padding: 0 14px 14px 14px; }
QLabel#SectionTitle { color: #14305e; font-size: 16px; font-weight: 600; padding: 4px 0; }
QLabel#HelpText { color: #5b6673; font-size: 11px; }
QGroupBox { border: 1px solid #dfe3e8; border-radius: 6px; margin-top: 10px; padding-top: 10px; color: #1b1f24; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #5b6673; }
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QComboBox, QListView {
    background-color: #ffffff; color: #1b1f24; border: 1px solid #c7cdd4; border-radius: 4px; padding: 4px;
    selection-background-color: #2f6fed; selection-color: #ffffff;
}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #2f6fed; }
QCheckBox { color: #1b1f24; spacing: 6px; }
QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #c7cdd4; background: #ffffff; border-radius: 3px; }
QCheckBox::indicator:checked { background-color: #2f6fed; border: 1px solid #2f6fed; }
QPushButton { padding: 7px 14px; border-radius: 4px; border: 1px solid #c7cdd4; background: white; color: #1b1f24; }
QPushButton:hover { background-color: #f1f4f8; }
QPushButton:pressed { background-color: #e3e9f5; }
QPushButton:disabled { color: #a7aeb6; border-color: #e3e7ec; }
QPushButton#Primary { background-color: #2f6fed; color: white; border-radius: 4px; padding: 7px 16px; font-weight: 600; border: none; }
QPushButton#Primary:hover { background-color: #3f7bf5; }
QPushButton#Danger { border-color: #e5484d; color: #c22; }
QTableView, QTreeView {
    background: white; alternate-background-color: #f5f7fa; color: #1b1f24;
    gridline-color: #e3e7ec; border: 1px solid #dfe3e8; selection-background-color: #2f6fed; selection-color: #ffffff;
}
QHeaderView::section { background-color: #f1f4f8; color: #1b1f24; border: none; padding: 6px; }
QTabWidget::pane { border: 1px solid #dfe3e8; }
QTabBar::tab { background: #f1f4f8; color: #1b1f24; padding: 8px 14px; }
QTabBar::tab:selected { background: #2f6fed; color: white; }
QProgressBar { border: 1px solid #c7cdd4; border-radius: 4px; text-align: center; color: #1b1f24; background: #ffffff; }
QProgressBar::chunk { background-color: #2f6fed; }
QStatusBar { background: #ffffff; color: #5b6673; }
QScrollBar:vertical { background: #f6f7f9; width: 10px; }
QScrollBar::handle:vertical { background: #c7cdd4; border-radius: 4px; }
QToolTip { background-color: #1b1f24; color: #ffffff; border: 1px solid #c7cdd4; }
"""

THEMES = {"hacker": HACKER_QSS, "dark": DARK_QSS, "light": LIGHT_QSS}


def apply_theme(app, theme_name: str = "hacker") -> None:
    app.setStyleSheet(THEMES.get(theme_name, HACKER_QSS))
