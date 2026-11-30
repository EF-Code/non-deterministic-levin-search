import unittest
from scheduler_spec import Candidate, staged_search

class Counter:
    def __init__(self,need,terminal='accept'):
        self.need=need; self.count=0; self.terminal=terminal
    def step(self):
        self.count+=1
        return self.terminal if self.count==self.need else 'running'

class ScheduleTests(unittest.TestCase):
    def test_termination_at_allocation_boundary_is_observed(self):
        r=staged_search([Candidate('0',lambda:Counter(2))],2)
        self.assertEqual((r.status,r.stage,r.transitions),('accepted',2,3))

    def test_exhaustion_is_not_unsat(self):
        r=staged_search([Candidate('0',lambda:Counter(1,'reject'))],3)
        self.assertEqual(r.status,'budget_exhausted')

    def test_invalid_prefix_codes_rejected(self):
        for codes in [('0','01'),('0','0'),('2',),('',)]:
            with self.assertRaises(ValueError):
                staged_search([Candidate(c,lambda:Counter(1)) for c in codes],3)

    def test_stage_bound_with_divergent_competitors(self):
        # Enumerated finite family of runtimes; the winner is last in code order.
        for t in range(1,65):
            stage=3+(t-1).bit_length()
            r=staged_search([Candidate('0',lambda:Counter(100000)),
                Candidate('10',lambda:Counter(100000)),
                Candidate('110',lambda t=t:Counter(t))],stage)
            self.assertEqual(r.code,'110')
            self.assertEqual(r.stage,stage)
            self.assertLess(r.transitions,4*(2**3)*t)
            self.assertTrue(all(a<=2**s for s,a in enumerate(r.allocations)))

if __name__=='__main__': unittest.main()
