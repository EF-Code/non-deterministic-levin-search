# Two prediction errors across all time cutoffs

[Eight-page working note](two-errors.pdf) · [LaTeX](two-errors.tex) · [Search implementation](../multi_horizon.py) · [One-error result](ranked-snapshots.pdf)

A witness can be cheap to find at the moment it finishes verifying and expensive under a longer time cutoff. Can one search cover every witness that qualifies at **some** cutoff, without knowing the cutoff in advance?

The proposed answer for a fixed program with at most two prediction errors is below. The threshold $B$ limits the strict ranked score of the witness. It does **not** cap the total steps of the search. The cost is the least worst-case number of forward steps, including replay, for a deterministic searcher that must find a verified witness if any qualifying one exists.

| Saved runnable states | Proposed order of work | What costs the most |
| --- | --- | --- |
| 0 | $\Theta(B^2\log B)$ | Returning to a long shared stem from the root |
| 1 | $\Theta(B^{3/2})$ | Choosing between saving an outer fork and saving an inner fork |
| 2 or more | $\Theta(B^{5/4})$ | Visiting distinct second alternatives that qualify at different cutoffs |

These are unit-edge bounds on an unrolled tree with a hidden acceptance flag. The controller can keep directions and counters. Time for scheduling, memory traffic and program enumeration is excluded. Page 7 explains how to allocate work across prefix programs and retain the uniform NLUS fallback.

## Why the second error changes the calculation

With one error, alternatives appear in order of increasing depth. The [hyperbolic dovetailing comparison](hyperbolic.md) uses that order. Now take a second error. An early first error can lead to a long wait before the next fork. A later first error can expose its next fork immediately.

For example, take second alternatives starting at steps 12, 13 and 5 in the prescribed traversal order. At depth 8 the third alternative has rank one. At depth 13 its rank is three. Earlier alternatives become visible as the cutoff increases. Earlier durations can also grow. Consequently each witness gets its lowest score at its own verification depth.

The search tests that condition incrementally along each path. For a proposed step at depth $u$, count earlier runs starting by $u$ and add one to obtain rank $r$. The local allowance is $f=\lfloor B/r\rfloor$. An earlier run can exceed this allowance after clipping only if it started by $u-f$ and lasted more than $f$ steps. Two prefix queries per active positive level implement these tests. Replaying a path leaves those counts untouched.

Pages 4–5 give the key argument to check. Groups of long alternatives must start at progressively shallower depths to avoid inflating each other's ranks. Each parent has only so many distinct fork positions in that shrinking interval. Together these constraints bound how many groups can fit. The descending construction attains the resulting exponent even with unlimited snapshots.

## Try a looping example

Run this from the repository root. Direction zero follows the prediction. The first alternative at the root leads to endless branching. The witness follows `011`.

```python
from multi_horizon import strict_phase
from snapshot_tradeoff import Simulator

tree = [[1, 2], [3, 4], [2, 2], [], [5, 6], [], []]
sim = Simulator(tree, 2, goal=6)
result = strict_phase(sim, 6, errors=2, slots=2)
print(result.found, sim.steps)  # True 17
```

At this threshold the previous fixed-cutoff search succeeds at depth 3 and misses at depth 4 or with no cutoff. A miss in any one phase is inconclusive. On success the simulator holds a verified terminal.

## Compare equal coverage on the VM

The [experiment](../audit/cutoff_vm.py) runs one 906-instruction program on 16 targets of the form `0^i 1 0^j 1` with both indices running from 0 to 3. The first deviation selects a delay of 360, 240, 120 or zero writes. The second leads to 80 more writes. The VM charges for predicting zero and verifying the output. All policies use $B=768$.

| Policy | Hits | Total forward steps |
| --- | ---: | ---: |
| Best single common cutoff, two slots | 8/16 | 17,994 |
| Cheapest common sequence of retries, two slots | 16/16 | 26,710 |
| All cutoffs in one phase, zero slots | 16/16 | 55,275 |
| All cutoffs in one phase, one slot | 16/16 | 22,315 |
| All cutoffs in one phase, two slots | 16/16 | 22,227 |

The earlier scheduler tried every cutoff from 1 to 923. All jumps are forward, so the program length plus eight predictions and nine verification steps bounds the path depth. The single-cutoff row maximizes hits and breaks ties by total steps.

For equal coverage, the control chooses a common sequence in hindsight. At each cutoff every remaining target pays for a fresh attempt, including failures. The dynamic program adds this cost to the minimum future cost on the remaining misses. Cutoffs solving no remaining target can be skipped. At least three cutoffs are needed. The cheapest sequence uses 469, 124 and 239 in that order. The two-slot search saves 4,483 forward steps (16.8%) against this control. This constructed experiment leaves open performance on outside workloads, with per-input tuning, or with reuse between retries. It measures no elapsed-time speedup.

## Reproduce the evidence

Use Python 3.10 or later with assertions enabled. The scripts use the standard library.

```sh
python -m audit.multi_horizon > multi-local.json
python -m audit.cutoff_frontier > frontier-local.json
python -m audit.cutoff_vm > vm-local.json
cmp multi-local.json audit/multi-horizon.json
cmp frontier-local.json audit/cutoff-frontier.json
cmp vm-local.json audit/cutoff-vm.json
```

* [Coverage checks](../audit/multi_horizon.py) and [results](../audit/multi-horizon.json) cover 1,373 ordered unary/binary shapes of 2–10 vertices. Literal truncation at every depth supplies the reference scores. All 130,662 eligible single-mark trials succeeded. The 51,300 rejection runs visited 56 additional terminal occurrences, which the guarantee allows. The checker also rescored 25,650 retained trees and exercised the three lower-bound families.
* [Extremal enumeration](../audit/cutoff_frontier.py) and [results](../audit/cutoff-frontier.json) give two-slot maxima of 2, 6, 9, 14, 17, 23, 26 and 33 for thresholds 1 through 8. The enumeration chooses fork positions and run lengths directly, then runs the scheduler on a maximizing tree.
* [VM results](../audit/cutoff-vm.json) include per-target counts for the single phases and the optimized retry sequence with its total.

To rebuild the note, run `pdflatex -no-shell-escape -output-directory=docs docs/two-errors.tex` twice. The finite characterization on page 3 applies to every fixed error cap with one slot per error. The sharp growth rate for three or more errors remains open here. The proofs and priority claims still need independent scrutiny.
