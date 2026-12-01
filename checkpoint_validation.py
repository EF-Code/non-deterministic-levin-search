"""Independent event-accounting controls for the static checkpoint model."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import platform
import random

from checkpoint_model import Problem, evaluate, optimum, subsets


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def replay(problem, checkpoints):
    """Walk explicit edge lists; do not call the evaluator/distance routine."""
    paths = {0: [0]}
    for v in range(1, len(problem.parents)):
        paths[v] = paths[problem.parents[v]] + [v]
    copied = stepped = ids = retained = 0
    active = max([problem.state_bits[0]] + [problem.state_bits[problem.parents[v]]
                 + problem.state_bits[v] + problem.scratch_bits[v] for v in range(1, len(paths))])
    peak_reservation = problem.fixed_bits + active
    for checkpoint in checkpoints:
        copied += problem.state_bits[0]
        for child in paths[checkpoint][1:]:
            stepped += problem.edge_work[child]
        copied += problem.state_bits[checkpoint]
        ids += problem.id_bits
        retained += problem.state_bits[checkpoint] + problem.id_bits
        peak_reservation = max(peak_reservation, problem.fixed_bits + active + retained)
    setup = copied + stepped + ids
    routes = []
    for target, frequency in enumerate(problem.requests):
        choices = []
        for source in (0,) + tuple(checkpoints):
            if source in paths[target]:
                suffix = paths[target][paths[target].index(source) + 1:]
                cost = problem.state_bits[source]
                for child in suffix:
                    cost += problem.edge_work[child]
                choices.append((cost, source, suffix))
        _, source, suffix = min(choices)
        routes.append(source)
        for _ in range(frequency):
            ids += problem.id_bits
            copied += problem.state_bits[source]
            state = source
            for child in suffix:
                require(problem.parents[child] == state, 'Invalid replay edge')
                stepped += problem.edge_work[child]
                state = child
            require(state == target, 'Wrong reconstructed state')
    return dict(total_work=copied + stepped + ids, setup_work=setup,
                copied_bits=copied, replay_work=stepped, identifier_work=ids,
                routes=routes, reserved_bits=peak_reservation)


def examples():
    def chain(frequency):
        return Problem((-1, 0, 1), (0, 10, 1), (1, 1, 1),
                       (0, 0, frequency), (0, 0, 0), (1,), 64)
    return dict(single_request=chain(1), repeated_request=chain(10),
                expensive_restore=Problem((-1, 0, 1), (0, 1, 1), (1, 100, 1),
                                          (0, 0, 10), (0, 0, 0), (1,), 64),
                nearest_is_wrong=Problem((-1, 0, 1, 2), (0, 10, 1, 1), (1, 1, 100, 1),
                                         (0, 0, 0, 10), (0, 0, 0, 0), (1, 2), 64))


def main():
    problems = list(examples().items())
    rng = random.Random(20261202)
    for index in range(100):
        n = rng.randint(2, 6)
        parents = [-1]
        children = [0] * n
        for v in range(1, n):
            parent = rng.choice([p for p in range(v) if children[p] < 2])
            parents.append(parent)
            children[parent] += 1
        p = Problem(tuple(parents), (0,) + tuple(rng.randint(1, 12) for _ in range(n - 1)),
                    tuple(rng.randint(1, 16) for _ in range(n)),
                    tuple(rng.randint(0, 5) for _ in range(n)),
                    (0,) + tuple(rng.randint(0, 4) for _ in range(n - 1)), tuple(range(1, n)), 256)
        problems.append((f'seeded-{index}', p))
    set_checks = budget_checks = submodular_checks = 0
    records = []
    for name, p in problems:
        plans = {}
        independent = {}
        for selected in subsets(p.candidates):
            plan = evaluate(p, selected)
            other = replay(p, selected)
            for key, value in other.items():
                require(plan[key] == value, f'Event/formula mismatch: {name}, {selected}, {key}')
            plans[frozenset(selected)] = plan
            independent[selected] = other
            set_checks += 1
        base = evaluate(p)['total_work']
        benefit = {s: base - plan['total_work'] for s, plan in plans.items()}
        for a in plans:
            for b in plans:
                require(benefit[a] + benefit[b] >= benefit[a | b] + benefit[a & b],
                        'Submodularity inequality failed')
                submodular_checks += 1
        minimum = p.fixed_bits + p.active_bits
        maximum = evaluate(p, p.candidates)['reserved_bits']
        frontier = []
        for budget in range(minimum, maximum + 1):
            exact = optimum(p, budget)
            candidates = [(r['total_work'], r['reserved_bits'], list(s))
                          for s, r in independent.items() if r['reserved_bits'] <= budget]
            expected = min(candidates)
            require((exact['total_work'], exact['reserved_bits'], exact['checkpoints']) == expected,
                    'Exact oracle disagrees with independently accounted plans')
            require(exact['total_work'] <= base, 'Empty checkpoint fallback lost')
            budget_checks += 1
            item = dict(budget_bits=budget, total_work=exact['total_work'], checkpoints=exact['checkpoints'])
            if not frontier or item['checkpoints'] != frontier[-1]['checkpoints']:
                frontier.append(item)
        records.append(dict(name=name, problem=asdict(p), static_optimum_changes=frontier))
    controls = {}
    for name, p in examples().items():
        controls[name] = dict(root_replay=evaluate(p), all_candidates=evaluate(p, p.candidates),
                              exact=optimum(p, evaluate(p, p.candidates)['reserved_bits']))
    require(controls['single_request']['exact']['checkpoints'] == [], 'Single-request decision')
    require(controls['repeated_request']['exact']['total_work'] == 54, 'Repeated request identity')
    require(controls['nearest_is_wrong']['all_candidates']['routes'][3] == 1, 'Cost-aware restore choice')
    root = Path(__file__).resolve().parent
    sources = ('checkpoint_model.py', 'checkpoint_validation.py', 'tests/test_checkpoint_model.py')
    summary = dict(problems=len(problems), checkpoint_sets=set_checks, budget_checks=budget_checks,
                   submodularity_checks=submodular_checks, mismatches=0)
    record = dict(scope='restricted offline static reconstruction model; not VM or runtime measurements',
                  python=platform.python_version(), seed=20261202,
                  source_sha256={name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in sources},
                  summary=summary, controls=controls, problems=records)
    directory = root / 'checkpoint_results'
    directory.mkdir(exist_ok=True)
    (directory / 'validation.json').write_text(json.dumps(record, indent=2) + '\n')
    lines = ['# Static checkpoint controls', '',
             'Reproduce with `python checkpoint_validation.py`. These are exact costs in a declared abstract model, not measured speedups.', '',
             f"{len(problems)} problems; {set_checks} checkpoint-set event checks; {budget_checks} budget comparisons; {submodular_checks} submodularity inequalities. Zero mismatches.", '',
             '| Control | Root replay | Build every candidate + cheapest restoration | Static optimum | Selected checkpoints |',
             '|---|---:|---:|---:|---|']
    for name, c in controls.items():
        lines.append(f"| {name} | {c['root_replay']['total_work']} | {c['all_candidates']['total_work']} | {c['exact']['total_work']} | {c['exact']['checkpoints']} |")
    lines += ['', 'All figures include the specified checkpoint-build, payload-copy, edge-work, and identifier charges. Offline planning cost is excluded. Fixed storage reserves are declared synthetic model inputs, not measured program footprints.', '',
              'The nearest-is-wrong example restores the shallower state at cost 5 per request including routing, versus 103 for the deepest checkpoint. The exact planner may leave memory unused.', '',
              'See [model, proof, restrictions, and prior-work comparison](../docs/checkpoints.md).', '']
    (directory / 'RESULTS.md').write_text('\n'.join(lines))
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()
