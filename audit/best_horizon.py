"""Best-horizon audit. Run python -m audit.best_horizon without -O."""
from functools import lru_cache
import json
from math import isqrt

from audit.ranked_profiles import price
from audit.ranked_snapshots import Trace, routes, shapes
from audit.snapshot_frontier import materialize, rule
from audit.verify_segments import flatten
from ranked_snapshot_vm import PredictedVM
from ranked_vm import menu
from vm import Instruction, JUMP, WRITE0
from ranked_snapshots import best_horizon_phase, phase


def eligible(tree, policy, d):
    """Rebuild every truncated one-error list from complete terminal words."""
    runs = {}
    for v, word in routes(tree):
        choices = [i + 1 for i, (_, bit) in enumerate(word) if bit]
        if len(choices) <= 1:
            runs[choices[0] if choices else 0] = (v, len(word))
    perfect, depth = runs.pop(0)
    scores = {perfect: depth}
    last = max((end for _, end in runs.values()), default=0)
    for u in range(1, last + 1):
        earlier = []
        for k, (v, end) in sorted(runs.items()):
            if k > u:
                break
            if end <= u:
                m = sorted(earlier, reverse=True)[d] if len(earlier) > d else 0
                score = max(k, (len(earlier) + 1) * price(end - k + 1, m, policy))
                if v not in scores or score < scores[v]:
                    scores[v] = score
            earlier.append(min(end, u) - k + 1)
    return scores


def small():
    checked = marks = extra = 0
    for n in range(2, 11):
        for shape in shapes(n):
            tree = flatten(shape)
            for p, d in (("1", 0), ("2", 0), ("1", 1), ("adaptive", 1)):
                scores = eligible(tree, p, d)
                for b in (1, 2, 3, 4, 6, 8):
                    wanted = {v for v, score in scores.items() if score <= b}
                    sim = Trace(tree, 1)
                    out = best_horizon_phase(sim, b, rule(p), ignore=d)
                    assert not out.found and wanted.issubset(sim.discovered)
                    assert sim.steps == out.logical == len(sim.discovered) <= maximum(b, p, d)[0]
                    assert sim._saved == [None]
                    checked += 1
                    extra += len(set(sim.discovered).intersection(scores) - wanted)
                    for v in wanted:
                        hit = Trace(tree, 1, v)
                        out = best_horizon_phase(hit, b, rule(p), ignore=d)
                        assert out.found and hit.accepted() and hit._saved == [None]
                        marks += 1
    return dict(phases=checked, marks=marks, extra=extra)


@lru_cache(maxsize=None)
def maximum(b, p, d):
    """All admissible vectors, via the direct clipped-duration constraint."""
    count = 0
    best = (0, ())
    prices = {(t, m): price(t, m, p) for t in range(1, b + 1) for m in range(b + 1)}

    def extend(lengths, total):
        nonlocal best, count
        count += 1
        best = max(best, (total, lengths))
        i = len(lengths) + 1
        for t in range(1, b // i + 1):
            values = [min(c, i - j + t) for j, c in enumerate(lengths, 1)]
            m = sorted(values, reverse=True)[d] if len(values) > d else 0
            if i * prices[t, m] <= b:
                extend(lengths + (t,), total + t)

    extend((), b)
    return best[0], best[1], count


def diagrams():
    vectors = trees = 0
    for b in range(1, 15):
        for p, d in (("1", 0), ("2", 0), ("1", 1), ("adaptive", 1)):
            work, columns, count = maximum(b, p, d)
            tree = materialize(((b,), columns))
            if p == "1" and not d:
                assert work == b + sum(i * j <= b for i in range(1, b + 1)
                                       for j in range(i, b + 1))
            assert all(score <= b for score in eligible(tree, p, d).values())
            sim = Trace(tree, 1)
            best_horizon_phase(sim, b, rule(p), ignore=d)
            assert work == sim.steps == len(sim.discovered) == len(tree) - 1
            trees += 1
            vectors += count
    return dict(trees=trees, admissible_vectors=vectors)


def strict():
    records = []
    for b in range(1, 513):
        q = isqrt(b)
        columns = tuple(b // i - i + 1 for i in range(1, q + 1))
        tree = materialize(((b,), columns))
        best = Trace(tree, 1)
        best_horizon_phase(best, b, rule("1"))
        ordered = sum(b // i for i in range(1, b + 1))
        assert best.steps == b + (ordered + q) // 2 == len(tree) - 1
        # A single common truncation at B finds only the first alternative.
        fixed = Trace(tree, 1)
        phase(fixed, b, 1, 1, rule("1"), horizon=b)
        assert fixed.steps == 2 * b
        if b in (1, 4, 9, 16, 64, 256, 512):
            records.append(dict(budget=b, forks=q, common_b=fixed.steps,
                                best_horizon=best.steps, ordered_pairs=ordered))
    return records


def loops():
    rows = []
    for continuation in ([2], [2, 2]):
        # A one at the first fork never halts. A one at the second accepts.
        tree = [[1, 2], [3, 4], continuation, [], []]
        for b in (3, 4):
            sim = Trace(tree, 1, 4)
            hit = best_horizon_phase(sim, b, rule("1"))
            assert hit.found == (b == 4)
            assert sim._saved == [None]
            rows.append(dict(loop_arity=len(continuation), budget=b,
                             hit=hit.found, work=sim.steps))
    return rows


def vm_cutoffs():
    """Test a single VM phase with two divergent alternatives and a slow third."""
    program = list(menu("short", 8)["10"])
    for offset in (2, 7):
        program[offset] = Instruction(JUMP, offset)
    program[13] = Instruction(JUMP, len(program))
    program.extend([Instruction(WRITE0)] * 96)
    program.append(Instruction(JUMP, 40))
    b = 384
    targets = {i: "0" * (i - 1) + "10" for i in range(3, 9)}

    def run(name, horizons, d=0):
        steps = written = read = 0
        hits = []
        for pos, target in targets.items():
            for u in horizons:
                sim = PredictedVM(program, target, 1)
                if name == "best":
                    out = best_horizon_phase(sim, b, rule("1"))
                else:
                    out = phase(sim, b, 1, 1, rule("1"), ignore=d, horizon=u)
                assert sim.steps == out.logical and sim.saved == [None]
                steps += sim.steps
                written += sim.written
                read += sim.read
                if out.found:
                    assert sim.accepted() and "".join(sim.machine.output) == target
                    hits.append(pos)
                    break
        return dict(name=name, horizons=horizons, ignored=d, hits=hits,
                    steps=steps, written=written, read=read)

    # Beyond B+1 the loop at fork step 2 consumes B, closing the strict list.
    fixed = [run("fixed", [u]) for u in range(1, b + 2)]
    optimum = max(len(row["hits"]) for row in fixed)
    best = run("best", [None])
    assert optimum == 5 and best["hits"] == list(targets)
    rows = [run("unbounded", [None], d) for d in range(4)]
    rows.extend(fixed[u - 1] for u in (32, 48, 64, 128))
    rows.extend([best, run("tuned_pair", [48, 128])])
    return dict(budget=b, tested=len(fixed), max_common_hits=optimum, runs=rows)


if __name__ == "__main__":
    print(json.dumps(dict(small=small(), diagrams=diagrams(), strict=strict(), loops=loops(),
                          vm=vm_cutoffs()),
                     indent=2))
