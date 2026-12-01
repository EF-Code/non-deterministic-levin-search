# NLUS research note: explicit paths and branch cost

**Version:** 0.8 (consumed paths and computation-tree comparison)
**Status:** Formal baseline, not a novelty claim

## Abstract

This note gives a precise interpretation of branch-charged Non-deterministic Levin Universal Search (NLUS). A nondeterministic program together with a fixed sequence of branch choices is treated as one search candidate. A weighted universal scheduler finds any verified witness described this way with the usual Levin-style exponential dependence on description length. Under the explicit compiler assumptions in Proposition 2, the resulting measure agrees with deterministic Levin time-bounded complexity for the same witness relation up to the stated additive overhead. An uncharged-choice string-description measure with consistent output across branches is related to established nondeterministic Levin-Kolmogorov complexity. A relation-search measure allowing different valid witnesses is a different object.

The note establishes these facts as a clean baseline. They demonstrate a formal NLUS model, but do not by themselves establish a new complexity measure.

## 1. Model

Fix an effectively decidable prefix-free program syntax with a polynomial-time parser, and a binary-choice nondeterministic machine model. Prefix-freeness alone does not supply an effective parser or enumerator. Let $R(x,y)$ be a decidable witness relation: $x$ is an instance and $y$ is a valid witness when $R(x,y)=1$. The running time below includes the cost of checking $R$.

For a program $p$ and a finite branch string $\pi\in\{0,1\}^b$, write $M_p(x;\pi)$ for the deterministic execution obtained by supplying the bits of $\pi$ whenever $p$ makes a binary nondeterministic choice. A run that requests more than $b$ choices aborts. Let $t\ge 1$ be the number of steps until the run halts and its output is checked.

Define the **explicit-path NLUS score**

\[
  \operatorname{NLUS}^{\mathrm{path}}_R(x)
  = \min_{p,\pi,t}
  \left\{|p|+|\pi|+\lceil\log_2 t\rceil :
  M_p(x;\pi)\text{ halts within }t\text{ steps with }y,
  \ R(x,y)=1\right\}.
\]

The minimum is infinity when no witness exists; the inequalities below concern finite scores. This definition charges for one successful computation path. It places no time bound on other paths of \(p\), because those paths are not run by this candidate.

## 2. An explicit staged search schedule

Encode the nonnegative branch length b by the Elias gamma code of b+1: floor(log2(b+1)) zeroes followed by the binary expansion of b+1. Its length is 2 floor(log2(b+1))+1. A candidate code is

\[
q=p\,\gamma(b+1)\,\pi,\qquad
\ell(q)=|p|+b+2\lfloor\log_2(b+1)\rfloor+1.
\]

The parser first consumes the complete program p, then the gamma integer, then exactly b choice bits. Reject trailing bits. The resulting candidate set Q is prefix-free: distinct programs or gamma codes cannot prefix one another, and tapes with the same b have the same length. Therefore its Kraft sum is at most one.

For stages s = 0, 1, 2, ...:

1. Enumerate and parse all binary strings q of length at most s, in length/lexicographic order.
2. For each valid q, start its fixed-path execution from the initial input state. Allocate at most 2^(s - ell(q)) simulated transitions, including witness verification.
3. Return only a verified witness. A failed candidate does not imply that the relation has no witness.

Each stage starts candidates afresh. A stage timeout is inconclusive. The unbounded procedure need not terminate on inputs without a witness. Finite enumeration and simulation limits only exhaust the specified search budget, not all possible programs.

### Theorem 1 — simulated-transition bound

If q produces a verified witness in t >= 1 simulated transitions, staged search finds some valid witness within fewer than

\[
4\,2^{\ell(q)}t
\ \le\ 8\,2^{|p|+b}(b+1)^2t
\]

**simulated candidate transitions**. This statement does not count enumeration, parsing, initialization, or scheduler overhead as free physical work.

**Proof.** At stage s the total allocation is bounded by

\[
\sum_{q\in Q:\ell(q)\le s}2^{s-\ell(q)}\le 2^s.
\]

At s* = ell(q) + ceil(log2 t), the target receives at least t transitions. Cumulative allocation through that stage is at most 2^(s*+1)-1 < 4 times 2^ell(q) times t. Finally, 2^ell(q) <= 2 times 2^(|p|+b) times (b+1)^2. Actual execution can finish earlier than allocated. This also proves completeness for a witness with a finite code and runtime. Soundness follows from checking each returned witness. QED.

Enumerating and parsing all raw strings through stage s* costs O(2^s* poly(s*)) with the stated parser assumption. Input initialization adds its own cost, for example a factor polynomial in |x| if each candidate copies its input. An actual universal interpreter must additionally charge its transition implementation costs. Thus the ideal transition bound must not be reported as a wall-time or unspecified Turing-machine bound. The executable finite-pool scheduling reference and bounded VM are described in [interpreter-spec.md](interpreter-spec.md).

This replaces the earlier fractional-share proof, which did not supply an effective scheduling and enumeration construction. A length prior or delimiter is needed by this syntax admitting every finite tape: assigning each tape weight 2^(-b) at every length would have divergent total mass. This is **not** an intrinsic lower bound for all representations. Successfully consumed tapes form a semantic prefix-free set for fixed input and program, as proved in the [computation-tree comparison](semantic-paths.md). That set need not be decidable. The existing parser and staged bound remain unchanged.

### Alternative tree formulation: known sharper bounds

The same comparison applies established Levin/slenderness search to a program-bit trie followed by unit VM transitions. If a successful trace uses ell=|p| program bits and t transitions, with b_i choices consumed by step i and b=b_t, its node-visit guarantees are

\[
N_D\leq1+(\ell+t)2^{\ell+b},\qquad
N_S\leq2^{\ell+1}-1+2^\ell\sum_{i=1}^t2^{b_i}.
\]

These charge program-trie depth and count the root. The second is a direct specialization of the known slenderness cost of Orseau, Hutter, and Lelis (2025), not a new NLUS theorem. It can be much tighter when deterministic work precedes branching. The tree mass differs from the gamma-coded candidate prior; the two tree orderings themselves use identical masses. Node visits do not charge the variable costs of configuration copies, parsing, or heap operations. The accompanying reference records generated transitions and frontier counts separately.

## 3. Relation to deterministic Levin complexity

Let Kt_R(x) be the minimum of |q| + ceil(log2 t) over deterministic programs producing a verified R-witness within t transitions. Include verification in both runtime conventions.

### Proposition 2 — compiler-dependent comparison

The former additive comparison requires explicit compiler assumptions. Suppose fixed compilers satisfy:

- A deterministic program q embeds as a zero-choice nondeterministic program with at most c extra bits and runtime at most A t.
- A pair (p, pi), with b = |pi|, compiles to a deterministic program of length at most |p| + b + 2 floor(log2(b+1)) + c and runtime at most

\[
A t (|p|+b+1)^a(\log_2(t+2))^d,
\]

where A, a, d, c are constants independent of p, pi, x, t. These are assumptions on the chosen machines, not consequences of their universality alone.

For finite L = NLUS^path_R(x), these assumptions imply

\[
L\le Kt_R(x)+O(1),\qquad
Kt_R(x)\le L+O(\log(L+2)).
\]

**Proof.** The zero-choice embedding gives the first bound. For the second, compile a minimizing pair. The length overhead is O(log(b+1)); taking the logarithm of the runtime overhead adds O(log(|p|+b+1) + log log(t+2)). Both are O(log(L+2)). QED.

If only polynomial slowdown in runtime is assumed, additive logarithmic equivalence does not follow; constant-factor comparisons of the scores are the appropriate weaker claim. The pilot does not implement compilers satisfying these stronger bounds; the concrete constructions below establish different, explicitly scoped comparisons. Path encoding explains the relation to deterministic descriptions, without establishing a new complexity measure.

### Concrete comparisons for the implemented models

The [fixed-path compilation note](path-compilation.md) distinguishes two unconditional statements from Proposition 2's stronger assumptions. Let E_R minimize the fully encoded pair length plus log runtime for the existing deterministic pair interpreter. Its score is exactly the fully encoded branch score, and for finite L=NLUS^path_R(x),

\[
L+1\le E_R(x)\le L+2\lfloor\log_2(L+1)\rfloor+1.
\]

This follows from identical traces and the gamma tape-length field. It is a statement about the specified deterministic interpreter, not an invariance theorem for arbitrary universal machines.

The new bytecode compiler removes every CHOOSE instruction from a source program with m instructions and b choice bits by constructing 2m(b+1)+1 instructions in the existing grammar. Successful runtime is at most 2t-1, and successful logical workspace is preserved. The explicit description bound is O(m(b+1) log(m(b+1)+2)). Consequently, if D_R^0 is the minimum score for CHOOSE-free VM programs, then

\[
L\le D_R^0(x)\le O((L+1)^2\log_2(L+2)).
\]

This weaker constructive comparison does not discharge Proposition 2's additive-overhead assumptions or prove that they are impossible. The associated proof and finite checks document the distinction. Program specialization is established prior art.

## 4. Global nondeterministic-time semantics

If branch choices are **not** charged, the definition changes. In Goldberg et al., TR25-215 revision 1, Definition 2.8 (printed p. 19), nKt charges program length plus log time: every choice string yields the target string or failure within the bound, and some choice yields the target. This pins the consistent-output convention used here to a specific source. Allender and Spakowski, TR10-055 revision 2, §2, use a related oracle-based KNt convention; we do not identify those definitions without a translation.

Allowing different valid witnesses on different branches instead defines a relation-search analogue. A fixed guess-and-verify program already handles polynomially balanced NP witness relations in polynomial nondeterministic time on satisfiable instances. That fact does not identify the relation-search score with a single-string description measure.

The distinction is essential:

* **Path-local time** bounds only the chosen successful trace. This is the explicit-path NLUS model above.
* **Nondeterministic running time** bounds every branch. This is the convention used by \(nKt\)-style measures.

For a fixed machine with at most $B$ binary choices and at most $T$ steps on every branch, direct deterministic exploration takes $O(2^B T)$ time up to simulation overhead. This statement concerns exhaustive simulation of the original tree. If only one successful path is known to use at most b choices and t steps, deterministic search can still find a witness within roughly 2^b t simulation work by imposing both cutoffs. It need not complete the other, possibly longer, branches. Unknown cutoffs require dovetailing.

## 5. Black-box optimality of the branch factor

Consider an oracle that answers whether a queried branch string $\pi\in\{0,1\}^B$ accepts. Suppose an algorithm must decide whether any branch accepts, with no promise beyond the oracle interface.

### Proposition 3 — black-box lower bound

Every deterministic algorithm requires $2^B$ oracle queries in the worst case. Exhaustive branch enumeration uses $2^B$ queries, so it is optimal in this model.

**Proof.** Answer zero to every query. If the algorithm stops after querying fewer than \(2^B\) strings on this transcript, choose an unqueried string \(\pi^*\). The all-rejecting oracle and an oracle that accepts only on \(\pi^*\) give identical answers to every query made so far, but require different outputs. Therefore the algorithm cannot be correct on both. \(\square\)

This lower bound is deliberately limited to black-box access. It does not rule out exploiting structure in the program or its computation tree.

## 6. Calibration example: SAT search

For a formula $\varphi$ with $n$ variables, use a fixed program that guesses an assignment and checks it. A successful path uses $n$ branch bits and verification takes polynomial time in $|\varphi|$. The NLUS score is therefore at most $n+O(\log |\varphi|)$, and Theorem 1 gives a deterministic search bound of $2^n\operatorname{poly}(|\varphi|)$. This recovers exhaustive search at the expected cost. Any improvement requires additional structure in the formula or its witness space; merely naming the successful nondeterministic path does not yield one.

## 7. Prior-work boundary and next theorem target

Under Proposition 2's compiler assumptions, the central branch-charged definition above reduces to deterministic \(Kt\) with the stated additive overhead. The branch-free, globally bounded version is already studied as nondeterministic Levin-Kolmogorov complexity. In particular, Allender and Spakowski's revised *Avoiding Simplicity Is Complex* relates \(Kt\) and \(KNt\), and later work develops \(nKt\) and coding/lower-bound characterizations.

* Eric Allender and Holger Spakowski, [“Avoiding Simplicity Is Complex,” ECCC TR10-055 revision 2](https://eccc.weizmann.ac.il/report/2010/055/revision/2/download/), October 2010.
* Halley Goldberg, Jinqiao Hu, Zhenjian Lu, Jingyi Lyu, and Igor Oliveira, [“Synergies Between Complexity Theory and Nondeterministic Kolmogorov Complexity,” ECCC TR25-215](https://eccc.weizmann.ac.il/report/2025/215/).
* Jinqiao Hu, Zhenjian Lu, and Igor Oliveira, [“Equivalence Between Coding and Complexity Lower Bounds,” ICALP 2026](https://drops.dagstuhl.de/storage/00lipics/lipics-vol374-icalp2026/html/LIPIcs.ICALP.2026.110/LIPIcs.ICALP.2026.110.html).
* Luca Trevisan, [“The Program-Enumeration Bottleneck in Average-Case Complexity Theory,” ECCC TR10-034](https://eccc.weizmann.ac.il/report/2010/034/), on limits to improving Levin universal search.

A credible new NLUS result must go beyond these baseline propositions. The [follow-up comparison](semantic-paths.md) finds that a branch-placement refinement is already provided by known slenderness bounds. Generic proposals about reachable prefixes or retaining checkpoints require comparison with those bounds, ordinary backtracking, and rerooted tree search. A remaining question to investigate is what can be proved while charging total description/state storage and restoration work; this project has not established that such a question is open or that NLUS improves any known tradeoff.

## Computational continuation

A finite pilot, raw data, validation scripts, and a working manuscript are available in [README.md](../README.md). The implemented two-program portfolio does not realize this note's unbounded universal scheduler. A separate bounded VM now implements program/candidate parsing and staged raw-code enumeration, with a matched deterministic encoded-pair control. Its equality-relation study checks semantics and accounting. A separate [binary-TM compiler and proof](tm-simulation.md) now establish computational universality via the standard binary-TM model equivalence, with at most five VM transitions per source step. Neither result establishes a new complexity advantage. The additive bounds in Proposition 2 assume specified compilers with additive description overhead and near-linear simulation time up to polynomial factors in description length; arbitrary polynomial simulation in runtime only yields weaker comparisons. The wrapper control does not discharge those assumptions. A publication must fix those machine conventions explicitly.


## Workspace-restricted continuation

The [workspace-restriction note](workspace-bounds.md) exhibits output growth in a single live candidate and proves a conditional guarantee for a fixed cap on visited tape span plus buffered output. A feasible successful candidate of length ell and runtime t is still found within fewer than 4·2^ell·t executed transitions and separately fewer than that many guard checks, absent other limits. This follows directly from the existing stage allocation proof and is not claimed novel. It does not provide a total Python-memory bound or extend the current equality verifier to arbitrary relations. The note records a focused prior-work check and reproducible cap/guard controls.


## Publication review

The [claim-by-claim review](../audit/PUBLICATION-REVIEW.md) records primary-source passages, remaining assumptions, and pinned experimental snapshots. It assesses the current work as a reproducible technical baseline with no established original complexity result. Generic restart, memory-limited search, and specialization directions must be compared with their closest existing results before being presented as contributions.

The [static checkpoint model](checkpoints.md) provides a restricted offline reconstruction comparator with charged setup/copy work and an exact finite oracle. Its standard submodular benefit structure does not establish a new complexity result. Applying it to NLUS requires realizable VM profiles, a justified storage layout, and accounting for any workload change caused by early witness discovery.
