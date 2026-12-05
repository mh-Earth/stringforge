"""Combination Generator — cartesian product / zip / cycle over named input lists,
through separators, with ordering, duplicate removal and output limits."""
from __future__ import annotations

from typing import Iterator

from core.base_generator import GenerationError
from core.registry import PATTERNS
import core.pattern_engine  # noqa: F401  (registers combination methods / filters)


def parse_lists(text: str) -> list[str]:
    """'Alex, John, David' -> ['Alex','John','David']"""
    return [s.strip() for s in str(text or "").split(",") if s.strip()]


class CombinationSpec:
    def __init__(self, lists: dict[str, list[str]], separators: list[str] | None = None,
                 method: str = "product", order: list[str] | None = None,
                 unique_only: bool = True, limit: int | None = None):
        if not lists or any(len(v) == 0 for v in lists.values()):
            raise GenerationError("Every input list must have at least one item.")
        self.names = order or list(lists.keys())
        missing = [n for n in self.names if n not in lists]
        if missing:
            raise GenerationError(f"Unknown list name(s) in order: {', '.join(missing)}")
        self.lists = lists
        self.separators = separators or [""]
        self.method = method
        self.unique_only = unique_only
        self.limit = limit

    def method_obj(self):
        m = PATTERNS.combination_methods.get(self.method)
        if m is None:
            raise GenerationError(f"Unknown combination method '{self.method}'. "
                                  f"Available: {', '.join(PATTERNS.combination_methods.names())}")
        return m

    def estimate(self) -> int:
        m = self.method_obj()
        sizes = [len(self.lists[n]) for n in self.names]
        base = m.count(sizes)
        return base * max(1, len(self.separators))

    def iterate(self) -> Iterator[str]:
        m = self.method_obj()
        value_lists = [self.lists[n] for n in self.names]
        seen = set()
        produced = 0
        for combo in m.iterate(value_lists):
            for sep in self.separators:
                s = sep.join(combo)
                if self.unique_only:
                    if s in seen:
                        continue
                    seen.add(s)
                yield s
                produced += 1
                if self.limit and produced >= self.limit:
                    return
