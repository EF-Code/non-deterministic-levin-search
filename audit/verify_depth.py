"""Certificate for the 16-leaf tree with successive lengths 1, 2, 5, 1.

Run python -I -S audit/verify_depth.py. Only exact rational comparisons are
needed for the all-deadline lower bound. Digits denote leaves in hex.
"""
from fractions import Fraction
from itertools import combinations

LENGTHS = (1, 2, 5, 1)
ORDERS = ((8, '02468a15cde937bf'), (3, '02145893cead67bf'),
          (3, '01489c236abe5d7f'), (2, '0218349c6abe5d7f'),
          (1, '018a2453c9be6d7f'))
# Relative weight on siblings, then other pairs in the same quartet.
PRIORS = ((1, 0), (7, 1), (3, 2), (3, 1))
PAIRS = tuple(tuple((1 << i) | (1 << j) for i, j in combinations(range(16), 2)
                    if (i ^ j).bit_length() == level) for level in range(1, 5))
TOTAL = sum(length * (2 ** depth) for depth, length in enumerate(LENGTHS, 1))


def work(mask):
    """Number of distinct edges on paths to the selected leaves."""
    return sum(length * sum(bool(mask & (((1 << size) - 1) << i))
                            for i in range(0, 16, size))
               for length, size in zip(LENGTHS, (8, 4, 2, 1)))


def hits(mask, group):
    return sum(bool(mask & pair) for pair in group)


def schedule(order):
    """Realize the order by restoring each saved fork exactly once."""
    if sorted(order) != list('0123456789abcdef'):
        raise ValueError(order)
    saved = set()
    time = mask = 0
    for digit in order:
        leaf = int(digit, 16)
        path = format(leaf, '04b')
        start = 0
        if mask:
            fork = max((p for p in saved if path.startswith(p)), key=len)
            saved.remove(fork)
            time += LENGTHS[len(fork)]
            start = len(fork) + 1
        for level in range(start, 4):
            saved.add(path[:level])
            time += LENGTHS[level]
        mask |= 1 << leaf
        if time != work(mask) or len(saved) > 7:
            raise ArithmeticError((mask, time, saved))
        yield time, mask


def bounds():
    """For each budget minimize four upper bounds over placement priors."""
    best = [0] * len(PRIORS)
    by_time = [[0] * len(PRIORS) for _ in range(TOTAL + 1)]
    for mask in range(1 << 16):
        # Both scores use denominator 16.
        s, m = 2 * hits(mask, PAIRS[0]), hits(mask, PAIRS[1])
        row = by_time[work(mask)]
        for i, (a, b) in enumerate(PRIORS):
            row[i] = max(row[i], a*s + b*m)
    for row in by_time:
        best = [max(x, y) for x, y in zip(best, row)]
        yield min(Fraction(n, 16 * (a+b)) for n, (a, b) in zip(best, PRIORS))


def guarantees():
    plans = [(weight, list(schedule(order))) for weight, order in ORDERS]
    for budget in range(TOTAL + 1):
        masks = [(w, next((m for t, m in reversed(plan) if t <= budget), 0))
                 for w, plan in plans]
        yield min(Fraction(sum(w * hits(m, group) for w, m in masks),
                           sum(w for w, _ in masks) * len(group)) for group in PAIRS)


def verify():
    ratios = {b: lower / upper for b, (lower, upper) in
              enumerate(zip(guarantees(), bounds())) if upper}
    value = min(ratios.values())
    tight = [b for b in ratios if ratios[b] == value]
    if value != Fraction(15, 17) or not {16, 23} <= set(tight):
        raise ArithmeticError((value, tight))
    return value, tight


if __name__ == '__main__':
    value, tight = verify()
    print(f'Certified fraction {value} over budgets 0 through {TOTAL}')
    print('Certificate tight at', *tight)
