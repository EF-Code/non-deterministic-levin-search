"""Audit the two ranges, the public comparison and a weighted deadline test."""
from fractions import Fraction as F
from itertools import islice, product, permutations
from random import Random
import unittest

from audit.verify_threshold import verify_comparison, verify_power, verify_shift
from snapshot_scale import common_order, common_probe, levels, lengths, WeightedReplay
from snapshot_threshold import (PublicTest, comparison_quotas, interval_quotas,
                                parameters, public_test, shifted,
                                SharedMode, send_bit, receive, choose_mode)


class ThresholdTests(unittest.TestCase):
    def test_constants(self):
        verify_power()
        verify_comparison()
        verify_shift()

    def test_same_order_all_scales(self):
        d = 16
        for positive in (False, True):
            order = list(common_order(d, 9, Random(17), shifted(512, positive)))
            self.assertEqual(len(set(order)), 32768+(6 if positive else -6))
            for exp in levels(d):
                costs = lengths(d, exp)
                sim = WeightedReplay(costs)
                run = list(common_probe(sim, d, 9, Random(17), shifted(512, positive)))
                self.assertEqual([leaf for leaf, _ in run], order)
                self.assertEqual(sim.peak, 3)
                for t, (leaf, steps) in enumerate(run, 1):
                    entries = max(1, 1+((t-1-(6 if positive else -6)) >> (exp-1)))
                    residual = steps-t*costs[-1]-entries*max(costs)
                    self.assertTrue(0 <= residual <= costs[-1]//4)
                for i in (0, 6, 249, 261, len(run)-1):
                    sim = WeightedReplay(costs, [order[i]])
                    self.assertEqual(list(common_probe(sim, d, 9, Random(17),
                                                       shifted(512, positive))), run[:i+1])

    def test_interval_mixture(self):
        class Coins:
            def __init__(self, *outcomes):
                self.outcomes = iter(outcomes)

            def randrange(self, size):
                value = next(self.outcomes)
                if not 0 <= value < size:
                    raise ValueError('bad coin')
                return value
        for coins, quotas in [((0,), [512, 512]), ((1, 32), [262, 256]),
                              ((2**22-1, 33), [250, 256])]:
            q = interval_quotas(9, 15, Coins(*coins))
            self.assertEqual(list(islice(q, 2)), quotas)
        sim = WeightedReplay(lengths(10, 9))
        run = list(common_probe(sim, 10, 9, Random(31), interval_quotas(9, 9, Coins(0))))
        self.assertEqual(len(set(x for x, _ in run)), 1024)

    def test_all_coin_outcomes(self):
        # One tested bit is reused for the whole list of threshold queries.
        width = 4
        for a, b in product(range(8), repeat=2):
            total = F(0)
            for shift in range(width):
                masks = 1 << (width-shift-1)
                signs = 0
                for orientation, mask, sender, receiver in product(
                        (0, 1), range(masks), (-1, 1), (-1, 1)):
                    test = PublicTest(shift, orientation, mask)
                    signs += test.predict(test.send(a, sender), b, receiver)
                total += F(signs, width*8*masks)
            self.assertEqual(total, F(1 if a <= b else -1, 2*width))

    def test_modes(self):
        depth = 64
        self.assertEqual(choose_mode(10, Random(1)).guess, 9)
        for guess in (9, 15):
            mode = SharedMode(guess=guess)
            for x in (9, 15, 45):
                bit = send_bit(x, mode, Random(3))
                g, quotas = receive(depth, mode, bit, Random(1))
                if guess == x:
                    self.assertEqual((g, next(quotas)), (x, 3*(1 << x)//5))
                else:
                    self.assertEqual(g, 9)
                    self.assertIn(next(quotas), (250, 262, 512))
        width, group_log = parameters(depth)
        mode = SharedMode(test=public_test(width, Random(15)))
        g, quotas = receive(depth, mode, send_bit(45, mode, Random(7)), Random(1))
        self.assertEqual(g, group_log)
        self.assertGreater(next(quotas), 7)
        # The message may select a group larger than the block.
        # Re-enter blocks as needed while preserving the prescribed order.
        sim = WeightedReplay(lengths(depth, 9))
        run = list(islice(common_probe(sim, depth, g, Random(13), quotas), 20))
        self.assertEqual(len(run), 20)
        self.assertLessEqual(sim.peak, 3)

    def test_public_receiver(self):
        for depth in (64, 128, 4096, 100000):
            width, exponent = parameters(depth)
            self.assertLess(2*depth+7, 2**width)
            size = 1 << exponent
            self.assertGreaterEqual(size, (2*width)**2*2**20)
            test = public_test(width, Random(depth))
            q = comparison_quotas(exponent, width, test, test.send(exponent, 1), Random(1))
            for count in islice(q, 40):
                self.assertEqual(abs(count-size//2)*256*width, size)

    def test_weighted_inverse_on_small_permutations(self):
        # Pair prior in a common block. Express the weighted left side
        # directly as the sum of score increments for each new leaf.
        for order in permutations(range(6)):
            seen, blocks = set(), set()
            alpha = 1.25
            left = 0
            for n, leaf in enumerate(order, 1):
                blocks.add(leaf//3)
                before = sum(x//3 == leaf//3 for x in seen)
                seen.add(leaf)
                dh = 2-before
                left += dh*(2*(1/(alpha*n))**(4/3) +
                            min(1, (2/(alpha**2*3*len(blocks)))**(4/3)))
            right = 3*(1.5+4.5*(1-(1.5/6)**(1/3)))
            self.assertLessEqual(left, right)
