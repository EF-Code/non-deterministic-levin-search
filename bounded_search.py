"""Bounded staged enumeration; finite exhaustion is always inconclusive."""
import argparse
import hashlib
import json
import platform
import time
import tracemalloc
from pathlib import Path
from vm import DecodeError, Machine, binary, decode_candidate
from compiled_baseline import CompiledPair
from workspace_limits import WorkspaceGuard, input_span

BACKENDS={'branch':Machine,'compiled':CompiledPair}

def raw_codes(max_length):
    yield ''
    for length in range(1,max_length+1):
        for value in range(1<<length): yield format(value,f'0{length}b')


def search(x,max_stage=14,max_raw_codes=200000,max_transitions=100000,backend='branch',measure_memory=False,max_workspace=None):
    binary(x)
    for name,value in [('max_stage',max_stage),('max_raw_codes',max_raw_codes),('max_transitions',max_transitions)]:
        if type(value) is not int or value<0: raise ValueError(f'{name} must be a nonnegative integer')
    if max_workspace is not None and (type(max_workspace) is not int or max_workspace<0):
        raise ValueError('max_workspace must be a nonnegative integer or None')
    if backend not in BACKENDS: raise ValueError('Unknown backend')
    if measure_memory and tracemalloc.is_tracing(): raise ValueError('Memory measurement requires inactive tracemalloc')
    if measure_memory: tracemalloc.start()
    begin=time.perf_counter()
    stats=dict(raw_codes=0,parse_input_bits=0,valid_candidates=0,initializations=0,
               transitions=0,program_steps=0,verifier_steps=0,peak_nonzero_cells=0,peak_output_bits=0,
               max_live_machines=0,peak_workspace=0,workspace_checks=0,workspace_aborts=0,stages=[])
    def finish(status,limit,stage,code=None,witness=None):
        peak=tracemalloc.get_traced_memory()[1] if measure_memory else None
        if measure_memory: tracemalloc.stop()
        return dict(status=status,limit=limit,stage=stage,code=code,witness=witness,
                    backend=backend,stats=stats,wall_seconds=time.perf_counter()-begin,peak_python_bytes=peak)
    try:
        if max_workspace is not None and input_span(x)>max_workspace:
            return finish('budget_exhausted','max_workspace_input',0)
        for stage in range(max_stage+1):
            row=dict(stage=stage,allocated=0,transitions=0,raw_codes=0,valid_candidates=0,complete=False)
            stats['stages'].append(row)
            for code in raw_codes(stage):
                if stats['raw_codes']>=max_raw_codes: return finish('budget_exhausted','max_raw_codes',stage)
                stats['raw_codes']+=1; row['raw_codes']+=1
                stats['parse_input_bits']+=len(code)
                try: program,choices=decode_candidate(code)
                except DecodeError: continue
                stats['valid_candidates']+=1; row['valid_candidates']+=1
                quota=1 << (stage-len(code)); row['allocated']+=quota
                guard=WorkspaceGuard(program,x,max_workspace)
                machine=BACKENDS[backend](program,choices,x)
                stats['peak_workspace']=max(stats['peak_workspace'],guard.used)
                stats['initializations']+=1; stats['max_live_machines']=1
                stats['peak_nonzero_cells']=max(stats['peak_nonzero_cells'],len(machine.tape))
                for _ in range(quota):
                    if stats['transitions']>=max_transitions: return finish('budget_exhausted','max_transitions',stage)
                    stats['workspace_checks']+=1
                    if not guard.allow_step(machine):
                        stats['workspace_aborts']+=1
                        break
                    stats['peak_workspace']=max(stats['peak_workspace'],guard.used)
                    was_verifier=machine.phase=='verifier'
                    status=machine.step()
                    stats['transitions']+=1; row['transitions']+=1
                    stats['verifier_steps' if was_verifier else 'program_steps']+=1
                    stats['peak_nonzero_cells']=max(stats['peak_nonzero_cells'],len(machine.tape))
                    stats['peak_output_bits']=max(stats['peak_output_bits'],len(machine.output))
                    if status=='accept': return finish('accepted',None,stage,code,''.join(machine.output))
                    if status=='reject': break
                # Release completed/suspended state before constructing the next machine.
                del machine
            row['complete']=True
        return finish('budget_exhausted','max_stage',max_stage)
    finally:
        if measure_memory and tracemalloc.is_tracing(): tracemalloc.stop()


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input',default='1')
    ap.add_argument('--max-stage',type=int,default=14)
    ap.add_argument('--max-raw-codes',type=int,default=200000)
    ap.add_argument('--max-transitions',type=int,default=100000)
    ap.add_argument('--max-workspace',type=int,help='Tape span plus output bits per candidate (not RSS)')
    ap.add_argument('--backend',choices=BACKENDS,default='branch')
    ap.add_argument('--measure-memory',action='store_true')
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    result=search(args.input,args.max_stage,args.max_raw_codes,args.max_transitions,args.backend,args.measure_memory,args.max_workspace)
    root=Path(__file__).resolve().parent
    result['provenance']=dict(python=platform.python_version(),input=args.input,
        input_sha256=hashlib.sha256(args.input.encode()).hexdigest(),relation='binary string equality',
        limits=dict(max_stage=args.max_stage,max_raw_codes=args.max_raw_codes,max_transitions=args.max_transitions,max_workspace=args.max_workspace),
        source_sha256={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in ('vm.py','compiled_baseline.py','bounded_search.py','workspace_limits.py')})
    payload=json.dumps(result,indent=2)+'\n'
    if args.output: args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(payload)
    print(payload)

if __name__=='__main__': main()
