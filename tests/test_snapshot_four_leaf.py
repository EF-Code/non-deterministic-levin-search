"""Check the deadline and mean formulas without fixing a leaf order."""
from fractions import Fraction
from itertools import permutations, product
import unittest

from snapshot_four_leaf import analyze, four_leaf_tree, histories, maximin, siblings
from snapshot_lemma_check import ReplayGraph, first_mask_costs, four_leaf_deadlines
from snapshot_tradeoff import hard_tree


class FourLeafTests(unittest.TestCase):
    def test_all_ordered_triples(self):
        for a, g, h in product((1, 2, 3), repeat=3):
            graph = ReplayGraph(four_leaf_tree(a, g, h), 1)
            result = histories(graph)
            self.assertEqual(set(result), set(permutations((1, 2, 4, 8), 3)))
            length = a + g + h
            crossing = length + g + h
            for order, triples in result.items():
                if siblings(order[:2]):
                    expected = [(length, length+h, 2*length+h)]
                    if a > g:
                        expected.append((length, crossing, crossing+g+h))
                elif siblings(order[1:]):
                    expected = [(length, crossing, crossing+h)]
                else:
                    # Return to the first half. Keep the common fork or
                    # keep the first local fork and reset for the second leaf.
                    expected = [(length, crossing, crossing+g+h)]
                    if a < g:
                        expected.append((length, 2*length, 2*length+h))
                self.assertEqual(triples, expected, (a, g, h, order))

    def test_independent_minimum_mask_costs(self):
        for slots in range(3):
            graph = ReplayGraph(hard_tree(2, 2), slots)
            times = {}
            for order, triples in histories(graph).items():
                for triple in triples:
                    for i, value in enumerate(triple, 1):
                        mask = sum(order[:i])
                        times[mask] = min(value, times.get(mask, value))
            expected = {m: c for m, c in first_mask_costs(graph) if 1 <= m.bit_count() <= 3}
            self.assertEqual(times, expected)

    def test_hard_tree(self):
        tree = hard_tree(2, 2)
        fraction, mean, opt, constrained = analyze(tree, 1)
        self.assertEqual(fraction, Fraction(15, 16))
        self.assertEqual(mean, Fraction(345, 34))
        for t, _, guarantee in four_leaf_deadlines():
            if t:
                self.assertEqual(opt[t], guarantee)
        self.assertEqual(constrained, {8: mean, 9: mean, 12: Fraction(32, 3),
                                       13: Fraction(41, 4), 16: Fraction(92, 9), 17: mean})
        for slots in (0, 2):
            self.assertEqual(analyze(tree, slots)[0], 1)

    def test_both_sides_of_the_mean_switch(self):
        for a, g, h in [(1, 1, 1), (2, 3, 1), (3, 2, 2), (5, 1, 1), (7, 1, 1)]:
            tree = four_leaf_tree(a, g, h)
            fraction, mean, optimum, costs = analyze(tree, 1)
            length = a + g + h
            crossing = length + g + h
            base = length + Fraction(g+h, 2)
            increment = min(Fraction(h*(a+h), 2*(2*a+2*g+3*h)),
                            Fraction(h*(g+h), 2*(2*g+3*h)))
            self.assertEqual(fraction, Fraction(15, 16))
            self.assertEqual(mean, base + increment)
            self.assertEqual(optimum[crossing], Fraction(5, 6))
            self.assertEqual(costs[crossing], base + Fraction(min(a, g)+h, 6))
            self.assertEqual(costs[crossing+h], base + Fraction(h, 4))

    def test_game_constraints(self):
        payoffs = [(0, 1), (1, 0)]
        self.assertEqual(maximin(payoffs)[0], Fraction(1, 2))
        with self.assertRaises(ValueError):
            maximin(payoffs, [(row, Fraction(2, 3)) for row in payoffs])
