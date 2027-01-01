# Non-deterministic Levin Universal Search (NLUS)

**[Read v3 on GitHub](manuscript.pdf)** · [Source and revision notes](paper/README.md) · [Zenodo v2](https://doi.org/10.5281/zenodo.25516620) · [Archived versions](https://doi.org/10.5281/zenodo.25407331)

**How much work does it take to find a verified witness when the searcher has to choose both a branch and a time cutoff?** NLUS schedules prefix programs and supplies their nondeterministic choices as they run. A predictor suggests one direction at each fork. The searcher can save a limited number of configurations or reconstruct a path by replaying it.

The [v3 working manuscript](manuscript.pdf) studies ranked search. At threshold 16 with one prediction error and one snapshot, a supplied cutoff needs at most 32 forward steps. Covering every witness admitted by some cutoff takes exactly 43 in the worst case. With two errors, later branches can begin at shallower depths. Section 6 gives the proposed tight bounds. Appendix A strengthens the earlier replay converse.

## Start with one question

| Goal | Read | Run from the repository root |
| --- | --- | --- |
| Find a verified witness when the program and choices are unknown | [Main paper](manuscript.pdf), Sections 2 and 7 | <code>python snapshot_segments.py</code> |
| Measure how a predictor changes the cost of unknown choices | [Working note](docs/guided-search.pdf) and [468 VM runs](docs/guided-search.md) | <code>python guided_study.py &gt; guided-local.csv</code> |
| Find a witness when earlier predictions lead to slow or looping runs | [Runtime bounds](docs/ranked.pdf) and [VM and SAT studies](docs/ranked.md) | <code>python ranked_vm.py &gt; ranked-vm-local.csv</code> |
| Measure the cost of replay and of choosing a time cutoff | [Snapshot threshold and best-horizon bound](docs/ranked-snapshots.pdf) and [finite checks and VM study](docs/ranked-snapshots.md) | <code>python -m audit.best_horizon</code> |
| Compare hyperbolic dovetailing with one-slot NLUS | [Fixed and adaptive product schedules](docs/hyperbolic.md) | <code>python -m audit.hyperbolic</code> |
| Cover all time cutoffs with up to two prediction errors | [Proof](docs/two-errors.pdf) and [VM comparison](docs/two-errors.md) | <code>python -m audit.cutoff_frontier</code> |
| Check which parts of the cutoff bound have precedents | [Hyperbolic dovetailing, ranked search and recent work from AI labs](docs/ranked-prior-art.md) | [Literature search record](docs/ranked-literature-search.md) |
| Check the weighted replay converse | [Appendix A](manuscript.pdf) and [exact results](audit/v3-replay.json) | <code>python -m audit.v3_replay</code> |

## Companion studies

The offline planner receives a complete tree to cover. Nodus compares ways to evaluate a fixed menu of compression candidates. These are separate objectives from online first-witness search.

| Goal | Read | Run from the repository root |
| --- | --- | --- |
| Run every branch of a known tree at minimum forward cost | [Six-page working note](replay/note.pdf) and [planner guide](replay/README.md) | <code>python -m replay replay/example.json --slots 1</code> |
| Plan replay when saving and restoring cost time | [Five-page proof and counterexample](replay/charges.pdf) and [SQLite trial](replay/charges.md#sqlite-migration-test) | <code>python -m audit.order_gap</code> |
| Bound the cost of preserving depth-first order | [Sharp ratio paper](replay/ratio.pdf) and [reproduction guide](replay/ratio.md) | <code>python -m audit.order_ratio</code> |
| Compare admission thresholds with total compression work | [NLUS–Nodus study and measurements](docs/nlus-nodus.md) | <code>python -m audit.verify_segments</code> |
| Challenge the offline result with a different solver | [Independent review checklist](replay/README.md#independent-review) | <code>python -m audit.verify_replay</code> |

**How much can depth-first order cost?** For a known tree with a uniform positive save fee, the [six-page working paper](replay/ratio.pdf) derives a worst-case factor of **1.5** for any fixed positive number of slots. Its converter preserved optimal cost in all 48 [modeled notebook trace configurations](replay/ratio.md#when-preserving-order-costs-nothing). Independent mathematical review and historical priority remain open.

The [SQLite benchmark](replay/charges.md#sqlite-migration-test) found that accounting for file copies helped automatic planning, though a fixed manual choice was slightly faster. In the [PNG trial](replay/README.md#lossless-png-trial), a cheap greedy control matched the best restricted output on all 24 images. These trials address execution costs and have different objectives from the order theorem.

The [earlier manuscript](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/manuscript.pdf) retains the detailed investigations of compressed state histories, hidden marks, deadlines and advice. [Prior-work audit](docs/snapshot-prior-art.md)

## Papers, code and earlier studies

- [Ranked search with limited snapshots and unknown time cutoffs (v3 PDF)](manuscript.pdf), [standalone source bundle](paper/nlus-source.tar.gz), and [metadata and build instructions](paper/README.md)
- [Scheduling programs by the positions of choices](docs/snapshot-prior-art.md#scheduling-programs-by-the-positions-of-choices), with a [working NLUS scheduler](snapshot_segments.py) and [small-tree audit](audit/verify_segments.py)
- [Definitions and theoretical baseline](docs/research-note.md)
- [Consumed paths and known computation-tree bounds](docs/semantic-paths.md), with [executable controls](tree_results/RESULTS.md)
- [Storage and reconstruction research baseline](docs/storage-baseline.md), with [finite counting checks](audit/storage-baseline-checks.json)
- [Fixed-snapshot replay theorem, proof and prior-work comparison](docs/snapshot-tradeoff.md), with an [executable finite experiment](snapshot_tradeoff.py)
- [How word length affects replay and the value of one extra word](docs/snapshot-prior-art.md#logarithmic-words-and-packed-undo-records), with a [packed undo experiment](snapshot_packed.py)
- [The exact savings exponent in the word oracle](docs/snapshot-prior-art.md#the-savings-exponent-at-fixed-word-width-ratio) and [rollback schedules by depth](snapshot_depth_log.py)
- [Static checkpoint cost model](docs/checkpoints.md), with [exact offline controls](checkpoint_results/RESULTS.md)
- [Publication-readiness review](audit/PUBLICATION-REVIEW.md) and [pinned study snapshots](audit/publication-manifest.json)
- [Pilot results](outputs/RESULTS.md), [paired comparisons](outputs/PAIRED.md), and [validation record](outputs/VALIDATION.md)
- [Raw runs and witnesses](outputs/runs.csv), [input formulas](outputs/instances.json), and [reproducibility metadata](outputs/metadata.json)
- [Bounded interpreter specification](docs/interpreter-spec.md), [control-study results](vm_results/RESULTS.md), and [raw VM measurements](vm_results/results.json)

## Earlier SAT pilot

The pilot contains 600 runs across 120 small SAT instances, with 375 correctness checks and 120 separate instrumentation checks. Under a budget of 200,000 counted work units, shared DFS completed all 30 planted 3SAT instances; prefix-skip replay completed 24. On those 24 jointly completed cases, the median replay/shared work ratio was 3.916. The finite NLUS portfolio completed all 30, but used a median 1.500 times the work of forward DFS. These are logical operation counts, not wall-time speedups.

![Pilot completion curves and portfolio work comparison](outputs/pilot.png)

The SAT pilot is a finite, deterministic simulation study supporting development of NLUS. Its two-program portfolio is an explicit finite approximation to prior-weighted scheduling. A separate bounded interpreter now enumerates actual program and choice-tape codes under staged budgets. Neither implementation demonstrates a new complexity class or implements an NTM as physical parallel hardware.

## Bounded interpreter

`vm.py` defines a binary work-tape machine, explicit branch tapes, and a prefix-free program/candidate grammar. `bounded_search.py` enumerates raw codes and allocates verified execution by code length. `compiled_baseline.py` separately evaluates the same encoded pairs as deterministic programs, using identical code lengths and budgets. Verification consumes the allocation; finite exhaustion is always inconclusive.

The equality-relation control study checks all 32,767 raw strings through length 14 and compares 510 paired traces, with zero mismatches across 3,202 transitions. All eight bounded searches agree in their deterministic statistics and outcomes. These tiny examples validate semantics and accounting; they are not a SAT benchmark or a speedup result. The binary-Turing-machine simulation below supplies a computational expressiveness argument. Substantive research novelty remains outstanding.

```
python -m unittest discover -s tests -v
python vm_experiments.py
python bounded_search.py --input 1 --max-stage 14 --backend branch --measure-memory
python bounded_search.py --input 1 --max-stage 14 --backend compiled --measure-memory
```

These commands need only Python 3.10+. The study script overwrites `vm_results/`; deterministic counts reproduce, while instrumented time and peak Python allocations may vary. See the specification for accounting boundaries and shared components in the comparison.

## Binary-Turing-machine simulation

A [constructive simulation theorem](docs/tm-simulation.md) and `tm_compiler.py` translate binary single-tape transition tables into the VM. An n-state source machine needs at most 9n+1 instructions; each source step uses at most five VM transitions. Halting and verification add 1+v transitions. This establishes computational universality using the standard binary-TM model equivalence, but does not establish the stronger description-length assumptions needed for Levin-complexity equivalence.

The [validation record](tm_results/validation.json) covers 5,584 runs, comparing 44,584 source steps with 191,989 compiled steps at corresponding state boundaries, with zero mismatches. Reproduce it with `python tm_validation.py`. These are baseline correctness results, not a new complexity advantage.

## Workspace-restricted search

The [workspace theorem and prior-work check](docs/workspace-bounds.md) address a concrete limitation: one live candidate can still grow a large output buffer. `--max-workspace S` caps visited tape span plus output bits before each transition. For a successful candidate that fits S, the usual transition bound is preserved; guard checks have their own bound. This is not an operating-system memory limit or a new optimality claim.

[Reproducible controls](workspace_results/RESULTS.md) cover 4,760 differential cases and 44 bounded searches, with zero mismatches. Run `python workspace_experiments.py` or try `python bounded_search.py --input 1 --max-workspace 5`. Archived uncapped logical counts remain reproducible; new records add guard and workspace counters.

## Compiling explicit paths

The [path-compilation note](docs/path-compilation.md) separates exact correspondence with the deterministic pair interpreter from compilation into CHOOSE-free VM bytecode. `path_compiler.py` embeds each finite choice tape into program control flow. Successful execution takes at most 2t−1 transitions and preserves logical workspace, with an explicit bound on code growth. This yields a weaker unconditional score comparison within this VM; the stronger additive description-overhead claim remains conditional.

[Compiler controls](path_results/RESULTS.md) cover 1,310 bounded cases with zero mismatches and seven branch-dependent successful examples. Reproduce with `python path_validation.py`. Specialization is established prior art; this supplies a precise baseline, not a novelty claim.

## Consumed paths and computation trees

The [computation-tree comparison](docs/semantic-paths.md) sharpens the theoretical baseline: successfully consumed choice tapes are prefix-free for a fixed input and program. The gamma length field is needed by our chosen all-tapes syntax, not intrinsically by nondeterministic search. A program-bit trie followed by execution admits known Levin and slenderness bounds without that field. The latter accounts for when branches occur and is explicitly attributed to Orseau, Hutter, and Lelis (2025).

`tree_search.py` supplies both known orderings on the same tree and prior. [Controls](tree_results/RESULTS.md) cover 6 program-enumeration runs, 64 exact-count family runs, and 672 bounded differential runs, with zero mismatches. In one example a bound tightens from 4,609 to 319 visits, with 256 measured visits; both orderings do the same work there. This is a tighter guarantee, not an observed speedup. State copies and frontier sizes are counted separately; no total-memory or wall-time bound is established. Reproduce with `python tree_validation.py`.

## Static checkpoint cost model

The [checkpoint model](docs/checkpoints.md) specifies a restricted offline reconstruction workload, charging independent checkpoint construction, payload copies, edge execution, and identifiers. Storage reserves include temporary states and a declared fixed reserve for descriptions and control. `checkpoint_model.py` exhaustively selects the best feasible static checkpoint set, including the option to retain none. This is not a dynamic search scheduler or a verified memory cap for the VM.

[Controls](checkpoint_results/RESULTS.md) show why both setup cost and restore size matter: one checkpoint increases modeled work from 14 to 18 for a single request, but reduces it from 140 to 54 for ten repeats. A deeper checkpoint can cost more to restore than a shallower one. These are abstract modeled costs, not measured speedups. Reproduce with `python checkpoint_validation.py`. The study checks 1,290 checkpoint sets on 104 inputs, with zero mismatches against a separate event walker. The v3 verification run passed 178 repository tests.

The net-benefit objective has a standard submodular form and is not claimed novel. The [serialized VM experiment](checkpoint_results/VM-PROFILES.md) supplies measured payload lengths and replay counts for four workloads. Run `python vm_checkpoint_study.py` to reproduce the plans, outcomes and timings.

The [first-witness experiment](checkpoint_results/FIRST-WITNESS.md) stops on verified acceptance and compares root replay, one saved prefix and ordinary DFS across every witness rank in a four-choice program. Reproduce with `python first_witness_study.py`.

## Reproducing the earlier pilot

For the manuscript, see [v3 build and verification](paper/README.md). The pilot below is a separate historical experiment.

The [next research comparison](docs/storage-baseline.md) derives the conventional doubling-DFS bound (fewer than 4C admitted visits), states the configuration-size and reconstruction costs it excludes, and gives a counterexample to bounding DFS storage by the winning goal's depth. Its abstract checker covers 539 finite tree shapes and 8,952 goal/ordering cases: run `python storage_baseline_checks.py`. This is a research baseline, not a new storage-bounded VM implementation or a memory benchmark.

Use Python 3.10 or newer. Run from this directory; install the optional plotting dependency before generating figures:

```
python experiment.py --cap 200000 --seeds 10
python validate_accounting.py
python -m pip install -r requirements-figures.txt
python analyze.py
```

The experiment uses Python's standard library. The figure script requires matplotlib (executed with Python version recorded in outputs/metadata.json and matplotlib 3.10.8). Re-running overwrites outputs. Logical operation counts are deterministic; wall time depends on the machine.

## Design

120 instances: four families, n = 8, 12, 16, and seeds 0–9. Families are planted 3SAT with round(4.2 n) clauses, unique solutions encoded by unit clauses, immediate rejection by an empty clause, and tautologies. Planted formulas are conditional samples known to be satisfiable, not uniform random 3SAT. Identical root-rejection and tautology cases repeat across seeds; the 30 rows in these families are not 30 independent random instances. All formulas are exported.

Each candidate program branches on Boolean values, checking whether any clause has already become false. Work counts one partial-state visit and one unit for each literal examined. Allocation, integer arithmetic, Python stack handling, final witness checking, and tape decoding are not counted in this logical measure. Recorded timing covers the search loop and final witness verification, including execution-time allocation and tape decoding. It excludes initial generator construction and final generator cleanup. There is only one timing observation per cell.

Methods:

- Padded replay: simulate every length-n choice tape from the root, even if a shorter prefix suffices for rejection. This intentionally weak baseline reveals padding waste.
- Prefix-skip replay: skip all tapes extending a rejected prefix; replay ancestors on each new terminal path. This controls for padding waste.
- Shared DFS: retain the prefix stack. This is ordinary backtracking without unit propagation or clause learning.
- Reverse DFS: identical algorithm with reversed variable order.
- Finite NLUS portfolio: retain both DFS states and allocate events in a 2:1 ratio, corresponding to declared prefix codes `0` and `10`. These are chosen priors in a finite dictionary, not actual source-code description lengths. Either solver can certify satisfiability or finite exhaustive UNSAT.

The cutoff is 200,000 counted work units. A run completing exactly at the boundary may conservatively be recorded as budget exhausted because termination is detected on the next generator resumption. Exhausted runs never count as UNSAT. Each returned witness is checked by a separate total-assignment verifier. Exhaustive small-instance checks compare all five methods with brute force; the accounting script checks work predictions independently.

## What the pilot supports

The results demonstrate repeated work from branch replay, the benefit of retaining prefixes, and the possible overhead of a finite prior-weighted solver portfolio. They do not demonstrate an advantage over ordinary backtracking or modern SAT solvers. Paired comparisons exclude censored runs and are labelled accordingly. Completion curves include every planted instance.

## Publication status

Emmanuel Francis released [v1](https://doi.org/10.5281/zenodo.25407332) on 19 December 2026 and [v2](https://doi.org/10.5281/zenodo.25516620) on 22 December 2026. [V3](manuscript.pdf) is the GitHub working revision of 1 January 2027. Its source archive and release notes are in [paper/](paper/README.md). Independent proof review and historical priority remain open.

The [earlier publication review](audit/PUBLICATION-REVIEW.md) assesses the pilot and predates these results.

Artifacts: raw runs and witnesses (`outputs/runs.csv`), all inputs (`outputs/instances.json`), reproducibility hashes (`outputs/metadata.json`), censored-aware summaries, paired ratios, and PDF/PNG figures.

## Pilot audit

The [self-audit](audit/AUDIT.md) reproduced all 600 recorded runs without changing the archived data. Read the [machine-readable checks](audit/pilot-checks.json). The historical audit proposed the bounded interpreter now implemented above; `scheduler_spec.py` remains the separate finite-pool scheduling reference.

```
python audit_pilot.py
python -m unittest discover -s tests -v
```

The [snapshot verifier](verify_archives.py) checks the five archived studies and 20 declared source hashes without overwriting data: run `python verify_archives.py`. Use the pinned commits for exact historical source reproduction.

Run validation without Python's `-O` flag. `analyze.py` accepts `--data-dir` and `--output-dir`, reads the cap from metadata, and plots only jointly completed pairs. Plotting partial completion curves follows the archived runner's work+1 termination-detection threshold. Independent expert review remains pending.

## Related work

- [The Program-Enumeration Bottleneck in Average-Case Complexity Theory](https://eccc.weizmann.ac.il/report/2010/034/) (Trevisan, 2010)
- [Avoiding Simplicity Is Complex](https://eccc.weizmann.ac.il/report/2010/055/) (Allender and Spakowski, ECCC TR10-055 revision 2, 2010)
- [Single-Agent Policy Tree Search With Guarantees](https://arxiv.org/abs/1811.10928) (Orseau et al., 2018)
- [Levin Tree Search with Context Models](https://www.ijcai.org/proceedings/2023/624) (Orseau, Hutter, and Lelis, 2023)
- [Exponential Speedups by Rerooting Levin Tree Search](https://arxiv.org/html/2412.05196v2) (Orseau, Hutter, and Lelis, 2025 version; source of the slenderness bound used here)
- [Synergies Between Complexity Theory and Nondeterministic Kolmogorov Complexity](https://eccc.weizmann.ac.il/report/2025/215/) (Goldberg et al., 2025/2026)

## Feedback and provenance

Issues with counterexamples, reproducibility failures, and relevant prior work are welcome. Report the commit, command, Python version, and instance ID where applicable. The initial manuscript and implementation were developed with OpenAI Codex assistance; the validation record describes automated checks, and independent expert review remains pending. See [citation guidance](CITATION.md).
