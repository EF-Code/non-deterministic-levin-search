"""One finite program. Compare cutoff rules under the same strict threshold."""
from functools import lru_cache
import json
from multi_horizon import strict_phase
from ranked_search import bounded
from ranked_snapshots import phase
from ranked_snapshot_vm import PredictedVM
from vm import CHOOSE, EMIT0, EMIT1, HALT, JUMP, JZ, WRITE0, Instruction


def program():
    # Each one jumps to the next group of choices. Zeros continue locally.
    code = []

    def forks(target):
        for i in range(4):
            code.extend([Instruction(CHOOSE), Instruction(JZ, len(code) + 4),
                         Instruction(EMIT1), Instruction(JUMP, target[i]), Instruction(EMIT0)])
        code.append(Instruction(HALT))

    forks([0] * 4)
    exits = []
    for i in range(4):
        code[5*i + 3] = Instruction(JUMP, len(code))
        code.extend([Instruction(WRITE0)] * (120 * (3-i)))
        exits.extend(len(code) + 5*j + 3 for j in range(4))
        forks([0] * 4)
    for addr in exits:
        code[addr] = Instruction(JUMP, len(code))
    return tuple(code + [Instruction(WRITE0)] * 80 + [Instruction(HALT)])


def experiment(b):
    code = program()
    targets = ["0"*i + "1" + "0"*j + "1" for i in range(4) for j in range(4)]

    def trial(slots, cutoff):
        hits = []
        steps = traffic = 0
        per_target = {}
        for target in targets:
            vm = PredictedVM(code, target, slots)
            if cutoff == "union":
                result = strict_phase(vm, b, 2, slots)
            else:
                result = phase(vm, b, 2, slots, bounded(1), horizon=cutoff)
            assert vm.saved == [None] * slots
            per_target[target] = vm.steps
            steps += vm.steps
            traffic += vm.written + vm.read
            if result.found:
                assert vm.accepted() and "".join(vm.machine.output) == target
                hits.append(target)
        return dict(slots=slots, cutoff=cutoff, hits=hits, steps=steps, traffic=traffic,
                    per_target=per_target)

    # All jumps go forward. At most eight choices and nine verifier steps.
    limit = len(code) + 8 + 9
    common = [trial(2, u) for u in range(1, limit+1)]
    best = max(common, key=lambda r: (len(r["hits"]), -r["steps"]))
    union = [trial(s, "union") for s in range(3)]
    assert all(r["hits"] == targets for r in union)
    # Hindsight control. Only the previous misses start a new phase.
    options = [(frozenset(r["hits"]), r) for r in common if r["hits"]]

    @lru_cache(None)
    def plan(left):
        if not left:
            return (0, ()), 0
        choices = []
        fewest = len(targets) + 1
        for hits, row in options:
            residual = left - hits
            if residual == left:
                continue
            (cost, tail), count = plan(residual)
            choices.append((cost + sum(row["per_target"][t] for t in left),
                            (row["cutoff"],) + tail))
            fewest = min(fewest, count + 1)
        return min(choices), fewest

    (steps, seq), count = plan(frozenset(targets))
    tuned = dict(steps=steps, cutoffs=seq, minimum_phases=count)
    return dict(budget=b, max_depth_bound=limit, fixed=best, tuned=tuned,
                unbounded=trial(2, None), union=union)


if __name__ == "__main__":
    print(json.dumps(experiment(768), indent=2))
