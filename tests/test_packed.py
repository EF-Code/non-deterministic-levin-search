"""Accounting and exact restoration for truncated undo records."""
from itertools import product
import unittest

from audit.verify_packed import counts
from audit.verify_windows import arithmetic, local_cases
from snapshot_history import family, Oracle, Topology
from snapshot_packed import PackedSearch, trial


class PackedTests(unittest.TestCase):
    def test_fields(self):
        for s, bits, extra in product(range(1, 9), range(1, 12), range(5)):
            oracle = Oracle(Topology([[]]), s, bits)
            log = PackedSearch(oracle, 1, s-1+extra)
            self.assertEqual(len(log.undo), s-1)
            model = 0
            for i in [*range(log.height), *reversed(range(log.height))]:
                word = (i*13+model+7) % (1 << bits)
                start = log.keep*i
                model &= ~(((1 << log.keep)-1) << start)
                model |= (word >> log.guess) << start
                old = log.writes
                log.push(i, word)
                self.assertLessEqual(log.writes-old, 2)
                self.assertEqual(log.prefix(i), (word >> log.guess) << log.guess)
                self.assertEqual(sum(x << (j*bits) for j, x in enumerate(log.undo)), model)
                self.assertTrue(all(0 <= x < 1 << bits for x in log.undo))

    def test_last_guess_and_zero_reply(self):
        for value in range(16):
            oracle = Oracle(Topology([[1], [2], []]), 1, 4)
            oracle._tokens = [(0,), (value,), (0,)]
            log = PackedSearch(oracle, 1, 1)
            log.descend(0, 1)
            self.assertFalse(log.local(1))
            self.assertEqual(log.active, [value])
            self.assertEqual((oracle.calls, log.failures), (4+value, value))

    def test_rejection_cost(self):
        for m, p, padding in product((2, 4, 8), (1, 2, 3), (0, 1)):
            for u in range(m.bit_length()):
                args = m, p, 5, u, padding
                self.assertEqual(trial(*args)[:3], counts(*args))

    def test_marks_and_repeated_words(self):
        nodes, forks = family(4, 2, 2)
        tree = Topology(nodes)
        for i, v in enumerate(tree.leaves):
            oracle = Oracle(tree, 2, 2, v)
            log = PackedSearch(oracle, 2, 3)
            self.assertTrue(log.cover(forks))
            self.assertEqual(oracle.tests, i+1)
            self.assertEqual(tuple(log.active), oracle._tokens[v])

    def test_first_uses_and_rounding(self):
        cases = local_cases(3, 1, 1, 3)
        self.assertGreater(cases['ordered'], 0)
        self.assertGreater(cases['fresh'], 0)
        self.assertEqual(arithmetic(), 498)

    def test_example(self):
        self.assertEqual(trial(256, 1, 32, 2), (8, 249658, 385722, 136619))
