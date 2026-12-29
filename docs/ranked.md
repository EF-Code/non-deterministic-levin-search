# When earlier branches run slowly

[Eight-page working note](ranked.pdf) · [Proof source](ranked.tex) · [Ranked scheduler](../ranked_search.py) · [Earlier harmonic bound](guided-search.md)

A program makes binary choices on demand. Try following a fixed predictor throughout, then try disagreeing only at the first choice, only at the second choice, and so on. The successful rank $r$ for a sole error at position $j$ is $j+1$, even when later correct choices continue for a long time. This order needs no advance knowledge of the number of choices.

The [previous note](guided-search.pdf) allowed arbitrary verification times. A long separate verifier after every first error can then force a harmonic factor. This study asks what happens when most earlier attempts would finish within a known multiple of the winning time. It also charges for computing the predictions.

## A bound with exceptions

Let $T_i$ include prediction, program execution and verification. A loop has infinite duration. Suppose all but at most $d$ of the probes before the winning rank $r$ take at most $R T_r$, with $R\ge 1$. The identity of any exception is unknown. For a phase required to find a qualifying witness whenever $rT_r\le B$, the proposed **sharp multiplier on the threshold $B$** over all list lengths is

$$
H_d + 1 + \ln R,\qquad H_d=\sum_{i=1}^d 1/i,\quad H_0=0.
$$

The phase needs one running computation and a record of the largest $d+1$ amounts spent so far. For a threshold $B$, probe $i$ receives up to $\lfloor B/i\rfloor$ steps. End the phase when $i>B$ or when $i$ times the $(d+1)$st largest earlier amount exceeds $RB$. Timeouts are observations. Every step still counts.

* If all earlier runs finish by the winning time, the phase multiplier is 1.
* If one earlier run can loop and all the rest finish by the winning time, the multiplier is 2.
* With no duration restriction and only $K$ possible probes the harmonic factor $H_K$ returns.

The note gives the exact finite-rank expression, the unknown-program allocation, and a formula for the worst-case work at each integer budget on **separate probes**. The sharp coefficient also holds for opaque computation trees because disjoint terminal tails can dominate shared prefixes. Finite work on a particular shared tree can be lower. These lower bounds do not exclude a different program that solves the same input cheaply.

## No supplied runtime ratio

Let $M_r$ be the $(d+1)$st largest true earlier duration, padded with zeros, and put $u=\max(1,M_r/T_r)$. A score $r T_r F(u)$ simultaneously covers many ratios. Under the monotonicity and homogeneity conditions on page 4, the proposed sharp coefficient is

$$
H_d+\int_1^\infty \frac{du}{u F(u)}.
$$

Thus $F(u)=1+\ln u$ still fails. The implementation inverts a piecewise-linear function using fractions and attains coefficient $H_d+1+\ln 2$ with a penalty of order at most $\log u\,(\log\log u)^2$ at large ratios. It needs no samples or advance estimate of $u$. Page 6 gives the formula. The adaptive rule and the fixed ratio of two have equal worst-case coefficients for **different scores**.

A phase guarantee translates to staged NLUS by doubling the threshold and allocating a share $2^{-|p|}$ to each prefix program $p$. On the VM a uniform phase follows each unsuccessful ranked phase, preserving completeness when the predictor fails. With the uniform phase included, the transition bound for an eligible trace is less than $4(C+1)2^{|p|}rT_r$ for the fixed-ratio rule with coefficient $C$. The ordinary uniform bound also holds with the same prefactor and the original path cost. The proof covers charged steps and excludes host bookkeeping, enumeration and initialization. It assumes repeatable ranking and prediction.

## Reproduce the studies

Run in the repository root with Python 3.10 or later. All three commands use only the standard library and local repository code. They write to standard output.

```sh
python -m audit.ranked_profiles > profiles-local.csv
python ranked_vm.py > ranked-vm-local.csv
python ranked_sat.py > ranked-sat-local.csv
```

### Finite budget calculation

[Enumeration](../audit/ranked_profiles.py) · [108 rows](../audit/ranked-profiles.csv)

The oracle evaluates the adaptive price by summing masses, independently of how the scheduler inverts it. For each threshold $B=1,\ldots,9$, it enumerates five-probe lists with durations from 1 to $B+1$. Any longer runtime has the same observed prefix and can only make later ranks less eligible. The four policies use $R=1,2,4$ and the adaptive rule. Each runs with $d=0,1,2$. Among 2,649,888 profile and policy cases, all 4,122,624 eligible rank occurrences finished in time and every observed maximum matched the finite formula. These are internal checks over finite ranges.

### Unknown program and unknown number of choices

[VM experiment](../ranked_vm.py) · [192 runs](../vm_results/ranked-vm.csv)

The three prefix codes are `0` (loop), `10` and `11` (emit the chosen bits and append a fixed suffix). The latter two stop branching after the first one or eight choices. The all-zero path then reaches the suffix immediately, writes 256 extra zeros to the work tape, or loops forever. Each group uses first errors at positions 1, 3, 6 and 8 with both suffix bits. In the two-error control, the eight-choice echo program must emit ones at $i,i+4$ for $i=1,2,3,4$. Every row starts fresh. A ranked run pays one step to read the zero prediction per choice request. Uniform search uses the same VM and verifier without predictions.

| Eight targets per group | Uniform | Adaptive | Adaptive with one exception | Wins of last over first |
| --- | ---: | ---: | ---: | ---: |
| Short | 155,599 | 21,647 | 23,257 | 4 |
| Delayed | 155,686 | 70,764 | 26,847 | 4 |
| Loop | 155,686 | 438,274 | 27,486 | 4 |
| Two errors | 818,226 | 1,388,314 | 1,389,350 | 0 |

The one-exception rule got ranked hits on all eight loop targets. The savings were concentrated in late errors. On two-error targets only the uniform phase could win. These are counts through first verification on selected equality inputs, where the target itself is visible to a general solver. Read bit strings in the CSV with leading zeros. `source` identifies the winning phase. `_trim1` leaves the largest amount out of the allocation statistic and keeps its full cost.

### Prediction costs on planted SAT

[SAT experiment](../ranked_sat.py) · [210 runs](../vm_results/ranked-sat.csv) · [Archived inputs](../outputs/instances.json)

We used all 30 planted 3SAT instances. The program and assignment length are supplied. The generator builds a complete assignment, then verifies clauses until the first false clause, reading each visited clause in full. Every solution takes the maximum probe time for its policy. The staged methods use $R=1,d=0$ except for the explicitly adaptive row.

The binary control assigns the least significant bit to variable one. Other rows list error sets by size then lexicographically. The discrepancy baseline guesses zero. The majority rule counts positive and negative occurrences of each variable and predicts the more common sign, breaking ties toward zero. Each literal tally update, sign lookup, assigned bit and verifier literal read costs one. The cached methods pay for a single input tally and a lookup per assigned bit. The free control excludes all prediction charges. The direct scan uses the cached order once through acceptance, relying on known termination.

| CSV policy | Total charged work | Median work | Wins over zero guess |
| --- | ---: | ---: | ---: |
| `binary` | 17,012,587 | 134,988 | 11 |
| `discrepancy` | 11,626,611 | 35,217.5 | — |
| `free` | 2,887,927 | 7,631.5 | 25 |
| `fresh` | 13,731,904 | 30,134.5 | 17 |
| `cached` | 3,638,338 | 9,626 | 25 |
| `adaptive` | 5,678,736 | 14,527.5 | 23 |
| `direct` | 1,448,894 | 3,022 | 29 |

**Sensitivity to one case.** On `planted_3sat-16-8`, recomputation cost 9,978,613 units, versus 2,608,627 for the zero guess. Excluding this one instance changes the aggregate comparison to 3,753,291 versus 9,017,984. All headline totals include it. The cached direct scan beat the cached staged method on all 30 cases. No application-level speedup over SAT solvers follows from these experiments. The SAT and VM units differ.

For SAT, `total` is the sum of `setup`, `predict`, `run` and `verify`. The VM has no separate setup charge. `stage` starts at zero for staged runs. Rank starts at one. All successful SAT assignments were checked with the repository's separate `valid` predicate.

## Where independent review matters

The note is an AI-assisted draft, separate from the published manuscript. Page 8 compares [limited discrepancy search](https://www.ijcai.org/proceedings/1995/0080.pdf), [universal restarts](https://www.cs.utexas.edu/~diz/pubs/speedup.pdf), [Scaman's quantile schedule](https://arxiv.org/abs/2304.11017v2), [bias-optimal neural universal search](https://arxiv.org/abs/2612.37003v1) and [contract scheduling with predictions](https://arxiv.org/abs/2011.12439v1). Historical priority remains open. The key questions are whether previous scheduling results imply the finite equality under these operations and whether the scaling argument preserves the sharp coefficient for a shared tree.

Build the PDF with two passes of `pdflatex -no-shell-escape -output-directory=docs docs/ranked.tex`.
