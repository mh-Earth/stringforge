"""Alphanumeric Generator — custom charsets, length ranges, exclusions, required categories."""
from __future__ import annotations

import itertools
import random
import string
from typing import Iterator

from core.base_generator import BaseGenerator, GenerationError, Param
from core.registry import register_generator

CATEGORIES = {
    "upper": string.ascii_uppercase,
    "lower": string.ascii_lowercase,
    "digits": string.digits,
    "symbols": "!@#$%^&*()-_=+[]{};:,.<>/?",
    "hex": "0123456789ABCDEF",
}

MAX_SEQUENTIAL_SPACE = 5_000_000  # guard against accidental astronomical enumerations


@register_generator
class AlphanumericGenerator(BaseGenerator):
    id = "alphanumeric"
    name = "Alphanumeric Generator"
    description = "Character-set driven strings: custom sets, length ranges, exclusions, required categories."
    order = 50

    def get_params(self):
        return [
            Param("categories", "Character categories", "multichoice", ["upper", "lower", "digits"], tuple(CATEGORIES)),
            Param("custom_chars", "Extra custom characters", "str", ""),
            Param("excluded_chars", "Excluded characters", "str", ""),
            Param("min_length", "Minimum length", "int", 4, min=1, max=64),
            Param("max_length", "Maximum length", "int", 4, min=1, max=64),
            Param("mode", "Mode", "choice", "random", ("random", "sequential")),
            Param("count", "Count (random mode)", "int", 50, min=1),
            Param("unique_only", "Unique output", "bool", True),
            Param("require_upper", "Require an uppercase letter", "bool", False),
            Param("require_lower", "Require a lowercase letter", "bool", False),
            Param("require_digit", "Require a digit", "bool", False),
            Param("require_symbol", "Require a symbol", "bool", False),
        ]

    def _charset(self, params) -> str:
        chars = "".join(CATEGORIES[c] for c in (params.get("categories") or []) if c in CATEGORIES)
        chars += params.get("custom_chars", "") or ""
        excl = set(params.get("excluded_chars", "") or "")
        chars = "".join(dict.fromkeys(c for c in chars if c not in excl))
        return chars

    def validate(self, params):
        errs = []
        if not self._charset(params):
            errs.append("The character set is empty — pick a category or add custom characters.")
        mn, mx = params.get("min_length", 0), params.get("max_length", 0)
        if not (isinstance(mn, int) and isinstance(mx, int)) or mn < 1 or mx < mn:
            errs.append("Length range is invalid (min >= 1 and max >= min).")
        if params.get("mode") == "sequential":
            charset = self._charset(params)
            if charset and mx:
                space = sum(len(charset) ** k for k in range(mn, mx + 1))
                if space > MAX_SEQUENTIAL_SPACE:
                    errs.append(f"Sequential mode would produce {space:,} strings (limit {MAX_SEQUENTIAL_SPACE:,}); "
                                f"narrow the charset/length or use random mode.")
        return errs

    def _meets_requirements(self, s: str, params) -> bool:
        if params.get("require_upper") and not any(c.isupper() for c in s):
            return False
        if params.get("require_lower") and not any(c.islower() for c in s):
            return False
        if params.get("require_digit") and not any(c.isdigit() for c in s):
            return False
        if params.get("require_symbol") and not any(c in CATEGORIES["symbols"] for c in s):
            return False
        return True

    def estimate(self, params):
        charset = self._charset(params)
        if not charset:
            return None
        mn, mx = params.get("min_length", 0), params.get("max_length", 0)
        if params.get("mode") == "sequential":
            return sum(len(charset) ** k for k in range(mn, mx + 1))
        return int(params.get("count", 0) or 0)

    def iterate(self, params, rng=None) -> Iterator[str]:
        errs = self.validate(params)
        if errs:
            raise GenerationError(" ".join(errs))
        charset = self._charset(params)
        mn, mx = int(params["min_length"]), int(params["max_length"])
        seen = set()
        unique = bool(params.get("unique_only", True))

        if params.get("mode") == "sequential":
            for k in range(mn, mx + 1):
                for tup in itertools.product(charset, repeat=k):
                    s = "".join(tup)
                    if not self._meets_requirements(s, params):
                        continue
                    if unique:
                        if s in seen:
                            continue
                        seen.add(s)
                    yield s
        else:
            rng = rng or random.Random()
            count = int(params.get("count", 0) or 0)
            produced = 0
            attempts = 0
            max_attempts = count * 200 + 1000
            while produced < count and attempts < max_attempts:
                attempts += 1
                k = rng.randint(mn, mx)
                s = "".join(rng.choices(charset, k=k))
                if not self._meets_requirements(s, params):
                    continue
                if unique:
                    if s in seen:
                        continue
                    seen.add(s)
                produced += 1
                yield s
