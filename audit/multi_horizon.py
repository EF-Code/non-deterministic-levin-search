"""Independent cutoff enumeration, transcript checks and separating families."""
from collections import Counter
import json

from audit.cutoff_frontier import materialize
from audit.ranked_snapshots import Trace, scores, shapes
from audit.snapshot_frontier import family
from audit.verify_segments import flatten
from multi_horizon import strict_phase
from ranked_snapshots import phase
from ranked_search import bounded


def brute(tree):
    """Literally cut the tree at every depth and rescore its full run lists."""
    depth = {0: 0}
    for i, row in enumerate(tree):
        for child in row:
            depth[child] = depth[i] + 1
    best = {}
    for u in range(1, max(depth.values()) + 1):
        cut = [row if depth.get(i, u) < u else [] for i, row in enumerate(tree)]
        for v, (level, score) in scores(cut, "1", 0).items():
            if tree[v]:
                continue
            if v in best:
                assert best[v][1] <= score
            else:
                best[v] = (level, int(score))
    return best


def small():
    totals = Counter()
    for n in range(2, 11):
        for shape in shapes(n):
            tree = flatten(shape)
            costs = brute(tree)
            totals['trees'] += 1
            for h in (2, 3):
                for b in range(1, n + 1):
                    wanted = {v for v, (lev, d) in costs.items() if lev <= h and d <= b}
                    for s in ([2, 1, 0] if h == 2 else [3]):
                        sim = Trace(tree, s)
                        out = strict_phase(sim, b, h, s)
                        seen = set(sim.discovered)
                        assert not out.found and not any(x is not None for x in sim._saved)
                        assert wanted <= seen and len(seen) == out.logical
                        if s == h:
                            assert out.logical == sim.steps
                            reference = tuple(sim.discovered)
                            pruned = [[v for v in row if v in seen] for row in tree]
                            assert all(lev <= h and score <= b for lev, score in brute(pruned).values())
                            totals["transcripts"] += 1
                        assert tuple(sim.discovered) == reference
                        totals["phases"] += 1
                        totals["extra"] += len((seen & costs.keys()) - wanted)
                        for v in wanted:
                            marked = Trace(tree, s, v)
                            hit = strict_phase(marked, b, h, s)
                            assert hit.found and marked.accepted()
                            assert marked.steps == sim.discovered[v] and marked._saved == [None] * s
                            totals["marks"] += 1
    return totals


def descending(n):
    b = 3 * n**4
    parents, tails = [], []
    for i in range(1, n + 1):
        first = n + 1 + 2 * (n - i) * n**2
        parents.append((i, first + n**2 - i))
        tails.extend((i - 1, k, n**2) for k in range(first, first + n**2))
    return b, materialize(n, parents, tails)


def bands(n):
    assert n > 0 and n & (n - 1) == 0
    parents, tails = [], []
    m = 1
    while m <= n:
        width = n**2 // m
        first = n**2 + 2*n + width
        for i in range(m, 2*m):
            k = n**2 + i
            parents.append((k, first + width - k))
            tails.extend((i - 1, s, 1) for s in range(first, first + width))
        m *= 2
    return 8*n**2, materialize(n**2 + 2*n - 1, parents, tails)


def scaled():
    rows = []
    for name, build, sizes in (
        ("descending", descending, (2, 4, 6, 8, 10, 12)),
        ("bands", bands, (2, 4, 8, 16)),
        ("nested", lambda n: (3*n*n, family(n, 2)), (2, 4, 8, 16, 32)),
    ):
        for n in sizes:
            b, tree = build(n)
            if n <= 3:
                assert max(value for _, value in brute(tree).values()) <= b
            steps = {}
            for slots in (2, 1, 0):
                if slots == 0 and name == "descending" and n > 8:
                    continue
                sim = Trace(tree, slots)
                out = strict_phase(sim, b, 2, slots)
                assert not out.found and len(tree) - 1 == out.logical == len(sim.discovered)
                if slots == 2:
                    assert out.logical == sim.steps
                    level_work = out.edges
                assert out.edges == level_work
                steps[str(slots)] = sim.steps
            if name == "descending":
                assert level_work[2] == n**5
            if name == "bands":
                assert level_work[2] == n**2 * n.bit_length()
                assert steps["0"] >= n**4 * n.bit_length()
            if name == "nested":
                assert steps["1"] >= n**3
            rows.append(dict(name=name, n=n, budget=b, work=level_work, steps=steps))
    return rows


def looping():
    # A 1 at the root enters an endless binary tree. The witness is 011.
    tree = [[1, 2], [3, 4], [2, 2], [], [5, 6], [], []]
    rows = []
    for s in (0, 1, 2):
        for b in (5, 6, 8):
            sim = Trace(tree, s, 6)
            result = strict_phase(sim, b, 2, s)
            assert result.found == (b >= 6)
            row = dict(slots=s, budget=b, union=result.found, steps=sim.steps)
            for u in (3, 4, None):
                fixed = Trace(tree, s, 6)
                hit = phase(fixed, b, 2, s, bounded(1), horizon=u)
                row[str(u)] = hit.found
            rows.append(row)
    return rows


if __name__ == "__main__":
    print(json.dumps(dict(small=small(), scaling=scaled(), looping=looping()), indent=2))
