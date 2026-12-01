"""Fixed-program first-witness controls on the repository's equality VM."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
from time import perf_counter_ns

from vm import CHOOSE, EMIT0, EMIT1, HALT, JUMP, JZ, LEFT, WRITE0, Instruction, Machine
from vm_checkpoint_study import restore, save


def echo_program(delay, width):
    ops = [Instruction(LEFT)] + [Instruction(WRITE0)] * delay
    for _ in range(width):
        start = len(ops)
        ops.extend((Instruction(CHOOSE), Instruction(JZ, start + 4),
                    Instruction(EMIT1), Instruction(JUMP, start + 5), Instruction(EMIT0)))
    return tuple(ops + [Instruction(HALT)])


@dataclass
class Counts:
    transitions: int = 0
    leaves: int = 0
    written_bytes: int = 0
    read_bytes: int = 0
    peak_saved_bytes: int = 0


def search(program, target, width, method):
    counts = Counts()

    def run(machine, stop_at_choice=False):
        while machine.status == 'running':
            if (stop_at_choice and machine.phase == 'program'
                    and machine.program[machine.pc].opcode == CHOOSE
                    and machine.choice_cursor == len(machine.choices)):
                return
            machine.step()
            counts.transitions += 1

    def inspect(machine):
        counts.leaves += 1
        if machine.status == 'accept':
            return ''.join(machine.output)
        return None

    def checkpoint(machine, ancestor_bytes):
        image = save(machine)
        counts.written_bytes += len(image)
        counts.peak_saved_bytes = max(counts.peak_saved_bytes, ancestor_bytes + len(image))
        return image

    def load(image):
        counts.read_bytes += len(image)
        return restore(program, target, image)

    def dfs(machine, ancestor_bytes):
        run(machine, stop_at_choice=True)
        if machine.status != 'running':
            return inspect(machine)
        image = checkpoint(machine, ancestor_bytes)
        machine.choices += '0'
        witness = dfs(machine, ancestor_bytes + len(image))
        if witness is not None:
            return witness
        machine = load(image)
        del image
        machine.choices += '1'
        return dfs(machine, ancestor_bytes)

    if method == 'dfs':
        witness = dfs(Machine(program, '', target), 0)
    else:
        witness = None
        image = None
        if method == 'prefix':
            machine = Machine(program, '', target)
            run(machine, stop_at_choice=True)
            image = checkpoint(machine, 0)
        elif method != 'root':
            raise ValueError(method)
        for index in range(2 ** width):
            bits = format(index, f'0{width}b')
            if image is None:
                machine = Machine(program, bits, target)
            elif index == 0:
                machine.choices = bits
            else:
                machine = load(image)
                machine.choices = bits
            run(machine)
            witness = inspect(machine)
            if witness is not None:
                break
    return witness, counts


def predictions(delay, width, target):
    # Independent layer count. The rank determines the terminal paths examined.
    rank = int(target, 2) + 1 if len(target) == width else 2 ** width
    tapes = [format(i, f'0{width}b') for i in range(rank)]
    verification = 0
    prefixes = set()
    for tape in tapes:
        verification += 2  # HALT and length comparison
        if len(target) == width:
            for actual, wanted in zip(tape, target):
                verification += 1
                if actual != wanted:
                    break
        prefixes.update(tape[:end] for end in range(1, width + 1))
    prefix_steps = sum(3 * width + tape.count('1') for tape in tapes) + verification
    return rank, dict(root=(delay + 1) * rank + prefix_steps,
                      prefix=delay + 1 + prefix_steps,
                      dfs=delay + 1 + sum(3 + int(p[-1]) for p in prefixes) + verification)


def main():
    width = 4
    methods = ('root', 'prefix', 'dfs')
    cases = []
    for delay in (8, 2048):
        program = echo_program(delay, width)
        for target in [format(i, '04b') for i in range(16)] + ['00000']:
            rank, predicted = predictions(delay, width, target)
            results = {}
            for cycle in range(10):
                for j in range(3):
                    method = methods[(j + cycle) % 3]
                    begin = perf_counter_ns()
                    witness, counts = search(program, target, width, method)
                    elapsed = perf_counter_ns() - begin
                    expected = target if len(target) == width else None
                    if (witness, counts.transitions, counts.leaves) != (expected, predicted[method], rank):
                        raise AssertionError((target, method, witness, counts))
                    if cycle == 0:
                        results[method] = dict(**asdict(counts), witness=witness, elapsed_ns=[])
                    else:
                        results[method]['elapsed_ns'].append(elapsed)
            for result in results.values():
                result['median_ns'] = median(result['elapsed_ns'])
            cases.append(dict(delay=delay, target=target, results=results))
    root = Path(__file__).resolve().parent
    sources = ['vm.py', 'vm_checkpoint_study.py', 'first_witness_study.py']
    record = dict(width=width, python=platform.python_version(), platform=platform.platform(),
                  source_sha256={s: sha256((root / s).read_bytes()).hexdigest() for s in sources},
                  cases=cases)
    (root / 'checkpoint_results/first_witness.json').write_text(json.dumps(record, indent=2) + '\n')
    for case in cases:
        if case['target'] in ('0000', '1111', '00000'):
            print(case['delay'], case['target'],
                  [(k, v['transitions'], v['median_ns'], v['peak_saved_bytes'])
                   for k, v in case['results'].items()])


if __name__ == '__main__':
    main()
