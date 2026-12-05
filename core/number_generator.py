"""Number Generator — ranges, step, fixed width, random-unique, prefix/suffix, multi-range."""
from __future__ import annotations

import random
from typing import Iterator

from core.base_generator import BaseGenerator, GenerationError, Param
from core.registry import register_generator


def _parse_ranges(text: str) -> list[tuple[int, int, int]]:
    """'1000-1010, 2000-2100:5' -> [(1000,1010,1),(2000,2100,5)]"""
    out = []
    for chunk in str(text or "").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        bounds, _, step_s = chunk.partition(":")
        start_s, sep, end_s = bounds.partition("-")
        if not sep:
            raise GenerationError(f"Range '{chunk}' must look like START-END[:STEP]")
        try:
            start, end = int(start_s), int(end_s)
            step = int(step_s) if step_s else 1
        except ValueError:
            raise GenerationError(f"Range '{chunk}' has a non-integer value") from None
        if step <= 0:
            raise GenerationError(f"Range '{chunk}': step must be positive")
        out.append((start, end, step))
    return out


@register_generator
class NumberGenerator(BaseGenerator):
    id = "number"
    name = "Number Generator"
    description = "Numeric ranges with step, fixed width, leading zeros, reverse, random-unique."
    order = 20

    def get_params(self):
        return [
            Param("ranges", "Ranges (START-END[:STEP], comma separated)", "str", "1000-1010"),
            Param("width", "Fixed digit width (0 = none)", "int", 0, min=0, max=20),
            Param("reverse", "Reverse ordering", "bool", False),
            Param("mode", "Mode", "choice", "sequential", ("sequential", "random_unique")),
            Param("count", "Random count (random_unique mode)", "int", 100, min=1),
            Param("prefix", "Prefix", "str", ""),
            Param("suffix", "Suffix", "str", ""),
        ]

    def validate(self, params):
        errs = []
        try:
            ranges = _parse_ranges(params.get("ranges", ""))
            if not ranges:
                errs.append("Enter at least one range.")
        except GenerationError as exc:
            errs.append(str(exc))
        if params.get("mode") == "random_unique":
            total = 0
            try:
                for s, e, st in _parse_ranges(params.get("ranges", "")):
                    total += (e - s) // st + 1
            except GenerationError:
                total = 0
            if total and int(params.get("count", 0)) > total:
                errs.append(f"Random-unique count ({params.get('count')}) exceeds available values ({total}).")
        return errs

    def estimate(self, params):
        if params.get("mode") == "random_unique":
            return int(params.get("count", 0) or 0)
        try:
            total = 0
            for s, e, st in _parse_ranges(params.get("ranges", "")):
                total += (e - s) // st + 1
            return total
        except GenerationError:
            return None

    def _format(self, v: int, width: int, prefix: str, suffix: str) -> str:
        s = str(v).zfill(width) if width else str(v)
        return f"{prefix}{s}{suffix}"

    def iterate(self, params, rng=None) -> Iterator[str]:
        errs = self.validate(params)
        if errs:
            raise GenerationError(" ".join(errs))
        ranges = _parse_ranges(params.get("ranges", ""))
        width = int(params.get("width", 0) or 0)
        prefix, suffix = params.get("prefix", "") or "", params.get("suffix", "") or ""
        reverse = bool(params.get("reverse", False))

        if params.get("mode") == "random_unique":
            rng = rng or random.Random()
            pool = []
            for s, e, st in ranges:
                pool.extend(range(s, e + 1, st))
            count = min(int(params.get("count", 0) or 0), len(pool))
            for v in rng.sample(pool, count):
                yield self._format(v, width, prefix, suffix)
            return

        for s, e, st in ranges:
            seq = range(s, e + 1, st)
            seq = reversed(seq) if reverse else seq
            for v in seq:
                yield self._format(v, width, prefix, suffix)
