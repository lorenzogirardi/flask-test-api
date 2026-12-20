"""Tests of the new `below_limit` canary helper.

Kept in a separate file: `tests/test_canary.py` is the fixed canary specification and must not be
edited, so the tests for the newly added helper live here.
"""

from app.canary import CANARY_LIMIT, below_limit, within_limit


def test_a_value_below_the_limit_is_below_it():
    assert below_limit(CANARY_LIMIT - 1)


def test_the_limit_itself_is_not_below_the_limit():
    assert not below_limit(CANARY_LIMIT)


def test_a_value_above_the_limit_is_not_below_it():
    assert not below_limit(CANARY_LIMIT + 1)


def test_within_limit_still_allows_the_limit_itself():
    assert within_limit(CANARY_LIMIT)
    assert not within_limit(CANARY_LIMIT + 1)
