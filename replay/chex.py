"""Counterfactual equal-slot replay on pinned CHEX execution traces.

Only scalar measurements and tree nesting are extracted. No notebook,
unpickler, or external code is executed. See replay/README.md.
"""
import argparse
from functools import cache
from hashlib import sha256
from pathlib import Path
import pickletools

from .planner import plan
from .curve import curve, fast_plan
from audit.verify_replay import audit_plan

REV = 'daae18a33f97bd7fc3e1d7cbf93a4d3328f35a21'
HASHES = {
    'epruning': '43068e12946a60ea6bcb83934fd42861b75e5b38b3205c356ddf7dc71be7b8e9',
    'financial_news': '9e90001e13b7381466b8996aa24ae63da1db40eb563f5243154336af600dd2e0',
    'kaggle': 'ad100505a97ba35c42457ef14a04c3608cb33c3bd5dc438b12df119e98eb70fe',
    'nasa': 'd0e1ce35eb69637cd1e1b8cf9d88ef75e65ef4a4ccd91aad9a9f7b3318da8a4a',
    'natgas': '6a3417d03be4fbeb5120683f2f2030a5dbd291fd9d16a2c85e4a1b806722c426',
    'timeseries': 'f87e6979c8d1b41e0be9fbe920d60e991bc653d4e55ed0d0095feb7dd4804b25',
}


def measurements(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != HASHES[path.stem]:
        raise ValueError('unexpected CHEX trace revision')
    # In these six files each Tree has NEWOBJ, nested children, two
    # scalar fields (seconds and bytes), then BUILD. The root has zeroes.
    children, cost, sizes, stack = [], [], [], []
    waiting = False
    for op, x, _ in pickletools.genops(raw):
        if op.name == 'NEWOBJ':
            if stack:
                children[stack[-1]].append(len(children))
            stack.append(len(children))
            children.append([])
            cost.append(0)
            sizes.append(0)
        elif op.name == 'BINFLOAT':
            if waiting or cost[stack[-1]]:
                raise ValueError('ambiguous measurement')
            cost[stack[-1]] = round(x*1_000_000_000)
            waiting = True
        elif op.name in ('LONG1', 'BININT', 'BININT1') and waiting:
            sizes[stack[-1]] = x
            waiting = False
        elif op.name == 'BUILD':
            stack.pop()
    if stack or waiting or cost[0] or sizes[0] or min(cost[1:]+sizes[1:]) <= 0:
        raise ValueError('incomplete trace')
    return children, cost, sizes


def persistent(nodes, cost, slots):
    """Exact baseline: selected copies stay until all their leaves finish."""
    depth = [0]*len(nodes)
    for v, cs in enumerate(nodes):
        for c in cs:
            depth[c] = depth[v]+cost[c]

    @cache
    def best(v, free, ancestor):
        step = depth[v]-depth[ancestor]
        if not nodes[v]:
            return step
        omit = sum(best(c, free, ancestor) for c in nodes[v])
        if not free:
            return omit
        retain = step+sum(best(c, free-1, v) for c in nodes[v])
        return min(omit, retain)
    return sum(best(c, slots, 0) for c in nodes[0])


def compare(path):
    nodes, cost, sizes = measurements(path)
    useful = [sizes[v] for v, cs in enumerate(nodes) if cs and v]
    values = []
    for slots, expected in enumerate(curve(nodes, cost)):
        work, forest = plan(nodes, cost, slots)
        quick, schedule = fast_plan(nodes, cost, slots)
        if quick != work or work != expected or audit_plan(nodes, cost, slots, schedule) != work:
            raise AssertionError('solver mismatch')
        if slots > 2:
            continue
        limit = persistent(nodes, cost, slots)
        if work != audit_plan(nodes, cost, slots, forest) or work > limit:
            raise AssertionError('bad plan or comparison')
        values.extend((limit, work))
    return (path.stem, len(nodes)-1, nodes.count([]), min(useful), max(useful), *values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path, help='CHEX data directory')
    folder = parser.parse_args().inputs
    print('trace,cells,leaves,min_bytes,max_bytes,persistent0_ns,opt0_ns,'
          'persistent1_ns,opt1_ns,persistent2_ns,opt2_ns')
    for key in HASHES:
        print(*compare(folder/(key+'.bin')), sep=',')
