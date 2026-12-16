"""Check the parity certificate against direct comparisons and actual replay."""
from collections import Counter
from fractions import Fraction
from itertools import islice, product
from random import Random
import unittest

from audit.verify_seeds import certify, parity_sums, worst_tail
from snapshot_scale import WeightedReplay, common_probe, lengths
from snapshot_seeds import SeedTable, candidate, occasional_mode
from snapshot_threshold import parameters, receive, send_bit


class SeedBudgetTests(unittest.TestCase):
    def test_example(self):
        table = candidate(524284, 1024)
        self.assertEqual(certify(table), (470, 452477))
        self.assertEqual(table.public_bits, 23)
        self.assertEqual(len(table.rows), 20)

    def test_parity_counts(self):
        for bits in range(6):
            row = [x % (1 << bits) for x in (1, 4, 3, 4, 0, 9, 21)]
            self.assertEqual(parity_sums(row, bits),
                             [sum((-1)**((mask & x).bit_count()) for mask in row)
                              for x in range(1 << bits)])

    def test_all_comparisons(self):
        # A nonzero tail exercises the approximation. Directly average
        # sender and receiver private signs at every comparison seed.
        table = candidate(40, 32)
        width, _ = parameters(table.depth)
        tests = [table.select(i).test for i in
                 range(0, 1 << table.public_bits, table.mode_count)]
        top = 1 << (len(table.rows)-1)
        # Group tests by the two inputs' private-coin averaged signs.
        send = [[t.send(x, 1)+t.send(x, -1) for t in tests] for x in range(top)]
        predict = [[t.predict(1, y, 1)+t.predict(1, y, -1) for t in tests] for y in range(top)]
        worst = 0
        for x, y in product(range(top), repeat=2):
            total = sum(a*b for a, b in zip(send[x], predict[y]))//4
            target = (1 if x <= y else -1)*len(tests)//(2*width)
            worst = max(worst, abs(total-target))
        self.assertEqual(worst, worst_tail(table.rows)[0])
        self.assertGreater(worst, 0)

    def test_public_mode_counts(self):
        table = candidate(1024, 256)
        certify(table)
        counts = Counter(table.select(i).guess for i in range(table.mode_count))
        self.assertEqual(counts[None], 1)
        self.assertTrue(all(counts[x] >= 31 for x in table.small))
        with self.assertRaises(ValueError):
            table.select(1 << table.public_bits)
        with self.assertRaises(ValueError):
            SeedTable(40, ((0,),))
        with self.assertRaises(ValueError):
            certify(candidate(128, 1))

    def test_expected_flips(self):
        table = candidate(1024, 256)
        bits = table.public_bits
        cap = (bits-1).bit_length()

        class Tape:
            def __init__(self, zeros):
                self.zeros = zeros
                self.cost = 0

            def getrandbits(self, n):
                self.cost += n
                return int(n == 1 and self.cost > self.zeros)

        mean = 0
        for zeros in range(cap+1):
            tape = Tape(zeros)
            mode = occasional_mode(table, tape)
            self.assertEqual(mode is None, zeros < cap)
            mean += Fraction(tape.cost, 1 << min(zeros+1, cap))
        self.assertLessEqual(mean, 3)
        self.assertGreaterEqual(Fraction(1, 1 << cap), Fraction(1, 2*bits))

    def test_seeded_replay(self):
        d = 40
        table = candidate(d, 128)
        certify(table)
        for seed, exponent in [(0, 9), (0, 33), (1, 9), (1, 33)]:
            mode = table.select(seed)
            bit = send_bit(exponent, mode, Random(5))
            group, quotas = receive(d, mode, bit, Random(7))
            sim = WeightedReplay(lengths(d, exponent))
            run = list(islice(common_probe(sim, d, group, Random(8), quotas), 24))
            self.assertEqual(len(set(x for x, _ in run)), 24)
            self.assertLessEqual(sim.peak, 3)
            stopped = WeightedReplay(lengths(d, exponent), [run[19][0]])
            group, quotas = receive(d, mode, bit, Random(7))
            self.assertEqual(list(common_probe(stopped, d, group, Random(8), quotas)), run[:20])
