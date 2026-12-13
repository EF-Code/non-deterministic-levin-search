"""Certify deadline guarantees and constrained means from the rate mixtures."""
from fractions import Fraction
from math import isqrt
import json
from pathlib import Path

if __package__:
    from .verify_rates import CAP, SCALE, STEP, survival_bounds, verify
else:
    # In isolated mode (-I) Python omits this script's directory.
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from verify_rates import CAP, SCALE, STEP, survival_bounds, verify


def ranked_hit(visits, budget):
    """Fractional hit mass for (duration, hit mass) pairs ordered by rate."""
    hit = Fraction(0)
    for cost, mass in sorted(visits, key=lambda pair: Fraction(pair[1], pair[0]),
                             reverse=True):
        if cost >= budget:
            return hit + mass * Fraction(budget, cost)
        hit += mass
        budget -= cost
    return hit


def profile_bounds(k, paths, t, mean):
    """Pointwise interval for the sharp guarantee at optimal limiting mean."""
    lo, hi = survival_bounds()
    total = sum(w for w, _ in paths)
    # Work in integer units of 1/(STEP * total) for durations and
    # 1/(SCALE * total) for hits. Optimize each side in its own order.
    lower, upper = [], []
    for weight, path in paths:
        if not weight:
            continue
        u = 0
        for v in path:
            cost = weight * ((k - 1) * STEP + v - u)
            lower.append((cost, weight * (lo[u] - hi[v])))
            upper.append((cost, weight * (hi[u] - lo[v])))
            u = v
    budget = t * STEP * total
    base_lo = ranked_hit(lower, budget) / (SCALE * total)
    base_hi = ranked_hit(upper, budget) / (SCALE * total)
    tail = Fraction(hi[CAP * STEP], SCALE)
    # rho = exp(-z) = 1/(k+z) < 1/(k+1).
    squared = (mean[1] - mean[0]) / (2 * (k + 1))
    radius = Fraction(isqrt(int(squared * SCALE**2)) + 1, SCALE)
    return max(0, base_lo - radius), min(1, base_hi + tail + radius)


def constrained_mean(k, mean, effort=3):
    """Mean including the stem when the best late deadline hit is required."""
    if effort not in range(1, CAP + 1):
        raise ValueError("expected positive integer effort within the grid")
    lo, hi = survival_bounds()
    i = effort * STEP
    if hi[i] * (k + effort) > SCALE:
        raise ValueError("formula requires effort at or above the threshold")
    half = Fraction(k - 1 + effort, 2)
    return tuple(1 + half + Fraction(r, SCALE) * (half + m - 1)
                 for r, m in zip((lo[i], hi[i]), mean))


def outward(interval):
    low, high = interval
    return f"({low * 10**6 // 1 / 10**6:.6f}, {-(-high * 10**6 // 1) / 10**6:.6f})"


def main():
    data = json.loads(Path(__file__).with_name("rate-certificates.json").read_text())
    print("slots  deadline/N  hit at optimal mean    mean/N at optimal hit")
    for k in (2, 3, 4):
        paths = data[str(k)]
        mean = verify(k, paths)
        hit = profile_bounds(k, paths, k + 2, mean)
        cost = constrained_mean(k, mean)
        print(f"{k:5d}  {k+3:10d}  {outward(hit)}  {outward(cost)}")


if __name__ == "__main__":
    main()
