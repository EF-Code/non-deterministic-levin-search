# Optimal replay with equal-size checkpoints

**When every branch of a known computation tree must run, which prefixes should be repeated?** This is the offline, full-coverage part of the NLUS project. The [six-page working note](note.pdf) makes one main claim about the least possible forward work with a fixed number of equal-size snapshots. [LaTeX source](note.tex) · [Review checklist](#independent-review) · [Raw PNG timings](kodak.jsonl) · [Notebook trace results](chex.csv)

The planner accepts positive edge costs and arbitrary branching. It assumes a free reset, a single active state, free saves and restores, and exactly one slot per saved state. It does not model varying checkpoint sizes, copy costs, DAG joins or stopping at a typical first hit. It can be used for worst-case deterministic discovery when the only accepting leaf could be the last one inspected.

**When transfers cost time**, see the [charged replay extension](charges.md) and [five-page proof](charges.pdf). A uniform save fee can force a strictly better order outside depth-first first visits. The command line also accepts vertex-dependent save and restore charges.

The [sharp ratio paper](ratio.pdf) bounds the cost of requiring depth-first order for every fixed positive slot budget. Its [converter and trace checks](ratio.md) can also certify that the restriction costs nothing on particular inputs.

## Try the planner

From the repository root with Python 3.10 or newer, run these commands. The planner and audit use only the standard library.

~~~sh
python -m replay replay/example.json
python -m replay replay/example.json --slots 1
~~~

The input lists each vertex's children and the cost to compute that vertex from its parent. Use indices starting at 0, a free root, and number parents before children. Every nonroot vertex must have exactly one parent.

~~~json
{"children":[[1],[2,3],[],[4,5],[],[]],"cost":[0,5,1,5,1,1]}
~~~

The curve is **[28, 13]**. Zero slots require 28 units. With one slot the planner visits the short branch first, restores and immediately releases the first fork, then uses that slot again at the second fork. It pays 13, the cost of running every edge once. Holding the first checkpoint until its whole subtree finishes costs 18.

With a slot budget, the first JSON line reports minimum work. Each subsequent line is one operation. Start at vertex 0. A step names the destination child. Save, restore and drop use zero-based slot indices. Restore keeps the copy. A test records a visit to a terminal vertex. The application supplies the actual step and state-copy routines. No saved state is needed after a final drop.

~~~python
from replay.curve import curve, fast_plan
from replay.__main__ import commands

children = [[1], [2, 3], [], [4, 5], [], []]
cost = [0, 5, 1, 5, 1, 1]
assert curve(children, cost) == [28, 13]
work, forest = fast_plan(children, cost, slots=1)
for operation in commands(forest):
    print(operation)
~~~

The curve stops at the floor of the base-two logarithm of the leaf count. Further slots cannot improve the result. The heap solver performs near-linear work to compute all values. Explicit schedules can be much larger than the tree if many prefixes are repeated. [The reference implementation](planner.py) tries allocations directly and is intended for smaller trees.

## Notebook replay

We use all six published execution trees from [CHEX](https://github.com/radiant-systems-lab/CHEX/tree/daae18a33f97bd7fc3e1d7cbf93a4d3328f35a21/data). These commands download the measurement files and compare the three solvers against the recorded results.

~~~sh
python -m replay.fetch chex /tmp/chex-inputs
python -m replay.chex /tmp/chex-inputs > /tmp/chex-run.csv
diff -u replay/chex.csv /tmp/chex-run.csv
~~~

The importer checks the SHA-256 digests of the pinned files. It reads nesting, cell time and checkpoint size through pickletools without loading Python objects or executing notebooks. The timing fields are rounded to integer nanoseconds. The CSV reports a counterfactual slot constraint. On each tree, reserve enough bytes per slot for its largest nonterminal checkpoint. The CSV includes the range of such sizes.

| Trace | Versions | Best persistent, one slot (s) | Releasable, one slot (s) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| epruning | 25 | 25,866.20 | 20,839.81 | 19.43% |
| financial_news | 24 | 148.93 | 148.93 | 0 |
| kaggle | 32 | 1,179.82 | 925.43 | 21.56% |
| nasa | 23 | 2,545.32 | 2,545.32 | 0 |
| natgas | 12 | 7,114.16 | 7,113.72 | 0.006% |
| timeseries | 36 | 8,880.87 | 8,880.87 | 0 |

These are sums of published compute weights under two schedules. A persistent checkpoint must remain saved through its entire subtree. We optimize that baseline separately, holding the slot budget fixed. The numbers exclude transfer and storage time. A byte-limited cache could sometimes retain several small snapshots in a single large slot. No running-time comparison to the CHEX implementation follows.

## Lossless PNG trial

The [utility](png.py) handles trusted, static, noninterlaced 8-bit RGB PNGs. It copies non-IDAT chunks, compares pixel data after decoding, and keeps the input if the alternatives offer no reduction. Output must be a new file. It uses Pillow and NumPy.

~~~sh
python -m pip install -r replay/requirements.txt
python -m replay.png input.png output.png
python -m replay.png input.png exact.png --exact --slots 1 --bands 4
~~~

The default tries a greedy policy. Exact mode minimizes the compressed length over two choices per band, giving 16 candidates at four bands. Both modes also try five fixed filters and one adaptive rule on the whole file before choosing an output. Printed work counts cover just the band search. They exclude whole-file alternatives and final verification. The candidate bits indicate adaptive filtering (0) or Paeth (1). In the experiment the adaptive rule minimizes the sum of absolute signed residuals per row, breaking ties by filter number.

### Measured result

We ran all 24 [Kodak images](https://r0k.us/graphics/kodak/) with zlib 1.3.2 at level 6. We kept the compressor live across four equal bands, without flushing at the boundaries. The table covers exhaustive search only. Both one-slot schedulers try the same candidates. The fixed split at depth three minimizes input work among fixed single depths, tied with depth two and requiring fewer clones.

| Schedule | Slots | Bands fed | Compressor clones | Median search ms |
| --- | ---: | ---: | ---: | ---: |
| Restart | 0 | 64 | 0 | 1,666.54 |
| Fixed depth | 1 | 40 | 8 | 1,024.55 |
| Planned replay | 1 | 36 | 12 | 892.15 |
| Full reuse | 3 | 30 | 14 | 707.72 |

The one-slot planner was faster than the fixed split on 23 images. The median of per-image fixed/planned time ratios was 1.137. Full reuse with three slots was faster on every image. Each image had three repetitions per method in shuffled order with two workers processing different images. Times are medians within images then across images. They include planning and cloning, and exclude common input preparation and final encoding/verification. Timings are environment-dependent. The archived run used the binary allocation planner at [784c6be](https://github.com/EF-Code/non-deterministic-levin-search/tree/784c6bea9e8bddce89229e64fcf00132bbf40434). Current code uses the heap planner. All 384 lengths were reproduced with the heap planner and with separate one-shot compression.

**For selecting a small PNG, try cheap options first.** Greedy matched the restricted minimum on every image, with a median search time of 307.36 ms in a separate, single measurement per image. The best of six whole-file rules beat that minimum on 15 images, tied on seven and lost on two. The archived band search with an original-file fallback improved just four files. Its aggregate reduction was 21,461 of 15,394,305 bytes. The current CLI adds the six inexpensive whole-file controls to its final choice.

### Reproduction

~~~sh
python -m replay.report
python -m replay.fetch kodak /tmp/kodak-inputs
python -m replay.report --inputs /tmp/kodak-inputs
OPENBLAS_NUM_THREADS=1 python -m replay.benchmark /tmp/kodak-inputs /tmp/new-run.jsonl
python -m replay.report --log /tmp/new-run.jsonl
~~~

The first command reads archived measurements with the standard library. The third recomputes all lengths, verifies input hashes and decodes the selected candidates. Matching scores can depend on the zlib runtime linked into Python. The new benchmark needs a fresh output path. Source images and notebook code are not redistributed.

## Independent review

The proof is a candidate research contribution. The following checks are internal. An external reviewer can start with the [proof alone](note.pdf), derive a counterexample or an alternative algorithm, and only then compare to these implementations.

1. In the execution forest, does the earlier-finishing of any two child subtrees necessarily require a simultaneous live position outside itself, even with arbitrary interleaving and recomputation?
2. Can lower-rank occurrences always be combined at the first paid copy while keeping the order of first visits depth first? What changes if release after restore is disallowed?
3. Verify equation (1) and the marginal savings identity separately. Try ties, unary runs, large fan-out and heterogeneous edge weights. Check that the heap reconstruction emits an executable plan at exactly its claimed cost.
4. For priority, seek earlier results that optimize the choice of repeated occurrences under equal slots. Distinguish ordering a fixed expression tree, ordered reversal and variable-size storage.

~~~sh
python -m audit.verify_replay
python -m unittest discover -s tests -p test_replay.py
~~~

The [state-space checker](../audit/verify_replay.py) searches all saved sets, active positions and visited leaves. It checked 191 unordered unary/binary shapes, two cost assignments per shape and three slot counts. The [tests](../tests/test_replay.py) also compare both planners across 1,000 seeded weighted trees of unrestricted degree up to 79 vertices. The reference solver and the heap solver share a derivation. Agreement between them is weaker evidence than a separate proof.

### Build the working note

From this directory run pdfLaTeX twice in an empty build directory containing only note.tex. The checked PDF uses TeX Live 2025/dev on Debian with a fixed timestamp.

~~~sh
export SOURCE_DATE_EPOCH=1797811200 FORCE_SOURCE_DATE=1
pdflatex -no-shell-escape -halt-on-error note.tex
pdflatex -no-shell-escape -halt-on-error note.tex
~~~
