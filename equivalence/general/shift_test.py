"""Recheck the shift code on literal translations and the same timing cases."""
from time import perf_counter_ns as now
import json
from math import isqrt
from audit.ranked_snapshots import Trace, shapes
from audit.verify_segments import flatten
from .check import translated, depths, costs, windows
from .measure import Meter
from .search import skeleton
from .shifts import exact, pack, run


def check():
    types = dict(exact=0,fallback=0)
    for n in range(2,9):
        for shape in shapes(n):
            src = flatten(shape)
            oracle = costs(src)
            for mask in range(1 << (n-1)):
                tree,img,boundary = translated(src,mask)
                depth = depths(tree)
                for v,(_,e,B) in oracle.items():
                    rows = skeleton(tree,boundary,B)
                    physical = skeleton(tree,depth,B)
                    for bits in (3,48):
                        msg = pack(rows,physical,B,bits)
                        types["exact" if msg.bit_length() == bits else "fallback"] += 1
                        sim = Trace(tree,2,img[v])
                        assert run(sim,B,bits,msg,depth[img[v]]-e).found
                        assert sim.accepted() and sim._saved == [None,None]
    return types


def trial(n,h,d):
    m = n*h
    B = 8*m*m
    tree,_ = windows(n,h,d)
    first = len(tree)-m*d*d
    # The same choice of shortened parents as in measure.py.
    starts = [6*m+1-2*d*(i//h+(i%h>=h-n*n)) for i in range(m)]
    rows = [tuple(range(a,a+d)) for a in starts]
    positions = [tuple(range(6*m+1-2*d*(i//h),6*m+1-2*d*(i//h)+d)) for i in range(m)]
    required = {i*d+j for i,a in enumerate(starts)
                for j in range(d) if (sum(x<=a for x in starts[:i])*d+j+1)*d<=B}
    bits = isqrt(isqrt(isqrt(B**3)))
    start = now()
    msg = pack(rows,positions,B,bits)
    elapsed = now()-start
    assert msg.bit_length() == bits
    sim = Meter(tree,first,d)
    start = now()
    out = run(sim,B,bits,msg,2*d)
    wall = now()-start
    assert not out.found and sim.steps == out.logical
    assert required <= sim.seen and sim.leaves == len(sim.seen)+m+1
    return dict(n=n,h=h,d=d,B=B,required=len(required),steps=sim.steps,
                wall_ns=wall,encode_ns=elapsed,saves=sim.saves,child_checks=len(sim.seen),
                bits=bits,used=len(exact(rows,positions)))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    print(json.dumps(dict(rows=[trial(*args) for args in [(1,96,96),(2,64,64),(2,96,96)]],
                          checks=check()),indent=2))
