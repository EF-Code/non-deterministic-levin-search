"""Additional seeded, mixed-depth two-error checks against the v3 leaf oracle."""
from collections import Counter
import json
from random import Random
from audit.cutoff_frontier import materialize
from audit.ranked_snapshots import Trace
from ..transport import costs
from .check import depths, translated, audit_rows
from .search import skeleton, layout, encode, phase
from .caps import encode_capped,phase_capped
from .shifts import pack,run


def draw(rng,n,mode):
    k = 0
    rows,tails = [],[]
    for i in range(n):
        k += rng.randrange(1,4)
        width = rng.randint(2,10)
        first = k+rng.randint(1,2*n)
        offsets = sorted(rng.sample(range(2*width),width))
        rows.append((k,first+offsets[-1]+1-k))
        tails.extend((i,first+s,rng.randint(1,2*n)) for s in offsets)
    src = materialize(k+1,rows,tails)
    # Mixed edge padding, or correlated delays with a common offset per row.
    if mode:
        mask = sum(1 << (v-1) for v in range(1,len(src)) if rng.getrandbits(1))
    else:
        mask = sum(1 << (src[k-1][1]-1) for k,_ in rows if rng.getrandbits(1))
    return src,mask


def check():
    if not __debug__:
        raise RuntimeError("requires assertions")
    rng = Random(83571)
    stats = Counter()
    for n in (6,11,18):
        for trial in range(8):
            tree,mask = draw(rng,n,trial%2)
            physical,img,boundary = translated(tree,mask)
            depth = depths(physical)
            oracle = costs(tree)
            stats['trees'] += 1
            for B in (3*n,11*n,2*n*n):
                rows = skeleton(physical,boundary,B)
                positions = skeleton(physical,depth,B)
                stats['cells'] += audit_rows(rows,B)
                all_bits = sum(min(c.m,2*(B//c.m)+1) for c in layout(B,0))
                for delta in (3*n//2,3*B):
                    required = {img[v] for v,(_,e,b) in oracle.items()
                                if b<=B and depth[img[v]]-e <= delta}
                    stats['required_per_policy'] += len(required)
                    for name,r,msg,reader in (
                        ('zero',0,0,phase),
                        ('budget',83,encode(rows,B,83),phase),
                        ('saturated',all_bits,encode(rows,B,all_bits),phase),
                        ('caps',83,encode_capped(rows,B,83),phase_capped),
                        ('shift',83,pack(rows,positions,B,83),run)):
                        sim = Trace(physical,2)
                        result = reader(sim,B,r,msg,delta)
                        assert required <= sim.discovered.keys() and not result.found
                        assert result.logical == sim.steps == len(sim.discovered)
                        assert sim._saved == [None,None]
                        stats[name+'_work'] += sim.steps
                        stats['trials'] += 1
                        if name == 'zero':
                            zero = sim.steps
                        if name == 'saturated':
                            assert sim.steps <= zero
                            stats['strict_reductions'] += sim.steps < zero
    return dict(stats)


if __name__ == '__main__':
    print(json.dumps(check(),sort_keys=True,indent=2))
