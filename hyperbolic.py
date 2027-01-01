"""One-error product budgets and a strict best-horizon specialization.

See docs/hyperbolic.md. A fresh simulator supplies one snapshot. Every
step is charged, including on unsuccessful and timed-out alternatives.
"""
from ranked_snapshots import Phase


def product_phase(sim, budget, *, adaptive=False):
    """Visit product rows in fork order. A miss is inconclusive.

    adaptive=False uses local rank times duration. adaptive=True covers
    the strict best-horizon promise (ratio one, no exceptions). It may
    visit extra terminals compared with the full prefix-history test.
    """
    if type(budget) is not int or budget < 1:
        raise ValueError("positive integer threshold required")
    root = runs = work = longest = 0
    pivot = None
    closed = False
    while root < budget and not sim.accepted():
        size = sim.arity()
        if size == 0:
            break
        if size not in (1, 2):
            raise ValueError("unary or binary simulator required")
        if size == 2 and not closed:
            rank = runs + 1
            limit = budget // rank
            if adaptive:
                if pivot is None and longest > limit:
                    pivot = runs
                if pivot is not None:
                    limit -= rank - pivot
            if limit <= 0:
                closed = True
            else:
                runs += 1
                sim.save(0)
                sim.step(1)
                used = 1
                while used < limit and not sim.accepted() and sim.arity():
                    sim.step(0)
                    used += 1
                longest = max(longest, used)
                work += used
                if sim.accepted():
                    sim.drop(0)
                    break
                sim.restart(1)
                sim.drop(0)
        sim.step(0)
        root += 1
    return Phase(sim.accepted(), (1, runs), (root, work))
