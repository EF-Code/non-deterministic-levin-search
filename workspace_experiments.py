"""Guard differential checks and bounded-search controls; no hard-task benchmark."""
import hashlib
import json
import platform
from pathlib import Path
from bounded_search import BACKENDS, raw_codes, search
from vm import DecodeError, Machine, Instruction as I, EMIT0, JUMP, decode_candidate, encode_candidate, gamma
from workspace_limits import WorkspaceGuard

ROOT=Path(__file__).resolve().parent


def differential_checks():
    cases=steps=blocks=initial_blocks=0
    for code in raw_codes(14):
        try: program,choices=decode_candidate(code)
        except DecodeError: continue
        for x in ('','0','1'):
            initial=len(gamma(len(x)+1))+len(x)
            for cap in sorted({0,initial-1,initial,initial+1,initial+4}):
                for backend in BACKENDS.values():
                    cases+=1
                    g=WorkspaceGuard(program,x,cap)
                    if not g.fits_input:
                        initial_blocks+=1
                        continue
                    ref=Machine(program,choices,x); target=backend(program,choices,x)
                    left,right=0,initial-1
                    for _ in range(40):
                        before=target.snapshot()
                        ref.step()
                        # Observe post-step state, independently of guard opcode prediction.
                        left,right=min(left,ref.head),max(right,ref.head)
                        observed=right-left+1+len(ref.output)
                        permitted=g.allow_step(target)
                        if permitted != (observed<=cap): raise AssertionError('Guard decision mismatch')
                        if not permitted:
                            if target.snapshot()!=before: raise AssertionError('Blocked transition mutated target')
                            blocks+=1
                            break
                        target.step(); steps+=1
                        if ref.snapshot()!=target.snapshot() or g.used!=observed:
                            raise AssertionError('Permitted transition mismatch')
                        if target.status!='running': break
    return dict(cases=cases,matched_transitions=steps,blocked_transitions=blocks,
                initial_blocks=initial_blocks,trace_cap=40,mismatches=0)


def allocation_probe(quota,cap):
    program=(I(EMIT0),I(JUMP,0)); x='1'
    m=Machine(program,'',x); g=WorkspaceGuard(program,x,cap)
    steps=checks=0; blocked=False
    for _ in range(quota):
        checks+=1
        if not g.allow_step(m): blocked=True; break
        m.step(); steps+=1
    return dict(quota=quota,cap=cap,transitions=steps,guard_checks=checks,
                workspace=g.used,output_bits=len(m.output),blocked=blocked,
                candidate_code=encode_candidate(program,''))


def main():
    checks=differential_checks()
    runs=[]
    archived=json.loads((ROOT/'vm_results/results.json').read_text())['runs']
    for x in ('','0','1','01'):
        initial=len(gamma(len(x)+1))+len(x)
        for cap in [None]+sorted({0,initial-1,initial,initial+len(x),initial+len(x)+4}):
            pair=[search(x,14,200000,100000,b,max_workspace=cap) for b in BACKENDS]
            a,b=pair
            for key in ('status','limit','stage','code','witness','stats'):
                if a[key]!=b[key]: raise AssertionError('Backend mismatch')
            for r in pair:
                if cap is not None and r['stats']['peak_workspace']>cap: raise AssertionError('Workspace exceeded')
                if any(s['allocated']>2**s['stage'] for s in r['stats']['stages']): raise AssertionError('Kraft bound exceeded')
                if r['stats']['workspace_checks']>sum(s['allocated'] for s in r['stats']['stages']):
                    raise AssertionError('Guard checks exceeded cumulative allocation')
                if r['stats']['workspace_checks']!=r['stats']['transitions']+r['stats']['workspace_aborts']:
                    raise AssertionError('Guard accounting mismatch')
                if cap is None:
                    old=next(old for old in archived if old['input']==x and old['backend']==r['backend'])
                    for key in ('status','limit','stage','code','witness'):
                        if r[key]!=old[key]: raise AssertionError('Archived outcome changed')
                    for key,value in old['stats'].items():
                        if r['stats'][key]!=value: raise AssertionError('Archived logical counter changed')
                if r['status']=='accepted':
                    p,tape=decode_candidate(r['code']); m=Machine(p,tape,x); t=0
                    while m.status=='running': m.step(); t+=1
                    bound=4*2**len(r['code'])*t
                    if max(r['stats']['transitions'],r['stats']['workspace_checks'])>=bound:
                        raise AssertionError('Target transition/guard bound exceeded')
                r['input']=x; r['max_workspace']=cap
                # Preserve full deterministic counters; timings are not comparative evidence.
                runs.append(r)
    probes=[allocation_probe(2**k,cap) for k in range(17) for cap in (None,8)]
    for r in probes:
        if r['cap'] is None and r['workspace']!=4+(r['quota']+1)//2:
            raise AssertionError('Output-loop accounting failed')
        if r['cap'] is not None and r['workspace']>r['cap']: raise AssertionError('Probe cap failed')
    result=dict(python=platform.python_version(),relation='binary string equality',
                input_sha256={x:hashlib.sha256(x.encode()).hexdigest() for x in ('','0','1','01')},
                source_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
                ('vm.py','compiled_baseline.py','bounded_search.py','workspace_limits.py','workspace_experiments.py')},
                differential_checks=checks,archived_uncapped_runs_matched=8,runs=runs,allocation_probes=probes)
    out=ROOT/'workspace_results'; out.mkdir(exist_ok=True)
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    lines=['# Workspace-cap controls','',
           'Relation: equality on tiny inputs. The cap counts visited tape span plus output bits; it is not a process-memory limit.',
           f'{checks["cases"]:,} differential cases; {checks["matched_transitions"]:,} permitted transitions matched; {checks["blocked_transitions"]:,} transitions blocked; {checks["initial_blocks"]:,} initial configurations excluded. Zero mismatches.',
           f'{len(runs)} bounded search runs agree in backend pairs. All eight uncapped runs preserve the archived logical counters and outcomes.',
           '', '| Input | Workspace cap | Outcome | Executed transitions | Peak workspace | Candidate aborts |',
           '|---|---:|---|---:|---:|---:|']
    for r in runs[::2]:
        lines.append(f'| {r["input"] or "empty"} | {r["max_workspace"] if r["max_workspace"] is not None else "none"} | {r["status"]} | {r["stats"]["transitions"]} | {r["stats"]["peak_workspace"]} | {r["stats"]["workspace_aborts"]} |')
    lines+=['', 'The isolated output-loop probe uses EMIT0; JUMP 0 on input 1. At a quota of 65,536 transitions its uncapped workspace reaches 32,772 units. Cap 8 stops it before a ninth executed transition, at exactly 8 workspace units.',
            'These 34 allocation probes exercise one candidate, not end-to-end universal search. Guard costs are separate from executed transitions. Fewer executed transitions after pruning do not establish a host-time speedup.',
            'Stored wall times are single observations without memory profiling. No SAT benchmark, independent review, or novelty claim is made.']
    (out/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__=='__main__': main()
