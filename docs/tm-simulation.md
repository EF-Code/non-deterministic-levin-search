# Constructive binary-Turing-machine simulation

Status: a baseline simulation theorem with an executable compiler and finite differential checks. This is a conventional universality construction, not a new complexity result or an independently reviewed proof. It addresses computational expressiveness; it does not establish optimal description lengths.

## Source model

A source transducer has n nonhalting states numbered 0,...,n-1 and halt state n. State 0 is initial (and already halted when n=0). Its work tape is binary, extends in both directions, and is zero except for gamma(|x|+1) followed by x beginning at position zero. Its head starts at zero; its output is empty.

For each nonhalting state and scanned bit, a total transition table specifies `(write, move, target, emit)`. The write bit is 0 or 1, the move is -1, 0, or 1, the target is in 0,...,n, and emit is either absent or a single binary output bit. One source transition writes, optionally emits, moves, and changes state. There are no source branch choices in this construction. Output is submitted to the same deterministic verifier after source halting; verifier work is counted separately.

## Theorem: explicit size and step bounds

For every such table M, `compile_tm(M)` constructs a valid zero-choice VM program p with:

- At most m = 9n+1 instructions (m here is an upper bound, not necessarily the actual count).
- Exactly the source tape, head, and output at each completed source-transition boundary.
- Between three and five VM transitions per source transition.
- One further VM transition to enter verification at source halting.

Consequently, if a source computation halts after T transitions and verification takes v transitions, its compiled execution finishes verification within **5T+1+v** logical VM transitions. An infinite source computation remains infinite in the compiled program before verification.

The encoded program length is at most

\[
B(n)=2\lfloor\log_2(m+1)\rfloor+1+4m
     +3n\bigl(2\lfloor\log_2 m\rfloor+1\bigr),\quad m=9n+1,
\]

hence O((n+1) log(n+2)). These are VM transitions and encoded bits, not Python wall time or a bit-cost runtime bound.

### Construction

Create one entry address for each source state and one final HALT instruction. At each nonhalting state's entry, emit:

```
JZ zero_action
one_action:
    WRITE corresponding bit
    EMIT corresponding bit       # omit when absent
    LEFT or RIGHT                # omit when move = 0
    JUMP next_state_entry
zero_action:
    WRITE corresponding bit
    EMIT corresponding bit       # omit when absent
    LEFT or RIGHT                # omit when move = 0
    JUMP next_state_entry
```

All addresses are fixed after computing block sizes. A branch contains two required instructions and at most two optional ones, so a state occupies at most nine instructions, including the dispatch. There is one dispatch plus two unconditional jumps per state. The sole extra instruction is HALT.

### Proof

Initially both tapes and heads agree, both outputs are empty, and the VM counter is at the source initial-state entry. Assume this invariant at a nonhalting source state. JZ selects its read-zero or read-one action from the unchanged scanned cell. That action writes the same bit, appends the same optional output, and moves the head identically. Its final jump reaches the entry for the same next source state. This uses 1+1+1=3 transitions plus at most one output and one movement transition. It consumes no choice bits. Induction proves the invariant for every finite source execution prefix, including self-loops.

At the halt-state entry, the VM's next instruction is HALT, which constructs the same verifier on the same original input and output. Identical verifier states therefore take the same v steps and return the same status. If the source never halts, each source step corresponds to a finite nonempty VM block and no block reaches HALT, so the VM never enters verification.

There are at most m instructions. Their count header costs at most 2 floor(log2(m+1))+1 bits, opcodes cost at most 4m bits, and each of the 3n jump operands costs at most 2 floor(log2 m)+1 bits because every target is a valid instruction index below m. Adding these costs gives B(n). The compiler's encode/decode round trip checks validity for the generated examples; validity for every table follows from the entry/block construction. QED.

## Computational universality and its boundary

Binary, two-way, single-tape Turing machines are a standard computationally universal model. A finite tape alphabet can be encoded in fixed-width binary blocks, with the blank symbol encoded by an all-zero block. Finite control records the position within a block and the scanned symbol; finite sweeps read, rewrite, and move between adjacent blocks. A fixed source machine therefore has a finite binary transition-table simulation. Output bits can be emitted through extra states. The self-delimiting input convention is a computable, lossless encoding, so input conversion can be included in the source computation.

Together with that standard model equivalence, the theorem establishes computational universality of the VM's program-execution language. The five-transition bound applies **after** conversion to the stated binary source model; it does not assert that arbitrary multitape or larger-alphabet machines incur only a factor of five. The finite-alphabet conversion is explained here but is not implemented by `tm_compiler.py`, which accepts binary tables only.

Computational universality does not make the equality-only search CLI a general relation-search interface. It also does not make this VM an optimal machine for resource-bounded description complexity. In particular, O(n log n) compiled length does not imply an additive constant overhead relative to an arbitrary universal program description. Proposition 2 in the research note still requires its separate compiler assumptions.

## Search corollary

If the compiled program produces a witness accepted by the fixed verifier, use candidate q=p gamma(1) with zero choice bits, so |q|=|p|+1. The unbounded staged schedule finds some accepted witness within fewer than

\[
4\,2^{|p|+1}(5T+1+v)
\]

simulated candidate transitions. This follows by substituting the simulation bound into Theorem 1. Finite caps can stop earlier; enumeration, initialization, and host costs remain outside this bound. No improved exponential factor or nondeterministic speedup follows.

## Reproducible supporting checks

Run `python tm_validation.py` to regenerate [validation.json](../tm_results/validation.json). Run `python -m unittest discover -s tests -v` for the full repository suite (43 tests after the subsequent workspace, path-compiler, and tree-search extensions).

The validation enumerates all 1,296 one-nonhalting-state tables in this source model and generates 100 three-state tables with recorded seeds. Four inputs per table give 5,584 runs, each capped at 20 source transitions. It compares the full tape support, head, output, and compiled state entry after every source transition, checks the three-to-five step bound, round-trips compiled encodings, and checks the description-length bound. Halting examples also check verifier results against direct string equality. Recorded totals are 44,584 source transitions and 191,989 compiled simulation transitions, excluding the final HALT and verifier steps. There are 3,583 halted and 2,001 capped runs, with zero mismatches. Capped runs are not classified as divergent.

The source evaluator is separately written but shares table validation and input encoding with the target. Unit tests include an explicit expected-state/output example, initial halting, invalid tables, and self-loops. These checks support the proof and help find implementation errors; they do not replace the induction or constitute independent review. Archived VM and SAT measurements are separate studies.

## Remaining proof obligations

| Claim | Current support |
|---|---|
| Prefix-free candidate syntax | General grammar argument and finite exhaustive checks |
| Staged candidate-transition allocation | Kraft-bound proof and scheduler tests |
| Binary source-table simulation | Construction and induction above; implemented compiler |
| Computational universality | Simulation above plus standard binary-TM model equivalence |
| Description-complexity comparisons | [Exact pair correspondence and weaker native bound](path-compilation.md); Proposition 2's stronger additive comparison remains conditional |
| General relation-search implementation | Current CLI still fixes equality |
| New advantage over established search | Not established; requires focused prior-art assessment and a distinct result |

The next research task is to identify a resource guarantee that differs from existing search algorithms. The constructions here provide a baseline against which such a claim can be stated and checked.
