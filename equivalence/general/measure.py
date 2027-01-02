"""Finite forward-work ablation. Input generation is outside the timed region."""
import json
from math import isqrt
from platform import python_version, platform
from random import Random
from time import perf_counter_ns as now

from multi_horizon import strict_phase
from snapshot_tradeoff import Simulator
from ..blind.search import blind_phase
from .search import phase, layout, encode
from .caps import encode_capped, phase_capped, partition
from .check import windows


class Meter(Simulator):
    def __init__(self, tree, first, d):
        super().__init__(tree,2)
        self.first, self.d = first, d
        self.seen = set()
        self.leaves = 0

    def step(self, bit):
        super().step(bit)
        if not self.arity():
            self.leaves += 1
            if self._active >= self.first:
                self.seen.add((self._active-self.first)//self.d)


def example(n,h,d,capped=False):
    m = n*h
    B = 8*m*m
    delta = 2*d
    tree,_ = windows(n,h,d)
    first = len(tree)-m*d*d
    # The last n^2 parents per window are shortened. Child starts in the
    # same window align. The rank at verification counts all earlier
    # same-start and lower-start rows, plus the local sibling ordinal.
    starts = [6*m+1-2*d*(i//h+(i%h>=h-n*n)) for i in range(m)]
    rows = [tuple(range(a,a+d)) for a in starts]
    required = {i*d+j for i,a in enumerate(starts)
                for j in range(d) if (sum(x<=a for x in starts[:i])*d+j+1)*d<=B}
    # Shifted from the preceding window coincides with the nonshifted
    # starts here. Sources at least 2d later remain invisible.
    assert all(i*d+j in required for i in range(m) if i%h>=h-n*n for j in range(d))
    policies = ['strict','blind',0,isqrt(isqrt(B)),isqrt(isqrt(isqrt(B**3))),1024,8192]
    if capped:
        policies = policies[3:]
    Random(7421).shuffle(policies)
    results = {}
    for policy in policies:
        sim = Meter(tree,first,d)
        info = {}
        if isinstance(policy,int):
            layout.cache_clear()
            start = now()
            base = partition(B,policy)[2] if capped else policy
            cells = layout(B,base)
            planned = now()
            msg = (encode_capped if capped else encode)(rows,B,policy)
            ready = now()
            result = (phase_capped if capped else phase)(sim,B,policy,msg,delta)
            stop = now()
            info = dict(bits=policy,ones=msg.bit_count(),assigned=policy-base+sum(c.size for c in cells),
                        plan_ns=planned-start,encode_ns=ready-planned)
        else:
            ready = now()
            result = strict_phase(sim,B) if policy == 'strict' else blind_phase(sim,B,delta)
            stop = now()
        assert not result.found and sim.steps == result.logical and sim._saved == [None,None]
        if policy != 'strict':
            assert required <= sim.seen and sim.leaves == len(sim.seen)+m+1
        results[str(policy)] = dict(steps=sim.steps, child_checks=len(sim.seen),
                                    required_hits=len(required & sim.seen), wall_ns=stop-ready,
                                    saves=sim.saves, **info)
    return dict(n=n,h=h,d=d,B=B,delta=delta,edges=len(tree)-1,required=len(required),
                compulsory=first-1+len(required)*d,results=results)


if __name__ == '__main__':
    import sys
    capped = '--caps' in sys.argv
    print(json.dumps(dict(capped=capped,python=python_version(),host=platform(),seed=7421,
                     rows=[example(*args,capped=capped) for args in [(1,96,96),(2,64,64),(2,96,96)]]),
                     indent=2,sort_keys=True))
