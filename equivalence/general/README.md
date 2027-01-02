# How many timing bits does ranked search need?

[Read the 13-page working proof](advice.pdf) · [LaTeX](advice.tex) · [General algorithm](search.py) · [Lean lemmas](Windows.lean) · [Previous question](../blind/work.pdf)

The single-window example in the preceding study required order $B^{1/4}$ bits to recover the original two-slot work bound. Staggering several windows gives a harder family. The proposed general answer is **order $B^{3/8}$ bits** when each source edge can take one or two physical steps. The proof and code are separate from [v3](https://doi.org/10.5281/zenodo.25863022). Independent review and priority checks remain open.

## What is counted

Use the strict source score with at most two deviations. The searcher has at least two saved states and only a forward interface. It receives a trusted fixed-length message of $b$ bits about the unmarked origin. The same origin gets the same message under every placement of acceptance flags. The extra-step limit $\delta$ is per winning path. The result allows other edges to double freely.

The proposed least worst-case physical forward work, including replay, is

$$W_s(B,\delta,b)=\Theta\!\left(B^{5/4}+\sqrt B\min\left\{\delta^2,\frac{B}{(b+1)^{2/3}}\right\}\right).$$

The decoder must inspect a verified terminal. It never needs source times as an extra input. The encoder can read the source times of forks on the finite main and parent prefixes. Controller work, preparing that information and checking its trustworthiness are outside the theorem. Incorrect advice may cause a miss.

## Review path

1. **Pages 3–4, lower bound.** Different shortened stems give the same ordered physical tree. Each group can hide several parents from the preceding groups. A single rejection traversal for a message must visit every possible target named by any origin using it. An arithmetic–geometric mean bound controls how many name tuples one message can cover.
2. **Pages 5–6, packing.** A proposed duration restricts eligible siblings to a prefix. Median starts control how many parents can have a long prefix. The proof gives a separate route to the known-boundary two-slot upper order.
3. **Pages 7–9, bits and work.** Row masks spend more bits where extra positive answers could cost more. Their layout is fixed by the public threshold and bit budget. The bound for small padding also uses the previous [delayed-visibility proof](../blind/work.pdf).
4. **Page 10, variants.** The general bound can be expensive on finite cases. [Interval caps](caps.py) intersect the public schedule with short local duration bounds. [Offset coding](shifts.py) records changes in the difference between physical and source fork times. It falls back to the general scheme when the row offsets vary internally or the code does not fit.
5. **Pages 11–13, evidence and limits.** Lean checks the median packing inequality for a sparse list and an integer product bound. The connection to the tree, the cost sums, the implementation and the full theorem are not formally verified.

## What worked in the executable study

The [small-tree sweep](check.json) covers 20,378 subdivisions and 60,374 obligations at their individual thresholds. All 181,122 marked and 181,122 rejection trials for the general policy passed. [Mixed cases](irregular.json) add 720 runs on 24 generated trees. On those, an 83-bit general message saved six steps in aggregate out of 135,338. The offset variant used 130,089 steps.

The first [timed sweep](timing.json) found no forward-work savings for the general allocation on the three larger constructed cases, even at 8,192 bits. The [interval](caps.json) and [offset](shifts.json) variants were developed after seeing these results. At the budget $\lfloor B^{3/8}\rfloor$ every advice variant covered all required targets.

| Threshold | Required child targets | Delayed test, no bits | General | Interval | Offset | Offset bits used / available |
|---:|---:|---:|---:|---:|---:|---:|
| 73,728 | 864 | 944,784 | 944,784 | 932,688 | 576,686 | 32 / 66 |
| 131,072 | 4,352 | 614,592 | 614,592 | 614,592 | 614,592 | 64 / 82 |
| 294,912 | 6,528 | 1,972,512 | 1,972,512 | 1,972,512 | 1,911,868 | 68 / 112 |

Counts are physical forward steps on rejection. Timings in nanoseconds include the terminal-flag checks. Encoder timings start with prepared rows. These single host runs use different controller implementations, and the cases have unusually regular timing. No general wall-time improvement is established.

## Try it

Run from the repository root. The toy translation pads two edges. In this demonstration a test utility constructs the physical tree and its correspondence to source vertices. Only the encoder receives that correspondence.

~~~python
from equivalence.general.check import translated
from equivalence.general.search import skeleton, encode, phase
from snapshot_tradeoff import Simulator

source = [[1, 2], [], [3, 4], [], []]
tree, image, boundary = translated(source, 0b1010)
B, bits = 4, 8
message = encode(skeleton(tree, boundary, B), B, bits)
sim = Simulator(tree, 2, goal=image[4])
assert phase(sim, B, bits, message).found
~~~

## Reproduce

Python 3.12, standard library, repository modules and assertions enabled. Lean 4.19.0 uses Std. Timing fields vary.

~~~sh
python -m equivalence.general.check > /tmp/general-check.json
cmp /tmp/general-check.json equivalence/general/check.json
python -m equivalence.general.irregular > /tmp/general-irregular.json
cmp /tmp/general-irregular.json equivalence/general/irregular.json
python -m equivalence.general.measure > /tmp/general-main.json
python -m equivalence.general.measure --caps > /tmp/general-caps.json
python -m equivalence.general.shift_test > /tmp/general-shifts.json
lean equivalence/general/Windows.lean
python -m unittest discover -s tests
~~~

To rebuild the separate PDF, use pdfLaTeX.

~~~sh
cd equivalence/general
export SOURCE_DATE_EPOCH=1798848000 FORCE_SOURCE_DATE=1
for pass in 1 2 3
do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode advice.tex
done
~~~
