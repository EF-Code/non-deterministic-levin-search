"""Verify the visit-rate bounds using integer arithmetic and no solver."""
from bisect import bisect_right
from collections import Counter
from fractions import Fraction
import json
from math import factorial
from pathlib import Path

STEP = 64  # effort ticks per unit
CAP = 20
SCALE = 10**22


def survival_bounds():
    """Enclose SCALE * exp(-i / STEP) by outward rounding at every step."""
    lower = sum(Fraction((-1)**i, factorial(i) * STEP**i) for i in range(14))
    upper = lower + Fraction(1, factorial(14) * STEP**14)
    lo, hi = [SCALE], [SCALE]
    for _ in range(STEP * CAP):
        lo.append(lo[-1] * lower.numerator // lower.denominator)
        hi.append(-(-hi[-1] * upper.numerator // upper.denominator))
    return lo, hi


def kernel(terms, max_cost):
    """Return the inner product with a list of (integer mass, cost, hit)."""
    # Distinct hit/cost ratios differ by at least 1/max_cost**2.
    factor = max_cost**2
    keys = []
    hits, costs = [0], [0]
    for mass, cost, hit in sorted(terms, key=lambda x: x[2] * factor // x[1]):
        keys.append(hit * factor // cost)
        hits.append(hits[-1] + mass * hit)
        costs.append(costs[-1] + mass * cost)

    def price(cost, hit):
        i = bisect_right(keys, hit * factor // cost)
        return cost * hits[i] + hit * (costs[-1] - costs[i])

    return price


def edge_weights(paths, n):
    edges = Counter()
    total = 0
    for weight, path in paths:
        if type(weight) is not int or weight < 0:
            raise ValueError("invalid weight")
        total += weight
        u = 0
        for v in path:
            if type(v) is not int or not u < v <= n:
                raise ValueError("invalid effort level")
            edges[u, v] += weight
            u = v
        if u != n:
            raise ValueError("incomplete path")
    if not total:
        raise ValueError("zero total weight")

    return edges, total


def verify(k, paths, second_scale=None):
    """Bound the mean including the stem, excluding any initial partial sweep.

    With two equal classes, paths contains (weight, fresh path, revisited
    path) triples. Only the second class has its hit masses scaled.
    """
    n = STEP * CAP
    setup = STEP * (k - 1)
    lo, hi = survival_bounds()
    scales = [(SCALE, SCALE)]
    if second_scale is not None:
        low, high = second_scale
        if type(low) is not int or type(high) is not int or not 0 <= low <= high <= SCALE:
            raise ValueError("invalid residual scale")
        scales.append(second_scale)

    paths = list(paths)
    if any(len(row) != len(scales) + 1 for row in paths):
        raise ValueError("expected one effort path per class")
    # min(c h', c' h) is increasing in both hits. Bound the squared
    # norm from above and every candidate path's price from below.
    upper, lower = [], []
    for index, (low, high) in enumerate(scales, 1):
        edges, total = edge_weights(((row[0], row[index]) for row in paths), n)
        for (u, v), w in edges.items():
            upper.append((w, setup + v - u, -(-(hi[u] - lo[v]) * high // SCALE)))
            lower.append((w, setup + v - u, max(0, lo[u] - hi[v]) * low // SCALE))
    cost_hi = kernel(upper, setup + n)
    cost_lo = kernel(lower, setup + n)
    normalization = total * len(scales)
    energy = Fraction(sum(w * cost_hi(c, h) for w, c, h in upper),
                      2 * normalization**2 * STEP * SCALE)

    # Both classes see the same prices. Their best responses are independent.
    price = 0
    for low, _ in scales:
        future = [0] * (n + 1)
        for u in reversed(range(n)):
            future[u] = min(cost_lo(setup + v - u, max(0, lo[u] - hi[v]) * low // SCALE)
                            + future[v] for v in range(u + 1, n + 1))
        price += future[0]
    # Normalization prices the mixture. Average the responding paths too.
    response = Fraction(price, len(scales))
    tangent = response / (normalization * STEP * SCALE) - energy
    rounding = Fraction(1, 8 * (k - 1) * STEP**2)
    tail = Fraction(hi[n], SCALE) * (CAP + (k - 1) * n + 2 * k)
    return 1 + tangent / (1 + rounding), 1 + energy + tail


def main():
    data = json.loads(Path(__file__).with_name("rate-certificates.json").read_text())
    for k in (2, 3, 4):
        low, high = verify(k, data[str(k)])
        a, b = low * 10**6, high * 10**6
        print(k, f"{a // 1 / 10**6:.6f}", f"{-(-b // 1) / 10**6:.6f}")


if __name__ == "__main__":
    main()
