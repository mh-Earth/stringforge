"""Plugin discovery & loading (Open-Closed: adds generators/patterns without touching core).

A plugin is a directory containing:
    manifest.json   -- see PluginManifest fields below
    plugin.py        -- defines `def register(api: PluginAPI) -> None`

On startup, `discover_and_load()` scans the built-in `plugins/installed/` directory and
the user's own plugin directory (see core/paths.py), validates each manifest, and calls
`register(api)` inside a try/except: a broken or incompatible plugin is skipped with a
logged reason and NEVER prevents the rest of the application from starting.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from core.base_generator import BaseGenerator
from core.registry import GENERATORS, PATTERNS, RegistryError
from core.version import APP_VERSION, PLUGIN_API_VERSION, parse_version

MANIFEST_NAME = "manifest.json"
ENTRY_NAME = "plugin.py"
REQUIRED_MANIFEST_FIELDS = ("id", "name", "version", "min_app_version")


@dataclass
class PluginManifest:
    id: str
    name: str
    version: str
    min_app_version: str = "0.0.0"
    description: str = ""
    author: str = ""
    dependencies: list[str] = field(default_factory=list)
    supported_generator_types: list[str] = field(default_factory=list)
    api_version: int = PLUGIN_API_VERSION

    @classmethod
    def from_file(cls, path: Path) -> "PluginManifest":
        data = json.loads(path.read_text(encoding="utf-8"))
        missing = [f for f in REQUIRED_MANIFEST_FIELDS if not data.get(f)]
        if missing:
            raise ValueError(f"manifest is missing required field(s): {', '.join(missing)}")
        allowed = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in allowed})


@dataclass
class LoadResult:
    plugin_id: str
    name: str
    path: Path
    ok: bool
    error: str = ""
    manifest: PluginManifest | None = None


class PluginAPI:
    """What a plugin's `register()` receives. Deliberately narrow: plugins extend
    through registries, never by importing/monkeypatching core modules directly."""

    def __init__(self, plugin_id: str):
        self.plugin_id = plugin_id
        self.generators = GENERATORS
        self.patterns = PATTERNS

    def register_generator(self, generator: BaseGenerator | type):
        return self.generators.register(generator, owner=self.plugin_id)

    def register_placeholder(self, name: str, factory: Callable, description: str = ""):
        return self.patterns.placeholders.register(name, factory, owner=self.plugin_id, description=description)

    def register_pattern_type(self, name: str, builder: Callable, description: str = ""):
        return self.patterns.source_types.register(name, builder, owner=self.plugin_id, description=description)

    def register_transform(self, name: str, fn: Callable, description: str = ""):
        return self.patterns.transforms.register(name, fn, owner=self.plugin_id, description=description)

    def register_formatter(self, name: str, fn: Callable, description: str = ""):
        return self.patterns.formatters.register(name, fn, owner=self.plugin_id, description=description)

    def register_validator(self, name: str, fn: Callable, description: str = ""):
        return self.patterns.validators.register(name, fn, owner=self.plugin_id, description=description)

    def register_output_processor(self, name: str, fn: Callable, description: str = ""):
        return self.patterns.output_processors.register(name, fn, owner=self.plugin_id, description=description)

    def register_combination_method(self, name: str, method, description: str = ""):
        return self.patterns.combination_methods.register(name, method, owner=self.plugin_id, description=description)


class PluginManager:
    def __init__(self, directories: list[Path]):
        self.directories = [Path(d) for d in directories]
        self.results: list[LoadResult] = []

    def discover_and_load(self) -> list[LoadResult]:
        self.results = []
        for directory in self.directories:
            if not directory.exists():
                continue
            for entry in sorted(directory.iterdir()):
                if entry.is_dir() and (entry / MANIFEST_NAME).exists():
                    self.results.append(self._load_one(entry))
        return self.results

    def _load_one(self, folder: Path) -> LoadResult:
        name = folder.name
        try:
            manifest = PluginManifest.from_file(folder / MANIFEST_NAME)
        except (json.JSONDecodeError, ValueError, OSError) as exc:
            return LoadResult(plugin_id=name, name=name, path=folder, ok=False,
                              error=f"Invalid manifest: {exc}")

        if manifest.api_version > PLUGIN_API_VERSION:
            return LoadResult(manifest.id, manifest.name, folder, False,
                              f"Plugin needs API v{manifest.api_version}; app supports up to v{PLUGIN_API_VERSION}.",
                              manifest)
        if parse_version(APP_VERSION) < parse_version(manifest.min_app_version):
            return LoadResult(manifest.id, manifest.name, folder, False,
                              f"Plugin requires STRINGFORGE >= {manifest.min_app_version} "
                              f"(running {APP_VERSION}).", manifest)

        entry_path = folder / ENTRY_NAME
        if not entry_path.exists():
            return LoadResult(manifest.id, manifest.name, folder, False,
                              f"Missing {ENTRY_NAME}", manifest)

        try:
            spec = importlib.util.spec_from_file_location(f"stringforge_plugin_{manifest.id}", entry_path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)  # noqa: S  (plugins are opt-in, locally-installed code)
            register_fn = getattr(module, "register", None)
            if not callable(register_fn):
                return LoadResult(manifest.id, manifest.name, folder, False,
                                  "plugin.py has no register(api) function", manifest)
            register_fn(PluginAPI(manifest.id))
        except RegistryError as exc:
            return LoadResult(manifest.id, manifest.name, folder, False, f"Registration error: {exc}", manifest)
        except Exception as exc:  # noqa: BLE001 - any plugin bug must not crash the app
            return LoadResult(manifest.id, manifest.name, folder, False,
                              f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}", manifest)
        return LoadResult(manifest.id, manifest.name, folder, True, manifest=manifest)

    def unload(self, plugin_id: str) -> int:
        """Remove everything a plugin registered (used before a hot-reload)."""
        from core.registry import GENERATORS, PATTERNS
        n = GENERATORS.unregister_owner(plugin_id)
        n += PATTERNS.unregister_owner(plugin_id)
        return n
