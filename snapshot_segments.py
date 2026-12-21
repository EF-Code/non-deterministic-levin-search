"""Restart-only and fixed-slot traversal for programs with unknown choices.

All counts are VM and verifier transitions. Program decoding, initialization,
control arithmetic and snapshot transfers are outside this count.
"""
from itertools import product

from snapshot_vm_study import VMReplay
from vm import Instruction, JUMP, JZ, binary, encode_program, gamma


def path_budget(arities, slots):
    """Minimum maximum (segment length times cumulative inverse mass)."""
    if slots < 0:
        raise ValueError('negative slot count')
    weights = []
    inverse = 1
    for arity in arities:
        if arity not in (1, 2):
            raise ValueError('path must have unary or binary steps')
        inverse *= arity
        weights.append(inverse)
    if not weights:
        return 0

    def fits(limit):
        used = length = 0
        for mass in weights:
            if mass > limit:
                return False
            if (length+1)*mass > limit:
                used += 1
                length = 0
            length += 1
        return used <= slots

    lo, hi = inverse-1, inverse*len(weights)
    while lo+1 < hi:
        mid = (lo+hi)//2
        if fits(mid):
            hi = mid
        else:
            lo = mid
    return hi


def phase(sim, budget, slots):
    """One phase on an opaque simulator. No observation of unvisited nodes."""
    if budget < 1 or slots < 0:
        raise ValueError('expected positive budget and nonnegative slots')

    def visit(level, entry_inverse):
        # Enumerate maximal admitted routes by incrementing the consumed
        # prefix. Its width can change on the next descent.
        prefix = width = 0
        while True:
            sim.restart(level)
            inverse = entry_inverse
            length = used = 0
            tape = prefix
            while True:
                if sim.accepted():
                    return True
                arity = sim.arity()
                if not arity:
                    break
                child_inverse = arity*inverse
                if (length+1)*child_inverse > budget:
                    if level < slots and child_inverse <= budget:
                        sim.save(level)
                        found = visit(level+1, inverse)
                        sim.drop(level)
                        if found:
                            return True
                    break
                direction = 0
                if arity == 2:
                    if used >= width:
                        tape <<= 1
                        width += 1
                    used += 1
                    direction = (tape >> (width-used)) & 1
                sim.step(direction)
                length += 1
                inverse = child_inverse
            # Strip trailing ones and flip the last zero. The suffix
            # after that decision will be discovered on the next route.
            while width and tape & 1:
                tape >>= 1
                width -= 1
            if not width:
                return False
            prefix = tape+1

    return visit(0, 1)


def programs(stage):
    """Enumerate every syntactically valid VM program fitting the stage."""
    count = 1
    while len(gamma(count+1))+4*count <= stage:
        options = [Instruction(op) for op in range(10) if op not in (JZ, JUMP)]
        options += [Instruction(op, target) for op in (JZ, JUMP)
                    for target in range(count)]
        for program in product(options, repeat=count):
            code = encode_program(program)
            if len(code) <= stage:
                yield code, program
        count += 1


def three_programs(stage):
    """A prefix language with a loop and two five-choice programs."""
    from first_witness_study import echo_program
    from vm import EMIT0, EMIT1, HALT

    if stage >= 1:
        yield '0', (Instruction(JUMP, 0),)
    if stage >= 2:
        prefix = echo_program(8, 5)[:-1]
        for code, op in (('10', EMIT0), ('11', EMIT1)):
            yield code, prefix+(Instruction(op), Instruction(HALT))


def search(target, slots, max_stage, language=programs):
    """The language must enumerate a prefix code up to the given length."""
    binary(target)
    if slots < 0 or max_stage < 0:
        raise ValueError('negative search parameter')
    steps = attempts = 0
    for stage in range(max_stage+1):
        for code, program in language(stage):
            sim = VMReplay(program, target, slots)
            found = phase(sim, 1 << (stage-len(code)), slots)
            attempts += 1
            steps += sim.steps
            if found:
                return dict(code=code, choices=sim.machine.choices,
                            witness=''.join(sim.machine.output), stage=stage,
                            steps=steps, attempts=attempts)
            del sim
    return dict(witness=None, steps=steps, attempts=attempts, stage=max_stage)


def fixed(program, target, slots, max_stage):
    sim = VMReplay(program, target, slots)
    for stage in range(max_stage+1):
        if phase(sim, 1 << stage, slots):
            return ''.join(sim.machine.output), sim
    return None, sim


if __name__ == '__main__':
    from first_witness_study import echo_program
    program = echo_program(8, 6)
    print('echo: slots, targets, transitions, bytes written, bytes read, max saved')
    for slots in range(3):
        steps = written = read = peak = 0
        for i in range(64):
            target = format(i, '06b')
            answer, sim = fixed(program, target, slots, 12)
            if answer != target:
                raise AssertionError('wrong or missing witness')
            steps += sim.steps
            written += sim.written
            read += sim.read
            peak = max(peak, sim.peak_saved)
        print(slots, 64, steps, written, read, peak)
    print('all programs: target, slots, first successful stage, attempts, transitions')
    for target in ('00', '01', '10', '11'):
        for slots in range(3):
            result = search(target, slots, 20)
            if result['witness'] != target:
                raise AssertionError('wrong or missing witness')
            print(target, slots, result['stage'], result['attempts'], result['steps'])
    print('three programs: slots, targets, transitions')
    for slots in range(3):
        steps = 0
        for i in range(64):
            target = format(i, '06b')
            result = search(target, slots, 14, three_programs)
            if (result['witness'] != target or result['code'] != '1'+target[-1]
                    or result['choices'] != target[:-1]):
                raise AssertionError('wrong program, choices or witness')
            steps += result['steps']
        print(slots, 64, steps)
