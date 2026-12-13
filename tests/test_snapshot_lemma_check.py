"""Compare finite first-inspection profiles with the original single-rank oracle."""
import unittest
from fractions import Fraction
from math import comb

from snapshot_lemma_check import (ReplayGraph, check_block_counts, deadline_bounds,
                                  four_leaf_deadlines, minimum_costs)
from snapshot_tradeoff import hard_tree, optimal_cover


class LemmaCheckTests(unittest.TestCase):
    def test_cross_check_every_rank(self):
        for tree in ([[]], [[1], [2], []], [[1, 2], [3, 4], [], [], []], hard_tree(2, 2)):
            leaves = sum(not children for children in tree)
            for slots in range(3):
                expected = [optimal_cover(tree, slots, j) for j in range(leaves + 1)]
                self.assertEqual(minimum_costs(ReplayGraph(tree, slots)), expected)

    def test_latency_charges_the_step_reaching_a_leaf(self):
        # A length-one branch and a length-two branch, no slots. Visiting
        # the nearer leaf first gives hit times 1 and 3, the minimum sum.
        tree = [[1, 2], [], [3], []]
        self.assertEqual(minimum_costs(ReplayGraph(tree, 0), marks=1)[-1], 4)
        self.assertEqual(minimum_costs(ReplayGraph([[]], 0), marks=1), [0, 0])

    def test_separate_rank_minima_are_incompatible(self):
        graph = ReplayGraph(hard_tree(2, 2), 1)
        self.assertEqual(minimum_costs(graph), [0, 8, 9, 13, 17])
        self.assertEqual(minimum_costs(graph, marks=1)[-1], 52)

    def test_multiple_marks_use_the_surviving_placements(self):
        # Three leaves in a star-shaped forked tree. The order shallow,
        # then either deep leaf, gives first-hit times 1, 1, and 3 for
        # the three equally likely pairs of marks with no checkpoints.
        tree = [[1, 2], [], [3, 4], [], []]
        graph = ReplayGraph(tree, 0)
        self.assertEqual(minimum_costs(graph, marks=2)[-1], 5)
        self.assertEqual(minimum_costs(graph, marks=3)[-1], 1)

    def test_four_leaf_deadline_values(self):
        half, five_sixths = Fraction(1, 2), Fraction(5, 6)
        self.assertEqual(list(four_leaf_deadlines()), [
            (0, 0, 0), (8, half, half), (9, five_sixths, half),
            (12, five_sixths, five_sixths), (13, 1, 1), (17, 1, 1),
        ])

    def test_deadline_bounds_enclose_the_exact_four_leaf_game(self):
        self.assertEqual(check_block_counts(2), 16)
        values = list(four_leaf_deadlines())
        for budget in range(9, 19):
            _, uniform, worst = max(row for row in values if row[0] <= budget)
            u_low, u_high, w_low, w_high = deadline_bounds(2, budget - 9)
            self.assertLessEqual(u_low, uniform)
            self.assertLessEqual(uniform, u_high)
            self.assertLessEqual(w_low, worst)
            self.assertLessEqual(worst, w_high)

    def test_deadline_bounds_use_distinct_blocks_and_probes(self):
        # m=16, B=340+256. The hider marks four out of 64 blocks.
        # At most 25 blocks can be reached, and 14 separate probes fit.
        u_low, u_high, w_low, w_high = deadline_bounds(16, 256)
        self.assertEqual(w_high, 1 - Fraction(comb(39, 4), comb(64, 4)))
        for inspected, probability in ((26, u_low), (37, u_high), (14, w_low)):
            self.assertEqual(probability, 1 - Fraction(comb(256 - inspected, 16), comb(256, 16)))

    def test_one_schedule_meets_the_prefix_bound(self):
        from snapshot_lemma_check import lexicographic_hit_times

        for m, depth in ((2, 1), (4, 2), (2, 3), (4, 4)):
            for j, work in enumerate(lexicographic_hit_times(m, depth), 1):
                # Each fork costs at most log2(m) moves per leaf. A level-r
                # stem above the bottom is paid once per block of m**r leaves.
                fork_steps = j * depth * (m.bit_length() - 1)
                stem_steps = j * m
                for r in range(2, depth + 1):
                    leaves_in_block = m ** r
                    blocks = (j + leaves_in_block - 1) // leaves_in_block
                    stem_steps += blocks * leaves_in_block
                self.assertLessEqual(work, fork_steps + stem_steps)

    def test_schedule_inspects_each_leaf_in_order(self):
        from unittest.mock import patch
        from snapshot_lemma_check import lexicographic_hit_times
        from snapshot_tradeoff import Simulator

        tree = hard_tree(2, 3)
        reached = []

        class ObservedSimulator(Simulator):
            def step(self, direction):
                super().step(direction)
                if self.arity() == 0:
                    reached.append(self._active)

        def leaves(v):
            if not tree[v]:
                yield v
            for child in tree[v]:
                yield from leaves(child)

        with patch('snapshot_lemma_check.Simulator', ObservedSimulator):
            lexicographic_hit_times(2, 3)
        self.assertEqual(reached, list(leaves(0)))
