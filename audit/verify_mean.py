"""Verify the published mean bounds using only Python's standard library.

Each entry is [price, transfers] for one epoch. A transfer is [source level,
destination level, mass]. Prices and masses are integer multiples of 10^-12.
Effort at level i is i/12. Each epoch has normalized duration 1/16.
"""
import json
from fractions import Fraction
from math import ceil, floor
from pathlib import Path

SCALE = 10**12
LEVELS = range(109)
EPOCHS = 192
TICKS = 16
RESOLUTION = 12


def survival_limits():
    """Bound exp(-i/12) separately at each level using Taylor's remainder sign."""
    low, high = [], []
    for i in LEVELS:
        term = total = Fraction(SCALE)
        for degree in range(1, 81):
            term *= Fraction(-i, RESOLUTION * degree)
            total += term
        low.append(floor(total - term))  # odd degree 79
        high.append(ceil(total))         # even degree 80
    return low, high


def verify(slots, rows, low, high):
    if len(rows) != EPOCHS:
        raise ValueError("wrong epoch count")
    setup = (slots - 1) * RESOLUTION
    # Minimize over all possible next levels, without using the solver's
    # split into idle, active and continuing flow.
    costs = [0] * len(LEVELS)
    for price, _ in reversed(rows):
        if type(price) is not int or price < 0:
            raise ValueError("invalid price")
        end_cost = [costs[i] + RESOLUTION * (low[i] - price) for i in LEVELS]
        costs = [
            min(end_cost[j] + price * TICKS * (setup + j - i if j > i else 0)
                for j in range(i, len(LEVELS)))
            for i in LEVELS
        ]
    error = 12 * (Fraction(1, 8 * RESOLUTION**2) + Fraction(high[-1], SCALE))
    lower = 1 + Fraction(costs[0], SCALE * TICKS * RESOLUTION) - error

    # The upper witness is a search schedule. Charge actual work even when
    # an epoch exceeds the optimization grid's nominal time allowance.
    mass = [SCALE] + [0] * (len(LEVELS) - 1)
    survival = Fraction(1)
    upper = Fraction(1)
    for _, transfers in rows:
        arrivals = [0] * len(LEVELS)
        work = 0
        for i, j, amount in transfers:
            if any(type(n) is not int for n in (i, j, amount)):
                raise ValueError("expected integer transfer")
            if not (0 <= i < j < len(LEVELS) and 0 < amount <= mass[i]):
                raise ValueError("infeasible transfer")
            mass[i] -= amount
            arrivals[j] += amount
            work += amount * (setup + j - i)
        mass = [mass[i] + arrivals[i] for i in LEVELS]
        after = Fraction(sum(mass[i] * high[i] for i in LEVELS), SCALE**2)
        upper += Fraction(work, SCALE * RESOLUTION) * (survival + after) / 2
        survival = after
    upper += Fraction(2 * (slots + 1), 3) * survival
    return lower, upper


def main():
    data = json.loads(Path(__file__).with_name("mean-certificates.json").read_text())
    low, high = survival_limits()
    # Strict manuscript bounds in thousandths of the initial stem length.
    for slots, left, right in [(2, 2856, 2901), (3, 3511, 3560), (4, 4114, 4176)]:
        lower, upper = verify(slots, data[str(slots)], low, high)
        if not left < 1000 * lower <= 1000 * upper < right:
            raise ValueError(f"certificate failed for {slots} slots")
        print(slots, floor(100000 * lower) / 100000, ceil(100000 * upper) / 100000)


if __name__ == "__main__":
    main()
