"""Compare the two-location proof with direct prefix enumeration."""
from fractions import Fraction
from itertools import product
import unittest

from audit.verify_two_locations import bounds, continuation, run_cost


def charge(path, miss, counts, last):
    total = 0
    for location in path:
        cost = 1 + 2*(last != location)
        total += cost * (miss**counts[0] + miss**counts[1])/2
        counts[location] += 1
        last = location
    return total


class TwoLocationTests(unittest.TestCase):
    def test_rolling_recurrence(self):
        miss = Fraction(3, 5)
        for n in range(9):
            direct = min(charge(p, miss, [2, 2], 1) for p in product(range(2), repeat=n))
            self.assertEqual(continuation(miss, n), direct)

    def test_rescaled_runs(self):
        miss = Fraction(3, 5)
        path = [0]*3 + [1]*6 + [0]*6 + [1]*6
        expected = run_cost(miss, 3, 0) + run_cost(miss, 6, 3)*(1 + miss**3 + miss**6)
        self.assertEqual(charge(path, miss, [0, 0], None), expected)

    def test_separation(self):
        low, high = bounds()
        self.assertGreater(low, Fraction(866, 100))
        self.assertLess(high, Fraction(848, 100))
