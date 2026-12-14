"""Cross-check the fractional prefix and the high-target continuation."""
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import permutations
import json
from pathlib import Path
import unittest

from audit.verify_profile import constrained_mean, outward, profile_bounds, ranked_hit
from audit.verify_rates import verify


class ProfileTests(unittest.TestCase):
    def test_order_against_all_prefixes(self):
        visits = [(2, 3), (4, 6), (7, 2), (5, 8)]

        def run(order, budget):
            hit = 0
            for cost, mass in order:
                used = min(budget, cost)
                hit += mass * Fraction(used, cost)
                budget -= used
            return hit

        for budget in range(21):
            self.assertEqual(ranked_hit(visits, budget),
                             max(run(order, budget) for order in permutations(visits)))

    def test_below_threshold(self):
        with self.assertRaises(ValueError):
            constrained_mean(2, (2, 3), effort=1)

    def test_sweep_then_continuation(self):
        # Sum all first-hit buckets for a random permutation of m equal visits.
        # Choose a synthetic post-stem continuation mean of 2.
        lo, hi = constrained_mean(2, (3, 3))
        for m in (2, 8, 64):
            with localcontext() as context:
                context.prec = 45
                miss = Fraction(Decimal(-3).exp())
            cost = 1 + miss * (4 + 2)
            for j in range(m):
                cost += (1 - miss) / m * Fraction(4 * (2*j + 1), 2*m)
            self.assertLess(lo, cost)
            self.assertLess(cost, hi)

    def test_reported_intervals(self):
        data = Path(__file__).resolve().parents[1] / "audit" / "rate-certificates.json"
        paths = json.loads(data.read_text())
        rows = [
            ("(0.905755, 0.912168)", "(3.194163, 3.194167)"),
            ("(0.909718, 0.914494)", "(3.751798, 3.751801)"),
            ("(0.919273, 0.923343)", "(4.307096, 4.307099)"),
        ]
        for k, (hit, cost) in enumerate(rows, 2):
            mean = verify(k, paths[str(k)])
            self.assertEqual(outward(profile_bounds(k, paths[str(k)], k + 2, mean)), hit)
            self.assertEqual(outward(constrained_mean(k, mean)), cost)
