"""Reproduce bounded controls, not benchmarks, for docs/semantic-paths.md."""
import hashlib
import itertools
import json
import platform
import random
from pathlib import Path

from tree_search import search
from vm import (Instruction as I, WRITE0, JZ, JUMP, CHOOSE, HALT,
                Machine, decode_program, encode_program)

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def check_result(result, x):
    stats = result['stats']
    require(stats['generated_nodes'] <= 2 * stats['visits'] + 1, 'Generation bound')
    require(stats['generated_nodes'] ==
            1 + stats['program_bit_edges'] + stats['vm_transitions'], 'Edge accounting')
    require(stats['state_copies'] == stats['vm_transitions'], 'Copy accounting')
    if result['status'] != 'accepted':
        return
    machine = Machine(decode_program(result['program_code']), result['choices'], x)
    cost = 1
    for _ in range(result['witness_transitions']):
        machine.step()
        cost += 2 ** machine.choice_cursor
    require(machine.status == 'accept', 'Witness replay')
    require(machine.choice_cursor == len(result['choices']), 'Unconsumed suffix')
    require(''.join(machine.output) == x, 'Witness equality')
    ell = len(result['program_code']) if result['mode'] == 'program_trie' else 0
    expected = (2 ** (ell + 1) - 1) + (2 ** ell) * (cost - 1)
    require(result['slender_bound'] == expected, 'Path-cost identity')
    require(result['inverse_mass'] == 2 ** (ell + machine.choice_cursor), 'Path mass')
    require(result['depth'] == ell + result['witness_transitions'], 'Path depth')
    require(stats['visits'] <= result['goal_priority'], 'Visit bound')
    require(result['slender_bound'] <= result['levin_bound'], 'Cost dominance')


def finite_paths(program, x, max_choices=3, max_steps=20):
    """Independent fixed-tape executions; canonicalize only successful runs."""
    successes = {}
    for b in range(max_choices + 1):
        for bits in itertools.product('01', repeat=b):
            machine = Machine(program, ''.join(bits), x)
            cost = 1
            for step in range(1, max_steps + 1):
                status = machine.step()
                cost += 2 ** machine.choice_cursor
                if status == 'accept':
                    consumed = machine.choices[:machine.choice_cursor]
                    successes[consumed] = dict(slender=cost, levin=1 + step * 2 ** len(consumed))
                if status != 'running':
                    break
    codes = sorted(successes)
    require(all(not b.startswith(a) for a, b in zip(codes, codes[1:])),
            'Consumed successful tapes must be prefix-free')
    return successes


def main():
    trie = []
    for ordering in ('levin', 'slender'):
        for x in ('', '0', '1'):
            result = search(x, max_visits=30000, ordering=ordering)
            require(result['status'] == 'accepted', 'Trie control did not finish')
            check_result(result, x)
            trie.append(dict(input=x, result=result))

    families = []
    for a in (0, 1, 8, 64):
        for b in (0, 1, 3, 6):
            for placement in ('before', 'after'):
                delay = (I(WRITE0),) * a
                choices = (I(CHOOSE),) * b
                program = (delay + choices if placement == 'before' else choices + delay) + (I(HALT),)
                expected_cost = (a + 4 * 2 ** b - 1 if placement == 'before'
                                 else (a + 4) * 2 ** b - 1)
                expected_visits = (a + 3 * 2 ** b if placement == 'before'
                                   else (a + 3) * 2 ** b)
                results = []
                for ordering in ('levin', 'slender'):
                    result = search('', max_visits=expected_cost, ordering=ordering, program=program)
                    check_result(result, '')
                    require(result['status'] == 'accepted', 'Family did not finish')
                    require(result['slender_bound'] == expected_cost, 'Family slender bound')
                    require(result['levin_bound'] == 1 + (a + b + 2) * 2 ** b, 'Family depth bound')
                    require(result['stats']['visits'] == expected_visits, 'Family visits')
                    require(result['stats']['vm_transitions'] == expected_cost - 1, 'Family edges')
                    require(result['stats']['peak_frontier_nodes'] == 2 ** b, 'Family frontier')
                    results.append(result)
                require(results[0]['stats'] == results[1]['stats'], 'Symmetric-family orders differ')
                families.append(dict(delay=a, choices=b, placement=placement, results=results))

    rng = random.Random(20261201)
    programs = [(I(opcode, 0 if opcode in (JZ, JUMP) else None),) for opcode in range(10)]
    for _ in range(100):
        size = rng.randint(2, 8)
        program = []
        for _ in range(size):
            opcode = rng.randrange(10)
            program.append(I(opcode, rng.randrange(size) if opcode in (JZ, JUMP) else None))
        programs.append(tuple(program))
    # Include input-dependent outputs and an accepting branch beside divergence.
    programs += [(I(CHOOSE), I(JZ, 1), I(HALT)),
                 (I(CHOOSE), I(JZ, 4), I(8), I(JUMP, 5), I(7), I(HALT))]
    differential = []
    for index, program in enumerate(programs):
        for x in ('', '0', '1'):
            successes = finite_paths(program, x)
            for ordering in ('levin', 'slender'):
                # If the finite control supplies a witness, search must succeed
                # within its smallest known bound. Otherwise cap is inconclusive.
                bound = min((v[ordering] for v in successes.values()), default=128)
                result = search(x, max_visits=bound, ordering=ordering, program=program)
                check_result(result, x)
                if successes:
                    require(result['status'] == 'accepted', 'Known finite witness not reached within bound')
                differential.append(dict(program_index=index, input=x,
                                         known_consumed_paths=successes, visit_cap=bound, result=result))

    sources = ('vm.py', 'tree_search.py', 'tree_validation.py', 'tests/test_tree_search.py')
    record = dict(schema_version=1, python=platform.python_version(), seed=20261201,
                  metric='node visits; separate generated-edge/copy counters, not wall time',
                  scope='known tree-search bounds on equality VM; no novelty or speedup claim',
                  source_sha256={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                                 for name in sources},
                  input_sha256={x: hashlib.sha256(x.encode()).hexdigest() for x in ('', '0', '1')},
                  finite_path_limits=dict(max_choices=3, max_steps=20),
                  differential_programs=[encode_program(p) for p in programs],
                  trie=trie, families=families, differential=differential,
                  summary=dict(trie_runs=len(trie), family_runs=2 * len(families),
                               differential_runs=len(differential),
                               finite_witness_runs=sum(bool(r['known_consumed_paths']) for r in differential),
                               mismatches=0))
    directory = ROOT / 'tree_results'
    directory.mkdir(exist_ok=True)
    (directory / 'validation.json').write_text(json.dumps(record, indent=2) + '\n')
    lines = ['# Computation-tree controls', '',
             'Generated by `python tree_validation.py`. Known bounds, not a new algorithmic speedup.', '',
             f"- {len(trie)} program-trie runs returned verified witnesses.",
             f"- {2 * len(families)} family runs matched exact visits, transitions, costs, and frontier counts.",
             f"- {len(differential)} bounded differential runs; {record['summary']['finite_witness_runs']} had independently supplied finite witnesses.",
             '- Zero mismatches. Other bounded outcomes are inconclusive about relation-wide solvability.', '',
             '| Delay placement (a=64, b=6) | Ordering | Visits | Depth bound | Slender bound | Generated VM transitions | Peak queued nodes |',
             '|---|---|---:|---:|---:|---:|---:|']
    for case in families:
        if (case['delay'], case['choices']) == (64, 6):
            for r in case['results']:
                s = r['stats']
                lines.append(f"| {case['placement']} | {r['ordering']} | {s['visits']} | {r['levin_bound']} | {r['slender_bound']} | {s['vm_transitions']} | {s['peak_frontier_nodes']} |")
    lines += ['', 'The orderings use the same tree and prior within each case, and have identical counts in these symmetric families. A smaller bound alone is not an observed speedup.', '',
              'Visits exclude the variable cost of parsing, copying, heap operations, and input initialization. Peak queued nodes is not a byte or total-live-memory measurement. State-copy calls equal generated VM transitions. The reference retains dead syntactic prefixes and does not impose a workspace cap.', '',
              'See [definitions, proofs, source attribution, and accounting](../docs/semantic-paths.md). The JSON records source hashes and exact inputs; the five older studies remain pinned separately in the publication manifest.', '']
    (directory / 'RESULTS.md').write_text('\n'.join(lines))
    print(json.dumps(record['summary'], sort_keys=True))


if __name__ == '__main__':
    main()
