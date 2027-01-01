"""Executable separating family for strict two-error cutoff transport."""
import json
from audit.cutoff_frontier import materialize
from audit.ranked_snapshots import scores
from multi_horizon import strict_phase
from snapshot_tradeoff import Simulator


def instance(n, gap, padding):
    assert n >= 4 and 1 <= gap <= n and 0 <= padding <= gap
    e = n*n
    start = e - n - 1
    parents = [(1, 2)]
    tails = [(0, 2, e + gap - 1)]
    for i, k in enumerate(range(e - 2*n, start), 1):
        parents.append((k, e + gap - k + 1))
        tails.extend((i, e + j, 1) for j in range(1, gap + 1))
    parents.append((start, 2))
    tails.append((n, start+1, n+1+padding))
    return materialize(start, parents, tails)


def score(tree, end):
    depth = {0: 0}
    for i, row in enumerate(tree):
        for v in row:
            depth[v] = depth[i] + 1
    assert depth[len(tree)-1] == end
    cut = [row if depth[i] < end else [] for i, row in enumerate(tree)]
    return int(scores(cut, '1', 0)[len(tree)-1][1])


class Logical(Simulator):
    """Expose one logical edge with a checked unary expansion on the physical tree."""
    def __init__(self, tree, first, padding):
        super().__init__(tree, 2, goal=len(tree) - 1)
        self.first, self.padding = first, padding
        self.logical = 0

    def step(self, direction):
        self.logical += 1
        super().step(direction)
        if self.first <= self._active < self.first + 2*self.padding and (
                self._active-self.first) % 2 == 0:
            assert self.arity() == 1 and not self.accepted()
            super().step(0)


def check(n, gap):
    e = n*n
    base, padded = (instance(n, gap, t) for t in (0, gap))
    b, after = score(base, e), score(padded, e+gap)
    assert b == (n+1)*(2*n+1)
    assert after == max((n+1)*(2*n+1+gap), (2+(n-1)*gap)*(e+gap-1))
    source = Simulator(base, 2, len(base)-1)
    target = Simulator(padded, 2, len(padded)-1)
    # Subdivide the first gap unary edges after the last forced edge.
    logical = Logical(padded, len(padded)-n-gap, gap)
    assert strict_phase(source, b).found
    raw = strict_phase(target, b).found
    assert strict_phase(logical, b).found
    assert logical.logical == source.steps and logical.steps == source.steps + gap
    return dict(n=n, gap=gap, before=b, after=after, physical_hit=raw,
                source_steps=source.steps, physical_steps=target.steps,
                logical_hit=True, translated_steps=logical.steps)


if __name__ == '__main__':
    rows = [check(n, gap) for n in (4, 8, 12, 16, 24, 32)
            for gap in sorted({1, n//2, n})]
    print(json.dumps(rows, indent=2))
