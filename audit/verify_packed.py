"""Cross-check the packed log by counting tree edges and displaced low bits.

Run python -m audit.verify_packed. No rollback state is used by the counter.
"""
from snapshot_history import family, Oracle, Topology


def counts(m, levels, bits, u, padding=0):
    s = m.bit_length()-1
    a = s+padding
    height = a-1+u
    omitted = max(0, height-(s-1))
    g = (bits*omitted+height-1)//height if height else 0
    nodes, _ = family(m, levels, a)
    tree = Topology(nodes)
    labels = Oracle(tree, s, bits)._tokens
    stop = tree.depth[tree.leaves[0]]-height
    # Each edge below a cluster root is undone once. Ascending trials
    # fail exactly as many times as the value of the missing low bits.
    failures = 0
    edges = 0
    for v, parent in enumerate(tree.parent):
        if tree.depth[v] > stop:
            edges += 1
            failures += labels[parent][tree.depth[parent] % s] % (1 << g)
    n = m**levels
    if edges != n*(a-1)+2*(n-(n >> u)):
        raise ArithmeticError('incorrect local edge count')
    # Save a full vector at every fork except those at the lowest level.
    upper = sum(m**i*(a*m**(levels-i)+(s if i else 0))
                for i in range(levels-1))
    replay = (n >> u)*(a*m+s-u+(s if levels > 1 else 0))
    forward = upper+replay+edges
    return g, failures, forward+n+failures+(edges if g else 0)


if __name__ == '__main__':
    from snapshot_packed import trial
    for u in range(4):
        expected = counts(256, 1, 32, u)
        if trial(256, 1, 32, u)[:3] != expected:
            raise ArithmeticError('schedule mismatch')
        print('height increment, omitted bits, failed guesses, requests:', u, *expected)
