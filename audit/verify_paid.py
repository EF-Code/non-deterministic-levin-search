"""Run replay commands literally and compare with shortest paths on small trees."""
from random import Random

from audit.verify_replay import shortest
from audit.verify_segments import shapes, flatten
from replay.__main__ import commands
from replay.paid import paid_curve, paid_plan


def ledger(nodes, cost, save, restore, slots, forest, *, unique=True):
    """Account for forward, save and restore work, without using occurrence ranks."""
    active = 0
    saved = {}
    seen = set()
    tests = [] if nodes[0] else [0]
    forward = writes = reads = 0
    for op, *args in commands(forest):
        if op == 'reset':
            active = 0
        elif op == 'step':
            if args[0] not in nodes[active]:
                raise AssertionError('not a child')
            active = args[0]
            forward += cost[active]
        elif op == 'save':
            if not 0 <= args[0] < slots or args[0] in saved:
                raise AssertionError('bad slot')
            if unique and active in seen:
                raise AssertionError('second save of the same vertex')
            seen.add(active)
            saved[args[0]] = active
            writes += save[active]
        elif op == 'restore':
            active = saved[args[0]]
            reads += restore[active]
        elif op == 'drop':
            del saved[args[0]]
        elif op == 'test' and active == args[0]:
            tests.append(active)
        else:
            raise AssertionError('bad command')
    if saved or sorted(tests) != [v for v, cs in enumerate(nodes) if not cs]:
        raise AssertionError('incomplete schedule')
    return forward, writes, reads


def verify(nodes, cost, save, restore, oracle=True):
    values = paid_curve(nodes, cost, save, restore)
    if values != sorted(values, reverse=True):
        raise AssertionError('cost increased with capacity')
    for slots in range(max(3, len(values))):
        value, forest = paid_plan(nodes, cost, save, restore, slots)
        actual = sum(ledger(nodes, cost, save, restore, slots, forest))
        expected = shortest(nodes, cost, slots, save, restore) if oracle else value
        if not actual == value == expected == values[min(slots, len(values)-1)]:
            raise AssertionError((nodes, cost, save, restore, slots, values,
                                  actual, value, expected, forest))
    return max(3, len(values))


def check(max_size=9):
    rng = Random(41)
    trees = cases = 0
    for n in range(1, max_size+1):
        for shape in shapes(n):
            nodes = flatten(shape)
            trees += 1
            cost = [0]+[rng.randint(1, 10) for _ in nodes[1:]]
            save = [0]+[rng.randint(0, 10) for _ in nodes[1:]]
            restore = [0]+[rng.randint(0, 16) for _ in nodes[1:]]
            for w, r in (([0]*n, restore), (save, [0]*n), (save, restore)):
                cases += verify(nodes, cost, w, r)
    return trees, cases


if __name__ == '__main__':
    print('shapes, cases:', check())
