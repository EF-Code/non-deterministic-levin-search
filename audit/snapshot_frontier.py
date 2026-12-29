"""Finite extremal diagrams for the ranked snapshot note.

Run python -m audit.snapshot_frontier. Each optimal diagram is also
realized as an explicit tree and checked by the online phase.
"""
import csv
from functools import lru_cache
import sys

from audit.ranked_profiles import price
from ranked_search import adaptive, bounded
from ranked_snapshots import phase
from snapshot_tradeoff import Simulator


def rule(policy):
    return adaptive if policy == "adaptive" else bounded(int(policy))


@lru_cache(maxsize=None)
def profiles(b, policy, d):
    """Tallest total for exactly m positive runs, with a realizing vector."""
    maximum = {0: (0, ())}
    for M in range(b // (d + 1) + 1):
        widths = [b // price(h, M, policy) for h in range(1, M + 1)]
        widths += [min(d, b // h) for h in range(M + 1, b + 1)]
        height = b
        rows, total = [], 0
        for m in range(1, widths[0] + 1):
            while widths[height - 1] < m:
                height -= 1
            rows.append(height)
            total += height
            if m not in maximum or total > maximum[m][0]:
                maximum[m] = (total, tuple(rows))
    return maximum


def extremal(b, errors, policy, d):
    """Return the root and positive-level lengths of a maximizing tree."""
    maxima = profiles(b, policy, d)

    @lru_cache(maxsize=None)
    def choose(levels, capacity):
        if not levels or not capacity:
            return 0, ()
        best = 0, ()
        for m in range(1, min(capacity, b) + 1):
            work, lengths = maxima[m]
            tail, plan = choose(levels - 1, min(b, work - m))
            if work + tail > best[0]:
                best = work + tail, (lengths,) + plan
        return best

    work, rows = choose(errors, b)
    return b + work, ((b,),) + rows


def materialize(rows):
    """Attach deviations to the first available predicted steps, level by level."""
    nodes = [[]]
    positions = [0]
    for level, lengths in enumerate(rows):
        assert len(lengths) <= len(positions)
        following = []
        for v, length in zip(positions, lengths):
            for i in range(length):
                if level == 0 or i:
                    following.append(v)
                nodes[v].append(len(nodes))
                v = len(nodes)
                nodes.append([])
        positions = following
    return nodes


def family(m, levels):
    """Nested stems and sequential forks used in the slot lower bound."""
    nodes = [[]]

    def child(v):
        t = len(nodes)
        nodes[v].append(t)
        nodes.append([])
        return t

    def build(v, a):
        for _ in range(m ** a):
            v = child(v)
        for _ in range(m):
            same, side = child(v), child(v)
            if a > 1:
                build(side, a - 1)
            v = same

    build(0, levels)
    return nodes


def observations():
    for b in (1, 2, 3, 4, 5, 8, 9, 12, 16, 24, 32, 64, 128):
        for policy in ("1", "2", "4", "adaptive"):
            for d in range(3):
                for errors in range(1, 5):
                    work, rows = extremal(b, errors, policy, d)
                    tree = materialize(rows)
                    sim = Simulator(tree, errors)
                    result = phase(sim, b, errors, errors, rule(policy), ignore=d)
                    assert work == len(tree) - 1 == sim.steps == result.logical
                    yield dict(budget=b, policy=policy, ignored=d, errors=errors,
                               runs=" ".join(str(len(r)) for r in rows),
                               layer_work=" ".join(str(sum(r)) for r in rows),
                               maximum=work, realized=sim.steps)


if __name__ == "__main__":
    fields = ("budget", "policy", "ignored", "errors", "runs", "layer_work",
              "maximum", "realized")
    writer = csv.DictWriter(sys.stdout, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(observations())
