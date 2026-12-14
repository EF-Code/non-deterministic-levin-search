"""Independent checks of the advice policies and weighted upper bounds."""
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from itertools import product
from random import Random
import unittest

from audit import verify_sixteen as cert
from audit.verify_depth import PAIRS, hits
from snapshot_advice import inspect, message, sample_order
from snapshot_tradeoff import Simulator, hard_tree


def orbit(mask, depth=4):
    """Unordered pairs of child orbits identify equivalent sets."""
    if not depth:
        return mask
    width = 2**(depth-1)
    return tuple(sorted((orbit(mask >> width, depth-1),
                         orbit(mask % (1 << width), depth-1))))


def cost(mask, lengths):
    paths = [format(i, '04b') for i in range(16) if mask >> i & 1]
    return sum(w * len({p[:d] for p in paths}) for d, w in enumerate(lengths, 1))


def hit(mask):
    return [Fraction(hits(mask, g), len(g)) for g in PAIRS]


def quotient():
    # Breadth-first construction from one representative per orbit.
    todo = [0]
    seen = {orbit(0): 0}
    successors = {}
    for m in todo:
        successors[m] = set()
        for i in range(16):
            if not m >> i & 1:
                dest = m | (1 << i)
                key = orbit(dest)
                if key not in seen:
                    seen[key] = dest
                    todo.append(dest)
                successors[m].add(seen[key])
    return successors


def crossing_bound(rows, graph):
    """Reverse recurrence. Pay the whole score when an edge crosses a deadline."""
    baseline = Fraction()
    prizes = {m: [Fraction() for _ in range(4)] for m in graph}
    for lengths, budget, tests, weights in rows:
        search = [Fraction()]*4
        for word, w in tests.items():
            mask = sum(1 << int(h, 16) for h in word)
            if cost(mask, lengths) > budget:
                raise ValueError(word)
            search = [x + w*y for x, y in zip(search, hit(mask))]
        baseline += min(search)*sum(weights)/sum(tests.values())
        for m in graph:
            if cost(m, lengths) <= budget:
                prizes[m] = [x+y for x, y in zip(prizes[m], weights)]
    future = {}
    for m in reversed(graph):
        h = hit(m)
        future[m] = max((future[t] + sum(x*(a-b) for x, a, b in zip(h, prizes[m], prizes[t]))
                         for t in graph[m]), default=Fraction())
    return future[0] / baseline


class SixteenTests(unittest.TestCase):
    def test_certificate(self):
        with redirect_stdout(StringIO()):
            cert.verify()

    def test_independent_upper(self):
        graph = quotient()
        self.assertEqual(len(graph), 231)
        data = cert.load()
        fixed, known = cert.upper_rows(data)
        self.assertEqual(crossing_bound(fixed, graph), cert.FIXED)
        self.assertEqual(crossing_bound(known, graph), cert.KNOWN)
        for rows in data['pairs']:
            self.assertLess(crossing_bound(rows, graph), cert.ONE_BIT_CEILING)

    def test_all_orders_in_simulator(self):
        tree = hard_tree(2, 4)
        for entry in cert.load()['menu'].values():
            for word in entry['orders']:
                sim = Simulator(tree, 8)
                probes = list(inspect(sim, (int(h, 16) for h in word)))
                self.assertEqual(len(probes), 16)
                mask = 0
                for leaf, steps in probes:
                    mask |= 1 << leaf
                    self.assertEqual(steps, 16 + cost(mask, (9, 5, 3, 1)))

    def test_selection_and_ties(self):
        shapes = set(map(cert.shape, quotient()))
        families = {k: set(cert.families(shapes, rays)) for k, rays in cert.cones()}
        messages = set()
        for lengths in product(range(1, 6), repeat=4):
            code = message(lengths, 2)
            messages.add(code)
            w, x, y, z = lengths
            if z >= w+x:
                key = '+'
            elif x >= z:
                key = '-+'
            else:
                key = '--' + ('+' if x >= y else '-')
                if z >= x+y:
                    key += '++' if z >= w else '+-'
                else:
                    key += '-'
            self.assertEqual(code, cert.MENU[key])
            times = {s: sum(a*b for a, b in zip(s, lengths)) for s in shapes if any(s)}
            affordable = set()
            for b in sorted(set(times.values())):
                affordable.update(s for s in times if times[s] == b)
                self.assertIn(frozenset(affordable), families[key])
        self.assertEqual(messages, {'00', '01', '10', '11'})
        for bits in range(3):
            code = message(cert.HARD, bits)
            self.assertEqual(len(code), bits)
            self.assertEqual(sorted(sample_order(code, Random(3))), list(range(16)))

    def test_adaptive_matches_translated_order(self):
        from snapshot_advice import adaptive

        for seed in range(32):
            rng = Random(seed)
            first = rng.randrange(16)
            plan = sample_order(message((9, 5, 3, 1), 2), rng)
            expected = [v ^ plan[0] ^ first for v in plan]
            tree = hard_tree(2, 4)
            run = list(adaptive(Simulator(tree, 8), Random(seed)))
            self.assertEqual(run, list(inspect(Simulator(tree, 8), expected)))
            # Verify actual accepted positions, not just reported indices.
            leaves = [i for i, children in enumerate(tree) if not children]
            for i, leaf in enumerate(expected):
                sim = Simulator(tree, 8, goal=leaves[leaf])
                self.assertEqual(list(adaptive(sim, Random(seed))), run[:i+1])
