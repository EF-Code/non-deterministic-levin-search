# Workspace-restricted staged search

Status: elementary resource-accounting theorem, implemented guard, and reproducible controls. This is not an established original research contribution. The cap is a declared logical workspace limit, not a Python allocation or operating-system memory limit.

## Why one live candidate is insufficient

Let `p = (EMIT0, JUMP 0)` with an empty choice tape, and input x=1. Its candidate code has 13 bits. The initial input encoding occupies four tape positions. After Q executed transitions it has emitted ceil(Q/2) bits, so tape span plus output is exactly

\[
W(Q)=4+\lceil Q/2\rceil.
\]

If this candidate's allocation is reached at stage s>=13, Q=2^(s-13) transitions are available. Its workspace can therefore grow exponentially in s despite there being only one live candidate. This is a statement about an allocation, not an assertion that a particular full search necessarily reaches that stage without finding an earlier witness. At Q=65,536 the isolated allocation uses 32,772 workspace units. A count of live states or nonzero tape cells alone misses this output growth.

## Resource definition and implementation

Let a(x)=|gamma(|x|+1)|+|x|. During execution, let L and R be the leftmost and rightmost positions in the union of the initial input interval [0,a(x)-1] and all head positions visited so far. Let y be the buffered output. Define

\[
W=R-L+1+|y|.
\]

Visited zero cells count, and previously visited positions remain counted after a head retreat or an erasure. This monotone span measure deliberately differs from sparse nonzero-cell occupancy. For a successful candidate, its workspace requirement is the maximum W through verification. The current equality verifier reads immutable x and y and has only a comparison cursor; its cursor and duplicate output representation are separate interpreter overhead.

`WorkspaceGuard` predicts the next W from the current opcode and state before execution. LEFT/RIGHT may enlarge the span, EMIT0/EMIT1 enlarge output, and other instructions do not change W. A transition that would exceed the integer cap S is not executed, and that candidate attempt is discarded. The scheduler proceeds to the next candidate, restarting attempts as usual at later stages. No probability renormalization or prior change occurs. An oversized initial input ends search with `budget_exhausted / max_workspace_input`, before machine construction. Other resource limits and finite exhaustion remain inconclusive.

The guard is specific to the existing VM and its equality verifier. It does not bound arbitrary custom verifier allocations. A general verifier must expose and enforce its own workspace accounting before an analogous total-workspace claim can be made.

## Proposition: guarantee for feasible witnesses

Fix x and S>=a(x). Suppose a prefix-free candidate q of length ell accepts in t>=1 VM/verifier transitions, and its W never exceeds S. Under the guarded staged schedule, without intervening global limits:

1. Some verified witness is found by stage s*=ell+ceil(log2 t).
2. Fewer than 4·2^ell·t candidate transitions are executed before discovery.
3. Fewer than 4·2^ell·t guard checks are performed before discovery.
4. Every instantiated candidate obeys W<=S. Counting a guard check and a candidate transition as two separate logical events gives fewer than 8·2^ell·t events.

**Proof.** At every step of the target run, the guard admits exactly the same transition as unguarded execution, because the next configuration fits. Initialization also fits. Induction preserves the target's execution through verification. It receives at least t allocation at stage s*, unless an earlier candidate has already supplied a verified witness.

Each candidate of length j in stage s has quota A=2^(s-j). If no guard fails, it executes at most A transitions and performs the same number of guard checks. If a guard fails after e executed transitions, e<A and that attempt uses e+1<=A checks. Thus both the transition count and the guard-check count are separately bounded by assigned allocation. Prefix-freeness gives a total allocation of at most 2^s at each stage. Summing through s* gives at most 2^(s*+1)-1 < 4·2^ell·t for each count. Initial fit and pre-transition enforcement establish W<=S. Adding the two count bounds proves the event bound. QED.

The result is a direct restriction of the existing Kraft-allocation argument. It gives completeness relative to S-feasible candidates, not unrestricted completeness at fixed S. A workspace abort is not verifier rejection and is never an UNSAT certificate. The search may return a different feasible witness. The argument also applies to the deterministic encoded-pair backend with the shared grammar and guard.

## What the bound omits

A guard check is a declared logical event; its comparisons and integer arithmetic are not claimed constant-time on a bit-cost machine. Enumeration, parsing, program storage, input construction, scheduling, output copying, and interpreter bookkeeping remain separate costs. Program/choice descriptions up to stage s and stage statistics grow even at fixed S. Consequently this implementation does not have total memory bounded by S.

For perspective, an alternative dense-tape implementation could retain the candidate tape and output in O(S) bits, with O(s^2) additional bits sufficient for a parsed length-s program, counters, and the current implementation's retained stage summaries. This is an abstract representation observation, not a bound on Python RSS. The Python implementation uses dictionaries, sets, lists, objects, and arbitrary-precision integers. Its optional `tracemalloc` measurement remains descriptive, and no OS memory sandbox is installed.

For the equality relation, a successful run must retain |x| output bits, so S>=a(x)+|x| is necessary. A literal-output program achieves that workspace, so it is sufficient for existence of some feasible witness, although finite enumeration/time caps may still prevent discovery. This simple characterization is another reason these examples are controls rather than hard search benchmarks.

## Reproduction and observed results

```
python -m unittest discover -s tests -v
python workspace_experiments.py
python bounded_search.py --input 1 --max-stage 14 --max-workspace 5
```

The workspace milestone passed 32 tests; the full suite now has 38 after the path-compiler extension. The study regenerates [raw records](../workspace_results/results.json) and the [result table](../workspace_results/RESULTS.md). It covers:

- 4,760 differential cases from all valid candidate codes through length 14, three inputs, several caps, and both backends, with a 40-transition trace cap. The reference executes a step first and measures its resulting span/output independently of the guard's opcode prediction. There are 27,684 matching admitted transitions, 544 blocked transitions, and 1,700 excluded initial configurations, with zero mismatches.
- 44 bounded searches on four tiny equality inputs. Both backends agree; all eight uncapped runs preserve the archived logical counters and outcomes. Per-stage Kraft bounds, guard accounting, cap adherence, and successful-target transition bounds pass.
- 34 isolated output-loop allocations, pairing capped/uncapped runs for quotas 2^k, k=0,...,16. Cap 8 stops the loop after eight transitions and nine guard checks; the uncapped maximum reaches 32,772 workspace units.

For input 1, cap 5 finds the same witness after 869 executed transitions versus 896 without a cap, while aborting 18 candidate attempts. This is pruning under an explicit constraint, not a demonstrated wall-time speedup. Guard work is reported separately. Single wall-time observations are not used for performance claims. Existing VM and SAT study files remain historical measurements under their recorded source hashes; the new run records carry the revised source hashes.

## Focused prior-work check (30 November 2026)

This was a targeted check, not a systematic review or certification of novelty. Queries included “Levin universal search space bounded memory search OOPS Hutter”, “Levin tree search memory bounded space complexity”, “Levin search space bound”, and “universal search space-bounded”.

| Source inspected | Relevance and claim boundary |
|---|---|
| Schmidhuber, [OOPS: Near-Bias-Optimal Nonincremental Universal Search](https://people.idsia.ch/~juergen/oopsweb/node6.html), section 2.2 | Describes doubling/restarting LSEARCH, charging creation and testing, and storage-related tradeoffs in solver portfolios. Restarting and portfolio scheduling are prior art. Our transition-only bound is narrower than a fully charged runtime guarantee. |
| Orseau et al., [Single-Agent Policy Tree Search With Guarantees](https://arxiv.org/abs/1811.10928), abstract | Gives policy-guided enumeration and sampling algorithms with search guarantees. The abstract was inspected; it does not settle the novelty of the specific workspace restriction. |
| Orseau, Hutter, and Lelis, [Exponential Speedups by Rerooting Levin Tree Search](https://arxiv.org/abs/2412.05196), abstract, version 2 (2025) | Prior work on weighted search across decomposed subproblems. It blocks treating multiple weighted searches or decomposition alone as an originality claim. No rerooting theorem is reproduced here. |

The Scholarpedia universal-search page appeared in search results, but direct retrieval failed; it was not used as a read primary source. No absence-of-prior-art conclusion follows from these searches. The cap theorem is elementary from the existing schedule and should be presented as an implementation guarantee unless a deeper separation or tradeoff is established and reviewed.
