"""Check ordered first uses in the local overlap argument of Theorem 33.

Run python -m audit.verify_windows. Edges are named by their binary paths.
The common prefix uses a third character for the incoming unary stem.
"""
from collections import Counter
from fractions import Fraction
from itertools import product
from math import ceil, floor


def window(path, size):
    return tuple(path[:len(path)-i] for i in range(size))


def classify(size, cluster, trace):
    """The last input is the outside jump. Prior inputs are in the cluster."""
    first = {}
    fresh = []
    for time, (path, output) in enumerate(trace):
        inputs = window(path, size)
        if all(edge not in first for edge in inputs):
            fresh.append(time)
        for edge in inputs:
            first.setdefault(edge, time)
        if output:
            first.setdefault(output, None)
    if len(fresh) > 1:
        return 'fresh'
    leaf = trace[0][0]
    outside = window(trace[-1][0], size)
    common = [edge for edge in outside if cluster.startswith(edge)]
    if not common or any(first[e] != len(trace)-1 for e in outside if e not in common):
        raise ArithmeticError('unexpected outside use')
    # Independently pick the earliest used private edge at each needed depth.
    extra = []
    for depth in range(len(leaf)-size, len(cluster)-1, -1):
        possible = [(time, edge) for edge, time in first.items()
                    if time is not None and len(edge) == depth and edge.startswith(cluster)]
        extra.append(min(possible)[1])
    for group in (common, extra):
        times = [first[e] for e in group]
        if None in times or times != sorted(times):
            raise ArithmeticError(('unordered first use', trace, times))
    named = (*window(leaf, size), *outside, *extra)
    if len(set(named)) != len(named):
        raise ArithmeticError('overlapping omissions')
    return 'ordered'


def local_cases(size, v, u, steps):
    """One test followed by up to 'steps' arbitrary inside calls and a jump.

    By symmetry fix the initial leaf and the branch labels outside. Vary
    the part of the jump window shared with the cluster, including none.
    """
    stem = 'S'*(size+1)
    cluster = stem+'0'
    suffix = 'S'*(size+v-1)
    tips = [''.join(t) for t in product('01', repeat=u)]
    leaves = [cluster+t+suffix for t in tips]
    actions = sorted({(leaf[:d], leaf[:d+1]) for leaf in leaves
                      for d in range(len(cluster), len(leaf))})
    actions.extend((leaf, None) for leaf in leaves)
    counts = Counter()
    for k in range(steps+1):
        for inside in product(actions, repeat=k):
            for branch in range(size+1):
                outside = stem+'1'*branch
                trace = ((leaves[0], None), *inside, (outside, outside+'1'))
                counts[classify(size, cluster, trace)] += 1
    return counts


def arithmetic():
    """Exact rational check near the claimed cutoff, without building m tips."""
    count = 0
    for p, s in product((1, 2, 5), (8, 256, 4096, 65536, 10**6)):
        # Uniform upper bound for ell over all padding v <= s.
        ell = p*s+((p+1)*2*s+1).bit_length()
        minimum = 128*(p+1)*ell
        for w in (minimum, minimum+1, 2*minimum, minimum+s*s):
            rho = Fraction(s, w-s)
            center = floor(s*rho)
            for v in {0, s, center//2, *range(max(0, center-4), center+5)}:
                delta = max(0, s*rho-v)
                upper = ceil(delta/(1-rho))
                lower = floor((1-3*rho)*delta)
                x = v+upper
                if not (0 <= lower <= upper <= s//4 and x <= s):
                    raise ArithmeticError('cluster height')
                if (x+1)*w-s*(x+s) < w+x*upper:
                    raise ArithmeticError('description length')
                if lower:
                    h = s-1+v+lower
                    guess = ceil(Fraction(w*(v+lower), h))
                    if guess+lower > s or h*(w-guess) > (s-1)*w:
                        raise ArithmeticError('packed log')
                count += 1
    return count


if __name__ == '__main__':
    total = Counter()
    for s, v, u in ((2, 0, 1), (3, 1, 1), (3, 0, 2), (4, 1, 2)):
        total.update(local_cases(s, v, u, 3))
    print('Local traces:', dict(total))
    print('Parameter choices:', arithmetic())
