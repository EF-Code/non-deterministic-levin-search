"""Search through two errors with hidden one-or-two-step block boundaries.

Only the physical simulator API is observed. No origin, edge labels other
than direction at forks, mark locations, or tree enumeration are needed.
"""
from math import isqrt
from multi_horizon import _History
from ranked_snapshots import Phase


def _validate(budget, slots):
    if type(budget) is not int or budget < 1 or type(slots) is not int or slots < 0:
        raise ValueError("positive integer budget and nonnegative integer slots required")


def blind_phase(sim, budget, padding, slots=2):
    """Cover source score <= budget with at most padding extra steps on the hit.

    Start at a fresh root. All indices below refer to physical steps.
    A miss is inconclusive. The simulator stays at a hit, with slots released.
    """
    _validate(budget, slots)
    if type(padding) is not int or padding < 0:
        raise ValueError("nonnegative integer padding bound required")
    # The longest child start is <= 4B and its key is <= 6B.
    prior = _History(6 * budget)
    route, anchors = [], []
    work = [0, 0, 0]
    runs = [1, 0, 0]

    def cap(rank):
        allowance = budget // rank
        return allowance + min(allowance, padding)

    def visit(level, limit, siblings=0):
        base = len(route)
        pending = []
        while len(route) - base < limit and not sim.accepted():
            arity = sim.arity()
            if not arity:
                break
            if arity not in (1, 2):
                raise ValueError("unary or binary simulator required")
            depth = len(route)
            if level == 2:
                rank = 1 + siblings + prior.prefix(depth + 1)[0]
                if depth - base + 1 > cap(rank):
                    break
            forced = level > 0 and depth == base
            if not forced and arity == 2 and level < 2:
                rank = (runs[1] + 1 if level == 0 else
                        1 + len(pending) + prior.prefix(depth + 1)[0])
                if rank <= budget:
                    keep = slots >= 2 or (slots == 1 and not anchors and
                                         (level == 1 or rank > isqrt(budget)))
                    if keep:
                        sim.save(len(anchors))
                        anchors.append(depth)
                    runs[level + 1] += 1
                    hit = visit(level + 1, cap(rank), len(pending))
                    if not hit:
                        del route[depth:]
                        sim.restart(len(anchors))
                        for i in range(anchors[-1] if anchors else 0, depth):
                            sim.step(route[i])
                    if keep:
                        anchors.pop()
                        sim.drop(len(anchors))
                    if hit:
                        return True
                    if level == 1:
                        # s = depth+1, k = base+1. The common prefix before
                        # fork k cancels when comparing two source deadlines.
                        pending.append(depth + 1 + min(padding, depth - base))
            bit = int(forced)
            sim.step(bit)
            route.append(bit)
            work[level] += 1
        for key in pending:
            prior.record(key, 1)
        return sim.accepted()

    return Phase(visit(0, cap(1)), tuple(runs), tuple(work))


def guesses(budget, slots=2):
    """No padding bound needed. Geometric retries start at ceil(B^(3/8))."""
    _validate(budget, slots)
    maximum = 3 * budget
    if slots < 2:
        yield maximum
        return
    # Three integer square roots give floor of the eighth root.
    d = isqrt(isqrt(isqrt(budget**3)))
    d += d**8 < budget**3
    while d*d < budget:
        yield d
        d *= 2
    yield maximum


def adaptive_phase(sim, budget, slots=2):
    """Return all attempted (padding guess, Phase) pairs, stopping at a hit."""
    trials = []
    for padding in guesses(budget, slots):
        if trials:
            sim.restart(0)
        out = blind_phase(sim, budget, padding, slots)
        trials.append((padding, out))
        if out.found:
            break
    return trials
