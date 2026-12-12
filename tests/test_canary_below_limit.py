"""Tests for the strict below_limit helper in app.canary."""

from app.canary import CANARY_LIMIT, below_limit, within_limit


def test_a_value_below_the_limit_is_below_the_limit():
    assert below_limit(CANARY_LIMIT - 1) is True


def test_a_value_above_the_limit_is_not_below_the_limit():
    assert below_limit(CANARY_LIMIT + 1) is False


def test_the_limit_itself_is_not_below_the_limit():
    assert below_limit(CANARY_LIMIT) is False


def test_below_limit_and_within_limit_differ_exactly_at_the_boundary():
    assert within_limit(CANARY_LIMIT) is True
    assert below_limit(CANARY_LIMIT) is False
