"""Cross-check the eight-leaf proof against replay and nested inspection sets."""
from fractions import Fraction as F
from itertools import product
import unittest

from audit.verify_eight import (HITS, PAIRS, POLICIES, SHAPE, TYPES, average,
                                ceiling, ideals, shape, verify)
from snapshot_lemma_check import ReplayGraph, first_mask_costs


# All length triples give these exact families at the critical deadlines,
# with a possible additional cross-half pair at the second deadline.
FIRST = {(1, 1, 1), (1, 1, 2), (1, 2, 2)}
SECOND = FIRST | {(1, 2, 3)}
THIRD = SECOND | {(1, 2, 4), (2, 2, 2), (2, 2, 3), (2, 2, 4), (2, 3, 3)}


class EightLeafTests(unittest.TestCase):
    def test_all_deadline_families(self):
        self.assertEqual(len(TYPES), 16)
        self.assertEqual(verify(True), (21, F(33, 37)))
        self.assertEqual(verify(False), (21, F(187, 203)))
        families = {long: ideals(long) for long in POLICIES}
        for x, y, z in product(range(1, 6), repeat=3):
            costs = {t: t[0]*x + t[1]*y + t[2]*z for t in TYPES}
            for b in set(costs.values()):
                family = {t for t in TYPES if costs[t] <= b}
                self.assertIn(family, families[x > z])

    def test_unit_tree_replay(self):
        # Vertex 0 leads to vertex 1, the root of a binary heap.
        tree = [[1]] + [[2*i, 2*i+1] for i in range(1, 8)] + [[] for _ in range(8)]
        costs = dict(first_mask_costs(ReplayGraph(tree, 3)))
        self.assertEqual(costs, {m: bool(m) + sum(shape(m)) for m in range(256)})

    def test_critical_deadlines(self):
        self.assertEqual(list(map(len, PAIRS)), [4, 8, 16])
        for family, masks, weights, value in [
                (FIRST, [3, 5], [1, 2], F(5, 12)),
                (SECOND, [7], [1], F(1, 2)),
                (THIRD, [15, 51, 21], [1, 2, 8], F(15, 22))]:
            payoffs = zip(*(HITS[m] for m in masks))
            self.assertEqual(min(average(row, weights) for row in payoffs), value)
            self.assertTrue({SHAPE[m] for m in masks} <= family)
            self.assertEqual(ceiling(family), value)
        self.assertEqual(ceiling(SECOND | {(2, 2, 2)}), F(1, 2))

    def test_nested_set_inequalities(self):
        # Even allowing partially explored paths, inspected sets must nest.
        def masks(family):
            return [0] + [m for m, t in enumerate(SHAPE) if t in family]

        for long in POLICIES:
            middle = SECOND if long else SECOND | {(2, 2, 2)}
            for first, second, third in product(masks(FIRST), masks(middle), masks(THIRD)):
                if first & ~second or second & ~third:
                    continue
                s1, m1, _ = HITS[first]
                m2, s3 = HITS[second][1], HITS[third][0]
                if long:
                    self.assertLessEqual(2*m2 + s3, F(3, 2))
                else:
                    self.assertLessEqual(s1 + 2*m1 + 4*m2 + 2*s3, F(17, 4))
