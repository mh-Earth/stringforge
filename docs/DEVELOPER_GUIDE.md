# STRINGFORGE Developer Guide — Writing a Plugin

STRINGFORGE follows the **Open-Closed Principle**: the core application is open for
extension but closed for modification. New generators, pattern types, placeholders,
formatting rules, transformations, validators, combination methods and output
processors are added through the **plugin system** — without editing any file under
`core/` or `ui/`.

This guide builds the included example plugin, `plugins/examples/uuid_generator/`,
from scratch.

## 1. Anatomy of a plugin

A plugin is a directory containing exactly two files:

```
plugins/examples/uuid_generator/
  manifest.json
  plugin.py
```

### manifest.json

```json
{
  "id": "example.uuid_generator",
  "name": "UUID Generator (Example Plugin)",
  "version": "1.0.0",
  "min_app_version": "1.0.0",
  "description": "Adds a UUID v4 generator page and a {UUID} pattern type.",
  "author": "STRINGFORGE Team",
  "dependencies": [],
  "supported_generator_types": ["uuid"],
  "api_version": 1
}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Globally unique plugin id (reverse-DNS-ish convention recommended) |
| `name` | yes | Human-readable name shown in Settings and the Dashboard |
| `version` | yes | The plugin's own version |
| `min_app_version` | yes | Oldest STRINGFORGE version this plugin works with |
| `description`, `author` | no | Shown in Settings |
| `dependencies` | no | Reserved for future dependency resolution between plugins |
| `supported_generator_types` | no | Informational tag list |
| `api_version` | no (default 1) | Must be `<=` the app's `PLUGIN_API_VERSION` (`core/version.py`) |

If a required field is missing, the version is incompatible, or `plugin.py` raises any
exception, the plugin is skipped with a logged reason — **the rest of the application
still starts normally.** You can verify this yourself: `tests/test_export.py` has
`test_plugin_manager_skips_broken_plugin_without_crashing` and
`test_plugin_manager_rejects_incompatible_api_version`.

### plugin.py

Must define one function: `register(api) -> None`. The `api` object
(`plugins/plugin_manager.py::PluginAPI`) is the *only* way a plugin should touch the
application — never import and monkeypatch `core/*` modules directly.

```python
def register(api) -> None:
    api.register_generator(MyGenerator)
    api.register_pattern_type("uuid", build_uuid_source, description="uuid[:4]")
```

`PluginAPI` methods:

| Method | Adds to |
|---|---|
| `register_generator(cls_or_instance)` | a new tab-equivalent generator (auto-discovered, gets a full page) |
| `register_pattern_type(name, builder, description)` | a new `name:args` source for Custom Pattern Builder variables |
| `register_placeholder(name, factory, description)` | a built-in placeholder shortcut |
| `register_transform(name, fn, description)` | a `{VAR|name}` case/character transform |
| `register_formatter(name, fn, description)` | a `{VAR|name:arg}` formatting rule |
| `register_validator(name, fn, description)` | a rule usable for filtering generated output |
| `register_output_processor(name, fn, description)` | a post-processing step over a result stream |
| `register_combination_method(name, method, description)` | a new way to combine lists in the Combination Generator |

## 2. Step by step: adding a generator

1. **Subclass `BaseGenerator`** (`core/base_generator.py`) and implement
   `get_params()`, `validate()`, `estimate()`, `iterate()`. This is the exact same
   contract every built-in generator uses — see `core/number_generator.py` for a short
   example.
2. **Give it a unique `id`.** The UI uses this as both the registry key and the
   navigation/history key.
3. **Call `api.register_generator(YourGenerator)`** inside `register()`.
4. Drop the folder into your user plugin directory (see Settings → Data locations for
   the path, or set `STRINGFORGE_HOME`) and restart STRINGFORGE — or place it under
   `plugins/installed/` to ship it with the app. It will appear in the sidebar
   automatically, with a fully working generate/preview/estimate/export page, no UI
   code required.

## 3. Step by step: adding a pattern type (new placeholder source)

A pattern type is a function `builder(args: str) -> Source` where `Source` is defined
in `core/pattern_engine.py`. Implement `count()`, `__iter__()`, and `sample(rng)`.
Once registered, `NAME = yourtype:args` becomes usable in the Custom Pattern Builder's
variable box, exactly like the built-in `list:`, `range:`, and `chars:` types.

```python
class _MySource(Source):
    def count(self): ...
    def __iter__(self): ...
    def sample(self, rng): ...

def build(args: str) -> Source:
    return _MySource(args)

def register(api):
    api.register_pattern_type("mytype", build, description="mytype:args — what it does")
```

## 4. Compatibility rules plugins must follow

* Never write to another plugin's or the core's registry entries (`replace=True` is
  reserved for the owning module's own re-registration, e.g. during a hot-reload).
* Never rely on internal attributes of `core/pattern_engine.py` not exposed via
  `PluginAPI` — the engine's internals may change between versions as long as the
  `Source`/`BaseGenerator` contracts stay stable.
* Treat `core/version.py::PLUGIN_API_VERSION` as the contract version: bump your own
  manifest's `api_version` only when you actually use a feature introduced in that
  API version.

## 5. Testing a plugin

```python
from plugins.plugin_manager import PluginManager
pm = PluginManager([Path("plugins/your_plugin_parent_dir")])
results = pm.discover_and_load()
assert results[0].ok, results[0].error
```

See `tests/test_export.py` for worked examples, including the negative cases (broken
plugin, incompatible API version, incomplete manifest).
