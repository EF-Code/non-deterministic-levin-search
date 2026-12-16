"""Cross-check charged replay, the public topology and symbolic coverage."""
from itertools import product
import unittest

from audit.verify_history import bound, check, decode_suffix, exact_costs
from snapshot_history import family, Oracle, Search, Topology, trial
from snapshot_tradeoff import hard_tree


class HistoryTests(unittest.TestCase):
    def test_topology_and_cost(self):
        for m, p, a in product((2, 4, 8), (1, 2, 3), (1, 2, 3)):
            nodes, forks = family(m, p, a)
            tree = Topology(nodes)
            if a == 1:
                self.assertEqual(nodes, hard_tree(m, p))
            self.assertEqual(len(nodes), ((p+1)*a+1)*m**p-1)
            self.assertEqual({tree.cost[x] for x in tree.leaves}, {len(nodes)})
            self.assertEqual(len(forks), sum(m**i for i in range(p)))

    def test_authentication(self):
        tree = Topology([[1], [2], [3], []])
        oracle = Oracle(tree, 2, 64, 3)
        x = oracle.query(0, [0, 0], 1)
        y = oracle.query(1, [x, 0], 2)
        z = oracle.query(2, [x, y], 3)
        self.assertIsNone(oracle.query(3, [x, y]))
        self.assertIsNone(oracle.query(3, [z, y ^ 1]))
        self.assertTrue(oracle.query(3, [z, y]))
        self.assertIsNone(oracle.query(0, [0, 0], 3))
        self.assertEqual((oracle.calls, oracle.tests), (7, 1))

    def test_terminal_undo(self):
        tree = Topology([[1, 2], [3, 4], [], [], []])
        oracle = Oracle(tree, 3, 64)
        search = Search(oracle, 1, 2)
        self.assertFalse(search.local(0))
        # The undo array already contains the displaced zero words.
        self.assertEqual(search.writes, 8)
        self.assertEqual(search.active, [0, 0, 0])
        self.assertEqual((oracle.calls, oracle.tests, search.pops), (7, 3, 4))

    def test_nonzero_undo(self):
        tree = Topology([[1], [2], [3, 4], [], []])
        oracle = Oracle(tree, 2, 64)
        search = Search(oracle, 1, 1)
        search.descend(0, 2)
        fork = tuple(search.active)
        self.assertFalse(search.local(2))
        self.assertEqual(tuple(search.active), fork)
        self.assertEqual(search.undo, [fork[0]])
        # Two incoming writes, two down/up pairs, one changed undo cell.
        self.assertEqual(search.writes, 7)

    def test_bands_on_irregular_trees(self):
        trees = [[[]], [[1, 2], [3], [4, 5], [], [6], [], []],
                 [[1], [2], [3], []], family(4, 2, 3)[0]]
        for nodes in trees:
            tree = Topology(nodes)
            for p, s in product((1, 2, 3), (1, 3, 6)):
                for b in range(s):
                    for goal in (None, tree.leaves[0], tree.leaves[-1]):
                        oracle = Oracle(tree, s, 16, goal)
                        search = Search(oracle, p, b)
                        self.assertEqual(search.bands(), goal is not None)
                        if goal is None:
                            self.assertEqual(oracle.tests, len(tree.leaves))
                            self.assertLessEqual(search.pops, len(nodes)-1)
                            h = ((tree.limit-1)//(b+1)).bit_length()
                            self.assertLessEqual(oracle.calls, len(nodes)*(1+2**((h+p-1)//p)))
                            self.assertLessEqual(search.writes,
                                                 oracle.calls+2*len(nodes)+2*p*s*(1 << h))

    def test_optimal_symbolic_ranks(self):
        self.assertEqual([row[-1][-1] for row in check()], [28, 17, 45, 21, 20, 34])
        for p, scale in ((1, 1), (1, 2), (2, 1)):
            nodes, _ = family(2, p, scale)
            for s in range(1, 2*scale+1):
                for b in range(min(s, scale)):
                    costs = exact_costs(nodes, s, p*s+b)
                    for j, cost in enumerate(costs):
                        self.assertGreaterEqual(cost, bound(2, p, s, b, scale, j))

    def test_specialized_passes(self):
        for m in (4, 8, 16):
            s = m.bit_length()-1
            for b in range(s):
                calls, writes, pops = trial(m, 2, 1, s, b)
                self.assertEqual(pops, 2*m*m-(2*m*m >> b))
                self.assertEqual(calls, 2*m*m+(m*m >> b)*(m+2*s-b)+pops)
                self.assertGreater(writes, 0)
            # With the final extra slot, only the bottom fork is repeated.
            expected = m*m*(4*s) + m*s
            self.assertEqual(trial(m, 2, s, s, 0, complete=True)[0], expected)
            self.assertEqual(trial(m, 2, s, s, s-1)[0], m*m*(m+4)*s)

    def test_decoding_adaptive_suffix(self):
        # The cut keeps just the XOR of two hidden bits. The third
        # coordinate is known. Failed guesses change the next query.
        tree = Topology([[1], [2], [3, 4], [], []])

        def choose(state, t):
            guess = state & 1
            return 3, (guess, guess ^ (state >> 1), 0), None

        def update(state, t, response):
            return state ^ int(response is None)

        for x, y in product(range(2), repeat=2):
            memory = (x ^ y) << 1
            when = 3+x
            labels = decode_suffix(tree, 3, {0: 0, 3: 0, 4: 1}, {1: when, 2: when},
                                   memory, 3, 5, choose, update)
            self.assertEqual((labels[1], labels[2]), (x, y))
        # The same overwritten edge may be used as input before it
        # appears again as output. A later input uses that reply.
        tree = Topology([[1], [2], [3], []])
        for x, y in product(range(2), repeat=2):
            def request(state, t):
                return [(1, (state,), 2), (0, (0,), 1), (3, (state,), None)][t]

            def advance(state, t, reply):
                return state ^ reply if t == 0 else state

            labels = decode_suffix(tree, 1, {0: 0, 2: x ^ y}, {1: 0, 3: 2},
                                   x, 0, 3, request, advance)
            self.assertEqual((labels[1], labels[3]), (x, y))
