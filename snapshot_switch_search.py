"""Compare finite symmetric box search with the fixed-slot tree limit.

A tick costs 1/m**2. Every run (including the first) costs (slots-1)*m
ticks to start. Each inspection costs another tick. Probabilities are
evaluated in floating point, and the tree's initial stem is excluded.
"""
from math import ceil, expm1, log1p

from snapshot_deadlines import allocation


def best_hit(m, slots, ticks):
    """Maximum uniform-prior success probability for one deadline."""
    if m < 1 or slots < 2 or ticks < 0:
        raise ValueError("need positive m, at least two slots and nonnegative ticks")
    setup = (slots - 1) * m
    best = 0.0
    # Merge visits to the same box, then equalize counts up to one.
    for q in range(1, min(m, ticks // (setup + 1)) + 1):
        count, extra = divmod(ticks - setup * q, q)
        hit = -(q - extra) * expm1(-count / m) - extra * expm1(-(count + 1) / m)
        best = max(best, hit / m)
    return best


def deadline_ticks(m, slots, target):
    """Find the first budget reaching target, bracketed by a full sweep."""
    if m < 1 or slots < 2 or not 0 < target < 1:
        raise ValueError("need positive m, at least two slots and target in (0, 1)")
    low = 0
    high = m * ((slots - 1) * m + ceil(-m * log1p(-target)))
    while high - low > 1:
        mid = (low + high) // 2
        if best_hit(m, slots, mid) >= target:
            high = mid
        else:
            low = mid
    return high


def main():
    target = -expm1(-1)
    print("slots     m     box ticks    box cost    tree limit after stem")
    for slots in (2, 3):
        fraction, effort = allocation(slots, target)
        limit = fraction * (slots - 1 + effort)
        for m in (16, 256, 4096):
            ticks = deadline_ticks(m, slots, target)
            print(f"{slots:5} {m:5} {ticks:13} {ticks / m**2:11.7f} {limit:15.7f}")


if __name__ == "__main__":
    main()
