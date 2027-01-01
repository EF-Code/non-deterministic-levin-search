"""Finite witnesses for distortion at intermediate levels of the source cutoff.

Retain at most h errors after depth e. A predicted continuation stays
available when no further errors are allowed.
"""
from math import isqrt, comb, prod
import json

from .skew import score


def construct(h, j, e, a, padded):
    assert 1 <= j < h and h-j <= a <= e//8 and e >= 64
    root = isqrt(e)
    radius = max(root, a)
    widths = [min(root, e//radius)]
    for _ in range(1,j):
        assert a <= root
        widths.append(isqrt(widths[-1]))
    assert sum(widths[1:]) < radius and 2*radius >= h+a
    tree = [[]]

    def step(parent):
        tree[parent].append(len(tree))
        tree.append([])
        return len(tree)-1

    def post(v, remaining, left):
        if remaining:
            post(step(v), remaining-1, left)
            if left:
                post(step(v), remaining-1, left-1)

    def fan(v, depth, level):
        if level == j:
            for _ in range(e-depth):
                v = step(v)
            post(v, a, h-j)
        else:
            start = e-sum(widths[level:])+1
            assert depth < start
            for _ in range(start-1-depth):
                v = step(v)
            for k in range(start, start+widths[level]):
                old = v
                v = step(v)
                fan(step(old), k, level+1)

    main = step(0)
    # A long h-th level predecessor, with short lower-level runs.
    early = step(0)
    for _ in range(h-1):
        step(early)
        early = step(early)
    for _ in range(e+a-h):
        early = step(early)
    start = e-3*radius
    for k in range(2, e-2*radius):
        old = main
        main = step(old)
        if start <= k < start+widths[0]:
            fan(step(old), k, 1)
    for _ in range(h):
        step(main)
        main = step(main)
    for _ in range(2*radius+1-h + (a if padded else 0)):
        main = step(main)
    return tree, widths


def measure(tree, end):
    # Run decomposition on a tree clipped at end. Each frontier is already
    # ordered by parent then local step. The last fork at each level leads
    # to the winner. No use of any source width or binomial formula.
    level = [(0,0)]
    ranks, prices = [], []
    while level:
        below = []
        previous = 0
        for index,(node, depth) in enumerate(level):
            offset = depth if node == 0 else depth-1
            need = 0
            while depth < end and tree[node]:
                depth += 1
                if len(tree[node]) == 2:
                    below.append((tree[node][1],depth))
                    need = depth-offset
                node = tree[node][0]
            if index+1 < len(level):
                previous = max(previous, depth-offset)
        if below:
            assert need
        else:
            assert node == len(tree)-1 and depth == end
            need = depth-offset
        ranks.append(len(level))
        prices.append(max(need,previous))
        level = below
    return ranks, prices, max(r*p for r,p in zip(ranks,prices))


def check(h,j,e,a):
    stats = []
    for t in (0,a):
        tree, widths = construct(h,j,e,a,t)
        ranks, prices, cost = measure(tree,e+t)
        assert len(ranks) == h+1
        for i in range(1,h+1):
            count = prod(widths[:i]) if i <= j else prod(widths)*comb(t,i-j)
            assert ranks[i] == 2+count
        assert prices[h] == e+t-h+1
        if not t:
            assert cost <= 6*e
        if len(tree) <= 4000:
            assert cost == score(tree,e+t)
        stats.append(dict(nodes=len(tree),ranks=ranks,prices=prices,cost=cost))
    return dict(h=h,j=j,e=e,a=a,widths=widths,source=stats[0],target=stats[1])


def audit():
    rows = [check(h,j,e,a) for h in range(2,7) for j in range(1,h)
            for e in (64,256,1024) for a in sorted({h-j,5})]
    rows.extend(check(h,1,128,a) for h in range(2,6) for a in (11,16))
    rows.extend(check(3,2,e,1) for e in (4096,16384,65536))
    return rows


if __name__ == '__main__':
    print(json.dumps(audit(),indent=2))
