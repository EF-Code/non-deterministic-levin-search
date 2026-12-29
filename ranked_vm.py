"""Unknown program, unknown stopping position, paid predictions and a safety net."""
import csv
import sys

from first_witness_study import echo_program
from guided_segments import phase as segment_phase, uniform
from ranked_search import Attempt, Cost, adaptive, bounded, search
from snapshot_vm_study import VMReplay
from vm import CHOOSE, EMIT0, EMIT1, HALT, JUMP, JZ, WRITE0, Instruction, Machine


def menu(case, width):
    # Each fork emits the chosen bit. A one jumps to the shared suffix.
    common = []
    if case == "two":
        common = list(echo_program(3, width)[:-1])
    else:
        extra = {"short": 0, "slow": 256, "loop": 1}[case]
        suffix = 5 * width + extra
        for _ in range(width):
            start = len(common)
            common.extend((Instruction(CHOOSE), Instruction(JZ, start + 4),
                           Instruction(EMIT1), Instruction(JUMP, suffix),
                           Instruction(EMIT0)))
        if case == "loop":
            common.append(Instruction(JUMP, len(common)))
        else:
            common.extend([Instruction(WRITE0)] * extra)
    return {"0": (Instruction(JUMP, 0),),
            "10": tuple(common + [Instruction(EMIT0), Instruction(HALT)]),
            "11": tuple(common + [Instruction(EMIT1), Instruction(HALT)])}


def ranked(program, target):
    def probes():
        # No later deviation can be reached within this phase beyond the
        # forks encountered by rank one, which gets the full threshold.
        seen = 0

        def attempt(rank, limit):
            nonlocal seen
            vm = Machine(program, "", target)
            predictions = 0
            while vm.status == "running" and limit:
                if (vm.phase == "program" and 0 <= vm.pc < len(program)
                        and program[vm.pc].opcode == CHOOSE):
                    predictions += 1  # one tick to read the fixed zero prediction
                    limit -= 1
                    if not limit:
                        break
                    vm.choices += "1" if predictions == rank - 1 else "0"
                vm.step()
                limit -= 1
            if rank == 1:
                seen = predictions
            cost = Cost(vm.program_steps, predictions, vm.verifier_steps)
            return Attempt(cost, "".join(vm.output) if vm.status == "accept" else None)

        yield lambda limit: attempt(1, limit)
        for rank in range(2, seen + 2):
            yield lambda limit, r=rank: attempt(r, limit)

    return probes


class CountedReplay(VMReplay):
    def __init__(self, program, target):
        super().__init__(program, target, 0)
        self.checks = 0

    def step(self, direction):
        self.checks += self.machine.phase == "verifier"
        super().step(direction)


def solve(case, target, policy, width=8):
    programs = menu(case, width)

    def language(stage):
        for code, program in programs.items():
            if len(code) <= stage:
                yield code, (lambda: iter(())) if policy == "uniform" else ranked(program, target)

    def fallback(code, budget):
        sim = CountedReplay(programs[code], target)
        hit = segment_phase(sim, budget, 0, uniform)
        return Attempt(Cost(sim.steps - sim.checks, 0, sim.checks),
                       "".join(sim.machine.output) if hit else None)

    rule = {"uniform": bounded(1), "R1": bounded(1),
            "R2": bounded(2), "adaptive": adaptive,
            "R2_trim1": bounded(2), "adaptive_trim1": adaptive}[policy]
    result = search(language, rule, 20, fallback, ignore=int(policy.endswith('_trim1')))
    if result.witness != target or result.code != "1" + target[-1]:
        raise ValueError(f"no verified hit for {case} {target} {policy}")
    return dict(case=case, target=target, policy=policy, stage=result.stage,
                code=result.code, source="ranked" if result.rank else "uniform",
                rank=result.rank, run=result.cost.run, predict=result.cost.predict,
                verify=result.cost.verify, total=result.cost.total, witness=result.witness)


def observations():
    for case in ("short", "slow", "loop", "two"):
        for first in ((1, 2, 3, 4) if case == "two" else (1, 3, 6, 8)):
            for bit in "01":
                mask = "0" * (first - 1) + "1"
                if case == "two":
                    mask = mask.ljust(8, "0")
                    other = (first + 3) % 8
                    mask = mask[:other] + "1" + mask[other + 1:]
                for policy in ("uniform", "R1", "R2", "adaptive",
                               "R2_trim1", "adaptive_trim1"):
                    yield solve(case, mask + bit, policy)


if __name__ == "__main__":
    fields = ("case", "target", "policy", "stage", "code", "source", "rank",
              "run", "predict", "verify", "total", "witness")
    writer = csv.DictWriter(sys.stdout, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(observations())
