# When equivalent programs change the cost of ranked search

[Working note, 21 pages](note.pdf) · [LaTeX](note.tex) · [Lean results](Certificates.lean) · [All measurements](data/)

This is a separate AI-assisted investigation after [NLUS v3](https://doi.org/10.5281/zenodo.25863022). The reference implementation and manuscript are frozen at [7ac1762](https://github.com/EF-Code/non-deterministic-levin-search/tree/7ac1762846acf07c10d882e08d809283c70c92e9). The working note has not received independent review. Priority is open.

## Main result to scrutinize

Two machines can visit the same forks in the same order and return identical witnesses while their scores under the strict v3 unknown-cutoff rule diverge. Suppose every edge takes one or two steps after translation, with no new decisions or observations. Let the winning path incur at most one extra step. Among paths of original score at most B with at most h errors, the largest translated score has order

$$B^{2-2^{-(h-1)}} \qquad (h\ge 2\text{ fixed}).$$

It is linear for at most one error. Section 3 of the note gives the full dependence on the padding budget. The key is how many earlier runs can still branch when the source witness finishes. A long earlier run can make every newly visible rank expensive. This is a claim about the score defining phase coverage. The work required by the best possible searcher is a separate question.

* [skew.py](skew.py) runs the unchanged two-slot scheduler. At threshold 2,145 it hits the source, misses the padded target, and hits the target through a logical clock in 3,633 physical steps.
* [frontier.py](frontier.py) tests the general construction. At three errors one extra step can expose 4,096 additional predecessors. [deeper.py](deeper.py) tests the unrestricted-padding limit.
* A costed translation can expose the original scheduler observations at certified block boundaries. A halting equivalence alone provides no such guarantee. A class can take the mass of each distinct original description once. The same proof found twice earns no additional quota.
* [residual.py](residual.py) uses exact integer ledgers. The incremental mass is the forced union outside already established facts. A weak cap generally requires strict excess. Equality can suffice with a guaranteed positive tail, including a finite list of exact programs on an infinite prefix-free domain. An inconsistent base is reported separately.

## Research checkpoints

| Checkpoint | Outcome and limitation |
|---|---|
| Source review | Read v3 alongside the strict phase, segment fallback and independent leaf scoring code. Matched the step shared by adjacent runs. Clipping at a witness's own depth is essential. |
| Bounded substrate reproductions | [Pinned run](data/substrates.json) reproduced all nine Goldbach checkpoints and three gzip answer lines. Shorter table descriptions did not consistently run faster. No upstream proof rebuild, physical simulation or halting oracle. |
| Finite mass audit | [Explicit world enumeration](data/residual.json) agreed on 2,359,296 decisions including 1,789,952 inconsistent bases. The earlier 192,456-decision generator was unavailable. This is a new sweep. |
| Small shapes and separating examples | [60,374 comparisons](data/transport.json) showed no increase beyond twice the original score. [18 targeted pairs](data/skew.json) all missed at the source threshold on the native clock and succeeded with logical clocks. |
| Formalization | Lean 4.19.0 checked residual exclusion, exact feasibility under implications, the fixed-representative quota test, numeric distortion and the ancestor recurrence. The tree-to-arithmetic arguments and asymptotic constructions have written proofs. |
| Pilot and main trials | After a pilot exposed the importance of skipping short phases, added length-aware ranked controls. Ran 36 bounded cases across three menus, eleven policies, two caps and three shuffled repetitions. [Small](data/summary-8192.json) and [large](data/summary-32768.json) results retain misses. |
| Follow-up | [Repeated canonical control](data/controls.csv) gives every slot the same fast code that pooling uses, free of validation cost. It still repeats work. The experiment was chosen after the first results. |
| General theorem | [20 full binary examples](data/deeper.json) and [98 variable-width examples](data/frontier.json) check score formulas. Review the suffix bound in Section 3.1 and the transition between the two regimes in Section 3.4 first. |

## What the benchmark supports

Under a cap of 32,768 work units per instance on the deliberately skewed eight-code menu, ranked v3 found 22 of 25 feasible cases in 588,825 total units. Pooling found all 25 in 459,339. The repeated canonical control found 22 using 579,096. Length-aware explicit Levin found all 25 using only 380,533 units. The trials do not establish a general speed advantage. All eleven infeasible instances were misses for every policy. Search never reports unsatisfiability.

The complete [main](bench.py) and [follow-up](control.py) runners time every trial with perf_counter_ns. The CSV fields wall_ns, plan_ns and verify_ns denote elapsed, initialization including allocation, and cumulative verifier time. The note sums per-case medians across the three repetitions. Timings vary by machine and instrumentation. Checks, predictions, saves, stage, witness and proof charges are recorded. The four slash-separated allocations are actual work for masks 0, 255, 85 and 170. Their sum plus proof equals steps. Source menu entries have distinct fixed dictionary indices. A padded step costs one unit even on a logical clock. A verification costs one abstract unit regardless of elapsed time. Save/restore charges enter elapsed time only.

## Reproduce

From the repository root use Python 3.12 with assertions enabled. The finite checks and search benchmarks need only the standard library and the existing repository. The first command checks the archived records, reruns each distinct trial once, compares every deterministic counter and witness, and regenerates the mass and tree checks in memory. Omit --replay to skip rerunning search. The next commands are independent.

~~~sh
python -m equivalence.check --replay
python -m unittest discover -s tests
lean equivalence/Certificates.lean
python -m equivalence.bench /tmp/trials-8192.csv 8192 > /tmp/summary-8192.json
python -m equivalence.bench /tmp/trials-32768.csv 32768 > /tmp/summary-32768.json
python -m equivalence.control /tmp/controls.csv
~~~

To reproduce the substrate checks separately, inspect the pinned upstream sources before running. The gzip test imports upstream Python code. It bounds the direct simulation and each in-memory output. Use clean, separate checkouts.

~~~sh
git clone https://github.com/google-deepmind/cryptids.git /tmp/cryptids
git -C /tmp/cryptids checkout --detach b4d84c3c5a9561a5b5eaac611262014a367e8446
git clone https://github.com/anar-bastanov/turing-zip.git /tmp/turing-zip
git -C /tmp/turing-zip checkout --detach 4d42e075dcb80ea98b977dbd65b112cac0d5d549
python -m equivalence.substrates /tmp/cryptids /tmp/turing-zip > /tmp/substrates.json
~~~

Build the separate PDF with pdfLaTeX. The date is fixed for reproducibility.

~~~sh
cd equivalence
export SOURCE_DATE_EPOCH=1798761600 FORCE_SOURCE_DATE=1
for pass in 1 2 3
do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode note.tex
done
~~~

## Scope of the literature check

The [Cryptids semantics](https://github.com/google-deepmind/cryptids/tree/b4d84c3c5a9561a5b5eaac611262014a367e8446/Cryptids/Semantics), [Bastanov preprint](https://doi.org/10.5281/zenodo.25834904) and [OpenAI preprint](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Universal-computation-and-algorithmic-randomness-in-Newtonian-gravity-December-29-2026/paper.pdf) supply three different guarantees. Section 6 distinguishes halting equivalence, step simulation and equality of output laws. The bounded windows in Corollary 18.1 approach survival from below. They cannot supply the upper cap needed here.

The targeted comparison covered [Hutter's proof-based allocation](https://arxiv.org/abs/cs/0206022), [equality saturation](https://arxiv.org/abs/2004.03082), [Souper](https://arxiv.org/abs/1711.04422), [DeepMind's policy tree search](https://arxiv.org/abs/1811.10928), [rerooting](https://arxiv.org/abs/2412.05196), [BONUS](https://arxiv.org/abs/2612.37003), [Omega theory](https://arxiv.org/abs/1707.08109) and [finite Omega calculations](https://arxiv.org/abs/nlin/0112022). Rerooting shares effort among subtree searches. Our question fixes one scoring rule and varies the timing of silent edges. Neither grouping equivalent terms nor the basic residual inequality is claimed as new. A broader priority search and independent review of the sharp distortion law remain necessary.
