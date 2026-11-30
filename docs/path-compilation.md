# Explicit paths and deterministic descriptions

Status: machine-specific comparison theorems and an executable bytecode specializer. These are baseline constructions, not established research novelty. They separate what follows for the current models from the stronger compiler assumptions in Proposition 2 of the research note.

## Three deterministic models must be distinguished

1. **Encoded-pair interpreter:** programs are q=p gamma(b+1) pi, evaluated deterministically by the existing `CompiledPair` transition evaluator. The bits pi are part of the description. This interpreter is deterministic even though it interprets the source CHOOSE opcode.
2. **CHOOSE-free VM programs:** programs use the existing VM grammar but contain no CHOOSE instructions and receive no external choice tape. The new `compile_path` function produces these programs. Here “native” means the VM's own bytecode, not CPU machine code.
3. **An independently selected efficient universal machine:** comparison with its Levin complexity requires explicit description-length and simulation-cost conventions. Neither computational universality alone nor agreement between the first two models supplies those conventions.

All runtime scores below count logical VM transitions and the same deterministic verifier steps. Parsing, code generation, and host execution are separate. For a general relation R, the mathematical statements use the same fixed deterministic verifier in both executions; the implemented controls use equality.

## Proposition A: exact correspondence for encoded pairs

Let L_R(x) be the explicit-path score from the research note. Let E_R(x) minimize |q|+ceil(log2 t) over accepted encoded-pair descriptions q. The score of the encoded branch execution, including its gamma tape-length field, is **exactly E_R(x)**: descriptions and logical transition traces are identical to deterministic pair execution.

For finite L=L_R(x),

\[
L+1\le E_R(x)\le L+2\lfloor\log_2(L+1)\rfloor+1.
\]

**Proof.** For each successful pair, deterministic and branch execution have the same runtime. The encoded score exceeds the unencoded path score by g(b)=2 floor(log2(b+1))+1, which is at least one. Minimizing gives the lower bound. Choose a pair attaining the finite integer minimum L. Since b<=L, its encoded score is at most L+g(L), giving the upper bound. QED.

This statement is unconditional for the specified pair interpreter. The equality is by construction; it is not an invariance theorem for every universal machine. No experiment computes these unrestricted minima.

## Proposition B: compilation into CHOOSE-free bytecode

For any valid source program p with m>=1 instructions and finite tape pi of length b, `compile_path(p, pi)` produces a program c with exactly

\[
M=2m(b+1)+1
\]

instructions and no CHOOSE opcode. For every input x:

- If the source accepts in t transitions, c on an empty choice tape accepts with the same output in at most **2t-1** transitions.
- Program rejection and verifier rejection are preserved. A terminal rejecting execution uses at most 2t+1 transitions. A rejecting target may erase its current tape cell in the final rejection block; final tape equality is not claimed for that block.
- Divergence is preserved. Every ordinary source step corresponds to a finite nonempty target block, and verification is identical.
- On successful executions, tape, head, output, and logical tape-span-plus-output workspace agree at corresponding boundaries. Added jumps do not enlarge that workspace. Program storage is larger and is not included in this workspace claim.

The encoded program length is bounded in bits by

\[
|c|\le B(M)=2\lfloor\log_2(M+1)\rfloor+1+4M
 +(M-1)\bigl(2\lfloor\log_2 M\rfloor+1\bigr).
\]

Thus |c|=O(m(b+1) log(m(b+1)+2)). No additive-constant description overhead is claimed.

### Construction

Make one layer k=0,...,b for the number of consumed source choices. The entry address for source instruction i at layer k is

\[
\operatorname{entry}(i,k)=2(km+i),\qquad 0\le i<m.
\]

Each source instruction occupies two target slots. The second slot is a JUMP to the next source instruction's entry in the appropriate layer. The first slot copies an ordinary instruction, remaps a source JZ/JUMP target within its layer, or replaces CHOOSE with WRITE0/WRITE1 according to pi[k] and directs its continuation to layer k+1. At k=b, CHOOSE instead jumps to a rejection block. HALT enters the verifier directly; its second slot is unreachable.

Falling off the source program maps to the same rejection block. That block is a final WRITE0 instruction at index M-1, followed by the VM's existing out-of-range-counter rejection. All explicit jump targets remain valid grammar addresses. No new opcode, external branch tape, or free advice is introduced.

### Proof

Initially the source has counter 0 and choice cursor 0, while the target is at entry(0,0); both tape configurations and outputs agree. Suppose the correspondence holds at an ordinary source boundary. A copied read/write/move/output instruction makes the same change and its continuation jumps to the mapped next instruction. A taken source jump reaches the mapped target directly. A CHOOSE with an available bit writes that same constant and moves to the next layer. These cases take one or two target transitions, and preserve the invariant. The target itself never consumes a choice bit.

If the source reaches its verifier, the corresponding target HALT enters the same verifier on the same x and y. Let r source transitions precede and include HALT, and let v be verifier transitions. HALT costs one target transition; the preceding r-1 steps cost at most 2(r-1), and verification costs v. Hence target time is at most 2r-1+v<=2(r+v)-1=2t-1.

An exhausted CHOOSE takes one jump plus two rejection-block transitions, at most three rather than one. This occurs only at termination, giving the weaker bound 2t+1 for rejecting runs. An out-of-range source counter takes two rejection-block transitions; verifier rejection has the same verifier trace. Rejecting candidates cannot produce a false acceptance. Infinite source execution is mapped to infinitely many nonempty target blocks, or to the identical infinite verifier execution.

The successful-path transformations only add jumps, so head visits and emitted output agree; replacing CHOOSE by its selected write also preserves the tape. This proves workspace preservation. The rejection block can erase a bit, as explicitly excluded from tape equality.

There are 2m(b+1) target slots plus the final WRITE0. At most M-1 slots contain a jump operand, each targeting an index below M. Counting the gamma instruction header, four bits per opcode, and worst-case gamma operands gives B(M). QED.

## Corollary: an unconditional, weaker score comparison

Let D_R^0(x) minimize |c|+ceil(log2 t) over successful CHOOSE-free programs in this VM grammar. For finite L=L_R(x),

\[
L\le D_R^0(x)\le O((L+1)^2\log_2(L+2)).
\]

**Proof.** A CHOOSE-free program is already a zero-choice path program, giving L<=D_R^0. For the other direction, choose a minimizing source pair with program length P, m instructions, tape length b, and successful time t. Then m<=P/4, P+b+ceil(log2 t)=L, and the constructed program has M=2m(b+1)+1=O((L+1)^2) instructions. Its score is at most B(M)+ceil(log2 t)+1, yielding the displayed bound. QED.

This bound is deliberately loose. It establishes an explicit comparison without assuming the unimplemented compilers of Proposition 2. It does not replace that proposition's stronger conditional additive result, prove that additive comparison is impossible, or give a lower bound on compiler size. Specialization can remove unreachable layers; a different compiler may produce much shorter code.

The same successful-path comparison applies when both minima are restricted by the logical workspace measure, because compilation preserves successful workspace. It does not preserve total memory including the enlarged program. Staged search over compiled descriptions may be far slower because allocation depends exponentially on encoded length.

## Implemented validation

Run `python -m unittest discover -s tests -v` for the full 38-test suite and `python path_validation.py` to regenerate [results](../path_results/RESULTS.md) and [records](../path_results/validation.json).

The validation covers all 170 candidate codes through length 14 on three inputs, plus 200 seeded programs with choice tapes on four inputs: 1,310 cases, each capped at 40 source transitions. All 16,091 corresponding source boundaries match, using 21,684 target transitions. Outcomes are 86 accepted, 900 rejected, and 324 still running at the cap; the last group is not classified as divergent. The validator compares tape/head/output and workspace, checks the mapped counter boundary, encoding and length bounds, absent CHOOSE opcodes, and transition overhead. Rejecting tape mutations are excluded exactly as in the theorem. Source and target use the same VM implementation, so these are compiler checks, not independent validation of the VM or verifier.

Seven further successful examples use one constant nine-instruction branching program. A choice flag 1 requests an output data bit; flag 0 halts. For an output of n bits, the tape contains 2n+1 bits. The resulting native programs accept with empty choice tapes. At n=32, execution grows from 228 to 373 transitions while program description grows from 57 bits, plus a 65-bit tape, to 20,145 bits of generated bytecode. This is a transparent example of this compiler's expansion, not evidence that all deterministic encodings require that expansion.

These echo examples use equality and do not estimate minimum description complexity: for a fixed small expected string, a literal-output program can be far shorter than the compiler's result. No hard-instance speedup or practical compiler optimization is claimed.

## Prior-work and publication assessment

A focused search on 30 November 2026 found direct prior-art context in Jones, Gomard, and Sestoft, *Partial Evaluation and Automatic Program Generation* (Prentice Hall, 1993). The [author-hosted overview](https://raspi.itu.dk/people/sestoft/pebook/pebook.html) and [preface](https://raspi.itu.dk/people/sestoft/pebook/preface.html) describe specialization by fixing part of a program's input and relate it to Kleene's s-m-n theorem. Those pages were inspected; this was not a full review of the book or compiler literature. Fixing the branch tape is an instance of established program specialization. A Scholarpedia invariance discussion appeared in search results, but direct retrieval failed and was not used as a read source.

We now have exact pair-interpreter correspondence and a constructive comparison inside the unchanged VM grammar. The primary publication gap remains a result beyond established universal search, backtracking, and specialization. The constructions here supply assumptions and controls for evaluating such a result; neither their names nor these finite validations establish originality. Independent review remains outstanding.
