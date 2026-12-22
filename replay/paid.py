"""Exact full-coverage replay with vertex-dependent checkpoint charges.

A save keeps the active state live. A restore keeps the saved copy. Costs
are nonnegative integers in the same units as the positive edge weights.
"""
from math import inf

from .curve import curve, fast_plan
from .planner import dimensions


def _validate(nodes, cost, save, restore):
    leaves = dimensions(nodes, cost)
    for fees in (save, restore):
        if (len(fees) != len(nodes) or fees[0] != 0
                or any(type(x) is not int or x < 0 for x in fees)):
            raise ValueError('expected nonnegative charges and a free root')
    return leaves


def _contract(nodes, cost, restore):
    """Telescope prices. Bypass internal vertices with no positive saving."""
    parent = [0]*len(nodes)
    price = [0]*len(nodes)
    index = [0]*len(nodes)
    reduced, weights, original = [[]], [0], [0]
    for v, cs in enumerate(nodes):
        for c in cs:
            parent[c] = v
            arrival = price[v]+cost[c]
            price[c] = min(arrival, restore[c]) if nodes[c] else 0
            if arrival == price[c]:
                index[c] = index[v]
            else:
                index[c] = len(reduced)
                reduced[index[v]].append(index[c])
                reduced.append([])
                weights.append(arrival-price[c])
                original.append(c)
    return reduced, weights, original, parent


def _expand(forest, original, parent):
    """Insert unary chains above each contracted occurrence, without recursion."""
    work = [(tree, 0, False) for tree in reversed(forest)]
    built = []
    while work:
        (i, branches), ancestor, ready = work.pop()
        v = original[i]
        if branches and not ready:
            work.append(((i, branches), ancestor, True))
            work.extend((tree, v, False) for tree in reversed(branches))
            continue
        children = ()
        if branches:
            children = tuple(built[-len(branches):])
            del built[-len(branches):]
        node = v, children
        while parent[v] != ancestor:
            v = parent[v]
            node = v, (node,)
        built.append(node)
    return tuple(built)


def _merge(cs, tables):
    """Min-plus convolution by allowed count of maximum-rank roots."""
    total = [0]
    splits = []
    for c in cs:
        row = tables[c]
        last = []
        merged = []
        for m in range(len(total)+len(row)-1):
            best, take = min((total[m-j]+row[j], j) for j in
                             range(max(0, m-len(total)+1), min(len(row), m+1)))
            merged.append(best)
            last.append(take)
        splits.append(last)
        total = merged
    return total, splits


def _prices(nodes, cost, save, restore, leaves):
    """Possible incoming surcharges, each determined by the last saved ancestor."""
    incoming = [set() for _ in nodes]
    incoming[0].add(0)
    for v, cs in enumerate(nodes):
        if not cs:
            continue
        outgoing = {p+cost[v] for p in incoming[v]}
        if (max(outgoing)-restore[v])*(leaves[v]-1) > save[v]:
            outgoing.add(restore[v])
        for c in cs:
            incoming[c] = outgoing
    return incoming


def _solve(nodes, cost, save, restore, leaves, budget, recover):
    prices = _prices(nodes, cost, save, restore, leaves)
    choices = {}
    splits = {}
    curves = []
    previous = {}
    for s in range(budget+1):
        tables = {}
        for v in reversed(range(1, len(nodes))):
            cs = nodes[v]
            size = leaves[v]
            joint = {}

            def combine(price):
                if price not in joint:
                    row, split = _merge(cs, {c: tables[c, price] for c in cs})
                    joint[price] = row
                    if recover:
                        splits[s, v, price] = split
                return joint[price]

            for p in prices[v]:
                a = p+cost[v]
                if not cs:
                    row = [a, a] if s else [inf, a]
                elif not s:
                    row = [inf]*size+[sum(tables[c, a][-1] for c in cs)]
                else:
                    plain = combine(a)
                    r = restore[v]
                    saving = a-r
                    use = saving*(size-1) > save[v]
                    joined = combine(r) if use else None
                    row = [previous[v, p]]
                    decision = [None]
                    for m in range(1, size+1):
                        best, action = row[-1], decision[-1]
                        if plain[m] < best:
                            best, action = plain[m], (a, m, False)
                        if use:
                            candidate = save[v]+saving*m+joined[m]
                            if candidate < best:
                                best, action = candidate, (r, m, True)
                        row.append(best)
                        decision.append(action)
                    if recover:
                        choices[s, v, p] = decision
                tables[v, p] = row
        previous = {key: row[-1] for key, row in tables.items()}
        curves.append(sum(previous[c, 0] for c in nodes[0]))
    if not recover:
        return curves

    # Each vertex receives one subproblem. Each child contributes a forest.
    request = {c: (budget, 0, leaves[c]) for c in nodes[0]}
    pack = {}
    for v in range(1, len(nodes)):
        cs = nodes[v]
        if not cs:
            continue
        s, p, m = request[v]
        while s and choices[s, v, p][m] is None:
            s -= 1
            m = leaves[v]
        if not s:
            for c in cs:
                request[c] = 0, p+cost[v], leaves[c]
            continue
        price, q, join = choices[s, v, p][m]
        if join:
            pack[v] = s
        for c, split in zip(reversed(cs), reversed(splits[s, v, price])):
            take = split[q]
            request[c] = s, price, take
            q -= take

    forests = {}
    for v in reversed(range(1, len(nodes))):
        if not nodes[v]:
            forests[v] = [((v, ()), 0)]
            continue
        items = [item for c in nodes[v] for item in forests.pop(c)]
        if v not in pack:
            forests[v] = [((v, (tree,)), rank) for tree, rank in items]
            continue
        s = pack[v]
        low = [item for item in items if item[1] < s]
        high = [item for item in items if item[1] == s]
        # A highest rank goes last. At most one occurrence of v branches.
        if not high:
            i = max(range(len(low)), key=lambda i: low[i][1])
            low.append(low.pop(i))
        group = low+high[:1]
        rank = max([group[-1][1]]+[r+1 for _, r in group[:-1]])
        first = (v, tuple(tree for tree, _ in group)), rank
        forests[v] = [first]+[((v, (tree,)), s) for tree, _ in high[1:]]
    return curves[-1], tuple(tree for c in nodes[0] for tree, _ in forests[c])


def paid_curve(nodes, cost, save, restore):
    """All minimum total costs through the last potentially useful budget."""
    leaves = _validate(nodes, cost, save, restore)
    if not any(save):
        reduced, weights, _, _ = _contract(nodes, cost, restore)
        return curve(reduced, weights)
    return _solve(nodes, cost, save, restore, leaves, leaves[0].bit_length()-1, False)


def paid_plan(nodes, cost, save, restore, slots):
    """Return the minimum cost and a forest compatible with replay commands."""
    if type(slots) is not int or slots < 0:
        raise ValueError('expected a nonnegative slot count')
    leaves = _validate(nodes, cost, save, restore)
    if not any(save):
        reduced, weights, original, parent = _contract(nodes, cost, restore)
        value, forest = fast_plan(reduced, weights, slots)
        return value, _expand(forest, original, parent)
    budget = min(slots, leaves[0].bit_length()-1)
    return _solve(nodes, cost, save, restore, leaves, budget, True)
