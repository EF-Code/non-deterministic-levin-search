"""Check the fixed-slot policy against small explicit trees."""
import unittest
from math import expm1, log
from random import Random

from snapshot_deadlines import allocation, probe_cost, probe_schedule
from snapshot_tradeoff import Simulator, hard_tree


class DeadlineTests(unittest.TestCase):
    def test_allocation_switches_to_full_coverage(self):
        for slots in range(1, 6):
            fraction, effort = allocation(slots, 0.5)
            self.assertAlmostEqual(fraction * -expm1(-effort), 0.5)
            if slots == 1:
                self.assertEqual(fraction, 1)
            else:
                self.assertLess(fraction, 1)
                self.assertAlmostEqual(expm1(effort) - effort, slots - 1)
            fraction, effort = allocation(slots, 0.99)
            self.assertEqual(fraction, 1)
            self.assertAlmostEqual(effort, log(100))

    def test_selected_groups_receive_the_prescribed_probes(self):
        class Recorder(Simulator):
            def step(self, direction):
                super().step(direction)
                if not self.arity():
                    reached.append(self._active)

        for slots in (1, 2, 3, 4):
            m = 4
            groups = m if slots == 1 else 2
            probes = 5
            tree = hard_tree(m, slots + 1)
            leaves = [i for i, children in enumerate(tree) if not children]
            reached = []
            sim = Recorder(tree, slots)
            probe_schedule(sim, m, slots, groups, probes, Random(31))
            self.assertEqual(sim.steps, probe_cost(m, slots, groups, probes))
            # Leaves are ordered by top group and then by H_2 copy.
            counts = [0] * (m ** (slots - 1))
            block = {leaf: i // (m * m) for i, leaf in enumerate(leaves)}
            for leaf in reached:
                counts[block[leaf]] += 1
            if slots == 1:
                self.assertEqual(counts, [probes])
            else:
                per_group = m ** (slots - 2)
                rows = [counts[i:i + per_group] for i in range(0, len(counts), per_group)]
                self.assertEqual(rows.count([probes] * per_group), groups)
                self.assertEqual(rows.count([0] * per_group), m - groups)
