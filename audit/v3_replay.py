"""Check Appendix A by shortest paths, including unequal atomic costs and split masses."""
from collections import Counter
from fractions import Fraction
from heapq import heappop, heappush
from itertools import combinations
import json

from audit.ranked_snapshots import shapes
from audit.verify_segments import flatten


def minima(tree, costs, slots):
    """Dijkstra search with explicit zero-cost administrative operations."""
    initial = (0, (), 0)
    heap = [(0, initial)]
    dist = {initial: 0}
    best = {}
    while heap:
        work, state = heappop(heap)
        if work != dist[state]:
            continue
        v, saved, mask = state
        best.setdefault(mask, work)
        # Explicit zero-cost changes also permit arbitrary restore/save sequences.
        moves = [((0, saved, mask), 0)]
        for i, u in enumerate(saved):
            moves.append(((u, saved, mask), 0))
            moves.append(((v, saved[:i] + saved[i+1:], mask), 0))
        if len(saved) < slots and v and v not in saved:
            moves.append(((v, tuple(sorted(saved + (v,))), mask), 0))
        for w in tree[v]:
            seen = mask if tree[w] else mask | (1 << w)
            moves.append(((w, saved, seen), costs[w]))
        for nxt, fee in moves:
            new = work + fee
            if nxt not in dist or dist[nxt] > new:
                dist[nxt] = new
                heappush(heap, (new, nxt))
    return best


def prices(tree, costs, slots):
    """Enumerate every cut set, retaining the original root's mass."""
    paths = {0: ()}
    mass = {0: Fraction(1)}
    scores = {}
    for v, children in enumerate(tree):
        if children:
            # Deliberately lose one quarter of mass at binary forks.
            for w, factor in zip(children, (1,) if len(children) == 1 else
                                 (Fraction(1, 4), Fraction(1, 2))):
                paths[w] = paths[v] + (w,)
                mass[w] = mass[v] * factor
            continue
        path = paths[v]
        candidates = []
        for size in range(slots + 1):
            for cuts in combinations(range(1, len(path)), size):
                ends = (0,) + cuts + (len(path),)
                candidates.append(max(sum(costs[w] for w in path[i:j]) / mass[path[j-1]]
                                      for i, j in zip(ends, ends[1:])))
        scores[v] = min(candidates)
    return scores, mass


def audit():
    totals = Counter()
    for n in range(2, 9):
        for shape in shapes(n):
            tree = flatten(shape)
            totals['trees'] += 1
            costs = [0] + [1 + (3*i + n) % 5 for i in range(1, n)]
            for slots in range(3):
                scores, mass = prices(tree, costs, slots)
                best = minima(tree, costs, slots)
                assert len(best) == 2**len(scores)
                for mask, work in best.items():
                    if not mask:
                        continue
                    totals['nonempty_sets'] += 1
                    visited = [v for v in scores if mask & (1 << v)]
                    for b in {scores[v] for v in visited}:
                        charge = b * sum(mass[v] for v in visited if scores[v] >= b)
                        assert charge <= work, (tree, slots, mask, b, charge, work)
                        totals['thresholds'] += 1
                        totals['equalities'] += int(charge == work)
    return totals


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
