"""Certify a positive price for every early deadline using the rate archive."""
from fractions import Fraction
from math import isqrt
import json
from pathlib import Path

if __package__:
    from .verify_early import root
    from .verify_rates import SCALE, STEP, survival_bounds, verify
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from verify_early import root
    from verify_rates import SCALE, STEP, survival_bounds, verify


def root_upper(x):
    """Outward square root of a nonnegative rational."""
    return Fraction(isqrt(int(x * SCALE**2)) + 1, SCALE)


def price_bound(k, paths, mean):
    """Lower bound on the initial derivative in the fraction q of groups."""
    zlo, zhi = root(k)
    rho = 1 / (k + zhi)
    # Use a rational cutoff at or above rho_true**2 and below rho_true/2.
    cutoff = 1 / (k + zlo)**2
    delta = Fraction(1, 16)
    lo, hi = survival_bounds()
    assert STEP % 16 == 0
    gain = rho * (1 - Fraction(hi[STEP // 16], SCALE))
    height = gain / cutoff - delta
    if not 0 < 2 * cutoff < rho or height <= 0:
        raise ValueError("invalid cutoff for the transfer bound")

    # Integrate the two-step test function against the truncated mixture.
    # Appending unit tails only increases this integral.
    value = total = 0
    for weight, path in paths:
        total += weight
        u = 0
        for v in path:
            cost = Fraction((k - 1) * STEP + v - u, STEP)
            hit = Fraction(lo[u] - hi[v], SCALE)
            first = min(hit, cost * cutoff)
            second = min(hit - first, cost * cutoff)
            value += weight * (delta * first + height * second)
            u = v
    norm_sq = cutoff * (delta**2 + height**2)
    error = root_upper(2 * (mean[1] - mean[0]) * norm_sq)
    return value / total - error - delta


def main():
    mixtures = json.loads(Path(__file__).with_name("rate-certificates.json").read_text())
    for k in (2, 3, 4):
        paths = mixtures[str(k)]
        bound = price_bound(k, paths, verify(k, paths))
        print(f"k={k}  lower bound per unit q = {int(bound * 10**6) / 10**6:.6f}")


if __name__ == "__main__":
    main()
