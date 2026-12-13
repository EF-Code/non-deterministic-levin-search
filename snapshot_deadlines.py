"""One run of the fixed-slot deadline strategy and its asymptotic constants.

The simulator runs the all-reject transcript. The success guarantee averages
over the random choice of groups and probes, for any fixed set of m marks.
"""
from math import ceil, expm1, log1p
from random import Random

from snapshot_tradeoff import Simulator, hard_tree


def allocation(slots, target):
    """Return the group fraction and the number of probes per H_2 copy divided by m."""
    if slots < 1 or not 0 < target < 1:
        raise ValueError("use a positive slot count and a target strictly between 0 and 1")
    required = -log1p(-target)
    if slots == 1:
        return 1.0, required
    # Solve exp(z) - 1 - z = slots - 1 on the nonnegative half-line.
    low, high = 0.0, 2 * log1p(slots)
    for _ in range(60):
        mid = (low + high) / 2
        if expm1(mid) - mid < slots - 1:
            low = mid
        else:
            high = mid
    if required >= high:
        return 1.0, required
    return target / -expm1(-high), high


def probe_schedule(sim, m, slots, groups, probes, rng):
    """Probe every H_2 copy in each selected top group using independent draws."""
    height = m.bit_length() - 1

    def fork(index):
        for shift in reversed(range(height)):
            sim.step((index >> shift) & 1)

    def visit(level):
        for _ in range(m ** level):
            sim.step(0)
        slot = slots + 1 - level
        sim.save(slot)
        if level == 2:
            for _ in range(probes):
                sim.restart(slot + 1)
                fork(rng.randrange(m))
                for _ in range(m):
                    sim.step(0)
                fork(rng.randrange(m))
        else:
            children = rng.sample(range(m), groups) if slot == 0 else range(m)
            for child in children:
                sim.restart(slot + 1)
                fork(child)
                visit(level - 1)
        sim.drop(slot)

    visit(slots + 1)


def probe_cost(m, slots, groups, probes):
    """Exact forward steps, including binary forks, for probe_schedule."""
    height = m.bit_length() - 1
    work = m ** (slots + 1)
    copies = 1
    for level in range(slots, 1, -1):
        copies *= groups if level == slots else m
        work += copies * (height + m ** level)
    return work + copies * probes * (m + 2 * height)


def main():
    target = -expm1(-1)
    print("slots fraction effort deadline/N m groups probes steps guaranteed_at_least")
    for slots, m in enumerate((16, 16, 8, 8, 4), start=1):
        fraction, effort = allocation(slots, target)
        limit = 1 + fraction * (slots - 1 + effort)
        groups = ceil(m * fraction)
        probes = ceil(m * effort)
        sim = Simulator(hard_tree(m, slots + 1), slots)
        probe_schedule(sim, m, slots, groups, probes, Random(13))
        if sim.steps != probe_cost(m, slots, groups, probes):
            raise AssertionError("simulated and calculated costs differ")
        guarantee = groups / m * -expm1(-probes / m)
        print(slots, f"{fraction:.6f}", f"{effort:.6f}", f"{limit:.6f}",
              m, groups, probes, sim.steps, f"{guarantee:.6f}")


if __name__ == "__main__":
    main()
