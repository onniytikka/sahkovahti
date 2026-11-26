"""Business logic: finding the cheapest time window."""

from collections.abc import Sequence
from decimal import Decimal


def cheapest_window(prices: Sequence[Decimal], size: int) -> tuple[int, Decimal] | None:
    """Start index and average price of the cheapest `size` consecutive prices.

    Sliding window, O(n): each step adds the price entering the window and
    subtracts the one leaving it. On a tie the earliest window wins.
    Returns None if there are fewer than `size` prices.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    if len(prices) < size:
        return None

    window_sum = sum(prices[:size])
    best_sum, best_start = window_sum, 0
    for i in range(size, len(prices)):
        window_sum += prices[i] - prices[i - size]
        if window_sum < best_sum:
            best_sum, best_start = window_sum, i - size + 1
    return best_start, best_sum / size
