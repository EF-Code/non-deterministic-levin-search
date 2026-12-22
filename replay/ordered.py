"""Construct a depth-first preorder with a certified bound on extra save fees.

The input to the conversion is the packed optimum produced by paid_plan.
Depth first refers to first visits, ignoring repeated steps.
"""
from .paid import paid_plan


def _profile(nodes, forest):
    # Every saved label has just one branching occurrence in the packed
    # plan. Record its rank. Unary copies of a saved label inherit that rank.
    sizes = [0]*len(nodes)
    levels = {}
    pending = [(t, False) for t in forest]
    ranks = []
    while pending:
        (v, cs), done = pending.pop()
        if cs and not done:
            pending.append(((v, cs), True))
            pending.extend((c, False) for c in reversed(cs))
            continue
        sizes[v] += 1
        if not cs:
            ranks.append(0)
        elif len(cs) > 1:
            if v in levels:
                raise ValueError('expected a packed plan')
            s = max(ranks[-1], 1+max(ranks[-len(cs):-1]))
            levels[v] = s
            del ranks[-len(cs):]
            ranks.append(s)
        # Unary occurrences inherit the rank on top of the stack.
    return sizes, levels


def _pair_order(nodes, root, levels):
    """Visit the next saved vertices and leaves in the pairing lemma's order."""
    # Each local tree stops at the next saved label or a leaf. Binary
    # refinement by folding siblings does not split any original subtree.
    order = [root]
    for v in order:
        if v == root or v not in levels:
            order.extend(nodes[v])
    ports = {}
    for v in reversed(order):
        if not nodes[v] or (v != root and v in levels):
            ports[v] = int(v in levels and levels[v] == levels.get(root)), v
        else:
            left = ports[nodes[v][0]]
            for c in nodes[v][1:]:
                right = ports[c]
                left = left[0]+right[0], (left, right)
            ports[v] = left

    top = ports[root]
    # In ordinary mode an odd subtree leaves one unpaired black at the
    # end. In final mode even a positive even subtree must end black.
    pending = [(top, bool(top[0]), False)]
    while pending:
        (n, entry), final, reverse = pending.pop()
        if isinstance(entry, int):
            yield entry
            continue
        a, b = entry
        if n % 2:  # Put the odd side last.
            if a[0] % 2:
                a, b = b, a
            parts = ((a, False, False), (b, False, False))
        elif final:  # Allow one lost pair in order to end black.
            if not b[0]:
                a, b = b, a
            parts = ((a, False, bool(a[0] % 2)), (b, True, False))
        else:  # Join two unpaired black endpoints if both sides are odd.
            parts = ((a, False, False), (b, False, bool(b[0] % 2)))
        if reverse:
            pending.extend((tree, end, not flip) for tree, end, flip in parts)
        else:
            pending.extend(reversed(parts))


def ordered_plan(nodes, cost, save, restore, slots):
    """Return unrestricted work, ordered work, save surcharge bound and forest.

    The ordered forest is feasible. It need not minimize over ordered plans.
    """
    optimum, packed = paid_plan(nodes, cost, save, restore, slots)
    if not nodes[0]:
        return optimum, optimum, 0, ()
    sizes, levels = _profile(nodes, packed)
    parent = [0]*len(nodes)
    for v, cs in enumerate(nodes):
        for c in cs:
            parent[c] = v

    forests = {}
    extra = bound = 0
    for v in reversed(range(len(nodes))):
        if not nodes[v]:
            forests[v] = [(v, ())]
        elif not v or v in levels:
            high = writes = 0
            group, result = [], []
            for u in _pair_order(nodes, v, levels):
                black = bool(v and levels.get(u) == levels[v])
                high += black
                for tree in forests.pop(u):
                    x = parent[u]
                    while x != v:
                        tree = x, (tree,)
                        x = parent[x]
                    if not v:
                        result.append(tree)
                        continue
                    group.append(tree)
                    if black:
                        writes += len(group) > 1
                        result.append((v, tuple(group)))
                        group.clear()
            if group:
                if high:
                    raise ArithmeticError('expected a final high-rank child')
                writes += len(group) > 1
                result.append((v, tuple(group)))
            if v:
                if len(result) != sizes[v] or not 1 <= writes <= 1+high//2:
                    raise ArithmeticError('inconsistent packed plan')
                extra += (writes-1)*save[v]
                bound += (high//2)*save[v]
            forests[v] = result
    return optimum, optimum+extra, bound, tuple(forests[0])
