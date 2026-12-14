"""Exact joint deadline and mean checks for symmetric four-leaf replay trees.

Run with Python 3.10+. Enumerate the legal inspection histories before
using tree symmetry, then solve the small mixed games by exact elimination.
"""
from collections import defaultdict, deque
from fractions import Fraction
from itertools import combinations

from snapshot_lemma_check import ReplayGraph
from snapshot_tradeoff import hard_tree


def four_leaf_tree(stem, branch, tip):
    """Distances to the common fork, from it to each local fork, and to a leaf."""
    if min(stem, branch, tip) < 1:
        raise ValueError("all three lengths must be positive")
    nodes = [[]]

    def extend(start, length):
        for _ in range(length):
            nodes[start].append(len(nodes))
            start = len(nodes)
            nodes.append([])
        return start

    common = extend(0, stem)
    for _ in range(2):
        local = extend(common, branch)
        for _ in range(2):
            extend(local, tip)
    return nodes


def insert(frontier, label):
    """Keep times minimal in the componentwise order."""
    def precedes(x, y):
        return all(a <= b for a, b in zip(x, y))

    if any(precedes(old, label) for old in frontier):
        return False
    frontier[:] = [old for old in frontier if not precedes(label, old)]
    frontier.append(label)
    return True


def histories(graph):
    """All nondominated first-visit triples, separately for each leaf order."""
    if graph.leaf_count != 4:
        raise ValueError("expected four leaves")
    # The last component of an unfinished label is the current clock.
    labels = defaultdict(list)
    start = (graph.initial, ())
    labels[start].append((0,))
    queue = deque([(start, (0,))])
    result = defaultdict(list)
    while queue:
        key, label = queue.popleft()
        if label not in labels[key]:
            continue
        pos, order = key
        for dest in graph.free[pos]:
            new = (dest, order)
            if insert(labels[new], label):
                queue.appendleft((new, label))
        for dest, bit in graph.forward[pos]:
            time = label[-1] + 1
            times = label[:-1]
            seen = order
            if bit and bit not in order:
                seen += (bit,)
                times += (time,)
                if len(seen) == 3:
                    insert(result[seen], times)
                    continue
            new = (dest, seen)
            if insert(labels[new], times + (time,)):
                queue.append((new, times + (time,)))
    return {order: sorted(times) for order, times in result.items()}


def siblings(pair):
    return sum(pair) in (3, 12)


def strategies(triples):
    """Average each timing profile over orders with the same first-pair type."""
    groups = defaultdict(list)
    for order, times in triples.items():
        for t in times:
            groups[siblings(order[:2]), t].append(order)
    placements = list(combinations((1, 2, 4, 8), 2))
    columns = []
    for (_, times), orders in sorted(groups.items()):
        columns.append([[next(t for leaf, t in zip(order, times) if leaf in pair)
                         for order in orders] for pair in placements])
    return columns


def rows(columns, budget=None):
    """One row per distinct placement payoff across all strategy columns."""
    def average(times):
        total = sum(times) if budget is None else sum(t <= budget for t in times)
        return Fraction(total, len(times))

    return sorted({tuple(map(average, entries)) for entries in zip(*columns)})


def solve(equations):
    """Unique solution of a square rational system, or None if singular."""
    matrix = [list(map(Fraction, row)) for row in equations]
    for i in range(len(matrix)):
        pivot = next((j for j in range(i, len(matrix)) if matrix[j][i]), None)
        if pivot is None:
            return None
        matrix[i], matrix[pivot] = matrix[pivot], matrix[i]
        matrix[i] = [v / matrix[i][i] for v in matrix[i]]
        for j, row in enumerate(matrix):
            if j != i:
                matrix[j] = [x - row[i]*y for x, y in zip(row, matrix[i])]
    return tuple(row[-1] for row in matrix)


def maximin(payoffs, floors=()):
    """Maximize the minimum row payoff with optional (row, minimum) constraints."""
    n = len(payoffs[0])
    # Variables are n probabilities then the common guaranteed value.
    equality = (1,)*n + (0, 1)
    bounds = [tuple(int(i == j) for i in range(n)) + (0, 0) for j in range(n)]
    bounds += [row + (-1, 0) for row in payoffs]
    bounds += [row + (0, minimum) for row, minimum in floors]
    best = None
    for active in combinations(bounds, n):
        point = solve([equality, *active])
        if point is not None and all(sum(x*y for x, y in zip(row, point)) >= row[-1]
                                     for row in bounds):
            if best is None or point[-1] > best[-1]:
                best = point
    if best is None:
        raise ValueError("infeasible game")
    return best[-1], best[:-1]


def analyze(tree, slots):
    triples = histories(ReplayGraph(tree, slots))
    columns = strategies(triples)
    deadlines = sorted({t for times in triples.values() for path in times for t in path})
    outcomes = {t: rows(columns, t) for t in deadlines}
    optimum = {t: maximin(matrix)[0] for t, matrix in outcomes.items()}
    normalized = {tuple(value / optimum[t] for value in row)
                  for t, matrix in outcomes.items() for row in matrix if optimum[t]}
    fraction, _ = maximin(sorted(normalized))
    costs = [tuple(-x for x in row) for row in rows(columns)]
    mean, _ = maximin(costs)
    constrained = {t: -maximin(costs, [(row, optimum[t]) for row in matrix])[0]
                   for t, matrix in outcomes.items()}
    return fraction, -mean, optimum, constrained


def main():
    for slots in range(3):
        fraction, mean, opt, constrained = analyze(hard_tree(2, 2), slots)
        print(f"slots={slots}  simultaneous fraction={fraction}  minimum mean={mean}")
        print("deadline   optimal guarantee   least mean at that guarantee")
        for t in opt:
            print(f"{t:8}   {str(opt[t]):>17}   {constrained[t]}")


if __name__ == "__main__":
    main()
