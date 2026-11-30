"""Reproduce a small correctness/control study, not a SAT speed benchmark."""
import hashlib
import json
import platform
from pathlib import Path
from bounded_search import search,raw_codes
from vm import decode_candidate,decode_program,encode_candidate,encode_program,DecodeError,Machine
from compiled_baseline import CompiledPair

ROOT=Path(__file__).resolve().parent

def main():
    programs=[]; candidates=[]; traces=0; transitions=0
    for bits in raw_codes(14):
        try: p=decode_program(bits)
        except DecodeError: pass
        else:
            if encode_program(p)!=bits: raise RuntimeError('Program round-trip failed')
            programs.append(bits)
        try: p,tape=decode_candidate(bits)
        except DecodeError: continue
        if encode_candidate(p,tape)!=bits: raise RuntimeError('Candidate round-trip failed')
        candidates.append(bits)
        for x in ('','0','1'):
            a=Machine(p,tape,x); b=CompiledPair(p,tape,x); traces+=1
            for _ in range(20):
                if a.step()!=b.step() or a.snapshot()!=b.snapshot(): raise RuntimeError('Trace mismatch')
                transitions+=1
                if a.status!='running': break
    for collection in (programs,candidates):
        ordered=sorted(collection)
        if any(b.startswith(a) for a,b in zip(ordered,ordered[1:])): raise RuntimeError('Prefix conflict')
    runs=[]
    for x in ('','0','1','01'):
        a=search(x,14,200000,100000,'branch',True)
        b=search(x,14,200000,100000,'compiled',True)
        for key in ('status','limit','stage','code','witness','stats'):
            if a[key]!=b[key]: raise RuntimeError(f'Search mismatch: {x!r}/{key}')
        for r in (a,b):
            r['input']=x
            r['input_sha256']=hashlib.sha256(x.encode()).hexdigest()
            if r['status']=='accepted':
                p,tape=decode_candidate(r['code']); m=Machine(p,tape,x); t=0
                while m.status=='running': m.step(); t+=1
                bound=4*(2**len(r['code']))*t
                if not r['stats']['transitions']<bound: raise RuntimeError('Transition bound violated')
                r['winning_runtime']=t; r['winning_choice_bits']=len(tape); r['transition_bound_strict']=bound
                r['winning_code_length']=len(r['code'])
            if any(s['allocated']>2**s['stage'] for s in r['stats']['stages']): raise RuntimeError('Stage bound violated')
            runs.append(r)
    result=dict(python=platform.python_version(),relation='binary string equality',max_stage=14,max_raw_codes=200000,max_transitions=100000,
        grammar_checked_strings=(2**15)-1,valid_programs=len(programs),valid_candidates=len(candidates),
        paired_traces=traces,paired_trace_transitions=transitions,trace_step_cap=20,trace_mismatches=0,
        source_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ('vm.py','compiled_baseline.py','bounded_search.py','workspace_limits.py','vm_experiments.py')},runs=runs)
    out=ROOT/'vm_results'; out.mkdir(exist_ok=True)
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    lines=['# Bounded VM control study','',
        'Relation: exact binary-string equality. Inputs and output lengths are tiny. This is a correctness/control harness, not a hard search benchmark.',
        'Both backends use the same grammar, code lengths, verifier, and scheduler; their program transition evaluators are separately written.',
        '',f'Checked {result["grammar_checked_strings"]:,} raw strings through length 14: {len(programs)} program codes and {len(candidates)} candidate codes.',
        f'Compared {traces} paired traces (cap 20 transitions each), totaling {transitions} paired transitions, with zero mismatches.',
        '', '| Input | Outcome | Stage | Raw code attempts | VM/verifier transitions | Winning choice bits |',
        '|---|---|---:|---:|---:|---:|']
    for r in runs[::2]:
        lines.append(f'| {r["input"] or "empty"} | {r["status"]} | {r["stage"]} | {r["stats"]["raw_codes"]} | {r["stats"]["transitions"]} | {r.get("winning_choice_bits","n/a")} |')
    lines+=['', 'All eight searches used max_stage=14, max_raw_codes=200000, and max_transitions=100000. Paired searches matched every deterministic statistic and acceptance point. The input 01 has a witness; budget exhaustion is not UNSAT.',
        'Accepted examples used zero choice bits; branch instructions are exercised in the trace and semantic checks. No branch-dependent speedup is demonstrated.',
        'Each run records a single instrumented wall time and peak tracemalloc Python allocation count. These are descriptive and not a performance comparison. parse_input_bits counts supplied code lengths, not exact parser operations; nonzero-cell and output-bit peaks are logical occupancy metrics, not total memory.',
        'The binary-TM simulation proof is documented separately in docs/tm-simulation.md; this finite control study does not itself establish universality. No independent expert review or general runtime equivalence proof is claimed.']
    (out/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))

if __name__=='__main__': main()
