"""All optimal replay costs, using one lazy meldable min-heap per subtree."""
from .planner import dimensions


class _Heap:
    """Leftist heap. key includes the shift still owed to both children."""
    __slots__ = ('left', 'right', 'key', 'pending', 'size', 'rank', 'origin')

    def __init__(self, key, origin):
        self.origin = origin
        self.left = self.right = None
        self.key = key
        self.pending = 0
        self.size = self.rank = 1

    def shift(self, delta):
        self.key += delta
        self.pending += delta

    def expose(self):
        if self.pending:
            for child in (self.left, self.right):
                if child:
                    child.shift(self.pending)
            self.pending = 0


def _meld(a, b):
    if not a or not b:
        return a or b
    if a.key > b.key:
        a, b = b, a
    a.expose()
    a.size += b.size
    a.right = _meld(a.right, b)
    if not a.left or a.left.rank < a.right.rank:
        a.left, a.right = a.right, a.left
    a.rank = 1+(a.right.rank if a.right else 0)
    return a


def _round(children, cost, residual, roots=None, chosen=None):
    """Merge child discounts, isolating the largest before charging replay.

    If roots are supplied, record which origins survive at these disjoint
    subproblem roots. No list needs to be saved for every ancestor.
    """
    n = len(children)
    best = [(0, 0)]*n
    tails = [None]*n
    next_residual = [0]*n
    for v in reversed(range(1, n)):
        heap = None
        largest = (0, 0)
        for c in children[v]:
            if best[c][0]:
                loser = min(largest, best[c])
                largest = max(largest, best[c])
                if loser[0]:
                    heap = _meld(heap, _Heap(*loser))
            heap = _meld(heap, tails[c])
            tails[c] = None
        best[v] = (largest[0]+residual[v], largest[1] or v)
        while heap and heap.key <= cost[v]:
            next_residual[v] += heap.key
            heap.expose()
            heap = _meld(heap.left, heap.right)
        if heap:
            next_residual[v] += heap.size*cost[v]
            heap.shift(-cost[v])
        tails[v] = heap
        if roots and v in roots:
            if best[v][0]:
                chosen[best[v][1]] += 1
            todo = [heap] if heap else []
            while todo:
                node = todo.pop()
                chosen[node.origin] += 1
                if node.left:
                    todo.append(node.left)
                if node.right:
                    todo.append(node.right)
    return next_residual


def curve(children, cost):
    """Minimum forward costs at slots 0 through floor(log2 leaf count)."""
    leaves = dimensions(children, cost)
    baseline = sum(cost)
    residual = [c*(m-1) for c, m in zip(cost, leaves)]
    values = [baseline+sum(residual)]
    for _ in range(leaves[0].bit_length()-1):
        if values[-1] > baseline:
            residual = _round(children, cost, residual)
        values.append(baseline+sum(residual))
    return values

def fast_plan(children, cost, slots):
    """Build an optimal ordered forest in near-linear time plus output size."""
    if type(slots) is not int or slots < 0:
        raise ValueError('expected a nonnegative slot count')
    leaves = dimensions(children, cost)
    slots = min(slots, leaves[0].bit_length()-1)
    n = len(children)
    history = [[c*(m-1) for c, m in zip(cost, leaves)]]
    for _ in range(slots):
        history.append(_round(children, cost, history[-1]))

    # Each pending root has unrestricted multiplicity at the current rank.
    levels = [0]*n
    counts = leaves.copy()
    roots = set(children[0])
    for s in reversed(range(1, slots+1)):
        chosen = [0]*n
        _round(children, cost, history[s-1], roots, chosen)
        for v in reversed(range(1, n)):
            chosen[v] += sum(chosen[c] for c in children[v] if c not in roots)
            if chosen[v]:
                levels[v], counts[v] = s, chosen[v]
        roots = {v for v in roots if not chosen[v]}
        for v in range(1, n):
            if chosen[v]:
                roots.update(c for c in children[v] if not chosen[c])

    forests = [None]*n
    for v in reversed(range(1, n)):
        low, high = [], []
        for c in children[v]:
            (high if levels[c] == levels[v] else low).extend(forests[c])
            forests[c] = None
        first = (v, tuple(low+high[:1]))
        forests[v] = [first]+[(v, (tree,)) for tree in high[1:]]
        if len(forests[v]) != counts[v]:
            raise ArithmeticError('invalid multiplicity')
    return (sum(cost)+sum(history[-1]),
            tuple(t for c in children[0] for t in forests[c]))
