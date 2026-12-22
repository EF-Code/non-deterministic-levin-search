# The sharp cost of depth-first order

[Six-page paper](ratio.pdf) · [LaTeX](ratio.tex) · [Order conversion](ordered.py) · [Audit](../audit/order_ratio.py) · [Public trace calculations](order-traces.csv)

**How much can it cost to finish each subtree's new vertices together?** In the offline part of NLUS, a runner must visit every leaf of a known weighted tree. It can always reset to the root. It can keep one active state and a fixed number of equal-size checkpoints. Restoring keeps a copy, and a slot can be released immediately for free. Choose sibling orders freely. Only first visits must follow depth-first preorder.

The working paper derives a sharp worst-case ratio of **1 + ρ/2** for each fixed positive slot budget, where ρ bounds the largest save fee divided by the smallest. Save fees are positive. Restore fees can be arbitrary nonnegative values. The lower examples use free restores. The supremum ranges over trees and prices, including the common fee scale.

| Allowed save prices | Supremum of depth-first optimum / unrestricted optimum |
| --- | ---: |
| Uniform positive fee | 1.5 |
| Largest at most twice smallest | 2 |
| Largest at most ten times smallest | 6 |
| No finite bound on fee ratio | Unbounded |

With no slots, every leaf requires a fresh path, so order is immaterial. The [earlier result](note.pdf) gives a depth-first optimum with entirely free transfers. Page 3 extends that conclusion to **free saves and arbitrarily priced restores** because only saves can increase in the conversion. The new bound concerns full coverage. It gives no speedup estimate for finding a typical witness, executing a DAG or sharing a fixed byte budget among variable-sized states.

## Try the converter

From the repository root, using only the Python standard library, run

~~~sh
python -m replay replay/paid-example.json --slots 1 --depth-first
python -m audit.order_ratio
python -m unittest discover -s tests -p test_order_ratio.py
~~~

The CLI uses the [same input prices and operations](charges.md#use-the-planner) as the unrestricted planner. The first JSON line gives the unrestricted optimum, the returned ordered schedule's cost and an upper bound on the surcharge. The rest is an executable stream of replay commands. When the costs match, depth-first optimality is certified for that input under the model. When they differ, a cheaper depth-first plan may exist.

~~~python
from audit.order_ratio import instance
from replay.ordered import ordered_plan

inputs, _ = instance(m=32, h=32, scale=100)
best, ordered, bound, forest = ordered_plan(*inputs, slots=1)
assert (best, ordered, bound) == (118624, 166624, 51200)
~~~

This one-slot tree has 2,114 vertices. The formula on page 4 proves that 166,624 is also the cheapest depth-first cost, a 40.46% penalty. The earlier [17-vertex example](charges.md#a-small-instance-to-challenge) illustrates the limit of this converter. It returns 185 while the best depth-first plan costs 184 and the unrestricted optimum costs 175.

## How the bound works

1. Start with the packed optimal plan from the [charged planner](paid.py). At each saved vertex, look only as far as the next saved vertices and leaves.
2. Mark the next saved vertices that require the full local slot budget. Order the subtrees to make adjacent pairs of these marked vertices. A possible final unpaired vertex keeps the order feasible.
3. Reassemble the plan in that order. The counts of forward steps and restores at each vertex stay the same. For a saved vertex with d marked successors, at most floor(d/2) additional saves suffice. Each marked successor can be counted at only one ancestor.
4. For sharpness, the paper constructs groups containing direct leaves and a second fork. Unrestricted replay can share a single save across many groups. With one slot, contiguous groups can share that save across at most two groups that also use the slot for the second fork. The construction for larger budgets puts many copies under a new, expensive stem.

The audit runs shortest-path checks on small examples, constructs the displayed one-slot tree and a 610-vertex two-slot tree, then checks 2,000 seeded trees at three budgets. It prints finite ratio bounds for much larger trees using integer formulas. Those large examples are not enumerated. At two slots the paper establishes a lower bound of 5,984 on the ordered optimum and an upper bound of 5,863 on the unrestricted optimum for the 610-vertex tree. The computed unrestricted optimum is 5,851. The constructed depth-first schedule costs 6,223.

## When preserving order costs nothing

For each of the six [published CHEX traces](README.md#notebook-replay) we considered one and two slots at 10, 100, 1,000 and 10,000 decimal MB/s. The computation inputs are the published cell weights. Both save and restore fees are the ceiling of state bytes times 1,000 divided by the rate in MB/s, giving nanoseconds. One slot can hold the largest eligible state. The local bound was zero in **all 48 modeled configurations**. The calculations use the supplied topology and weights. No notebooks were executed and throughput was assumed.

~~~sh
python -m replay.fetch chex /tmp/chex-inputs
python -m audit.order_ratio --chex /tmp/chex-inputs > /tmp/order-traces.csv
diff -u replay/order-traces.csv /tmp/order-traces.csv
~~~

This supplies a practical test for preserving depth-first order. It also argues for caution in applying a worst-case bound to workloads with very different branching patterns.

## Independent review

The proofs and checks were developed within the same project. External verification and historical priority are open. See the [prior-work comparison](../docs/snapshot-prior-art.md#the-cost-of-requiring-depth-first-order).

* **Packing.** When subproblems use fewer full-rank roots than their caps, can they be repacked without raising any parent cost?
* **Pairing.** Verify the even and odd cases with a required final marked terminal. Check the order after expanding unary chains shared by multiple labels.
* **Counting.** In the one-slot lower bound, can a single paid occurrence cover three assigned groups under any interleaving of repeated visits?
* **Projection.** In the lift, check that every retained save in a nonexempt copy forces another slot to be live outside the copy. The proof requires only the order of new leaves after projection.

### Build the PDF

~~~sh
source_dir="$PWD/replay"
build_dir="$(mktemp -d)"
cp "$source_dir/ratio.tex" "$build_dir/"
cd "$build_dir"
export SOURCE_DATE_EPOCH=1797897600 FORCE_SOURCE_DATE=1
for pass in 1 2; do pdflatex -no-shell-escape -halt-on-error ratio.tex; done
~~~
