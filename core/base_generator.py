"""Common contract every generator (built-in or plugin) must satisfy.

A generator is UI-independent: it takes a plain dict of parameters (whatever the page's
widgets collected) and produces/validates/estimates strings.  `GeneratorRegistry`
(core/registry.py) checks at registration time that these five members exist.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterator


@dataclass
class Param:
    """Describes one configurable parameter, so a generic settings form or the
    history/replay system can work without hard-coding each generator's fields."""
    key: str
    label: str
    type: str = "str"          # str | int | bool | choice | text
    default: Any = ""
    choices: tuple = ()
    min: int | None = None
    max: int | None = None
    help: str = ""


class GenerationError(ValueError):
    """Raised for bad/incomplete parameters; the UI shows this message directly."""


class BaseGenerator:
    id: str = ""
    name: str = ""
    description: str = ""
    order: int = 100

    def get_params(self) -> list[Param]:
        return []

    def normalize(self, params: dict) -> dict:
        """Fill defaults / coerce types. Must not raise; validate() reports problems."""
        out = dict(params or {})
        for p in self.get_params():
            out.setdefault(p.key, p.default)
        return out

    def validate(self, params: dict) -> list[str]:
        """Return a list of human-readable problems (empty = OK)."""
        return []

    def estimate(self, params: dict) -> int | None:
        """Return the output count if cheaply knowable, else None."""
        return None

    def iterate(self, params: dict, rng=None) -> Iterator[str]:
        raise NotImplementedError

    def preview(self, params: dict, limit: int = 20) -> list[str]:
        out = []
        for i, s in enumerate(self.iterate(self.normalize(params))):
            if i >= limit:
                break
            out.append(s)
        return out
