"""Coverage for the canary module's below_limit helper.

Kept in its own file so the canary specification in tests/test_canary.py is not touched.
"""

from app.canary import CANARY_LIMIT, below_limit


def test_a_value_below_the_limit_is_below():
    assert below_limit(CANARY_LIMIT - 1)


def test_the_limit_itself_is_not_below():
    assert not below_limit(CANARY_LIMIT)


def test_a_value_above_the_limit_is_not_below():
    assert not below_limit(CANARY_LIMIT + 1)
