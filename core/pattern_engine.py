"""Centralised, extensible pattern engine.

Template syntax (parsed by a hand-written parser; `eval` is never used):

    {NAME}                  value of variable NAME
    {NAME|upper|pad:5}      with a chain of transformations / formatting rules
    {{  and  }}             literal braces

A variable that appears more than once in a template takes the *same* value each time;
define separate variables (e.g. B1, B2) when independent values are needed.

Values come from `Source` objects.  Sources are created from spec strings such as
`range:1:100:1:3`, `list:a|b|c`, `chars:@lower+@digits:4:8`, `fixed:abc` through the
`source_types` registry, so new pattern types can be added without touching this file.
"""
from __future__ import annotations

import itertools
import random
import re
import string
from dataclasses import dataclass
from typing import Callable, Iterable, Iterator, Mapping, Sequence

from core.registry import PATTERNS, PatternRegistry


class TemplateError(ValueError):
    """Raised for any invalid template, variable spec or filter."""


# --------------------------------------------------------------------------- sources
class Source:
    """A finite, re-iterable collection of strings that can also be sampled."""

    description = ""

    def count(self) -> int:
        raise NotImplementedError

    def __iter__(self) -> Iterator[str]:
        raise NotImplementedError

    def sample(self, rng: random.Random) -> str:
        raise NotImplementedError


class FixedSource(Source):
    def __init__(self, value: str):
        self.value = str(value)

    def count(self) -> int:
        return 1

    def __iter__(self):
        yield self.value

    def sample(self, rng):
        return self.value


class ListSource(Source):
    def __init__(self, values: Iterable[str]):
        self.values = tuple(str(v) for v in values)
        if not self.values:
            raise TemplateError("list is empty")

    def count(self) -> int:
        return len(self.values)

    def __iter__(self):
        return iter(self.values)

    def sample(self, rng):
        return rng.choice(self.values)


class RangeSource(Source):
    """Numeric range, inclusive of `end`.  Direction is inferred (start > end counts down)."""

    def __init__(self, start: int, end: int, step: int = 1, width: int = 0, reverse: bool = False):
        step = abs(int(step))
        if step == 0:
            raise TemplateError("range step must not be 0")
        start, end = int(start), int(end)
        rng = range(start, end + 1, step) if start <= end else range(start, end - 1, -step)
        self._range = rng[::-1] if reverse else rng
        self.width = max(0, int(width))

    def count(self) -> int:
        return len(self._range)

    def _fmt(self, v: int) -> str:
        return str(v).zfill(self.width) if self.width else str(v)

    def __iter__(self):
        w = self.width
        if w:
            return (str(v).zfill(w) for v in self._range)
        return (str(v) for v in self._range)

    def sample(self, rng):
        return self._fmt(rng.choice(self._range))


CHAR_CLASSES = {
    "upper": string.ascii_uppercase,
    "lower": string.ascii_lowercase,
    "alpha": string.ascii_letters,
    "digits": string.digits,
    "alnum": string.ascii_letters + string.digits,
    "symbols": "!@#$%^&*()-_=+[]{};:,.<>/?",
    "hex": "0123456789abcdef",
    "hexupper": "0123456789ABCDEF",
    "space": " ",
}


def expand_charset(spec: str) -> str:
    """Expand `@class` tokens (e.g. `@lower+@digits`, `@upper!`) into a de-duplicated string."""
    if re.fullmatch(r"@[A-Za-z]+(?:\+@[A-Za-z]+)+", spec):
        spec = spec.replace("+", "")
    spec = re.sub(r"@([A-Za-z]+)", lambda m: CHAR_CLASSES.get(m.group(1).lower(), m.group(0)), spec)
    return "".join(dict.fromkeys(spec))


class CharsSource(Source):
    """All strings over `charset` with length min_len..max_len (sequential) or random samples."""

    def __init__(self, charset: str, min_len: int = 1, max_len: int | None = None):
        self.charset = expand_charset(charset)
        self.min_len = int(min_len)
        self.max_len = int(max_len if max_len is not None else min_len)
        if self.min_len < 0 or self.max_len < self.min_len:
            raise TemplateError("invalid length range")
        if not self.charset and self.max_len > 0:
            raise TemplateError("character set is empty")

    def count(self) -> int:
        n = len(self.charset)
        return sum(n ** k for k in range(self.min_len, self.max_len + 1))

    def __iter__(self):
        cs = self.charset
        for k in range(self.min_len, self.max_len + 1):
            for tup in itertools.product(cs, repeat=k):
                yield "".join(tup)

    def sample(self, rng):
        k = rng.randint(self.min_len, self.max_len)
        return "".join(rng.choices(self.charset, k=k))


def _split_ints(args: str, lo: int, hi: int, what: str) -> list[int]:
    parts = [p.strip() for p in args.split(":")]
    if not (lo <= len(parts) <= hi):
        raise TemplateError(f"{what} expects {lo}-{hi} values separated by ':'")
    try:
        return [int(p) for p in parts]
    except ValueError:
        raise TemplateError(f"{what}: values must be integers") from None


def _build_list(args: str) -> Source:
    if "|" in args:
        items = [s.strip() for s in args.split("|")]
    else:
        items = [s.strip() for s in args.split(",") if s.strip()]
    return ListSource(items)


def _build_range(args: str) -> Source:
    vals = _split_ints(args, 2, 4, "range")
    return RangeSource(*vals)


def _build_chars(args: str) -> Source:
    m = re.match(r"^(.*?):(\d+)(?::(\d+))?$", args)
    if not m:
        raise TemplateError("chars expects SET:MIN[:MAX], e.g. chars:@lower:3:5")
    mn = int(m.group(2))
    mx = int(m.group(3)) if m.group(3) else mn
    return CharsSource(m.group(1), mn, mx)


PATTERNS.source_types.register("list", _build_list, description="list:a|b|c  (or comma separated)")
PATTERNS.source_types.register("range", _build_range, description="range:START:END[:STEP[:WIDTH]]")
PATTERNS.source_types.register("chars", _build_chars,
                               description="chars:SET:MIN[:MAX]  SET may use @upper @lower @alpha @digits @alnum @symbols @hex @hexupper, e.g. @lower+@digits")
PATTERNS.source_types.register("fixed", lambda a: FixedSource(a), description="fixed:VALUE")


def parse_source_spec(spec: str, registry: PatternRegistry = PATTERNS) -> Source:
    spec = spec.strip()
    kind, _, args = spec.partition(":")
    kind = kind.strip().lower()
    builder = registry.source_types.get(kind)
    if builder is None:
        raise TemplateError(f"unknown pattern type '{kind}' (available: {', '.join(registry.source_types.names())})")
    try:
        src = builder(args)
    except TemplateError:
        raise
    except (ValueError, TypeError) as exc:
        raise TemplateError(f"invalid '{kind}' spec: {exc}") from None
    if not isinstance(src, Source):
        raise TemplateError(f"pattern type '{kind}' did not return a Source")
    return src


_VAR_LINE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+?)\s*$")


def parse_variable_lines(text: str, registry: PatternRegistry = PATTERNS) -> tuple[dict[str, Source], list[str]]:
    """Parse `NAME = type:args` lines.  Returns (sources, errors); blank lines and #comments are skipped."""
    sources: dict[str, Source] = {}
    errors: list[str] = []
    for no, line in enumerate(str(text or "").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = _VAR_LINE.match(line)
        if not m:
            errors.append(f"Variables line {no}: expected NAME = type:args")
            continue
        try:
            sources[m.group(1).upper()] = parse_source_spec(m.group(2), registry)
        except TemplateError as exc:
            errors.append(f"Variables line {no} ({m.group(1)}): {exc}")
    return sources, errors


# ------------------------------------------------------------------------- templates
_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass(frozen=True)
class _Placeholder:
    name: str
    filters: tuple[tuple[str, str | None], ...]


def _parse_placeholder(inner: str, pos: int) -> _Placeholder:
    parts = inner.split("|")
    name = parts[0].strip()
    if not _NAME_RE.match(name):
        raise TemplateError(f"Invalid placeholder '{{{inner}}}' at position {pos}")
    filters = []
    for raw in parts[1:]:
        raw = raw.strip()
        if not raw:
            raise TemplateError(f"Empty filter in '{{{inner}}}' at position {pos}")
        fname, sep, arg = raw.partition(":")
        filters.append((fname.strip().lower(), arg if sep else None))
    return _Placeholder(name.upper(), tuple(filters))


def tokenize_template(text: str) -> list:
    """Return a list of str (literals) and _Placeholder objects."""
    tokens: list = []
    buf: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "{":
            if text.startswith("{{", i):
                buf.append("{")
                i += 2
                continue
            j = text.find("}", i + 1)
            if j == -1:
                raise TemplateError(f"Unclosed '{{' at position {i}")
            if buf:
                tokens.append("".join(buf))
                buf = []
            tokens.append(_parse_placeholder(text[i + 1:j], i))
            i = j + 1
        elif c == "}":
            if text.startswith("}}", i):
                buf.append("}")
                i += 2
                continue
            raise TemplateError(f"Unmatched '}}' at position {i}")
        else:
            buf.append(c)
            i += 1
    if buf:
        tokens.append("".join(buf))
    return tokens


class CompiledTemplate:
    def __init__(self, text: str, registry: PatternRegistry = PATTERNS):
        self.text = text
        self._steps: list[tuple[int, object, object]] = []
        names: list[str] = []
        for tok in tokenize_template(text):
            if isinstance(tok, str):
                self._steps.append((0, tok, None))
                continue
            funcs = []
            for fname, arg in tok.filters:
                fn = registry.resolve_filter(fname)
                if fn is None:
                    raise TemplateError(f"Unknown filter '{fname}' in {{{tok.name}}} "
                                        f"(available: {', '.join(registry.filter_names())})")
                try:  # fail fast on bad arguments
                    fn("Ab1", arg)
                except Exception as exc:
                    raise TemplateError(f"Bad argument for filter '{fname}': {exc}") from None
                funcs.append(lambda v, fn=fn, arg=arg: fn(v, arg))
            self._steps.append((1, tok.name, tuple(funcs)))
            if tok.name not in names:
                names.append(tok.name)
        self.var_names: list[str] = names

    def render(self, values: Mapping[str, str]) -> str:
        out = []
        for kind, a, b in self._steps:
            if kind == 0:
                out.append(a)
            else:
                v = values[a]
                for f in b:
                    v = f(v)
                out.append(v)
        return "".join(out)


def compile_template(text: str, registry: PatternRegistry = PATTERNS) -> CompiledTemplate:
    return CompiledTemplate(text, registry)


def check_sources(template: CompiledTemplate, sources: Mapping[str, Source]) -> None:
    missing = [n for n in template.var_names if n not in sources]
    if missing:
        raise TemplateError("No values defined for: " + ", ".join("{%s}" % m for m in missing))


def count_combinations(template: CompiledTemplate, sources: Mapping[str, Source]) -> int:
    check_sources(template, sources)
    total = 1
    for n in template.var_names:
        total *= sources[n].count()
    return total


CACHE_LIMIT = 50_000


def iter_product(template: CompiledTemplate, sources: Mapping[str, Source]) -> Iterator[str]:
    """Sequential generation: the cartesian product of every variable (first variable varies slowest)."""
    check_sources(template, sources)
    names = template.var_names
    render = template.render
    if not names:
        yield render({})
        return
    srcs = [sources[n] for n in names]
    cache = [None] * len(srcs)
    for i, s in enumerate(srcs):
        if i > 0 and s.count() <= CACHE_LIMIT:
            cache[i] = tuple(s)
    values: dict[str, str] = {}
    last = len(names) - 1

    def rec(i: int):
        name = names[i]
        it = cache[i] if cache[i] is not None else srcs[i]
        if i == last:
            for v in it:
                values[name] = v
                yield render(values)
        else:
            for v in it:
                values[name] = v
                yield from rec(i + 1)

    yield from rec(0)


def iter_random(template: CompiledTemplate, sources: Mapping[str, Source], n: int,
                rng: random.Random) -> Iterator[str]:
    check_sources(template, sources)
    pairs = [(nm, sources[nm]) for nm in template.var_names]
    render = template.render
    for _ in range(n):
        yield render({nm: s.sample(rng) for nm, s in pairs})


# --------------------------------------------------- built-in transformations & rules
def _int_arg(arg, default=None, minimum=0):
    if arg is None or arg == "":
        if default is None:
            raise ValueError("a number is required")
        return default
    v = int(arg)
    if v < minimum:
        raise ValueError(f"must be >= {minimum}")
    return v


def _alt(s: str, start_upper: bool = True) -> str:
    return "".join((c.upper() if (i % 2 == 0) == start_upper else c.lower()) for i, c in enumerate(s))


LEET_BASIC = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"}
LEET_FULL = {**LEET_BASIC, "b": "8", "g": "9", "l": "1", "z": "2"}


def _leet(s: str, arg=None) -> str:
    table = LEET_FULL if (arg or "").strip().lower() == "full" else LEET_BASIC
    return "".join(table.get(c.lower(), c) for c in s)


_T = PATTERNS.transforms
_T.register("upper", lambda s, a=None: s.upper(), description="UPPERCASE")
_T.register("lower", lambda s, a=None: s.lower(), description="lowercase")
_T.register("title", lambda s, a=None: s.title(), description="Title Case")
_T.register("capitalize", lambda s, a=None: s[:1].upper() + s[1:].lower(), description="Capitalize first letter")
_T.register("swapcase", lambda s, a=None: s.swapcase(), description="sWAP cASE")
_T.register("alt", lambda s, a=None: _alt(s, True), description="AlTeRnAtInG caps (starts upper)")
_T.register("alt_lower", lambda s, a=None: _alt(s, False), description="aLtErNaTiNg caps (starts lower)")
_T.register("reverse", lambda s, a=None: s[::-1], description="Reverse the characters")
_T.register("leet", _leet, description="Character substitution a->4 e->3 ... ; leet:full for more (synthetic testing)")

_F = PATTERNS.formatters
_F.register("pad", lambda s, a=None: s.zfill(_int_arg((a or "").split(":")[0], 2)) if ":" not in (a or "")
            else s.rjust(_int_arg(a.split(":")[0]), (a.split(":", 1)[1] or "0")[:1]),
            description="pad:N[:CHAR] left-pad to N characters (default char 0)")
_F.register("rpad", lambda s, a=None: s.ljust(_int_arg((a or "").split(":")[0], 2),
                                              ((a or "").split(":", 1)[1] if ":" in (a or "") else " ")[:1] or " "),
            description="rpad:N[:CHAR] right-pad to N characters (default space)")
_F.register("repeat", lambda s, a=None: s * _int_arg(a, 2, 1), description="repeat:N repeat the value N times")
_F.register("first", lambda s, a=None: s[:_int_arg(a, 1)], description="first:N keep the first N characters")
_F.register("last", lambda s, a=None: s[-_int_arg(a, 1):] if _int_arg(a, 1) else "", description="last:N keep the last N characters")
_F.register("trim", lambda s, a=None: s.strip(), description="Strip surrounding whitespace")
_F.register("nospace", lambda s, a=None: s.replace(" ", ""), description="Remove spaces")
_F.register("prefix", lambda s, a=None: (a or "") + s, description="prefix:TEXT")
_F.register("suffix", lambda s, a=None: s + (a or ""), description="suffix:TEXT")
_F.register("remove", lambda s, a=None: "".join(c for c in s if c not in (a or "")), description="remove:CHARS")


def _replace(s: str, a=None) -> str:
    if not a or "=" not in a:
        raise ValueError("use replace:OLD=NEW")
    old, new = a.split("=", 1)
    return s.replace(old, new)


_F.register("replace", _replace, description="replace:OLD=NEW")


# ---------------------------------------------------------------- combination methods
@dataclass(frozen=True)
class CombinationMethod:
    name: str
    description: str
    iterate: Callable[[Sequence[Sequence[str]]], Iterator[tuple]]
    count: Callable[[Sequence[int]], int]


def _prod(sizes):
    total = 1
    for s in sizes:
        total *= s
    return total


def _cycle_iter(lists):
    n = max(len(l) for l in lists)
    for i in range(n):
        yield tuple(l[i % len(l)] for l in lists)


PATTERNS.combination_methods.register(
    "product", CombinationMethod("product", "Cartesian product: every item with every item",
                                 lambda lists: itertools.product(*lists), _prod))
PATTERNS.combination_methods.register(
    "zip", CombinationMethod("zip", "Pair items by position (stops at the shortest list)",
                             lambda lists: zip(*lists), lambda sizes: min(sizes) if sizes else 0))
PATTERNS.combination_methods.register(
    "cycle", CombinationMethod("cycle", "Pair by position, repeating shorter lists",
                               _cycle_iter, lambda sizes: max(sizes) if sizes and min(sizes) > 0 else 0))


# --------------------------------------------------------------- validation rules
def _need(arg):
    if arg is None or arg == "":
        raise ValueError("an argument is required")
    return arg


def _max_run(s: str) -> int:
    best = run = 0
    prev = None
    for c in s:
        run = run + 1 if c == prev else 1
        prev = c
        best = max(best, run)
    return best


def _regex_check(arg, negate=False):
    pat = re.compile(_need(arg))
    return (lambda s, a=None: pat.search(s) is None) if negate else (lambda s, a=None: pat.search(s) is not None)


_V = PATTERNS.validators


def _vreg(name, fn, desc):
    _V.register(name, fn, description=desc)


_vreg("min_length", lambda s, a=None: len(s) >= int(_need(a)), "min_length:N")
_vreg("max_length", lambda s, a=None: len(s) <= int(_need(a)), "max_length:N")
_vreg("length", lambda s, a=None: len(s) == int(_need(a)), "length:N")
_vreg("startswith", lambda s, a=None: s.startswith(_need(a)), "startswith:TEXT")
_vreg("endswith", lambda s, a=None: s.endswith(_need(a)), "endswith:TEXT")
_vreg("contains", lambda s, a=None: _need(a) in s, "contains:TEXT")
_vreg("not_contains", lambda s, a=None: _need(a) not in s, "not_contains:TEXT")
_vreg("has_upper", lambda s, a=None: any(c.isupper() for c in s), "contains an uppercase letter")
_vreg("has_lower", lambda s, a=None: any(c.islower() for c in s), "contains a lowercase letter")
_vreg("has_digit", lambda s, a=None: any(c.isdigit() for c in s), "contains a digit")
_vreg("has_symbol", lambda s, a=None: any(not c.isalnum() for c in s), "contains a non-alphanumeric character")
_vreg("no_repeat", lambda s, a=None: _max_run(s) <= int(_need(a)), "no_repeat:N  (no run of more than N identical characters)")


class _RegexValidator:
    """Registered lazily so the compiled pattern is cached per argument."""
    _cache: dict[str, re.Pattern] = {}

    @classmethod
    def search(cls, s, a=None, negate=False):
        pat = cls._cache.get(a)
        if pat is None:
            pat = cls._cache[_need(a)] = re.compile(a)
        return (pat.search(s) is None) if negate else (pat.search(s) is not None)


_vreg("regex", lambda s, a=None: _RegexValidator.search(s, a), "regex:PATTERN  (keeps values matching)")
_vreg("not_regex", lambda s, a=None: _RegexValidator.search(s, a, True), "not_regex:PATTERN")


# --------------------------------------------------------------- output processors
def _mapper(fn):
    return lambda it, a=None: (fn(s, a) for s in it)


def _dedupe_adjacent(it, a=None):
    prev = object()
    for s in it:
        if s != prev:
            yield s
        prev = s


_P = PATTERNS.output_processors
_P.register("upper", _mapper(lambda s, a: s.upper()), description="Uppercase every output")
_P.register("lower", _mapper(lambda s, a: s.lower()), description="Lowercase every output")
_P.register("title", _mapper(lambda s, a: s.title()), description="Title-case every output")
_P.register("prefix", _mapper(lambda s, a: (a or "") + s), description="prefix:TEXT")
_P.register("suffix", _mapper(lambda s, a: s + (a or "")), description="suffix:TEXT")
_P.register("quote", _mapper(lambda s, a: (a or '"') + s + (a or '"')), description='quote[:CHAR] wrap each output in quotes')
_P.register("trim", _mapper(lambda s, a: s.strip()), description="Strip whitespace")
_P.register("dedupe_adjacent", _dedupe_adjacent, description="Drop consecutive duplicates")
