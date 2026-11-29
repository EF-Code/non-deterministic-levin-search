"""Finite NLUS-inspired simulation pilot. Python 3.10+, standard library.
Measured work = partial-state visits + literal probes; not TM steps.
No universal program enumeration is implemented. See README.md.
"""
import argparse, csv, hashlib, itertools, json, platform, random, statistics, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def valid(clauses, assignment):
    return all(any(assignment[abs(lit)-1] == (lit > 0) for lit in clause)
               for clause in clauses)

def check(clauses, assignment):
    yield None  # one state visit
    for clause in clauses:
        possible = False
        for lit in clause:
            yield None  # one literal probe
            v = assignment[abs(lit)-1]
            if v is None or v == (lit > 0):
                possible = True
                break
        if not possible:
            return False
    return True

def replay(clauses, n, skip=False, reverse=False):
    """Replay complete tapes; optionally skip a rejected prefix's entire block."""
    order = list(range(n))[::(-1 if reverse else 1)]
    tape = 0
    while tape < 2**n:
        a = [None]*n
        for depth in range(n+1):
            ok = yield from check(clauses, a)
            if not ok:
                tape += 2**(n-depth) if skip else 1
                break
            if depth == n:
                return a
            a[order[depth]] = bool((tape >> (n-1-depth)) & 1)
    return None

def shared(clauses, n, reverse=False):
    """Ordinary DFS backtracking, retaining each common prefix once."""
    order = list(range(n))[::(-1 if reverse else 1)]
    a = [None]*n
    def walk(depth):
        if not (yield from check(clauses, a)):
            return None
        if depth == n:
            return a.copy()
        v = order[depth]
        for bit in (False, True):
            a[v] = bit
            found = yield from walk(depth+1)
            if found is not None:
                return found
        a[v] = None
        return None
    return (yield from walk(0))

def portfolio(clauses, n):
    """Two finite programs with declared prefix codes 0 and 10, shares 2:1.
    Codes are chosen portfolio priors, NOT measured implementation lengths.
    Both solvers retain state; no restarting at allocation boundaries.
    """
    gs = [shared(clauses,n), shared(clauses,n,True)]
    while True:
        for i in (0,0,1):
            try:
                event = next(gs[i])
            except StopIteration as end:
                # Either a witness or exhaustive UNSAT from a complete solver.
                return end.value
            yield event

METHODS = {
    'padded_replay': lambda c,n: replay(c,n),
    'prefix_skip_replay': lambda c,n: replay(c,n,True),
    'shared_dfs': lambda c,n: shared(c,n),
    'shared_reverse': lambda c,n: shared(c,n,True),
    'finite_nlus_portfolio': portfolio,
}

def run(method, clauses, n, cap):
    g = METHODS[method](clauses,n)
    ops = 0
    start = time.perf_counter()
    answer, status = None, 'budget_exhausted'
    while ops < cap:
        try:
            next(g)
            ops += 1
        except StopIteration as end:
            answer = end.value
            status = 'sat' if answer is not None else 'unsat'
            break
    # Independent certificate validation; recorded in wall time, not search ops.
    if answer is not None:
        assert len(answer) == n and valid(clauses,answer)
    seconds = time.perf_counter()-start
    g.close()
    return dict(status=status, ops=ops, seconds=seconds, witness=answer)

def generate(family,n,seed):
    rng = random.Random(seed)
    planted = [bool(rng.randrange(2)) for _ in range(n)]
    if family == 'unique_units':
        return [[i+1 if bit else -(i+1)] for i,bit in enumerate(planted)]
    if family == 'root_contradiction':
        return [[]]  # empty clause: rejection before any choices
    if family == 'easy_tautologies':
        return [[i+1,-i-1] for i in range(n)]
    clauses = []
    while len(clauses) < round(4.2*n):
        clause = [(v+1)*rng.choice((-1,1)) for v in rng.sample(range(n),3)]
        if any(planted[abs(l)-1] == (l>0) for l in clause):
            clauses.append(clause)
    return clauses

def validate():
    # Exhaustive small-instance cross-check, including empty clauses and CNF.
    clauses = []
    for signs in itertools.product((-1,0,1), repeat=2):
        clauses.append([s*(i+1) for i,s in enumerate(signs) if s])
    cases = [[]]+[[c] for c in clauses]+[list(cs) for cs in itertools.combinations_with_replacement(clauses,2)]
    cases += [generate('planted_3sat',6,s) for s in range(20)]
    checks = 0
    for cs in cases:
        n = max([abs(l) for c in cs for l in c]+[2])
        exists = any(valid(cs,a) for a in itertools.product((False,True),repeat=n))
        for method in METHODS:
            r=run(method,cs,n,1000000)
            assert r['status'] == ('sat' if exists else 'unsat'), (cs,method,r)
            checks += 1
    return checks

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--cap',type=int,default=200000)
    ap.add_argument('--seeds',type=int,default=10)
    args=ap.parse_args()
    out=ROOT/'outputs'; out.mkdir(exist_ok=True)
    checks=validate()
    instances=[]; rows=[]
    for family in ('unique_units','root_contradiction','easy_tautologies','planted_3sat'):
        for n in (8,12,16):
            for seed in range(args.seeds):
                cs=generate(family,n,seed)
                iid=f'{family}-{n}-{seed}'
                instances.append(dict(id=iid,n=n,seed=seed,family=family,clauses=cs))
                for method in METHODS:
                    r=run(method,cs,n,args.cap)
                    rows.append(dict(id=iid,family=family,n=n,seed=seed,method=method,**r))
    payload=json.dumps(instances,sort_keys=True,indent=2)
    (out/'instances.json').write_text(payload)
    with (out/'runs.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
    meta=dict(python=platform.python_version(),platform=platform.platform(),cap=args.cap,seeds=args.seeds,
        validation_checks=checks,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        instances_sha256=hashlib.sha256(payload.encode()).hexdigest(),
        clock='time.perf_counter, single run per cell; wall times descriptive only')
    (out/'metadata.json').write_text(json.dumps(meta,indent=2))
    summary=['# Pilot results','',f'{len(instances)} instances, {len(rows)} runs; {checks} correctness checks passed.',
        '',f'Budget: {args.cap:,} counted work units per run. Counts include state visits and literal probes.',
        'Budget exhaustion is not UNSAT. Timing is one observation per run, not a statistical timing study.',
        '', '| Family | Method | Completed / total | Median work, completed only |',
        '|---|---|---:|---:|']
    for family in sorted({r['family'] for r in rows}):
        for method in METHODS:
            group=[r for r in rows if r['family']==family and r['method']==method]
            done=[r['ops'] for r in group if r['status']!='budget_exhausted']
            summary.append(f'| {family} | {method} | {len(done)} / {len(group)} | {statistics.median(done) if done else "n/a"} |')
    summary += ['', 'Medians conditioned on completion must not be used as an overall speed ranking.',
                'See raw runs for paired instance comparisons, censoring, witnesses, and wall times.']
    (out/'RESULTS.md').write_text('\n'.join(summary)+'\n')
    print('\n'.join(summary))

if __name__=='__main__': main()
