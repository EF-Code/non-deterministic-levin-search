"""Check box search against every short inspection sequence, including returns."""
import unittest
from math import exp, expm1

from snapshot_deadlines import allocation
from snapshot_switch_search import best_hit, deadline_ticks


def enumerate_hits(m, slots, horizon):
    hits = [0.0] * (horizon + 1)
    counts = [0] * m

    def visit(last, cost):
        hit = sum(1 - exp(-n / m) for n in counts) / m
        hits[cost] = max(hits[cost], hit)
        for box in range(m):
            arrival = cost + 1 + (box != last) * (slots - 1) * m
            if arrival <= horizon:
                counts[box] += 1
                visit(box, arrival)
                counts[box] -= 1

    visit(None, 0)
    for i in range(1, len(hits)):
        hits[i] = max(hits[i], hits[i - 1])
    return hits


class SwitchSearchTests(unittest.TestCase):
    def test_all_sequences(self):
        for m in (2, 3, 4):
            for slots in (2, 3):
                for ticks, hit in enumerate(enumerate_hits(m, slots, 21)):
                    self.assertAlmostEqual(best_hit(m, slots, ticks), hit)

    def test_first_feasible_tick_and_rounding_bound(self):
        for slots in (2, 3, 4):
            for target in (0.2, -expm1(-1), 0.95):
                fraction, effort = allocation(slots, target)
                limit = fraction * (slots - 1 + effort)
                for m in (4, 16, 256):
                    ticks = deadline_ticks(m, slots, target)
                    self.assertLess(best_hit(m, slots, ticks - 1), target)
                    self.assertGreaterEqual(best_hit(m, slots, ticks), target)
                    self.assertGreaterEqual(ticks / m**2, limit - 1e-12)
                    self.assertLessEqual(ticks / m**2, (fraction + 1/m) *
                                         (slots - 1 + effort + 1/m))
