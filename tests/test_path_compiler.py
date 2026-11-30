import unittest
from vm import Instruction as I, Machine, CHOOSE, WRITE1, JZ, JUMP, EMIT0, EMIT1, HALT, encode_program
from path_compiler import compile_path, path_description_bound
from path_validation import check, echo_program


class PathCompilerTests(unittest.TestCase):
    def test_validation(self):
        for program,choices in (((),''),((I(JUMP,1),),''),((I(HALT),),'2')):
            with self.assertRaises(ValueError):compile_path(program,choices)
        for args in ((0,0),(1,-1),(True,0),(1,False)):
            with self.assertRaises(ValueError):path_description_bound(*args)

    def test_choices_baked_into_actual_bytecode(self):
        p=(I(CHOOSE),I(JZ,4),I(EMIT1),I(JUMP,5),I(EMIT0),I(HALT))
        for bit in ('0','1'):
            code=compile_path(p,bit)
            self.assertFalse(any(i.opcode==CHOOSE for i in code))
            m=Machine(code,'',bit)
            for _ in range(20):
                if m.status!='running':break
                m.step()
            self.assertEqual((m.status,''.join(m.output),m.choice_cursor),('accept',bit,0))
            self.assertLessEqual(len(encode_program(code)),path_description_bound(len(p),1))
            self.assertEqual(check(p,bit,bit)['status'],'accept')

    def test_exhausted_choice_and_fallthrough(self):
        for p,tape in (((I(CHOOSE),I(HALT)),''),((I(EMIT1),),''),((I(CHOOSE),I(JUMP,0)),'10')):
            self.assertEqual(check(p,tape,'')['status'],'reject')

    def test_unused_choices_and_initial_halt(self):
        r=check((I(HALT),),'101','')
        self.assertEqual((r['status'],r['source_transitions'],r['target_transitions']),('accept',2,2))

    def test_loop_and_branch_dependent_echo(self):
        self.assertEqual(check((I(JUMP,0),),'01','')['status'],'running')
        for x in ('','0','1','01','1010'):
            tape=''.join('1'+bit for bit in x)+'0'
            self.assertEqual(check(echo_program(),tape,x,100)['status'],'accept')

    def test_rejection_sink_only_modifies_rejecting_tape(self):
        p=(I(WRITE1),I(CHOOSE))
        target=Machine(compile_path(p,''),'','')
        for _ in range(10):
            if target.status!='running':break
            target.step()
        self.assertEqual(target.status,'reject')
        self.assertNotIn(0,target.tape)
        self.assertEqual(check(p,'','')['status'],'reject')


if __name__=='__main__':unittest.main()
