# Audit of the initial NLUS release

Audited baseline: `7cefae9b5d7cb0a56becc1254b9de4cac850a88b` (2026-11-29).
Audit revision: 2026-11-30.

This is a Codex self-audit with executable checks, not independent human peer review, a formal proof-assistant verification, or an exhaustive novelty review.

## Outcome

The archived numerical findings reproduced. No false SAT result, false UNSAT result, or deterministic replay mismatch was found in the checked dataset. The present contribution remains an exploratory simulation pilot; it does not implement universal program enumeration or demonstrate a new complexity advantage.

`python audit_pilot.py` preserves all original raw inputs, outcomes, counts, and wall times. It checks source/input hashes, reconstructs every generated instance, requires the complete unique instance/method matrix, reruns all 600 searches, and compares statuses, counts, and witnesses exactly. A separate total-assignment evaluator validates all 421 returned SAT witnesses. All 30 input IDs reported UNSAT are exhaustively checked; these include repeated copies of trivial empty-clause formulas, not 30 hard or independent UNSAT instances. There are 150 UNSAT run records, 421 SAT run records, and 29 censored records.

The original 375 small-instance solver checks and 120 separate instrumentation checks were rerun successfully. Eight new regression test methods cover analysis censoring, alternate caps/sample sizes, malformed run matrices, exact-boundary scheduling, invalid candidate codes, and stage bounds; the last includes 64 target runtimes with divergent competitors. Tests support the implementation checks, not mathematical novelty.

The planted completion counts remain 17, 24, 30, 30, 30 for padded replay, prefix-skip replay, forward DFS, reverse DFS, and the finite portfolio. The paired replay/shared median remains 3.9158585942621467 over 24 jointly completed instances. The portfolio/shared median remains 1.4999850133502477 over all 30 planted instances.

## Findings and disposition

| ID | Finding | Impact and disposition |
|---|---|---|
| A1 | The fractional-share search argument did not construct an effective enumeration/scheduler or count its overhead. Prefix-freeness alone is insufficient. | High for a universal algorithm claim. Replaced by an explicit gamma-coded candidate language and restart-by-stage schedule, with a proved simulated-transition bound and separately stated overhead. Added a finite executable scheduler reference. The full VM remains a specified next implementation. |
| A2 | The additive Kt comparison depended on unspecified compiler and simulation conventions. | High for an unconditional equivalence claim. Stated sufficient length and runtime assumptions explicitly. General polynomial simulation only supports a weaker score comparison. The pilot does not validate machine compilers. |
| A3 | The research-note abstract still conflated uncharged relation-witness search with consistent-output string nKt, despite a qualification later in the note. | High for the literature mapping. Corrected the abstract. Different valid witnesses across branches do not meet the single-output compression requirement. |
| A4 | analyze.py hard-coded budget 200,000 and denominator 30, and included censored runs in its scatter plot. | Medium, latent for alternate runs. The published default scatter happened to contain only completed runs. Now metadata drives bounds and counts, paired plots exclude censored outcomes, empty paired groups report n/a, and duplicate/incomplete records are rejected. Regression tests cover these cases. |
| A5 | The pilot detects termination on a resumption after its last counted event. A root rejection needing one event is censored at cap=1 and reported UNSAT at cap=2. | Disclosed conservative boundary convention, not a false result. Kept the frozen runner and data unchanged. Completion curves now use work+1 to match the runner threshold. The new scheduler reference charges terminal transitions and detects completion at the exact allocation boundary. |
| A6 | The README called the timing whole-run, although run() starts its clock after generator construction and stops before g.close(). | Medium for timing interpretation. Corrected coverage in README/manuscript. No comparative runtime or significance claim is supported by a single observation per cell. |
| A7 | “Independent accounting checks” could be read as independent review. The second instrumentation routine is separate code developed in the same session. | Documentation correction: use “separate instrumentation checks”; retain explicit pending independent review. |
| A8 | A previous suggested memory research direction assumed DFS sharing might retain the whole tree. | Corrected premise: the current DFS retains O(n) search state, excluding input; two suspended solvers retain two stacks. Any memory question needs an explicit storage object and reconstruction cost. |
| A9 | The black-box lower-bound proof did not explicitly choose the all-negative answer transcript. | Added that adversarial transcript. The bound concerns oracle queries only and is not an unrestricted SAT or Turing-time lower bound. |

## Mathematical review

The manuscript's local cost identity is valid for the completed portion of a fixed-order finite DFS traversal, stopping at the first accepting leaf or full exhaustion. It assumes positive deterministic node-check costs and no cross-replay caching. Each visited node lies on a visited terminal path, so its multiplicity is between one and the number of terminal leaves. The argument does not compare arbitrary budget-truncated traversals, different branch orders, wall time, or allocation costs. The identity is elementary and no novelty is asserted.

The relation search is a semidecision procedure in the unbounded setting: checking candidate witnesses provides sound acceptance but not a general negative certificate. Finite pilot programs can report UNSAT only because each is a known complete finite assignment search. The proposed universal interpreter must not transfer that behavior to arbitrary program enumeration.

## Remaining limits

- The two-program prior is selected by hand. No full interpreter, all-program search experiment, measured description compiler, or new universal optimality result is present.
- Only 30 planted instances, small sizes, correlated/repeated controls, and synthetically planted satisfiable formulas are used. The ratios conditional on completion are not overall speedups.
- The same evaluator is intentionally shared across methods; correctness checks cannot rule out every correlated error. The audit's additional total evaluator reduces this concern for the archived instances only.
- The pilot's validation uses Python assert; run without `-O`. Its CLI does not validate nonpositive cap/seed settings. The frozen source is retained to preserve its recorded hash; these are known unsupported inputs. The audit rejects optimized mode.
- A supplied validation log path was ignored by Git. The validation document now describes the build without referring readers to an absent artifact.
- References were checked for relevance using the sources already consulted in this research session. No exhaustive search establishes novelty, and no expert has reviewed the proofs.

## Decision

Keep the numerical findings and pilot label. Correct the formal claims and analysis tooling. Proceed to the bounded interpreter specified in `docs/interpreter-spec.md`, beginning from the executable finite staged scheduler. Require an equal-prior deterministic encoded-pair comparison before pursuing any claimed advantage. Do not expand the current pilot into an arXiv originality claim on the strength of additional toy benchmarks alone.
