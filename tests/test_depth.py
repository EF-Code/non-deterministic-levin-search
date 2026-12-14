"""Independent checks for the arbitrary-depth deadline bounds."""
from fractions import Fraction as F
from itertools import combinations, product
import unittest

from audit.verify_depth import PAIRS, hits, verify, work


def group_hits(mask):
    return tuple(F(hits(mask, g), len(g)) for g in PAIRS)


def mask_of(leaves):
    return sum(1 << i for i in leaves)


class DepthTests(unittest.TestCase):
    def test_policy_certificate(self):
        self.assertEqual(verify()[0], F(15, 17))

    def test_two_deadlines(self):
        self.assertEqual([len(g) for g in PAIRS], [8, 16, 32, 64])
        early = mask_of([0, 1, 2])
        late = [mask_of([0, 2, 4]), mask_of([0, 1, 8, 9])]
        self.assertEqual(work(early), 16)
        self.assertEqual([work(m) for m in late], [23, 20])
        self.assertEqual(min(group_hits(early)), F(1, 4))
        mix = [(4*x+y)/5 for x, y in zip(*map(group_hits, late))]
        self.assertEqual(min(mix), F(7, 20))
        # Check the combined upper bound on every nested pair, even if
        # the search can retain all internal positions.
        short = [m for m in range(1 << 16) if work(m) <= 16]
        for m in range(1 << 16):
            if work(m) <= 23:
                middle = max(hits(a, PAIRS[1]) for a in short if not a & ~m)
                self.assertLessEqual(2*F(middle, 16) + group_hits(m)[0], F(3, 4))

    def test_block_policy_on_eight_leaves(self):
        # Independently average over XOR translations of the chosen block
        # prefix and over all choices of one leaf per selected block.
        for s in range(1, 9):
            r = 1 << (s-1).bit_length()
            count = 8 // r
            for j in range(1, count+1):
                probes = [mask_of((start ^ i) * r + leaf
                                  for i, leaf in enumerate(choices))
                          for start in range(count)
                          for choices in product(range(r), repeat=j)]
                for marks in combinations(range(8), s):
                    mask = mask_of(marks)
                    probability = F(hits(mask, probes), len(probes))
                    bound = F(j, count) * (1 - F(r-1, r)**s)
                    self.assertGreaterEqual(probability, bound)

    def test_first_block_costs(self):
        # Exhaustively minimize the cost of j probes in distinct blocks
        # for heterogeneous level lengths, comparing to lexicographic order.
        for r in (1, 2, 4, 8, 16):
            for j in range(1, 16//r + 1):
                costs = (work(mask_of(i*r for i in blocks))
                         for blocks in combinations(range(16//r), j))
                self.assertEqual(min(costs), work(mask_of(i*r for i in range(j))))

    def test_simulated_prefixes(self):
        from random import Random
        from snapshot_blocks import block_probes
        from snapshot_tradeoff import Simulator, hard_tree

        for depth in range(1, 6):
            tree = hard_tree(2, depth)
            for marks in range(1, 2**depth + 1):
                levels = depth - (marks-1).bit_length()
                sim = Simulator(tree, levels)
                probes = list(block_probes(sim, depth, marks, Random(19)))
                blocks = {leaf >> (depth-levels) for leaf, _ in probes}
                self.assertEqual(blocks, set(range(2**levels)))
                for j, (_, time) in enumerate(probes, 1):
                    expected = 2**depth
                    for i in range(1, depth+1):
                        size = 2**max(0, levels-i)
                        length = 1 + (2**(depth-i) if i < depth else 0)
                        expected += length * ((j+size-1)//size)
                    self.assertEqual(time, expected)
