"""Finite checks independent of the counting and lower-bound proofs."""
import unittest
from functools import lru_cache

from snapshot_tradeoff import Simulator, costs, hard_tree, optimal_cover, search_phase


@lru_cache(None)
def shapes(size):
    if size == 1:
        return [()]
    unary = [(child,) for child in shapes(size - 1)]
    binary = [(left, right) for n in range(1, size - 1)
              for left in shapes(n) for right in shapes(size - 1 - n)]
    return unary + binary


def number(shape):
    nodes = []

    def add(children):
        index = len(nodes)
        nodes.append([])
        for subtree in children:
            nodes[index].append(add(subtree))
        return index

    add(shape)
    return nodes


class TradeoffTests(unittest.TestCase):
    def test_all_small_thresholds_and_goals(self):
        for size in range(1, 8):
            for shape in shapes(size):
                tree = number(shape)
                priority = costs(tree)
                for budget in range(1, max(priority) + 1):
                    edges = sum(c <= budget for c in priority) - 1
                    for slots in range(3):
                        height = budget.bit_length() - 1
                        width = (height + slots) // (slots + 1)
                        for goal in [None, *range(size)]:
                            sim = Simulator(tree, slots, goal)
                            found = search_phase(sim, budget, slots)
                            self.assertEqual(found, goal is not None and priority[goal] <= budget)
                            self.assertLessEqual(sim.steps, (1 << width) * edges)

    def test_families_and_legal_alternative_schedules(self):
        for m, levels in [(2, 1), (4, 1), (2, 2), (4, 2), (2, 3)]:
            tree = hard_tree(m, levels)
            slots = levels - 1
            leaves = [i for i, children in enumerate(tree) if not children]
            self.assertEqual(len(leaves), m ** levels)
            priority = costs(tree)
            self.assertEqual({priority[i] for i in leaves}, {(levels + 2) * m ** levels - 1})
            sim = Simulator(tree, slots)
            self.assertFalse(search_phase(sim, max(priority), slots))
            if len(tree) <= 17:
                optimum = optimal_cover(tree, slots)
                self.assertLessEqual(m ** (levels + 1), optimum)
                self.assertLessEqual(optimum, sim.steps)
                for j in range(1, len(leaves)):
                    self.assertGreaterEqual(optimal_cover(tree, slots, j), m * j)

    def test_oracle_with_and_without_a_checkpoint(self):
        # Save the end of the stem, then move the snapshot into the
        # final subtree. Only one fork edge needs a second traversal.
        tree = hard_tree(4, 1)
        self.assertEqual(optimal_cover(tree, 0), 24)
        self.assertEqual(optimal_cover(tree, 1), 11)
        self.assertEqual(optimal_cover([[1], [2], []], 0), 2)

    def test_vm_cost_threshold_against_best_first_search(self):
        from first_witness_study import echo_program
        from snapshot_vm_study import VMReplay
        from tree_search import search

        program = echo_program(3, 3)
        for value in range(8):
            target = format(value, '03b')
            cost = search(target, program=program)['goal_priority']
            for slots in range(3):
                sim = VMReplay(program, target, slots)
                self.assertFalse(search_phase(sim, cost - 1, slots))
                self.assertTrue(search_phase(sim, cost, slots))
                self.assertEqual(''.join(sim.machine.output), target)
                self.assertTrue(all(payload is None for payload in sim.saved))
