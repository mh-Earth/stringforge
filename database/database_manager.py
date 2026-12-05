"""SQLite persistence: generation sessions/configs, custom templates (presets), settings,
export history. Migrations are forward-only and additive, so updates never drop or
silently rewrite a user's existing rows (see docs/DEVELOPER_GUIDE.md "Compatibility")."""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = 1

_MIGRATIONS: dict[int, tuple[str, ...]] = {
    1: (
        """CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            generator_id TEXT NOT NULL,
            name TEXT NOT NULL DEFAULT '',
            params_json TEXT NOT NULL,
            result_count INTEGER NOT NULL DEFAULT 0,
            created_at REAL NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            generator_id TEXT NOT NULL,
            params_json TEXT NOT NULL,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS exports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            file_path TEXT NOT NULL,
            format TEXT NOT NULL,
            row_count INTEGER NOT NULL,
            created_at REAL NOT NULL,
            FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE SET NULL
        )""",
        "CREATE INDEX IF NOT EXISTS idx_sessions_created ON sessions(created_at)",
        "CREATE INDEX IF NOT EXISTS idx_templates_generator ON templates(generator_id)",
    ),
    # Future updates add a new numbered tuple here (e.g. 2: (...ALTER/CREATE statements...))
    # and bump SCHEMA_VERSION. Existing rows and tables are never dropped or rewritten.
}


class DatabaseManager:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def _migrate(self) -> None:
        cur = self.conn.execute("PRAGMA user_version")
        current = cur.fetchone()[0]
        for version in sorted(v for v in _MIGRATIONS if v > current):
            with self.conn:
                for stmt in _MIGRATIONS[version]:
                    self.conn.execute(stmt)
                self.conn.execute(f"PRAGMA user_version = {version}")
            current = version

    def close(self):
        self.conn.close()

    # ---- settings ----------------------------------------------------------
    def get_setting(self, key: str, default: Any = None) -> Any:
        row = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        if row is None:
            return default
        try:
            return json.loads(row["value"])
        except (json.JSONDecodeError, TypeError):
            return row["value"]

    def set_setting(self, key: str, value: Any) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, json.dumps(value)))

    def all_settings(self) -> dict:
        return {r["key"]: self.get_setting(r["key"]) for r in self.conn.execute("SELECT key FROM settings")}

    # ---- sessions (history) -------------------------------------------------
    def save_session(self, generator_id: str, params: dict, result_count: int, name: str = "") -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO sessions(generator_id, name, params_json, result_count, created_at) "
                "VALUES (?,?,?,?,?)",
                (generator_id, name, json.dumps(params), result_count, time.time()))
            return cur.lastrowid

    def list_sessions(self, generator_id: str | None = None, limit: int = 200) -> list[sqlite3.Row]:
        if generator_id:
            return self.conn.execute(
                "SELECT * FROM sessions WHERE generator_id=? ORDER BY created_at DESC LIMIT ?",
                (generator_id, limit)).fetchall()
        return self.conn.execute(
            "SELECT * FROM sessions ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()

    def get_session(self, session_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()

    def delete_session(self, session_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))

    # ---- templates (saved presets per generator) ---------------------------
    def save_template(self, name: str, generator_id: str, params: dict, template_id: int | None = None) -> int:
        now = time.time()
        with self.conn:
            if template_id:
                self.conn.execute(
                    "UPDATE templates SET name=?, params_json=?, updated_at=? WHERE id=?",
                    (name, json.dumps(params), now, template_id))
                return template_id
            cur = self.conn.execute(
                "INSERT INTO templates(name, generator_id, params_json, created_at, updated_at) "
                "VALUES (?,?,?,?,?)",
                (name, generator_id, json.dumps(params), now, now))
            return cur.lastrowid

    def list_templates(self, generator_id: str | None = None) -> list[sqlite3.Row]:
        if generator_id:
            return self.conn.execute(
                "SELECT * FROM templates WHERE generator_id=? ORDER BY updated_at DESC",
                (generator_id,)).fetchall()
        return self.conn.execute("SELECT * FROM templates ORDER BY updated_at DESC").fetchall()

    def delete_template(self, template_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM templates WHERE id=?", (template_id,))

    # ---- export history ------------------------------------------------------
    def record_export(self, file_path: str, fmt: str, row_count: int, session_id: int | None = None) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO exports(session_id, file_path, format, row_count, created_at) VALUES (?,?,?,?,?)",
                (session_id, file_path, fmt, row_count, time.time()))
            return cur.lastrowid

    def list_exports(self, limit: int = 200) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM exports ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
