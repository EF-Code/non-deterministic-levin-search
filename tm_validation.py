"""Exhaustive one-state and seeded multistate compiler checks.

A finite check supports the structural proof; it is not a proof of universality.
"""
import hashlib
import itertools
import json
import platform
import random
from pathlib import Path
from tm_compiler import Action, compile_tm, description_bound
from tm_reference import SourceMachine
from vm import Machine, encode_program, decode_program

ROOT = Path(__file__).resolve().parent


def check(table, x, limit=20):
    program, entries = compile_tm(table)
    code = encode_program(program)
    if decode_program(code) != program or len(code) > description_bound(len(table)):
        raise AssertionError('Invalid encoding/description bound')
    source, target = SourceMachine(table, x), Machine(program, '', x)
    def equivalent():
        if (target.pc != entries[source.state] or target.head != source.head or
                set(target.tape) != source.tape or target.output != source.output or
                target.choice_cursor != 0 or target.phase != 'program' or target.status != 'running'):
            raise AssertionError('Source/VM state mismatch')
    equivalent()
    while not source.halted and source.steps < limit:
        old_steps = target.program_steps
        source.step()
        # Stop only after the final jump of a source-state block, including self-loops.
        for _ in range(5):
            instruction = program[target.pc]
            target.step()
            if instruction.opcode == 6:  # JUMP; only action-ending jumps occur here
                break
        else:
            raise AssertionError('Source step exceeded five VM transitions')
        if not 3 <= target.program_steps-old_steps <= 5:
            raise AssertionError('Invalid per-step overhead')
        equivalent()
    if target.program_steps > 5*source.steps:
        raise AssertionError('Cumulative simulation bound violated')
    program_steps = target.program_steps
    if source.halted:
        if target.step() != 'running' or target.phase != 'verifier':
            raise AssertionError('HALT did not transfer to verification')
        for _ in range(len(x)+1):
            target.step()
            if target.status != 'running':
                break
        expected = 'accept' if ''.join(source.output) == x else 'reject'
        if target.status != expected or target.program_steps != program_steps+1:
            raise AssertionError('Verifier/halting mismatch')
    return dict(source_steps=source.steps, simulation_steps=program_steps,
                halted=source.halted, code_bits=len(code))


def main():
    actions = [Action(w, d, q, e) for w, d, q, e in itertools.product((0,1),(-1,0,1),(0,1),(None,0,1))]
    tables = [((a, b),) for a, b in itertools.product(actions, repeat=2)]
    exhaustive = len(tables)
    for seed in range(100):
        rng = random.Random(seed)
        tables.append(tuple(tuple(Action(rng.randrange(2), rng.choice((-1,0,1)), rng.randrange(4), rng.choice((None,0,1)))
                                  for _ in range(2)) for _ in range(3)))
    inputs = ('', '0', '1', '01')
    records = [check(table, x) for table in tables for x in inputs]
    payload = dict(python=platform.python_version(), exhaustive_one_state_tables=exhaustive,
                   seeded_three_state_tables=100, seeds=list(range(100)), inputs=inputs,
                   input_sha256={x:hashlib.sha256(x.encode()).hexdigest() for x in inputs},
                   source_step_cap=20, checked_runs=len(records),
                   source_steps=sum(r['source_steps'] for r in records),
                   simulation_steps=sum(r['simulation_steps'] for r in records),
                   halted_runs=sum(r['halted'] for r in records),
                   capped_runs=sum(not r['halted'] for r in records), mismatches=0,
                   max_code_bits=max(r['code_bits'] for r in records),
                   source_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
                                  for name in ('tm_compiler.py','tm_reference.py','tm_validation.py','vm.py')})
    out = ROOT/'tm_results'
    out.mkdir(exist_ok=True)
    (out/'validation.json').write_text(json.dumps(payload, indent=2)+'\n')
    print(json.dumps(payload, indent=2))


if __name__ == '__main__':
    main()
