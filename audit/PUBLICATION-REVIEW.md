# Publication-readiness review

Reviewed baseline: [`653a12d`](https://github.com/EF-Code/non-deterministic-levin-search/commit/653a12d), after PR #5. Review date: 30 November 2026.

This is a Codex self-review of scope, cited definitions, and artifact provenance. It is not independent peer review, formal proof verification, a systematic literature review, or an arXiv acceptance assessment.

## Decision

The repository now supports a reproducible technical study of explicit-path search, with stated machine conventions and several elementary simulation/accounting results. It does **not yet establish an original complexity-theory contribution**. Additional compilers or tiny correctness examples would not, by themselves, change that assessment.

The smallest defensible present contribution is an executable reference and worked comparison of representations and cost conventions. Its value is reproducibility and explanation. Whether that warrants an expository or software-oriented publication requires external assessment; describing it accurately does not guarantee suitability for arXiv or any venue. An original-theory submission needs a clearly differentiated result. A performance submission needs a meaningful comparative finding under matched costs.

Recommendation: consolidate the technical report and obtain focused proof/novelty feedback before expanding implementation scope. Keep the public GitHub artifacts available. Do not claim that the NLUS name, the combination of known ideas, or passing tests establishes priority over a new mathematical result.

## Claim-by-claim assessment

| Claim | Current evidence | Publication assessment |
|---|---|---|
| Prefix-free candidate grammar and staged transition bound | General grammar/Kraft arguments in [research note](../docs/research-note.md); finite syntax and scheduler checks | Soundness argument available for the stated model; weighted restart search is established context [S1]. This is not a fully charged host-runtime theorem. |
| Exact correspondence with deterministic pair interpretation | Same encoded descriptions and transition semantics; [comparison proof](../docs/path-compilation.md) | Equality is built into the models. Useful clarification, not a separation or machine-independent invariance theorem. |
| Additive comparison with independently chosen deterministic Kt | Proposition 2 states compiler assumptions | Conditional. Computational universality and finite checks do not discharge those assumptions. |
| CHOOSE-free bytecode compiler | Explicit 2m(b+1)+1 instruction construction; successful time at most 2t−1; 1,310 bounded controls | Concrete implementation and model-specific bounds. Specialization is known [S2]; no lower bound on all deterministic encodings follows from this compiler's expansion. |
| Binary-TM simulation | [Construction](../docs/tm-simulation.md) and induction; 5,584 controls | Establishes the stated binary-table simulation. Computational universality additionally uses standard binary-TM model equivalence. Constants for this VM do not by themselves establish research novelty. |
| Workspace-restricted completeness and allocation | [Guard proof](../docs/workspace-bounds.md) and controls | Direct restriction of the existing schedule. Logical workspace excludes code and host storage. General memory-aware search is already studied [S1, S3]. |
| Branch replay/shared-prefix work identity | Finite double-counting proof and SAT instrumentation | Elementary accounting for fixed-order traversal. Ordinary DFS supplies the sharing mechanism. |
| SAT pilot ratios | 600 recorded runs and prior self-audit | Reproducible observations on small synthetic inputs. The portfolio has overhead against forward DFS; censored conditional ratios do not establish a general speedup. |
| Black-box 2^B query lower bound | All-zero adversary argument in the research note | Model-limited standard argument. It does not constrain algorithms exploiting program structure. |
| Relation to nKt/KNt | Primary-source definition check [S4, S5] | Relevant context, but notation and machine conventions must be pinned to the cited source. A relation with multiple valid witnesses is not automatically a single-string description measure. |

“Argument available” in this table means the repository contains a proof to inspect. This review is not a certification that no mathematical or implementation error remains. No reviewed source establishes that our exact implementation or constants have appeared before; conversely, failure to find an exact match does not establish originality.

## Corrections made in this review

1. The referenced revised version of *Avoiding Simplicity Is Complex* credits **Eric Allender and Holger Spakowski**, not Allender alone. The original version had one author; the manuscript now pins revision 2 rather than mixing original authorship with revised results [S4].
2. The consistent-output description is now tied to the actual nKt definition in [S5], rather than presented as a verbatim definition of every nKt/KNt convention. The older KNt formulation has its own machine/oracle conventions [S4]. No equivalence between these conventions is proved here.
3. Current and archived source versions are now separated explicitly. Re-running today's scripts can add counters or change recorded hashes even when old logical outcomes match. The [manifest](publication-manifest.json) pins each archived study to its original source commit.
4. The manuscript title and abstract now describe the full executable study rather than only the earliest SAT pilot. The claim remains a technical baseline.
5. Publication guidance now distinguishes the evidentiary needs of a theory claim from those of a performance claim. A theorem paper does not require SAT benchmarks merely because this repository includes them.

## Primary-source ledger

Only the passages listed below were inspected in this review; “checked” does not mean every proof in a paper was independently verified.

| ID | Source and version | Passage inspected / relevance |
|---|---|---|
| S1 | J. Schmidhuber, OOPS, [online §2.2](https://people.idsia.ch/~juergen/oopsweb/node6.html), 2004 | Method 2.1 and surrounding discussion: restart allocation, testing costs, and storage tradeoffs. Our transition metric omits costs included in that exposition's runtime convention. |
| S2 | N. D. Jones, C. K. Gomard, P. Sestoft, [author-hosted book overview](https://raspi.itu.dk/people/sestoft/pebook/pebook.html), 1993 book | Overview and bibliography: fixing part of a program's input is established specialization. No full-book review is claimed. |
| S3 | L. Orseau, L. H. S. Lelis, T. Lattimore, T. Weber, [LevinTS paper v2](https://arxiv.org/html/1811.10928v2), 2018 | §3, Theorem 3 and proof: policy-dependent expansion bound. §5 explicitly discusses memory costs and an iterative-deepening variant with a transposition table. “Memory-bounded universal search” alone is not a sufficiently differentiated novelty claim. |
| S4 | E. Allender and H. Spakowski, [TR10-055 revision 2 PDF](https://eccc.weizmann.ac.il/report/2010/055/revision/2/download/), 29 October 2010; [landing page](https://eccc.weizmann.ac.il/report/2010/055/) | Title page and §2, printed p. 4: this version uses KT with E- and NE-complete oracles as its Kt/KNt conventions. Authorship and version corrected. |
| S5 | H. Goldberg, J. Hu, Z. Lu, J. Lyu, I. C. Oliveira, [TR25-215 revision 1](https://eccc.weizmann.ac.il/report/2025/215/revision/1/download/), 9 February 2026 | Definitions 2.7–2.8, printed pp. 18–19: precise nondeterministic string-description convention. This supports the distinction from our explicit-path relation search. |
| S6 | L. Trevisan, [TR10-034](https://eccc.weizmann.ac.il/report/2010/034/), 7 March 2010 | Metadata and abstract: fully polynomial program-length slowdown would imply P=NP in the stated universal-search setting. No blanket impossibility claim about all specialized search is inferred. Full proof not reviewed here. |
| S7 | J. Hu, Z. Lu, I. C. Oliveira, [ICALP 2026 article 110](https://drops.dagstuhl.de/storage/00lipics/lipics-vol374-icalp2026/html/LIPIcs.ICALP.2026.110/LIPIcs.ICALP.2026.110.html) | Metadata, abstract, introductory statements, and selected §1.4 discussion. Confirms relevant coding/lower-bound research; it does not establish novelty of this project. Full proof not reviewed here. |

Direct PDF downloads into the execution environment failed with a server error; selected PDF passages were inspected through the web reader. No downloaded full-text corpus is included. This ledger records actual reading scope, not an exhaustive search.

## Limits that should remain explicit

- The gamma tape-length field is a property of the chosen standalone-code syntax. The resulting (b+1)^2 factor is not a proved lower bound for every branch-tree search formulation. A proposed improvement must be compared with existing policy/tree-search guarantees [S3].
- Preserving accepted traces and counting transitions does not establish machine-independent time/space optimality. Program storage and restoration costs matter when changing representation or retaining states.
- Equality examples test semantics. They do not demonstrate hard witness search, measure unrestricted complexity minima, or make the CLI a general relation-search tool.
- A short description with many successful branches, a shared prefix, or a cache is not automatically a new structural parameter. The advantage must survive comparison with standard traversal, pruning, specialization, and matched priors.
- No external expert has reviewed the proofs in this project session. Do not label automated self-checks as independent peer review.

## Reproducibility audit

`python verify_archives.py` checks all five recorded artifacts against their pinned Git snapshots and verifies all 20 declared source hashes, plus available input hashes. It is read-only and does not rerun the experiments. It requires the corresponding history, as present in a full clone. The manifest is an integrity/provenance record, not a claim that every undeclared environmental dependency was captured.

| Study | Source snapshot | Archived record |
|---|---|---|
| SAT pilot | `7cefae9b5d7cb0a56becc1254b9de4cac850a88b` | [metadata](../outputs/metadata.json) |
| Bounded VM | `2caf3d9448adc088693655e19df02760e4c594e0` | [results](../vm_results/results.json) |
| Binary-TM compiler | `2d2828fb2682e19fe0cab3c52fd56ec1ea52a53b` | [validation](../tm_results/validation.json) |
| Workspace cap | `e939497a4b440ffa3c30ca4dd55a3827e0313871` | [results](../workspace_results/results.json) |
| Path compiler | `920bb315816a48afad4953404e16740a254c965b` | [validation](../path_results/validation.json) |

For an exact source snapshot, create an isolated checkout and run that study's command, for example:

```
git worktree add --detach ../nlus-vm-reproduction 2caf3d9448adc088693655e19df02760e4c594e0
cd ../nlus-vm-reproduction
python vm_experiments.py
```

Commands and recorded Python versions are listed in the manifest. Wall time and allocation observations are machine-dependent. Re-running a generator overwrites its outputs in that checkout. Figures and manuscripts have separate build dependencies.

## Next research decision

For a technical/expository report, the next useful work is focused independent review and editorial consolidation: make definitions, cost conventions, and reproducible examples central, and present known principles as known. A useful reference artifact may be worth publishing without a breakthrough theorem, but its scholarly value and venue suitability cannot be established by this self-review.

For an original result, write a one-page comparison before adding another algorithm. It must identify the closest existing theorem, the exact altered assumption, a measurable or provable improvement, and a separating example under identical priors and accounting. One candidate question is the cost of checkpoint retention and restoration under a total storage budget. This is a question to investigate, not a claim that the problem is open: OOPS, tree-search, and checkpointing results may already cover it. Charge storage of descriptions and checkpoints and the work of copying/replaying them. If the claimed benefit disappears against an ordinary matched baseline, discard that novelty claim rather than add more favorable toy instances.

## Questions prepared for an external reviewer

1. Are the explicit-path and encoded-pair comparisons correct under the stated logical cost model, and which established result most directly subsumes them?
2. Does the CHOOSE-free compiler proof cover every control-flow and rejection case? Does any known specialization theorem give a sharper description bound with the same workspace convention?
3. Which known search result is the right comparator for the proposed storage/restoration question, including costs omitted by our current transition metric?
4. Is the executable comparison useful as a technical/expository artifact even if no original complexity result is claimed?

These questions are prepared for user-directed review. No reviewer was contacted and no manuscript was submitted by this audit.

## Follow-up, 1 December 2026

The [consumed-path comparison](../docs/semantic-paths.md) corrects the blanket necessity claim for a branch-length field and derives a sharper computation-tree bound from established results. Its source ledger adds Orseau, Hutter, and Lelis (2025), whose slenderness cost already captures the proposed branch-placement refinement. Executable controls accompany the specialization. This strengthens the technical baseline but does not change the novelty assessment above. The five-study manifest remains a record of the earlier reviewed baseline; the new tree study has its own source hashes.

The [storage/reconstruction baseline](../docs/storage-baseline.md) subsequently compares the proposed storage direction with iterative deepening and IBEX. It derives elementary visit/child-attempt bounds, distinguishes explored depth from goal depth, and records abstract finite-tree checks. These are not byte-memory measurements, a new VM scheduler, or an independent proof review. No original storage tradeoff is claimed.

The [static checkpoint continuation](../docs/checkpoints.md) then fixes an independent-build, reset-per-request comparison class with an exact exhaustive selector. Its cost objective has a familiar submodular structure, and its literature ledger includes materialization and prefix-reuse research. The controls use synthetic state/cost profiles and a declared fixed-storage reserve; neither realized VM costs nor full executor memory are verified. It is an offline reference benchmark, not a first-witness-search improvement or a new publication-readiness claim.
