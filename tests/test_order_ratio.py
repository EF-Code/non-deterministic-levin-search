import csv
from fractions import Fraction
import unittest

from audit.order_gap import example
from audit.order_ratio import bounds, instance, lift, sample, small, verify
from audit.verify_replay import shortest
from replay.ordered import ordered_plan


class OrderRatioTests(unittest.TestCase):
    def test_one_slot_exact_family(self):
        small()
        for m in range(1, 7):
            for h in (2, 3, 6):
                for p, q in ((1, 1), (3, 2), (10, 1)):
                    inputs, _ = instance(m, h, 5, p, q)
                    opt, ordered, extra = verify(inputs, 1)
                    d, u = bounds(m, h, 5, p, q)
                    self.assertEqual(opt, u)
                    self.assertLessEqual(d, ordered)
                    self.assertLessEqual(ordered, u+extra)
                    if m % 2 == 0:
                        self.assertEqual(ordered, d)

    def test_finite_ratios(self):
        self.assertEqual(bounds(32, 32, 100), (166624, 118624))
        for k in (1, 2, 3, 4):
            for p in (1, 2, 10):
                d, u = bounds(10000, 10000, 10000, p, slots=k, copies=10000)
                ratio = Fraction(d, u)
                limit = 1+Fraction(p, 2)
                self.assertLess(ratio, limit)
                self.assertGreater(ratio, limit-Fraction(1, 20))

    def test_approximation_can_be_strict(self):
        inputs = example(3, 10)[:4]
        best, ordered, extra = verify(inputs, 1)
        self.assertEqual((best, ordered, extra), (175, 185, 10))
        self.assertGreater(ordered, 184)

    def test_mixed_trees(self):
        self.assertEqual(sample(100), 300)
        for n in (0, 1, 2, 3, 4, 5):
            nodes = [[i+1] for i in range(n)]+[[]]
            free = [0]*(n+1)
            cost = [0]+[1]*n
            self.assertEqual(verify((nodes, cost, free, free), 1), (n, n, 0))

    def test_nested_copies(self):
        # One-slot tree with a parent and two competing pairs.
        # Two copies share one new stem when a second slot is available.
        nodes = [[1], [2, 5], [3, 4], [], [], [6, 7], [], []]
        cost = [0, 4, 5, 1, 1, 5, 1, 1]
        fee = [0]+[2]*7
        d = shortest(nodes, cost, 1, fee, [0]*8, (24, 192))
        self.assertEqual(d, 26)
        inputs = lift((nodes, cost, fee, [0]*8), d, 2)
        best, ordered, _ = verify(inputs, 2)
        self.assertGreaterEqual(best, 2*d)
        self.assertEqual(best, shortest(*inputs[:2], 2, *inputs[2:]))
        self.assertLessEqual(ordered, 3*d+2)

    def test_lift_strict_gap(self):
        base, _ = instance(3, 2, 6)
        inputs = lift(base, bounds(3, 2, 6)[0], 32)
        d, u = bounds(3, 2, 6, slots=2, copies=32)
        best, work, _ = verify(inputs, 2)
        self.assertLessEqual(best, u)
        self.assertLess(u, d)
        self.assertLessEqual(d, work)

    def test_deep_conversion(self):
        n = 2200
        tree = [[i+1] for i in range(n)]+[[n+1, n+2], [], []]
        cost = [0]+[1]*(n+2)
        free = [0]*(n+3)
        self.assertEqual(ordered_plan(tree, cost, free, free, 1)[:3],
                         (n+2, n+2, 0))

    def test_trace_archive(self):
        with open('replay/order-traces.csv') as src:
            rows = list(csv.DictReader(src))
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({(r['trace'], r['MB_per_s'], r['slots']) for r in rows}), 48)
        self.assertTrue(all(r['minimum_ns'] == r['ordered_ns'] and
                            r['extra_bound_ns'] == '0' for r in rows))
