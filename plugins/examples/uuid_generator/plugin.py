"""Example plugin: a complete new generator added with ZERO edits to core/*.

This is the reference implementation for docs/DEVELOPER_GUIDE.md. It shows the two
things most plugins do:
  1. Register a BaseGenerator subclass -> it gets its own navigation page automatically.
  2. Register a new pattern-source type -> `uuid:4` becomes usable inside the
     Custom Pattern Builder's variable definitions, e.g. `ID = uuid:4`.
"""
from __future__ import annotations

import random
import uuid
from typing import Iterator

from core.base_generator import BaseGenerator, GenerationError, Param
from core.pattern_engine import Source


class _UuidSource(Source):
    """Lets templates use a variable like `ID = uuid:4` (version 4 UUIDs)."""

    def __init__(self, version: int = 4):
        self.version = version

    def count(self) -> int:
        return 2 ** 31  # effectively unbounded; only meaningful for random sampling

    def __iter__(self):
        while True:
            yield str(uuid.uuid4())

    def sample(self, rng: random.Random) -> str:
        # rng is not used for real randomness here: UUID4 already uses os.urandom,
        # which is correct for *synthetic* identifiers used in tests/fixtures.
        return str(uuid.uuid4())


def _build_uuid_source(args: str) -> Source:
    version = int(args) if args.strip() else 4
    if version != 4:
        raise GenerationError("Only UUID version 4 is currently supported by this example plugin.")
    return _UuidSource(version)


class UuidGenerator(BaseGenerator):
    id = "example_uuid"
    name = "UUID Generator (Plugin)"
    description = "Random version-4 UUIDs for synthetic test fixtures. Provided by an example plugin."
    order = 900  # plugins sort after built-ins by default

    def get_params(self):
        return [
            Param("count", "How many UUIDs", "int", 20, min=1, max=1_000_000),
            Param("uppercase", "Uppercase output", "bool", False),
        ]

    def validate(self, params):
        errs = []
        if int(params.get("count", 0) or 0) < 1:
            errs.append("Count must be at least 1.")
        return errs

    def estimate(self, params):
        return int(params.get("count", 0) or 0)

    def iterate(self, params, rng=None) -> Iterator[str]:
        errs = self.validate(params)
        if errs:
            raise GenerationError(" ".join(errs))
        upper = bool(params.get("uppercase", False))
        for _ in range(int(params["count"])):
            s = str(uuid.uuid4())
            yield s.upper() if upper else s


def register(api) -> None:
    """Entry point called by the plugin manager."""
    api.register_generator(UuidGenerator)
    api.register_pattern_type(
        "uuid", _build_uuid_source,
        description="uuid[:4]  a random version-4 UUID (random sampling only, no sequential enumeration)")
