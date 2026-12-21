"""Read a topologically numbered execution tree and emit optimal replay commands."""
import argparse
import json
from pathlib import Path
from .curve import curve, fast_plan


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
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    nodes, costs = data['children'], data['cost']
    if args.slots is None:
        print(json.dumps({'minimum_work_by_slot': curve(nodes, costs)}))
    else:
        work, forest = fast_plan(nodes, costs, args.slots)
        print(json.dumps({'minimum_work': work, 'slots': args.slots}))
        if not forest:
            print(json.dumps(['test', 0]))
        for op in commands(forest):
            print(json.dumps(op))


if __name__ == '__main__':
    main()
