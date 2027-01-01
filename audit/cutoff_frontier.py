"""Enumerate the strict two-error extremal trees by run positions and lengths."""
import json

from audit.ranked_snapshots import Trace
from multi_horizon import strict_phase


def materialize(root, parents, children):
    """Parents are (absolute start, length). Children also give parent index."""
    tree = [[]]

    def attach(v, length):
        start = len(tree)
        tree[v].append(start)
        tree.extend([[k + 1] for k in range(start, start + length - 1)])
        tree.append([])
        return start

    attach(0, root)
    offsets = [attach(k - 1, t) for k, t in parents]
    for i, s, t in children:
        attach(offsets[i] + s - parents[i][0] - 1, t)
    return tree


def maximum(b):
    best, count = 0, 0
    plan = None

    def visit(k, parents, children, cost):
        nonlocal best, count, plan
        count += 1
        if cost > best:
            best, plan = cost, (parents, children)
        rank = len(parents) + 1
        cap = b // rank
        for start in range(k, b + 1):
            for length in range(1, cap + 1):
                end = start + length - 1
                if any(min(t, end - j + 1) > cap for j, t in parents):
                    break
                row = parents + ((start, length),)

                def extend(next_step, tails, total):
                    visit(start + 1, row, tails, total)
                    for s in range(next_step, end + 1):
                        for t in range(1, b + 1):
                            u = s + t - 1
                            if any(min(l, u - j + 1) > cap for j, l in parents):
                                break
                            clipped = [min(l, u - j + 1) for _, j, l in tails if j <= u]
                            if (1 + len(clipped)) * max([t] + clipped) > b:
                                break
                            extend(s + 1, tails + ((rank - 1, s, t),), total + t)

                extend(start + 1, children, cost + length)

    visit(1, (), (), b)
    tree = materialize(b, *plan)
    sim = Trace(tree, 2)
    out = strict_phase(sim, b)
    assert sim.steps == out.logical == best == len(tree) - 1
    return dict(budget=b, maximum=best, trees=count, parents=plan[0], children=plan[1])


if __name__ == "__main__":
    print(json.dumps([maximum(b) for b in range(1, 9)], indent=2))
