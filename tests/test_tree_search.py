import unittest

from vm import Instruction as I, CHOOSE, JZ, JUMP, EMIT0, EMIT1, HALT, Machine, decode_program
from tree_search import search


class TreeSearchTests(unittest.TestCase):
    def check_witness(self, result, x):
        self.assertEqual(result['status'], 'accepted')
        machine = Machine(decode_program(result['program_code']), result['choices'], x)
        for _ in range(result['witness_transitions']):
            machine.step()
        self.assertEqual(machine.status, 'accept')
        self.assertEqual(machine.choice_cursor, len(result['choices']))
        self.assertEqual(''.join(machine.output), x)
        stats = result['stats']
        self.assertLessEqual(stats['visits'], result['goal_priority'])
        self.assertLessEqual(stats['generated_nodes'], 2 * stats['visits'] + 1)
        self.assertEqual(stats['generated_nodes'],
                         1 + stats['vm_transitions'] + stats['program_bit_edges'])
        self.assertEqual(stats['state_copies'], stats['vm_transitions'])
        self.assertLessEqual(result['slender_bound'], result['levin_bound'])

    def test_program_trie_returns_verified_consumed_codes(self):
        for ordering in ('levin', 'slender'):
            for x in ('', '0', '1'):
                result = search(x, max_visits=30000, ordering=ordering)
                self.check_witness(result, x)
                ell = len(result['program_code'])
                b = len(result['choices'])
                self.assertEqual(result['inverse_mass'], 2 ** (ell + b))
                self.assertEqual(result['depth'], ell + result['witness_transitions'])

    def test_branching_output_and_verifier_are_not_skipped(self):
        program = (I(CHOOSE), I(JZ, 4), I(EMIT1), I(JUMP, 5), I(EMIT0), I(HALT))
        for ordering in ('levin', 'slender'):
            for x in ('0', '1'):
                result = search(x, program=program, ordering=ordering)
                self.check_witness(result, x)
                self.assertEqual(result['choices'], x)
                self.assertEqual(result['inverse_mass'], 2)
                self.assertEqual(result['depth'], result['witness_transitions'])
            self.assertEqual(search('', program=program, ordering=ordering)['status'], 'tree_exhausted')

    def test_divergent_branch_cannot_starve_a_finite_goal(self):
        # Choice 0 loops forever; choice 1 halts with the empty witness.
        program = (I(CHOOSE), I(JZ, 1), I(HALT))
        for ordering in ('levin', 'slender'):
            result = search('', program=program, ordering=ordering)
            self.check_witness(result, '')
            self.assertEqual(result['choices'], '1')

    def test_visit_cutoff_boundary_and_inconclusive_failure(self):
        for ordering in ('levin', 'slender'):
            result = search('', ordering=ordering)
            visits = result['stats']['visits']
            self.assertEqual(search('', visits, ordering)['status'], 'accepted')
            self.assertEqual(search('', visits - 1, ordering)['status'], 'budget_exhausted')
            self.assertEqual(search('', 0, ordering)['stats']['visits'], 0)
            self.assertEqual(search('', 20, ordering, (I(JUMP, 0),))['status'], 'budget_exhausted')

    def test_bad_arguments(self):
        for kwargs in ({'max_visits': True}, {'max_visits': -1}, {'ordering': 'dfs'}):
            with self.assertRaises(ValueError):
                search('', **kwargs)
        with self.assertRaises(ValueError):
            search('2')


if __name__ == '__main__':
    unittest.main()
