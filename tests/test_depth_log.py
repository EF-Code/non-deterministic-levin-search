"""Depth-dependent omission budgets and local lower bound certificates."""
import unittest
from itertools import product

from audit.verify_depth_log import intervals, traces
from snapshot_depth_log import balanced, exponent_floor, proof_profile, trial
from snapshot_history import family, Oracle, Topology
from snapshot_packed import ProfileSearch


class DepthLogTests(unittest.TestCase):
    def test_integer_root_and_capacity(self):
        for p, s in product((1, 2, 4), (8, 256, 2048, 65536, 10**6)):
            ell = p*s+((p+1)*2*s+1).bit_length()
            for w in (128*(p+1)*ell, 512*(p+1)*ell+3, s*s+128*(p+1)*ell):
                for v in (0, 1, s*s//(w-s), s):
                    z = exponent_floor(s, w, v)

                    def twice_balance(k):
                        return 2*(s+v+k)*(s-k)+k*k-2*(v+k)*w

                    self.assertTrue(z == 0 or twice_balance(z) >= 0)
                    self.assertLess(twice_balance(z+1), 0)
                    u, profile = proof_profile(s, w, v)
                    if u:
                        self.assertEqual(len(profile), s+v+u-1)
                        self.assertLessEqual(sum(w-g for g in profile), (s-1)*w)
                        self.assertTrue(all(g+min(j, u) == s
                                            for j, g in enumerate(profile, 1)))
                    else:
                        self.assertEqual(profile, ())

    def test_memory_deficit(self):
        s, w = 4096, 512*4096
        for v in (0, 2, s):
            previous = s
            for d in range(s):
                z = exponent_floor(s, w, v, d)
                self.assertLessEqual(z, previous)
                previous = z
                remainder = 2*(s*s-(w-s)*v-d*w)
                self.assertTrue(z == 0 or z*(z+2*(w+v)) <= remainder)
                self.assertGreater((z+1)*(z+1+2*(w+v)), remainder)
                u, g = proof_profile(s, w, v, d)
                self.assertLessEqual(sum(w-bits for bits in g), (s-1-d)*w)
                if d >= 8:
                    self.assertEqual((u, g), (0, ()))
        with self.assertRaises(ValueError):
            exponent_floor(s, w, deficit=s)

    def test_best_validation_bound(self):
        for s, w, v in product((2, 3), (1, 2, 3), (0, 1)):
            for u in range(s+1):
                def score(profile):
                    return sum(1 << (g+min(j, u)) for j, g in enumerate(profile, 1))
                actual = balanced(s, w, u, v)
                self.assertEqual(sum(actual), (v+u)*w)
                self.assertEqual(score(actual), min(
                    score(g) for g in product(range(w+1), repeat=s+v+u-1)
                    if sum(g) == (v+u)*w))

    def test_explicit_rollbacks(self):
        for s, w, u, levels in product((2, 3), (3, 5), (1, 2), (1, 2)):
            nodes, forks = family(1 << s, levels, s)
            tree = Topology(nodes)
            oracle = Oracle(tree, s, w)
            profile = balanced(s, w, u)
            search = ProfileSearch(oracle, levels, profile)
            search.cover(forks)
            expected = 0
            stop = tree.depth[tree.leaves[0]]-len(profile)
            for vertex, depth in enumerate(tree.depth):
                if depth > stop:
                    old = oracle._tokens[tree.parent[vertex]][(depth-1) % s]
                    expected += old % (1 << profile[depth-stop-1])
            self.assertEqual(search.failures, expected)
            self.assertEqual(oracle.tests, len(tree.leaves))
            with self.assertRaises(ValueError):
                ProfileSearch(oracle, levels, [0]*s)

    def test_local_certificates(self):
        self.assertEqual(intervals(3), 40320)
        self.assertEqual(set(traces(3, 1, 1, 3)), {'fresh', 'descent', 'tail'})

    def test_comparison(self):
        a, b = (trial(8, 12, 5, uniform=mode) for mode in (True, False))
        self.assertEqual(sum(a[0]), sum(b[0]))
        self.assertEqual((sum(a[2:]), sum(b[2:])), (79523, 69507))
