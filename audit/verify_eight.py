"""Exact certificates for one policy across all eight-leaf deadlines.

Run python -I -S audit/verify_eight.py. No optimization library or grid
of edge lengths is used. Leaves are numbered by their three-bit paths.
"""
from fractions import Fraction
from itertools import combinations

# True means the first fork-to-fork length exceeds the final length.
POLICIES = {
    True: ((8, '0145627'), (13, '0214635'), (16, '0246137')),
    False: ((69, '0124356'), (94, '0145263'), (134, '0234617'),
            (192, '0246735'), (120, '0423567')),
}
RATIOS = {True: Fraction(33, 37), False: Fraction(187, 203)}
# Relative masses on sibling, other same-half, and opposite-half pairs.
PRIORS = ((1, 0, 0), (1, 2, 0), (1, 2, 4), (3, 6, 4),
          (5, 2, 4), (2, 1, 2), (1, 1, 0), (1, 0, 2))
PAIRS = tuple(tuple((1 << i) | (1 << j) for i, j in combinations(range(8), 2)
                    if (i ^ j).bit_length() == level) for level in (1, 2, 3))


def shape(mask):
    """Counts of paths into halves, sibling pairs, and leaves."""
    return tuple(sum(bool(mask & (((1 << size) - 1) << i))
                     for i in range(0, 8, size)) for size in (4, 2, 1))


def hits(mask):
    return tuple(Fraction(sum(bool(mask & p) for p in group), len(group))
                 for group in PAIRS)


# Seven leaves already guarantee success. Keep all payoffs for each cost.
SHAPE = tuple(map(shape, range(255)))
HITS = tuple(map(hits, range(255)))
TYPES = sorted(set(SHAPE[1:]))


def ideals(long):
    """Nonempty downward-closed families in the indicated cost order."""
    def key(t):
        a, b, c = t
        return (a if long else c, b, a + c)

    ordered = sorted(TYPES, key=key)
    families = [frozenset()]
    for t in ordered:
        required = {s for s in ordered if s != t and
                    all(i <= j for i, j in zip(key(s), key(t)))}
        families += [d | {t} for d in families if required <= d]
    return families[1:]


def prefixes(order):
    """Charge each edge once and check the number of live fork copies."""
    if len(set(order)) != 7 or not set(order) <= set('01234567'):
        raise ValueError(order)
    paths = [format(int(i), '03b') for i in order]
    untraversed = {path[:j] for path in paths for j in range(1, 4)}
    saved = set()
    visited = 0
    for i, path in enumerate(paths):
        # The common fork is initially active after the stem. Later start
        # from the saved parent of the first edge not traversed yet.
        start = next(j for j in range(3) if path[:j+1] in untraversed)
        if i:
            saved.remove(path[:start])
        for j in range(start, 3):
            untraversed.remove(path[:j+1])
            other = path[:j] + str(1 - int(path[j]))
            if other in untraversed:
                saved.add(path[:j])
            if len(saved) > 3:
                raise ArithmeticError('too many snapshots')
        visited |= 1 << int(path, 2)
        yield visited


def average(values, weights):
    return sum(w * x for w, x in zip(weights, values)) / sum(weights)


def ceiling(family):
    """Each prior bounds the best worst-placement success at this deadline."""
    feasible = {p for t, p in zip(SHAPE, HITS) if t in family}
    return min(max(average(p, prior) for p in feasible) for prior in PRIORS)


def guarantee(family, policy):
    scores = []
    for weight, order in policy:
        mask = next(m for m in reversed(list(prefixes(order))) if SHAPE[m] in family)
        scores.append(HITS[mask])
    return min(average(column, [weight for weight, _ in policy])
               for column in zip(*scores))


def verify(long):
    ratios = []
    for family in ideals(long):
        value = guarantee(family, POLICIES[long])
        ratios.append(value / ceiling(family))
    if len(ratios) != 21 or min(ratios) != RATIOS[long]:
        raise ArithmeticError((long, len(ratios), min(ratios)))
    return len(ratios), min(ratios)


if __name__ == '__main__':
    for long in (True, False):
        count, ratio = verify(long)
        print('x > z' if long else 'x <= z', f'  families={count}  fraction={ratio}')
