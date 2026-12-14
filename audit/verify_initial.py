"""Enclose the initial detection rate at minimum mean cost without a solver."""
from fractions import Fraction
import json
from pathlib import Path

if __package__:
    from .verify_early import root
    from .verify_price import root_upper
    from .verify_rates import SCALE, STEP, survival_bounds, verify
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from verify_early import root
    from verify_price import root_upper
    from verify_rates import SCALE, STEP, survival_bounds, verify


# Lower and upper slopes (millionths), visit length endpoints (thousandths),
# and the right edge of the second integration interval (hundredths).
PARAMETERS = {
    2: (314830, 317350, 1067, 1231, 24),
    3: (220890, 221830, 1441, 1572, 18),
    4: (173390, 173890, 1696, 1804, 14),
}


def exp_minus(x):
    """Enclose exp(-x) on [0,2] by consecutive alternating partial sums."""
    if not 0 <= x <= 2:
        raise ValueError("exponent out of range")
    x = Fraction(x)
    term = partial = Fraction(1)
    for i in range(1, 40):
        term *= -x / i
        partial += term
    upper = partial - term*x/40
    return Fraction(partial * SCALE // 1, SCALE), Fraction(-(-upper * SCALE // 1), SCALE)


def lower_visits(k, paths):
    lo, hi = survival_bounds()
    total = sum(w for w, _ in paths)
    for weight, path in paths:
        u = 0
        for v in path:
            duration = Fraction((k-1)*STEP + v-u, STEP)
            hit = Fraction(lo[u] - hi[v], SCALE)
            yield hit / duration, weight * duration / total
            u = v


def tail_energy(visits, cutoff):
    """Integral of the squared rate profile above cutoff by a descending sweep."""
    duration = area = 0
    previous = None
    for rate, cost in sorted(visits, reverse=True):
        if rate <= cutoff:
            break
        if previous is not None:
            area += (previous - rate) * duration**2
        duration += cost
        previous = rate
    if previous is not None:
        area += (previous - cutoff) * duration**2
    return area


def margins(k, paths, mean):
    low, high, left, right, end = PARAMETERS[k]
    alpha, beta = Fraction(low, 10**6), Fraction(high, 10**6)
    left, right, end = Fraction(left, 1000), Fraction(right, 1000), Fraction(end, 100)
    zlo, zhi = root(k)
    rho_lo, rho_hi = 1/(k+zhi), 1/(k+zlo)
    if not left < zlo < zhi < right or not 0 < alpha < beta < rho_lo:
        raise ValueError("invalid rate bracket")
    for x in (left, right):
        if (1 - exp_minus(x)[0]) / (k-1+x) >= beta:
            raise ValueError("effort interval does not cover all fast visits")

    # A fast visit ends with survival at least L. All subsequent rates
    # are at most R. Use one fixed transfer size even on very short visits.
    L = exp_minus(right)[0]
    R = rho_hi * exp_minus(left)[1]
    delta = Fraction(1, 1024)
    d_lo, d_hi = exp_minus(delta)
    gain = L * (1-d_hi)
    if not (R < L*d_lo and R < end < rho_lo and L < beta):
        raise ValueError("transfer conditions failed")
    height = (gain - delta*R) / (end-R)
    if height <= 0:
        raise ValueError("test function must be nonnegative")

    visits = list(lower_visits(k, paths))
    moment = sum(cost * (delta * min(rate, R) + height * max(0, min(rate, end)-R))
                 for rate, cost in visits)
    # The infinite profiles both integrate to one, so the constant part
    # cancels before Cauchy-Schwarz. Only the uncentered moment is truncated.
    norm_sq = delta**2 * R + height**2 * (end-R) - gain**2 / rho_hi
    distance_sq = 2 * (mean[1] - mean[0])
    return (tail_energy(visits, alpha) - distance_sq,
            moment - delta - root_upper(distance_sq * norm_sq))


def main():
    data = json.loads(Path(__file__).with_name("rate-certificates.json").read_text())
    for k, (low, high, *_) in PARAMETERS.items():
        paths = data[str(k)]
        tail, saving = margins(k, paths, verify(k, paths))
        if min(tail, saving) <= 0:
            raise ArithmeticError("inconclusive certificate")
        print(f"k={k}  initial rate in ({low / 10**6:.6f}, {high / 10**6:.6f}]"
              f"  margins {float(tail):.3g}, {float(saving):.3g}")


if __name__ == "__main__":
    main()
