"""Tests for the strict `below_limit` helper in app/canary.py.

The canary's own specification lives in tests/test_canary.py; this file covers
only the new helper without touching that specification.
"""

from app.canary import CANARY_LIMIT, below_limit


def test_the_limit_itself_is_not_below_the_limit():
    assert below_limit(CANARY_LIMIT) is False


def test_a_value_below_the_limit_is_below_the_limit():
    assert below_limit(CANARY_LIMIT - 1) is True


def test_a_value_above_the_limit_is_not_below_the_limit():
    assert below_limit(CANARY_LIMIT + 1) is False
