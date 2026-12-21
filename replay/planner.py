"""Offline minimum forward cost for a known rooted tree, equal-size slots.

A plan is a forest of (vertex, children) occurrences. Run each root from
reset. For each nonfinal child, retain the parent and run a copy. Give
the final child the original live state. Vertex zero is free to reset to.
"""
from math import inf


def rank(tree):
    """Extra slots required by this particular order."""
    _, children = tree
    return max((rank(c)+(i+1 < len(children)) for i, c in enumerate(children)),
               default=0)


def dimensions(children, cost):
    """Check the input and compute descendant leaf counts."""
    n = len(children)
    if (not n or len(cost) != n or cost[0] != 0
            or any(type(c) is not int or c <= 0 for c in cost[1:])):
        raise ValueError('invalid cost or slot count')
    if (any(any(c <= v for c in cs) for v, cs in enumerate(children))
            or sorted(c for cs in children for c in cs) != list(range(1, n))):
        raise ValueError('expected a topologically numbered rooted tree')
    leaves = [1]*n
    for v in reversed(range(n)):
        if children[v]:
            leaves[v] = sum(leaves[c] for c in children[v])
    return leaves


def plan(children, cost, slots):
    """Return (minimum work, executable forest). Parents precede children."""
    if type(slots) is not int or slots < 0:
        raise ValueError('expected a nonnegative slot count')
    n = len(children)
    leaves = dimensions(children, cost)
    slots = min(slots, leaves[0].bit_length()-1)
    value, choice, splits = {}, {}, {}
    for s in range(slots+1):
        for v in reversed(range(1, n)):
            # At most m trees of rank s, and arbitrarily many of lower rank.
            size = leaves[v]
            cs = children[v]
            if not s:
                value[s, v] = [inf]*size+[size*cost[v]+sum(value[0, c][-1] for c in cs)]
                continue
            best = [value[s-1, v][-1]]
            actions = [None]
            # Convolve child tables. Save only each last allocation.
            joint = [0]
            splits[s, v] = []
            for c in cs:
                cap = len(joint)-1
                row, allocation = [], []
                for q in range(cap+leaves[c]+1):
                    subtotal, last = min(
                        (joint[i]+value[s, c][q-i], q-i)
                        for i in range(max(0, q-leaves[c]), min(q, cap)+1))
                    row.append(subtotal)
                    allocation.append(last)
                joint = row
                splits[s, v].append(allocation)
            for m in range(1, size+1):
                candidate = m*cost[v]+(joint[m] if cs else 0)
                if candidate < best[-1]:
                    best.append(candidate)
                    actions.append(m)
                else:
                    best.append(best[-1])
                    actions.append(actions[-1])
            value[s, v], choice[s, v] = best, actions

    def build(v, s, m):
        """Return (occurrence, rank) pairs. Order the largest child last."""
        if not children[v]:
            return [((v, ()), 0)]
        if not s:
            return [((v, (node,)), 0) for c in children[v]
                    for node, _ in build(c, 0, leaves[c])]
        q = choice[s, v][m]
        if q is None:
            return build(v, s-1, leaves[v])
        split = []
        for row in reversed(splits[s, v]):
            split.append(row[q])
            q -= row[q]
        split.reverse()
        lower, high = [], []
        for c, limit in zip(children[v], split):
            for node, order in build(c, s, limit):
                (high if order == s else lower).append(node)
        # A strict improvement over rank s-1 must use rank s somewhere.
        if not high:
            return [((v, tuple(lower)), s)]
        return [((v, tuple(lower+[high[0]])), s)] + [
            ((v, (node,)), s) for node in high[1:]]

    return (sum(value[slots, c][-1] for c in children[0]),
            tuple(node for c in children[0] for node, _ in build(c, slots, leaves[c])))
