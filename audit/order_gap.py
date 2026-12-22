"""Compare unrestricted schedules with contiguous first-leaf blocks."""
from audit.verify_replay import shortest
from audit.verify_paid import ledger
from replay.paid import paid_plan


def example(m, a, read=0):
    """One stem and m groups. Each group has a singleton and a pair."""
    nodes = [[1], []]
    cost = [0, a+read]
    blocks = []
    for _ in range(m):
        x = len(nodes)
        nodes[1].append(x)
        nodes.extend([[x+1, x+2], [], [x+3, x+4], [], []])
        cost.extend([1, 1, 3*a, 1, 1])
        blocks.append(sum(1 << (x+i) for i in (1, 3, 4)))
    return nodes, cost, [0]+[a]*(len(nodes)-1), [0]+[read]*(len(nodes)-1), blocks


def targets(m, a, read=0):
    base = m*(5*a+5+3*read)
    return base+min(a, m*(a-1)), base+(m//2)*a+(m % 2)*(a-1)


def check(m, a, exhaustive=True, read=0):
    *inputs, blocks = example(m, a, read)
    free, grouped = targets(m, a, read)
    actual, forest = paid_plan(*inputs, 1)
    if actual != free or sum(ledger(*inputs, 1, forest)) != free:
        raise AssertionError((m, a, actual, free))
    if exhaustive:
        nodes, cost, save, restore = inputs
        args = nodes, cost, 1, save, restore
        result = (shortest(*args), shortest(*args, blocks))
        if result != (free, grouped):
            raise AssertionError((m, a, result, free, grouped))
    return free, grouped


if __name__ == '__main__':
    print('groups, charge, unrestricted, contiguous')
    for size in (1, 2, 3):
        for charge in (2, 3, 10):
            print(size, charge, *check(size, charge))
    print('equal save and restore, adjusted stem:', *check(3, 10, read=10))
