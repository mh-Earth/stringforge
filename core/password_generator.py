"""Password Test Data Generator.

Generates SYNTHETIC password-shaped strings for testing password-policy UIs/validators, and
reports on samples you paste in (complexity, duplicate detection, character-distribution,
entropy estimate, policy compliance). This module creates fresh, random synthetic strings —
it does not accept, store, or process any collection of real/leaked passwords, and has no
guessing, cracking, or credential-stuffing capability.
"""
from __future__ import annotations

import math
import random
import string
from collections import Counter
from dataclasses import dataclass
from typing import Iterator

from core.base_generator import BaseGenerator, GenerationError, Param
from core.registry import register_generator

SYMBOLS = "!@#$%^&*()-_=+[]{};:,.<>/?"

WORDLIST = [  # small built-in synthetic word list for passphrase samples (no external data)
    "amber", "anchor", "basin", "blossom", "canyon", "cedar", "comet", "crimson", "delta",
    "ember", "falcon", "garden", "harbor", "indigo", "jasper", "kettle", "lagoon", "maple",
    "nebula", "orbit", "pebble", "quartz", "ridge", "summit", "timber", "umbra", "velvet",
    "willow", "zephyr", "meadow",
]


@dataclass
class PasswordRules:
    length: int = 12
    require_upper: bool = True
    require_lower: bool = True
    require_digit: bool = True
    require_symbol: bool = True


def build_charset(rules: PasswordRules) -> str:
    cs = ""
    if rules.require_upper:
        cs += string.ascii_uppercase
    if rules.require_lower:
        cs += string.ascii_lowercase
    if rules.require_digit:
        cs += string.digits
    if rules.require_symbol:
        cs += SYMBOLS
    return cs or string.ascii_letters


def generate_one(rules: PasswordRules, rng: random.Random) -> str:
    """Guarantee each required category appears, fill the rest randomly, then shuffle."""
    required = []
    if rules.require_upper:
        required.append(rng.choice(string.ascii_uppercase))
    if rules.require_lower:
        required.append(rng.choice(string.ascii_lowercase))
    if rules.require_digit:
        required.append(rng.choice(string.digits))
    if rules.require_symbol:
        required.append(rng.choice(SYMBOLS))
    charset = build_charset(rules)
    length = max(rules.length, len(required))
    rest = [rng.choice(charset) for _ in range(length - len(required))]
    chars = required + rest
    rng.shuffle(chars)
    return "".join(chars)


def generate_passphrase(num_words: int, separator: str, rng: random.Random,
                        capitalize: bool = True, add_number: bool = True) -> str:
    words = [rng.choice(WORDLIST) for _ in range(num_words)]
    if capitalize:
        words = [w.capitalize() for w in words]
    out = separator.join(words)
    if add_number:
        out += str(rng.randint(0, 99))
    return out


def shannon_entropy_bits(password: str) -> float:
    """Pool-based estimate: log2(pool_size) * length — a standard rough entropy metric."""
    pool = 0
    if any(c.islower() for c in password):
        pool += 26
    if any(c.isupper() for c in password):
        pool += 26
    if any(c.isdigit() for c in password):
        pool += 10
    if any(c in SYMBOLS for c in password):
        pool += len(SYMBOLS)
    if any(c.isspace() for c in password):
        pool += 1
    if pool == 0:
        return 0.0
    return len(password) * math.log2(pool)


def character_distribution(passwords: list[str]) -> Counter:
    c = Counter()
    for pw in passwords:
        c.update(pw)
    return c


def find_duplicates(passwords: list[str]) -> dict[str, int]:
    counts = Counter(passwords)
    return {pw: n for pw, n in counts.items() if n > 1}


def policy_compliance(password: str, rules: PasswordRules) -> list[str]:
    """Return a list of unmet requirements (empty = compliant)."""
    problems = []
    if len(password) < rules.length:
        problems.append(f"shorter than required length {rules.length}")
    if rules.require_upper and not any(c.isupper() for c in password):
        problems.append("missing uppercase letter")
    if rules.require_lower and not any(c.islower() for c in password):
        problems.append("missing lowercase letter")
    if rules.require_digit and not any(c.isdigit() for c in password):
        problems.append("missing digit")
    if rules.require_symbol and not any(c in SYMBOLS for c in password):
        problems.append("missing symbol")
    return problems


@register_generator
class PasswordTestDataGenerator(BaseGenerator):
    id = "password_test"
    name = "Password Test Data Generator"
    description = "Synthetic password/passphrase samples for policy and UI testing, with entropy & compliance analysis."
    order = 60

    def get_params(self):
        return [
            Param("kind", "Sample kind", "choice", "random", ("random", "passphrase")),
            Param("length", "Password length (random kind)", "int", 12, min=4, max=128),
            Param("num_words", "Words per passphrase (passphrase kind)", "int", 4, min=2, max=10),
            Param("separator", "Passphrase separator", "str", "-"),
            Param("require_upper", "Require uppercase", "bool", True),
            Param("require_lower", "Require lowercase", "bool", True),
            Param("require_digit", "Require digit", "bool", True),
            Param("require_symbol", "Require symbol", "bool", True),
            Param("count", "How many samples", "int", 20, min=1, max=100_000),
            Param("unique_only", "Unique output", "bool", True),
        ]

    def _rules(self, params) -> PasswordRules:
        return PasswordRules(
            length=int(params.get("length", 12) or 12),
            require_upper=bool(params.get("require_upper", True)),
            require_lower=bool(params.get("require_lower", True)),
            require_digit=bool(params.get("require_digit", True)),
            require_symbol=bool(params.get("require_symbol", True)),
        )

    def validate(self, params):
        errs = []
        rules = self._rules(params)
        if not any([rules.require_upper, rules.require_lower, rules.require_digit, rules.require_symbol]):
            errs.append("Select at least one required character category.")
        if params.get("kind") == "passphrase" and int(params.get("num_words", 0) or 0) < 2:
            errs.append("Passphrases need at least 2 words.")
        if int(params.get("count", 0) or 0) < 1:
            errs.append("Count must be at least 1.")
        return errs

    def estimate(self, params):
        return int(params.get("count", 0) or 0)

    def iterate(self, params, rng=None) -> Iterator[str]:
        errs = self.validate(params)
        if errs:
            raise GenerationError(" ".join(errs))
        rng = rng or random.Random()
        count = int(params.get("count", 0) or 0)
        unique = bool(params.get("unique_only", True))
        seen = set()
        produced = 0
        attempts = 0
        max_attempts = count * 50 + 500
        rules = self._rules(params)
        while produced < count and attempts < max_attempts:
            attempts += 1
            if params.get("kind") == "passphrase":
                s = generate_passphrase(int(params.get("num_words", 4)), params.get("separator", "-") or "-", rng)
            else:
                s = generate_one(rules, rng)
            if unique:
                if s in seen:
                    continue
                seen.add(s)
            produced += 1
            yield s

    # --- analysis helpers (operate on already-generated synthetic samples only) ---
    def analyze(self, passwords: list[str], params: dict | None = None) -> dict:
        rules = self._rules(params or {})
        return {
            "count": len(passwords),
            "duplicates": find_duplicates(passwords),
            "avg_entropy_bits": (sum(shannon_entropy_bits(p) for p in passwords) / len(passwords)) if passwords else 0.0,
            "char_distribution": character_distribution(passwords).most_common(20),
            "non_compliant": {p: policy_compliance(p, rules) for p in passwords if policy_compliance(p, rules)},
        }
