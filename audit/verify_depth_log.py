"""Finite checks for Theorem 34. Run python -m audit.verify_depth_log."""
from collections import Counter
from itertools import permutations, product

from audit.verify_windows import window


def check_trace(s, v, u, trace):
    """Check short deep suffixes. A vertex path is its incoming edge name."""
    leaf = trace[0][0]
    F = len(leaf)
    a = s+v
    A = a+u
    first = {}
    seen = set()
    records = []
    minimum = F
    for time, (path, output) in enumerate(trace):
        required = window(path, s)
        if time and seen.isdisjoint(required):
            return 'fresh'
        for edge in required:
            first.setdefault(edge, time)
        seen.update(required)
        if output:
            first.setdefault(output, None)
            seen.add(output)
        if len(path) < minimum:
            if any(first[e] is None for e in required):
                raise ArithmeticError('record is not fully live')
            for k in range(F-minimum+1, F-len(path)+1):
                edge = path[:F-s-k+1]
                if first[edge] != time:
                    raise ArithmeticError('incorrect first use')
                records.append((edge, time))
            minimum = len(path)

    exits, deficits = [], []
    for i in range(u+1):
        root = leaf[:F-a-i+1]
        end = next(j for j, (path, _) in enumerate(trace) if not path.startswith(root))
        exits.append(end)
        depth = min(len(path) for path, _ in trace[:end+1])
        deficits.append(depth-len(root)+1)
    t = max(0, *deficits)
    if t >= s or len(records) < A-t:
        raise ArithmeticError('insufficient descent')
    selected = set(window(leaf, s))
    for k, (edge, time) in enumerate(records[:A-t], 1):
        if time > exits[max(0, k+t-a)]:
            raise ArithmeticError('late record')
        selected.add(edge)
    if t:
        end = exits[deficits.index(t)]
        tail = window(trace[end][0], t)
        if any(first[e] != end for e in tail):
            raise ArithmeticError('tail used early')
        selected.update(tail)
    if len(selected) != s+A:
        raise ArithmeticError('duplicate symbol')
    return 'tail' if t else 'descent'


def traces(s, v, u, steps):
    stem = 'S'*(2*s)
    leaves = [stem+'0'+''.join(t)+'S'*(s+v-1) for t in product('01', repeat=u)]
    actions = sorted({(leaf[:d], leaf[:d+1]) for leaf in leaves
                      for d in range(len(stem)+1, len(leaf))})
    actions.extend((leaf, None) for leaf in leaves)
    counts = Counter()
    for k in range(steps+1):
        for middle in product(actions, repeat=k):
            for branch in range(s+1):
                jump = stem+'1'*branch
                trace = ((leaves[0], None), *middle, (jump, jump+'1'))
                counts[check_trace(s, v, u, trace)] += 1
    return counts


def intervals(depth):
    """Every interval ends inclusively at the first test outside its block."""
    checked = 0
    n = 1 << depth
    for order in permutations(range(n)):
        for i in range(depth):
            active = set()
            for leaf in order:
                if len(active) > 1 << i:
                    raise ArithmeticError('excess multiplicity at exit')
                active = {v for v in active if v >> i == leaf >> i}
                active.add(leaf)
                if len(active) > 1 << i:
                    raise ArithmeticError('excess multiplicity between tests')
        checked += 1
    return checked


if __name__ == '__main__':
    counts = Counter()
    for size, v, u in ((2, 0, 1), (3, 1, 1), (3, 0, 2), (4, 1, 2)):
        counts.update(traces(size, v, u, 3))
    print('Local traces:', dict(counts))
    print('Orders:', intervals(3))
