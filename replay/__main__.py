"""Read a topologically numbered execution tree and emit optimal replay commands."""
import argparse
import json
from pathlib import Path
from .curve import curve, fast_plan
from .paid import paid_curve, paid_plan
from .ordered import ordered_plan


def commands(forest):
    """Iterative interpreter. Restore keeps a saved slot until explicit release."""
    for root in forest:
        yield ('reset',)
        pending = [('visit', root, 0)]
        while pending:
            task = pending.pop()
            if task[0] != 'visit':
                yield task
                continue
            _, (vertex, branches), depth = task
            yield 'step', vertex
            if not branches:
                yield 'test', vertex
                continue
            pending.append(('visit', branches[-1], depth))
            if len(branches) > 1:
                yield 'save', depth
                pending.append(('drop', depth))
                for branch in reversed(branches[:-1]):
                    pending.append(('restore', depth))
                    pending.append(('visit', branch, depth+1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--slots', type=int, help='emit commands for this budget')
    parser.add_argument('--depth-first', action='store_true',
                        help='return a bounded-cost preorder (requires --slots)')
    args = parser.parse_args()
    if args.depth_first and args.slots is None:
        parser.error('--depth-first requires --slots')
    data = json.loads(args.input.read_text())
    nodes, costs = data['children'], data['cost']
    priced = 'save' in data or 'restore' in data
    zero = [0]*len(nodes)
    inputs = (nodes, costs, data.get('save', zero), data.get('restore', zero))
    if args.slots is None:
        values = paid_curve(*inputs) if priced else curve(nodes, costs)
        print(json.dumps({'minimum_work_by_slot': values}))
    else:
        if args.depth_first:
            best, work, bound, forest = ordered_plan(*inputs, args.slots)
            print(json.dumps({'unrestricted_minimum': best, 'ordered_work': work,
                              'extra_cost_bound': bound, 'slots': args.slots}))
        else:
            work, forest = (paid_plan(*inputs, args.slots) if priced
                            else fast_plan(nodes, costs, args.slots))
            print(json.dumps({'minimum_work': work, 'slots': args.slots}))
        if not forest:
            print(json.dumps(['test', 0]))
        for op in commands(forest):
            print(json.dumps(op))


if __name__ == '__main__':
    main()
