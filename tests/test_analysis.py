import unittest
from analyze import METHODS,prepare,completed_pairs,summary

class AnalysisRegression(unittest.TestCase):
    def fixture(self):
        # A non-default cap, with both complete and censored records.
        return [dict(id=i,family='planted_3sat',method=m,status='sat',ops='4')
                for i in ('a','b') for m in METHODS]

    def test_censored_portfolio_is_not_a_completed_pair(self):
        rows=self.fixture()
        r=next(r for r in rows if r['id']=='b' and r['method']=='finite_nlus_portfolio')
        r.update(status='budget_exhausted',ops='17')
        by,families,cap=prepare(rows,{'cap':17})
        self.assertEqual(cap,17)
        self.assertEqual(len(families),2)
        self.assertEqual(completed_pairs(by,list(families),'finite_nlus_portfolio'),[(4,4)])

    def test_no_joint_completions(self):
        rows=self.fixture()
        for r in rows:
            if r['method']=='shared_dfs': r.update(status='budget_exhausted',ops='17')
        by,families,_=prepare(rows,{'cap':17})
        self.assertIn('| 0 | n/a |',summary(by,families))

    def test_duplicate_or_missing_run_rejected(self):
        rows=self.fixture()
        for bad in (rows+[rows[0]],rows[:-1]):
            with self.assertRaises(ValueError): prepare(bad,{'cap':17})

    def test_outcome_budget_mismatch_rejected(self):
        rows=self.fixture(); rows[0]['ops']='17'
        with self.assertRaises(ValueError): prepare(rows,{'cap':17})

if __name__=='__main__': unittest.main()
