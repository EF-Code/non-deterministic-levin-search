"""Bound the limiting worst-case mean on H_(k+1)(m), for fixed k >= 2.

SciPy proposes a flow and time prices. Integer arithmetic then checks a
feasible schedule and a lower bound independently of solver tolerances.
"""
import argparse
from fractions import Fraction
from math import factorial


def solve_flow(slots, epochs, ticks, levels, resolution):
    """One unit of mass moves between effort levels over successive epochs."""
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix

    width = levels + 1
    idle, start, finish, advance = np.arange(4 * epochs * width).reshape(4, epochs, width)
    rows, cols, values = [], [], []
    rhs = []

    def equation(terms, value=0):
        for column, coefficient in terms:
            rows.append(len(rhs))
            cols.append(column)
            values.append(coefficient)
        rhs.append(value)

    # Each epoch splits the previous state into idle mass and paid visits.
    # Active mass can finish at this level or flow on to the next one.
    for j in range(epochs):
        for i in range(width):
            terms = [(idle[j, i], 1), (start[j, i], 1)]
            if j:
                terms.extend([(idle[j - 1, i], -1), (finish[j - 1, i], -1)])
            equation(terms, int(j == 0 and i == 0))
            terms = [(start[j, i], 1), (finish[j, i], -1)]
            if i:
                terms.append((advance[j, i - 1], 1))
            if i < levels:
                terms.append((advance[j, i], -1))
            equation(terms)

    equalities = len(rhs)
    for j in range(epochs):
        terms = [(col, slots - 1) for col in start[j]]
        terms.extend((col, 1 / resolution) for col in advance[j, :-1])
        equation(terms, 1 / ticks)
    objective = np.zeros(4 * epochs * width)
    survival_cost = np.exp(-np.arange(width) / resolution) / ticks
    objective[idle] = survival_cost
    objective[finish] = survival_cost
    matrix = coo_matrix((values, (rows, cols)), shape=(len(rhs), len(objective))).tocsr()
    result = linprog(objective, A_ub=matrix[equalities:], b_ub=rhs[equalities:],
                     A_eq=matrix[:equalities], b_eq=rhs[:equalities], method="highs-ipm")
    if not result.success:
        raise RuntimeError(result.message)
    return result.x[start], result.x[advance], -result.ineqlin.marginals


SCALE = 10**12


def survival_bounds(levels, resolution):
    """Outward bounds on SCALE * exp(-i / resolution) by alternating series."""
    lower = sum(Fraction((-1)**i, factorial(i) * resolution**i) for i in range(14))
    upper = lower + Fraction(1, factorial(14) * resolution**14)
    lows, highs = [SCALE], [SCALE]
    for _ in range(levels):
        lows.append(lows[-1] * lower.numerator // lower.denominator)
        highs.append(-(-highs[-1] * upper.numerator // upper.denominator))
    return lows, highs


def price_bound(prices, lows, slots, ticks, resolution):
    """Minimize priced cost over single paths by backward induction."""
    # Values use units of 1 / (SCALE * ticks * resolution).
    future = [0] * len(lows)
    capacity_charge = 0
    for price in reversed(prices):
        price = max(0, round(float(price) * SCALE))
        capacity_charge += price * resolution
        active = None
        for i in reversed(range(len(lows))):
            stop = future[i] + lows[i] * resolution
            active = stop if active is None else min(stop, active + price * ticks)
            future[i] = min(stop, active + (slots - 1) * price * ticks * resolution)
    return Fraction(future[0] - capacity_charge, SCALE * ticks * resolution)


def schedule_bound(starts, advances, highs, slots, resolution):
    """Reconstruct nonnegative integer flows and charge their actual work."""
    mass = [SCALE] + [0] * (len(highs) - 1)
    total = 0
    survival = SCALE**2
    for starts_row, advances_row in zip(starts, advances):
        incoming = 0
        work = 0
        for i, available in enumerate(mass):
            start = min(available, max(0, round(float(starts_row[i]) * SCALE)))
            active = incoming + start
            outgoing = 0
            if i + 1 < len(mass):
                outgoing = min(active, max(0, round(float(advances_row[i]) * SCALE)))
            mass[i] = available + incoming - outgoing
            work += (slots - 1) * resolution * start + outgoing
            incoming = outgoing
        after = sum(count * prob for count, prob in zip(mass, highs))
        # Interleaving equal fractions of each path gives linear survival bounds.
        total += work * (survival + after)
        survival = after
    # Effort-two sweeps have mean extra cost <= (slots + 1) * 2/3.
    return Fraction(total, 2 * SCALE**3 * resolution) + Fraction(
        2 * (slots + 1) * survival, 3 * SCALE**2
    )


def mean_bounds(slots, horizon, ticks, cap, resolution):
    if slots < 2 or min(horizon, ticks, cap, resolution) < 1:
        raise ValueError("use at least two slots and positive integer grid parameters")
    levels = cap * resolution
    starts, advances, prices = solve_flow(slots, horizon * ticks, ticks, levels, resolution)
    lows, highs = survival_bounds(levels, resolution)
    rounding = Fraction(1, 8 * resolution**2) + Fraction(highs[-1], SCALE)
    lower = 1 + price_bound(prices, lows, slots, ticks, resolution) - horizon * rounding
    upper = 1 + schedule_bound(starts, advances, highs, slots, resolution)
    if lower > upper:
        raise AssertionError("inconsistent bounds")
    return lower, upper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--slots', type=int, nargs='+', default=[2, 3, 4])
    parser.add_argument('--horizon', type=int, default=12)
    parser.add_argument('--ticks', type=int, default=16, help='epochs per normalized time unit')
    parser.add_argument('--cap', type=int, default=9, help='maximum cumulative effort')
    parser.add_argument('--resolution', type=int, default=12, help='effort steps per unit')
    args = parser.parse_args()
    print("slots lower upper")
    for slots in args.slots:
        lower, upper = mean_bounds(slots, args.horizon, args.ticks, args.cap, args.resolution)
        below = lower * 100000 // 1
        above = -(-upper * 100000 // 1)
        print(slots, f"{below / 100000:.5f}", f"{above / 100000:.5f}", flush=True)


if __name__ == '__main__':
    main()
