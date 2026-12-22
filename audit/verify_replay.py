"""Explicit-state shortest paths, independent of the replay planner recurrence."""
from heapq import heappush, heappop
from math import inf
from random import Random

from audit.verify_segments import shapes, flatten


def shortest(nodes, cost, slots, save=None, restore=None, blocks=()):
    """State = active vertex, saved vertex set, set of leaves already reached."""
    save = [0]*len(nodes) if save is None else save
    restore = [0]*len(nodes) if restore is None else restore
    terminal = sum(1 << i for i, cs in enumerate(nodes) if not cs)
    start = (0, 0, int(not nodes[0]))
    best = {start: 0}
    todo = [(0, start)]
    while todo:
        work, state = heappop(todo)
        if best[state] != work:
            continue
        v, saved, seen = state
        if seen == terminal:
            return work
        moves = [(0, saved, seen, 0)]
        if saved.bit_count() < slots:
            moves.append((v, saved | 1 << v, seen, save[v]))
        rest = saved
        while rest:
            bit = rest & -rest
            rest -= bit
            target = bit.bit_length()-1
            moves.append((target, saved, seen, restore[target]))
            moves.append((v, saved ^ bit, seen, 0))
        for child in nodes[v]:
            updated = seen | ((1 << child) & terminal)
            # An optional weaker constraint than depth-first first visits.
            # Until the current leaf block finishes, forbid a new leaf outside it.
            if updated != seen and any(0 < (seen & b) < b and not (1 << child) & b
                                       for b in blocks):
                continue
            moves.append((child, saved, updated, cost[child]))
        for active, store, reached, charge in moves:
            new = active, store, reached
            if best.get(new, inf) > work+charge:
                best[new] = work+charge
                heappush(todo, (work+charge, new))
    raise ArithmeticError('unreachable cover')


def audit_plan(nodes, cost, slots, forest):
    """Execute the emitted plan and check contiguous first visits per subtree."""
    order = {0: 0}
    leaves = []
    work = 0

    def walk(parent, node, used):
        nonlocal work
        v, branches = node
        if v not in nodes[parent] or used > slots:
            raise AssertionError('bad parent link or slot overflow')
        if bool(nodes[v]) != bool(branches):
            raise AssertionError('bad termination')
        order.setdefault(v, len(order))
        work += cost[v]
        if not branches:
            leaves.append(v)
        for i, branch in enumerate(branches):
            walk(v, branch, used+int(i+1 < len(branches)))

    for node in forest:
        walk(0, node, 0)
    if len(order) != len(nodes) or len(set(leaves)) != len(leaves):
        raise AssertionError('incomplete or duplicate coverage')
    for v in range(len(nodes)):
        subtree = [v]
        for descendant in subtree:
            subtree.extend(nodes[descendant])
        if max(order[i] for i in subtree) != order[v]+len(subtree)-1:
            raise AssertionError('noncontiguous first visits')
    return work


def check(max_size=9):
    from replay.planner import plan
    from replay.curve import curve, fast_plan
    rng = Random(40)
    trees = cases = 0
    for n in range(1, max_size+1):
        for shape in shapes(n):
            nodes = flatten(shape)
            trees += 1
            for cost in ([0]+[1]*(n-1), [0]+[rng.randint(1, 50) for _ in range(n-1)]):
                optima = curve(nodes, cost)
                for slots in range(3):
                    result, forest = plan(nodes, cost, slots)
                    actual = audit_plan(nodes, cost, slots, forest)
                    expected = shortest(nodes, cost, slots)
                    fast, scheduled = fast_plan(nodes, cost, slots)
                    if (fast != optima[min(slots, len(optima)-1)] or fast != expected
                            or audit_plan(nodes, cost, slots, scheduled) != expected):
                        raise AssertionError(('fast', nodes, cost, slots))
                    if not result == actual == expected:
                        raise AssertionError((nodes, cost, slots, result, actual, expected))
                    cases += 1
    return trees, cases


if __name__ == '__main__':
    print('shapes, cases:', check())
