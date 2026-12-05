"""Central registries (Open-Closed Principle).

Everything that can be extended lives here: generators, pattern types, placeholders,
formatting rules, character transformations, combination methods, validation rules,
output processors and output formats.  Built-ins and plugins register the same way;
the engine only ever looks things up by name.
"""
from __future__ import annotations

import importlib
import pkgutil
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


def discover_builtin_generators() -> list[str]:
    """Import every `core/*_generator.py` / `core/*_engine.py` module.  Importing is
    enough: each module registers itself.  Dropping a new file in core/ adds a generator."""
    import core
    loaded = []
    for mod in pkgutil.iter_modules(core.__path__):
        if mod.name.endswith(("_generator", "_engine")):
            importlib.import_module(f"core.{mod.name}")
            loaded.append(mod.name)
    return loaded
