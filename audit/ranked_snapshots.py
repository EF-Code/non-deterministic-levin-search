"""Independent leaf scores, online traces and offline costs for the snapshot note."""
from functools import lru_cache
import json

from audit.ranked_profiles import price
from audit.snapshot_frontier import extremal, family, materialize, rule
from audit.verify_segments import flatten
from ranked_snapshots import phase
from replay.curve import curve
from snapshot_tradeoff import Simulator


@lru_cache(maxsize=None)
def shapes(n):
    if n == 1:
        return ((),)
    rows = [(left,) for left in shapes(n - 1)]
    for size in range(1, n - 1):
        rows.extend((left, right) for left in shapes(size) for right in shapes(n - 1 - size))
    return tuple(rows)


class Trace(Simulator):
    def __init__(self, nodes, slots, goal=None):
        super().__init__(nodes, slots, goal)
        self.discovered = {}
        self.peak = 0

    def step(self, direction):
        super().step(direction)
        self.discovered.setdefault(self._active, self.steps)

    def save(self, slot):
        super().save(slot)
        self.peak = max(self.peak, sum(x is not None for x in self._saved))


def routes(tree):
    """Enumerate full paths as sequences of (arity,direction) pairs."""
    stack = [(0, ())]
    while stack:
        v, route = stack.pop()
        if not tree[v]:
            yield v, route
        for direction, child in enumerate(tree[v]):
            stack.append((child, route + ((len(tree[v]), direction),)))


def scores(tree, policy, d):
    # Extract complete chains from leaf words. Sort the full tuples, never
    # looking at the phase's stream counters, timeouts or discovery order.
    chains = {}
    for leaf, route in routes(tree):
        key = tuple(i for i, (_, bit) in enumerate(route) if bit)
        start = key[-1] if key else 0
        chains[key] = (leaf, len(route) - start)
    values, history = {}, {}
    for key in sorted(chains, key=lambda word: (len(word), word)):
        history.setdefault(len(key), [])
        earlier = history[len(key)]
        m = sorted(earlier, reverse=True)[d] if len(earlier) > d else 0
        leaf, duration = chains[key]
        values[key] = (leaf, len(earlier) + 1, m, duration)
        earlier.append(duration)
    result = {}
    for key, (leaf, _, _, _) in values.items():
        required = 0
        for level in range(len(key) + 1):
            _, rank, earlier, full = values[key[:level]]
            start = key[level - 1] if level else 0
            distance = key[level] + 1 - start if level < len(key) else full
            required = max(required, rank * price(distance, earlier, policy))
        result[leaf] = (len(key), required)
    return result


def small():
    count = dict(shapes=0, phases=0, eligible=0, hits=0, replays=0, extra=0)
    bounds = {}

    def bound(b, h, p, d):
        key = (b, h, p, d)
        if key not in bounds:
            bounds[key] = extremal(*key)[0]
        return bounds[key]

    for n in range(2, 11):
        for shape in shapes(n):
            tree = flatten(shape)
            count["shapes"] += 1
            for policy, d in (("1", 0), ("2", 0), ("adaptive", 1)):
                cost = scores(tree, policy, d)
                for b in (1, 2, 4, 8):
                    for h in (1, 2, 3):
                        wanted = {v for v, (j, val) in cost.items() if j <= h and val <= b}
                        reference = None
                        costs = []
                        for slots in range(h, -1, -1):
                            sim = Trace(tree, slots)
                            result = phase(sim, b, h, slots, rule(policy), ignore=d)
                            seen = tuple(sim.discovered)
                            if reference is None:
                                reference = seen
                                assert sim.steps == len(seen) <= bound(b, h, policy, d)
                            assert not result.found and len(seen) == result.logical
                            assert seen == reference and wanted.issubset(seen)
                            assert all(x is None for x in sim._saved)
                            costs.append(sim.steps)
                            count["phases"] += 1
                            count["eligible"] += len(wanted)
                            count["replays"] += sim.steps - result.logical
                            count["extra"] += len((set(cost) & set(seen)) - wanted)
                            # Verify every eligible single mark on shapes up to 7 vertices.
                            if n <= 7:
                                for leaf in wanted:
                                    hit = Trace(tree, slots, leaf)
                                    out = phase(hit, b, h, slots, rule(policy), ignore=d)
                                    assert out.found and hit.accepted()
                                    assert all(x is None for x in hit._saved)
                                    count["hits"] += 1
                        assert max(costs) == costs[-1]
    return count


def sharp():
    cases = leaves = 0
    for b in (1, 2, 3, 4, 5, 8, 9, 12, 16, 24, 32, 64, 128):
        for p in ("1", "2", "4", "adaptive"):
            for d in range(3):
                for h in range(1, 5):
                    work, plan = extremal(b, h, p, d)
                    tree = materialize(plan)
                    scores_by_leaf = scores(tree, p, d)
                    assert all(j <= h and price_ <= b for j, price_ in scores_by_leaf.values())
                    count = Trace(tree, h)
                    phase(count, b, h, h, rule(p), ignore=d)
                    assert work == count.steps == len(count.discovered) == len(tree) - 1
                    cases += 1
                    leaves += len(scores_by_leaf)
    return dict(trees=cases, eligible_leaves=leaves)


def scaling():
    records = []
    for h in (1, 2, 3):
        for m in (2, 4, 8, 16):
            nodes = family(m, h)
            b = 3 * m ** h
            oracle = curve(nodes, [0] + [1] * (len(nodes) - 1))
            executions = []
            for slots in range(h + 1):
                sim = Trace(nodes, slots)
                record = phase(sim, b, h, slots, bounded_one)
                assert record.logical == len(nodes) - 1 == len(sim.discovered)
                best = oracle[min(slots, len(oracle) - 1)]
                assert sim.steps >= best
                if slots == h - 1:
                    assert best >= m ** (h + 1)
                if slots == h:
                    assert sim.steps == best
                executions.append(dict(slots=slots, offline=best, online=sim.steps,
                                       saves=sim.saves, restores=sim.restores))
            assert max(run["online"] for run in executions) == executions[0]["online"]
            records.append(dict(levels=h, m=m, budget=b, edges=len(nodes) - 1,
                                schedules=executions))
    return records


def endless():
    # 10* keeps requesting choices. A further 1 there rejects. The only accepting path is 011.
    # With hard ratio one and d=0, the first level-one run blocks the second.
    nodes = [[1, 2], [3, 4], [2, 3], [], [5, 6], [], []]
    rows = []
    for variant in ("exit", "both_loop"):
        nodes[2] = [2, 3] if variant == "exit" else [2, 2]
        for slots in (0, 1, 2):
            for horizon, b in ((None, 8), (2, 8), (3, 8), (4, 8), (4, 12)):
                sim = Simulator(nodes, slots, goal=6)
                outcome = phase(sim, b, 2, slots, bounded_one, horizon=horizon)
                score = ((2 * horizon if variant == "exit" else
                          max(2 * horizon, horizon * (horizon - 1)))
                         if horizon in (3, 4) else None)
                assert outcome.found == (score is not None and b >= score)
                rows.append(dict(variant=variant, slots=slots, horizon=horizon, budget=b,
                                 score=score, hit=outcome.found, work=sim.steps,
                                 edges=outcome.edges))
    return rows


bounded_one = rule("1")


if __name__ == "__main__":
    print(json.dumps(dict(exhaustive=small(), extremal=sharp(), endless=endless(), scaling=scaling()),
                     indent=2))
