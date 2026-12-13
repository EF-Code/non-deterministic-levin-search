"""Exact finite checks of manuscript Lemma 2 and hidden-leaf search.

Run with Python 3.10+. The graph includes every unary stem position. A mask
records which leaves have been inspected, and a position records the active
configuration and retained copies. Only the latter affects the legal moves.
"""
import argparse
from array import array
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, product
from math import comb

from snapshot_tradeoff import Simulator, hard_tree


class ReplayGraph:
    def __init__(self, children, slots):
        if slots < 0:
            raise ValueError("slots must be nonnegative")
        leaves = [v for v, successors in enumerate(children) if not successors]
        self.leaf_count = len(leaves)
        leaf_bits = {v: 1 << index for index, v in enumerate(leaves)}
        self.initial_mask = leaf_bits.get(0, 0)

        # Keeping the root or a duplicate in a slot adds no restore target.
        saved_sets = [frozenset(copy_set)
                      for count in range(min(slots, len(children) - 1) + 1)
                      for copy_set in combinations(range(1, len(children)), count)]
        positions = [(active, saved) for saved in saved_sets for active in range(len(children))]
        index = {position: i for i, position in enumerate(positions)}
        self.initial = index[0, frozenset()]
        self.free = []
        self.forward = []
        for active, saved in positions:
            resets = [(v, saved) for v in saved | {0} if v != active]
            evictions = [(active, saved - {v}) for v in saved]
            saves = []
            if active and active not in saved and len(saved) < slots:
                saves.append((active, saved | {active}))
            self.free.append(tuple(index[p] for p in resets + evictions + saves))
            self.forward.append(tuple((index[v, saved], leaf_bits.get(v, 0))
                                      for v in children[active]))
        self.size = len(positions)


def first_mask_costs(graph, marks=0):
    """Yield each reachable inspection mask and its minimum cost, in cost order.

    For s uniform marks, C(N-i,s) placements still need the next forward
    step after i distinct leaves. Once all placements have hit, subsequent
    steps have zero weight. A full cover therefore gives the sum of the hit
    times over all placements. Integer-distance buckets implement Dijkstra.
    """
    n = graph.leaf_count
    if not 0 <= marks <= n:
        raise ValueError("marks must be between zero and the leaf count")
    weights = [comb(n - seen, marks) for seen in range(n + 1)]
    start = graph.initial_mask * graph.size + graph.initial
    distance = array('i', [-1]) * (graph.size * (1 << n))
    distance[start] = 0
    buckets = defaultdict(list)
    buckets[0].append(start)
    reported = set()
    cost = 0
    while buckets:
        bucket = buckets.get(cost)
        if bucket is None:
            cost += 1
            continue
        while bucket:
            state = bucket.pop()
            if distance[state] != cost:
                continue
            seen, position = divmod(state, graph.size)
            count = seen.bit_count()
            if seen not in reported:
                reported.add(seen)
                yield seen, cost
            offset = state - position
            for dest in graph.free[position]:
                neighbor = offset + dest
                if distance[neighbor] == -1 or cost < distance[neighbor]:
                    distance[neighbor] = cost
                    bucket.append(neighbor)
            next_cost = cost + weights[count]
            for dest, leaf_bit in graph.forward[position]:
                neighbor = (seen | leaf_bit) * graph.size + dest
                if distance[neighbor] == -1 or next_cost < distance[neighbor]:
                    distance[neighbor] = next_cost
                    buckets[next_cost].append(neighbor)
        del buckets[cost]
        cost += 1


def minimum_costs(graph, marks=0):
    """Minimum cost for each number of distinct leaves."""
    profile = [None] * (graph.leaf_count + 1)
    profile[0] = 0
    for mask, cost in first_mask_costs(graph, marks):
        count = mask.bit_count()
        if profile[count] is None:
            profile[count] = cost
        if count == graph.leaf_count:
            return profile
    raise AssertionError("tree must be coverable")


def four_leaf_deadlines():
    """Certify each deadline value by matching search and placement mixtures."""
    costs = dict(first_mask_costs(ReplayGraph(hard_tree(2, 2), 1)))
    placements = [mask for mask in range(16) if mask.bit_count() == 2]
    # hard_tree numbers the two leaves of each half consecutively.
    sibling_pairs = [0b0011, 0b1100]

    def hit_rate(mask, choices):
        return Fraction(sum(bool(mask & choice) for choice in choices), len(choices))

    for budget in sorted(set(costs.values())):
        feasible = [mask for mask, cost in costs.items() if cost <= budget]
        uniform = max(hit_rate(mask, placements) for mask in feasible)
        most_leaves = max(mask.bit_count() for mask in feasible)
        policy = [mask for mask in feasible if mask.bit_count() == most_leaves]
        guaranteed = min(hit_rate(marks, policy) for marks in placements)
        # Each placement distribution bounds every randomized search from above.
        upper = min(max(hit_rate(mask, prior) for mask in feasible)
                    for prior in (placements, sibling_pairs))
        if guaranteed != upper:
            raise AssertionError((budget, guaranteed, upper))
        yield budget, uniform, guaranteed


def block_limit(m, budget, block_size):
    """Upper bound on blocks touched in H_2(m) with one slot, for budget >= m²."""
    return min(m * m // block_size, (budget - m * m) // m + m // block_size)


def check_block_counts(m):
    """Check the stem charge at the cheapest realization of every exact leaf set."""
    graph = ReplayGraph(hard_tree(m, 2), 1)
    checked = 0
    for mask, cost in first_mask_costs(graph):
        checked += 1
        if not mask:
            continue
        # Consecutive blocks are nested inside the groups in hard_tree's leaf order.
        for power in range(m.bit_length()):
            size = 1 << power
            block = (1 << size) - 1
            touched = sum(bool(mask & (block << start)) for start in range(0, m * m, size))
            if touched > block_limit(m, cost, size):
                raise AssertionError((m, mask, cost, size, touched))
    if checked != 1 << (m * m):
        raise AssertionError("missing leaf sets")
    return checked


def deadline_bounds(m, extra):
    """Exact rational bounds for one slot, m marks and extra steps beyond B_m."""
    if m < 2 or m & (m - 1) or extra < 0:
        raise ValueError("m must be a power of two >= 2 and extra must be nonnegative")
    h = m.bit_length() - 1
    leaves = m * m
    budget = leaves + h + m + m * h + extra

    def hit(total, marked, inspected):
        return 1 - Fraction(comb(total - inspected, marked), comb(total, marked))

    # Reserve a whole group for the last local snapshot.
    uniform_count = min(leaves, m + extra // (m + 2 * h))
    uniform_lower = hit(leaves, m, uniform_count)
    uniform_upper = hit(leaves, m, block_limit(m, budget, 1))
    # Sample distinct leaves from the common fork. The hider samples whole blocks.
    probes = min(leaves, (budget - leaves) // (m + 2 * h))
    worst_lower = hit(leaves, m, probes)
    size = 1 << (h // 2)
    worst_upper = hit(leaves // size, m // size, block_limit(m, budget, size))
    return uniform_lower, uniform_upper, worst_lower, worst_upper


def lexicographic_hit_times(m, depth):
    """Run one cover on the known hard tree, using only d-1 restorable slots."""
    sim = Simulator(hard_tree(m, depth), depth - 1)
    hit_times = []
    previous = None
    for path in product(range(m), repeat=depth):
        restart_at_root = previous is None or depth == 1
        if restart_at_root:
            start = 0
            sim.restart(0)
        else:
            changed = next(i for i in range(depth) if previous[i] != path[i])
            start = min(changed, depth - 2)
            for slot in range(start + 1, depth - 1):
                sim.drop(slot)
            sim.restart(start + 1)  # restore the fork at this level
        for level in range(start, depth):
            if level > start or restart_at_root:
                for _ in range(m ** (depth - level)):
                    sim.step(0)
                if level < depth - 1:
                    sim.save(level)
            for shift in reversed(range(m.bit_length() - 1)):
                sim.step((path[level] >> shift) & 1)
        assert sim.arity() == 0
        hit_times.append(sim.steps)
        previous = path
    return hit_times


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extended', action='store_true',
                        help='also solve the 16-leaf, one-slot case (requires over 1 GiB of RAM)')
    cases = [(2, 1), (4, 1), (8, 1), (2, 2), (2, 3)]
    extended = parser.parse_args().extended
    if extended:
        cases.append((4, 2))
    print("m d slots nodes min_steps_for_j_distinct_leaves uniform_mean_steps")
    for m, depth in cases:
        tree = hard_tree(m, depth)
        graph = ReplayGraph(tree, depth - 1)
        profile = minimum_costs(graph)
        feasible = [0, *lexicographic_hit_times(m, depth)]
        for j, steps in enumerate(profile):
            if not m * j <= steps <= feasible[j]:
                raise AssertionError((m, depth, j, steps))
        latency = minimum_costs(graph, marks=1)[-1]
        if not sum(profile) <= latency <= sum(feasible):
            raise AssertionError("uniform latency outside separate minima and feasible schedule bounds")
        print(m, depth, depth - 1, len(tree), profile[1:], Fraction(latency, graph.leaf_count))
    print("four leaves, two marks: budget uniform_success worst_case_success")
    for row in four_leaf_deadlines():
        print(*row)
    for m in ([2, 4] if extended else [2]):
        print("checked block counts for m =", m, "leaf sets =", check_block_counts(m))
    print("m extra_steps uniform_lower uniform_upper worst_lower worst_upper")
    for m in (16, 64, 256, 1024, 4096):
        extra = m * m
        bounds = deadline_bounds(m, extra)
        print(m, extra, *(f"{float(value):.6f}" for value in bounds))
    print("m d marks optimal_mean_steps")
    for depth in (2, 3):
        graph = ReplayGraph(hard_tree(2, depth), depth - 1)
        for marks in (2, graph.leaf_count - 1, graph.leaf_count):
            total = minimum_costs(graph, marks=marks)[-1]
            print(2, depth, marks, Fraction(total, comb(graph.leaf_count, marks)))


if __name__ == '__main__':
    main()
