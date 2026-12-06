"""Tests for the `below_limit` helper of the canary module.

The canary module and its specification tests (tests/test_canary.py) are owned by the
pipeline canary and must not be edited; this file adds coverage for the new helper
without touching that specification.
"""

from app.canary import CANARY_LIMIT, below_limit


def test_the_limit_itself_is_not_below_the_limit():
    assert not below_limit(CANARY_LIMIT)


def test_a_value_below_the_limit_is_below_the_limit():
    assert below_limit(CANARY_LIMIT - 1)


def test_a_value_above_the_limit_is_not_below_the_limit():
    assert not below_limit(CANARY_LIMIT + 1)
