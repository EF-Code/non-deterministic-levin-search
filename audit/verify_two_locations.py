"""Finite separation of deadline and mean objectives in a uniform graph."""
from fractions import Fraction
from functools import lru_cache
from math import factorial


def continuation(miss, count):
    """Minimum cost of up to count further inspections, starting after 2+2.

    The two exponents are the completed inspections at the current and
    other vertex on the all-miss path. Survival is unconditional.
    """
    @lru_cache(None)
    def best(current, other, remaining):
        if remaining == 0:
            return 0
        survival = (miss**current + miss**other) / 2
        stay = survival + best(current + 1, other, remaining - 1)
        switch = 3*survival + best(other + 1, current, remaining - 1)
        return min(stay, switch)

    return best(2, 2, count)


def run_cost(miss, length, other):
    """Charge two units of travel and a run at a newly inspected vertex."""
    return 1 + miss**other + sum((miss**j + miss**other)/2 for j in range(length))


def bounds():
    # All costs and survival probabilities used below increase with miss.
    lower = sum(Fraction((-1)**j, 2**j * factorial(j)) for j in range(12))
    upper = lower + Fraction(1, 2**12 * factorial(12))
    if 1 - upper**2 <= max(Fraction(1, 2), 1 - (lower + lower**3)/2):
        raise ArithmeticError("could not separate deadline prefixes")
    prefix = run_cost(lower, 2, 0) + run_cost(lower, 2, 2)
    constrained = prefix + continuation(lower, 16)
    # Three at the first vertex, then alternating runs of six. At each
    # switch the two weights swap roles and shrink by miss**3.
    alternative = run_cost(upper, 3, 0) + run_cost(upper, 6, 3)/(1 - upper**3)
    return constrained, alternative


if __name__ == "__main__":
    low, high = bounds()
    if not low > Fraction(866, 100) > Fraction(848, 100) > high:
        raise ArithmeticError("insufficient separation")
    print("Deadline-optimal mean > 8.66. Alternating 3,6,6,... mean < 8.48.")
