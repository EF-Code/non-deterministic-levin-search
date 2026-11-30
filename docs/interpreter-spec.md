# NLUS interpreter specification, draft 0.1

Status: design for the next implementation. The finite staged scheduler in `scheduler_spec.py` is executable. The VM, parser, compiler, and program enumeration described below are not implemented or proved universal. No new benchmark results are attributed to this design.

## Required distinction

The archived pilot consists of two hard-coded SAT procedures. The next interpreter will enumerate syntactically defined programs and finite choice tapes. It will report verified witness discovery or budget exhaustion. Exhausting a finite set of candidate descriptions never certifies UNSAT for an arbitrary witness relation.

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

## Candidate encoding and enumeration

A candidate q is p || gamma(b+1) || pi, with |pi|=b. The self-delimiting program and integer plus the fixed-size suffix yield a prefix-free candidate language. There is no implicit free branch tape, time bound, or solver ordering advice.

At stage s enumerate all binary strings with length <= s in length/lexicographic order, parse, and run each valid candidate afresh for at most 2^(s-|q|) transitions. Return only verifier acceptance. Stop at the declared maximum stage or global host resource cap and report the exact limiting resource. Rejected candidates can terminate their current allocation early. This simple reference repeats enumeration between stages; later caching optimizations must be measured against it.

The transition guarantee is proved in research-note.md. Enumeration and host overhead are explicitly outside that guarantee and must not be omitted from performance reporting.

## Comparison with deterministic encoded pairs

The baseline interprets the same q as a deterministic wrapper containing p and pi. It executes the same transition semantics, verifier, stage order, input, and allocation. Both paths must charge identical description lengths. Treating a path as free in one baseline, choosing different variable orders, or supplying one algorithm a better prior would invalidate the comparison.

Expected baseline result: identical candidate traces and witness discovery points, modulo explicitly measured representation overhead. This equivalence is a control, not an anticipated speedup. Any future prefix sharing should be a separate algorithm with its own memory and scheduling accounting.

## Acceptance criteria for the implementation

1. Round-trip and rejection tests for all short program/candidate bit strings, including malformed gamma codes, trailing bits, and invalid targets.
2. Pairwise prefix-freeness checks for the enumerated finite language; proof of the grammar's prefix property.
3. Explicit transitions for loops, tape movement in both directions, exhausted choices, unused choices, empty output, and verifier rejection/timeouts.
4. Exact-boundary acceptance; finite stage exhaustion never misreported as UNSAT.
5. Trace equivalence between branch execution and deterministic encoded-pair execution, including verifier transitions.
6. Measured allocations satisfy the per-stage Kraft bound and cumulative target bound over finite examples with divergent competitors.
7. Report source/input hashes, code lengths, simulated transitions, enumeration work, peak live state/storage, and wall time. Initial trials use stages small enough to exhaustively inspect.

## Memory premise

Ordinary DFS stores the current path, not the entire tree. For the pilot's assignment representation its search state is O(n), excluding the formula; its two-program portfolio retains two such states. A memory-limited research question must concern concrete additional storage (many simultaneously suspended programs, checkpointed general machine states, or a cache) and include reconstruction costs. Merely retaining a DFS prefix does not supply a novel memory tradeoff.
