"""Central registries (Open-Closed Principle).

Everything that can be extended lives here: generators, pattern types, placeholders,
formatting rules, character transformations, combination methods, validation rules,
output processors and output formats.  Built-ins and plugins register the same way;
the engine only ever looks things up by name.
"""
from __future__ import annotations

import sys
from typing import Any, Callable, Iterator


class RegistryError(Exception):
    pass


class Registry:
    def __init__(self, kind: str, normalize: Callable[[str], str] = str.lower):
        self.kind = kind
        self._norm = normalize
        self._items: dict[str, Any] = {}
        self._meta: dict[str, dict] = {}
        self._owners: dict[str, str | None] = {}

    def register(self, name: str, obj: Any, *, owner: str | None = None,
                 replace: bool = False, **meta) -> Any:
        if not isinstance(name, str) or not name.strip():
            raise RegistryError(f"{self.kind}: name must be a non-empty string")
        key = self._norm(name.strip())
        if key in self._items and not replace:
            raise RegistryError(f"{self.kind} '{key}' is already registered")
        self._items[key] = obj
        self._meta[key] = meta
        self._owners[key] = owner
        return obj

    def decorator(self, name: str, **meta):
        def wrap(obj):
            self.register(name, obj, **meta)
            return obj
        return wrap

    def get(self, name: str, default=None):
        return self._items.get(self._norm(name), default)

    def require(self, name: str):
        key = self._norm(name)
        if key not in self._items:
            raise RegistryError(f"Unknown {self.kind} '{name}'. Available: {', '.join(self.names()) or '(none)'}")
        return self._items[key]

    def meta(self, name: str) -> dict:
        return self._meta.get(self._norm(name), {})

    def owner(self, name: str) -> str | None:
        return self._owners.get(self._norm(name))

    def description(self, name: str) -> str:
        return str(self.meta(name).get("description", ""))

    def names(self) -> list[str]:
        return sorted(self._items)

    def items(self) -> list[tuple[str, Any]]:
        return [(k, self._items[k]) for k in self.names()]

    def unregister(self, name: str) -> bool:
        key = self._norm(name)
        if key in self._items:
            del self._items[key], self._meta[key], self._owners[key]
            return True
        return False

    def unregister_owner(self, owner: str) -> int:
        doomed = [k for k, o in self._owners.items() if o == owner]
        for k in doomed:
            self.unregister(k)
        return len(doomed)

    def __contains__(self, name: str) -> bool:
        return self._norm(name) in self._items

    def __iter__(self) -> Iterator[str]:
        return iter(self.names())

    def __len__(self) -> int:
        return len(self._items)


class PatternRegistry:
    """Bundle of all pattern-related registries."""

    def __init__(self):
        self.source_types = Registry("pattern type")                 # name -> build(args:str) -> Source
        self.placeholders = Registry("placeholder", str.upper)       # NAME -> factory(cfg:dict) -> Source
        self.transforms = Registry("character transformation")      # name -> fn(value, arg) -> str
        self.formatters = Registry("formatting rule")                # name -> fn(value, arg) -> str
        self.combination_methods = Registry("combination method")    # name -> CombinationMethod
        self.validators = Registry("validation rule")                # name -> fn(value, arg) -> bool
        self.output_processors = Registry("output processor")        # name -> fn(iterator, arg) -> iterator
        self.output_formats = Registry("output format")              # key -> ExportFormat

    def all_registries(self) -> list[Registry]:
        return [self.source_types, self.placeholders, self.transforms, self.formatters,
                self.combination_methods, self.validators, self.output_processors,
                self.output_formats]

    def unregister_owner(self, owner: str) -> int:
        return sum(r.unregister_owner(owner) for r in self.all_registries())

    def resolve_filter(self, name: str):
        """Look a `{VAR|name}` filter up in transforms first, then formatting rules."""
        fn = self.transforms.get(name)
        return fn if fn is not None else self.formatters.get(name)

    def filter_names(self) -> list[str]:
        return sorted(set(self.transforms.names()) | set(self.formatters.names()))


class GeneratorRegistry(Registry):
    REQUIRED = ("id", "name", "iterate", "get_params", "normalize", "validate", "estimate")

    def __init__(self):
        super().__init__("generator")

    def register(self, obj, *, owner: str | None = None, replace: bool = False, **meta):  # type: ignore[override]
        inst = obj() if isinstance(obj, type) else obj
        for attr in self.REQUIRED:
            if not hasattr(inst, attr):
                raise RegistryError(f"Generator {inst!r} is missing required member '{attr}'")
        gid = getattr(inst, "id", "")
        if not isinstance(gid, str) or not gid:
            raise RegistryError("Generator must define a non-empty string 'id'")
        super().register(gid, inst, owner=owner, replace=replace, **meta)
        return obj

    def all(self) -> list:
        return sorted(self._items.values(), key=lambda g: (getattr(g, "order", 100), g.name.lower()))


PATTERNS = PatternRegistry()
GENERATORS = GeneratorRegistry()


def register_generator(cls):
    """Class decorator: `@register_generator` makes a generator discoverable."""
    GENERATORS.register(cls)
    return cls


#: Every built-in generator module, imported explicitly by name (see the note on
#: discover_builtin_generators below for why this isn't a filesystem scan).
#: Adding a new built-in generator means adding its module name here.
_BUILTIN_GENERATOR_MODULES = (
    "string_generator",
    "number_generator",
    "date_generator",
    "phone_generator",
    "alphanumeric_generator",
    "password_generator",
    "combination_engine",
)


def discover_builtin_generators() -> list[str]:
    """Import every built-in generator module. Importing is enough: each module
    registers itself via @register_generator / PATTERNS.* at import time.

    The imports directly below are deliberately written as literal `import
    core.module_name` statements, each one spelled out — NOT a loop calling
    importlib.import_module(f"core.{name}") over _BUILTIN_GENERATOR_MODULES, and NOT
    a `pkgutil.iter_modules(core.__path__)` filesystem scan. Both of those earlier
    approaches work fine when running from source, but each breaks differently once
    PyInstaller (or a similar freezer) packages the app:

    - The filesystem scan silently finds zero modules, because core/*.py ends up
      compiled into a single zipped archive rather than kept as separate files on
      disk that a directory listing can enumerate. Symptom: most generator tabs
      missing from the sidebar, no error.
    - A loop importing a *dynamically built* module name string is invisible to
      PyInstaller's static analysis: it bundles a module into the frozen build only
      when it can see an actual `import X` / `from X import Y` statement in the
      source, by parsing syntax — it does not execute the loop to discover which
      module names importlib.import_module() would be called with at runtime, even
      when those names come from a literal tuple in the same file. Symptom:
      "ModuleNotFoundError: No module named 'core.string_generator'" at runtime in
      the packaged .exe, despite working perfectly with `python main.py`.

    A literal import statement has neither problem: it needs no filesystem scan, and
    PyInstaller's analyzer sees it like any other import and bundles the module.
    `_BUILTIN_GENERATOR_MODULES` is kept as the authoritative list for the return
    value and for tests; the assertion at the end catches the one way these two can
    drift apart — a name added to that tuple without a matching import line below."""
    import core.string_generator
    import core.number_generator
    import core.date_generator
    import core.phone_generator
    import core.alphanumeric_generator
    import core.password_generator
    import core.combination_engine

    loaded = list(_BUILTIN_GENERATOR_MODULES)
    missing = [name for name in loaded if f"core.{name}" not in sys.modules]
    assert not missing, (
        f"_BUILTIN_GENERATOR_MODULES lists {missing}, but discover_builtin_generators() "
        f"has no literal 'import core.{missing[0] if missing else ''}' statement for it — "
        f"add one, or PyInstaller will silently leave it out of a packaged build.")
    return loaded