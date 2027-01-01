"""Check the product comparison with explicit cutoffs and counted trees."""
from itertools import permutations
import json
from math import isqrt

from audit.best_horizon import eligible
from audit.ranked_snapshots import Trace, routes, shapes
from audit.snapshot_frontier import materialize, rule
from audit.verify_segments import flatten
from hyperbolic import product_phase
from ranked_snapshots import best_horizon_phase


def costs(b):
    full = sum(b // i for i in range(1, b + 1))
    return b + full, b + (full + isqrt(b)) // 2


def run(tree, b, mode, mark=None):
    sim = Trace(tree, 1, mark)
    if mode == "history":
        out = best_horizon_phase(sim, b, rule("1"))
    else:
        out = product_phase(sim, b, adaptive=(mode == "pivot"))
    assert sim.steps == out.logical == len(sim.discovered)
    assert sim.peak <= 1 and sim._saved == [None]
    assert out.found == sim.accepted() == (mark is not None)
    return sim


def local_scores(tree):
    result = {}
    rank = 0
    for leaf, path in sorted(routes(tree), key=lambda pair: pair[1], reverse=True):
        errors = [k for k, (_, direction) in enumerate(path) if direction]
        if not errors:
            result[leaf] = len(path)
        elif len(errors) == 1:
            rank += 1
            start = errors[0]
            result[leaf] = max(start + 1, rank * (len(path) - start))
    return result


def exhaustive():
    trees = cases = hits = extra = distinct = 0
    for n in range(2, 11):
        for shape in shapes(n):
            trees += 1
            tree = flatten(shape)
            scores = eligible(tree, "1", 0)
            local = local_scores(tree)
            for b in range(1, n + 1):
                full, tri = costs(b)
                fixed = run(tree, b, "fixed")
                pivot = run(tree, b, "pivot")
                hist = run(tree, b, "history")
                seen = set(pivot.discovered)
                wanted = {v for v in scores if scores[v] <= b}
                product = {v for v in local if local[v] <= b}
                assert product == set(fixed.discovered) & set(local)
                assert wanted <= product and wanted <= seen
                assert fixed.steps <= full and pivot.steps <= tri and hist.steps <= tri
                assert seen <= set(fixed.discovered)
                assert set(hist.discovered) <= seen
                for v in wanted:
                    run(tree, b, "pivot", v)
                hits += len(wanted)
                cases += 1
                extra += len((seen & set(scores)) - wanted)
                distinct += seen != set(hist.discovered)
    return dict(trees=trees, cases=cases, marks=hits, extra_terminals=extra,
                differing_visited_sets=distinct)


def tight():
    rows = []
    for b in range(1, 257):
        full, tri = costs(b)
        # Same B forks, with the perfect terminal marked. Each side is
        # long enough to exhaust its fixed product allowance.
        cols = tuple(b // i for i in range(1, b + 1))
        tree = materialize(((b,), cols))
        assert run(tree, b, "fixed", b).steps == full
        assert run(tree, b, "pivot", b).steps == tri
        # Every terminal of the triangular construction must qualify.
        cols = tuple(b // i - i + 1 for i in range(1, isqrt(b) + 1))
        tree = materialize(((b,), cols))
        assert len(tree) - 1 == run(tree, b, "pivot", b).steps == tri
        if b <= 64:
            assert max(eligible(tree, "1", 0).values()) <= b
        if b in (1, 4, 16, 64, 128, 256):
            rows.append(dict(budget=b, fixed=full, pivot=tri))
    return rows


def order():
    rows = []
    for initial in sorted(set(permutations((1, 1, 4)))):
        cols = initial + (1,)
        tree = materialize(((4,), cols))
        score = int(eligible(tree, "1", 0)[len(tree) - 1])
        assert score == 4 * (4 - initial.index(4))
        rows.append(dict(lengths=cols, fourth_score=score))
    return rows


if __name__ == "__main__":
    print(json.dumps(dict(exhaustive=exhaustive(), tight=tight(), order=order()), indent=2))
