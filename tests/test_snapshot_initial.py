"""Independent checks on the initial-rate certificate and visit transfer."""
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
import json
from math import exp
from pathlib import Path
import unittest

from audit.verify_initial import PARAMETERS, exp_minus, margins, tail_energy
from audit.verify_rates import verify
from snapshot_deadlines import allocation


class InitialRateTests(unittest.TestCase):
    def test_exponential_enclosures(self):
        with localcontext() as ctx:
            ctx.prec = 55
            for x in [Fraction(i, 40) for i in range(81)] + [Fraction(1, 1024)]:
                exact = (-Decimal(x.numerator) / x.denominator).exp()
                lo, hi = exp_minus(x)
                self.assertLessEqual(lo, exact)
                self.assertGreaterEqual(hi, exact)

    def test_tail_against_all_ordered_pairs(self):
        visits = [(Fraction(i, 10), Fraction(c, 3))
                  for i, c in [(2, 2), (4, 1), (4, 3), (9, 4)]]
        for i in range(11):
            cut = Fraction(i, 10)
            integral = sum(c*d*max(0, min(r, s)-cut)
                           for (r, c), (s, d) in product(visits, repeat=2))
            self.assertEqual(tail_energy(visits, cut), integral)

    def test_arbitrary_start_and_rate_ties(self):
        delta = 1/1024
        for k, (_, high, left, right, end) in PARAMETERS.items():
            _, z = allocation(k, 0.1)
            rho = exp(-z)
            R, Y = rho * exp(-left/1000), end/100
            gain = exp(-right/1000) * (1-exp(-delta))
            for u in (0, 0.00001):
                for x in (z-0.01, z, z+0.01):
                    r = exp(-u)*(1-exp(-x))/(k-1+x)
                    self.assertGreater(r, high/10**6)
                    # The transfer removes two whole visits and part of a third.
                    old = [x, delta/4, delta/2, 2]
                    new = [x+delta, 2-delta/4]
                    for s in (R/2, R, (R+Y)/2, Y, r, rho):
                        def price(increments):
                            effort = u
                            value = 0
                            for step in increments:
                                value += min(s*(k-1+step), exp(-effort)*(1-exp(-step)))
                                effort += step
                            return value

                        moment = delta*min(s, R) + (gain-delta*R)*max(0, min(s, Y)-R)/(Y-R)
                        self.assertGreaterEqual(price(old)-price(new),
                                                moment-delta*s-1e-13)

    def test_both_certificate_margins(self):
        archive = Path(__file__).resolve().parents[1] / "audit" / "rate-certificates.json"
        data = json.loads(archive.read_text())
        for k in PARAMETERS:
            paths = data[str(k)]
            tail, saving = margins(k, paths, verify(k, paths))
            self.assertGreater(tail, 0)
            self.assertGreater(saving, Fraction(1, 2_000_000))
