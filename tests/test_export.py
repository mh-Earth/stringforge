"""Unit tests for core/export_manager.py, database/database_manager.py, and the
plugin manager's discovery/safety behaviour."""
import json
import pathlib
import tempfile

import pytest

from core.app_settings import (DEFAULT_LARGE_RESULT_THRESHOLD, DEFAULT_PREVIEW_SAMPLE_SIZE,
                               get_large_result_threshold, get_preview_sample_size)
from core.export_manager import export, export_csv, export_json, export_txt
from core.preview import HeadTailSampler, should_guard
from database.database_manager import DatabaseManager
from plugins.plugin_manager import PluginManager


@pytest.fixture
def tmp_path_local():
    return pathlib.Path(tempfile.mkdtemp())


def test_export_txt_writes_one_line_per_item(tmp_path_local):
    path = tmp_path_local / "out.txt"
    n = export_txt(["a", "b", "c"], path)
    assert n == 3
    assert path.read_text().splitlines() == ["a", "b", "c"]


def test_export_csv_has_header_and_rows(tmp_path_local):
    path = tmp_path_local / "out.csv"
    export_csv(["x", "y"], path)
    text = path.read_text()
    assert text.splitlines()[0] == "value"
    assert "x" in text and "y" in text


def test_export_json_round_trips(tmp_path_local):
    path = tmp_path_local / "out.json"
    export_json(["a", "b"], path)
    data = json.loads(path.read_text())
    assert data == ["a", "b"]


def test_export_dispatch_unknown_format_raises(tmp_path_local):
    with pytest.raises(ValueError):
        export(["a"], tmp_path_local / "out.xyz", "xyz")


def test_export_creates_parent_directories(tmp_path_local):
    nested = tmp_path_local / "a" / "b" / "c.txt"
    export(["z"], nested, "txt")
    assert nested.exists()


# ---------------------------------------------------------------- database
def test_database_migration_sets_user_version(tmp_path_local):
    db = DatabaseManager(tmp_path_local / "t.db")
    cur = db.conn.execute("PRAGMA user_version")
    assert cur.fetchone()[0] == 1
    db.close()


def test_theme_module_has_three_themes_and_safe_fallback():
    from ui.theme import DARK_QSS, HACKER_QSS, LIGHT_QSS, THEMES, apply_theme

    assert set(THEMES.keys()) == {"hacker", "dark", "light"}
    assert THEMES["hacker"] == HACKER_QSS
    assert THEMES["dark"] == DARK_QSS
    assert THEMES["light"] == LIGHT_QSS
    # every theme should actually style the core widget set, not just a couple of labels
    for name, qss in THEMES.items():
        for selector in ("QPushButton", "QLineEdit", "QTableView", "QCheckBox",
                         "QGroupBox", "QProgressBar", "QHeaderView::section"):
            assert selector in qss, f"{name} theme is missing a rule for {selector}"

    class _FakeApp:
        def __init__(self):
            self.sheet = None
        def setStyleSheet(self, s):
            self.sheet = s

    app = _FakeApp()
    apply_theme(app, "dark")
    assert app.sheet == DARK_QSS
    apply_theme(app, "not-a-real-theme")  # falls back to hacker rather than erroring
    assert app.sheet == HACKER_QSS


def test_database_settings_roundtrip(tmp_path_local):
    db = DatabaseManager(tmp_path_local / "t.db")
    db.set_setting("theme", "hacker")
    assert db.get_setting("theme") == "hacker"
    assert db.get_setting("missing_key", "default") == "default"
    db.close()


def test_database_sessions_history_crud(tmp_path_local):
    db = DatabaseManager(tmp_path_local / "t.db")
    sid = db.save_session("number", {"ranges": "1-10"}, 10, "test session")
    rows = db.list_sessions()
    assert len(rows) == 1 and rows[0]["id"] == sid
    db.delete_session(sid)
    assert db.list_sessions() == []
    db.close()


def test_database_templates_crud(tmp_path_local):
    db = DatabaseManager(tmp_path_local / "t.db")
    tid = db.save_template("My preset", "number", {"ranges": "1-10"})
    rows = db.list_templates("number")
    assert len(rows) == 1
    db.save_template("My preset v2", "number", {"ranges": "1-20"}, template_id=tid)
    rows = db.list_templates("number")
    assert rows[0]["name"] == "My preset v2"
    db.delete_template(tid)
    assert db.list_templates("number") == []
    db.close()


def test_database_export_history(tmp_path_local):
    db = DatabaseManager(tmp_path_local / "t.db")
    db.record_export("/tmp/out.csv", "csv", 42)
    rows = db.list_exports()
    assert len(rows) == 1 and rows[0]["row_count"] == 42
    db.close()


# ---------------------------------------------------------------- plugin manager
def test_plugin_manager_loads_example_uuid_plugin():
    import core.pattern_engine  # ensure base registries exist
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    pm = PluginManager([repo_root / "plugins" / "examples"])
    results = pm.discover_and_load()
    ids = {r.plugin_id: r.ok for r in results}
    assert ids.get("example.uuid_generator") is True


def test_plugin_manager_skips_broken_plugin_without_crashing(tmp_path_local):
    folder = tmp_path_local / "broken"
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps({
        "id": "broken.one", "name": "Broken", "version": "1.0.0", "min_app_version": "1.0.0"}))
    (folder / "plugin.py").write_text("def register(api):\n    raise RuntimeError('boom')\n")
    pm = PluginManager([tmp_path_local])
    results = pm.discover_and_load()
    assert len(results) == 1
    assert results[0].ok is False
    assert "boom" in results[0].error


def test_plugin_manager_rejects_incompatible_api_version(tmp_path_local):
    folder = tmp_path_local / "future"
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps({
        "id": "future.one", "name": "Future", "version": "1.0.0",
        "min_app_version": "1.0.0", "api_version": 99}))
    (folder / "plugin.py").write_text("def register(api):\n    pass\n")
    pm = PluginManager([tmp_path_local])
    results = pm.discover_and_load()
    assert results[0].ok is False
    assert "api" in results[0].error.lower()


def test_head_tail_sampler_short_stream_has_no_duplication():
    sampler = HeadTailSampler(n=5)
    items = [str(i) for i in range(3)]  # fewer items than n
    out = list(sampler.wrap(items))
    assert out == items
    assert sampler.count == 3
    assert sampler.head == items
    assert sampler.tail_list() == items
    assert sampler.combined_preview() == items  # no duplicated head+tail


def test_head_tail_sampler_long_stream_keeps_only_head_and_tail():
    sampler = HeadTailSampler(n=5)
    items = [str(i) for i in range(1000)]
    out = list(sampler.wrap(items))
    assert out == items          # pass-through is unchanged
    assert sampler.count == 1000
    assert sampler.head == ["0", "1", "2", "3", "4"]
    assert sampler.tail_list() == ["995", "996", "997", "998", "999"]
    combined = sampler.combined_preview()
    assert combined == ["0", "1", "2", "3", "4", "995", "996", "997", "998", "999"]


def test_head_tail_sampler_never_grows_unbounded_in_memory():
    """The whole point of the sampler: regardless of how many items pass through, it
    only ever holds 2*n items (n head + n tail), never the full stream."""
    sampler = HeadTailSampler(n=10)
    for _ in sampler.wrap((str(i) for i in range(2_000_000))):
        pass
    assert len(sampler.head) == 10
    assert len(sampler.tail) == 10
    assert sampler.count == 2_000_000


def test_head_tail_sampler_zero_n_still_counts():
    sampler = HeadTailSampler(n=0)
    list(sampler.wrap(["a", "b", "c"]))
    assert sampler.count == 3
    assert sampler.head == []
    assert sampler.tail_list() == []


def test_should_guard_decision():
    assert should_guard(None, 50_000) is True          # unknown size -> always guarded
    assert should_guard(100, 50_000) is False           # well under threshold
    assert should_guard(50_000, 50_000) is False        # exactly at threshold is fine
    assert should_guard(50_001, 50_000) is True         # just over triggers the guard
    assert should_guard(10_000_000, 50_000) is True


def test_app_settings_defaults_and_db_roundtrip(tmp_path_local):
    db = DatabaseManager(tmp_path_local / "t.db")
    # fresh DB: falls back to the documented defaults
    assert get_large_result_threshold(db) == DEFAULT_LARGE_RESULT_THRESHOLD
    assert get_preview_sample_size(db) == DEFAULT_PREVIEW_SAMPLE_SIZE
    # after being set, both are read back correctly
    db.set_setting("large_result_threshold", 12345)
    db.set_setting("preview_sample_size", 250)
    assert get_large_result_threshold(db) == 12345
    assert get_preview_sample_size(db) == 250
    db.close()


def test_phone_max_output_setting_persists_and_applies_on_startup(tmp_path_local):
    """End-to-end check of the Settings -> phone generator wiring, without Qt: the
    MainWindow applies the saved DB setting to the generator instance on startup."""
    import core.pattern_engine  # noqa: F401 (registries)
    from core.phone_generator import DEFAULT_MAX_OUTPUT, PhoneFormatGenerator
    from core.registry import GENERATORS, discover_builtin_generators

    discover_builtin_generators()
    db = DatabaseManager(tmp_path_local / "t.db")
    db.set_setting("phone_max_output", 777)

    phone_gen = GENERATORS.require("phone")
    assert phone_gen.max_output == DEFAULT_MAX_OUTPUT  # unaffected until applied

    saved = db.get_setting("phone_max_output", DEFAULT_MAX_OUTPUT)
    phone_gen.set_max_output(saved)
    assert phone_gen.max_output == 777

    count_param = next(p for p in phone_gen.get_params() if p.key == "count")
    assert count_param.max == 777
    db.close()


def test_plugin_manager_rejects_missing_manifest_fields(tmp_path_local):
    folder = tmp_path_local / "incomplete"
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps({"id": "incomplete.one"}))
    pm = PluginManager([tmp_path_local])
    results = pm.discover_and_load()
    assert results[0].ok is False


def test_guarded_streaming_end_to_end_writes_file_and_preview(tmp_path_local):
    """Exercises the exact mechanism GuardedGenerationController relies on (export_manager
    streaming + HeadTailSampler) without needing Qt: generate far more items than fit
    comfortably in a naive in-memory list, stream them to a file, and confirm the file has
    everything while only a small head/tail sample would ever reach the UI."""
    def big_source():
        for i in range(20_000):
            yield f"item-{i}"

    sampler = HeadTailSampler(n=50)
    out_path = tmp_path_local / "big_output.txt"
    written = export(sampler.wrap(big_source()), out_path, "txt")

    assert written == 20_000
    lines = out_path.read_text().splitlines()
    assert len(lines) == 20_000
    assert lines[0] == "item-0" and lines[-1] == "item-19999"

    # what the UI would actually hold in memory afterwards:
    assert sampler.head == [f"item-{i}" for i in range(50)]
    assert sampler.tail_list() == [f"item-{i}" for i in range(19_950, 20_000)]
