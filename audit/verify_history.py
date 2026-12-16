"""Exact coverage for the symbolic word game. Run python -m audit.verify_history.

The search pays one per edge request or leaf inspection. Free discards can
be delayed until the next insertion. Each bit denotes an edge identity,
regardless of whether its word is currently equal to some other word.
"""
from collections import deque


def exact_costs(nodes, size, capacity):
    """Minimum calls through each distinct-leaf rank, starting at zero."""
    if size < 1 or capacity < size:
        raise ValueError('invalid game dimensions')
    # Explicit cyclic registers, independent of the path formulation.
    source = {0: (0,)*size}
    next_slot = {0: 0}
    actions = []
    leaf_count = 0
    for v, children in enumerate(nodes):
        requires = sum(source[v])
        if not children:
            actions.append((requires, 0, 1 << leaf_count))
            leaf_count += 1
        for child in children:
            edge = 1 << (child-1)
            words = list(source[v])
            words[next_slot[v]] = edge
            source[child] = tuple(words)
            next_slot[child] = (next_slot[v]+1) % size
            actions.append((requires, edge, 0))

    todo = deque([(0, 0, 0)])
    visited = {(0, 0)}
    costs = [0]
    while todo:
        mem, seen, work = todo.popleft()
        for required, edge, leaf in actions:
            if required & mem != required or edge & mem or leaf & seen:
                continue
            more = seen | leaf
            if more.bit_count() == len(costs):
                costs.append(work+1)
                if len(costs) == leaf_count+1:
                    return costs
            enlarged = mem | edge
            # Adding a word when full evicts one old word. Otherwise keep all.
            choices = mem if enlarged.bit_count() > capacity else 0
            while True:
                evict = choices & -choices
                state = enlarged ^ evict, more
                if state not in visited:
                    visited.add(state)
                    todo.append((*state, work+1))
                choices ^= evict
                if not choices:
                    break
    raise ArithmeticError('cover unavailable')


def bound(m, levels, size, extra, scale, rank):
    """Separate inspection costs from the charge for repeated descents."""
    if scale == 1:
        if extra >= m.bit_length()-1:
            return rank
        cluster = 1 << extra
    elif scale > extra:
        cluster = 1
    else:
        raise ValueError('private suffix too short')
    if scale*m < size:
        raise ValueError('stem shorter than the vector')
    clusters = (rank+cluster-1)//cluster
    return rank+(scale*m-size+1)*clusters


def check():
    from snapshot_history import family
    cases = [(4, 1, 2, 0, 1), (4, 1, 2, 1, 1), (4, 1, 2, 1, 2),
             (2, 2, 1, 0, 1), (2, 2, 2, 0, 1), (2, 2, 2, 1, 2)]
    for m, p, size, extra, scale in cases:
        nodes, _ = family(m, p, scale)
        capacity = p*size+extra
        costs = exact_costs(nodes, size, capacity)
        for rank, cost in enumerate(costs):
            if cost < bound(m, p, size, extra, scale, rank):
                raise ArithmeticError((rank, cost))
        yield m, p, size, scale, capacity, costs


def decode_suffix(tree, size, labels, missing, state, start, stop, choose, update):
    """Recover erased edge labels from their first valid input times.

    Vertex number names its incoming edge. Oracle routines and controller
    states are deliberately separate. Times are zero-based. The all-reject
    oracle returns False on a valid leaf test and None on invalid requests.
    """
    decoded = dict(labels)
    for t in range(start, stop):
        v, token, child = choose(state, t)
        response = None
        if (0 <= v < len(tree.children) and len(token) == size and
                (child in tree.children[v] or (child is None and not tree.children[v]))):
            names = [0]*size
            for edge in tree.route(0, v):
                names[(tree.depth[edge]-1) % size] = edge
            for edge, word in zip(names, token):
                if missing.get(edge) == t:
                    decoded[edge] = word
            if all(decoded.get(edge) == value for edge, value in zip(names, token)):
                response = False if child is None else decoded[child]
        state = update(state, t, response)
        if len(decoded) == len(tree.children):
            return decoded
    raise ValueError('incomplete recovery')


if __name__ == '__main__':
    print('m p s scale words minimum calls by rank')
    for row in check():
        print(*row)
