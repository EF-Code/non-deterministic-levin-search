"""Compare ranked NLUS phases on the three-program VM from the ranked note."""
import csv
from itertools import combinations
import sys

from guided_segments import phase as uniform_phase, uniform
from ranked_search import adaptive
from ranked_snapshots import phase, stage_threshold
from ranked_vm import CountedReplay, menu
from snapshot_segments import programs
from snapshot_vm_study import VMReplay
from vm import binary


class PredictedVM(VMReplay):
    """Insert a paid unary predictor step before each CHOOSE.

    A pending zero prediction is part of the configuration. One additional
    byte per serialized image records whether that step has already run.
    """
    def __init__(self, program, target, slots):
        super().__init__(program, target, slots)
        self.predictions = self.checks = 0
        self.ready = False
        self.pending = bytearray(slots)

    def arity(self):
        size = super().arity()
        if size == 2 and not self.ready:
            return 1
        return size

    def step(self, direction):
        if not self.ready and super().arity() == 2:
            if direction != 0:
                raise ValueError("the prediction step has only one continuation")
            self.ready = True
            self.predictions += 1
            self.steps += 1
            return
        self.checks += self.machine.phase == "verifier"
        super().step(direction)
        self.ready = False

    def save(self, slot):
        super().save(slot)
        self.pending[slot] = self.ready
        self.written += 1

    def restart(self, band):
        super().restart(band)
        self.ready = bool(band and self.pending[band - 1])
        self.read += int(band > 0)


def search(target, errors, slots, max_stage, language=programs, *,
           allowance=adaptive, ignore=1, matched=False, lend=True):
    """Search a prefix language through max_stage. None means inconclusive.

    By default use the exponent-adjusted threshold from the theorem.
    matched=True holds phase admissions fixed when varying slot counts.
    """
    binary(target)
    if min(max_stage, errors, slots, ignore) < 0:
        raise ValueError("negative parameter")
    steps = predictions = checks = replay = read = written = fallback = 0
    for stage in range(max_stage + 1):
        for code, program in language(stage):
            exponent = stage - len(code)
            raw = 1 << exponent
            budget = raw if matched else stage_threshold(exponent, errors, slots)
            sim = PredictedVM(program, target, slots)
            outcome = phase(sim, budget, errors, slots, allowance, ignore=ignore, lend=lend)
            steps += sim.steps
            replay += sim.steps - outcome.logical
            predictions += sim.predictions
            checks += sim.checks
            written += sim.written
            read += sim.read
            source = "ranked"
            if not outcome.found:
                source = "uniform"
                del sim
                sim = CountedReplay(program, target)
                hit = uniform_phase(sim, raw, 0, uniform)
                fallback += sim.steps
                steps += sim.steps
                checks += sim.checks
                if not hit:
                    del sim
                    continue
            return dict(code=code, stage=stage, source=source, steps=steps,
                        predict=predictions, verify=checks, replay=replay,
                        fallback=fallback, written=written, read=read,
                        witness="".join(sim.machine.output))
    return None


def targets():
    for case in ("short", "slow", "loop"):
        for pos in (1, 3, 6, 8):
            for suffix in "01":
                yield case, "0" * (pos - 1) + "1" + suffix
    for i, j in combinations(range(8), 2):
        for suffix in "01":
            mask = "".join("1" if k in (i, j) else "0" for k in range(8))
            yield ("two" if j - i == 4 else "other_pairs"), mask + suffix
    for mask in ("11100000", "11111111"):
        for suffix in "01":
            yield "outside", mask + suffix


def observations():
    for case, target in targets():
        table = menu(case if case in ("short", "slow", "loop") else "two", 8)

        def language(s):
            for code, program in table.items():
                if len(code) <= s:
                    yield code, program

        baseline = None
        for slots, matched, lend in ((0, True, True), (1, True, True), (2, True, True),
                                     (0, False, True), (1, False, True), (1, True, False)):
            result = search(target, 2, slots, 20, language, matched=matched, lend=lend)
            if result is None or result["witness"] != target or result["code"] != "1" + target[-1]:
                raise ValueError("missing or incorrect verified result")
            if matched:
                identity = (result["stage"], result["source"], result["fallback"],
                            result["steps"] - result["replay"])
                if slots == 0:
                    baseline = identity
                if identity != baseline or (slots == 2 and result["replay"]):
                    raise ValueError("snapshot budget changed the logical search")
            yield dict(case=case, target=target, slots=slots,
                       schedule=("reserved" if not lend else "matched" if matched else "adjusted"),
                       **result)


if __name__ == "__main__":
    fields = ("case", "target", "slots", "schedule", "code", "stage", "source",
              "steps", "predict", "verify", "replay", "fallback", "written", "read",
              "witness")
    writer = csv.DictWriter(sys.stdout, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(observations())
