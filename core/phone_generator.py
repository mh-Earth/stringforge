"""Phone Number Format Generator.

Produces SYNTHETIC test-data strings from a placeholder template — it does not look up,
enumerate, or target real subscribers.  'X' in a template is a free digit placeholder that
gets replaced by generated digits (sequential or random); everything else in the template
(country code, separators, literal digits) is kept as-is.  There is a per-run output cap
to keep this a format/template tool rather than a bulk real-number enumerator.

The cap is adjustable (Settings -> "Max phone format generate count"), so QA teams that
need larger synthetic batches can raise it — but it can never be raised past
ABSOLUTE_MAX_OUTPUT, which keeps the "format sampler, not a subscriber enumerator" design
intent intact regardless of configuration.
"""
from __future__ import annotations

import random
from typing import Iterator

from core.app_settings import PHONE_ABSOLUTE_MAX_OUTPUT, PHONE_DEFAULT_MAX_OUTPUT
from core.base_generator import BaseGenerator, GenerationError, Param
from core.registry import register_generator

DEFAULT_MAX_OUTPUT = PHONE_DEFAULT_MAX_OUTPUT   # the cap a fresh install starts with
ABSOLUTE_MAX_OUTPUT = PHONE_ABSOLUTE_MAX_OUTPUT  # hard ceiling the setting can never exceed

MAX_OUTPUT = DEFAULT_MAX_OUTPUT  # kept as a module-level alias for backward compatibility

COUNTRY_PRESETS = {
    "Custom": "",
    "US (+1)": "+1-XXX-XXX-XXXX",
    "UK (+44)": "+44-XXXX-XXXXXX",
    "Bangladesh (+880)": "+880-1X-XXXX-XXXX",
    "India (+91)": "+91-XXXXX-XXXXX",
    "Generic international": "+XX-XXX-XXX-XXXX",
}


@register_generator
class PhoneFormatGenerator(BaseGenerator):
    id = "phone"
    name = "Phone Number Format Generator"
    description = "Synthetic placeholder-based phone test data for QA — not real subscriber numbers."
    order = 40

    def __init__(self):
        self.max_output = DEFAULT_MAX_OUTPUT

    def set_max_output(self, value: int) -> int:
        """Clamp to [1, ABSOLUTE_MAX_OUTPUT] and apply. Returns the value actually set,
        so a caller (e.g. the Settings page) can reflect back what was really used."""
        value = max(1, min(int(value), ABSOLUTE_MAX_OUTPUT))
        self.max_output = value
        return value

    def get_params(self):
        return [
            Param("preset", "Country preset", "choice", "Custom", tuple(COUNTRY_PRESETS)),
            Param("template", "Template ('X' = free digit)", "str", "+1-XXX-XXX-XXXX"),
            Param("mode", "Digit fill", "choice", "sequential", ("sequential", "random")),
            Param("start", "Sequential start value (for the X digits, as a number)", "int", 0, min=0),
            Param("count", "How many to generate", "int", 20, min=1, max=self.max_output,
                  help=f"Capped at {self.max_output:,} per run (Settings -> Max phone format generate count)."),
        ]

    def normalize(self, params):
        out = super().normalize(params)
        if out.get("preset") and out["preset"] != "Custom" and not (params or {}).get("template"):
            out["template"] = COUNTRY_PRESETS[out["preset"]]
        return out

    def validate(self, params):
        errs = []
        template = params.get("template", "")
        slots = template.count("X")
        if slots == 0:
            errs.append("Template must contain at least one 'X' placeholder digit.")
        if slots > 15:
            errs.append("Template has too many free digits (max 15) to keep output as format samples.")
        count = int(params.get("count", 0) or 0)
        if count < 1:
            errs.append("Count must be at least 1.")
        if count > self.max_output:
            errs.append(f"Count exceeds the configured cap of {self.max_output:,} synthetic samples per run "
                        f"(adjustable in Settings, up to {ABSOLUTE_MAX_OUTPUT:,}).")
        if slots and params.get("mode") == "sequential":
            start = int(params.get("start", 0) or 0)
            if start < 0 or start >= 10 ** slots:
                errs.append(f"Start value does not fit in {slots} digit(s).")
        return errs

    def estimate(self, params):
        return min(int(params.get("count", 0) or 0), self.max_output)

    def _fill(self, template: str, digits: str) -> str:
        it = iter(digits)
        return "".join(next(it) if ch == "X" else ch for ch in template)

    def iterate(self, params, rng=None) -> Iterator[str]:
        errs = self.validate(params)
        if errs:
            raise GenerationError(" ".join(errs))
        template = params["template"]
        slots = template.count("X")
        count = min(int(params.get("count", 0) or 0), self.max_output)
        if params.get("mode") == "random":
            rng = rng or random.Random()
            for _ in range(count):
                digits = "".join(str(rng.randint(0, 9)) for _ in range(slots))
                yield self._fill(template, digits)
        else:
            start = int(params.get("start", 0) or 0)
            limit = 10 ** slots
            for v in range(start, min(start + count, limit)):
                yield self._fill(template, str(v).zfill(slots))
