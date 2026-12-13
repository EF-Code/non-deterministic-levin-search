"""Cross-check numerical certificates without using a linear solver."""
from fractions import Fraction
from itertools import combinations_with_replacement
from math import exp
import unittest

from snapshot_mean import SCALE, price_bound, schedule_bound, survival_bounds


class MeanBoundTests(unittest.TestCase):
    def test_survival_rounds_outwards(self):
        for resolution in (1, 3, 12):
            lower, upper = survival_bounds(9 * resolution, resolution)
            for i, (lo, hi) in enumerate(zip(lower, upper)):
                value = SCALE * exp(-i / resolution)
                self.assertLessEqual(lo, value)
                self.assertLessEqual(value, hi)

    def test_price_recurrence_against_all_monotone_paths(self):
        lows, _ = survival_bounds(5, 2)
        prices = [0.25, 0.125, 0.0625]
        costs = []
        for path in combinations_with_replacement(range(6), len(prices)):
            total = 0
            previous = 0
            for level, price in zip(path, prices):
                work = 2 + Fraction(level - previous, 2) if level > previous else 0
                total += Fraction(lows[level], 3 * SCALE) + Fraction(price) * (work - Fraction(1, 3))
                previous = level
            costs.append(total)
        self.assertEqual(price_bound(prices, lows, 3, 3, 2), min(costs))

    def test_flow_repair_charges_reconstructed_work(self):
        # Proposed advances exceed the available half-unit of active mass.
        # The resulting visit pays one setup and two half-steps on that half.
        _, highs = survival_bounds(2, 2)
        upper = schedule_bound([[0.5, 0, 0]], [[0.8, 1, 0]], highs, 2, 2)
        survival = (1 + Fraction(highs[2], SCALE)) / 2
        self.assertEqual(upper, (1 + survival) / 2 + 2 * survival)
