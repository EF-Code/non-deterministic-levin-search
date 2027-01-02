"""Deterministic coverage, common-origin reconstruction and packing checks."""
from collections import Counter, defaultdict
from itertools import product
from .caps import best, encode_capped, phase_capped
import json

from audit.cutoff_frontier import materialize
from audit.ranked_snapshots import Trace, shapes
from audit.verify_segments import flatten
from ..transport import costs, expand
from .search import band, encode, layout, phase, prefixes, skeleton


def depths(tree):
    ans = [0]*len(tree)
    for v,row in enumerate(tree):
        for child in row:
            ans[child] = ans[v]+1
    return ans


def translated(src,mask):
    tree,image = expand(src,mask)
    boundary = dict(zip(image,depths(src)))
    return tree,image,boundary


def audit_rows(rows,B):
    # Reference uses literal predecessor lists. Track medians of the first
    # X starts per admitted row, independent of the decoder.
    direct = []
    cells = defaultdict(list)
    for i,row in enumerate(rows,1):
        m = band(i)
        w = 2*(B//m)
        old = [a for prev in rows[m-1:i-1] for a in prev]
        L = 1
        while L <= min(B,w):
            ok = [j for j,a in enumerate(row,1)
                  if (j+sum(t <= a+L-1 for t in old))*L <= B]
            if ok:
                assert ok == list(range(1,len(ok)+1))
                direct.append((m,i,L,len(ok)))
                X = band(len(ok))
                cells[m,L,X].append(row[(X-1)//2])
            L *= 2
    assert list(prefixes(rows,B)) == direct
    for (m,L,X),zs in cells.items():
        N = B//L
        w = 2*(B//m)
        step = L+X//2
        half = (X+1)//2
        R = (N+half-1)//half
        stacks = []
        for z in zs:
            for stack in stacks:
                if stack[-1] >= z+step:
                    stack.append(z)
                    break
            else:
                stacks.append([z])
        assert len(stacks) <= R and all(len(s) <= 1+w//step for s in stacks)
    return len(cells)


def small():
    count = Counter()
    for n in range(2,9):
        for shape in shapes(n):
            src = flatten(shape)
            oracle = costs(src)
            count['shapes'] += 1
            for mask in range(1 << (n-1)):
                physical,image,boundary = translated(src,mask)
                depth = depths(physical)
                count['translations'] += 1
                plans = {}
                for v,(errors,e,B) in oracle.items():
                    target = image[v]
                    extra = depth[target]-e
                    if B not in plans:
                        rows = skeleton(physical,boundary,B)
                        count['cells'] += audit_rows(rows,B)
                        plans[B] = [encode(rows,B,bits) for bits in (0,3,128)]
                    for bits,msg in zip((0,3,128),plans[B]):
                        assert msg.bit_length() <= bits
                        # Independent hit at the tightest path padding bound.
                        sim = Trace(physical,2,target)
                        result = phase(sim,B,bits,msg,extra)
                        assert result.found and sim.accepted() and sim._saved == [None]*2
                        assert sim.steps == result.logical == len(sim.discovered)
                        count['marks'] += 1
                        # Unknown padding, all-reject transcript.
                        sim = Trace(physical,2)
                        result = phase(sim,B,bits,msg)
                        assert not result.found and target in sim.discovered
                        assert sim.steps == result.logical == len(sim.discovered)
                        count['reject'] += 1
                    bits = 32
                    msg = encode_capped(skeleton(physical,boundary,B),B,bits)
                    sim = Trace(physical,2,target)
                    assert phase_capped(sim,B,bits,msg,extra).found
                    assert sim.accepted() and sim.steps == len(sim.discovered)
                    count['interval_hits'] += 1
                    count['obligations'] += 1
    return dict(count)


def windows(n,h,d,chosen=()):
    """n windows, each with h parents. Return origin and forced expansion."""
    assert 1 <= d <= h and n > 0
    m = n*h
    rows,children = [], []
    selected = set(chosen)
    assert all(0 <= i < m for i in selected)
    for i in range(m):
        start = 6*m+1-2*d*(i//h+(i in selected))
        rows.append((i+1,start+d-1-i))
        children.extend((i,s,d) for s in range(start,start+d))
    src = materialize(m,rows,children)
    mask = 0
    for i in selected:
        v = src[i][1]
        for _ in range(2*d):
            assert len(src[v]) == 1
            v = src[v][0]
            mask |= 1 << (v-1)
    return src,mask


def origins(n,h,d):
    m = n*h
    B = 8*m*m
    tree,_ = windows(n,h,d)
    first = len(tree)-m*d*d
    choices = set()
    for names in product(range(h),repeat=n**3):
        picks = frozenset(i//(n*n)*h+j for i,j in enumerate(names))
        choices.add(picks)
    cells = forced = 0
    for picks in choices:
        src,mask = windows(n,h,d,picks)
        physical,image,boundary = translated(src,mask)
        assert physical == tree and mask.bit_count() == 2*d*len(picks)
        oracle = costs(src)
        eligible = {image[v] for v,(_,_,price) in oracle.items() if price <= B}
        for i in picks:
            for j in range(d):
                assert first+(i*d+j+1)*d-1 in eligible
                forced += 1
        rows = skeleton(tree,boundary,B)
        cells += audit_rows(rows,B)
        bits = n**3-1
        sim = Trace(tree,2)
        phase(sim,B,bits,encode(rows,B,bits),2*d)
        assert eligible <= sim.discovered.keys()
    return dict(n=n,h=h,d=d,words=h**(n**3),origins=len(choices),
                selected_terminals=forced,cells=cells)


def run():
    if not __debug__:
        raise RuntimeError("checks require assertions")
    for length in range(1,7):
        for caps in product(range(4),repeat=length):
            i,j,v = best(caps,0,len(caps))
            assert v == max(caps[i:j]) and all(
                (j-i)*(max(caps[l:r])+1) >= (r-l)*(v+1)
                for l in range(length) for r in range(l+1,length+1))
    for B,bits in product((1,7,13,31,64,1024,4095),(0,1,2,16,100,1024)):
        ls = layout(B,bits)
        assert sum(c.size for c in ls) <= bits
        assert all(c.size <= min(c.m,2*(B//c.m)+1) for c in ls)
    # An infinite branch does not prevent finite skeleton construction.
    cycle = [[1,2],[3,4],[2,2],[],[5,6],[],[]]
    for bits in (0,4,128):
        B = 6
        # Use an unfolded depth map by recording starts directly.
        rows = [tuple(range(2,2*B+1)),(3,)]
        sim = Trace(cycle,2,6)
        assert phase(sim,B,bits,encode(rows,B,bits)).found
    return dict(small=small(),windows=[origins(*args) for args in
                [(1,10,10),(2,2,2),(2,3,2),(2,4,4)]])


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
