"""Check the depth-first conversion and compute finite lower certificates."""
from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path
from random import Random

from audit.verify_paid import ledger
from audit.verify_replay import audit_plan, shortest
from replay.ordered import ordered_plan
from replay.paid import paid_plan


def usage(forest):
    """Count advances and restores by destination, including free ones."""
    counts = {}
    stack = list(forest)
    while stack:
        v, cs = stack.pop()
        pair = counts.setdefault(v, [0, 0])
        pair[0] += 1
        pair[1] += max(0, len(cs)-1)
        stack.extend(cs)
    return counts


def verify(inputs, k):
    nodes, cost, save, restore = inputs
    opt, original = paid_plan(*inputs, k)
    best, work, extra, forest = ordered_plan(*inputs, k)
    old = ledger(*inputs, k, original)
    new = ledger(*inputs, k, forest, unique=False)
    if not (opt == best == sum(old) and work == sum(new)
            and old[::2] == new[::2] and best <= work <= best+extra):
        raise AssertionError((inputs, k, old, new, opt, work, extra))
    if usage(original) != usage(forest):
        raise AssertionError('per-label counts changed')
    if audit_plan(nodes, cost, k, forest) != new[0]:
        raise AssertionError('forward work')
    if save[1:] and min(save[1:]) > 0:
        if 2*extra*min(save[1:]) > max(save[1:])*old[1]:
            raise AssertionError('fee ratio bound')
    return opt, work, extra


def sample(count=2000):
    rng = Random(42)
    for _ in range(count):
        n = rng.randint(1, 55)
        nodes = [[] for _ in range(n)]
        for x in range(1, n):
            nodes[rng.randrange(x)].append(x)
        cost = [0]+[rng.randint(1, 20) for _ in nodes[1:]]
        save = [0]+[rng.randint(0, 20) for _ in nodes[1:]]
        restore = [0]+[rng.randint(0, 20) for _ in nodes[1:]]
        for k in (1, 2, 3):
            verify((nodes, cost, save, restore), k)
    return 3*count


def prices(h, scale, p, q):
    if not (h >= 2 and scale >= 2 and p >= q >= 1):
        raise ValueError('invalid instance parameters')
    a = p*scale
    big, small = p*h*scale, q*h*scale
    y = (big+small+a+h-2)//(h-1)
    return a, y, big, small


def instance(m, h, scale, p=1, q=1):
    """Make the one-slot family with write ratio p/q. Root, stem, m groups."""
    if m < 1:
        raise ValueError('invalid instance parameters')
    a, y, big, small = prices(h, scale, p, q)
    nodes = [[1], []]
    cost = [0, a]
    save = [0, big]
    blocks = []
    for _ in range(m):
        x = len(nodes)
        nodes[1].append(x)
        red = list(range(x+2, x+2+h))
        blue = list(range(x+2+h, x+2+2*h))
        nodes.extend([red+[x+1], blue]+[[] for _ in red+blue])
        cost.extend([1, y]+[1]*(2*h))
        save.extend([big]+[small]*(2*h+1))
        blocks.append(sum(1 << t for t in red+blue))
    return (nodes, cost, save, [0]*len(nodes)), blocks


def bounds(m, h, scale, p=1, q=1, slots=1, copies=10):
    """Ordered lower and unrestricted upper bounds without materializing the tree."""
    if not (m >= 1 and slots >= 1 and copies >= 1):
        raise ValueError('invalid bound parameters')
    a, y, big, small = prices(h, scale, p, q)
    base = m*(small+a+y+3*h+1)
    low = base + (m//2)*big + (m%2)*(big-h)
    high = base + min(big, m*(big-h))
    for _ in range(1, slots):
        high = copies*high+low+small
        low *= copies
    return low, high


def lift(inputs, low, copies):
    """Join copies of a k-slot example under one new stem for k+1 slots."""
    if copies < 1 or low < 1:
        raise ValueError('positive copy count and lower bound required')
    tree, weights, writes, reads = inputs
    nodes, cost, save, restore = [[1], []], [0, low], [0, min(writes[1:])], [0, 0]
    for _ in range(copies):
        offset = len(nodes)-1
        nodes[1].extend(v+offset for v in tree[0])
        nodes.extend([[v+offset for v in cs] for cs in tree[1:]])
        cost.extend(weights[1:])
        save.extend(writes[1:])
        restore.extend(reads[1:])
    return nodes, cost, save, restore


def small():
    for m, h, scale, p, q in ((1, 2, 2, 1, 1), (2, 2, 5, 2, 1), (3, 2, 6, 1, 1)):
        inputs, blocks = instance(m, h, scale, p, q)
        low, high = bounds(m, h, scale, p, q)
        best, work, _ = verify(inputs, 1)
        nodes, cost, save, restore = inputs
        grouped = shortest(nodes, cost, 1, save, restore, blocks)
        if not (low == grouped <= work and best <= grouped and best == high):
            raise AssertionError((low, grouped, work, best, high))


def traces(folder):
    from replay.chex import HASHES, measurements
    print('trace,MB_per_s,slots,minimum_ns,ordered_ns,extra_bound_ns')
    for name in HASHES:
        nodes, cost, sizes = measurements(folder/(name+'.bin'))
        for rate in (10, 100, 1000, 10000):
            prices = [(size*1000+rate-1)//rate for size in sizes]
            for k in (1, 2):
                row = verify((nodes, cost, prices, prices), k)
                print(name, rate, k, *row, sep=',')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--chex', type=Path, help='directory of pinned CHEX data')
    args = parser.parse_args()
    if args.chex:
        traces(args.chex)
    else:
        small()
        base, _ = instance(3, 2, 6)
        tree = lift(base, bounds(3, 2, 6)[0], 32)
        print('two slots (optimum, constructed, extra bound):', verify(tree, 2))
        demo, _ = instance(32, 32, 100)
        print('one slot (optimum, constructed, extra bound):', verify(demo, 1))
        print('randomized plan checks:', sample())
        for p in (1, 2, 10):
            for k in (1, 2, 3):
                for t in (100, 10000):
                    lo, hi = bounds(t, t, t, p, slots=k, copies=t)
                    print('spread', p, 'slots', k, 'scale', t, 'D/U >=', Fraction(lo, hi),
                          'approx.', round(float(lo/hi), 5))
