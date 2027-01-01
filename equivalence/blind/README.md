# The cost of hidden simulation boundaries in ranked search

[13-page research note](work.pdf) · [Source](work.tex) · [Scheduler](search.py) · [Lean lemmas](Hidden.lean) · [Previous score study](../note.pdf)

**What happens to actual work when a compiler hides the ends of its simulated steps?** This follow-up fixes the v3 two-error promise, lets each source edge take one or two physical steps, and charges every physical transition including replay. It provides separate written proofs and executable checks. Independent review and priority checks remain open. The published [v3 manuscript](https://doi.org/10.5281/zenodo.25863022) is unchanged.

Let B be the original threshold and δ the maximum number of extra steps on the winning path. A hidden step can dramatically increase the physical score. A searcher that delays counting earlier branches until they must be visible can still recover the original order of work for small delays.

| Saved states | Proposed least worst-case forward work |
|---|---|
| 0 | $\Theta(B^2\log B)$ |
| 1 | $\Theta(B^{3/2})$ |
| 2 or more | $\Theta(B^{5/4}+\sqrt B\min(\delta^2,B))$ |

The extra term becomes comparable to the original two-slot cost around $\delta=B^{3/8}$. One added step alone leaves the optimal work order unchanged. This answers a different question from measuring how the score changes.

## Try it

Run from the repository root on Python 3.12 with assertions enabled.

~~~python
from equivalence.skew import instance
from equivalence.blind.search import blind_phase, adaptive_phase
from snapshot_tradeoff import Simulator

tree = instance(32, 1, 1)
sim = Simulator(tree, 2, goal=len(tree)-1)
out = blind_phase(sim, 2145, padding=1)
assert out.found and sim.steps == 3663

sim = Simulator(tree, 2, goal=len(tree)-1)
trials = adaptive_phase(sim, 2145)
assert trials[-1][1].found
~~~

A phase starts at a fresh root. A hit leaves the simulator at an accepted terminal. A miss is inconclusive. The adaptive version knows the source threshold and tries successively larger padding allowances. Its guarantee depending on actual padding applies through the first hit. A complete miss pays for the unrestricted search.

## Validation checkpoints

1. **Coverage.** [Check code](check.py) and [archive](results.json) test 20,378 subdivisions. The bounded and adaptive phases each passed 181,122 marked trials across zero, one and two slots. These include repeated applications of the same source tree. The rejecting tests measured exact edge coverage.
2. **Cost lower bound.** Shifting one parent's window in the source and re-expanding its unary stem gives the identical physical tree. Because each leaf can be the sole qualifying mark in some origin, the rejecting transcript must inspect them all. At 64 parents and 64 children per parent the bounded phase covered all 4,096 child terminals in exactly the forced 288,864 steps. The doubled local-rank control covered 1,024. The adaptive version covered all 4,096 in 826,176 steps.
3. **Information.** A message may describe the hidden origin before the search. It cannot depend on which leaves are marked. Partitioning literal edge requirements confirmed the exact one-shift formula for 108 settings. For simultaneous shifts, [the advice checker](advice.py) tested a bucket scheme on 9,248 subsets at seven bit budgets and independently expanded and rescored 175 of those subsets. [Archived results](advice.json) also include a 495-subset covering example. The advice lower bound applies to general trees by restriction. The matching upper bound applies to this family.
4. **Formal checks.** Lean 4.19.0 with Std checked delayed visibility and rank counts, the local quota, the per-parent trimming lemma, integer message capacity and the tuple-count implication. The path-to-integer arguments, block packing, replay and asymptotic bounds remain written proofs. Check Section 3.2 for the treatment of late parents and Section 6 for the distinction between path padding and total padding.
5. **Prior work.** [Boyar et al.](https://doi.org/10.4230/LIPIcs.STACS.2015.116) already give the covering-design principle for asymmetric string guessing. Section 6.2 identifies the exact cost of using those designs for these NLUS trees. [Approximate membership](https://arxiv.org/abs/1304.1188) is another related setting with different error guarantees. These comparisons are a targeted literature check.

## Timed comparison

The [runner](timing.py) uses the previous 18 constructed separation examples, two slots, five shuffled repetitions, and the same physical trees and marks. The [raw archive](timing.json) includes elapsed times and snapshot operations. Rows sum case medians, including failures.

| Policy | Hits | Physical steps | Wall ms |
|---|---:|---:|---:|
| Native strict v3 | 0 | 24,771 | 97.14 |
| Local rank at twice the threshold | 7 | 28,311 | 46.90 |
| Bounded hidden timing | 18 | 28,398 | 45.22 |
| Adaptive hidden timing | 18 | 39,417 | 68.70 |
| v3 with known boundaries | 18 | 24,885 | 99.11 |

The new phase omits predecessor-duration queries. The labelled control uses the existing strict implementation and a Python wrapper. Differences in controller overhead affect timings. Construction and simulator initialization are excluded. Verification here is only a terminal flag lookup inside the timer. There is no separate mathematical verifier or fee for obtaining certified labels. This is a coverage experiment on constructed cases. It gives no general wall-time advantage. The earlier [bounded task benchmarks](../README.md) concern different algorithms.

## Reproduce

~~~sh
python -m equivalence.blind.check > /tmp/blind-check.json
cmp /tmp/blind-check.json equivalence/blind/results.json
python -m equivalence.blind.advice > /tmp/blind-advice.json
cmp /tmp/blind-advice.json equivalence/blind/advice.json
python -m equivalence.blind.timing > /tmp/blind-timing.json
lean equivalence/blind/Hidden.lean
python -m unittest discover -s tests
~~~

The first two archives are deterministic. Wall times vary. Build the PDF independently of the published paper.

~~~sh
cd equivalence/blind
export SOURCE_DATE_EPOCH=1798761600 FORCE_SOURCE_DATE=1
for pass in 1 2 3
do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode work.tex
done
~~~
