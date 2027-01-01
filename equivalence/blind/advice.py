"""Many unlabelled shifts. Check both the source scores and the advice code."""
from itertools import combinations, product
from math import isqrt
import json

from ..transport import costs, expand
from audit.cutoff_frontier import materialize
from .check import aligned


def translated(m,d,mask):
    parents, tails, padding = [], [], 0
    for i in range(m):
        a = 6*m+1 - (2*d if mask >> i & 1 else 0)
        parents.append((i+1, a+d-1-i))
        tails.extend((i,s,d) for s in range(a,a+d))
    tree = materialize(m, parents, tails)
    for i in range(m):
        if mask >> i & 1:
            v = tree[i][1]
            for _ in range(2*d):
                assert len(tree[v]) == 1
                v = tree[v][0]
                padding |= 1 << (v-1)
    assert padding.bit_count() == 2*d*mask.bit_count()
    physical, image = expand(tree,padding)
    assert physical == aligned(m,d)
    admissible = {image[v] for v,(_,_,price) in costs(tree).items() if price <= 8*m*m}
    first = len(physical)-m*d*d
    assert {v for v in range(first) if not physical[v]} <= admissible
    return {(v-first)//d for v in admissible if v >= first}


def obligations(m,d,mask):
    limit = 8*m*m//d
    # Unshifted windows see all earlier windows. Shifted windows
    # see only earlier shifted ones. Both include their own prefix.
    seen = 0
    for i in range(m):
        early = mask >> i & 1
        for j in range(d):
            if (seen if early else i*d)+j < limit:
                yield i*d+j
        if early:
            seen += d


def encode(m,d,mask,bits):
    # Caller and decoder know m,d. A bucket is identified by residue.
    if bits == 0:
        return 0
    limit = 8*m*m//d
    message = 0
    for i in range(m):
        if limit > 0 and mask >> i & 1:
            message |= 1 << (i % bits)
            limit -= d
    return message


def cover(m,d,bits,message):
    assert 0 <= message < 1 << bits
    return {j for j in range(m*d) if j < 8*m*m//d or not bits or
            message >> ((j//d) % bits) & 1}


def design():
    """At width 20, eight messages buy no reduction. Nine suffice for one block."""
    m = d = 20
    t = 8
    mandatory = set(range(t*d))
    suffix = range(t,m)
    obligations_by_block = []
    for subset in combinations(suffix,t):
        mask = sum(1 << i for i in subset)
        targets = set(obligations(m,d,mask))
        assert targets == mandatory | {i*d+j for i in subset for j in range(d)}
        if len(obligations_by_block) in (0,247,494):
            assert translated(m,d,mask) == targets
        obligations_by_block.append(set(subset))
    counts = {}
    for width in (10,11):
        bins = [sum(s <= set(block) for s in obligations_by_block)
                for block in combinations(suffix,width)]
        counts[width] = max(bins)
    assert 9*counts[10] < len(obligations_by_block)
    # An 11-block omits one of the 12 names. By symmetry only
    # the number of distinct omissions matters.
    uncovered = [sum(set(range(t,t+q)) <= s for s in obligations_by_block)
                 for q in range(1,10)]
    assert uncovered[-2:] == [1,0]
    trunk = len(aligned(m,d))-1-m*d*d
    return dict(subsets=len(obligations_by_block), max_per_block=counts,
                uncovered=uncovered, work_8=trunk+20*d*d, work_9=trunk+19*d*d)


def audit():
    if not __debug__:
        raise RuntimeError("requires assertions")
    rows = []
    for m,d in [(5,3), (10,10), (12,11), (12,12)]:
        step = 1 if m < 10 else 67
        decoded = {}
        n = tests = 0
        for mask in range(1 << m):
            actual = set(obligations(m,d,mask))
            if mask % step == 0 or mask == (1 << m)-1:
                assert translated(m,d,mask) == actual
                n += 1
            for bits in (0,1,2,4,8,12,16):
                msg = encode(m,d,mask,bits)
                if (bits,msg) not in decoded:
                    decoded[bits,msg] = cover(m,d,bits,msg)
                assert actual <= decoded[bits,msg]
                tests += 1
        rows.append(dict(m=m,d=d,subsets=1<<m, literal=n, tests=tests))
    tuples = []
    for m,b in [(12,1),(12,2),(12,3),(10,4)]:
        d = isqrt(m*m//(b+1))
        sets = {}
        for word in product(range(m),repeat=b+1):
            mask = sum(1 << i for i in set(word))
            msg = encode(m,d,mask,b)
            sets.setdefault(msg,set()).update(word)
        assert len(sets) <= 1 << b and 2*max(map(len,sets.values())) >= m
        tuples.append(dict(m=m,bits=b,d=d,words=m**(b+1),messages=len(sets)))
    return dict(rows=rows,tuples=tuples,design=design())


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
