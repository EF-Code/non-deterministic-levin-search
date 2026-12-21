import unittest
from random import Random
from io import BytesIO

from audit.verify_replay import check, shortest, audit_plan
from replay.curve import curve, fast_plan
from replay.__main__ import commands
from replay.planner import plan
from replay.chex import persistent

try:
    from replay.png import Image, optimize, schedule, policies, bands, evaluate, chunks
except ImportError:
    Image = None


class ReplayTests(unittest.TestCase):
    def test_exhaustive(self):
        self.assertEqual(check(9), (191, 1146))

    def test_broad_trees(self):
        rng = Random(42)
        for _ in range(1000):
            n = rng.randrange(1, 80)
            tree = [[] for _ in range(n)]
            for v in range(1, n):
                tree[rng.randrange(v)].append(v)
            weights = [0]+[rng.randint(1, 30) for _ in range(n-1)]
            costs = curve(tree, weights)
            self.assertEqual(costs[-1], sum(weights))
            for k, optimum in enumerate(costs):
                for solve in (fast_plan, plan):
                    estimate, forest = solve(tree, weights, k)
                    self.assertEqual(estimate, optimum)
                    self.assertEqual(audit_plan(tree, weights, k, forest), optimum)
                if n <= 8:
                    self.assertEqual(shortest(tree, weights, k), optimum)

    def test_release_parent_on_last_child(self):
        # Three leaves share the first edge. The last two also share the second fork.
        tree = [[1], [2, 3], [], [4, 5], [], []]
        cost = [0, 5, 1, 5, 1, 1]
        self.assertEqual(curve(tree, cost), [28, 13])
        self.assertEqual(persistent(tree, cost, 1), 18)

    def test_commands(self):
        tree = [[1], [2, 3, 4], [5, 6], [7], [], [8, 9], [], [], [], []]
        cost = [0]+list(range(1, 10))
        for budget in range(4):
            target, forest = fast_plan(tree, cost, budget)
            saved, tested, total = {}, [], 0
            for cmd, *arg in commands(forest):
                if cmd == 'reset':
                    self.assertFalse(saved)
                    active = 0
                elif cmd == 'step':
                    self.assertIn(arg[0], tree[active])
                    active = arg[0]
                    total += cost[active]
                elif cmd == 'save':
                    self.assertNotIn(arg[0], saved)
                    self.assertLess(arg[0], budget)
                    saved[arg[0]] = active
                elif cmd == 'restore':
                    active = saved[arg[0]]
                elif cmd == 'drop':
                    del saved[arg[0]]
                else:
                    self.assertEqual((cmd, arg[0]), ('test', active))
                    tested.append(active)
            self.assertEqual(sorted(tested), [4, 6, 7, 8, 9])
            self.assertEqual(target, total)
            self.assertFalse(saved)

    def test_invalid(self):
        for bad in ([[1], [1]], [[2], []], [[1], [0]]):
            with self.assertRaises(ValueError):
                fast_plan(bad, [0, 1], 1)
        with self.assertRaises(ValueError):
            plan([[1], []], [0, 0], 1)
        with self.assertRaises(ValueError):
            fast_plan([[]], [0], -1)

    def test_comb_no_recursive_path_walk(self):
        tree = [[i+1] for i in range(3000)]+[[]]
        self.assertEqual(fast_plan(tree, [0]+[1]*3000, 1)[0], 3000)


@unittest.skipUnless(Image, 'PNG demo needs NumPy and Pillow')
class PNGTests(unittest.TestCase):
    def test_compressor(self):
        rng = Random(42)
        image = Image.frombytes('RGB', (17, 12), rng.randbytes(17*12*3))
        buf = BytesIO()
        image.save(buf, 'PNG')
        source = buf.getvalue()
        blocks = bands(*policies(source), 4)
        scores = None
        for k in range(4):
            total, forest = schedule(blocks, k)
            lengths, work, _ = evaluate(blocks, forest)
            if scores is not None:
                self.assertEqual(scores, lengths)
            scores = lengths
            self.assertEqual(total, work)
            self.assertEqual(work, [64, 36, 32, 30][k]*3*52)
        for exact in (False, True):
            output, _, _, _ = optimize(source, exhaustive=exact)
            self.assertLessEqual(len(output), len(source))
            self.assertEqual(Image.open(BytesIO(output)).tobytes(), image.tobytes())
        with self.assertRaises(ValueError):
            list(chunks(source[:-2]))
