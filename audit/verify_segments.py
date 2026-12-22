"""Exact small-tree checks. Run python -m audit.verify_segments."""
from collections import deque
from functools import cache
from itertools import combinations

from snapshot_segments import path_budget, phase
from snapshot_tradeoff import Simulator


@cache
def shapes(size):
    """Unordered rooted unary/binary trees, one orientation per shape."""
    if size == 1:
        return ((),)
    rows = [(t,) for t in shapes(size-1)]
    for a in range(1, (size-1)//2+1):
        b = size-1-a
        for left in shapes(a):
            for right in shapes(b):
                if a != b or left <= right:
                    rows.append((left, right))
    return tuple(rows)


def flatten(shape):
    nodes = []

    def build(tree):
        v = len(nodes)
        nodes.append([])
        nodes[v].extend(build(t) for t in tree)
        return v
    build(shape)
    return nodes


def reference(route, slots):
    """Check every partition instead of using greedy thresholds."""
    n = len(route)
    if not n:
        return 0
    inv = [1 << route[:i].count(2) for i in range(n+1)]
    best = n*inv[-1]
    for count in range(min(slots, n-1)+1):
        for cuts in combinations(range(1, n), count):
            ends = (0,)+cuts+(n,)
            best = min(best, max((b-a)*inv[b] for a, b in zip(ends, ends[1:])))
    return best


def exact_subsets(nodes, slots):
    """Shortest forward work reaching each exact visited-leaf mask.

    Active vertex, saved mask, visited mask. Allow free reset, restore,
    eviction and save in arbitrary order, even between forward steps.
    """
    initial = 0, 0, int(not nodes[0])
    queue = deque([(initial, 0)])
    distance = {initial: 0}
    best = {}
    while queue:
        state, cost = queue.popleft()
        if distance[state] != cost:
            continue
        v, saved, seen = state
        best.setdefault(seen, cost)
        moves = [(0, saved, seen, 0)]
        if v and saved.bit_count() < slots:
            moves.append((v, saved | (1 << v), seen, 0))
        rest = saved
        while rest:
            bit = rest & -rest
            rest -= bit
            moves.append((bit.bit_length()-1, saved, seen, 0))
            moves.append((v, saved ^ bit, seen, 0))
        for child in nodes[v]:
            more = seen if nodes[child] else seen | (1 << child)
            moves.append((child, saved, more, 1))
        for new_v, new_saved, new_seen, extra in moves:
            new = new_v, new_saved, new_seen
            if new not in distance or cost+extra < distance[new]:
                distance[new] = cost+extra
                insert = queue.append if extra else queue.appendleft
                insert((new, cost+extra))
    return best


class Recording(Simulator):
    def __init__(self, nodes, slots):
        super().__init__(nodes, slots)
        self.visited = set()

    def accepted(self):
        self.visited.add(self._active)
        return False


def check(limit=9):
    trees = masks = phases = 0
    for size in range(2, limit+1):
        for shape in shapes(size):
            trees += 1
            nodes = flatten(shape)
            routes = [()] * size
            for v, children in enumerate(nodes):
                for child in children:
                    routes[child] = routes[v]+(len(children),)
            scale = 1 << max(r.count(2) for r in routes)
            weights = [scale >> r.count(2) for r in routes]
            for slots in range(3):
                scores = [reference(r, slots) for r in routes]
                if scores != [path_budget(r, slots) for r in routes]:
                    raise ArithmeticError(('partition', shape, slots))
                for mask, cost in exact_subsets(nodes, slots).items():
                    if not mask:
                        continue
                    masks += 1
                    leaves = [v for v in range(size) if mask >> v & 1]
                    for level in {scores[v] for v in leaves}:
                        mass = sum(weights[v] for v in leaves if scores[v] >= level)
                        # Test the stronger NLUS–Nodus converse (docs/nlus-nodus.md).
                        if level*mass > cost*scale:
                            raise ArithmeticError(('lower', shape, slots, mask, level))
                for B in {b for x in scores for b in (x-1, x) if b > 0}:
                    phases += 1
                    sim = Recording(nodes, slots)
                    phase(sim, B, slots)
                    if (sim.steps > (slots+1)*B or
                            sim.visited != {i for i, x in enumerate(scores) if x <= B}):
                        raise ArithmeticError(('upper', shape, slots, B))
    return trees, masks, phases


if __name__ == '__main__':
    print('trees, nonempty mask/slot pairs, phases:', check())
