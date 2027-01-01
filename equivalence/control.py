"""Additional controls to separate replacing an implementation from pooling its quota."""
import csv
from random import Random
import sys
from .bench import SEED, allocate, menu, search, tasks, truth


def controls(cap):
    rng = Random(SEED+1)
    for kind, i, data in tasks():
        solutions = truth(kind, data)
        for profile in ('skew', 'balanced', 'unique'):
            programs = menu(profile)
            representatives = {p.mask:p for p,_ in allocate(programs,'pool')[0]}
            repeated = tuple(representatives[p.mask] for p in programs)
            for r in range(3):
                policies = ['logical', 'canonical', 'pool', 'equal']
                rng.shuffle(policies)
                for policy in policies:
                    # Repeated canonical streams keep all original quotas. Validation
                    # for that control is prepaid outside the timer, favoring it.
                    if policy == 'canonical':
                        stats = search(kind, data, repeated, "logical", cap)
                    else:
                        stats = search(kind, data, programs, policy, cap)
                    assert stats['witness'] is None or stats['witness'] in solutions
                    yield dict(task=kind, case=i, profile=profile, policy=policy,
                               repeat=r, solutions=len(solutions), cap=cap, **stats)


if __name__ == '__main__':
    with open(sys.argv[1], 'w', newline='') as out:
        writer = None
        for cap in (8192,32768):
            for row in controls(cap):
                if writer is None:
                    writer = csv.DictWriter(out, fieldnames=list(row), lineterminator='\n')
                    writer.writeheader()
                writer.writerow(row)
