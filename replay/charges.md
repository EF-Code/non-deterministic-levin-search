# What changes when checkpoints cost time?

[Five-page working note](charges.pdf) · [Proof source](charges.tex) · [Planner](paid.py) · [Order experiment](../audit/order_gap.py) · [Raw SQLite times](chinook.json)

A single checkpoint fee changes the order in which a deterministic runner should explore some trees. The [free-transfer result](note.pdf) guarantees an optimum whose first visits form a depth-first preorder. That guarantee fails even with one slot and a uniform save fee. This is a statement about visiting **every** leaf of a known tree. Unknown branches, average time to a witness, byte-limited storage and concurrent execution are outside the model.

The [sharp ratio paper](ratio.pdf) bounds the cost of requiring depth-first order for every fixed positive slot budget. Its [converter and trace checks](ratio.md) can also certify that the restriction costs nothing on particular inputs.

## A small instance to challenge

Take a stem of cost 10 from the free root to a fork. Below the fork are three copies of the group shown here. Edge labels are forward costs.

~~~text
root
  └──10── v
           ├── 1 ── x1 ── 1 ── singleton
           │          └──30 ── y1 ── 1 ── leaf a
           │                     └── 1 ── leaf b
           ├── 1 ── x2   (same pattern)
           └── 1 ── x3   (same pattern)
~~~

Each save costs 10. Restoring, resetting and releasing are free. One slot suffices to cover the tree in **175 units**. Run the first two pairs separately from reset, saving their respective y states. On the third approach, save v once and visit all three singletons. Restore v, release it and run the last pair. This costs 135 forward units and four saves. The optimal plan can also put the combined batch first.

Requiring contiguous groups of new leaves raises the minimum to **184**. With the only slot holding v between two singleton visits, a pair in an intervening group cannot also keep its y. The proof on page 2 accounts for recomputation and shows why no cheaper ordered workaround exists. The family has exact costs for arbitrary group count and integer save charge of at least two, with forward weights scaled as in the theorem.

~~~sh
python -m audit.order_gap
python -m audit.verify_paid
python -m unittest discover -s tests -p test_paid.py
~~~

The first command computes both optima by shortest paths over actual machine states on nine instances and on a variant where saving and restoring each cost 10 and the stem costs 20. In that variant the costs are 265 and 274. The constrained search only blocks a new leaf from another group while one group is unfinished. The proof supplies a depth-first schedule attaining this weaker lower bound. The second command checks three charge profiles on each of 191 unary/binary shapes at zero, one and two slots. The verifier runs the returned commands and charges each actual transfer. These checks were developed in the same project.

## Use the planner

~~~sh
python -m replay replay/paid-example.json
python -m replay replay/paid-example.json --slots 1
~~~

The [six-vertex input](paid-example.json) extends the [free example](example.json) with optional arrays named `save` and `restore`. All prices use the same units. Each array has one nonnegative integer per vertex and a zero at the root. Missing arrays default to zero. The minimum total costs are **[28, 22]**. In the one-slot plan 18 pays for advances, two for saving the first fork and two for restoring it twice. The output stream has the same [command format](README.md#try-the-planner) as the earlier planner.

~~~python
from replay.paid import paid_curve, paid_plan
from replay.__main__ import commands

tree = [[1], [2, 3], [], [4, 5], [], []]
inputs = tree, [0,5,1,5,1,1], [0,2,0,5,0,0], [0,1,0,2,0,0]
assert paid_curve(*inputs) == [28, 22]
total, forest = paid_plan(*inputs, slots=1)
for instruction in commands(forest):
    print(instruction)
~~~

With free saves the code reweights and contracts the tree, then uses the original fast planner. With paid saves it passes prices from ancestors, merges child tables and reconstructs a plan that saves each vertex at most once. This algorithm trades speed and storage for greater generality. Tall trees with many leaves can require large tables. A plan minimizes the supplied additive charges. Predicting those charges for a real machine is a separate problem.

## SQLite migration test

This fixture tests **all 18** combinations of three indexes, two column defaults and three update ranges against a catalog built from the [Chinook sample database](https://github.com/lerocha/chinook-database/tree/7f67772503d71ba90f19283c38e93923addb43fa). The matrix is constructed for this study. It is not a production trace. A restart creates an empty connection. Its first paid step deserializes the fixture and builds the catalog. Every terminal test checks the index, column default, row count, aggregate rating and number of updates. All methods must agree per leaf and cover the expected set of outcomes.

~~~sh
# Summarize the archived data without a database
python -m replay.chinook

# Re-run with Python 3.11+ and sqlite3 with deserialize support
curl -fsSL https://raw.githubusercontent.com/lerocha/chinook-database/7f67772503d71ba90f19283c38e93923addb43fa/ChinookDatabase/DataSources/Chinook_Sqlite.sqlite -o /tmp/chinook.sqlite
python -m replay.chinook --input /tmp/chinook.sqlite --rounds 21 --log /tmp/new-chinook.json
~~~

Use an unused log path. The driver checks the database digest before opening it. SQLite backup makes real copies, either in memory or in fresh temporary files with open connections. The file backend includes the effects of caching and the host filesystem. It does not simulate process restarts or demand a physical disk read on each restore.

| Median ms across 21 shuffled rounds | Memory | Files |
| --- | ---: | ---: |
| Restart every variant | 46.45 | 45.53 |
| One fixed slot after each index | 16.49 | 24.01 |
| Two slots, optimize forward work | 14.77 | 33.27 |
| Two slots, optimize total charges | 15.84 | 24.91 |
| Transaction rollback with deferred commits | 10.48 | 10.19 |

Timing includes planning, cleanup and terminal queries. Each round first times one representative path with copies. Both automatic methods share the estimated forward costs. Only the charged planner uses the transfer estimates. Adding this entire calibration pass to the two automatic methods gives 18.32 vs 19.34 ms in memory and 44.27 vs 35.86 ms for files. A forward-only deployment could omit the copy measurements. Each trial records the shared profile time, per-stage (forward, save, restore) estimates and per-method (total, planning, steps, copies) tuples. All times in the archive are nanoseconds. Rollback has no replay command counts.

With files the planner traded 32 forward steps and 25 copies for 42 steps and 18 copies. It beat forward-only planning in 20 rounds. The manually chosen index checkpoint used the same counts and beat the charged planner in 17 rounds. In memory the forward-only planner won 18 rounds. Prefer native savepoints here if separate commits can be waived. The experiment tests the cost of ignoring transfers, and supplies no estimate of how frequently the depth-first gap occurs in applications.

## Questions for independent review

1. Can a schedule keep a pending singleton reachable across a different group's paired arrival with just one slot? Check this even if it revisits old leaves or recomputes prefixes.
2. Check the separate charges for shared and distinct x occurrences in the lower bound. Try to account for two batches with one save.
3. Derive the price recurrence without the code. In particular, check a parent with several full-rank children and a zero allowance. Does bundling the lower ranks require more than one save?
4. Look for prior results that charge separately for saving and repeated restoring, permit arbitrary order and allow instantaneous slot release. See the [prior-work comparison](../docs/snapshot-prior-art.md#checkpoint-charges-and-traversal-order).

### Build the PDF

~~~sh
source_dir="$PWD/replay"
build_dir="$(mktemp -d)"
cp "$source_dir/charges.tex" "$build_dir/"
cd "$build_dir"
export SOURCE_DATE_EPOCH=1797897600 FORCE_SOURCE_DATE=1
for pass in 1 2; do pdflatex -no-shell-escape -halt-on-error charges.tex; done
~~~
