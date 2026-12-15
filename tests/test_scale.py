"""Cross-check the scale separation with explicit replay and pair counting."""
from fractions import Fraction as F
from itertools import combinations
from random import Random
import unittest

from audit.verify_scale import ORDERS, TARGET, plan, verify_constants, verify_threshold, verify_prefix
from snapshot_scale import (WeightedReplay, common_order, common_probe, lengths,
                            levels, probe, probe_seven)


class ScaleTests(unittest.TestCase):
    def test_prefix_certificate(self):
        rows = list(verify_prefix())
        self.assertEqual(len(rows), 7)
        self.assertEqual(min(row[3] for row in rows), F(9, 11))
        self.assertEqual(rows[-1][-1], F(13, 2))
        later, joint = verify_constants()
        lo, hi = verify_threshold()
        self.assertGreater(lo, F(74, 100))
        self.assertLess(hi, F(66, 100))
        self.assertGreater(later, TARGET)
        self.assertLess(joint, F(4, 5))

    def test_local_replay_and_hits(self):
        pairs = [[] for _ in range(6)]
        for a, b in combinations(range(64), 2):
            pairs[(a ^ b).bit_length()-1].append((a, b))
        for order in ORDERS:
            sim = WeightedReplay((1, 1, 1, 1, 100, 2000))
            sim.save(0)
            paths = [format(x, '06b') for x in order]
            prices = plan(order)
            for j, path in enumerate(probe_seven(sim, paths), 1):
                self.assertEqual(int(path, 2), order[j-1])
                price, scores = prices[j]
                self.assertEqual(sim.steps, price + 2000*j)
                for group, score in zip(pairs, scores):
                    hits = sum(a in order[:j] or b in order[:j] for a, b in group)
                    self.assertEqual(score, F(32*hits, len(group)))
            self.assertEqual(j, 7)
            self.assertLessEqual(sim.peak, 3)

    def test_same_trace_without_message(self):
        for d in (10, 16):
            for index, exponent in enumerate(levels(d)):
                costs = lengths(d, exponent)
                r = 1 << exponent
                quota = 3*r//5
                sim = WeightedReplay(costs)
                run = list(probe(sim, d, Random(42)))
                self.assertEqual(run, list(probe(WeightedReplay(costs), d, Random(42), index)))
                self.assertEqual(len(run), (1 << d)//r*quota)
                self.assertEqual(len(set(x for x, _ in run)), len(run))
                self.assertLessEqual(sim.peak, 3)
                blocks = set()
                for t, (leaf, work) in enumerate(run, 1):
                    blocks.add(leaf//r)
                    self.assertEqual(len(blocks), (t+quota-1)//quota)
                    other = work - len(blocks)*max(costs) - t*costs[-1]
                    self.assertTrue(0 <= other <= costs[-1]//4)
                for j in [0, 6, 7, quota, len(run)-1]:
                    sim = WeightedReplay(costs, (run[j][0],))
                    self.assertEqual(list(probe(sim, d, Random(42))), run[:j+1])

    def test_common_order(self):
        depth = 16
        expected = list(common_order(depth, 9, Random(314)))
        self.assertEqual(len(set(expected)), 1 << (depth-1))
        for exponent in levels(depth):
            costs = lengths(depth, exponent)
            sim = WeightedReplay(costs)
            trace = list(common_probe(sim, depth, 9, Random(314)))
            self.assertEqual([x for x, _ in trace], expected)
            blocks = set()
            for n, (leaf, work) in enumerate(trace, 1):
                blocks.add(leaf >> exponent)
                self.assertEqual(len(blocks), 1+((n-1) >> (exponent-1)))
                extra = work - len(blocks)*max(costs) - n*costs[-1]
                self.assertTrue(0 <= extra <= costs[-1]//4)
            self.assertEqual(sim.peak, 3)
            sim = WeightedReplay(costs, [expected[256]])
            self.assertEqual(list(common_probe(sim, depth, 9, Random(314))), trace[:257])

    def test_half_quota_pair_bound(self):
        for size in (512, 32768):
            for n in range(7, size//2+1):
                miss = F((size-13)*(size-n)*(size-n-1),
                         size*(size-7)*(size-8))
                self.assertGreaterEqual(size*(1-miss), F(3, 2)*n-1)
                self.assertGreaterEqual(size*(1-miss),
                                        2*(n+1)*(F(3, 4)-F(3, size)))

    def test_separating_deadlines(self):
        # No continuous estimates here. Count collisions with a random
        # marked pair in a common small block for each possible exit rank.
        for r in (512, 1024, 2048):
            big = 64*r
            n = 2*r//3
            big_opt = 2*n - F(n*(n-1), big-1)
            for x in range(r+1):
                small = F(2*x, r) - F(x*(x-1), r*(r-1))
                m = min(n, x)
                large = (2*n - F(m*(m-1), r-1))/big_opt
                self.assertLess(small + F(5, 3)*large, F(8, 3)*F(4, 5))

    def test_profiles_from_leaf_sets(self):
        # Enumerate one concrete set per orbit under binary child swaps.
        from functools import cache
        from audit.verify_scale import profiles

        @cache
        def representatives(h, j):
            if not j:
                return [()]
            if not h:
                return [(0,)] if j == 1 else []
            return [a + tuple(x+2**(h-1) for x in b)
                    for i in range(j//2+1)
                    for a in representatives(h-1, i)
                    for b in representatives(h-1, j-i)
                    if 2*i != j or a <= b]

        for j in range(1, 8):
            found = set()
            for leaves in representatives(6, j):
                paths = [format(x, '06b') for x in leaves]
                work = sum((100 if i == 5 else 1)*len({p[:i] for p in paths})
                           for i in range(1, 6))
                counts = [0]*6
                for x, y in combinations(leaves, 2):
                    counts[(x ^ y).bit_length()-1] += 1
                found.add((work, tuple(counts)))
            self.assertEqual(found, profiles(6, j))
