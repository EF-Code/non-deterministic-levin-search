"""Audit the frozen pilot without overwriting its inputs, outcomes, or timings."""
import ast
import csv
import hashlib
import itertools
import json
import statistics
import subprocess
import sys
from pathlib import Path
from experiment import ROOT, METHODS, generate, run, validate


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def truth(clauses, bits):
    # Separate total-assignment evaluator, no use of experiment.valid/check.
    for clause in clauses:
        satisfied = False
        for literal in clause:
            if (literal > 0 and bits[abs(literal)-1]) or (literal < 0 and not bits[abs(literal)-1]):
                satisfied = True
        if not satisfied:
            return False
    return True


def main():
    require(__debug__, 'Run without -O: original validation uses assertions')
    meta=json.loads((ROOT/'outputs/metadata.json').read_text())
    for file,key in [('experiment.py','source_sha256'),('outputs/instances.json','instances_sha256')]:
        require(hashlib.sha256((ROOT/file).read_bytes()).hexdigest()==meta[key],f'Hash mismatch: {file}')
    cases=json.loads((ROOT/'outputs/instances.json').read_text())
    rows=list(csv.DictReader((ROOT/'outputs/runs.csv').open()))
    index={c['id']:c for c in cases}
    require(len(index)==len(cases),'Duplicate instance IDs')
    keys=[(r['id'],r['method']) for r in rows]
    require(len(set(keys))==len(keys),'Duplicate run keys')
    require(set(keys)==set(itertools.product(index,METHODS)),'Incomplete run matrix')
    for case in cases:
        require(generate(case['family'],case['n'],case['seed'])==case['clauses'],f'Generator mismatch: {case["id"]}')
    witnesses=0; unsat_cases=set(); mismatches=[]
    for row in rows:
        case=index[row['id']]
        require((row['family'],int(row['n']),int(row['seed']))==(case['family'],case['n'],case['seed']),'Run/input metadata mismatch')
        new=run(row['method'],case['clauses'],case['n'],meta['cap'])
        old_witness=ast.literal_eval(row['witness']) if row['witness'] else None
        if (new['status'],new['ops'],new['witness'])!=(row['status'],int(row['ops']),old_witness):
            mismatches.append((row['id'],row['method']))
        if row['status']=='sat':
            require(isinstance(old_witness,list) and len(old_witness)==case['n'] and all(type(v) is bool for v in old_witness),'Malformed witness')
            require(truth(case['clauses'],old_witness),f'Invalid witness: {row["id"]}')
            witnesses+=1
        else:
            require(old_witness is None,'Unexpected witness on non-SAT outcome')
            require(row['status'] in ('unsat','budget_exhausted'),'Unknown outcome')
            if row['status']=='unsat': unsat_cases.add(case['id'])
    require(not mismatches,f'Replay differences: {mismatches}')
    for iid in unsat_cases:
        case=index[iid]
        require(not any(truth(case['clauses'],bits) for bits in itertools.product((False,True),repeat=case['n'])),f'False UNSAT: {iid}')
    small=validate()
    accounting=subprocess.run([sys.executable,str(ROOT/'validate_accounting.py')],check=True,capture_output=True,text=True).stdout.strip()
    by={(r['id'],r['method']):r for r in rows}
    planted=[c['id'] for c in cases if c['family']=='planted_3sat']
    completion={m:sum(by[i,m]['status']!='budget_exhausted' for i in planted) for m in METHODS}
    pairs=[int(by[i,'prefix_skip_replay']['ops'])/int(by[i,'shared_dfs']['ops']) for i in planted if by[i,'prefix_skip_replay']['status']!='budget_exhausted' and by[i,'shared_dfs']['status']!='budget_exhausted']
    ratio=statistics.median(int(by[i,'finite_nlus_portfolio']['ops'])/int(by[i,'shared_dfs']['ops']) for i in planted)
    # Explicitly reproduce the already-disclosed exact-budget behavior.
    boundary={str(cap):run('shared_dfs',[[]],1,cap)['status'] for cap in (0,1,2)}
    result=dict(audited_commit='7cefae9b5d7cb0a56becc1254b9de4cac850a88b',python=sys.version.split()[0],
        replayed_runs=len(rows),deterministic_mismatches=mismatches,verified_sat_witnesses=witnesses,
        exhaustively_checked_unsat_input_ids=len(unsat_cases),small_solver_checks=small,accounting=accounting,
        planted_completed=completion,planted_replay_shared_pairs=len(pairs),planted_replay_shared_median=statistics.median(pairs),
        planted_portfolio_shared_median=ratio,root_rejection_boundary=boundary,
        wall_time_comparison='Excluded: original timings preserved; no repeated timing inference')
    (ROOT/'audit/pilot-checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
