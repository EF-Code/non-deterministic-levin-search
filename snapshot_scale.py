"""Block-size advice experiment with three saved forks.

Weighted steps contract unary chains, charging their entire length and
reporting that length only after traversal. No inspected flag is internal.
"""
from random import Random

from audit.verify_scale import ORDERS


def levels(depth):
    """Allowed log2 block sizes, six levels apart."""
    if depth < 10:
        raise ValueError('expected depth at least ten')
    return range(9, depth, 6)


def lengths(depth, exponent):
    if exponent not in levels(depth):
        raise ValueError('invalid block size')
    z = 4 * (1 << depth) * (depth + 1200)
    result = [1]*depth
    result[depth-exponent-1] = 2 * (1 << depth) * z
    result[-7], result[-2], result[-1] = 1024, 100, z
    return tuple(result)


class WeightedReplay:
    """Abstract complete binary tree with terminal flags and three slots."""

    def __init__(self, costs, marks=()):
        self._costs = costs
        self._marks = set(marks)
        self._active = ''
        self._saved = [None]*3
        self.steps = 0
        self.peak = 0

    def step(self, bit):
        cost = self._costs[len(self._active)]
        self._active += bit
        self.steps += cost
        return cost

    def save(self, slot):
        if self._saved[slot] is not None:
            raise ValueError('occupied slot')
        self._saved[slot] = self._active
        self.peak = max(self.peak, sum(p is not None for p in self._saved))

    def restore(self, slot, drop=False):
        if self._saved[slot] is None:
            raise ValueError('empty slot')
        self._active = self._saved[slot]
        if drop:
            self._saved[slot] = None

    def reset(self):
        self._active = ''

    def accepted(self):
        return len(self._active) == len(self._costs) and int(self._active, 2) in self._marks


def initial_paths(rng):
    flips = [rng.randrange(2) for _ in range(64)]
    for x in rng.choice(ORDERS):
        path = format(x, '06b')
        yield ''.join(str(int(bit) ^ flips[int('1'+path[:i], 2)])
                      for i, bit in enumerate(path))


def probe_seven(sim, paths):
    """Start at the local fork. Slot zero holds the enclosing block."""
    free = [1, 2]
    pending = {}
    for i, path in enumerate(paths):
        start = 0
        if i:
            fork = max((p for p in pending if path.startswith(p)), key=len)
            slot = pending.pop(fork)
            sim.restore(slot, drop=True)
            free.append(slot)
            sim.step(path[len(fork)])
            start = len(fork)+1
        for j in range(start, 6):
            sibling = path[:j] + str(1-int(path[j]))
            if any(q.startswith(sibling) for q in paths[i+1:]):
                slot = free.pop()
                pending[path[:j]] = slot
                sim.save(slot)
            sim.step(path[j])
        yield path


def probe(sim, depth, rng, advice=None):
    """Yield (leaf, elapsed work) until acceptance or the end of the pass.

    Advice is the zero-based index into levels(depth). Without it, find
    the expensive path on the first uniform descent. In either mode the
    order, including the unvisited tail, is independent of the deadline.
    """
    options = levels(depth)
    if advice is not None and not 0 <= advice < len(options):
        raise ValueError('invalid advice')
    first = format(rng.randrange(1 << depth), f'0{depth}b')
    for i, bit in enumerate(first, 1):
        price = sim.step(bit)
        if (advice is None and price > 1) or (advice is not None and i == depth-options[advice]):
            break
    r = 1 << (depth-i)
    count = 1 << i
    quota = 3*r//5
    first_block = int(first[:i], 2)
    for rank in range(count):
        block = first_block ^ rank
        if rank:
            sim.reset()
            for bit in format(block, f'0{i}b'):
                sim.step(bit)
        sim.save(0)
        seen = set()
        if not rank:
            local = format(rng.randrange(r//64), f'0{depth-i-6}b')
            for bit in local:
                sim.step(bit)
            for path in probe_seven(sim, list(initial_paths(rng))):
                leaf = int(local+path, 2)
                seen.add(leaf)
                yield block*r+leaf, sim.steps
                if sim.accepted():
                    return
        # Sampling without replacement by rejection uses no saved forks.
        while len(seen) < quota:
            leaf = rng.randrange(r)
            if leaf in seen:
                continue
            seen.add(leaf)
            sim.restore(0, drop=len(seen) == quota)
            for bit in format(leaf, f'0{depth-i}b'):
                sim.step(bit)
            yield block*r+leaf, sim.steps
            if sim.accepted():
                return


def common_order(depth, group_log, rng, quotas=None):
    """One pass independent of the true block size. Yield paths by group."""
    if group_log not in levels(depth):
        raise ValueError('invalid group size')
    size = 1 << group_log
    count = 1 << (depth-group_log)
    offset = rng.randrange(count)
    if quotas is not None:
        quotas = iter(quotas)
    for rank in range(count):
        quota = size//2 if quotas is None else next(quotas)
        if not 7 <= quota <= size:
            raise ValueError('invalid quota')
        base = (offset ^ rank)*size
        seen = set()
        if not rank:
            local = rng.randrange(size//64)*64
            for path in initial_paths(rng):
                leaf = local + int(path, 2)
                seen.add(leaf)
                yield base+leaf
        while len(seen) < quota:
            leaf = rng.randrange(size)
            if leaf not in seen:
                seen.add(leaf)
                yield base+leaf


def common_probe(sim, depth, group_log, rng, quotas=None):
    """Replay one order at every block size, even on a miss by the selector.

    The first long edge tells the executor where to save a configuration.
    The order generator never sees a length or the state of the executor.
    """
    from itertools import islice
    order = common_order(depth, group_log, rng, quotas)
    seven = [format(x, f'0{depth}b') for x in islice(order, 7)]
    block = None
    for i, bit in enumerate(seven[0][:-6], 1):
        if sim.step(bit) > 1 and block is None:
            block = seven[0][:i]
            sim.save(0)
    for path in probe_seven(sim, [x[-6:] for x in seven]):
        yield int(seven[0][:-6]+path, 2), sim.steps
        if sim.accepted():
            return
    for leaf in order:
        path = format(leaf, f'0{depth}b')
        changed = not path.startswith(block)
        sim.restore(0, drop=changed)
        if changed:
            sim.reset()
            block = path[:len(block)]
            for bit in block:
                sim.step(bit)
            sim.save(0)
        for bit in path[len(block):]:
            sim.step(bit)
        yield leaf, sim.steps
        if sim.accepted():
            return


if __name__ == '__main__':
    depth = 16
    for index, exponent in enumerate(levels(depth)):
        costs = lengths(depth, exponent)
        for code in (None, index):
            sim = WeightedReplay(costs)
            trace = list(probe(sim, depth, Random(0), code))
            print(f'block={1 << exponent}  advice={code}  probes={len(trace)}'
                  f'  slots={sim.peak}  work={sim.steps}')

        sim = WeightedReplay(costs)
        trace = list(common_probe(sim, depth, 9, Random(0)))
        print(f'block={1 << exponent}  common order  probes={len(trace)}'
              f'  slots={sim.peak}  work={sim.steps}')
