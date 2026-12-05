"""Custom Pattern Builder support: wraps pattern_engine for the UI (compile, preview,
validate, save/load as JSON, import/export). No eval() anywhere — see pattern_engine.py
for the hand-written tokenizer/parser.
"""
from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from core.pattern_engine import (CompiledTemplate, Source, TemplateError, check_sources,
                                  compile_template, count_combinations, iter_product,
                                  iter_random, parse_source_spec)
from core.registry import PATTERNS
from core.version import PATTERN_SCHEMA_VERSION

PLACEHOLDER_HELP = {
    "TEXT": "Any text value you define, e.g. TEXT = list:Alex|John",
    "NUMBER": "A numeric range, e.g. NUMBER = range:1:100",
    "YEAR": "A year range, e.g. YEAR = range:2000:2026",
    "MONTH": "01-12, e.g. MONTH = range:1:12:1:2",
    "DAY": "01-31, e.g. DAY = range:1:31:1:2",
    "LETTERS": "e.g. LETTERS = chars:@lower:3:3",
    "DIGITS": "e.g. DIGITS = chars:@digits:4:4",
    "SYMBOLS": "e.g. SYMBOLS = chars:@symbols:1:2",
}


@dataclass
class CustomPatternDef:
    """A user-defined, savable pattern: a template string plus its variable definitions."""
    name: str
    template: str
    variables: dict[str, str] = field(default_factory=dict)  # NAME -> spec string e.g. "range:1:10"
    category: str = "Custom"
    description: str = ""
    schema_version: int = PATTERN_SCHEMA_VERSION
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, sort_keys=False)

    @classmethod
    def from_json(cls, text: str) -> "CustomPatternDef":
        data = json.loads(text)
        allowed = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in allowed})

    def compile(self) -> tuple[CompiledTemplate | None, dict[str, Source], list[str]]:
        """Returns (compiled_template_or_None, sources, errors)."""
        errors: list[str] = []
        sources: dict[str, Source] = {}
        for name, spec in (self.variables or {}).items():
            try:
                sources[name.upper()] = parse_source_spec(spec)
            except TemplateError as exc:
                errors.append(f"Variable {name}: {exc}")
        try:
            tmpl = compile_template(self.template)
        except TemplateError as exc:
            errors.append(f"Template: {exc}")
            return None, sources, errors
        try:
            check_sources(tmpl, sources)
        except TemplateError as exc:
            errors.append(str(exc))
        return tmpl, sources, errors

    def preview(self, limit: int = 20) -> list[str]:
        tmpl, sources, errors = self.compile()
        if errors or tmpl is None:
            raise TemplateError("; ".join(errors))
        out = []
        for i, s in enumerate(iter_product(tmpl, sources)):
            if i >= limit:
                break
            out.append(s)
        return out

    def estimate(self) -> int | None:
        tmpl, sources, errors = self.compile()
        if errors or tmpl is None:
            return None
        return count_combinations(tmpl, sources)

    def iterate(self, mode: str = "sequential", count: int = 100, rng: random.Random | None = None):
        tmpl, sources, errors = self.compile()
        if errors or tmpl is None:
            raise TemplateError("; ".join(errors))
        if mode == "random":
            return iter_random(tmpl, sources, count, rng or random.Random())
        return iter_product(tmpl, sources)


def save_pattern(folder: Path, pattern: CustomPatternDef) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in pattern.name if c.isalnum() or c in " _-").strip() or "pattern"
    path = folder / f"{safe}.json"
    pattern.updated_at = time.time()
    path.write_text(pattern.to_json(), encoding="utf-8")
    return path


def load_patterns(folder: Path) -> list[CustomPatternDef]:
    if not folder.exists():
        return []
    out = []
    for p in sorted(folder.glob("*.json")):
        try:
            out.append(CustomPatternDef.from_json(p.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, TypeError, ValueError):
            continue  # a broken/foreign file is skipped, never crashes the app
    return out


def export_pack(folder: Path, patterns: list[CustomPatternDef], out_path: Path) -> Path:
    """Export several patterns as one versioned 'pattern pack' JSON file."""
    pack = {
        "pack_schema_version": PATTERN_SCHEMA_VERSION,
        "patterns": [asdict(p) for p in patterns],
    }
    out_path.write_text(json.dumps(pack, indent=2), encoding="utf-8")
    return out_path


def import_pack(pack_path: Path, dest_folder: Path) -> list[CustomPatternDef]:
    data = json.loads(Path(pack_path).read_text(encoding="utf-8"))
    version = data.get("pack_schema_version", 1)
    if version > PATTERN_SCHEMA_VERSION:
        raise TemplateError(
            f"This pattern pack needs app schema v{version}; this app supports up to v{PATTERN_SCHEMA_VERSION}. Please update STRINGFORGE.")
    out = []
    for raw in data.get("patterns", []):
        allowed = {f for f in CustomPatternDef.__dataclass_fields__}
        pat = CustomPatternDef(**{k: v for k, v in raw.items() if k in allowed})
        save_pattern(dest_folder, pat)
        out.append(pat)
    return out
