"""Check the early-deadline calculation, including the two-class normalization."""
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import json
import unittest
from unittest.mock import patch

from audit import verify_rates
from audit.verify_early import half_sweep, interval, root, turning_points


class EarlyTests(unittest.TestCase):
    @patch.object(verify_rates, "STEP", 4)
    @patch.object(verify_rates, "CAP", 3)
    def test_identical_classes_match_one_class(self):
        paths = [(2, [4, 12]), (1, [7, 12])]
        both = [(w, path, path) for w, path in paths]
        unit = verify_rates.SCALE
        self.assertEqual(verify_rates.verify(2, paths),
                         verify_rates.verify(2, both, (unit, unit)))
        with self.assertRaises(ValueError):
            verify_rates.verify(2, paths, (unit, unit))

    @patch.object(verify_rates, "STEP", 4)
    @patch.object(verify_rates, "CAP", 3)
    def test_zero_residual_quarters_pair_cost(self):
        base = verify_rates.verify(2, [(1, [4, 12])])
        scaled = verify_rates.verify(2, [(1, [4, 12], [2, 12])], (0, 0))
        # Only the fresh-fresh quarter of ordered pairs contributes.
        self.assertEqual(scaled[0] - 1, (base[0] - 1) / 4)
        _, hi = verify_rates.survival_bounds()
        tail = Fraction(hi[-1] * (3 + 12 + 4), verify_rates.SCALE)
        self.assertEqual(scaled[1] - 1 - tail, (base[1] - 1 - tail) / 4)

    def test_root_brackets(self):
        with localcontext() as ctx:
            ctx.prec = 50
            for offset in (2, Fraction(11, 4), 4, 10):
                a, b = root(offset)
                x, y = (Decimal(r.numerator) / r.denominator for r in (a, b))
                self.assertLess(Fraction(x.exp() - x), offset)
                self.assertGreater(Fraction(y.exp() - y), offset)
                self.assertLess(b - a, Fraction(1, 10**15))

    def test_reported_turns_and_half_sweeps(self):
        archive = Path(__file__).resolve().parents[1] / "audit"
        half = json.loads((archive / "half-certificates.json").read_text())
        full = json.loads((archive / "rate-certificates.json").read_text())
        expected = ["(2.919598, 2.919634)", "(3.579683, 3.579708)", "(4.191338, 4.191362)"]
        for k, bounds in enumerate(expected, 2):
            mean = verify_rates.verify(k, full[str(k)])
            sweep = half_sweep(k, half[str(k)])
            peak, trough = turning_points(k, mean)
            self.assertEqual(interval(sweep), bounds)
            self.assertLess(mean[1], sweep[0])
            self.assertLess(sweep[1], peak[2][0])
            self.assertLess(peak[0][1], trough[0][0])
            self.assertLess(peak[1][1], trough[1][0])
            self.assertGreater(peak[2][0], trough[2][1])
            self.assertLess(mean[1], trough[2][0])
