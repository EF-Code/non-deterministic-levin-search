# Ranked NLUS with saved states and time cutoffs

[Eleven-page working note](ranked-snapshots.pdf) · [Proof source](ranked-snapshots.tex) · [Scheduler](../ranked_snapshots.py) · [VM experiment](../ranked_snapshot_vm.py) · [Previous rank model](ranked.md)

A program asks for binary choices as it runs. At each choice a predictor names one branch. The search must find a verified answer without knowing the program, the right choices or how long the failed attempts will take. Two decisions affect the guarantee. How many saved configurations can the searcher keep? Must it cover witnesses that need different time cutoffs?

The proofs use an opaque tree. Success requires actually visiting a marked terminal. The lower bounds concern this search model. Another program may produce the answer more cheaply. The note is an AI-assisted draft for independent review, separate from the Zenodo preprint. Priority remains open.

## An example you can run

Use a zero predictor. Build a perfect path of length 16 with four forks. Taking the opposite edge starts a run of length 16, 7, 3 or 1 respectively, counting that edge. With a strict runtime comparison and no exceptions a **single fixed cutoff** requires at most 32 forward steps at threshold 16. Covering every terminal admitted by **some cutoff** requires 43 steps on this tree. The four alternatives finish at absolute steps 16, 8, 5 and 4. A cutoff that allows the long first run to finish makes the earlier history too expensive for later alternatives.

```python
from audit.snapshot_frontier import materialize
from ranked_search import bounded
from ranked_snapshots import best_horizon_phase, phase
from snapshot_tradeoff import Simulator

tree = materialize(((16,), (16, 7, 3, 1)))
fixed = Simulator(tree, 1)
phase(fixed, 16, 1, 1, bounded(1), horizon=16)
union = Simulator(tree, 1)
best_horizon_phase(union, 16, bounded(1))
print(fixed.steps, union.steps)  # 32 43
```

Running without a mark measures full coverage work. Mark the last new terminal to turn the worst case into a successful search. For one allowed error, at least one slot and the strict price $P(t,m)=\max(t,m)$ with $d=0$, the proposed exact worst case is

$$
W_*(B) = B + \sum_{i=1}^{\lfloor\sqrt B\rfloor}
                (\lfloor B/i\rfloor-i+1).
$$

The sum counts positive integer pairs $i\le j$ with $ij\le B$. For all the fixed finite-coefficient prices in the note the leading term is $\tfrac12 B\ln B$. Theorem 2 gives the optimization over feasible durations. Theorem 3 proves the pair formula by charging an initial group of runs to the first row and the remaining runs to successive rows. The implementation chooses each allowance using earlier observed durations clipped to the earliest possible end of the candidate. It needs one saved state and up to $B$ pairs of integers for bookkeeping.

## What a snapshot changes

In the [earlier work](ranked.md), a rank described a probe starting at program entry. Here each deviation begins a new run at its fork. All runs with the same discrepancy count share a single ranking across parents. The price of a step depends on its run's rank, its local position and the durations of earlier runs at that level. The maximum required price along a witness defines its score $D$. The specific formula on page 2 matters. A timeout can lower the observed history, so a search may visit extra terminals. Exhausting a phase is inconclusive.

For a fixed discrepancy cap $h$ and fixed price, the proposed least worst-case work to cover score $B$ is linear with $s\ge h$ saved configurations and of order $B^{1+1/(s+1)}$ with $s<h$. For $h=2$, the three rates are quadratic, three-halves power and linear. In the linear case a level spending $w$ steps across $m$ runs offers at most $w-m$ new forks. Each run already used one forced step. Theorem 1 uses that constraint to compute the exact finite maximum.

The search uses the following entry points.

- `phase(sim, budget, errors, slots, allowance, ignore=d, horizon=U)` starts at a fresh root. Omit the horizon for the original infinite tree. A finite horizon caps absolute path length including verification. Unfinished verification never counts as success. A cutoff can prevent one infinite subtree from giving a later run infinite rank.
- `best_horizon_phase(sim, budget, allowance, ignore=d)` covers the union over positive integer cutoffs for one discrepancy with one slot. It does not need the winning cutoff.
- `ranked_snapshot_vm.search(...)` enumerates a prefix language, tries a ranked phase and follows a miss with a uniform zero-slot fallback. With exponent $\alpha$ from the snapshot bound, the allocation yields $O(2^{|p|}\min(D^\alpha,2^b t))$ for an accepting trace of program $p$ with $b$ choices and raw time $t$. The replay exponent applies only to the path term. The coded portfolio over horizons and the separate one-error allocation on pages 7 and 9 are theoretical consequences.

## Reproduce the measurements

Use Python 3.10 or later from the repository root with assertions enabled. Only the standard library and repository modules are needed.

```sh
python -m audit.snapshot_frontier > frontier-local.csv
python -m audit.ranked_snapshots > audit-local.json
python -m audit.best_horizon > horizon-local.json
python ranked_snapshot_vm.py > snapshots-local.csv
cmp frontier-local.csv audit/snapshot-frontier.csv
cmp audit-local.json audit/ranked-snapshots.json
cmp horizon-local.json audit/best-horizon.json
cmp snapshots-local.csv vm_results/ranked-snapshots.csv
```

To rebuild the PDF run `pdflatex -no-shell-escape -output-directory=docs docs/ranked-snapshots.tex` twice.

### What the checks establish

- [Finite diagrams](../audit/snapshot-frontier.csv) and [generator](../audit/snapshot_frontier.py) cover 13 thresholds through 128, four prices, three exception counts and four discrepancy caps. All 624 maximizing trees realized their predicted work and all 19,622 terminals qualified. The vectors in `runs` and `layer_work` start with the perfect run.
- [Tree and replay records](../audit/ranked-snapshots.json) and [checker](../audit/ranked_snapshots.py) cover every ordered unary/binary shape with 2 through 10 nodes. The checker computes scores from full terminal words. Across 148,284 phases all 267,675 eligible terminal occurrences were visited, plus 639 others. A separate first-hit test through size 7 succeeded on all 15,288 eligible marks. The file includes 30 loop cases and 12 comparisons with the [known-tree solver](../replay/README.md).
- [Best-horizon records](../audit/best-horizon.json) and [checker](../audit/best_horizon.py) enumerate actual cutoffs independently of the prefix-statistic calculation. Across 32,952 phases the checker found all 54,032 eligible single marks. It enumerated 66,495 feasible vectors for budgets 1 through 14 across four settings, including the empty vector for each setting. It also built the strict lower-bound trees for budgets 1 through 512 and checked their costs against the pair count. The larger check tests the construction alone.

These finite tests can expose implementation errors. Unrestricted claims depend on the proofs.

### One program with two loops and a slow branch

Start with the eight-choice short program with suffix zero. Choices follow zero until the first one. The first two possible deviations now loop. The third detours through 96 extra writes. Six target strings require a one at positions 3 through 8 respectively and a trailing zero. Use one saved configuration, one error, a paid predictor and strict price at $B=384$. This is a fixed-program phase with no fallback. Totals include misses.

| Policy | Positions found | Total steps |
| --- | --- | ---: |
| Unbounded, no exceptions | None | 2,522 |
| Unbounded, two exceptions | 3 | 4,276 |
| Unbounded, three exceptions | 3–8 | 4,338 |
| Cutoff 48, no exceptions | 4–8 | 1,089 |
| Cutoff 128, no exceptions | 3 | 2,320 |
| Best-horizon guarantee, no exceptions | 3–8 | 4,314 |
| Retry misses at 128 after 48 | 3–8 | 1,456 |

No one common cutoff found all six under the strict rule with zero exceptions. The audit checked every integer through 385. At any higher cutoff the first loop takes its full 384 steps and blocks the next rank. The two-cutoff schedule was tuned on these same six cases. This shows the value of prior information and limits any inference about speed.

### Unknown programs and two prediction errors

The [504 rows](../vm_results/ranked-snapshots.csv) use a separate experiment. The three prefix codes in order are `0` (loop), `10` and `11` (emit choices and a fixed suffix equal to the last code bit). A phase uses the adaptive price with one earlier duration ignored and up to two discrepancies. The equality verifier has access to the desired output. Preserve leading zeros in the code, target and witness fields.

The 24 one-error cases stop branching at the first one or after eight choices. The all-zero case is short, delayed by 256 writes or looping. For each variant the one occurs at position 1, 3, 6 or 8, with both suffixes. The next 56 cases cover every pair of ones among eight choices with both suffixes. The eight rows per schedule labeled `two` use positions four apart. The other 48 rows per schedule use `other_pairs`. Four `outside` targets use the masks `11100000` and `11111111` with both suffixes.

| Schedule | Slots | Ranked hits out of 84 | Total steps | Repeated ranked steps | Bytes written + read |
| --- | ---: | ---: | ---: | ---: | ---: |
| Matched | 0 | 80 | 1,479,585 | 240,076 | 0 |
| Matched | 1 | 80 | 1,369,232 | 129,723 | 1,090,982 |
| Matched | 2 | 80 | 1,239,509 | 0 | 1,733,620 |
| Reserved | 1 | 80 | 1,476,453 | 236,944 | 473,400 |
| Adjusted | 0 | 14 | 6,661,424 | 138,283 | 0 |
| Adjusted | 1 | 80 | 4,555,011 | 135,681 | 1,190,898 |

All 504 runs returned verified answers. The uniform fallback supplied every hit outside the ranked count.

- **Matched** holds the ranked threshold at $2^{n-|p|}$ for stage $n$ across slot counts. The generator checks the same winning stage, code, source, fallback work and non-replay work on every matched input. With two slots the total fell by 16.23% relative to zero slots. This isolates replay under identical admissions.
- **Reserved** keeps the single slot for block reconstruction only. The default matched run lends it to a pending fork while idle. The benefit depends on which returns need it.
- **Adjusted** uses the theorem's exponent to protect worst-case stage work. It delayed some hits enough to increase totals considerably. With two slots this rule coincides with matched.

`stage` starts at zero. `source` identifies the successful phase. `steps` includes earlier stages and unsuccessful phases. The prediction, verification, replay and fallback counts overlap. Each predictor step costs one transition. Transfer bytes include a pending-prediction flag. Controller arithmetic, program enumeration, initialization, resets and copying are excluded from forward work.

The measurements do not establish elapsed-time savings. With partial storage even forward work can be far from a known-tree optimum. On the nested example $G_3(16)$ with one slot, the online schedule used 1,496,770 steps against 176,649 from the offline solver. With three slots both used 21,024.
