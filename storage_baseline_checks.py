"""Finite counting checks for a conventional doubling-DFS baseline.

This is an abstract tree checker, not a VM scheduler or a memory benchmark.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path


@lru_cache(None)
def shapes(size):
    if size == 1:
        return ((),)
    result = [(child,) for child in shapes(size - 1)]
    for left_size in range(1, size - 1):
        result.extend((left, right) for left in shapes(left_size)
                      for right in shapes(size - 1 - left_size))
    return tuple(result)


def annotate(shape):
    nodes = {}

    def visit(children, address, inverse_mass, slender):
        nodes[address] = dict(depth=len(address), slender=slender,
                              levin=1 + len(address) * inverse_mass,
                              children=tuple(address + (i,) for i in range(len(children))))
        for i, child in enumerate(children):
            child_inverse = inverse_mass * len(children)
            visit(child, address + (i,), child_inverse, slender + child_inverse)
    visit(shape, (), 1, 1)
    return nodes


def doubling(nodes, goal, ordering):
    visits = attempts = peak = 0
    threshold = 1
    while True:
        def dfs(address):
            nonlocal visits, attempts, peak
            node = nodes[address]
            if node[ordering] > threshold:
                return False
            visits += 1
            peak = max(peak, node['depth'] + 1)
            if address == goal:
                return True
            for child in node['children']:
                attempts += 1
                if dfs(child):
                    return True
            return False
        if dfs(()):
            return visits, attempts, peak, threshold
        threshold *= 2


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    cases = 0
    counts = {}
    for size in range(1, 10):
        counts[size] = len(shapes(size))
        for shape in shapes(size):
            nodes = annotate(shape)
            for goal, node in nodes.items():
                for ordering in ('levin', 'slender'):
                    visits, attempts, peak, threshold = doubling(nodes, goal, ordering)
                    cost = node[ordering]
                    require(visits < 4 * cost, 'Visit bound failed')
                    require(attempts <= 2 * visits and attempts < 8 * cost, 'Attempt bound failed')
                    depth_bound = max(v['depth'] for v in nodes.values() if v[ordering] <= threshold)
                    require(peak <= depth_bound + 1, 'Admitted path bound failed')
                    cases += 1

    # Finite truncation of the chain just beyond the largest admitted depth.
    counterexamples = []
    for h in range(1, 8):
        threshold = 2 ** (h + 1)
        chain = ()
        for _ in range(2 ** h):
            chain = (chain,)
        binary = ()
        for _ in range(h - 1):
            binary = (binary, binary)
        nodes = annotate((chain, binary))
        goal = (1,) + (0,) * (h - 1)
        visits, attempts, peak, actual_threshold = doubling(nodes, goal, 'slender')
        require(nodes[goal]['slender'] == threshold - 1, 'Goal cost identity')
        require(actual_threshold == threshold, 'First successful threshold')
        require(peak == 2 ** h, 'Deep chain path counterexample')
        counterexamples.append(dict(goal_depth=h, threshold=threshold, admitted_peak_path_nodes=peak,
                                    visits=visits, child_attempts=attempts))

    replay = []
    for depth in (1, 2, 8, 32, 128):
        measured = 0
        for target in range(depth + 1):
            position = 0  # reset the chain state for each admitted visit
            while position < target:
                position += 1
                measured += 1
        require(measured == depth * (depth + 1) // 2, 'Replay edge identity')
        replay.append(dict(goal_depth=depth, successful_phase_replay_edges=measured,
                           successful_phase_retained_edges=depth))
    source = Path(__file__)
    record = dict(scope='abstract counting only; no VM or byte-memory measurements',
                  source_sha256={source.name: hashlib.sha256(source.read_bytes()).hexdigest()},
                  shapes_by_size=counts, goal_ordering_cases=cases, mismatches=0,
                  shallow_goal_controls=counterexamples, replay_controls=replay)
    destination = source.resolve().parent / 'audit/storage-baseline-checks.json'
    destination.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(shapes=sum(counts.values()), cases=cases, mismatches=0)))


if __name__ == '__main__':
    main()
