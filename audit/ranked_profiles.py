"""Compare online work, exhaustive profiles, and the exact integer envelope.

The oracle computes the price directly from cap probabilities, independently
of the scheduler's inverse. B+1 represents the first duration beyond the threshold. Longer durations
(including divergent probes) produce identical observations and can only
remove eligible targets.
Run with python -m audit.ranked_profiles from the repository root.
"""
import csv
from functools import lru_cache
from fractions import Fraction
from itertools import product
import sys

from ranked_search import Attempt, Cost, adaptive, bounded, phase


def price(t, m, policy):
    if policy != "adaptive":
        return max(Fraction(t), Fraction(m, int(policy)))
    if m <= t:
        return Fraction(t)
    # E[min(m/t, R)] evaluated by summing point masses up to the final tail.
    ratio = Fraction(m, t)
    mass, cap, value = Fraction(1), 1, 0
    j = 1
    while cap < ratio:
        tail = Fraction(8, 3 * 2**j * j * (j + 1))
        value += cap * (mass - tail)
        mass, cap = tail, 2 ** (2 ** (j - 1))
        j += 1
    return m / (value + mass * ratio)


def measure(b, ranks, policy, d):
    rule = adaptive if policy == "adaptive" else bounded(int(policy))
    prices = {(t, m): price(t, m, policy)
              for t in range(1, b + 1) for m in range(b + 2)}
    # Count layers up through the final trimmed maximum, then the d outliers.
    exact = max(sum(min(ranks, b // prices[h, m]) for h in range(1, m + 1))
                + sum(min(d, ranks, b // h) for h in range(m + 1, b + 1))
                for m in range(b // (d + 1) + 1))
    cases = eligible = missed = worst = 0
    cached_rule = lru_cache(maxsize=None)(rule)
    for profile in product(range(1, b + 2), repeat=ranks):
        cases += 1
        completed = set()

        def probes():
            for rank, duration in enumerate(profile, 1):
                def attempt(limit, i=rank, t=duration):
                    if t <= limit:
                        completed.add(i)
                    return Attempt(Cost(run=min(t, limit)))
                yield attempt

        record = phase(probes, b, cached_rule, ignore=d)
        worst = max(worst, record.cost.total)
        for i, t in enumerate(profile, 1):
            # Use the full counterfactual durations, never the timeouts.
            before = sorted(profile[:i-1], reverse=True)
            previous = before[d] if len(before) > d else 0
            if t <= b and i * prices[t, previous] <= b:
                eligible += 1
                missed += int(i not in completed)
    return dict(policy=policy, ignored=d, budget=b, ranks=ranks, profiles=cases,
                eligible=eligible, missed=missed, maximum=worst, formula=exact)


if __name__ == "__main__":
    fields = ("policy", "ignored", "budget", "ranks", "profiles", "eligible",
              "missed", "maximum", "formula")
    writer = csv.DictWriter(sys.stdout, fields, lineterminator="\n")
    writer.writeheader()
    for b in range(1, 10):
        for policy in ("1", "2", "4", "adaptive"):
            for d in range(3):
                writer.writerow(measure(b, 5, policy, d))
