"""Run the sixteen-leaf search policies on the forward-only simulator."""
from random import Random

from audit.verify_sixteen import advice, load
from snapshot_tradeoff import Simulator, hard_tree


def message(lengths, bits):
    """The sender sees the four lengths, but no marks, deadline or coins."""
    if bits == 0:
        return ''
    if bits == 1:
        w, x, _, z = lengths
        return str(int(z >= w+x))
    if bits == 2:
        return advice(lengths)
    raise ValueError('expected 0, 1 or 2 bits')


def sample_order(code, rng):
    """Choose using integer weights, then independently swap each fork."""
    name = {'': 'blind', '0': 'single', '1': '11'}.get(code, code)
    if code not in ('', '0', '1', '00', '01', '10', '11'):
        raise ValueError(code)
    orders = load()['menu'][name]['orders']
    roll = rng.randrange(sum(orders.values()))
    for order, weight in orders.items():
        roll -= weight
        if roll < 0:
            break
    flips = [rng.randrange(2) for _ in range(16)]

    def permute(h):
        path = format(int(h, 16), '04b')
        return ''.join(str(int(bit) ^ flips[int('1'+path[:i], 2)])
                       for i, bit in enumerate(path))

    return [int(permute(h), 2) for h in order]


def inspect(sim, order):
    """Use eight slots. A fork is saved until entering its second child."""
    yield from _traverse(sim, lambda _: iter(order))


def adaptive(sim, rng):
    """Learn the lengths on the first random descent, without a sender."""
    def order(lengths):
        first = rng.randrange(16)
        yield first
        # Iteration resumes only after the traversal measured all four paths.
        plan = sample_order(message(lengths, 2), rng)
        shift = first ^ plan[0]
        for leaf in plan[1:]:
            yield leaf ^ shift

    yield from _traverse(sim, order)


def _traverse(sim, make_order):
    free = list(range(8))
    pending = {}

    def descend():
        while sim.arity() == 1:
            sim.step(0)

    descend()
    lengths = []
    for i, leaf in enumerate(make_order(lengths)):
        path = format(leaf, '04b')
        start = 0
        if i:
            fork = max((p for p in pending if path.startswith(p)), key=len)
            slot = pending.pop(fork)
            sim.restart(slot+1)
            sim.drop(slot)
            free.append(slot)
            sim.step(int(path[len(fork)]))
            descend()
            start = len(fork)+1
        for level in range(start, 4):
            slot = free.pop()
            sim.save(slot)
            pending[path[:level]] = slot
            before = sim.steps
            sim.step(int(path[level]))
            descend()
            if not i:
                lengths.append(sim.steps - before)
        yield leaf, sim.steps
        if sim.accepted():
            return


if __name__ == '__main__':
    lengths = (9, 5, 3, 1)  # H_4(2), excluding its initial stem
    for bits in range(3):
        code = message(lengths, bits)
        sim = Simulator(hard_tree(2, 4), 8)
        print(f'bits={bits}  message={code!r}  (leaf, steps)')
        print(list(inspect(sim, sample_order(code, Random(0)))))
    print('adaptive, no message')
    print(list(adaptive(Simulator(hard_tree(2, 4), 8), Random(0))))
