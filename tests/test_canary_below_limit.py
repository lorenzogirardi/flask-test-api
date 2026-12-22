"""Tests for the strict below_limit helper in app/canary.py."""

from app.canary import CANARY_LIMIT, below_limit


def test_a_value_below_the_limit_is_below_it():
    assert below_limit(CANARY_LIMIT - 1) is True


def test_the_limit_itself_is_not_below_the_limit():
    assert below_limit(CANARY_LIMIT) is False


def test_a_value_above_the_limit_is_not_below_it():
    assert below_limit(CANARY_LIMIT + 1) is False


def test_below_limit_is_strict_at_the_lower_edge():
    assert below_limit(0) is True
    assert below_limit(-1) is True


def test_below_limit_matches_the_strict_comparison():
    for value in (-1, 0, CANARY_LIMIT - 1):
        assert below_limit(value) is True
    for value in (CANARY_LIMIT, CANARY_LIMIT + 1, CANARY_LIMIT * 2):
        assert below_limit(value) is False
