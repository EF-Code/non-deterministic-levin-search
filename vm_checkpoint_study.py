"""Reconstruct a bounded equality-VM workload with the static checkpoint oracle."""
from dataclasses import replace
import hashlib
import json
import platform
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from checkpoint_model import Problem, evaluate, optimum, subsets
from vm import (CHOOSE, EMIT0, EMIT1, HALT, JUMP, JZ, LEFT, WRITE0,
                EqualityVerifier, Instruction, Machine, encode_program)


def packed(value):
    return json.dumps(value, separators=(',', ':')).encode('ascii')


def save(machine):
    if machine.verifier_factory is not EqualityVerifier:
        raise ValueError('Snapshot format requires EqualityVerifier')
    cursor = None if machine.verifier is None else machine.verifier.cursor
    return packed([machine.snapshot(), machine.choices, cursor])


def restore(program, x, payload):
    # Trusted in-process study images, scoped to this immutable program and input.
    state, choices, cursor = json.loads(payload)
    machine = Machine(program, choices, x)
    (machine.pc, machine.head, machine.choice_cursor, ones, output, machine.phase,
     machine.status, machine.program_steps, machine.verifier_steps) = state
    machine.tape = dict.fromkeys(ones, 1)
    machine.output = list(output)
    if cursor is not None:
        machine.verifier = EqualityVerifier(x, output)
        machine.verifier.cursor = cursor
    return machine


PARENTS = (-1, 0, 1, 1, 2, 3)
CANDIDATES = (1, 2, 3)


def workload(delay):
    # Leave the head at -1. Echo the choice and verify against the input '1'.
    prefix = [Instruction(LEFT)] + [Instruction(WRITE0)] * delay
    start = len(prefix)
    program = tuple(prefix + [
        Instruction(CHOOSE), Instruction(JZ, start + 4), Instruction(EMIT1),
        Instruction(JUMP, start + 5), Instruction(EMIT0), Instruction(HALT)])
    # Nodes 2 and 3 suspend after the verifier's length check.
    edges = ((0, ''), (start, ''), (5, '0'), (6, '1'), (1, ''), (1, ''))
    return program, edges


def advance(machine, edge):
    steps, choices = edge
    machine.choices += choices
    for _ in range(steps):
        machine.step()
    return steps


def direct_images(program, edges):
    images = []
    for target in range(len(PARENTS)):
        machine = Machine(program, '', '1')
        for node in route(0, target):
            advance(machine, edges[node])
        images.append(save(machine))
    return images


def route(source, target):
    path = []
    while target != source:
        if target == 0:
            raise ValueError('Restore source must be an ancestor')
        path.append(target)
        target = PARENTS[target]
    return reversed(path)


def execute(program, edges, requests, root, plan):
    store = {0: root}
    counts = dict(read_bytes=0, written_bytes=0, transitions=0)
    outputs = []

    def reconstruct(source, target):
        image = store[source]
        counts['read_bytes'] += len(image)
        machine = restore(program, '1', image)
        for node in route(source, target):
            counts['transitions'] += advance(machine, edges[node])
        return machine

    for node in plan['checkpoints']:
        image = save(reconstruct(0, node))
        counts['written_bytes'] += len(image)
        store[node] = image
    for node, frequency in enumerate(requests):
        for _ in range(frequency):
            machine = reconstruct(plan['routes'][node], node)
            outputs.append((machine.status, ''.join(machine.output)))
    return counts, outputs


def run_case(delay, frequency):
    program, edges = workload(delay)
    images = direct_images(program, edges)
    sizes = tuple(8 * len(image) for image in images)
    requests = (0, 0, 0, 0, frequency, frequency)
    # Explicit data layout for the encoded ledger. Python runtime allocations
    # and planner tables are outside this layout.
    descriptor = packed([encode_program(program), '1', PARENTS, edges, requests, CANDIDATES])
    width = (len(images) - 1).bit_length()
    fixed = dict(descriptor=8 * len(descriptor), root=sizes[0],
                 packed_route_table=width * len(images))
    profile = Problem(PARENTS, tuple(e[0] for e in edges), sizes, requests,
                      (0,) * len(images), CANDIDATES, sum(fixed.values()))
    # Validate each saved state against independent uninterrupted executions
    # through every descendant, including suspended verifier and terminal states.
    checks = 0
    for node, image in enumerate(images):
        current = node
        while True:
            machine = restore(program, '1', images[current])
            for edge_id in route(current, node):
                advance(machine, edges[edge_id])
            if save(machine) != image:
                raise AssertionError((current, node))
            checks += 1
            if current == 0:
                break
            current = PARENTS[current]

    plans = [evaluate(profile, nodes) for nodes in subsets(profile.candidates)]
    timings = [[] for _ in plans]
    records = []
    expected = [('reject', '0')] * frequency + [('accept', '1')] * frequency
    for round_index in range(10):
        for j in range(len(plans)):
            i = (j + round_index) % len(plans)
            plan = plans[i]
            begin = perf_counter_ns()
            actual, outputs = execute(program, edges, requests, images[0], plan)
            elapsed = perf_counter_ns() - begin
            if round_index:
                timings[i].append(elapsed)
            bits = 8 * (actual['read_bytes'] + actual['written_bytes'])
            if (outputs != expected or bits != plan['copied_bits']
                    or actual['transitions'] != plan['replay_work']):
                raise AssertionError((delay, frequency, plan['checkpoints'], actual))
            if round_index == 0:
                records.append(dict(checkpoints=plan['checkpoints'], work=plan['total_work'],
                                    reserved_bits=plan['reserved_bits'], **actual))
    for i, record in enumerate(records):
        record.update(elapsed_ns=timings[i], median_ns=median(timings[i]))

    thresholds = sorted({p['reserved_bits'] for p in plans})
    start = perf_counter_ns()
    winners = [optimum(profile, threshold)['checkpoints'] for threshold in thresholds]
    planning_ns = perf_counter_ns() - start
    # Report sensitivity to the chosen price of one VM transition.
    sensitivity = {}
    for price in (1, 8, 64):
        priced = replace(profile, edge_work=tuple(price * e[0] for e in edges))
        sensitivity[price] = optimum(priced, thresholds[-1])['checkpoints']
    return dict(delay=delay, requests_per_leaf=frequency, state_bytes=[len(b) for b in images],
                fixed_bits=fixed, active_encoded_bits=profile.active_bits, restore_checks=checks,
                plans=records, budget_optima=list(zip(thresholds, winners)),
                planning_all_thresholds_ns=planning_ns, winners_by_transition_price=sensitivity)


def main():
    cases = [run_case(delay, freq) for delay in (8, 2048) for freq in (1, 8)]
    root = Path(__file__).resolve().parent
    sources = ('vm.py', 'checkpoint_model.py', 'vm_checkpoint_study.py')
    record = dict(python=platform.python_version(), platform=platform.platform(),
                  source_sha256={name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                                 for name in sources}, cases=cases)
    path = root / 'checkpoint_results/vm_profiles.json'
    path.write_text(json.dumps(record, indent=2) + '\n')
    for case in cases:
        selected = case['budget_optima'][-1][1]
        best = next(p for p in case['plans'] if p['checkpoints'] == selected)
        print(case['delay'], case['requests_per_leaf'], case['state_bytes'], case['plans'][0],
              best, case['winners_by_transition_price'])


if __name__ == '__main__':
    main()
