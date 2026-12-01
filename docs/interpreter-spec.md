# NLUS interpreter specification, draft 0.5

Status: bounded reference implemented in `vm.py`, `compiled_baseline.py`, and `bounded_search.py`. The separate finite-pool scheduler remains in `scheduler_spec.py`. A separate [binary-TM compiler and simulation proof](tm-simulation.md) now supplies the computational universality argument. The deterministic control in `compiled_baseline.py` remains an encoded-pair interpreter, not that compiler. [Control-study results](../vm_results/RESULTS.md) exercise tiny equality instances; they do not establish a performance advantage.

## Required distinction

The archived pilot consists of two hard-coded SAT procedures. The bounded interpreter enumerates syntactically defined programs and finite choice tapes. It reports verified witness discovery or budget exhaustion. Exhausting a finite set of candidate descriptions never certifies UNSAT for an arbitrary witness relation.

## Program grammar

A program p begins with Elias gamma(m+1), where m >= 1 is the instruction count. Then exactly m instructions follow. Each opcode occupies four bits. Opcodes 4 and 6 also contain a gamma(target+1) argument; require 0 <= target < m. Values 10–15 are invalid. Reject incomplete codes, invalid targets, m=0, and any trailing bits. Prefix parsing returns the exact end of p; full-program validation requires that end to equal the input length.

| Opcode | Instruction | Effect |
|---|---|---|
| 0 | LEFT | Move head one cell left |
| 1 | RIGHT | Move head one cell right |
| 2 | WRITE0 | Write zero at head |
| 3 | WRITE1 | Write one at head |
| 4 | JZ target | Jump when current cell is zero; otherwise advance |
| 5 | CHOOSE | Write the next choice bit at head; advance |
| 6 | JUMP target | Set program counter to target |
| 7 | EMIT0 | Append zero to output |
| 8 | EMIT1 | Append one to output |
| 9 | HALT | Transfer output to the fixed verifier |

Registers are program counter, head index, choice-tape cursor, and output buffer. The binary work tape extends in both directions and is initially zero outside the input encoding gamma(|x|+1) followed by x. The head starts at cell zero. Non-jump instructions advance the program counter. An out-of-range program counter rejects rather than implicitly accepting. CHOOSE with no remaining choice bit rejects that candidate; unused choice bits at HALT are allowed. The same prefix may thus occur in multiple padded candidate descriptions.

The fixed relation verifier V receives the immutable original input x and output y. Verification is a separate deterministic small-step state machine. Its steps consume the same allocation as program steps. HALT alone never accepts. Verifier completion and acceptance must be detected on the charged transition that completes verification, including at the exact allocation boundary.

Binary tape access, head movement, jumps, and output operations count as declared VM transitions. These are not claimed to have constant wall time in a Python dictionary/large-integer representation. Record host runtime and memory separately. Parsing, enumeration, initialization, and scheduling counts must also be reported.

The current search harness fixes V(x,y) to binary-string equality. Verification takes one length-check transition, followed by one transition per compared bit, stopping on the first mismatch. Equal empty strings accept at the length check. `Machine` also accepts a trusted verifier factory for semantic tests; the search CLI does not yet provide a general relation interface. Initial input construction and output copying on HALT are host work outside the logical transition count. A verifier step need not have constant Python runtime; its declared granularity is part of the cost model.

## Candidate encoding and enumeration

A candidate q is p || gamma(b+1) || pi, with |pi|=b. The self-delimiting program and integer plus the fixed-size suffix yield a prefix-free candidate language. There is no implicit free branch tape, time bound, or solver ordering advice.

**Prefix-freeness proof.** If one valid program code were a prefix of another, prefix-freeness of gamma forces both to specify the same instruction count. At each instruction, four fixed opcode bits agree, and any gamma operand must agree as well. Induction through the instruction count forces the program endpoints to coincide. For candidates, the program endpoints therefore coincide, the gamma-encoded tape lengths coincide, and both remaining suffixes have that same length. A strict prefix is impossible. Rejecting invalid opcodes or targets only removes codes from this prefix-free language. This is a grammar argument for all lengths; the finite enumeration checks are supporting tests.

At stage s enumerate all binary strings with length <= s in length/lexicographic order, parse, and run each valid candidate afresh for at most 2^(s-|q|) transitions. Return only verifier acceptance. Stop at the declared maximum stage, raw-code count, or transition count and report the limiting resource. The implementation has no wall-time or process-memory cap. An optional logical workspace cap is described below. A counter limit is checked before the next operation it would prohibit; acceptance on the final allowed transition succeeds. Rejected candidates can terminate their current allocation early. This simple reference repeats enumeration between stages; later caching optimizations must be measured against it.

The transition guarantee is proved in research-note.md. Enumeration and host overhead are explicitly outside that guarantee and must not be omitted from performance reporting.

## Comparison with deterministic encoded pairs

The baseline interprets the same q as a deterministic wrapper containing p and pi. It executes the same transition semantics, verifier, stage order, input, and allocation. Both paths must charge identical description lengths. Treating a path as free in one baseline, choosing different variable orders, or supplying one algorithm a better prior would invalidate the comparison.

Expected baseline result: identical candidate traces and witness discovery points, modulo explicitly measured representation overhead. This equivalence is a control, not an anticipated speedup. Any future prefix sharing should be a separate algorithm with its own memory and scheduling accounting.

**Transition correspondence.** Relate states with equal program counters, head positions, choice cursors, output buffers, phases, and statuses, and equal sets of nonzero tape cells. The branch interpreter stores these cells in a dictionary; the control uses a set and embeds the choice bits as an immutable integer tuple. Initialization produces related states. For each nonterminal program step, the corresponding opcode reads the same cell or constant, makes the same update, and advances to related states. Exhausted choices and out-of-range counters reject in both. HALT constructs the same verifier on identical inputs and outputs; subsequent verifier states and statuses agree inductively. Hence corresponding executions agree at every transition, including termination, under a deterministic verifier. With the shared encoding and schedule, witness discovery points agree as well. This elementary correspondence concerns these two interpreters; it does not prove the compiler assumptions of Proposition 2 in the research note.

The transition evaluators are separately written. They share the parser, verifier, and scheduler, so agreement is not independent validation of those shared components. Expected-state tests additionally cover tape mutation, branching, output, loops, and verification boundaries.

## Acceptance criteria for the implementation

1. Round-trip and rejection tests for all short program/candidate bit strings, including malformed gamma codes, trailing bits, and invalid targets.
2. Pairwise prefix-freeness checks for the enumerated finite language; proof of the grammar's prefix property.
3. Explicit transitions for loops, tape movement in both directions, exhausted choices, unused choices, empty output, and verifier rejection/timeouts.
4. Exact-boundary acceptance; finite stage exhaustion never misreported as UNSAT.
5. Trace equivalence between branch execution and deterministic encoded-pair execution, including verifier transitions.
6. Measured allocations satisfy the per-stage Kraft bound and cumulative target bound over finite examples with divergent competitors.
7. Report source/input hashes, code lengths, simulated transitions, enumeration work, peak live state/storage, and wall time. Initial trials use stages small enough to exhaustively inspect.

## Recorded measurements and reproduction

Run `python -m unittest discover -s tests -v` for the full test suite (43 tests after the tree-search continuation), then `python vm_experiments.py` to regenerate the eight-run control study and exhaustive short-code checks. The latter overwrites `vm_results/results.json` and `vm_results/RESULTS.md`. Run a single search with `python bounded_search.py --input 1 --max-stage 14 --backend branch --measure-memory`; choose `--backend compiled` for the matched control.

Each search records raw code attempts (including repeated stages), supplied parser input bits, valid candidate attempts, initialization count, separate program/verifier transition counts, and per-stage allocations and completion flags. Parser input bits are an input-volume proxy, not a count of primitive parser operations. Stage records and candidate attempts expose scheduling work but do not count all host scheduling operations. Logical storage metrics are peak nonzero tape cells, output bits, and live machines (at most one). Optional `tracemalloc` records peak traced Python allocation bytes across the whole search, including enumeration and bookkeeping; it is not process RSS. Instrumented wall time includes search, parsing, initialization, and bookkeeping. One observation per cell supports reproducibility inspection, not a statistical timing comparison.

The study checks 32,767 strings through length 14, yielding 142 program codes and 170 candidate codes. Its 510 paired traces match for 3,202 transitions, with a cap of 20 per trace. Eight searches agree in all deterministic counters and outcomes. Accepted equality examples have zero choice bits; explicit branch examples are covered by semantic tests. Infinite loops in the enumerated language are allocation-bounded. No finite study establishes general termination or universality.

## Memory premise

Ordinary DFS stores the current path, not the entire tree. For the pilot's assignment representation its search state is O(n), excluding the formula; its two-program portfolio retains two such states. A memory-limited research question must concern concrete additional storage (many simultaneously suspended programs, checkpointed general machine states, or a cache) and include reconstruction costs. Merely retaining a DFS prefix does not supply a novel memory tradeoff.

## Optional workspace restriction

`--max-workspace S` enforces initial/visited tape span plus output bits before each transition. It discards only the current candidate attempt on excess and counts that event in `workspace_aborts`; every attempted guard is counted in `workspace_checks`. These do not increase executed `transitions`. `peak_workspace` is the largest admitted span-plus-output value, including initialization. Initial input excess returns `budget_exhausted` with limit `max_workspace_input` before candidate construction. With no cap, the new counters are observational and archived logical counts are unchanged.

The [proof and controls](workspace-bounds.md) preserve the transition guarantee for S-feasible witnesses and separately bound guard checks. This measure includes visited zero cells but excludes descriptions, scheduler storage, Python overhead, and verifier representation overhead. The guard supports the fixed equality verifier; arbitrary verifier allocations are not covered.

## Fixed-path bytecode compiler

`path_compiler.py` is distinct from the deterministic pair-control evaluator and binary-TM compiler. It generates CHOOSE-free VM bytecode with the path encoded in control flow. The [proof](path-compilation.md) gives 2m(b+1)+1 instructions, at most 2t−1 transitions on successful runs, workspace preservation, and the larger description-length bound. Rejection uses a final WRITE0/fallthrough block and can erase the rejecting tape cell; accepted configurations are preserved. VM semantics and opcode grammar are unchanged.
