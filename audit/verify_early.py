"""Enclose the two turning points and the mean at half the first deadline."""
from fractions import Fraction
import json
from pathlib import Path

if __package__:
    from .verify_rates import SCALE, verify
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from verify_rates import SCALE, verify


def root(offset):
    """Enclose the positive root of exp(x) = x + offset, for 2 <= offset <= 10."""
    if not 2 <= offset <= 10:
        raise ValueError("offset outside the certified bracket")
    left, right = Fraction(1), Fraction(4)
    for _ in range(54):
        x = (left + right) / 2
        term = partial = Fraction(1)
        for i in range(1, 49):
            term *= x / i
            partial += term
        # Terms after degree 48 have successive ratios bounded by 4/49.
        if partial > x + offset:
            right = x
        elif partial + term * 4 / 45 < x + offset:
            left = x
        else:
            raise ArithmeticError("increase the Taylor order")
    return left, right


def turning_points(k, mean):
    """Return (deadline, hit, mean) intervals, all times including the stem."""
    peak = root(k)
    trough = (root(k + 2 * mean[0] - 4)[0], root(k + 2 * mean[1] - 4)[1])
    rows = []
    for levels, offsets in ((peak, (k, k)), (trough, tuple(k + 2*m - 4 for m in mean))):
        # At each root, exp(-x) = 1/(x + offset).
        rlo, rhi = (1 / (levels[i] + offsets[i]) for i in (1, 0))
        deadlines = tuple(k + x for x in levels)
        costs = tuple(1 + (d - 1) * (1 + r) / 2 + r * (m - 1)
                      for d, r, m in zip(deadlines, (rlo, rhi), mean))
        rows.append((deadlines, (1 - rhi, 1 - rlo), costs))
    return rows


def half_sweep(k, paths):
    lo, hi = root(k)
    rlo, rhi = 1 / (k + hi), 1 / (k + lo)
    scale = (int(SCALE * rlo), -(-SCALE * rhi // 1))
    suffix = verify(k, paths, scale)
    # The first half costs (b+z)/2. Survival falls from 1 to (1+rho)/2.
    return tuple(s + (k - 1 + x) * (3 + r) / 8
                 for s, x, r in zip(suffix, (lo, hi), (rlo, rhi)))


def interval(pair):
    a, b = pair
    return f"({a * 10**6 // 1 / 10**6:.6f}, {-(-b * 10**6 // 1) / 10**6:.6f})"


def main():
    archive = Path(__file__).parent
    full = json.loads((archive / "rate-certificates.json").read_text())
    half = json.loads((archive / "half-certificates.json").read_text())
    for k in (2, 3, 4):
        mean = verify(k, full[str(k)])
        print(k, "half sweep mean", interval(half_sweep(k, half[str(k)])))
        for label, row in zip(("peak", "trough"), turning_points(k, mean)):
            print(k, label, "deadline, hit, mean", *(interval(x) for x in row))


if __name__ == "__main__":
    main()
