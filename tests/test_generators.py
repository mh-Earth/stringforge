"""Unit tests for the individual generator modules in core/."""
import random

import pytest

from core.alphanumeric_generator import AlphanumericGenerator
from core.base_generator import GenerationError
from core.combination_engine import CombinationSpec, parse_lists
from core.custom_pattern import CustomPatternDef
from core.date_generator import DateGenerator
from core.number_generator import NumberGenerator
from core.password_generator import (PasswordRules, PasswordTestDataGenerator,
                                     find_duplicates, generate_one, policy_compliance,
                                     shannon_entropy_bits)
from core.phone_generator import ABSOLUTE_MAX_OUTPUT, DEFAULT_MAX_OUTPUT, PhoneFormatGenerator
from core.string_generator import NameTextGenerator, apply_case


# ---------------------------------------------------------------- name/text
def test_name_text_basic_variants_contain_expected_shapes():
    g = NameTextGenerator()
    p = g.normalize({"words": "Alex", "case_styles": ["as_is", "upper", "lower"],
                     "separators": ["_"], "extras": "2026", "suffixes": "Test"})
    out = set(g.iterate(p))
    assert "AlexTest" in out
    assert "AlexTest_2026" in out
    assert "2026_AlexTest" in out


def test_name_text_requires_words():
    g = NameTextGenerator()
    p = g.normalize({"words": "", "case_styles": ["as_is"]})
    with pytest.raises(GenerationError):
        list(g.iterate(p))


def test_apply_case_styles():
    assert apply_case("abc", "upper") == "ABC"
    assert apply_case("ABC", "lower") == "abc"
    assert apply_case("abc", "title") == "Abc"


def test_name_text_unique_only_dedupes():
    g = NameTextGenerator()
    p = g.normalize({"words": "Alex\nAlex", "case_styles": ["as_is"], "unique_only": True})
    out = list(g.iterate(p))
    assert len(out) == len(set(out))


# ---------------------------------------------------------------- number
def test_number_generator_inclusive_range():
    g = NumberGenerator()
    p = g.normalize({"ranges": "1000-1010"})
    out = list(g.iterate(p))
    assert len(out) == 11
    assert out[0] == "1000" and out[-1] == "1010"


def test_number_generator_width_and_prefix_suffix():
    g = NumberGenerator()
    p = g.normalize({"ranges": "1-3", "width": 4, "prefix": "ID-", "suffix": "-X"})
    out = list(g.iterate(p))
    assert out == ["ID-0001-X", "ID-0002-X", "ID-0003-X"]


def test_number_generator_multi_range_and_step():
    g = NumberGenerator()
    p = g.normalize({"ranges": "1-5:2, 100-102"})
    out = list(g.iterate(p))
    assert out == ["1", "3", "5", "100", "101", "102"]


def test_number_generator_random_unique_respects_count_and_uniqueness():
    g = NumberGenerator()
    p = g.normalize({"ranges": "1-20", "mode": "random_unique", "count": 10})
    out = list(g.iterate(p, rng=random.Random(1)))
    assert len(out) == 10
    assert len(set(out)) == 10


def test_number_generator_bad_range_format_raises():
    g = NumberGenerator()
    p = g.normalize({"ranges": "abc-def"})
    with pytest.raises(GenerationError):
        list(g.iterate(p))


# ---------------------------------------------------------------- date
def test_date_generator_formats_match_spec_examples():
    g = DateGenerator()
    p = g.normalize({"start_year": 1999, "end_year": 1999,
                     "formats": ["YYYYMMDD", "DD-MM-YYYY", "DD_MM_YYYY", "YYYY.MM.DD", "MonYYYY", "MonthYYYY"]})
    out = list(g.iterate(p))
    assert out == ["19990101", "01-01-1999", "01_01_1999", "1999.01.01", "Jan1999", "January1999"]


def test_date_generator_leap_year_validation():
    g = DateGenerator()
    assert g.is_leap(2000) is True
    assert g.is_leap(1900) is False
    assert g.is_leap(2024) is True
    assert g.is_leap(2023) is False


def test_date_generator_end_before_start_rejected():
    g = DateGenerator()
    p = g.normalize({"start_year": 2020, "end_year": 2010, "formats": ["YYYYMMDD"]})
    with pytest.raises(GenerationError):
        list(g.iterate(p))


def test_date_generator_whole_year_counts_days():
    g = DateGenerator()
    p = g.normalize({"start_year": 2024, "end_year": 2024, "whole_year": True, "formats": ["YYYYMMDD"]})
    out = list(g.iterate(p))
    assert len(out) == 366  # 2024 is a leap year


# ---------------------------------------------------------------- phone
def test_phone_generator_sequential_fill():
    g = PhoneFormatGenerator()
    p = g.normalize({"template": "+8801XXXXXXXXX", "count": 3, "mode": "sequential", "start": 0})
    out = list(g.iterate(p))
    assert out == ["+8801000000000", "+8801000000001", "+8801000000002"]


def test_phone_generator_requires_placeholder():
    g = PhoneFormatGenerator()
    p = g.normalize({"template": "+880-no-placeholder", "count": 1})
    with pytest.raises(GenerationError):
        list(g.iterate(p))


def test_phone_generator_enforces_safety_cap():
    g = PhoneFormatGenerator()
    assert g.max_output == DEFAULT_MAX_OUTPUT
    p = g.normalize({"template": "+1-XXXXXXXXXX", "count": DEFAULT_MAX_OUTPUT + 1})
    with pytest.raises(GenerationError):
        list(g.iterate(p))


def test_phone_generator_max_output_is_configurable():
    g = PhoneFormatGenerator()
    applied = g.set_max_output(500)
    assert applied == 500 and g.max_output == 500
    # a count within the new, lower cap is fine...
    p_ok = g.normalize({"template": "+1-XXXXXXXXXX", "count": 500})
    assert len(list(g.iterate(p_ok))) == 500
    # ...but a count that was fine under the old default now correctly fails
    p_over = g.normalize({"template": "+1-XXXXXXXXXX", "count": 501})
    with pytest.raises(GenerationError):
        list(g.iterate(p_over))


def test_phone_generator_max_output_cannot_exceed_absolute_ceiling():
    g = PhoneFormatGenerator()
    applied = g.set_max_output(ABSOLUTE_MAX_OUTPUT * 10)
    assert applied == ABSOLUTE_MAX_OUTPUT
    assert g.max_output == ABSOLUTE_MAX_OUTPUT


def test_phone_generator_max_output_clamped_to_at_least_one():
    g = PhoneFormatGenerator()
    assert g.set_max_output(-5) == 1
    assert g.max_output == 1


def test_phone_generator_get_params_reflects_current_max_output():
    g = PhoneFormatGenerator()
    g.set_max_output(250)
    count_param = next(p for p in g.get_params() if p.key == "count")
    assert count_param.max == 250


def test_phone_generator_random_mode_produces_requested_count():
    g = PhoneFormatGenerator()
    p = g.normalize({"template": "+44-XXXX-XXXXXX", "count": 5, "mode": "random"})
    out = list(g.iterate(p, rng=random.Random(7)))
    assert len(out) == 5
    assert all(s.startswith("+44-") for s in out)


# ---------------------------------------------------------------- alphanumeric
def test_alphanumeric_sequential_exact_space():
    g = AlphanumericGenerator()
    p = g.normalize({"categories": ["lower"], "min_length": 2, "max_length": 2, "mode": "sequential"})
    out = list(g.iterate(p))
    assert len(out) == 26 * 26
    assert len(set(out)) == len(out)


def test_alphanumeric_required_categories_enforced():
    g = AlphanumericGenerator()
    p = g.normalize({"categories": ["upper", "digits"], "min_length": 6, "max_length": 6,
                     "mode": "random", "count": 25, "require_digit": True, "require_upper": True})
    out = list(g.iterate(p, rng=random.Random(3)))
    assert len(out) == 25
    for s in out:
        assert any(c.isdigit() for c in s)
        assert any(c.isupper() for c in s)


def test_alphanumeric_empty_charset_rejected():
    g = AlphanumericGenerator()
    p = g.normalize({"categories": [], "custom_chars": "", "min_length": 2, "max_length": 2})
    with pytest.raises(GenerationError):
        list(g.iterate(p))


def test_alphanumeric_sequential_space_guard():
    g = AlphanumericGenerator()
    p = g.normalize({"categories": ["upper", "lower", "digits", "symbols"], "min_length": 1, "max_length": 20,
                     "mode": "sequential"})
    with pytest.raises(GenerationError):
        list(g.iterate(p))


# ---------------------------------------------------------------- password test data
def test_password_generator_respects_requirements_and_length():
    g = PasswordTestDataGenerator()
    p = g.normalize({"length": 12, "count": 10})
    out = list(g.iterate(p, rng=random.Random(5)))
    assert len(out) == 10
    for pw in out:
        assert len(pw) >= 12
        assert any(c.isupper() for c in pw)
        assert any(c.islower() for c in pw)
        assert any(c.isdigit() for c in pw)


def test_password_generator_passphrase_kind():
    g = PasswordTestDataGenerator()
    p = g.normalize({"kind": "passphrase", "num_words": 3, "count": 4})
    out = list(g.iterate(p, rng=random.Random(2)))
    assert len(out) == 4
    for pw in out:
        assert pw.count("-") == 2  # 3 words joined by '-', plus trailing number


def test_password_rules_and_compliance_helpers():
    rules = PasswordRules(length=8, require_symbol=True)
    pw = generate_one(rules, random.Random(1))
    assert policy_compliance(pw, rules) == []
    assert policy_compliance("short", rules) != []


def test_password_entropy_increases_with_pool_and_length():
    low = shannon_entropy_bits("aaaaaaaa")
    high = shannon_entropy_bits("Aa1!Bb2@")
    assert high > low


def test_password_duplicate_detection():
    dupes = find_duplicates(["abc", "abc", "def"])
    assert dupes == {"abc": 2}


def test_password_generator_requires_at_least_one_category():
    g = PasswordTestDataGenerator()
    p = g.normalize({"require_upper": False, "require_lower": False, "require_digit": False,
                     "require_symbol": False})
    with pytest.raises(GenerationError):
        list(g.iterate(p))


# ---------------------------------------------------------------- combination engine
def test_combination_engine_product_matches_spec_example():
    spec = CombinationSpec(
        lists={"TEXT": parse_lists("Alex, John, David"), "YEARS": parse_lists("2020, 2021, 2022")},
        separators=["_", "-", "."], method="product")
    assert spec.estimate() == 27
    out = list(spec.iterate())
    assert len(out) == 27
    assert "Alex_2020" in out and "David.2022" in out


def test_combination_engine_zip_and_limit():
    spec = CombinationSpec(lists={"A": ["x", "y", "z"], "B": ["1", "2"]}, method="zip", limit=1)
    out = list(spec.iterate())
    assert out == ["x1"]


def test_combination_engine_rejects_empty_list():
    with pytest.raises(GenerationError):
        CombinationSpec(lists={"A": []})


# ---------------------------------------------------------------- custom pattern
def test_custom_pattern_def_compiles_and_previews():
    pat = CustomPatternDef(name="t", template="{TEXT}{YEAR}",
                           variables={"TEXT": "list:Alex|John", "YEAR": "range:2020:2021"})
    assert pat.estimate() == 4
    assert pat.preview() == ["Alex2020", "Alex2021", "John2020", "John2021"]


def test_custom_pattern_def_reports_errors_for_bad_template():
    pat = CustomPatternDef(name="t", template="{UNKNOWN_VAR}", variables={})
    tmpl, sources, errors = pat.compile()
    assert errors  # missing variable should be reported, never silently ignored
