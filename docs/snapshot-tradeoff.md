# How many times must a bounded-snapshot searcher replay a witness tree?

For each fixed number $k\geq 0$ of saved configurations, the worst-case number of forward transitions to find a verified goal of slenderness cost at most $C$ is

$$
\Theta_k\!\left(C^{1+1/(k+1)}\right)
$$

in the forward-only simulator defined below. A deterministic algorithm attains the upper bound without knowing $C$. The lower bound also holds for worst-case expected work of always-correct randomized search. The construction separates zero, one, and two saved configurations, giving exponents $2$, $3/2$, and $4/3$. Constants in the lower bound can depend on $k$.

Classical pointer simulation supplies another derivation of the upper exponent. The distinct-leaf lower bound for arbitrary inspection order is the candidate research contribution. Priority and independent mathematical review remain open. [Theorem-by-theorem prior-work audit](snapshot-prior-art.md)

## Model and relation to NLUS

A rooted computation tree has zero, one, or two children at each node. Unary steps preserve prior mass, and binary steps divide it equally. The root has mass one. Write $b(u)$ for the number of binary choices on the path to $u$, and use the known slenderness cost

$$
C(v)=\sum_{u\preceq v}2^{b(u)}.
$$

The sum includes both endpoints. For NLUS, reading a program bit or executing CHOOSE can be a binary step. Machine execution and verification can contribute unary steps. A supplied program starts at mass one. In a program trie the program prefix itself is charged. The upper bound applies to either tree. The lower-bound examples are black-box trees. Transferring them to a specific universal interpreter with an explicitly given verifier would require a reduction that excludes alternative ways to obtain a witness. [NLUS tree conventions](semantic-paths.md) · [Orseau, Hutter and Lelis, §4.1](https://arxiv.org/html/2412.05196v2#S4.SS1)

The simulator exposes arity and a verified-goal flag at its active configuration. A forward step replaces that configuration with a chosen child and costs one. The scheduler can reset to the root, save the active configuration into a slot, restore a slot while retaining its contents, or evict a slot. It has at most $k$ saved configurations in addition to the active one. These administrative operations cost zero in the **forward-transition** metric. Bookkeeping can record past observations and branch bits. Only the simulator can produce a usable configuration. In particular, a path description must be executed to reconstruct its endpoint. Acceptance requires observing the flag on an active configuration. For the lower bound the scheduler may even know the whole unmarked topology.

## Upper bound by partitioning the branch choices

For a threshold $B\geq1$, set $T_B=\{v:C(v)\leq B\}$. Two facts give the algorithm. First, $|T_B|\leq B$ by the slenderness counting bound. One direct proof runs a random path using the given prior until it leaves the finite sublevel or stops. Each $u\in T_B$ is reached with probability $2^{-b(u)}$, so the expected sum of the inverse masses visited is $|T_B|$. Each realized sum is at most $B$. Second, $b(u)\leq h=\lfloor\log_2 B\rfloor$ because $2^{b(u)}$ occurs in $C(u)$. The bound concerns binary choices. A single run can contain many more unary steps.

If $h=0$, walk the admitted unary path once. Otherwise put $q=\lceil h/(k+1)\rceil$. Partition the choices on a path into consecutive groups of at most $q$ bits. Starting at the root, enumerate the $q$-bit tapes in lexicographic order. For each tape, walk the tree, checking the goal at every node reached. A child of a node with inverse mass $a$ and arity $r>0$ has cost equal to its parent's cost plus $ra$. Both children of a binary node therefore pass or fail the threshold together. A route can finish early at a leaf or at the threshold. Skip all tapes with the same consumed prefix in that case.

After $q$ choices, continue through admitted unary edges. If another admitted binary step is available, save the active configuration, recursively process the next group starting there, then discard the snapshot. Replay the next tape of the current group from its entry. The root entry is available by reset. Each other active group needs one saved entry. A path has at most $k+1$ groups, so $k$ slots suffice.

Each group entry is processed once. Indeed, the choices since its parent entry specify one tape, and shorter terminal prefixes skip all their unused suffixes. Every admitted edge belongs to exactly one group region, including the edge leading to a deeper entry. A given region runs at most $2^q$ tapes. A single tape uses each edge at most once. Charging replays to their own region gives the one-phase bound

$$
W_B\leq 2^{\lceil h/(k+1)\rceil} (|T_B|-1).
$$

This also holds for $h=0$. The counting is additive over regions even though the scheduler calls them recursively. Stopping on acceptance can only reduce the work.

Doubling $B$ from one until success gives a last threshold below $2C$ for a goal of cost $C$. Since $2^q\leq 2B^{1/(k+1)}$, the geometric sum of the phase bounds is $O(C^{1+1/(k+1)})$. For finite $B$, $O(\log(B+1))$ snapshot slots already suffice for linear forward work in $B$. At threshold $B$ the schedule can be implemented with $O((1+\min(k,\log(B+1)))\log(B+1))$ bits of counters and tape indices in addition to the active and saved configurations. State size, transfer time, verifier implementation costs, and host memory allocation require separate accounting.

## Lower bound by counting distinct leaves reached

Fix a power of two $m\geq2$. For an integer $d\geq1$ build $H_d(m)$ as follows. Start with a common unary stem of $m^d$ edges. At its end attach a balanced binary fork with $m$ tips. For $d=1$ the tips are leaves. For $d>1$ identify each tip with the root of a fresh copy of $H_{d-1}(m)$. These $m$ copies are called groups.

There are $N=m^d$ leaves. The whole tree has $(d+2)m^d-1$ nodes, since each of the $d$ levels adds $m^d$ stem edges and the binary forks add $2m^d-2$ edges altogether. Along every root-to-leaf path each of the $d$ stems contributes $m^d$ to slenderness, since deeper, shorter stems have larger inverse mass. The binary steps across the path contribute $2+4+\cdots+2^{d\log_2 m}=2m^d-2$. Adding the root gives **the same cost at every leaf**, $C_d=(d+2)m^d-1$.

**Lemma.** Any run starting at the root with empty slots, using at most $d-1$ slots and visiting $j$ distinct leaves of $H_d(m)$, makes at least $mj$ forward transitions. It may choose the leaves and their order, interleave subtrees, and move its checkpoints.

**Proof.** For $d=1$ the searcher has no saved configuration. Each new leaf requires another traversal of the length-$m$ stem. Now assume the assertion for $d-1$ and consider $d\geq2$. Call a group *captured* if at some instant the active configuration and all $d-1$ saved configurations lie in it, with every slot occupied. Let $g$ be the number of groups ever captured.

Order these groups by time of first capture. Reaching the first requires traversing the common stem. Immediately after a first capture all configurations available for restoration lie inside that group, apart from the implicit root. To reach a different group before its first capture, a configuration must descend from a fresh root reset through the entire common stem. Even if the searcher builds intermediate checkpoints on its way, it must execute each stem edge during this interval. The $g$ intervals are disjoint. This charges at least $g m^d$ top-stem transitions. The captured groups contain at most $g m^{d-1}$ distinct visited leaves, so this charge pays at least $m$ per such leaf.

A group never captured contains at most $d-2$ saved configurations at every instant. Creating the last local copy would require the active configuration to be there too. Project the run onto this group. An entry along its parent edge can be simulated by a free reset to the group root. An entry by restore uses an existing local snapshot. Saves, evictions, and forward steps internal to the group carry over, including evictions while the active configuration is elsewhere. Thus the projected execution is feasible with $d-2$ slots, initially empty, and pays only for edges inside this group. By induction it pays at least $m$ per distinct local leaf. These edges are disjoint from the top stem and from the other groups. Summation proves the lemma. ∎

Hide a single verified goal at a leaf. On the all-reject transcript, any complete searcher must eventually inspect each leaf, since an uninspected leaf could be the goal. Mark the last first-visited leaf. The transcript agrees up to its inspection, so the lemma forces at least $m^{d+1}$ transitions. Set $d=k+1$. This is $\Omega_k(C_d^{1+1/(k+1)})$. Successive powers of two in $m$ change $C_d+1$ by the fixed factor $2^d$. Monotonicity of worst-case work over instances with a goal of cost at most $C$ extends the bound to all sufficiently large budgets.

**Hidden witnesses and randomization.** Choose $s$ marked leaves uniformly without replacement, $1\le s\le N$. Fix the searcher's random choices and consider the order in which leaves would first be inspected on the all-reject transcript. The expected rank of the first marked leaf is $(N+1)/(s+1)$, since the $s$ marked positions split the $N-s$ unmarked positions into $s+1$ exchangeable gaps. For a searcher promised $s$ marks the transcript need only be defined until the latest possible first hit, and its unvisited suffix can be completed in any order. Until that hit the real run follows the transcript. The lemma and the mandatory first stem give

$$
\mathbb E W\ \ge\ \max\!\left\{m^d,\;m\frac{N+1}{s+1}\right\}.
$$

Averaging over random choices leaves this bound unchanged for an always-correct randomized algorithm (up to null sets on the finite set of placements). Some fixed placement attains at least this expected work. In particular, with one mark randomization preserves the worst-case exponent. For uniform marks on this family the bound is tight up to a constant depending only on $d$.

**A single schedule for all ranks.** List the leaves in lexicographic order. Call a copy of $H_r(m)$ a level-$r$ subtree. Keep the post-stem fork of each current level $r \ge 2$ in one of the $d-1$ slots. When a prefix changes, restart at the deepest saved fork shared with the next leaf, dropping obsolete snapshots. At level one replay the $m$-edge stem for each leaf. With $d=1$ each leaf starts from the root. This uses the known family topology and requires no information about the marks.

The first $j$ leaves intersect at most $\lceil j/m^r\rceil$ level-$r$ blocks in lexicographic order. For $r\ge2$ each block's stem costs $m^r$ once. Each leaf pays for at most $d\log_2 m$ binary edges. Consequently, for every $1\le j\le N$ the same schedule attains

$$
W(j)\le j(m+d\log_2m)+\sum_{r=2}^d m^r\lceil j/m^r\rceil=O_d(m^d+mj).
$$

Every schedule pays at least $m^d$ for the initial stem and at least $mj$ by the distinct-leaf lemma. Thus the optimal work through rank $j$ is $\Theta_d(m^d+mj)$. Taking expectations at the first marked rank gives optimal mean work $\Theta_d(m^d+m(N+1)/(s+1))$ on this family under uniform placement. Once $s\ge m$, the expected work has the same order as the initial stem. A theorem for adversarial placement of multiple marks on general trees would require a different argument.

## Which assumptions change the conclusion?

| Perspective | Check or counterexample | Consequence |
|---|---|---|
| Description length | An explicit successful pair consisting of a program and its choice tape can be interpreted deterministically with the same trace. The gamma tape-length field costs $2\lfloor\log_2(b+1)\rfloor+1$ bits for $b$ tape bits. | An encoded witness by itself gives no separation from the corresponding deterministic pair interpreter. [Encoding theorem](path-compilation.md) |
| Information about the goal | On the same hard tree an algorithm told the winning leaf follows one path, paying $\sum_{i=1}^d m^i + d\log_2 m$ transitions. The hidden-leaf lower bound pays at least $m^{d+1}$ in the worst case. | Knowing the shape and knowing where verification succeeds are different resources. |
| State access | Give the simulator a unit-cost parent operation. A depth-first walk of $T_B$ then uses at most $2(|T_B|-1)$ edge moves with branch bookkeeping. | Cheap undo removes the superlinear replay lower bound. A VM implementation needs to price its undo data. |
| Witness multiplicity | Increasing $s$ decreases the expected rank of the first mark, while the common stem always costs $m^d$ even when every leaf accepts. | Success probability and unavoidable prefix work enter separately. |
| Metric | A snapshot might serialize a large work tape. One abstract save can cost more elapsed time than many VM steps. | The exponent governs forward transitions. The project's [serialized measurements](../checkpoint_results/VM-PROFILES.md) illustrate the additional costs. |

## Prior work and the outstanding priority question

- Orseau, Hutter and Lelis give the slenderness cost and its self-counting property. Their §3 lower bound concerns rerooting information. The fixed-slot replay analysis here uses their §4.1 cost as its parameter. [Exponential Speedups by Rerooting Levin Tree Search](https://arxiv.org/html/2412.05196v2)
- Manne et al. define the multiversion replay problem on an execution tree with checkpoint, restore-switch, and eviction operations. Their Problem 1 minimizes the cost of covering all leaves for a supplied instance. Their Theorem 1 proves NP-hardness for general input costs and cache capacity. This is the closest operational comparator found. Its hardness statement alone gives no exponent for the uniform-cost, fixed-slot subclass studied here. [CHEX, pp. 1300–1302](https://www.vldb.org/pvldb/vol15/p1297-malik.pdf)
- Mancini et al. study simulator save/restore semantics and constructing simulation campaigns for collections of scenarios under memory constraints and a specified order. Those works establish the precedent for reducing repeated prefix execution in simulators. [Simulator Semantics for System Level Formal Verification](https://arxiv.org/abs/1509.07201) · [Optimising Highly-Parallel Simulation-Based Verification](https://arxiv.org/abs/2307.15383)
- Griewank and Walther prove optimal checkpointing schedules for reversing an execution. Their requests follow the reverse order along a trajectory. Our lower-bound searcher may choose any order on independent leaves. A reduction would have to account for that freedom. [Optimal program execution reversal](https://journal.austms.org.au/ojs/index.php/ANZIAMJ/article/view/616)
- Jumping automata for graphs likewise reach positions by forward moves and jumps to pebbles. Directed reachability bounds in that literature charge a particular automaton space measure and admit graphs with cycles and multiple parents. A hard directed graph need not yield a hard outward tree of comparable slenderness. [Time–Space Lower Bounds for Directed st-Connectivity on Graph Automata Models](https://doi.org/10.1137/S0097539795294402)

A [follow-up audit](snapshot-prior-art.md) derives the upper exponent from earlier work with the exact slot count. It compares the lower-bound hypotheses and specifies how an older free-order covering theorem would imply the remaining candidate result.

## Reproducing the finite checks

Run from the repository root with Python 3.10 or later.

```sh
python snapshot_tradeoff.py
python -m unittest discover -s tests -p test_snapshot_tradeoff.py
```

The first command constructs the trees, independently sums path costs, and counts all forward steps of the threshold scheduler in a single full-coverage phase at the leaf cost. For the three smallest examples it also computes the exact minimum over all schedules using 0–1 breadth-first search on (active node, saved set, visited leaves). Here the simulator has unit edges and the test harness knows the tree. The search algorithm sees only its forward interface.

| $m$ | Slots | Leaves | Leaf cost | Proven cover lower bound | Exact minimum | Scheduler transitions |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 0 | 2 | 5 | 4 | 6 | 6 |
| 4 | 0 | 4 | 11 | 16 | 24 | 24 |
| 2 | 1 | 4 | 15 | 8 | 17 | 32 |
| 4 | 1 | 16 | 63 | 64 | 114 | 200 |
| 8 | 1 | 64 | 255 | 512 | — | 1,344 |
| 2 | 2 | 8 | 39 | 16 | 41 | 72 |
| 4 | 2 | 64 | 319 | 256 | — | 1,112 |

The additional exact minima for the eight-leaf, two-slot and sixteen-leaf, one-slot trees come from the finite audit below. For the four-leaf, one-slot nested tree, the exact minimum work to reach one, two, three, and four distinct leaves is 8, 9, 13, and 17. The scheduler's 32-step full traversal shows the gap between a worst-case exponent and an optimal schedule for a given small instance. The tests also try every ordered unary/binary tree through seven nodes, every integer threshold through its largest node cost, every goal placement and the no-goal case, with zero, one, and two slots. They check acceptance and the per-phase step inequality. All these controls concern abstract transitions. The mathematical lower bound relies on the induction above.

### Checking adaptive checkpoint placement and first-hit time

Run `python snapshot_lemma_check.py` for the small trees. Add `--extended` to include $H_2(4)$, which uses over 1 GiB of memory and can take several minutes. The graph contains every interior point on the long stems, so a searcher may save a partly traversed stem, re-enter a group, or evict a local copy while active outside. Reset, save, restore and evict are separate zero-cost moves. The active configuration and the saved set remain distinct. A branch move consumes one forward step. Storing the root or duplicate copies gives no additional restore target. The graph construction is checked against the existing single-rank oracle on smaller trees.

| Tree and slots | Exact minimum work to inspect $j=1,2,\ldots,N$ leaves | Optimal mean to one uniform mark |
|---|---|---:|
| $H_2(2)$, one | 8, 9, 13, 17 | 13 |
| $H_3(2)$, two | 17, 18, 22, 23, 32, 33, 37, 41 | 241/8 |
| $H_2(4)$, one | 24, 25, 27, 29, 36, 43, 50, 57, 65, 72, 79, 86, 93, 100, 107, 114 | 281/4 |

The last tree has 62 edges. Visiting all 16 leaves requires at least 64 steps by the lemma and exactly 114 by exhaustive optimization. Each column entry for a given $j$ is minimized separately. To get the mean time to a uniform hidden mark, the searcher must use one policy until a flag succeeds.

For $s$ marks, every forward step after $i$ distinct leaf inspections contributes to exactly $\binom{N-i}{s}$ placements on the all-reject order. Charge that amount per forward step and zero per administrative action. The total along a full cover is the sum of first-hit times over all placements. Steps after all possible first hits receive zero weight. Dijkstra's algorithm therefore gives the optimum expected work after division by $\binom Ns$. Randomizing a policy cannot improve this average because it mixes deterministic policies. For a single mark only, symmetry also identifies this uniform optimum with the randomized minimax value on each fixed tree: randomly applying a leaf-transitive tree automorphism to an optimal policy gives every marked leaf the same mean cost.

For example, on $H_2(2)$ the minima at the four individual ranks sum to 47, while the smallest achievable sum of first-hit times is 52. Saving the fork above the two leaves in each group produces hit times 8, 9, 17 and 18. The exact optimal means for one, two, three and four uniformly placed marks are 13, 59/6, 33/4 and 8. On $H_3(2)$ the corresponding checks for one, two, seven and eight marks give 241/8, 169/7, 137/8 and 17. The finite checks test the spending inequality on small trees. The induction supplies the statement for unbounded $m$ and $d$.

### First verified acceptance on the repository VM

Run `python snapshot_vm_study.py`. The same threshold algorithm drives the existing binary-choice VM on the six-bit echo program, with eight delay instructions. For each of the 64 possible targets it doubles the threshold from one until the equality verifier accepts. The program is supplied, so its description length is outside this experiment. The adapter serializes real VM configurations using the existing snapshot format. The table sums work and transfer bytes across the 64 separate first-witness runs. The last column is the largest simultaneous saved payload in any run.

| Slots available | Targets verified | VM transitions | Bytes written | Bytes restored | Peak saved bytes |
|---:|---:|---:|---:|---:|---:|
| 0 | 64 | 290,637 | 0 | 0 | 0 |
| 1 | 64 | 186,173 | 300,240 | 598,192 | 81 |
| 2 | 64 | 141,005 | 163,432 | 683,376 | 79 |

The second slot budget reduced transition work while increasing total restored bytes over the one-slot budget. Changing the budget also changes where the algorithm takes snapshots, so peak saved payload need not grow on this small workload. These measurements demonstrate the scheduler on verified executions. Worst-case tightness follows from the opaque-tree construction. An unrestricted program can read this particular equality target directly.
