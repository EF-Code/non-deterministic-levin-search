import json
from pathlib import Path
from random import Random
import unittest

from audit import order_gap
from audit.verify_paid import check, ledger, verify
from replay.chinook import fixture, fixed, STAGES, METHODS
from replay.curve import curve
from replay.paid import paid_curve, paid_plan


class PaidReplayTests(unittest.TestCase):
    def test_oracle(self):
        self.assertEqual(check(), (191, 1719))

    def test_gap(self):
        for m in (1, 2, 3):
            for a in (2, 3, 10):
                order_gap.check(m, a)
        self.assertEqual(order_gap.targets(3, 10), (175, 184))
        self.assertEqual(order_gap.check(3, 10, read=10), (265, 274))
        for m in range(4, 16):
            order_gap.check(m, 10, exhaustive=False)

    def test_unary_and_wide(self):
        rng = Random(411)
        for j in range(180):
            n = rng.randint(1, 9 if j < 100 else 45)
            tree = [[] for _ in range(n)]
            for v in range(1, n):
                tree[rng.randrange(v)].append(v)
            cost = [0]+[rng.randint(1, 10) for _ in tree[1:]]
            restore = [0]+[rng.randint(0, 20) for _ in tree[1:]]
            zero = [0]*n
            for save in (zero, [0]+[rng.randint(0, 12) for _ in tree[1:]]):
                verify(tree, cost, save, restore, oracle=j < 100)
            self.assertEqual(paid_curve(tree, cost, zero, zero), curve(tree, cost))
        n = 3000
        nodes = [[i+1] for i in range(n-1)]+[[]]
        costs = [0]+[1]*(n-1)
        expensive = [0]+[n]*(n-1)
        for writes in ([0]*n, costs):
            amount, forest = paid_plan(nodes, costs, writes, expensive, 2)
            self.assertEqual(amount, n-1)
            self.assertEqual(ledger(nodes, costs, writes, expensive, 2, forest),
                             (n-1, 0, 0))

    def test_threshold_and_example(self):
        tree = [[1], [2, 3, 4], [], [], []]
        cost = [0, 10, 1, 1, 1]
        restore = [0, 4, 0, 0, 0]
        for fee in range(16):
            save = [0, fee, 0, 0, 0]
            self.assertEqual(paid_curve(tree, cost, save, restore),
                             [33, min(33, 21+fee)])
        data = json.loads(Path('replay/paid-example.json').read_text())
        inputs = [data[k] for k in ('children', 'cost', 'save', 'restore')]
        self.assertEqual(paid_curve(*inputs), [28, 22])
        value, forest = paid_plan(*inputs, 1)
        self.assertEqual(value, 22)
        self.assertEqual(ledger(*inputs, 1, forest), (18, 2, 2))

    def test_bad_charges(self):
        for fees in ([0], [1, 0], [0, -1], [0, 1.1], [0, True]):
            with self.assertRaises(ValueError):
                paid_curve([[1], []], [0, 2], [0, 1], fees)
        with self.assertRaises(ValueError):
            paid_plan([[]], [0], [0], [0], -1)

    def test_archive(self):
        nodes, _, depth = fixture()
        self.assertEqual(max(depth), len(STAGES))
        self.assertEqual(nodes.count([]), 18)
        ones = [0]+[1]*(len(nodes)-1)
        self.assertEqual(ledger(nodes, ones, ones, ones, 1, fixed(nodes)), (42, 3, 15))
        data = json.loads(Path('replay/chinook.json').read_text())
        for backend in ('memory', 'file'):
            trials = data[backend]['trials']
            self.assertEqual(len(trials), 21)
            for trial in trials:
                self.assertTrue(all(trial[name][0] > 0 for name in METHODS))
                inputs = [[trial['prices_ns'][d][i] for d in depth] for i in range(3)]
                _, forest = paid_plan(nodes, *inputs, 2)
                steps, saves, restores = ledger(nodes, ones, ones, ones, 2, forest)
                self.assertEqual(trial['paid'][2:], [steps, saves+restores])
