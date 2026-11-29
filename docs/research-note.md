# NLUS research note: explicit paths and branch cost

**Version:** 0.2
**Status:** Formal baseline, not a novelty claim

## Abstract

This note gives a precise interpretation of branch-charged Non-deterministic Levin Universal Search (NLUS). A nondeterministic program together with a fixed sequence of branch choices is treated as one search candidate. A weighted universal scheduler finds any verified witness described this way with the usual Levin-style exponential dependence on description length. The resulting measure is equivalent, up to standard encoding and simulation overhead, to deterministic Levin time-bounded complexity for the same witness relation. If branch choices are free and only the program and global running time are charged, the measure instead falls within established nondeterministic Levin-Kolmogorov complexity.

The note establishes these facts as a clean baseline. They demonstrate a formal NLUS model, but do not by themselves establish a new complexity measure.

## 1. Model

Fix a prefix-free set of program codes and a binary-choice nondeterministic machine model. Let $R(x,y)$ be a decidable witness relation: $x$ is an instance and $y$ is a valid witness when $R(x,y)=1$. The running time below includes the cost of checking $R$.

For a program $p$ and a finite branch string $\pi\in\{0,1\}^b$, write $M_p(x;\pi)$ for the deterministic execution obtained by supplying the bits of $\pi$ whenever $p$ makes a binary nondeterministic choice. A run that requests more than $b$ choices aborts. Let $t\ge 1$ be the number of steps until the run halts and its output is checked.

Define the **explicit-path NLUS score**

\[
  \operatorname{NLUS}^{\mathrm{path}}_R(x)
  = \min_{p,\pi,t}
  \left\{|p|+|\pi|+\lceil\log_2 t\rceil :
  M_p(x;\pi)\text{ halts within }t\text{ steps with }y,
  \ R(x,y)=1\right\}.
\]

This definition charges for one successful computation path. It places no time bound on other paths of \(p\), because those paths are not run by this candidate.

## 2. Universal-search guarantee

For every triple $(p,b,\pi)$, where $|\pi|=b$, assign scheduling weight

\[
  w(p,b,\pi)=c\,2^{-|p|-b}(b+1)^{-2},
\]

where \(c>0\) normalizes the total weight to at most one. This is possible because the program codes are prefix-free and

\[
  \sum_p 2^{-|p|}
  \sum_{b\ge 0}\sum_{\pi\in\{0,1\}^b}
       2^{-b}(b+1)^{-2}
  \le \sum_{b\ge 0}(b+1)^{-2}<\infty.
\]

NLUS dovetails the fixed-path executions, giving each candidate its assigned share of computation. When a candidate returns a witness, NLUS checks \(R\) and halts if the check succeeds.

### Theorem 1 — explicit-path search bound

If a candidate $(p,\pi)$ with $|\pi|=b$ produces a valid witness in $t$ steps, then the weighted scheduler finds a valid witness in

\[
  O\!\left(2^{|p|+b}(b+1)^2\,t\right)
\]

steps in the ideal multitasking model. On a standard multitape implementation, include the usual universal-interpreter overhead, polynomial in the instance size and the simulated program description.

Equivalently, with $s=|p|+b+\lceil\log_2 t\rceil$, the guarantee is $2^s$ times a polynomial factor in the description and simulation overhead.

**Proof.** The target candidate receives a fraction \(w(p,b,\pi)\) of scheduler time. It therefore receives its \(t\) simulated steps after at most \(t/w(p,b,\pi)\) total steps, up to normalization and simulator overhead. Substitution of the weight gives the stated bound. \(\square\)

The factor $(b+1)^2$ pays for scheduling branch strings of every possible length while keeping the total scheduling weight finite. If the branch budget is fixed in advance, this factor can be omitted from the fixed-budget schedule.

## 3. Relation to deterministic Levin complexity

Let $Kt_R(x)$ be the minimum $|q|+\lceil\log t\rceil$ over deterministic programs $q$ that output some $y$ satisfying $R(x,y)$ within $t$ steps.

### Proposition 2 — path encoding

Under a standard efficient universal-machine convention,

\[
  \operatorname{NLUS}^{\mathrm{path}}_R(x)
  \le Kt_R(x)+O(1),
  \qquad
  Kt_R(x)
  \le \operatorname{NLUS}^{\mathrm{path}}_R(x)
       +O(\log(\operatorname{NLUS}^{\mathrm{path}}_R(x)+2)).
\]

**Proof.** For the first inequality, a deterministic program is a nondeterministic program that makes zero choices. For the second, encode \((p,\pi)\) as a deterministic program: it simulates \(p\) while supplying the fixed choices in \(\pi\), then performs the verifier check. Pairing and universal-simulation overhead add at most logarithmic description overhead under the stated convention. \(\square\)

Thus the branch-charged score is a useful decomposition of a deterministic witness description into a machine description, a path description, and a runtime term. It is not, by itself, a new nondeterministic complexity measure.

## 4. Global nondeterministic-time semantics

If branch choices are **not** charged, the definition changes. A standard nondeterministic Levin-Kolmogorov score charges \(|p|+\lceil\log t\rceil\), requires every branch to halt within \(t\), and requires at least one branch to produce the target output (with other branches returning a failure symbol). The standard string-description version belongs to the established nKt/KNt family. Allowing different valid witnesses on different branches instead defines a relation-search analogue; it is not automatically equivalent to string nKt. In particular, a fixed guess-and-verify program already handles polynomially balanced NP witness relations in polynomial nondeterministic time on satisfiable instances. Output consistency is therefore essential when comparing with the compression literature.

The distinction is essential:

* **Path-local time** bounds only the chosen successful trace. This is the explicit-path NLUS model above.
* **Nondeterministic running time** bounds every branch. This is the convention used by \(nKt\)-style measures.

For a fixed machine with at most $B$ binary choices and at most $T$ steps on every branch, direct deterministic exploration takes $O(2^B T)$ time up to simulation overhead. This statement concerns exhaustive simulation of the original tree. If only one successful path is known to use at most b choices and t steps, deterministic search can still find a witness within roughly 2^b t simulation work by imposing both cutoffs. It need not complete the other, possibly longer, branches. Unknown cutoffs require dovetailing.

## 5. Black-box optimality of the branch factor

Consider an oracle that answers whether a queried branch string $\pi\in\{0,1\}^B$ accepts. Suppose an algorithm must decide whether any branch accepts, with no promise beyond the oracle interface.

### Proposition 3 — black-box lower bound

Every deterministic algorithm requires $2^B$ oracle queries in the worst case. Exhaustive branch enumeration uses $2^B$ queries, so it is optimal in this model.

**Proof.** If an algorithm stops after querying fewer than \(2^B\) strings, choose an unqueried string \(\pi^*\). The all-rejecting oracle and an oracle that accepts only on \(\pi^*\) give identical answers to every query made so far, but require different outputs. Therefore the algorithm cannot be correct on both. \(\square\)

This lower bound is deliberately limited to black-box access. It does not rule out exploiting structure in the program or its computation tree.

## 6. Calibration example: SAT search

For a formula $\varphi$ with $n$ variables, use a fixed program that guesses an assignment and checks it. A successful path uses $n$ branch bits and verification takes polynomial time in $|\varphi|$. The NLUS score is therefore at most $n+O(\log |\varphi|)$, and Theorem 1 gives a deterministic search bound of $2^n\operatorname{poly}(|\varphi|)$. This recovers exhaustive search at the expected cost. Any improvement requires additional structure in the formula or its witness space; merely naming the successful nondeterministic path does not yield one.

## 7. Prior-work boundary and next theorem target

The central branch-charged definition above reduces to deterministic \(Kt\). The branch-free, globally bounded version is already studied as nondeterministic Levin-Kolmogorov complexity. In particular, Allender's *Avoiding Simplicity Is Complex* relates \(Kt\) and \(KNt\), and later work develops \(nKt\) and coding/lower-bound characterizations.

* Eric Allender, [“Avoiding Simplicity Is Complex,” ECCC TR10-055](https://eccc.weizmann.ac.il/report/2010/055/).
* Halley Goldberg, Jinqiao Hu, Zhenjian Lu, Jingyi Lyu, and Igor Oliveira, [“Synergies Between Complexity Theory and Nondeterministic Kolmogorov Complexity,” ECCC TR25-215](https://eccc.weizmann.ac.il/report/2025/215/).
* Jinqiao Hu, Zhenjian Lu, and Igor Oliveira, [“Equivalence Between Coding and Complexity Lower Bounds,” ICALP 2026](https://drops.dagstuhl.de/storage/00lipics/lipics-vol374-icalp2026/html/LIPIcs.ICALP.2026.110/LIPIcs.ICALP.2026.110.html).
* Luca Trevisan, [“The Program-Enumeration Bottleneck in Average-Case Complexity Theory,” ECCC TR10-034](https://eccc.weizmann.ac.il/report/2010/034/), on limits to improving Levin universal search.

A credible new NLUS result must go beyond Theorems 1–3. A natural target is a branch-tree parameter that captures exploitable structure—such as a verified bound on the number of reachable branch prefixes by depth—and a theorem showing when that parameter yields a deterministic search bound smaller than \(2^B T\), together with a lower bound showing the parameter is necessary in an appropriate model. Any such proposal needs a focused prior-art check on restricted nondeterminism before being presented as novel.

## Computational continuation

A finite pilot, raw data, validation scripts, and a four-page working manuscript are available in [README.md](../README.md). The implemented two-program portfolio does not realize this note's unbounded universal scheduler. The additive bounds in Proposition 2 assume specified compilers with additive description overhead and near-linear simulation time up to polynomial factors in description length; arbitrary polynomial simulation in runtime only yields weaker comparisons. A publication must fix those machine conventions explicitly.
