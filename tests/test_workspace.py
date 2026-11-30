import unittest
from unittest.mock import patch
from vm import Instruction as I, Machine, LEFT, RIGHT, WRITE1, CHOOSE, EMIT1, HALT, JUMP
from workspace_limits import WorkspaceGuard, input_span
from bounded_search import search


class WorkspaceTests(unittest.TestCase):
    def test_initial_span_and_input_rejection(self):
        self.assertEqual([input_span(x) for x in ('','0','01')], [1,4,5])
        with patch('bounded_search.BACKENDS', {'branch': lambda *args: self.fail('Allocated oversized input')}):
            r=search('1', max_workspace=3)
        self.assertEqual((r['status'],r['limit']), ('budget_exhausted','max_workspace_input'))
        self.assertEqual(r['stats']['initializations'],0)
        for bad in (-1,True,1.5):
            with self.assertRaises(ValueError): search('',max_workspace=bad)

    def test_blocked_movement_does_not_mutate(self):
        for opcode in (LEFT, RIGHT):
            p=(I(opcode),I(HALT))
            m=Machine(p,'',''); g=WorkspaceGuard(p,'',1)
            before=m.snapshot()
            self.assertFalse(g.allow_step(m))
            self.assertEqual(m.snapshot(),before)
            self.assertEqual((g.left,g.right,g.used),(0,0,1))

    def test_output_boundary_and_verification(self):
        p=(I(EMIT1),I(HALT)); m=Machine(p,'','1'); g=WorkspaceGuard(p,'1',5)
        for _ in range(4):
            self.assertTrue(g.allow_step(m)); m.step()
        self.assertEqual((m.status,g.used),('accept',5))
        with self.assertRaises(RuntimeError): g.allow_step(m)
        m=Machine(p,'','1'); g=WorkspaceGuard(p,'1',4)
        self.assertFalse(g.allow_step(m)); self.assertEqual(m.output,[])

    def test_span_keeps_visited_zeros_and_reuses_cells(self):
        p=(I(LEFT),I(WRITE1),I(RIGHT),I(CHOOSE),I(HALT))
        m=Machine(p,'0',''); g=WorkspaceGuard(p,'',2)
        while m.status=='running':
            self.assertTrue(g.allow_step(m)); m.step()
        self.assertEqual((g.left,g.right,g.used),(-1,0,2))
        self.assertEqual(set(m.tape),{-1})

    def test_search_skips_excess_and_preserves_feasible_witness(self):
        for backend in ('branch','compiled'):
            r=search('1',14,backend=backend,max_workspace=5)
            self.assertEqual((r['status'],r['witness']),('accepted','1'))
            self.assertLessEqual(r['stats']['peak_workspace'],5)
            self.assertGreater(r['stats']['workspace_aborts'],0)
            self.assertEqual(r['stats']['workspace_checks'],r['stats']['transitions']+r['stats']['workspace_aborts'])
            self.assertEqual(search('1',14,backend=backend,max_workspace=4)['status'],'budget_exhausted')

    def test_acceptance_at_exact_transition_and_workspace_limits(self):
        r=search('',10,max_workspace=1)
        self.assertEqual(r['status'],'accepted')
        t=r['stats']['transitions']
        self.assertEqual(search('',10,max_workspace=1,max_transitions=t)['status'],'accepted')
        self.assertEqual(search('',10,max_workspace=1,max_transitions=t-1)['status'],'budget_exhausted')

    def test_loop_workspace_does_not_require_suspension_pool(self):
        p=(I(EMIT1),I(JUMP,0)); m=Machine(p,'',''); g=WorkspaceGuard(p,'',3)
        steps=0
        while g.allow_step(m):
            m.step(); steps+=1
        self.assertEqual((steps,len(m.output),g.used),(4,2,3))


if __name__=='__main__': unittest.main()
