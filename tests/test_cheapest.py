from decimal import Decimal

import pytest

from app.services.cheapest import cheapest_window


def d(*values):
    return [Decimal(v) for v in values]


def test_finds_cheapest_consecutive_window():
    prices = d("10", "8", "3", "4", "9", "1")

    assert cheapest_window(prices, 2) == (2, Decimal("3.5"))


def test_window_of_one_is_the_single_cheapest_slot():
    prices = d("10", "8", "3", "4", "9", "1")

    assert cheapest_window(prices, 1) == (5, Decimal("1"))


def test_window_covering_all_slots():
    assert cheapest_window(d("2", "4"), 2) == (0, Decimal("3"))


def test_tie_returns_earliest_window():
    assert cheapest_window(d("5", "1", "1", "5", "1", "1"), 2) == (1, Decimal("1"))


def test_handles_negative_prices():
    assert cheapest_window(d("3", "-2.50", "-1.50", "4"), 2) == (1, Decimal("-2"))


def test_returns_none_when_too_few_prices():
    assert cheapest_window(d("1", "2"), 3) is None
    assert cheapest_window([], 1) is None


@pytest.mark.parametrize("size", [0, -1])
def test_rejects_non_positive_size(size):
    with pytest.raises(ValueError):
        cheapest_window(d("1", "2"), size)
