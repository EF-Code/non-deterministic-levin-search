"""Finite checks for the hidden-boundary search and its lower bound."""
from collections import Counter
from functools import lru_cache
from itertools import product
import json

from audit.cutoff_frontier import materialize
from audit.ranked_snapshots import Trace, shapes
from audit.verify_segments import flatten
from multi_horizon import strict_phase
from ..skew import instance
from ..transport import costs, expand
from .search import adaptive_phase, blind_phase, guesses


def small():
    stats = Counter()
    for n in range(2, 9):
        for shape in shapes(n):
            source = flatten(shape)
            oracle = costs(source)
            stats['shapes'] += 1
            for mask in range(1 << (n-1)):
                tree, image = expand(source, mask)
                stats['translations'] += 1
                depth = [0] * len(tree)
                for u, row in enumerate(tree):
                    for v in row:
                        depth[v] = depth[u]+1
                for v, (h, e, b) in oracle.items():
                    target = image[v]
                    extra = depth[target]-e
                    stats['eligible'] += 1
                    stats[f'errors_{h}'] += 1
                    for slots in (2, 1, 0):
                        sim = Trace(tree, slots, target)
                        out = blind_phase(sim, b, extra, slots)
                        assert out.found and sim.accepted() and sim._saved == [None]*slots
                        assert out.logical == len(sim.discovered)
                        if slots == 2:
                            assert out.logical == sim.steps
                            path = list(sim.discovered)
                        assert list(sim.discovered) == path
                        stats['marked'] += 1
                        sim = Trace(tree, slots, target)
                        trials = adaptive_phase(sim, b, slots)
                        assert trials[-1][1].found and sim.accepted() and sim._saved == [None]*slots
                        stats['adaptive'] += 1
                    # No named target or boundary information is passed on rejection.
                    sim = Trace(tree, 2)
                    out = blind_phase(sim, b, extra)
                    assert not out.found and target in sim.discovered
                    assert out.logical == sim.steps == len(sim.discovered)
                    stats['reject'] += 1
    return dict(stats)


def aligned(m, d, origin=None):
    """All physical windows start at A. In source i only window i shifts."""
    assert 1 <= d <= m
    parents, tails = [], []
    for i in range(m):
        a = 6*m + 1 - (2*d if i == origin else 0)
        parents.append((i+1, a+d-1-i))
        tails.extend((i, s, d) for s in range(a, a+d))
    return materialize(m, parents, tails)


def origins(m,d,eligible=None):
    """Explicitly construct each possible origin and re-expand to the SAME tree."""
    physical = aligned(m,d)
    b = 8*m*m
    goals = [len(physical)-1-i*d for i in range(m*d)][::-1]
    groups = set()
    high = 0
    for i in range(m):
        src = aligned(m,d,i)
        node = src[i][1]
        mask = 0
        for _ in range(2*d):
            assert len(src[node]) == 1
            node = src[node][0]
            mask |= 1 << (node-1)
        assert mask.bit_count() == 2*d
        expanded, image = expand(src,mask)
        assert expanded == physical
        oracle = costs(src)
        actual = {image[v] for v,(_,_,price) in oracle.items() if price <= b}
        required = {v for v,row in enumerate(physical) if not row}
        for q,v in enumerate(goals):
            if (q+1)*d > b and q//d != i:
                required.remove(v)
        assert actual == required
        if eligible is not None:
            eligible.append(actual)
        for j in range(d):
            v = len(src) - m*d*d + (i*d+j+1)*d - 1
            level, _, price = oracle[v]
            assert level == 2 and price <= b
            groups.add(image[v])
            high = max(high,price)
    assert groups == set(goals)
    return high


def family(m,d):
    b = 8*m*m
    tree = aligned(m,d)
    goals = set(range(len(tree)-1,len(tree)-1-m*d*d,-d))
    row = dict(m=m,d=d,b=b,padding=2*d,targets=m*d,necessary_tail_steps=m*d*d)
    # Main leaf and all predicted parent leaves qualify in every origin.
    forced = m + sum(6*m+d-i for i in range(m)) + m*d*d
    row['forced_edges'] = forced
    if m <= 10:
        row['largest_source_score'] = origins(m,d)
    for name in ('native','double','blind','adaptive'):
        sim = Trace(tree, 2)
        if name == 'native':
            out = strict_phase(sim,b)
        elif name == 'double':
            out = blind_phase(sim,2*b,0)
        elif name == 'blind':
            out = blind_phase(sim,b,2*d)
        else:
            trials = adaptive_phase(sim,b)
            out = trials[-1][1]
            assert [p for p,_ in trials] == list(guesses(b))
            assert len(trials) > 1
        assert not out.found and sim._saved == [None,None]
        visited = len(goals.intersection(sim.discovered))
        if name in ('blind','adaptive'):
            assert visited == len(goals) and sim.steps >= m*d*d
        row[name] = dict(covered=visited,steps=sim.steps)
    assert row['blind']['steps'] == forced == len(tree)-1
    assert row['native']['covered'] == min(m*d,b//d)
    assert row['double']['covered'] == min(m*d,2*b//d)
    return row


def skew(n,g):
    tree = instance(n,g,g)
    b = (n+1)*(2*n+1)
    row = dict(n=n, padding=g, b=b)
    for name in ('native','double','blind','adaptive'):
        sim = Trace(tree, 2, len(tree)-1)
        if name == 'native':
            out = strict_phase(sim,b)
        elif name == 'double':
            out = blind_phase(sim,2*b,0)
        elif name == 'blind':
            out = blind_phase(sim,b,g)
        else:
            out = adaptive_phase(sim,b)[-1][1]
        assert out.found == sim.accepted()
        if name != 'double':
            assert out.found == (name != 'native')
        row[name] = dict(hit=out.found, steps=sim.steps)
    return row


def advice(m):
    """Minimax partition by edge unions of literally rescored eligible leaves."""
    eligible = []
    origins(m,m,eligible)
    tree = aligned(m,m)
    parent = {v:u for u,row in enumerate(tree) for v in row}
    obligations = set()
    for leaves in eligible:
        edges = 0
        for v in leaves:
            while v:
                edges |= 1 << v
                v = parent[v]
        obligations.add(edges)
    # Duplicate obligations may share a message. It is also safe to
    # assign any subset to the same message as a containing obligation.
    masks = [a for a in obligations if not any(a != b and a & b == a for b in obligations)]
    full = (1 << len(masks))-1

    @lru_cache(None)
    def charge(group):
        edges = 0
        for i,mask in enumerate(masks):
            if group >> i & 1:
                edges |= mask
        return edges.bit_count()

    @lru_cache(None)
    def best(group,q):
        if q==1 or not group:
            return charge(group)
        cost = charge(group)
        sub = (group-1)&group
        while sub:
            cost = min(cost,max(charge(sub),best(group^sub,q-1)))
            sub = (sub-1)&group
        return cost

    amounts = [best(full,q) for q in range(1,m+1)]
    trunk = m+sum(7*m-i for i in range(m))
    assert amounts == [trunk + m*m*(8+(m-8+q-1)//q) for q in range(1,m+1)]
    return dict(m=m, distinct=len(obligations), maximal=len(masks), work_by_message_count=amounts)


def run():
    if not __debug__:
        raise RuntimeError("requires assertions")
    for b in range(1,10001):
        sequence = list(guesses(b))
        first = sequence[0]
        assert sequence[-1] == 3*b
        if len(sequence)>1:
            assert (first-1)**8 < b**3 <= first**8
            assert sequence[-2]**2 < b <= (sequence[-2]*2)**2
    for b,s in product((1,3,8,16), (0,1,2)):
        # One branch can be an infinite binary unfolding.
        sim = Trace([[1,2],[3,4],[2,2],[],[5,6],[],[]],s,6)
        out = blind_phase(sim,b,3*b,s)
        assert out.found == sim.accepted() and (b < 6 or out.found)
    return dict(small=small(), advice=[advice(m) for m in range(8,17)],
                skew=[skew(n,g) for n in (4,8,12,16,24,32) for g in (1,n//2,n)],
                aligned=[family(m,d) for m in (2,4,8,10,16,32,64)
                         for d in sorted({1,m//2,m})])


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
