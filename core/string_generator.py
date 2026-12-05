"""Name & Text Generator — case styles, separators, prefixes/suffixes, repeats."""
from __future__ import annotations

import itertools
from typing import Iterator

from core.base_generator import BaseGenerator, GenerationError, Param
from core.pattern_engine import _alt
from core.registry import register_generator

CASE_STYLES = ["as_is", "upper", "lower", "title", "alt", "alt_lower", "swapcase"]
SEPARATORS = ["", "_", "-", ".", "@", " "]


def apply_case(word: str, style: str) -> str:
    if style == "upper":
        return word.upper()
    if style == "lower":
        return word.lower()
    if style == "title":
        return word.title()
    if style == "alt":
        return _alt(word, True)
    if style == "alt_lower":
        return _alt(word, False)
    if style == "swapcase":
        return word.swapcase()
    return word


@register_generator
class NameTextGenerator(BaseGenerator):
    id = "name_text"
    name = "Name & Text Generator"
    description = "Custom words/phrases with case styles, separators, prefixes/suffixes and repeats."
    order = 10

    def get_params(self):
        return [
            Param("words", "Words / phrases (one per line)", "text", ""),
            Param("case_styles", "Case styles", "multichoice", ["as_is", "upper", "lower"], tuple(CASE_STYLES)),
            Param("separators", "Separators to combine with extras", "multichoice", ["_"], tuple(SEPARATORS)),
            Param("extras", "Extra tokens (one per line, e.g. years/numbers)", "text", ""),
            Param("prefixes", "Prefixes (comma separated)", "str", ""),
            Param("suffixes", "Suffixes (comma separated)", "str", ""),
            Param("repeat_chars", "Repeat each word N times", "int", 1, min=1, max=20),
            Param("combine_with_extras", "Combine words with extras", "bool", True),
            Param("unique_only", "De-duplicate output", "bool", True),
        ]

    @staticmethod
    def _lines(text: str) -> list[str]:
        return [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]

    @staticmethod
    def _csv(text: str) -> list[str]:
        return [p.strip() for p in str(text or "").split(",") if p.strip()]

    def validate(self, params):
        errs = []
        if not self._lines(params.get("words", "")):
            errs.append("Enter at least one word or phrase.")
        if not params.get("case_styles"):
            errs.append("Select at least one case style.")
        rc = params.get("repeat_chars", 1)
        if not isinstance(rc, int) or rc < 1:
            errs.append("Repeat count must be a positive integer.")
        return errs

    def _variants(self, params) -> Iterator[str]:
        words = self._lines(params.get("words", ""))
        styles = params.get("case_styles") or ["as_is"]
        reps = int(params.get("repeat_chars", 1) or 1)
        prefixes = self._csv(params.get("prefixes", "")) or [""]
        suffixes = self._csv(params.get("suffixes", "")) or [""]
        seps = params.get("separators") or [""]
        extras = self._lines(params.get("extras", ""))
        combine = bool(params.get("combine_with_extras", True)) and extras

        for word, style in itertools.product(words, styles):
            base = apply_case(word, style) * reps
            for pre, suf in itertools.product(prefixes, suffixes):
                core = f"{pre}{base}{suf}"
                yield core
                if combine:
                    for extra, sep in itertools.product(extras, seps):
                        yield f"{core}{sep}{extra}"
                        yield f"{extra}{sep}{core}"

    def estimate(self, params):
        try:
            words = self._lines(params.get("words", ""))
            styles = params.get("case_styles") or ["as_is"]
            prefixes = self._csv(params.get("prefixes", "")) or [""]
            suffixes = self._csv(params.get("suffixes", "")) or [""]
            seps = params.get("separators") or [""]
            extras = self._lines(params.get("extras", ""))
            n = len(words) * len(styles) * len(prefixes) * len(suffixes)
            if params.get("combine_with_extras", True) and extras:
                n += n * len(extras) * len(seps) * 2
            return n
        except Exception:
            return None

    def iterate(self, params, rng=None):
        errs = self.validate(params)
        if errs:
            raise GenerationError(" ".join(errs))
        seen = set()
        unique = bool(params.get("unique_only", True))
        for s in self._variants(params):
            if unique:
                if s in seen:
                    continue
                seen.add(s)
            yield s
