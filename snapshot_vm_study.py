"""Run the bounded-snapshot scheduler on the existing fixed-program equality VM."""
from first_witness_study import echo_program
from snapshot_tradeoff import search_phase
from vm import CHOOSE, Machine
from vm_checkpoint_study import restore, save


class VMReplay:
    def __init__(self, program, target, slots):
        self.program = program
        self.target = target
        self.machine = Machine(program, '', target)
        self.saved = [None] * slots
        self.steps = self.written = self.read = self.peak_saved = 0

    def accepted(self):
        return self.machine.status == 'accept'

    def arity(self):
        machine = self.machine
        if machine.status != 'running':
            return 0
        if (machine.phase == 'program' and 0 <= machine.pc < len(self.program)
                and self.program[machine.pc].opcode == CHOOSE):
            return 2
        return 1

    def step(self, direction):
        if self.arity() == 2:
            self.machine.choices += str(direction)
        self.machine.step()
        self.steps += 1

    def save(self, slot):
        assert self.saved[slot] is None
        payload = save(self.machine)
        self.saved[slot] = payload
        self.written += len(payload)
        self.peak_saved = max(self.peak_saved, sum(len(p) for p in self.saved if p is not None))

    def drop(self, slot):
        self.saved[slot] = None

    def restart(self, band):
        if band == 0:
            self.machine = Machine(self.program, '', self.target)
        else:
            payload = self.saved[band - 1]
            self.machine = restore(self.program, self.target, payload)
            self.read += len(payload)


def run_case(program, target, slots, max_stage):
    sim = VMReplay(program, target, slots)
    for stage in range(max_stage + 1):
        if search_phase(sim, 1 << stage, slots):
            return ''.join(sim.machine.output), sim
    return None, sim


if __name__ == '__main__':
    width = 6
    program = echo_program(8, width)
    print('slots targets transitions written_bytes read_bytes max_saved_bytes')
    for slots in range(3):
        steps = written = read = peak = 0
        for index in range(1 << width):
            target = format(index, f'0{width}b')
            witness, sim = run_case(program, target, slots, 12)
            if witness != target:
                raise AssertionError((slots, target, witness))
            steps += sim.steps
            written += sim.written
            read += sim.read
            peak = max(peak, sim.peak_saved)
        print(slots, 1 << width, steps, written, read, peak)
