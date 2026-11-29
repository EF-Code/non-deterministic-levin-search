"""Check the replay/sharing work identity against independent instrumentation."""
import itertools
from experiment import generate, run

def predict(cs,n):
    assignment=[None]*n
    shared_work=replay_work=0
    def visit(depth,path_cost):
        nonlocal shared_work,replay_work
        cost=1; feasible=True
        for clause in cs:
            possible=False
            for lit in clause:
                cost+=1
                value=assignment[abs(lit)-1]
                if value is None or value == (lit>0):
                    possible=True; break
            if not possible:
                feasible=False; break
        shared_work+=cost
        path_cost+=cost
        if not feasible or depth==n:
            replay_work+=path_cost
            return feasible
        for bit in (False,True):
            assignment[depth]=bit
            if visit(depth+1,path_cost): return True
        assignment[depth]=None
        return False
    visit(0,0)
    return shared_work,replay_work

checks=0
for family in ('unique_units','root_contradiction','easy_tautologies','planted_3sat'):
    for n in (4,6,8):
        for seed in range(10):
            cs=generate(family,n,seed)
            a,b=predict(cs,n)
            s=run('shared_dfs',cs,n,1000000)
            r=run('prefix_skip_replay',cs,n,1000000)
            assert s['status']!='budget_exhausted' and r['status']!='budget_exhausted'
            assert (s['ops'],r['ops'])==(a,b),(family,n,seed,a,b,s,r)
            checks+=1
print(f'{checks} independent accounting checks passed')
