<div align="center">

<img src="assets/icon/icon_128.png" alt="STRINGFORGE icon" width="96" height="96"/>

<img src="assets/banner.svg" alt="STRINGFORGE — Engineer Your Strings" width="100%"/>

<br/>

[![Python](https://img.shields.io/badge/python-3.11%2B-39ff6a?style=flat-square&logo=python&logoColor=black)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/UI-PySide6-39ff6a?style=flat-square)](https://doc.qt.io/qtforpython/)
[![Storage](https://img.shields.io/badge/storage-SQLite-39ff6a?style=flat-square)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/tests-83%20passing-39ff6a?style=flat-square)](#testing)
[![No eval](https://img.shields.io/badge/templates-no%20eval()-39ff6a?style=flat-square)](#the-pattern-engine)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-39ff6a?style=flat-square)](#installation)

**A desktop application for generating, combining, and exporting strings from patterns, templates, ranges, and rules.**

Built with Python 3 and PySide6 · SQLite-backed history & presets · plugin-extensible · 3 themes (hacker / dark / light)

[Features](#features) · [Screenshots](#ui-preview) · [Installation](#installation) · [Architecture](#architecture) · [Plugins](#plugin-system) · [Settings](#settings-reference) · [Testing](#testing)

</div>

---

> **STRINGFORGE is a synthetic test-data tool.** Its phone-number, password, and
> identifier generators produce placeholder/format samples for QA, UI testing, and
> policy validation — never real subscriber data, leaked credentials, or guessing
> attacks. See [Safety & design principles](#safety--design-principles).

## Features

| | |
|---|---|
| 🎛️ **11 dedicated generator tabs** | Name & Text, Number, Phone Format, Date & Year, Alphanumeric, Password Test Data, Custom Pattern Builder, Combination, Dashboard, History, Settings |
| 🧩 **Extensible pattern engine** | `{TEXT}{YEAR}`-style templates with filters (`{X\|upper\|pad:4}`) — parsed by a hand-written tokenizer, **no `eval()` anywhere** |
| 🔌 **Plugin architecture** | Manifest-based discovery; a broken or incompatible plugin is skipped, never fatal, so third-party generators can't take down the app |
| 🛡️ **Memory-safe by default** | Large or unbounded runs automatically stream to a file instead of filling RAM — see [the safety guard](#the-large-result-safety-guard) |
| 🗄️ **Persistent history** | SQLite-backed sessions, saved presets, and export history; forward-only schema migrations never touch existing data |
| 🌓 **Three themes** | Neon green-on-black hacker/terminal theme by default, plus a conventional neutral **dark** theme and a **light** theme — switchable live in Settings |
| 📤 **Streaming export** | TXT / CSV / JSON, written incrementally so exporting never duplicates the result set in memory |

## UI Preview

> Screenshots below are **illustrative previews** of the hacker theme, not literal
> application captures — this project was built and tested in a sandbox without a
> display attached to real PySide6. Once you run `python main.py` locally, swap these
> out for actual screenshots (see [`assets/`](assets/) — same filenames, same spot).

<p align="center">
  <img src="assets/preview_dashboard.svg" alt="Dashboard preview" width="100%"/>
</p>
<p align="center"><sub>Dashboard — quick actions, recent sessions, and plugin status at a glance</sub></p>

<p align="center">
  <img src="assets/preview_custom_pattern.svg" alt="Custom Pattern Builder preview, showing the large-result safety guard" width="100%"/>
</p>
<p align="center"><sub>Custom Pattern Builder — the large-result safety guard intercepting a 2.1M-result run before it can exhaust memory</sub></p>

<p align="center">
  <img src="assets/preview_themes.svg" alt="The three available themes: hacker, dark, and light" width="100%"/>
</p>
<p align="center"><sub>All three themes (Settings → Appearance) — hacker (neon terminal), dark (neutral slate), light</sub></p>

## Installation

Requires **Python 3.11+**.

```bash
cd STRINGFORGE
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

For running the test suite as well:

```bash
pip install -r requirements-dev.txt
pytest -v
```

Per-user data (the SQLite database, your saved patterns, and your own plugins) lives
**outside** the application folder, so re-installing or updating STRINGFORGE never
touches it:

| Platform | Location |
|---|---|
| Windows | `%APPDATA%\STRINGFORGE` |
| macOS | `~/Library/Application Support/STRINGFORGE` |
| Linux | `$XDG_DATA_HOME/stringforge` (usually `~/.local/share/stringforge`) |

Override with the `STRINGFORGE_HOME` environment variable.

## Quick start: the pattern engine

The Custom Pattern Builder is the core of the app. Define variables, write a template,
and preview before generating:

```text
Template:   {TEXT}{YEAR}-{DIGITS}

Variables:
  TEXT   = list:Alex|John|David
  YEAR   = range:2020:2026
  DIGITS = chars:@digits:4:4

Preview:    Alex2020-0000, Alex2020-0001, ... David2026-9999
```

Filters chain onto any placeholder: `{TEXT|upper}`, `{NUMBER|pad:5}`, `{TEXT|leet}`,
`{TEXT|repeat:2}`. See [`docs/DEVELOPER_GUIDE.md`](docs/DEVELOPER_GUIDE.md) for the
full placeholder/filter reference and how to register new ones from a plugin.

## App icon

<p align="center">
  <img src="assets/icon/icon_256.png" alt="STRINGFORGE icon at 256px" width="128" height="128"/>
</p>

A `>_` terminal prompt in the hacker theme's signature neon green, on a rounded dark
square — hand-drawn geometry (not a rendered font glyph), so it stays crisp and legible
all the way down to 16px. The running app sets this as its window/taskbar icon
automatically (`main.py`, `ui/main_window.py`); the full set lives in
[`assets/icon/`](assets/icon/):

| File | Use |
|---|---|
| `icon.svg` | editable vector source |
| `icon_16.png` … `icon_1024.png` | individual PNG sizes |
| `icon.ico` | Windows (multi-resolution: 16–256px in one file) |
| `icon.icns` | macOS |
| `make_icon.py` | regenerates every file above from one set of geometry constants |

When packaging a standalone executable, point your bundler at the matching file —
e.g. `pyinstaller --icon=assets/icon/icon.ico main.py` on Windows, or
`--icon=assets/icon/icon.icns` with `py2app`/`briefcase` on macOS.

## Architecture

```mermaid
flowchart LR
    subgraph UI["ui/ — PySide6 presentation layer"]
        MW[main_window.py]
        GEN[generic_generator_page.py]
        CPB[Custom Pattern Builder]
        CMB[Combination Generator]
        GRD[guarded_generation.py]
        WRK[worker.py — QThread]
    end

    subgraph CORE["core/ — UI-independent logic"]
        REG[registry.py<br/>GeneratorRegistry · PatternRegistry]
        ENG[pattern_engine.py<br/>tokenizer · Source types · filters]
        GENS[string_ · number_ · date_ ·<br/>phone_ · alphanumeric_ ·<br/>password_generator.py]
        CP[custom_pattern.py]
        CE[combination_engine.py]
        EXP[export_manager.py<br/>streaming TXT/CSV/JSON]
        PREV[preview.py<br/>HeadTailSampler]
    end

    subgraph DATA["Persistence"]
        DB[(SQLite<br/>database_manager.py)]
        PATS[(patterns/<br/>versioned JSON packs)]
    end

    subgraph PLUG["plugins/"]
        PM[plugin_manager.py]
        EX[examples/uuid_generator]
    end

    MW --> GEN --> GRD --> WRK --> EXP
    GRD --> PREV
    CPB --> CP --> ENG
    CMB --> CE --> ENG
    GENS --> REG
    ENG --> REG
    GRD --> DB
    MW --> DB
    CP --> PATS
    PM --> REG
    MW --> PM
    EX -.manifest + plugin.py.-> PM
```

Every generator (built-in or plugin) implements one small contract
([`core/base_generator.py`](core/base_generator.py)) and registers itself in
`GeneratorRegistry`. The UI discovers generators generically — `ui/main_window.py`
never needs to change when a new one is added. Pattern types, placeholders,
transforms, validators, combination methods, and output processors follow the same
Open-Closed pattern inside `PatternRegistry`.

## The large-result safety guard

Generating a very large number of results used to risk exhausting RAM. Every generate
action — on every generator page, the Custom Pattern Builder, and the Combination
Generator — now goes through the same decision:

```mermaid
flowchart TD
    A[User clicks Generate] --> B{generator.estimate&#40;params&#41;}
    B -->|"≤ threshold<br/>(default 50,000)"| C[Generate in memory<br/>— same as before]
    B -->|"&gt; threshold, or<br/>unknown size"| D{Confirm with user}
    D -->|No| E[Cancelled — nothing happens]
    D -->|Yes| F[Pick a destination file]
    F --> G[Stream every result to the file<br/>HeadTailSampler keeps only<br/>2×N items in memory]
    G --> H[Show first N / last N<br/>as an on-screen preview]
    G --> I[Record session + export<br/>in SQLite history]
```

Both the threshold and the preview sample size *N* are configurable in
**Settings → Generation limits**, and changes apply immediately, without restarting.
The only case that still scales with result count is **duplicate removal** — detecting
repeats inherently requires remembering every unique value seen so far, so disabling
it for very large runs gives the strongest memory guarantee.

## Plugin system

```mermaid
sequenceDiagram
    participant App as MainWindow (startup)
    participant PM as PluginManager
    participant Dir as plugins/installed, plugins/examples, user plugin dir
    participant Plug as a plugin's plugin.py

    App->>PM: discover_and_load()
    PM->>Dir: scan for folders with manifest.json
    loop each plugin folder
        PM->>PM: validate manifest (required fields, version, api_version)
        alt manifest invalid or version incompatible
            PM-->>App: LoadResult(ok=False, error=...)
        else manifest OK
            PM->>Plug: register(api)
            alt register() raises
                PM-->>App: LoadResult(ok=False, error=traceback)
            else success
                Plug->>PM: api.register_generator(...) / register_pattern_type(...) / ...
                PM-->>App: LoadResult(ok=True)
            end
        end
    end
    App->>App: build UI from GeneratorRegistry (always succeeds)
```

A broken, incompatible, or missing plugin is **always skipped, never fatal** — the
rest of the application starts normally regardless. Plugin status is visible on the
Dashboard and in Settings. A complete working example
([`plugins/examples/uuid_generator/`](plugins/examples/uuid_generator/)) adds a whole
new generator *and* a new `{UUID}`-style pattern type with zero edits to any core file.
Full walkthrough: [`docs/DEVELOPER_GUIDE.md`](docs/DEVELOPER_GUIDE.md).

## Settings reference

| Setting | Default | Options / hard limit | Purpose |
|---|---|---|---|
| Theme | `hacker` | `hacker` · `dark` · `light` | Visual theme — neon terminal, conventional neutral dark mode, or plain light |
| Max phone format generate count | 100,000 | 1,000,000 | Per-run cap for the Phone Number Format Generator |
| Large-result safety threshold | 50,000 | 1,000 – 5,000,000 | Above this estimated count (or unknown size), generation streams to a file instead of memory |
| Preview sample size (first/last *N*) | 100 | 10 – 5,000 | How many results are shown on screen for a streamed run |

## Project structure

```
STRINGFORGE/
  main.py                        entry point (opens maximized)
  requirements.txt / requirements-dev.txt
  core/                          UI-independent generation logic
    registry.py                   GeneratorRegistry + PatternRegistry (Open-Closed Principle)
    pattern_engine.py             template tokenizer/parser + Source types — NO eval()
    base_generator.py             contract every generator implements
    string_ / number_ / date_ / phone_ / alphanumeric_ / password_generator.py
    combination_engine.py         Combination Generator
    custom_pattern.py             Custom Pattern Builder (save/load/import/export)
    export_manager.py             streaming TXT/CSV/JSON export
    preview.py                    HeadTailSampler (memory-safe head/tail sampling)
    app_settings.py               central setting keys & defaults
    paths.py / version.py         per-user data locations, version constants
  ui/
    main_window.py, navigation.py, dashboard.py, theme.py (hacker + light)
    generic_generator_page.py     builds a full page from any generator's declared Params
    guarded_generation.py         shared large-result safety controller (QObject)
    worker.py                     QThread background generation with progress/cancel
    results_panel.py              shared results table: search/filter/copy/dedupe/export
    modules/                      one page per tab
  database/
    database_manager.py           SQLite: sessions, templates (presets), settings, exports
  plugins/
    plugin_manager.py             manifest-based discovery & safe loading
    examples/uuid_generator/      a complete example plugin
    installed/                    where installed (non-example) plugins live
  patterns/builtin/                built-in versioned pattern packs (JSON)
  tests/                          pytest unit tests (83 passing)
  docs/DEVELOPER_GUIDE.md          how to write a new generator plugin
  assets/                         README images (banner, UI previews)
    icon/                          app icon: icon.svg (source) + icon_*.png + icon.ico + icon.icns
                                   + make_icon.py (regenerates the whole set from one script)
```

## Safety & design principles

* **No `eval()` anywhere.** Templates are parsed by a hand-written tokenizer
  (`core/pattern_engine.py::tokenize_template`).
* **Phone generator** is placeholder/format-based with a configurable, hard-capped
  output limit (`core/phone_generator.py`) — a format sampler, not a real-number
  enumerator.
* **Password Test Data Generator** only creates fresh synthetic samples for
  policy/UI testing; no guessing, cracking, or leaked-credential features.
* **Memory safety** is structural, not a warning dialog alone — see
  [the large-result safety guard](#the-large-result-safety-guard).
* **Forward-only data migrations.** `database/database_manager.py` and
  `core/custom_pattern.py`'s versioned pattern packs never drop or silently rewrite
  existing user data on an update.

## Testing

```bash
pytest -v
```

83 tests cover the pattern engine, every generator module, the combination engine,
the custom pattern builder, export manager, database layer, the plugin manager
(including that a broken/incompatible plugin is skipped, never fatal), and the
large-result safety guard's sampling logic.

## Contributing

Issues and pull requests are welcome. Before submitting a new generator or pattern
type, please read [`docs/DEVELOPER_GUIDE.md`](docs/DEVELOPER_GUIDE.md) — most
additions should be a plugin, not a change to `core/`.

## License

*No license file is included yet — add one (MIT, Apache-2.0, or your organization's
internal license) before distributing this project publicly.*

---

<div align="center">
<sub>STRINGFORGE — ENGINEER YOUR STRINGS.</sub>
</div>
