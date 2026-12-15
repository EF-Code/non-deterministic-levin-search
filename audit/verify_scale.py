"""Exact small-prefix and constant checks for the block-size advice theorem.

Run python -I -S audit/verify_scale.py. Counts refer to a 64-leaf subtree.
Costs omit its entrance and the fixed charge per leaf.
"""
from fractions import Fraction as F
from functools import cache
from itertools import combinations

# Draw a row uniformly, including repetitions, then swap children at random.
ORDERS = (
    (0, 1, 32, 48, 56, 60, 40),
    (0, 1, 32, 48, 56, 60, 40),
    (0, 2, 32, 48, 56, 40, 41),
    (0, 2, 16, 20, 24, 28, 21),
    (0, 32, 33, 16, 20, 24, 28),
    (0, 2, 32, 40, 48, 42, 50),
    (0, 2, 32, 48, 52, 40, 44),
    (0, 8, 12, 32, 48, 56, 36),
    (0, 4, 6, 32, 48, 36, 38),
    (0, 4, 6, 32, 48, 36, 38),
)
PRIORS = [(1, 1, 2, 0, 0, 0)] + [
    tuple(2**i if i < k else 0 for i in range(6)) for k in range(1, 7)]
TARGET = F(81, 100)


@cache
def profiles(height, count):
    """All (internal cost, numbers of inspected pairs at each height).

    Split a set across the children. Every cross product contributes to
    the new height. A nonempty child requires its incoming path once.
    """
    if not height:
        return {(0, ())} if count <= 1 else set()
    length = 0 if height == 1 else 100 if height == 2 else 1
    out = set()
    for left in range(count//2+1):
        right = count-left
        if right > 2**(height-1):
            continue
        cost = length * ((left > 0) + (right > 0))
        for a, p in profiles(height-1, left):
            for b, q in profiles(height-1, right):
                pairs = tuple(x+y for x, y in zip(p, q)) + (left*right,)
                out.add((cost+a+b, pairs))
    return out


def vector(count, pairs):
    """Hit probabilities times 32, one for each possible pair height."""
    return tuple(count - F(x, 2**i) for i, x in enumerate(pairs))


def plan(order):
    if len(set(order)) != 7 or not all(0 <= x < 64 for x in order):
        raise ValueError(order)
    scores = []
    for j in range(8):
        seen = order[:j]
        price = sum((100 if h == 1 else 1)*len({x >> h for x in seen})
                    for h in range(1, 6))
        pairs = [0]*6
        for a, b in combinations(seen, 2):
            pairs[(a ^ b).bit_length()-1] += 1
        scores.append((price, vector(j, pairs)))
        # Pending copies are at forks having one entered child and one
        # unentered child required by the remaining part of this order.
        pending = sum(len(({x >> h for x in order} - {x >> h for x in seen})
                          & {(x >> h) ^ 1 for x in seen}) for h in range(6))
        if pending > 2:
            raise ArithmeticError((order, j, pending))
    return scores


def prior_score(scores, weights):
    return sum(a*b for a, b in zip(scores, weights)) / sum(weights)


def guarantee(rows):
    return min(sum(column)/len(rows) for column in zip(*rows))


def verify_prefix():
    schedules = [plan(order) for order in ORDERS]
    for j in range(1, 8):
        # Even a set elsewhere in the tree with at most j-1 leaves
        # scores at most j-1 under each of the seven priors.
        upper = [F(j-1)] * len(PRIORS)
        by_price = {}
        for price, pairs in profiles(6, j):
            by_price.setdefault(price, []).append(vector(j, pairs))
        ratios = []
        for price, entries in sorted(by_price.items()):
            for i, weights in enumerate(PRIORS):
                upper[i] = max(upper[i], max(prior_score(v, weights) for v in entries))
            rows = [p[j if p[j][0] <= price else j-1][1] for p in schedules]
            ratios.append(guarantee(rows) / min(upper))
        # Arbitrary sets of j leaves, possibly in multiple 64-leaf subtrees.
        score = guarantee([p[j][1] for p in schedules])
        ratios.append(score / j)
        if min(ratios) < TARGET or (j == 7 and score < 8*TARGET):
            raise ArithmeticError((j, score, min(ratios)))
        yield j, len(profiles(6, j)), len(by_price), min(ratios), score


def log_bounds(x, terms=20):
    """Bound log(x) by the atanh series and a geometric tail for x >= 1."""
    if x < 1:
        raise ValueError(x)
    t = (x-1)/(x+1)
    lower = 2*sum(t**(2*i+1)/(2*i+1) for i in range(terms))
    return lower, lower + 2*t**(2*terms+1)/((2*terms+1)*(1-t*t))


def verify_limit():
    bracket = F(7879268156, 10**10), F(7879268157, 10**10)
    for i, u in enumerate(bracket):
        a = 2*(1-u)
        lower, upper = log_bounds(1/a)
        if not (a*(1+lower) > u if i == 0 else a*(1+upper) < u):
            raise ArithmeticError(u)
    return bracket


def verify_constants():
    r = 512
    p = F(3, 5)
    ideal = (2-p)/(2-p/2)
    smallest = p - F(1, r)
    if smallest*(2-smallest) < ideal or ideal-F(5, r) < TARGET:
        raise ArithmeticError('insufficient quota margin')
    # If both guarantees were at least 4/5, integrate the second-moment
    # bound above h. The resulting upper estimate must lie below 4/5.
    h = F(2, 5)
    a = 2*(1-F(4, 5)) + F(1, 64)
    if log_bounds(1/h)[1] >= F(93, 100):
        raise ArithmeticError('log bound')
    limit = h + a*F(93, 100) + (1+a)*(1/h-1)/r + F(1, 4*(r-1))
    if limit >= F(4, 5):
        raise ArithmeticError(limit)
    return ideal-F(5, r), limit


if __name__ == '__main__':
    print('j  profiles  prices  minimum ratio  full prefix score')
    for row in verify_prefix():
        print(*row)
    print('Later lower bound and contradiction estimate', *verify_constants())
    print('Limiting root bracket', *map(float, verify_limit()))
