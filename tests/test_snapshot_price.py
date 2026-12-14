"""Check the transfer inequalities directly on finite visit lists."""
from fractions import Fraction
from itertools import product
import json
from math import exp, expm1, sqrt
from pathlib import Path
import unittest

from audit.verify_price import price_bound, root_upper
from audit.verify_rates import verify
from snapshot_deadlines import allocation


def visits(k, increments):
    survival = 1
    for x in increments:
        yield k - 1 + x, survival * -expm1(-x)
        survival *= exp(-x)


def shift(path, delta):
    first, *rest = path
    result = [first + delta]
    for x in rest:
        take = min(x, delta)
        if take < x:
            result.append(x - take)
        delta -= take
    assert delta == 0
    return result


def price(path, other):
    return sum(min(c * y, h * x) for c, h in path for x, y in other)


class DeadlinePriceTests(unittest.TestCase):
    def test_outward_square_root(self):
        for x in (Fraction(0), Fraction(4), Fraction(2, 3), Fraction(1, 10**50)):
            self.assertGreaterEqual(root_upper(x)**2, x)
            self.assertAlmostEqual(float(root_upper(x)), sqrt(x))

    def test_shift_against_single_rate_and_independent_copy(self):
        for k in (2, 3, 4, 10):
            _, z = allocation(k, 0.1)
            rho = exp(-z)
            for delta in (1/64, 1/4):
                # Partial deletion, exact boundary, and multiple deleted visits.
                suffixes = [(2,), (delta, 2), (delta/4, delta/4, delta/8, 2)]
                pairs = []
                for suffix in suffixes:
                    path = [z, *suffix]
                    old = list(visits(k, path))
                    new = list(visits(k, shift(path, delta)))
                    pairs.append((old, new))
                    for rate in (rho, rho*(1-delta/8), rho**2, rho**3, rho/2):
                        external = [(1/rate, 1)]
                        saving = price(old, external) - price(new, external)
                        self.assertGreaterEqual(saving, -delta**2 - 1e-12)
                        if rate <= rho**2:
                            self.assertGreaterEqual(saving, -1e-12)
                for (a, x), (b, y) in product(pairs, repeat=2):
                    saving = (price(a, b[1:]) - price(x, b[1:]) +
                              price(b, a[1:]) - price(y, a[1:]))
                    self.assertGreaterEqual(saving, (k-1)*rho*delta/3 - 1e-12)

    def test_certified_margins(self):
        archive = Path(__file__).resolve().parents[1] / "audit"
        data = json.loads((archive / "rate-certificates.json").read_text())
        for k, units in enumerate((2713, 1854, 1237), 2):
            paths = data[str(k)]
            bound = price_bound(k, paths, verify(k, paths))
            self.assertGreater(bound, Fraction(units, 10**6))
            self.assertLess(bound, Fraction(units+1, 10**6))
