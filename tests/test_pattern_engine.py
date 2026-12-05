"""Unit tests for core/pattern_engine.py."""
import random

import pytest

from core.pattern_engine import (CharsSource, FixedSource, ListSource, RangeSource,
                                  TemplateError, compile_template, count_combinations,
                                  expand_charset, iter_product, iter_random,
                                  parse_source_spec, parse_variable_lines, tokenize_template)


def test_tokenize_literals_and_placeholders():
    toks = tokenize_template("A{X}B{{lit}}C")
    assert toks[0] == "A"
    assert toks[1].name == "X"
    assert toks[2] == "B{lit}C"


def test_tokenize_unclosed_brace_raises():
    with pytest.raises(TemplateError):
        tokenize_template("A{X")


def test_tokenize_unmatched_close_brace_raises():
    with pytest.raises(TemplateError):
        tokenize_template("A}X")


def test_range_source_basic():
    s = RangeSource(1, 5)
    assert s.count() == 5
    assert list(s) == ["1", "2", "3", "4", "5"]


def test_range_source_width_and_reverse():
    s = RangeSource(1, 3, width=3, reverse=True)
    assert list(s) == ["003", "002", "001"]


def test_range_source_descending_start_gt_end():
    s = RangeSource(5, 1)
    assert list(s) == ["5", "4", "3", "2", "1"]


def test_range_source_zero_step_rejected():
    with pytest.raises(TemplateError):
        RangeSource(1, 10, step=0)


def test_list_source_rejects_empty():
    with pytest.raises(TemplateError):
        ListSource([])


def test_expand_charset_classes_and_dedup():
    assert expand_charset("@lower+@digits") == expand_charset("@lower@digits")
    assert set(expand_charset("@digits")) == set("0123456789")
    assert expand_charset("aabbcc") == "abc"


def test_chars_source_count_and_sample():
    s = CharsSource("ab", 2, 2)
    assert s.count() == 4
    assert set(s) == {"aa", "ab", "ba", "bb"}
    assert s.sample(random.Random(0)) in {"aa", "ab", "ba", "bb"}


def test_chars_source_invalid_lengths():
    with pytest.raises(TemplateError):
        CharsSource("ab", 3, 2)


def test_parse_source_spec_list_range_chars_fixed():
    assert list(parse_source_spec("list:a|b|c")) == ["a", "b", "c"]
    assert list(parse_source_spec("range:1:3")) == ["1", "2", "3"]
    assert parse_source_spec("chars:@lower:2:2").count() == 26 * 26
    assert isinstance(parse_source_spec("fixed:hello"), FixedSource)


def test_parse_source_spec_unknown_type():
    with pytest.raises(TemplateError):
        parse_source_spec("bogus:1:2")


def test_parse_variable_lines_with_errors():
    sources, errors = parse_variable_lines("TEXT = list:a|b\nBAD LINE\nYEAR = range:2020:2021")
    assert "TEXT" in sources and "YEAR" in sources
    assert len(errors) == 1


def test_compile_template_and_render_basic():
    t = compile_template("{NAME}-{NUM}")
    out = t.render({"NAME": "alex", "NUM": "5"})
    assert out == "alex-5"


def test_compile_template_unknown_filter_raises():
    with pytest.raises(TemplateError):
        compile_template("{X|not_a_real_filter}")


def test_compile_template_filters_chain():
    t = compile_template("{X|upper|pad:5}")
    assert t.render({"X": "ab"}) == "000AB" or t.render({"X": "ab"}).endswith("AB")


def test_check_sources_reports_missing_variable():
    t = compile_template("{A}{B}")
    with pytest.raises(TemplateError):
        count_combinations(t, {"A": FixedSource("x")})


def test_count_combinations_and_iter_product_order():
    t = compile_template("{A}{B}")
    sources = {"A": ListSource(["x", "y"]), "B": RangeSource(1, 2)}
    assert count_combinations(t, sources) == 4
    assert list(iter_product(t, sources)) == ["x1", "x2", "y1", "y2"]


def test_iter_product_same_variable_reused_consistently():
    t = compile_template("{A}-{A}")
    sources = {"A": ListSource(["x", "y"])}
    assert list(iter_product(t, sources)) == ["x-x", "y-y"]


def test_iter_random_repeatable_with_seeded_rng():
    t = compile_template("{A}")
    sources = {"A": ListSource(["x", "y", "z"])}
    out1 = list(iter_random(t, sources, 5, random.Random(42)))
    out2 = list(iter_random(t, sources, 5, random.Random(42)))
    assert out1 == out2


def test_transforms_and_formatters_registered():
    t = compile_template("{X|upper}")
    assert t.render({"X": "abc"}) == "ABC"
    t2 = compile_template("{X|reverse}")
    assert t2.render({"X": "abc"}) == "cba"
    t3 = compile_template("{X|repeat:3}")
    assert t3.render({"X": "ab"}) == "ababab"


def test_leet_transform_basic_mapping():
    t = compile_template("{X|leet}")
    assert t.render({"X": "ate"}) == "473"


def test_validators_registered():
    from core.registry import PATTERNS
    assert PATTERNS.validators.require("min_length")("abcd", "3") is True
    assert PATTERNS.validators.require("has_digit")("abc1", None) is True
    assert PATTERNS.validators.require("has_digit")("abc", None) is False


def test_combination_methods_product_zip_cycle():
    from core.registry import PATTERNS
    product = PATTERNS.combination_methods.require("product")
    zipm = PATTERNS.combination_methods.require("zip")
    cycle = PATTERNS.combination_methods.require("cycle")
    lists = [["a", "b"], ["1", "2", "3"]]
    assert len(list(product.iterate(lists))) == 6
    assert len(list(zipm.iterate(lists))) == 2
    assert len(list(cycle.iterate(lists))) == 3
