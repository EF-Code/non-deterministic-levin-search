import unittest

from checkpoint_model import Problem, evaluate, optimum


class CheckpointModelTests(unittest.TestCase):
    def simple(self, frequency):
        return Problem((-1, 0, 1), (0, 10, 1), (1, 1, 1),
                       (0, 0, frequency), (0, 0, 0), (1,), 64)

    def test_build_cost_changes_the_decision(self):
        once = self.simple(1)
        repeated = self.simple(10)
        self.assertEqual(evaluate(once)['total_work'], 14)
        self.assertEqual(evaluate(once, (1,))['total_work'], 18)
        self.assertEqual(optimum(once, 69)['checkpoints'], [])
        self.assertEqual(optimum(repeated, 69)['total_work'], 54)
        self.assertEqual(optimum(repeated, 69)['checkpoints'], [1])

    def test_nearest_checkpoint_can_be_the_wrong_source(self):
        p = Problem((-1, 0, 1, 2), (0, 10, 1, 1), (1, 1, 100, 1),
                    (0, 0, 0, 10), (0, 0, 0, 0), (1, 2), 64)
        result = evaluate(p, (1, 2))
        self.assertEqual(result['routes'][3], 1)
        self.assertEqual(result['service_work'], 50)
        self.assertEqual(result['setup_work'], 128)
        self.assertEqual(optimum(p, 270)['checkpoints'], [1])

    def test_budget_includes_temporary_states_and_identifiers(self):
        p = self.simple(10)
        self.assertEqual(evaluate(p, (1,))['reserved_bits'], 64 + 2 + 3)
        self.assertEqual(optimum(p, 68)['checkpoints'], [])
        self.assertEqual(optimum(p, 69)['checkpoints'], [1])
        with self.assertRaises(ValueError):
            optimum(p, 65)
        scratch = Problem(p.parents, p.edge_work, p.state_bits, p.requests,
                          (0, 7, 0), p.candidates, p.fixed_bits)
        self.assertEqual(evaluate(scratch)['active_reserve_bits'], 9)

    def test_nonancestor_and_expensive_checkpoints_are_bypassed(self):
        p = Problem((-1, 0, 0), (0, 1, 1), (1, 100, 1),
                    (0, 1, 1), (0, 0, 0), (1,), 64)
        self.assertEqual(evaluate(p, (1,))['routes'], [0, 0, 0])
        self.assertEqual(optimum(p, 1000)['checkpoints'], [])

    def test_invalid_inputs_and_root_only_case(self):
        p = Problem((-1,), (0,), (1,), (2,), (0,), (), 8)
        self.assertEqual(optimum(p, 9)['total_work'], 4)
        for parents in ((-1, 1), (-1, True)):
            with self.assertRaises(ValueError):
                Problem(parents, (0, 1), (1, 1), (0, 1), (0, 0), (1,), 8)
        with self.assertRaises(ValueError):
            evaluate(self.simple(10), (1, 1))
        with self.assertRaises(ValueError):
            optimum(self.simple(10), True)


if __name__ == '__main__':
    unittest.main()
