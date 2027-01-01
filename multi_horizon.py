"""Strict ranked coverage over all cutoffs. See docs/two-errors.md."""
from math import isqrt

from ranked_snapshots import Phase


class _History:
    """Sparse Fenwick tree of counts and longest durations by start step."""
    def __init__(self, depth):
        self.depth = depth
        self.data = {}

    def record(self, start, duration):
        while start <= self.depth:
            n, longest = self.data.get(start, (0, 0))
            self.data[start] = n + 1, max(duration, longest)
            start += start & -start

    def prefix(self, end):
        count = longest = 0
        while end > 0:
            n, length = self.data.get(end, (0, 0))
            count += n
            longest = max(longest, length)
            end &= end - 1
        return count, longest

    def permits(self, budget, end, need):
        rank = self.prefix(end)[0] + 1
        cap = budget // rank
        # A predecessor exceeds cap after clipping exactly if its start
        # is at most end-cap and its observed length exceeds cap.
        return need <= cap and self.prefix(end - cap)[1] <= cap


def strict_phase(sim, budget, errors=2, slots=2):
    """Find a verified terminal at any admissible cutoff. A miss is inconclusive.

    Start at a fresh root. Direction zero is the prediction. One live state
    and slots saved configurations suffice. For errors > 2 require full storage.
    """
    if any(type(x) is not int or x < 0 for x in (budget, errors, slots)) or not budget:
        raise ValueError("positive threshold and nonnegative integer counts required")
    if errors > 2 and slots < errors:
        raise ValueError("above two errors supply one slot per allowed error")

    history = [_History((errors + 1) * budget) for _ in range(errors + 1)]
    work = [0] * (errors + 1)
    runs = [1] + [0] * errors
    route = []
    anchors = []
    needs = [0] * (errors + 1)

    def allowed(level):
        end = len(route) + 1
        return all(history[j].permits(budget, end, needs[j])
                   for j in range(1, level + 1))

    def visit(level):
        base = len(route)
        spent = 0
        while spent < budget and not sim.accepted():
            arity = sim.arity()
            if not arity:
                break
            if arity not in (1, 2):
                raise ValueError("unary or binary simulator required")
            needs[level] = spent + 1
            if not allowed(level):
                break
            forced = level > 0 and spent == 0
            if not forced and arity == 2 and level < errors:
                needs[level + 1] = 1
                if allowed(level + 1):
                    # With one slot, save the inner fork on early parents
                    # and the outer fork on later ones.
                    park = slots >= errors or (slots == 1 and
                           (level == 1 or runs[1] + 1 > isqrt(budget)) and not anchors)
                    depth = len(route)
                    if park:
                        sim.save(len(anchors))
                        anchors.append(depth)
                    runs[level + 1] += 1
                    found = visit(level + 1)
                    if not found:
                        del route[depth:]
                        sim.restart(len(anchors))
                        for i in range(anchors[-1] if anchors else 0, depth):
                            sim.step(route[i])
                    if park:
                        anchors.pop()
                        sim.drop(len(anchors))
                    if found:
                        return True
            direction = int(forced)
            sim.step(direction)
            route.append(direction)
            spent += 1
            work[level] += 1
        if level and spent:
            history[level].record(base + 1, spent)
        return sim.accepted()

    found = visit(0)
    return Phase(found, tuple(runs), tuple(work))
