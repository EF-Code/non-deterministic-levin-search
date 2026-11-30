"""Native bytecode specialization controls; finite checks support the proof."""
import hashlib
import json
import platform
import random
from pathlib import Path
from bounded_search import raw_codes
from vm import (Instruction as I, Machine, CHOOSE, JZ, JUMP, EMIT0, EMIT1, HALT,
                DecodeError, decode_candidate, decode_program, encode_program, gamma)
from path_compiler import compile_path, path_description_bound

ROOT = Path(__file__).resolve().parent


def check(program, choices, x, limit=40):
    target_program = compile_path(program, choices)
    encoded = encode_program(target_program)
    m, b = len(program), len(choices)
    reject = 2*m*(b+1)
    if len(target_program) != reject+1 or any(op.opcode == CHOOSE for op in target_program):
        raise AssertionError('Compiler shape mismatch')
    if decode_program(encoded) != target_program or len(encoded) > path_description_bound(m,b):
        raise AssertionError('Invalid encoding/length bound')
    source = Machine(program, choices, x)
    target = Machine(target_program, '', x)
    # Independently observe workspace, including intermediate jump instructions.
    initial = len(gamma(len(x)+1))+len(x)
    src_left = dst_left = 0
    src_right = dst_right = initial-1
    peak_source = peak_target = initial
    boundaries = 0
    for _ in range(limit):
        if source.status != 'running':
            break
        was_program = source.phase == 'program'
        source.step()
        src_left,src_right = min(src_left,source.head),max(src_right,source.head)
        peak_source = max(peak_source,src_right-src_left+1+len(source.output))
        if not was_program:
            target.step()
        else:
            # Stop at the mapped entry, verifier entry, or terminal rejection.
            expected_pc = reject if source.pc == m else 2*(source.choice_cursor*m+source.pc)
            for _ in range(3):
                target.step()
                dst_left,dst_right = min(dst_left,target.head),max(dst_right,target.head)
                peak_target = max(peak_target,dst_right-dst_left+1+len(target.output))
                if source.status == 'reject':
                    if target.status == 'reject': break
                elif source.phase == 'verifier':
                    if target.phase == 'verifier': break
                elif target.pc == expected_pc:
                    break
            else:
                raise AssertionError('Compiler failed to reach corresponding boundary')
        boundaries += 1
        if (source.status != target.status or source.phase != target.phase or
                source.output != target.output or source.head != target.head or target.choice_cursor != 0):
            raise AssertionError('Semantic mismatch')
        if source.status != 'reject' or not was_program:
            if source.tape != target.tape:
                raise AssertionError('Tape mismatch outside rejection sink')
        if peak_source != peak_target:
            raise AssertionError('Workspace mismatch')
        # Only an exhausted CHOOSE needs three target transitions for one source step.
        if target.program_steps+target.verifier_steps > 2*(source.program_steps+source.verifier_steps)+1:
            raise AssertionError('General runtime bound exceeded')
        if not was_program and target.verifier_steps != source.verifier_steps:
            raise AssertionError('Verifier work differs')
    total_source = source.program_steps+source.verifier_steps
    total_target = target.program_steps+target.verifier_steps
    if source.status == 'accept' and total_target > 2*total_source-1:
        raise AssertionError('Successful runtime bound exceeded')
    return dict(status=source.status, boundaries=boundaries, source_transitions=total_source,
                target_transitions=total_target, source_program_bits=len(encode_program(program)),
                choice_bits=b, target_program_bits=len(encoded), workspace=peak_source)


def echo_program():
    # A 1 flag requests a data bit; a 0 flag terminates. Both data values loop.
    return (I(CHOOSE),I(JZ,8),I(CHOOSE),I(JZ,6),I(EMIT1),I(JUMP,0),I(EMIT0),I(JUMP,0),I(HALT))


def main():
    records=[]; short_codes=0
    for code in raw_codes(14):
        try: program,choices=decode_candidate(code)
        except DecodeError: continue
        short_codes += 1
        for x in ('','0','1'):
            records.append(check(program,choices,x))
    for seed in range(200):
        rng=random.Random(seed)
        m=rng.randrange(1,9)
        program=tuple(I(op,rng.randrange(m)) if op in (JZ,JUMP) else I(op)
                      for op in (rng.randrange(10) for _ in range(m)))
        choices=''.join(rng.choice('01') for _ in range(rng.randrange(9)))
        for x in ('','0','1','01'):
            records.append(check(program,choices,x))
    echoes=[]
    for n in (0,1,2,4,8,16,32):
        x=('01'*n)[:n]
        tape=''.join('1'+bit for bit in x)+'0'
        r=check(echo_program(),tape,x,1000)
        if r['status']!='accept': raise AssertionError('Branch-dependent echo failed')
        r['input']=x; r['choices']=tape
        echoes.append(r)
    result=dict(python=platform.python_version(),short_candidate_codes=short_codes,random_seeds=list(range(200)),
                short_inputs=['','0','1'],random_inputs=['','0','1','01'],
                input_sha256={x:hashlib.sha256(x.encode()).hexdigest() for x in ('','0','1','01')},
                bounded_cases=len(records),trace_cap=40,
                matched_boundaries=sum(r['boundaries'] for r in records),
                source_transitions=sum(r['source_transitions'] for r in records),
                target_transitions=sum(r['target_transitions'] for r in records),
                outcomes={s:sum(r['status']==s for r in records) for s in ('accept','reject','running')},
                mismatches=0,echo_cases=echoes,
                source_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
                               ('path_compiler.py','path_validation.py','vm.py','bounded_search.py',
                                'compiled_baseline.py','workspace_limits.py')})
    out=ROOT/'path_results';out.mkdir(exist_ok=True)
    (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    lines=['# Fixed-path bytecode compilation controls','',
           f'{len(records):,} bounded cases; {result["matched_boundaries"]:,} corresponding boundaries; zero mismatches.',
           f'{result["source_transitions"]:,} source transitions and {result["target_transitions"]:,} target transitions. Source traces are capped at 40; running outcomes do not certify divergence.',
           'Targets contain no CHOOSE instruction and receive an empty choice tape. Successful paths satisfy the 2t-1 transition bound and preserve logical tape-span-plus-output workspace.',
           '', '| Echo bits | Supplied choice bits | Source program bits | Target program bits | Source transitions | Target transitions |',
           '|---:|---:|---:|---:|---:|---:|']
    for r in echoes:
        lines.append(f'| {len(r["input"])} | {r["choice_bits"]} | {r["source_program_bits"]} | {r["target_program_bits"]} | {r["source_transitions"]} | {r["target_transitions"]} |')
    lines+=['','Echo uses a constant branching program with a flag/data choice protocol. Input equals its expected output, so this is a semantic control, not a hard search benchmark.',
            'Code growth is a property of this simple compiler, not a lower bound on all compilers. Code generation, parsing, and host work are outside the simulated runtime count.',
            'Program specialization is established prior art. No independent proof review or novelty claim is made.']
    (out/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__=='__main__':main()
