# Predictable choices in NLUS

[Working note (PDF)](guided-search.pdf) · [LaTeX](guided-search.tex) · [Scheduler](../guided_segments.py) · [Experiment](../guided_study.py) · [All runs](../vm_results/guided.csv)

This is a proposal for independent review, extending the [December manuscript](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/manuscript.pdf). The general segment argument now appears in [v3, Appendix A.3](../manuscript.pdf). The object being searched is still an unknown program and its consumed nondeterministic choices. The stopping condition is still a verified witness. A causal prediction rule can relabel each choice as agreement or error. No probability assumption about the correct answer is needed.

## Why a choice cap matters

Suppose the predictor always guesses zero and makes at most one error. At a known length of ten, eleven candidate tapes suffice. When the number of choices can vary, the first error at position one could already lead to a long verifier. So could the first error at position two, and so on. These branches never rejoin in the opaque tree model.

Charge a perfect path 1 and a path with one error in $b$ choices $b+1$. With at most $N$ choices the proposed sharp multiplier for **one phase with zero slots** is $H_{N+1}$. At $N=10$, a threshold of 27,720 admits an example costing exactly 83,711 transitions. The note gives the eleven paths and shows why even unlimited storage saves just 45 transitions in that example.

A stronger requirement also protects paths outside the caps. At each prefix, use the larger of the restricted weight and $\lambda 2^{-b}$. For $N\ge 2$, the maximum $\lambda$ preserving the harmonic coefficient is $2/3$. Full uniform weight increases the coefficient by exactly $49/240$ for $N\ge 4$. This is a comparison of worst-case bounds. On an actual input, the first hit can move either way.

## Which cost does this change?

For error prefix $s$, let $g(s)$ be its weight and $1/g(s)$ its price. The exact coefficient in the proposed phase theorem is $(k+1)A(g)$, where $A(g)$ is the supremum of the total weight of any finite prefix-free set of error words. A segment is charged its length times the price at its endpoint. The score $P_k^g$ minimizes the largest segment charge using at most $k$ cuts. A cut restarts the distance count and preserves the entire error history.

* **Zero slots.** On a successful trace taking $t$ transitions through verification the score is $t/g(s)$. Uniform weights recover $t2^b$.
* **Unknown program.** Dovetailing over a prefix language and doubling the phase threshold gives fewer than $4(k+1)A(g)2^{|p|}P_k^g$ transitions for each successful trace of positive weight. The sharpness claim concerns the single phase. It does not certify the factor four from doubling.
* **Unbounded choice count.** The note gives a convergent-series criterion and one explicit rule with $A(g)\le4$. At fixed positive mistake count $j$, the sparse part of the price grows polynomially in the last error position $L$, up to logarithmic factors. Later correct choices still consume time. A description of the error positions also gives a deterministic encoding. This observation rules out inferring a separation from ordinary Levin descriptions from these savings alone.

The lower bounds use an opaque goal that can be recognized only by visiting it. Another ordinary program could compute a witness cheaply for the same input. A freely chosen predictor that knows the target can make this comparison vacuous. The note explains how to account for a prefix-coded family of predictors.

## Reproduce the VM measurement

Run from the repository root with Python 3.10 or later. The scheduler and study use only the standard library and the repository's existing VM.

```sh
python guided_study.py > guided-local.csv
```

Each policy receives the same three codes in the same order. Code `0` loops forever. Codes `10` and `11` use the [echo program](../first_witness_study.py) with 32 zero writes and ten choices, then append their own final bit. The input is the target for the equality verifier. The scheduler predicts zero without reading that target. Each row starts a fresh search. A successful execution includes the verifier. All transitions spent on unsuccessful programs, earlier stages and replays count as well.

| CSV policy | Information and price |
| --- | --- |
| `uniform` | Uniform price $2^b$ in the same traversal implementation |
| `laplace` | Half fair mass and half Laplace mass $1/((b+1)\binom{b}{j})$ for $j$ errors |
| `open` | Uncapped last-error rule from the note, including the uniform fallback |
| `known` | Half fair mass and half uniform choice among the eleven eligible full tapes, marginalized to each prefix, with fair continuation after ten choices |
| `one` | Price by realized error count with $N=10,R=1$, using full uniform weight outside those caps |
| `protected` | Same caps, using two thirds of uniform weight outside them |

Both mixtures average whole path probabilities. The capped rows and `known` receive the same limits. Their weights have different normalization and their phase costs can differ. The uniform row uses the same admission score as the original segment scheduler. The order of visits and snapshot transfers can differ at a cut.

## What the 468 runs show

The sparse group contains all eleven masks with at most one error and both suffixes. The other group uses `0101010101` and `1111111111`, again with both suffixes. Each entry sums first-hit transitions over its group. The table gives results for **two slots**. The [PDF](guided-search.pdf) includes zero and one slot as well.

| Policy | 22 sparse targets | 22 sparse, excluding the loop | 4 other targets |
| --- | ---: | ---: | ---: |
| Uniform | 6,586,582 | 2,261,272 | 1,262,030 |
| Laplace mix | 1,343,405 | 397,295 | 1,069,484 |
| Uncapped | 3,634,873 | 1,262,587 | 1,263,692 |
| Known caps mix | 200,379 | 65,277 | 2,066,408 |
| Full fallback | 110,745 | 54,747 | 1,280,952 |
| Two-thirds fallback | 103,313 | 47,315 | 2,121,020 |

**A program-level effect.** At stage $i\ge1$ code `0` is first and runs for $k+1$ segments of $2^{i-1}$ steps each. It has no choices. It therefore consumes $(k+1)(2^s-1)$ transitions through a successful stage $s$. On the sparse group it explains 79,104 of the 89,634 transitions separating the full fallback and known-caps mixture with two slots. Without the loop, the latter actually leads at zero slots, 72,214 versus 74,586. This arithmetic subtraction leaves the other program attempts and stage sequence unchanged.

**A losing case.** With two slots on the other four targets, the two-thirds rule used 68.1% more transitions than uniform. The factor of 1.5 limits a path's price. The first successful stage can jump, and a new stage re-executes earlier programs. The full fallback cost 1.5% extra on those four targets. The Laplace mixture beat the uncapped rule on both groups for every slot count. The predetermined zero predictor and selected target masks make these comparisons descriptive. The input contains the equality target. A solver outside the specified language could simply copy it.

In the CSV, read `target`, `code`, `choices` and `witness` as bit strings with leading zeroes. `mistakes` counts disagreements on the ten choices. `stage` starts at zero. `attempts` counts program phases, `steps` counts transitions and `written` and `read` count serialized snapshot bytes. The slot bound limits runnable images. Controller memory, host time and prediction cost are outside the guarantee. The reference implementation keeps deferred directions in memory and recurses once per active segment. It is intended for small slot counts.

To recover the table from the repository root, run

```sh
python - <<'PY'
import csv
from collections import defaultdict

totals = defaultdict(lambda: [0, 0, 0])
with open("vm_results/guided.csv", newline="") as source:
    for row in csv.DictReader(source):
        k = int(row["slots"])
        if k != 2:
            continue
        work = int(row["steps"])
        loop = (k + 1) * ((1 << int(row["stage"])) - 1)
        sums = totals[row["policy"]]
        if int(row["mistakes"]) <= 1:
            sums[0] += work
            sums[1] += work - loop
        else:
            sums[2] += work
for name, values in totals.items():
    print(name, *values)
PY
```

## Review priorities

[Limited Discrepancy Search](https://www.ijcai.org/proceedings/1995/0080.pdf) already explores deviations from a preferred branch. [Levin tree search](https://arxiv.org/abs/1811.10928v2) already uses path probabilities and uniform mixtures. [Offline to Online Conversion](https://arxiv.org/abs/1407.3334v1) addresses unknown horizons. The final page of the note gives more sources and precise comparisons.

The main points for external review are whether the asymmetric-fork traversal pays once per maximal local route, whether the disjoint verifier tails are sufficient to prove sharpness, and whether a published theorem already implies the same stopping and protection constants with these operations. The note makes no claim of priority or of a complexity-class separation.

Build the working note from the repository root with two passes of `pdflatex -no-shell-escape -output-directory=docs docs/guided-search.tex`.
