import unittest
from tm_compiler import Action, compile_tm, description_bound
from tm_reference import SourceMachine
from tm_validation import check
from vm import Machine, encode_program


class CompilerTests(unittest.TestCase):
    def test_invalid_tables(self):
        for table in (((Action(0,0,0),),),
                      ((Action(2,0,0),Action(0,0,0)),),
                      ((Action(0,2,0),Action(0,0,0)),),
                      ((Action(0,0,2),Action(0,0,0)),),
                      ((Action(0,0,0,2),Action(0,0,0)),)):
            with self.assertRaises(ValueError):
                compile_tm(table)

    def test_initial_halt(self):
        result = check((), '')
        self.assertEqual((result['source_steps'],result['simulation_steps'],result['halted']), (0,0,True))
        program, entries = compile_tm(())
        self.assertEqual(entries, (0,))
        self.assertEqual(len(encode_program(program)), description_bound(0))

    def test_expected_write_move_output_and_acceptance(self):
        table = ((Action(0,-1,1,1), Action(0,-1,1,1)),)
        source = SourceMachine(table, '1')
        source.step()
        self.assertEqual((source.head, source.state, source.output), (-1,1,['1']))
        self.assertNotIn(0,source.tape)
        program, _ = compile_tm(table)
        target = Machine(program, '', '1')
        statuses = [target.step() for _ in range(8)]
        self.assertEqual(statuses, ['running']*7+['accept'])
        self.assertEqual((target.program_steps,target.verifier_steps), (6,2))
        self.assertEqual(check(table,'1')['simulation_steps'],5)

    def test_loops_and_state_routing(self):
        table = ((Action(1,1,1),Action(0,-1,0,0)),
                 (Action(0,-1,0,1),Action(1,0,2,1)))
        for x in ('','0','1','01'):
            check(table,x,50)
        looping = ((Action(0,0,0),Action(1,0,0)),)
        self.assertEqual(check(looping,'',20)['simulation_steps'],60)


if __name__ == '__main__':
    unittest.main()
