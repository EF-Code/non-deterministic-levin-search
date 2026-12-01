# Consumed paths and computation-tree bounds

**Date:** 1 December 2026. **Status:** application of established tree-search bounds; no novelty claim.

## Research decision and closest results

The question was whether the branch-length penalty in our staged bound is intrinsic to NLUS. It is not. The field `gamma(b+1)` belongs to a decidable syntax that describes **every** finite choice tape, including unused suffixes. A computation tree supplies choices only when requested and needs no such field. This changes the representation and prior, not the power of nondeterminism.

| Item | Closest existing result | Consequence for this project |
|---|---|---|
| Search ordered by depth divided by path probability | Orseau et al. (2018), LevinTS, §3 | Applying this to a program-bit trie followed by execution removes the gamma-field penalty from a node-visit bound. |
| Charging work according to when branches occur | Orseau, Hutter, and Lelis (2025), §4.1, equations (4)–(6) | Their **slenderness cost**, the sum of inverse probabilities along a path, already gives the desired refinement. |
| New NLUS theorem based only on either observation | Subsumed by those results | Do not claim originality. Record a precise specialization, proof, and executable control. |
| Advantage under a total storage budget | Not resolved here | Retaining states is an additional resource; neither the node-visit bound nor these controls settles this question. |

The concrete deliverable is a correction to the encoding claim, a sharper known bound specialized to our model, and an implementation that exposes the accounting difference. We do **not** infer an algorithmic speedup from a comparison that silently changes priors.

## 1. Semantic prefix-freeness

Fix an input x and a prefix-free program syntax. Branches are read sequentially on demand; the machine cannot inspect the total choice-tape length or unconsumed bits. Verification is deterministic and does not inspect that tape. These conditions hold for our VM.

Call a successful pair (p, pi) **consumed** if verification accepts and the execution has read exactly |pi| choices. Define the semantic description domain

\[
D_x=\{p\pi:\ (p,\pi)\text{ is a consumed successful pair on }x\}.
\]

**Lemma 1.** D_x is prefix-free. Restricting the explicit-path score to consumed successful pairs does not change its minimum.

**Proof.** Distinct program codes cannot prefix one another. For one program, suppose pi is a strict prefix of rho and execution with pi accepts after consuming pi. The execution supplied with rho follows exactly the same steps and accepts before reading its extra bits. Hence rho is not consumed. This excludes a prefix pair in D_x. Conversely, remove the unused suffix of any successful tape: its trace, output, and runtime are unchanged, and its length cannot increase. Thus the unrestricted and consumed minima agree. ∎

Consequently, for each fixed x,

\[
\sum_{p\pi\in D_x}2^{-|p|-|\pi|}\leq1.
\]

This does not supply a decidable syntax. Membership requires successful computation and can be undecidable. Nor is the union over different x necessarily prefix-free: a program can halt without reading a choice on one input and read one choice on another. The statement is conditional on x. No replacement of the existing candidate parser or unrestricted machine-invariance theorem follows.

In contrast, assigning weight 2^(-|p|-b) separately to every syntactic tape of every length is impossible as one normalized candidate prior: for each fixed p the sum over b diverges. Stopping executions at their terminal nodes avoids those duplicate extensions. This distinction corrects the earlier statement that a b-dependent field was unconditionally necessary.

## 2. Effective computation tree

For fixed x, start at a root of mass 1 and depth 0.

1. Read program bits in a binary trie, halving mass at each edge. At a complete valid program, switch to its initial configuration. Prefix-freeness makes this boundary unambiguous. If a prefix fails to parse, extending it is safe; retaining permanently invalid prefixes is wasteful but does not lose valid programs.
2. An ordinary VM or verifier transition has one child with unchanged mass. A CHOOSE transition has two children, each with half the mass. Each child represents the configuration **after** that transition.
3. Accepting and rejecting configurations have no children. Recognize success when an accepting node is visited, after verification has completed.

This is a locally finite, effective tree. Program parsing, input initialization, and creating a configuration are **not** unit-cost host operations in our accounting. No claim below treats them as such. Parsing program bits contributes trie depth; copying the input does not.

For a successful path with ell=|p| program bits, t VM transitions including verification, b choices, and b_i choices consumed by transition i,

\[
d=\ell+t,\qquad w=2^{-(\ell+b)}.
\]

An infinite or very expensive competing branch need not terminate for a finite successful node to be reached. No oracle recognizing halting programs or successful paths is used to construct the tree.

## 3. Known search bounds, specialized

Let w(v) be the mass of a node, d(v) its depth, and include the root among a node's ancestors. Use either priority

\[
C_D(v)=1+\frac{d(v)}{w(v)},\qquad
C_S(v)=\sum_{u\preceq v}\frac1{w(u)}.
\]

C_S is the established slenderness cost, not a new NLUS parameter. Both priorities strictly increase along an edge in this tree. Best-first search visits nodes by the chosen priority; deterministic FIFO tie-breaking is sufficient.

**Lemma 2 (standard self-counting argument).** For either priority C and any finite successful node g, best-first search reaches a successful node in at most C(g) node visits, including the root and the successful visit.

**Proof for C_S.** In a tree rooted at mass 1, a child's relative probability is q>0. Its subtree's normalized cost C'_S relates to global cost by C_S=1+C'_S/q. For a threshold z>=1, induction on finite tree height bounds the number of eligible nodes by

\[
1+\sum_{\text{children}}q(z-1)\leq z.
\]

For z<1 there are none. The induction applies to an infinite tree by truncating at depth floor(z): C_S(v)>=d(v)+1, so no eligible deeper nodes were removed. Finite branching ensures the truncation is finite. Monotonicity then bounds the visit index of g by the size of its cost sublevel set. Finally C_S(v)<=1+d(v)/w(v)=C_D(v), so each C_D sublevel set is contained in the corresponding C_S sublevel set. Monotonicity gives the same conclusion for C_D search. ∎

This reproduces the needed special case of established self-counting bounds, with the root explicitly counted. In particular, it avoids ambiguity about a zero-depth root in the earlier depth/probability notation.

**Corollary 3 (NLUS computation-tree specialization).** With the model above, the respective visit bounds are

\[
N_D\leq 1+(\ell+t)2^{\ell+b},
\]
\[
N_S\leq (2^{\ell+1}-1)+2^\ell\sum_{i=1}^t2^{b_i}
\leq 1+(\ell+t)2^{\ell+b}.
\]

**Derivation.** The root and ell program-bit nodes contribute 1+2+...+2^ell to C_S. Execution node i contributes 2^(ell+b_i). Apply Lemma 2 to this successful node. ∎

These are node-visit bounds for an alternative search. They do not tighten the unchanged gamma-coded scheduler's allocation theorem. Its candidate prior is 2^(-ell-b-|gamma(b+1)|); the tree's path mass is 2^(-ell-b). Calling the difference a speedup under an identical prior would be incorrect. C_D and C_S, however, use **exactly the same tree and path masses**, making their bounds directly comparable. A smaller upper bound alone does not imply fewer actual visits on every instance.

For a supplied fixed program, our reference also supports a conditional mass-one root. In that mode omit the program trie: the bounds become 1+t*2^b and 1+sum_i 2^b_i. This is not universal program search; neither code length nor program enumeration is charged in that mode.

## 4. A worked branch-placement control

Take a supplied VM program that performs a deterministic WRITE0 delay of a steps, executes b CHOOSE instructions, and then HALT plus empty-output verification. Every path accepts x="". Compare this with placing the same delay **after** the choices. Both have t=a+b+2 and uniform branch policy. The ordinary bound is 1+(a+b+2)2^b for either program.

| Quantity | Delay before choices | Delay after choices |
|---|---:|---:|
| C_S at any goal | a+4*2^b−1 | (a+4)*2^b−1 |
| Actual visits through first goal, either ordering | a+3*2^b | (a+3)*2^b |
| Generated VM transitions | a+4*2^b−2 | (a+4)*2^b−2 |
| Peak queued configurations | 2^b | 2^b |

The formulas include b=0. They follow by counting the layers: b binary layers contribute 2+4+...+2^b nodes, each post-branch unary layer contributes 2^b, and only the first final accepting node is visited. Every final accepting node has already been generated. The implementation checks these identities against measured counters.

For a=64 and b=6, the early-delay program has C_D=4,609, C_S=319, and 256 actual visits. The late-delay program has the same C_D, C_S=4,351, and 4,288 visits. Both orderings produce the **same** measured counts within each family: this illustrates a sharper bound and different tree structure, not a measured advantage of one ordering. Ordinary shared traversal already explains the retained prefix work.

## 5. Executable controls and costs

[`tree_search.py`](../tree_search.py) implements both orders on the existing VM, using exact integer priorities. It supplies choices on demand, retains separate configurations, and deep-copies state for every generated VM edge. It does not alter the archived staged scheduler or its prior. Equality verification is the only supported relation in this reference.

The validation driver [`tree_validation.py`](../tree_validation.py) records program-trie successes, exact family counts, finite-path differential checks, and source hashes in [`tree_results/validation.json`](../tree_results/validation.json). Reproduce with `python tree_validation.py`; this overwrites that study's outputs. The test suite additionally checks cutoff boundaries and a finite successful branch beside an infinite loop. These checks test implementation and formulas; they do not prove the theorem or certify novelty.

For N visits, binary branching gives at most 2N+1 generated nodes. Generated VM transitions and state-copy calls are reported separately from visits, as are parse calls, initializations, and peak frontier size. The latter counts queued nodes, **not bytes or total live objects**: while expanding a node there are also the current configuration and temporary copies. State sizes, integer bit operations, heap work, input copying, and parsing remain variable costs. There is no total-memory bound, no checkpoint-restoration theorem, no wall-time claim, and no comparison with a modern SAT solver.

## Sources and reading scope

- Laurent Orseau, Levi H. S. Lelis, Tor Lattimore, and Théophane Weber, [*Single-Agent Policy Tree Search With Guarantees*, arXiv:1811.10928v2](https://arxiv.org/html/1811.10928v2), §3, especially Theorem 3. This continuation inspected the algorithm and expansion proof.
- Laurent Orseau, Marcus Hutter, and Levi H. S. Lelis, [*Exponential Speedups by Rerooting Levin Tree Search*, arXiv:2412.05196v2](https://arxiv.org/html/2412.05196v2), 11 March 2025, §4, especially Lemma 5 and equations (4)–(6). These establish the comparator used here. We do not implement or claim to reproduce the paper's rerooting algorithm or its speedups.
- Ming Li, [*From Levin's Universal Search to Policy-Guided Tree Search*, Entropy 28(4), 434](https://www.mdpi.com/1099-4300/28/4/434), 13 April 2026. Metadata and §§1–4 were inspected as a literature guide; original theorem attribution above remains with the primary research papers.

This focused search closes off another proposed novelty route. A future claim about NLUS must exceed these comparators under an explicit shared cost model; this continuation supplies no such separation.

The subsequent [storage/reconstruction comparison](storage-baseline.md) makes the next comparator concrete: ordinary doubling-threshold DFS preserves an O(C) admitted-visit bound, but its explored path depth can be much larger than the winning goal's depth. That note prices configuration copies and a specified replay policy separately; it does not implement a total-memory cap.
