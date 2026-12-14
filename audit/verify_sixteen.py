"""Sharp simultaneous fractions over all level lengths on sixteen leaves.

Run python -I -S audit/verify_sixteen.py. The data supply feasible strategies
and weights only. All scores, costs and inequalities are checked here.
"""
from fractions import Fraction as F
import json
from math import gcd
from pathlib import Path

KNOWN = F(10755099489913800, 12245920326195881)
FIXED = F(495, 571)
ONE_BIT = F(437, 500)
ONE_BIT_CEILING = F(4391, 5000)
HARD = (300, 5, 3, 12)
BASIS = tuple(tuple(int(i == j) for j in range(4)) for i in range(4))
# Positive branch (+) means nonnegative dot product with the lengths.
SPLITS = {'': (-1, -1, 0, 1), '-': (0, 1, 0, -1), '--': (0, 1, -1, 0),
          '--+': (0, -1, -1, 1), '---': (0, -1, -1, 1),
          '--++': (-1, 0, 0, 1), '---+': (-1, 0, 0, 1)}
MENU = {'+': '11', '-+': '10', '--+++': '11', '--++-': '00',
        '--+-': '10', '---++': '11', '---+-': '01', '----': '10'}
FULL = (1 << 16) - 1


def load():
    return json.loads(Path(__file__).with_name('sixteen.json').read_text())


def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))


def cut(rays, normal):
    """Generate the part of a cone with nonnegative normal product."""
    p = {v: dot(v, normal) for v in rays}
    keep = {v for v in rays if p[v] >= 0}
    for a in rays:
        for b in rays:
            if p[a] > 0 > p[b]:
                c = tuple(p[a]*y - p[b]*x for x, y in zip(a, b))
                keep.add(tuple(x // gcd(*c) for x in c))
    return tuple(sorted(keep))


def cones(key='', rays=BASIS):
    if key not in SPLITS:
        yield key, rays
        return
    for sign, char in [(1, '+'), (-1, '-')]:
        yield from cones(key+char, cut(rays, tuple(sign*x for x in SPLITS[key])))


def advice(lengths):
    """Select the order distribution before drawing any coins."""
    if len(lengths) != 4 or min(lengths) <= 0:
        raise ValueError(lengths)
    key = ''
    while key in SPLITS:
        key += '+' if dot(lengths, SPLITS[key]) >= 0 else '-'
    return MENU[key]


def shape(m):
    return tuple(sum(bool(m & (((1 << size)-1) << i)) for i in range(0, 16, size))
                 for size in (8, 4, 2, 1))


def hit_vector(m):
    # Scale each class frequency by 64. Pairs at height h have one
    # endpoint on each side of a fork whose children have size 2**(h-1).
    scores = []
    for size in (1, 2, 4, 8):
        unmarked = [size - ((m >> i) & ((1 << size)-1)).bit_count()
                    for i in range(0, 16, size)]
        misses = dot(unmarked[::2], unmarked[1::2])
        scores.append(64 - (8 // size)*misses)
    return tuple(scores)


def families(shapes, rays):
    """All nonempty ideals of nonempty shapes, including tied budgets."""
    keys = {s: tuple(dot(s, v) for v in rays) for s in shapes if any(s)}
    ideals = [frozenset()]
    for s in sorted(keys, key=keys.get):
        required = {t for t in keys if s != t and
                    all(a <= b for a, b in zip(keys[t], keys[s]))}
        ideals += [d | {s} for d in ideals if required <= d]
    return ideals[1:]


def prefixes(word):
    if not word or len(set(word)) != len(word) or not set(word) <= set('0123456789abcdef'):
        raise ValueError(word)
    mask = 0
    for h in word:
        mask |= 1 << int(h, 16)
        yield mask


def validate(weights):
    if not weights or not all(type(w) is int and w >= 0 for w in weights) or not sum(weights):
        raise ValueError(weights)


def lower(tables, rays, record, target):
    shapes, scores = tables
    orders, priors = record['orders'], record['priors']
    validate(orders.values())
    plans = []
    for word, weight in orders.items():
        path = list(prefixes(word))
        if path[-1] != FULL:
            raise ValueError(word)
        plans.append((weight, path[::-1]))
    distinct = set(zip(shapes, scores))
    maxima = []
    for v in priors:
        validate(v)
        best = {}
        for s, h in distinct:
            best[s] = max(best.get(s, 0), dot(v, h))
        maxima.append((best, sum(v)))
    ideals = families(set(shapes), rays)
    for family in ideals:
        totals = [0]*4
        for weight, plan in plans:
            m = next(m for m in plan if shapes[m] in family)
            for i, x in enumerate(scores[m]):
                totals[i] += weight*x
        # Some prior must certify this inequality against every feasible set.
        lhs = min(totals)*target.denominator
        rhs = sum(orders.values())*target.numerator
        if not any(lhs*den >= rhs*max(best[s] for s in family)
                   for best, den in maxima):
            raise ArithmeticError((target, family))
    return len(ideals)


def upper(tables, rows):
    """Bound every order via a longest path on the entire subset lattice."""
    shapes, scores = tables
    denominator = F(0)
    active = {s: [0]*4 for s in set(shapes)}
    for lengths, budget, search, weights in rows:
        validate(weights)
        validate(search.values())
        costs = {s: dot(s, lengths) for s in active}
        sums = [0]*4
        for word, weight in search.items():
            m = list(prefixes(word))[-1]
            if costs[shapes[m]] > budget:
                raise ArithmeticError((word, budget))
            for i, h in enumerate(scores[m]):
                sums[i] += weight*h
        denominator += F(min(sums)*sum(weights), sum(search.values()))
        for s in active:
            if costs[s] <= budget:
                for j, weight in enumerate(weights):
                    active[s][j] += weight
    # A marginal gain counts at exactly the deadlines that can still
    # afford the enlarged set. Deleting its last leaf gives the predecessor.
    reward = [0]*len(shapes)
    for m in range(1, FULL+1):
        a, b, c, d = active[shapes[m]]

        def value(t):
            x, y, z, w = scores[t]
            return a*x + b*y + c*z + d*w

        bits = m
        best = None
        while bits:
            prev = m ^ (bits & -bits)
            candidate = reward[prev] - value(prev)
            if best is None or candidate > best:
                best = candidate
            bits &= bits-1
        reward[m] = best + value(m)
    return reward[FULL] / denominator


def upper_rows(data):
    fixed = [((1, 1, 1, 10), 26, {'01': 1, '02': 2, '04': 4, '08': 8}, (1, 2, 0, 0)),
             ((1, 2, 1, 1), 8, {'012': 1}, (1, 1, 0, 0)),
             ((1, 1, 1, 10), 44, {'0123': 1, '048': 8}, (0, 1, 0, 0))]
    known = [(HARD, int(b), s, w) for b, (s, w) in data['upper'].items()]
    return fixed, known


def verify():
    data = load()
    tables = ([shape(m) for m in range(FULL+1)], [hit_vector(m) for m in range(FULL+1)])
    menu = data['menu']
    print('fixed', lower(tables, BASIS, menu['blind'], FIXED), 'families')
    print('one bit, negative branch',
          lower(tables, cut(BASIS, (1, 1, 0, -1)), menu['single'], ONE_BIT), 'families')
    # The other one-bit branch reuses the two-bit policy for '+'.
    for key, rays in cones():
        print(key, lower(tables, rays, menu[MENU[key]], KNOWN), 'families')
    fixed, known = upper_rows(data)
    for name, rows, expected in [('fixed', fixed, FIXED), ('known', known, KNOWN)]:
        value = upper(tables, rows)
        if value != expected:
            raise ArithmeticError((name, value, expected))
        print(name, value, float(value))
    for lengths, rows in zip(((1, 1, 1, 10), (1, 2, 5, 1)), data['pairs'], strict=True):
        if {tuple(row[0]) for row in rows} != {HARD, lengths}:
            raise ValueError(lengths)
        value = upper(tables, rows)
        if value >= ONE_BIT_CEILING:
            raise ArithmeticError((lengths, value))
        print('joint bound with', lengths, value, float(value))


if __name__ == '__main__':
    verify()
