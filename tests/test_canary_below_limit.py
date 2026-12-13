"""Tests for the canary `below_limit` helper (kept apart from the canary's own specification file)."""

from app.canary import CANARY_LIMIT, below_limit


def test_below_limit_accepts_a_value_below_the_limit():
    assert below_limit(CANARY_LIMIT - 1)


def test_below_limit_excludes_the_limit():
    assert not below_limit(CANARY_LIMIT)


def test_below_limit_rejects_a_value_above_the_limit():
    assert not below_limit(CANARY_LIMIT + 1)
