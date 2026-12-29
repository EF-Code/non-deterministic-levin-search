"""Rank the runs between discrepancies, independently at each level.

See docs/ranked-snapshots.md. A simulator has arity, accepted, step, restart,
save and drop as in snapshot_tradeoff.Simulator. At each fork direction zero
is the prediction. Charge any prediction work on unary steps before the fork.
"""
from dataclasses import dataclass
from heapq import heappush, heappushpop

from ranked_search import adaptive


class _Stream:
    """One potentially interrupted ranked list, shared across all its parents."""
    def __init__(self):
        self.count = 0
        self.work = 0
        self.largest = []

    def start(self, budget, allowance, ignore):
        m = self.largest[0] if len(self.largest) > ignore else 0
        limit = allowance(budget, self.count + 1, m)
        if limit:
            self.count += 1
        return limit

    def finish(self, amount, ignore):
        self.work += amount
        if len(self.largest) <= ignore:
            heappush(self.largest, amount)
        else:
            heappushpop(self.largest, amount)


def _radix(depth, slots):
    lo, hi = 1, max(2, depth)
    while hi - lo > 1:
        mid = (hi + lo) // 2
        if mid ** (slots + 1) >= depth:
            hi = mid
        else:
            lo = mid
    return hi


class _Replay:
    """Reconstruct required parents lazily, never advancing just to make a copy.

    At a return, a checkpoint q**j moves per block is valid to the end of
    its block if its depth is at most current depth minus remaining moves.
    New copies use the path already being traversed for that return.
    """
    def __init__(self, sim, slots, depth):
        self.sim = sim
        self.route = []
        self.clock = 0
        q = _radix(depth, slots)
        self.blocks = [q**j for j in range(1, slots + 1)]
        self.depths = [0] * slots
        self.expiry = [0] * slots
        self.temporary = [0] * slots

    def park(self):
        """Lend an unused block slot to a pending return. No replay needed."""
        if not self.route:
            return
        for j, anchor in enumerate(self.depths):
            if anchor and self.expiry[j] <= self.clock:
                self.sim.drop(j)
                self.depths[j] = 0
            if not self.depths[j] and not self.temporary[j]:
                self.sim.save(j)
                self.temporary[j] = len(self.route)
                return

    def down(self, direction):
        self.sim.step(direction)
        self.route.append(direction)
        self.clock += 1

    def back(self, depth):
        self.clock += len(self.route) - depth
        del self.route[depth:]
        if depth and depth in self.temporary:
            j = self.temporary.index(depth)
            self.sim.restart(j + 1)
            self.sim.drop(j)
            self.temporary[j] = 0
            return
        start, band = 0, 0
        for j, anchor in enumerate(self.depths):
            if anchor and self.expiry[j] <= self.clock:
                self.sim.drop(j)
                self.depths[j] = 0
            elif anchor > start:
                start, band = anchor, j + 1
        self.sim.restart(band)

        for j in reversed(range(len(self.blocks))):
            if self.expiry[j] > self.clock:
                continue
            block = self.blocks[j]
            remain = block - self.clock % block
            self.expiry[j] = self.clock + remain
            anchor = depth - remain
            if anchor <= 0:
                continue
            # Existing outer checkpoints and all new ones are ancestors
            # on this same route, ordered by depth. Ties need no steps.
            assert start <= anchor
            for i in range(start, anchor):
                self.sim.step(self.route[i])
            if self.temporary[j]:
                self.sim.drop(j)
                self.temporary[j] = 0
            self.sim.save(j)
            self.depths[j] = start = anchor
        for i in range(start, depth):
            self.sim.step(self.route[i])

    def clear(self):
        for j, depth in enumerate(self.depths):
            if depth or self.temporary[j]:
                self.sim.drop(j)


@dataclass(frozen=True)
class Phase:
    found: bool
    runs: tuple[int, ...]
    edges: tuple[int, ...]

    @property
    def logical(self):
        return sum(self.edges)


def phase(sim, budget, errors, slots, allowance=adaptive, *, ignore=0, lend=True, horizon=None):
    """Search from a fresh root. An exhausted phase is inconclusive.

    Each run follows predicted edges, except its forced first deviation
    at positive levels. Only predicted steps inside its allowance can
    spawn children. Child visits are excluded from the parent's clock.
    An optional horizon cuts off unverified paths by absolute depth.
    """
    if any(type(x) is not int or x < 0 for x in (budget, errors, slots, ignore)) or not budget:
        raise ValueError("positive threshold and nonnegative integer limits required")
    if horizon is not None and (type(horizon) is not int or horizon <= 0):
        raise ValueError("a supplied horizon must be a positive integer")
    streams = [_Stream() for _ in range(errors + 1)]
    streams[0].count = 1
    replay = None if slots >= errors else _Replay(sim, slots, (errors + 1) * budget)
    down = sim.step if replay is None else replay.down

    def visit(level, limit, base):
        if horizon is not None:
            limit = min(limit, horizon - base)
        spent = 0
        if level:
            down(1)
            spent = 1
        while spent < limit and not sim.accepted():
            arity = sim.arity()
            if arity == 0:
                break
            if arity not in (1, 2):
                raise ValueError("expected unary or binary simulator")
            if arity == 2 and level < errors:
                child = streams[level + 1].start(budget, allowance, ignore)
                if child:
                    if replay is None:
                        sim.save(level)
                    else:
                        depth = len(replay.route)
                        if lend:
                            replay.park()
                    found = visit(level + 1, child, base + spent)
                    if replay is None:
                        if not found:
                            sim.restart(level + 1)
                        sim.drop(level)
                    elif not found:
                        replay.back(depth)
                    if found:
                        streams[level].finish(spent, ignore)
                        return True
            down(0)
            spent += 1
        streams[level].finish(spent, ignore)
        return sim.accepted()

    found = visit(0, budget, 0)
    if replay is not None:
        replay.clear()
    return Phase(found, tuple(s.count for s in streams), tuple(s.work for s in streams))


def _clipped_statistic(prefixes, end):
    """Order statistic of previous run lengths clipped at absolute step end.

    Prefix statistics increase, and the available length from the prefix's
    last fork decreases. Only the two sides of the crossing can maximize
    the minimum. A prefix statistic is zero until it has enough entries.
    """
    low, high = 0, len(prefixes)
    best = 0
    while low < high:
        mid = (low + high) // 2
        start, stat = prefixes[mid]
        available = end - start + 1
        best = max(best, min(stat, available))
        if stat < available:
            low = mid + 1
        else:
            high = mid
    return best


def best_horizon_phase(sim, budget, allowance=adaptive, *, ignore=0):
    """Cover the union over all positive horizons, with one error and one slot.

    At fork k and candidate duration t, the earliest useful cutoff is k+t-1.
    Use previous *observed* durations clipped at that cutoff. This needs
    one integer pair per attempted run, but only one runnable snapshot.
    """
    if type(budget) is not int or budget < 1 or type(ignore) is not int or ignore < 0:
        raise ValueError("positive threshold and nonnegative integer exception count required")
    prefix = []
    stream = _Stream()
    root = 0
    closed = False

    def result():
        return Phase(sim.accepted(), (1, len(prefix)), (root, stream.work))

    while root < budget and not sim.accepted():
        arity = sim.arity()
        if not arity:
            break
        if arity not in (1, 2):
            raise ValueError("expected unary or binary simulator")
        if arity == 2 and not closed:
            rank = len(prefix) + 1
            lo, hi = 0, budget // rank + 1
            while hi - lo > 1:
                t = (lo + hi) // 2
                earlier = _clipped_statistic(prefix, root + t)
                if t <= allowance(budget, rank, earlier):
                    lo = t
                else:
                    hi = t
            if not lo:
                closed = True
            else:
                sim.save(0)
                sim.step(1)
                spent = 1
                while spent < lo and not sim.accepted() and sim.arity():
                    sim.step(0)
                    spent += 1
                stream.finish(spent, ignore)
                stat = stream.largest[0] if len(stream.largest) > ignore else 0
                prefix.append((root + 1, stat))
                if sim.accepted():
                    sim.drop(0)
                    return result()
                sim.restart(1)
                sim.drop(0)
        sim.step(0)
        root += 1
    return result()


def stage_threshold(exponent, errors, slots):
    """Largest integer B with B**alpha <= 2**exponent, alpha from the note."""
    if slots >= errors:
        return 1 << exponent
    # alpha = (slots+2)/(slots+1). Use integer arithmetic at boundaries.
    target = 1 << (exponent * (slots + 1))
    lo, hi = 1, 1 << (exponent + 1)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if mid ** (slots + 2) <= target:
            lo = mid
        else:
            hi = mid
    return lo
