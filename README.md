<div align="center">

<img src="assets/banner.svg" alt="STRINGFORGE — Engineer Your Strings" width="100%"/>

<br/>

[![Python](https://img.shields.io/badge/python-3.11%2B-39ff6a?style=flat-square&logo=python&logoColor=black)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/UI-PySide6-39ff6a?style=flat-square)](https://doc.qt.io/qtforpython/)
[![Storage](https://img.shields.io/badge/storage-SQLite-39ff6a?style=flat-square)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/tests-84%20passing-39ff6a?style=flat-square)](#testing)
[![No eval](https://img.shields.io/badge/templates-no%20eval()-39ff6a?style=flat-square)](#architecture)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-39ff6a?style=flat-square)](#installation)
[![License: MIT](https://img.shields.io/badge/license-MIT-39ff6a?style=flat-square)](LICENSE)

**A desktop application for generating, combining, and exporting strings from patterns, templates, ranges, and rules.**

Built with Python 3 and PySide6 · SQLite-backed history & presets · plugin-extensible · 3 themes (hacker / dark / light)

[Features](#features) · [Screenshots](#ui-preview) · [Installation](#installation) · [**How to use the app →**](USER_GUIDE.md) · [Architecture](#architecture) · [Settings](#settings-reference) · [Testing](#testing)

</div>

---

> 📖 **Just want to use the app?** Go straight to **[`USER_GUIDE.md`](USER_GUIDE.md)**
> — a plain walkthrough of every tab and every feature. This file covers installation
> and how the app is built.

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
    EX -.->|manifest + plugin.py| PM
```

Every generator (built-in or plugin) implements one small contract
([`core/base_generator.py`](core/base_generator.py)) and registers itself in
`GeneratorRegistry`. The UI discovers generators generically — `ui/main_window.py`
never needs to change when a new one is added. Pattern types, placeholders,
transforms, validators, combination methods, and output processors follow the same
Open-Closed pattern inside `PatternRegistry`.

### The large-result safety guard

Every generate action — every generator page, the Custom Pattern Builder, and the
Combination Generator — estimates its output size first. If that estimate is above a
configurable threshold (or can't be determined up front), STRINGFORGE asks for
confirmation, then streams every result straight to a file you choose instead of
holding it all in memory, showing only a first-*N*/last-*N* preview on screen
(`core/preview.py::HeadTailSampler`). Declining does nothing; the whole run is still
recorded in History either way. Both the threshold and *N* are configurable in
**Settings → Generation limits** and apply immediately. The one case that still scales
with result count is duplicate removal, which inherently needs to remember every
unique value seen so far.

### Plugins

A plugin is a folder with a `manifest.json` and a `plugin.py` exposing
`register(api)`; on startup, `plugins/plugin_manager.py` discovers and validates every
plugin it finds. A broken, incompatible, or missing plugin is **always skipped, never
fatal** — the rest of the app starts normally regardless, and plugin status is visible
on the Dashboard and in Settings. A complete working example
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
  main.py                   entry point (opens maximized)
  requirements.txt / requirements-dev.txt
  LICENSE                   MIT
  core/                     UI-independent generation logic
    registry.py               GeneratorRegistry + PatternRegistry (Open-Closed Principle)
    pattern_engine.py         template tokenizer/parser + Source types — NO eval()
    base_generator.py         contract every generator implements
    string_ / number_ / date_ / phone_ / alphanumeric_ / password_generator.py
    combination_engine.py     Combination Generator
    custom_pattern.py         Custom Pattern Builder (save/load/import/export)
    export_manager.py         streaming TXT/CSV/JSON export
    preview.py                HeadTailSampler (memory-safe head/tail sampling)
    app_settings.py           central setting keys & defaults
    paths.py / version.py     per-user data locations, version constants
  ui/                        PySide6 pages, navigation, themes, background worker
  database/
    database_manager.py       SQLite: sessions, templates (presets), settings, exports
  plugins/
    plugin_manager.py          manifest-based discovery & safe loading
    examples/uuid_generator/   a complete example plugin
  patterns/builtin/           built-in versioned pattern packs (JSON)
  tests/                      pytest unit tests (84 passing)
  docs/DEVELOPER_GUIDE.md      how to write a new generator plugin
  assets/                     images used in this README and USER_GUIDE.md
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

84 tests cover the pattern engine, every generator module, the combination engine,
the custom pattern builder, export manager, database layer, the plugin manager
(including that a broken/incompatible plugin is skipped, never fatal), and the
large-result safety guard's sampling logic.

## Contributing

Issues and pull requests are welcome. Before submitting a new generator or pattern
type, please read [`docs/DEVELOPER_GUIDE.md`](docs/DEVELOPER_GUIDE.md) — most
additions should be a plugin, not a change to `core/`.

## License

[MIT](LICENSE) — see the [`LICENSE`](LICENSE) file for the full text. Update the
copyright holder name in that file if you're distributing this under your own name
or organization.

---

<div align="center">
<sub>STRINGFORGE — ENGINEER YOUR STRINGS.</sub>
</div>