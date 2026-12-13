"""Audit the visit-rate certificates independently of the proposal solver."""
from decimal import Decimal, localcontext
from fractions import Fraction
import json
from pathlib import Path
import unittest

from audit.verify_rates import CAP, SCALE, STEP, kernel, survival_bounds, verify


class RateTests(unittest.TestCase):
    def test_pairwise_minima_including_ties(self):
        terms = [(2, 3, 6), (3, 4, 8), (4, 9, 0), (1, 8, 9), (2, 9, 10)]
        price = kernel(terms, 9)
        for c in range(1, 10):
            for h in range(21):
                self.assertEqual(price(c, h), sum(w * min(c * y, h * x)
                                                  for w, x, y in terms))

    def test_enclosures(self):
        lo, hi = survival_bounds()
        with localcontext() as ctx:
            ctx.prec = 50
            for i in range(CAP * STEP + 1):
                exact = SCALE * (-Decimal(i) / STEP).exp()
                self.assertLessEqual(lo[i], exact)
                self.assertGreaterEqual(hi[i], exact)

    def test_reject_invalid_mixtures(self):
        n = CAP * STEP
        for paths in ([], [(0, [n])], [(1, [n-1])], [(1, [n, n])], [(-1, [n])]):
            with self.assertRaises(ValueError):
                verify(2, paths)

    def test_manuscript_bounds(self):
        data = Path(__file__).resolve().parents[1] / "audit" / "rate-certificates.json"
        paths = json.loads(data.read_text())
        bounds = [(2899876, 2899939), (3557499, 3557546), (4168191, 4168233)]
        for k, (left, right) in enumerate(bounds, 2):
            low, high = verify(k, paths[str(k)])
            self.assertLess(Fraction(left, 10**6), low)
            self.assertLess(low, high)
            self.assertLess(high, Fraction(right, 10**6))
