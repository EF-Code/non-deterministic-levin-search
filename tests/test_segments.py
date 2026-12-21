"""Path scores, finite replay, and the on-demand program search."""
from itertools import product
import unittest

from audit.verify_segments import check, reference
from first_witness_study import echo_program
from snapshot_segments import fixed, path_budget, phase, programs, search, three_programs
from snapshot_tradeoff import Simulator, hard_tree
from vm import CHOOSE, JUMP, Instruction, DecodeError, Machine, decode_program


class SegmentTests(unittest.TestCase):
    def test_all_profiles(self):
        for depth in range(9):
            for path in product((1, 2), repeat=depth):
                for k in (0, 1, 2, 4):
                    self.assertEqual(path_budget(path, k), reference(path, k))

    def test_exact_coverage(self):
        trees, masks, phases = check(7)
        self.assertGreater(trees, 20)
        self.assertGreater(masks, 100)
        self.assertGreater(phases, 100)

    def test_boundary_and_early_stop(self):
        for slots in range(3):
            tree = hard_tree(4, 2)
            profile = (1,)*16+(2, 2)+(1,)*4+(2, 2)
            limit = path_budget(profile, slots)
            for v, children in enumerate(tree):
                if not children:
                    for budget in (limit-1, limit):
                        sim = Simulator(tree, slots, v)
                        self.assertEqual(phase(sim, budget, slots), budget == limit)
                        self.assertEqual(sim._saved, [None]*slots)
                        self.assertLessEqual(sim.steps, (slots+1)*budget)

    def test_codes(self):
        # Cross-check grammar enumeration against decoding raw strings.
        codes = {}
        for n in range(1, 14):
            for i in range(1 << n):
                code = format(i, f'0{n}b')
                try:
                    codes[code] = decode_program(code)
                except DecodeError:
                    pass
        rows = list(programs(13))
        self.assertEqual(dict(rows), codes)
        self.assertEqual(len(rows), len(codes))

    def test_program_search(self):
        self.assertIsNone(search('11', 0, 6)['witness'])
        for target, k in product(('', '0', '1', '10'), range(3)):
            result = search(target, k, 20)
            self.assertEqual(result['witness'], target)
            m = Machine(decode_program(result['code']), result['choices'], target)
            for _ in range(10):
                if m.status != 'running':
                    break
                m.step()
            self.assertEqual(m.status, 'accept')
            self.assertLess(result['steps'], (k+1)*(2 << result['stage']))

    def test_consumed_tapes_and_loops(self):
        for k in range(3):
            for target in ('000', '011', '101', '111'):
                witness, sim = fixed(echo_program(7, 3), target, k, 10)
                self.assertEqual(witness, target)
                self.assertEqual(sim.machine.choices, target)
                self.assertEqual(sim.saved, [None]*k)
            loop = (Instruction(CHOOSE), Instruction(JUMP, 0))
            answer, sim = fixed(loop, '0', k, 7)
            self.assertIsNone(answer)
            self.assertLessEqual(sim.steps, (k+1)*255)

    def test_unknown_program_and_choices(self):
        for target, k in product(('000001', '111110', '010101', '101010'), range(3)):
            result = search(target, k, 14, three_programs)
            self.assertEqual(result['choices'], target[:-1])
            self.assertEqual(result['code'], '1'+target[-1])
            program = dict(three_programs(2))[result['code']]
            replay = Machine(program, result['choices'], target)
            route = []
            while replay.status == 'running':
                split = replay.phase == 'program' and program[replay.pc].opcode == CHOOSE
                route.append(2 if split else 1)
                replay.step()
            self.assertEqual(replay.status, 'accept')
            cost = 4*reference(tuple(route), k)
            self.assertEqual(result['stage'], (cost-1).bit_length())
            self.assertLess(result['steps'], 4*(k+1)*cost)

    def test_late_choices(self):
        for b in range(1, 11):
            delay = b << b
            path = (1,)*delay+(2,)*b
            self.assertEqual(path_budget(path, 1), delay)
            self.assertEqual(path_budget(path, 0), (delay+b) << b)
