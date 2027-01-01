# Does prior work imply the fixed-snapshot replay bounds?

**Finding, 1 December 2026.** Classical pointer simulation, adapted to the current path of a directed tree, yields the upper exponent with the exact NLUS slot count. The lower exponent already occurs in optimal *ordered reversal*. Among the results checked, we found no derivation of the matching lower bound for *free-order leaf inspection* with opaque configurations and unrestricted bookkeeping. The contribution to assess for priority is the distinct-leaf lower bound in that model and its consequence for hidden witnesses. [Theorem and simulator operations](snapshot-tradeoff.md)

## Deriving the upper bound from earlier work

Let $T_B$ be the subtree of nodes of slenderness cost at most $B$. It has at most $B$ nodes. A virtual depth-first search uses at most $2(|T_B|-1)$ parent/child moves and inspects each admitted node. Arity and the stored path cost suffice to decide whether a child is admitted before taking the edge. This is an online traversal. It needs the threshold and local observations alone. [Orseau, Hutter and Lelis, §4.1](https://arxiv.org/html/2412.05196v2#S4.SS1)

In the authors' preprint of *Backing up in Singly Linked Lists*, Theorem 1 simulates $d$ bidirectional pointers over length $n$ with $(p-1)d+2$ one-way pointers and time $O(n+n^{1/p}t)$ for $t$ simulated steps, for fixed integer $p\ge1$. The proof keeps the head permanently accessible, has one temporary pointer, and uses ancestor positions at progressively larger distances. For $d=1$ and $p=k+1$, these are exactly the resettable root, the active configuration, and $k$ saved configurations. A bound stated with an unspecified constant multiplying $k$ would be insufficient for this substitution. [Ben-Amram and Petersen, author preprint, §3, Theorem 1 and Lemma 1](https://amirben.bitbucket.io/research/downloadable/backing.ps.gz) · [Journal publication](https://doi.org/10.1145/1162349.1162353)

The list theorem needs a translation because DFS changes branches. Apply its position arithmetic to *depth on the current root-to-cursor path*. Record the child choices on that path. The simulated cursor is a depth counter. All saved positions are ancestors in nondecreasing depth order. A right shift of a saved position moves toward the virtual cursor along the recorded route. A left shift restores an outer position and replays forward to the required depth. In either case the temporary pointer performs the replay and the result may overwrite the old slot. No other usable configuration is needed. A virtual parent move adjusts the positions as in the list proof before the obsolete path suffix is discarded. At a fork, all surviving positions are common ancestors of either next child. Changing the child choice therefore preserves the invariant. This use of recorded child choices for replay on an implicit directed tree is explicit in Matias and Porat. [Matias and Porat, §§5 and 7, especially “Traversals of implicit trees”](https://arxiv.org/pdf/cs/0306104)

The shift costs depend on distances between positions and the sequence of unit depth changes. They are the same as for a cursor making that depth walk on a list of length $B+1$. The list size is only a bound for choosing the interval widths. Use the known $B+1$ directly, so no preliminary exploration is needed. Reading the current node or checking its flag can be done on materializing the cursor in the temporary position. With $O(B)$ virtual moves and inspections the resulting phase uses $O_k(B^{1+1/(k+1)})$ forward transitions. Doubling thresholds up to the first success gives $O_k(C^{1+1/(k+1)})$ for a goal of cost $C$. This is a derivation from published techniques within the forward-transition metric. The branch-count partition in the [project proof](snapshot-tradeoff.md) also gives the more specific phase bound in terms of the number of admitted edges and maximum number of choices.

## Why the lower bounds require a different check

| Earlier result | What its lower bound or optimality establishes | Test against free-order search |
|---|---|---|
| Griewank and Walther, Proposition 2 and eq. (6) | Optimal uniform-cost reversal of a trajectory of length $L$ has recomputation cost of order $L^{1+1/c}$ for fixed $c$, with the starting state retained in the schedule. | A unary path of $L$ edges with a single marked endpoint costs exactly $L$ forward transitions to search even with zero saved slots. Reversal requires revisiting the intermediate states in a prescribed order. The same path cannot witness the search lower bound. [Source](https://journal.austms.org.au/ojs/index.php/ANZIAMJ/article/download/616/484) |
| Ben-Amram and Petersen, preprint Theorem 3 | The hard program outputs the input list in reverse, in a model restricting pointer variables and counter storage. | A hidden goal requires one observed acceptance, and NLUS permits non-configuration bookkeeping. Both the output obligation and the information restriction enter the comparison. [Source](https://doi.org/10.1145/1162349.1162353) |
| Manne et al., CHEX, Problem 1 and Theorem 1 | Finding an optimal full-coverage replay plan is NP-hard for general cell costs, checkpoint sizes and cache budget. The leaf order may be chosen. | This is the closest match for the objective. Hardness of computing a plan gives no numerical lower bound on the number of forward transitions executed by an optimal plan on uniform-cost trees with fixed $k$. [Source](https://www.vldb.org/pvldb/vol15/p1297-malik.pdf) |
| Mancini et al., Definitions 3–4 and Propositions 2–3 | They formalize shortest memory-bounded simulation campaigns. Proposition 2 obtains shortest campaigns for every prescribed scenario order when simulator memory is unlimited. Proposition 3 proves optimality of their generated campaigns once memory reaches an instance-dependent threshold. | To imply the NLUS lower bound, every choice of order and checkpoint placements would have to be expensive on the same fixed-slot family. [Source](https://arxiv.org/pdf/2307.15383) |
| Ben-Amram and Petersen, *CONS-Free Programs with Tree Input*, Theorem 4 | A nonrecursive CONS-free program without a pointer-equality test cannot recognize EVEN, even under a promise of at most one odd node. | Its indistinguishability argument on balanced trees restricts the controller's possible configurations. With a branch-bit counter the NLUS scheduler can enumerate all paths on such a tree from the root. [Author preprint](https://amirben.bitbucket.io/research/downloadable/nocons-icalp.ps) · [Publication](https://doi.org/10.1007/BFb0055060) |
| Cook and Rackoff and subsequent jumping-automaton work | Directed-tree obstructions already occur in the maze-threadability literature. Space includes the controller as well as the pebbles. | A lower bound on total automaton space cannot be substituted for forward work at fixed snapshot count with free control information. Later directed-connectivity time–space bounds also require their specified space and graph parameters. [Cook and Rackoff](https://doi.org/10.1137/0209048) · [Barnes and Edmonds, discussion of outward trees, p. 2](https://www.cse.yorku.ca/~jeff/research/jag/greg.pdf) |

## A criterion for an earlier theorem to settle the question

On a fixed finite tree, consider a deterministic searcher that sees goal flags only by inspection. On the transcript where each flag is false, its order of first inspections defines a cover. Mark its last newly inspected leaf. All observations before reaching it stay the same. Consequently, an earlier **execution-work** lower bound for covering all leaves in *any* order would transfer to worst-case single-goal search, provided its primitive operations allow every schedule under consideration and its hard trees have the right witness cost. An offline lower bound valid even for schedules given the unmarked topology is sufficient.

For example, an $\Omega_k(n^{1+1/(k+1)})$ bound for such cover on an infinite family of $n$-node trees with maximum leaf cost $O(n)$ would supply the deterministic lower exponent on that family. A bounded ratio of consecutive family sizes would also extend it to all large budgets. Tree size alone gives no such cost guarantee. A binary comb with $h$ forks has $2h+1$ nodes but a deepest leaf of cost $2^{h+1}-1$. In our nested-stem construction every leaf has cost exactly equal to the tree's node count. For the randomized extension one also needs a distributional argument covering the searcher's freedom of order. The distinct-leaf lemma provides one by charging for every prefix of first inspections. [Hard family and lemma](snapshot-tradeoff.md#lower-bound-by-counting-distinct-leaves-reached)

The endpoint $k=0$ also has a direct elementary example. Take a common stem of $m$ unit edges followed by a balanced binary fork of $m$ leaves. With only root reset, each distinct leaf costs at least another $m$ steps. Full coverage costs at least $m^2$ while every leaf costs $3m-1$ in slenderness. The substantive priority question is the hierarchy for positive fixed $k$.

**Search scope.** We inspected primary material on pointer/list simulation, directed-tree backtracking, optimal reversal, bounded-memory simulation campaigns, execution-tree replay and restricted tree automata. We also screened work on read-only traversal, visiting pebbling and directed connectivity, and the titles in the OpenAlex forward-citation lists for CHEX and the list-traversal papers, including conference and journal versions. Index coverage and title screening cannot establish universal priority. Searches around an equivalent free-order covering theorem are still relevant even if its authors never use “checkpoint” or “Levin”. [CHEX citation query](https://api.openalex.org/works?filter=cites:W4283328246) · [List traversal citation query](https://api.openalex.org/works?filter=cites:W2036247450)

## Deadline success and placement

With a fixed deadline, a search schedule on the all-reject transcript determines a set of inspected leaves. The searcher wins against a marked set exactly when the two sets intersect. Uniform placement gives the same success probability to all feasible sets of the same size. To bound worst-case success, choose a placement distribution under which every feasible inspection set has small probability of a hit. Hellerstein, Lidbetter and Pirutinsky's framework gives a computational route to the value of this game if one can maximize the hit probability against a supplied distribution over placements. The best-response problem here is to find a legal replay schedule under the given slot and forward-step budgets. An oracle based on box-ordering costs would require a separate justification. [Best-Response Oracles, §§2–3](https://arxiv.org/abs/1704.02657v4)

Lidbetter and Lin compare concealment by an adversary with concealment by nature. Their objective is the cost of finding all the hidden objects and they charge for opening boxes. The NLUS deadline game pays once for a hit, while inspecting another leaf may require replaying a prefix. [Searching for Multiple Objects in Multiple Locations, §1](https://arxiv.org/abs/1710.05332)

Orseau, Hutter and Lelis use uniform placement over candidate solution nodes in their lower bound with clues. Theorem 3 charges distinct visits over that candidate set. In the nested-stem deadline example, the hider samples a group and marks every leaf in it. The work bound charges distinct groups with inspected leaves. The grouped placement preserves the same marginal probability of a mark at each leaf as the uniform placement, but changes which leaves tend to be marked together. [Rerooting Levin Tree Search, §3](https://arxiv.org/html/2412.05196v2#S3)

Tuero et al. use state-space clusters to set rerooting weights. Their global scheme can retain an explicit graph of expanded states and Theorem 3.1 bounds time as a function of the number of expansions and maximum depth. To use that scheme for NLUS at a fixed slot count, each selected search node would have to be reconstructed from the root or a saved configuration. The expansion count alone leaves that work unpriced. [Structure-Induced Information for Rerooting Levin Tree Search, §§3.1–3.2](https://arxiv.org/abs/2605.30664v2)

## Audit of the fixed-slot results, 13 December 2026

The audit starts from [the merged paper at 44e3b85](https://github.com/EF-Code/non-deterministic-levin-search/blob/44e3b85/manuscript.tex). It checks the case of exactly $m$ hidden marks, $k\ge2$ fixed, $N=m^{k+1}$ and deadlines of order $N$. The number of observation windows stays fixed as $m$ tends to infinity. The grid refinement in Theorem 7 comes afterwards. The priority question remains open.

### Attempts to break the accounting

* **Carry a partially executed stem across a window boundary.** At the cut, at most $k+1$ top groups contain the active or saved configurations. Discarding their union over $J$ windows loses at most $J(k+1)/m$ of the uniform hard distribution. A saved configuration above the groups can spare the first top-stem traversal of a window. After capture, all copies and the active configuration are inside the captured child, so each new distinct top capture still needs another full stem. The capture charges serve to discard exceptional copies. The window work inequality then counts the actual stems and internal work once.
* **Concentrate most work in a few copies.** The hypergeometric approximation is uniform on bounded effort intervals. Above effort $A$ the excess hit probability over $1-e^{-x}$ is at most $e^{-A}$. In the prefix result the tangent gap also grows linearly for large effort, which controls the mean contribution of rare expensive copies.
* **Split visits between two windows.** For the retained copies, both visits pay the setup cost. If $n$ windows inspect a copy and its total excess effort is $v$, the tangent bound in Proposition 8 charges an additional $e^{-u}(k-1)(n-1)$ when $n\ge1$. An optimal terminal policy therefore revisits a vanishing fraction across any fixed earlier cut. This argument uses $k\ge2$.
* **Change the distribution between deadlines.** The same experiment chooses one uniform copy of $H_2(m)$ and marks uniform blocks within it before the policy draws its coins. The earlier and later probabilities are evaluated on the same all-reject transcript. The upper bound for a prefix follows by averaging over both the copy and the coins with that common distribution.
* **Round cumulative effort independently in each window.** This could charge an extra visit even on a zero increment. One common uniform shift per path preserves monotonicity and all zero increments. Before capping, each cumulative effort has the correct mean, so every expected increment does as well.

### Checking the numerical witnesses

Run `python -I -S audit/verify_mean.py` from the repository root. [The certificate](../audit/mean-certificates.json) stores one time price and a list of transfers per epoch, in units of $10^{-12}$. Each transfer specifies the old level, the new level and the mass moved. The data came from the default grid in [the solver](../snapshot_mean.py). Active flow was paired with its starting levels, retaining only moves to strictly higher levels. Unmoved mass stays at its old level. The particular pairing and LP optimum are immaterial once the witnesses have been checked.

[The verifier](../audit/verify_mean.py) minimizes the priced path cost by considering every possible destination at every stage. It checks each schedule by keeping next-epoch arrivals separate until the current epoch has finished. The upper bound charges the actual mean duration of each stage, so the schedule may have a different duration from the nominal LP grid. The checker evaluates Taylor polynomials of degrees 79 and 80 directly at every level using rational arithmetic. The solver's own check propagates bounds on successive powers of $e^{-1/12}$. Both methods give the following outward bounds on the limiting optimal worst-case mean divided by $N$.

| Slots | Lower | Upper |
|---:|---:|---:|
| 2 | 2.85649 | 2.90043 |
| 3 | 3.51132 | 3.55949 |
| 4 | 4.11465 | 4.17553 |

### Prior results checked against the new claims

* **Search games.** Clarkson, Lin and Glazebrook prove that an optimal searcher can mix at most $n$ Gittins sequences in their $n$-location game. Each search there has a specified time and an independent detection probability. In NLUS a group visit can pay once to expose many local probes, and the success probability depends on the hidden allocation of marks. To transfer a sequence theorem one would need to account for the cost of leaving and re-entering a group and the shared ancestor snapshots. [A Classical Search Game in Discrete Locations, Definition 1 and Theorem 10](https://arxiv.org/abs/2103.09310v1)
* **Incremental maximization.** Bernstein, Disser and Groß compare an ordering with independently optimized sets of each cardinality. Disser et al. study a continuous version and randomized competitive ratios. Here a sibling pair and a cross-half pair on $H_2(2)$ have equal cardinality and take 9 and 12 steps respectively. A cardinality benchmark alone loses this distinction. [General Bounds for Incremental Maximization, §1](https://arxiv.org/abs/1705.10253v3) · [Incremental Maximization via Continuization, Definition 13 and Theorem 6](https://arxiv.org/abs/2305.01310v1)
* **Submodular coverage.** For a fixed prior the hit objective has diminishing returns. Bienkowski et al. bound competitive ratios for a single ordering across all cardinalities. For deterministic inspection sets the pointwise minimum over all $m$-mark placements instead jumps from zero to one when the set size reaches $N-m+1$. For $N>m$ this violates diminishing returns. The randomized minimax problem also lets the searcher mix sets before the worst fixed placement is evaluated. [Incremental Submodular Maximization, Theorems 1.1 and 1.2](https://arxiv.org/abs/2606.28558v1)

The search screened title and topic matches on incremental optimization, search allocation, imperfect detection, switching costs and travel costs through OpenAlex, then checked the linked arXiv papers.

### Search with switching costs

Theorem 9 compares two search problems after subtracting the tree's mandatory initial stem. The common object is the set of probabilities one policy can guarantee at a fixed finite list of deadlines as $m$ grows. The comparison also gives the same limiting worst-case mean after that subtraction.

| Source and evidence | What carries over | What still needs a tree argument |
|---|---|---|
| Lössner and Wegener, [Discrete Sequential Search with Positive Switch Cost](https://doi.org/10.1287/moor.7.3.426) (1982), published abstract | One object in boxes, known prior, overlook probabilities, inspection costs, switching costs and an expected-cost objective. | The setup charge of $k-1$ per positive effort increment in the limit has to be justified from shared stems and a bound on live snapshots. |
| Wegener, [Optimal search with positive switch cost is NP-hard](https://doi.org/10.1016/0020-0190(85)90108-5) (1985), bibliographic record and the account in §III of the paper below | Chakraborty et al. attribute hardness even with constant overlook probabilities and inspection costs to this paper. That description leaves the switch costs unspecified. | Hardness of computing an optimal schedule does not by itself give a bound on the work of every schedule. The original full text remains unchecked. |
| Chakraborty et al., [Provable Methods for Searching with an Imperfect Sensor](https://arxiv.org/abs/2410.06069v1) (2024), Lemma 1 and proof of Theorem 11 | Conditional on a hidden location, successive independent misses multiply. With identical costs, equal prior and a fixed number of locations visited, balancing inspection counts maximizes final success. | Their travel problem uses planar distances. In our symmetric example a run costs the same to start at each box. In a tree even the local detection rate depends on where the marks are hidden. |

The choice of parameters in Theorem 9 is part of this comparison. A box run costs $(k-1)/m$ to start, and $mx$ inspections cost $x/m$ and miss the object with probability $e^{-x}$ when $mx$ is an integer. In the tree, effort $x$ in a top group means about $mx$ probes **in every copy** of $H_2(m)$ there. The upper bound randomly permutes a common list of efforts across groups. The lower bound instead hides all marks in one uniform copy with random marked blocks. Both arguments must hold across the same time windows.

Two details matter for interpreting the result.

* A run spanning a cut can avoid a second charge. At most $J-1$ boxes have such runs across $J$ windows on any given all-miss transcript. The proof discards those boxes under the uniform prior. In the tree the corresponding estimate also needs the capture argument from Theorem 7. The proof holds for fixed $J$ and $k$.
* For expected cost, taking the worst hiding position separately at each deadline could overstate the cost against a single fixed position. The lower bound integrates survival against one uniform prior over boxes. The upper bound uses one permutation for all times and repeated sweeps for the tail.

Run `python snapshot_switch_search.py` for the single-deadline calculation. Its finite optimization uses the decreasing gain from each additional inspection. For a target $p$, write $f$ and $x$ for the optimal fraction and effort from Theorem 6. Averaging the efforts on visited boxes and using concavity gives a lower bound $f(k-1+x)$ on the finite box deadline. Rounding up to $\lceil mf\rceil$ boxes and $\lceil mx\rceil$ inspections each gives an upper bound $(f+1/m)(k-1+x+1/m)$. The script optimizes over integer counts and evaluates the probabilities in floating point. [The tests](../tests/test_snapshot_switch_search.py) enumerate all inspection sequences through 21 ticks, including returns, for two to four boxes and $k=2,3$.

The symmetric allocation calculation has a clear precedent. Whether an earlier result implies the joint limit for the replay model or the free-order coverage lower bound remains open.

### Ordering visits to bound expected work

Theorem 10 applies [Cole, Correa, Gkatzelis, Mirrokni and Olver, Lemma 3.1](https://arxiv.org/abs/1010.1886v3). Their norm formula represents weighted completion time under Smith’s rule. They use weights on intervals of length processing time divided by weight. Using processing times on intervals of reciprocal length gives the same pair contribution, the smaller of the two possible delay costs. Here a job is a visit, its processing time is the setup plus inspection effort, and its weight is the probability mass detected during the visit. The scheduling identity and the ordering rule are established results.

Three points require checking to apply the identity.

* **A detection can occur partway through a visit.** For a lower bound count only delays from preceding visits. For an upper bound charge the whole detecting visit. Up to a fixed effort cutoff $A$, the gap from charging a visit's own duration is at most $(b+A)/m$ before rounding. The proof takes the limit in $m$ first.
* **Visits to a box are ordered.** Sorting individual visits by decreasing rate could put a second visit before the first. For an adjacent increase in rate the merged visit saves a setup and has rate at least as large as either original rate. The summed pair cost against every other path can only fall. Repeating this finite operation gives paths that can be sorted while preserving their internal order. This uses the exponential miss law.
* **A box may have very many short visits.** Rounding the survival probabilities without bias preserves the expected mass detected by each visit. Coupling the rounding along a path prevents negative increments. The expected setup cost cannot increase, and the expected extra inspection cost per visit is at most $\eta^2/8$. Since each visit already pays $b=k-1>0$, dividing by $b$ bounds the relative error independently of the number of visits.

#### Reproducing the intervals

Run `python -I -S audit/verify_rates.py`. The [certificate](../audit/rate-certificates.json) lists pairs of a nonnegative integer weight and a strictly increasing list of effort levels in units of $1/64$, starting implicitly at zero and ending at 1280. The [checker](../audit/verify_rates.py) divides by the actual sum of weights for each slot count. It bounds the squared norm from above, then computes the minimum linearized cost over **all** paths using 819,840 edges per slot count. Pair costs use the smaller of two integer products. Sorting hit-to-cost ratios permits evaluation by two cumulative sums. For integer costs at most $M$, distinct ratios differ by at least $1/M^2$ in the scaled units, so flooring after multiplication by $M^2$ keeps the order exact.

| Slots | Earlier time-grid bounds | Visit-order bounds | Mixture paths |
|---:|---:|---:|---:|
| 2 | 2.85649 to 2.90043 | 2.899876 to 2.899939 | 272 |
| 3 | 3.51132 to 3.55949 | 3.557499 to 3.557546 | 282 |
| 4 | 4.11465 to 4.17553 | 4.168191 to 4.168233 | 278 |

To regenerate proposals, run `OPENBLAS_NUM_THREADS=1 python snapshot_rates.py > proposed.json` with NumPy and SciPy. The [proposal code](../snapshot_rates.py) adds a path of low linearized cost and refits nonnegative weights by regularized least squares. For speed it tries increments from one to six, permitting a shorter last increment. Solver tolerances, restrictions on proposed paths and stopping criteria can affect the mixture. The verifier uses none of those restrictions. It reads the archived file by default. To check a new proposal without replacing the archive, run the following command from the repository root.

```sh
python - <<'PY'
import json
from audit.verify_rates import verify
with open('proposed.json') as f:
    proposals = json.load(f)
for k in (2, 3, 4):
    print(k, verify(k, proposals[str(k)]))
PY
```

The intervals concern the limiting optimal worst-case expected time divided by the initial stem length, including that stem. The proof also shows strict improvement over limiting full sweeps with equal effort within each sweep. The comparison does not establish optimality of the proposed finite mixtures or historical priority for this reduction.

### Expected work under deadline constraints

Theorem 11 asks which success probabilities one policy can guarantee while minimizing its worst-case mean. [Mikula and Kulich, equations (2)–(5)](https://arxiv.org/abs/2512.20711v1) also combine expected detection time with a detection requirement. They impose a probability threshold by the end of a geometric route, with visibility and travel time determined by the environment. Our deadlines are fixed externally and the mean includes the full cost of continuing after a miss. The targeted search for scheduling and imperfect-detection results does not settle priority.

The calculation uses two familiar facts. A fractional budget buys the largest hit mass by taking the highest rates first. The minimum-norm point of a closed convex set in a Hilbert space is unique. To apply them to this search problem, the proof checks both directions.

* To bound an arbitrary policy, take endpoint survivals under one hard prior. The finite-window law of Theorem 9 can depend on the grid. Appending unit sweeps controls its tail, and weak compactness gives a single limiting function satisfying the finitely many required inequalities.
* In the other direction a fractional schedule need not respect path order. The merger in Theorem 10 preserves every fractional budget guarantee. Assign each position to a physical group by a single uniform permutation and process visits in position order within equal-rate batches. This makes every prefix independent of the placement before the permutation. The same sequence realizes the sharp guarantees at all fixed times. Uniqueness applies to the minimizing function. Different policies can realize it.

Proposition 12 uses the high-target regime $u\ge z$ of Theorem 6. Equality in the tangent bound forces every positive visit before the deadline to have effort $u$ and every path to have exactly one such visit. This is a statement about the limiting effort law. Because every path then has survival $e^{-u}$, all suffix hit masses scale by that common factor with no change in the suffix work budgets. At smaller targets some paths can be idle and the same factorization does not follow.

Run `python -I -S audit/verify_profile.py` to check the new intervals. The [checker](../audit/verify_profile.py) computes fractional prefixes separately with lower and upper hit masses, including their potentially different rate orderings. It adds the missing tail on the upper side and uses the distance to the minimum-norm point to enclose the optimal curve. Its constrained-mean calculation uses the bounds on the original mean and exponential directly. The two-slot example requires at least $3.194163-2.899939=0.294224$ extra stem lengths of expected work to attain the best deadline guarantee at five stem lengths. [The figure](../outputs/profile.pdf) shows the effect over multiple deadlines. The black envelope optimizes each point separately.

### Early deadlines and the two turning points

Theorem 13 asks how much mean work is required to attain the **best** success probability at each deadline. The target changes along the curve. If the target instead stays fixed, moving its deadline later cannot increase the minimum mean.

[Clarkson, Lin and Glazebrook, equation (21) and the paragraph below it](https://arxiv.org/abs/2103.09310v1) explain how equal residual miss factors restore the prior distribution in a cyclic search. [Chakraborty et al., Section II](https://arxiv.org/abs/2410.06069v1) distinguish maximizing detection by a deadline from minimizing expected detection time. These precedents help explain the objectives and the posterior update. The priority question for the joint constraint under replay costs remains open.

For an early deadline a fraction $q$ receives one visit of effort $z$ and the remaining fraction receives none. After a miss, a previously visited location has $\rho=e^{-z}$ times the residual weight of an untouched one. The full sweep resets all relative weights when $q=1$. At $0<q<1$, optimizing the continuation requires keeping both classes in the same work budget. Scaling the hit masses for the visited class leaves its visit costs unchanged. The resulting energy already includes the probability of reaching the continuation.

The [half-sweep archive](../audit/half-certificates.json) gives triples of integer weight, untouched path and previously visited path. Each path starts implicitly at zero and lists cumulative **additional** effort in units of $1/64$. Pairing two paths in a row is just a way of storing two marginals with common weights. Any two finite mixtures can be represented by taking their product.

Run `python -I -S audit/verify_early.py` for the intervals. The [checker](../audit/verify_early.py) uses the degree-48 exponential series and bounds its positive tail by a geometric sum on $[1,4]$. Bisection brackets each root. It uses the old mean intervals to enclose the second turning point. For the half-sweep continuation the [rate verifier](../audit/verify_rates.py) computes two shortest paths against the same mixture and averages their costs. Two regression tests check the normalization. Giving both classes identical paths and residual factor one reproduces the original bounds. A second class with zero residual weight leaves only the untouched-untouched quarter of the ordered pairs contributing to the energy.

| Slots | First turning point, deadline / N | Mean / N | Second turning point, deadline / N | Mean / N |
|---:|---:|---:|---:|---:|
| 2 | 3.146193–3.146194 | 3.018039–3.018060 | 3.705747–3.705776 | 2.943676–2.943720 |
| 3 | 4.505241–4.505242 | 3.709310–3.709322 | 5.106787–5.106801 | 3.614200–3.614221 |
| 4 | 5.749031–5.749032 | 4.338627–4.338635 | 6.370926–6.370936 | 4.232155–4.232169 |

Times include the initial stem. The second point minimizes the mean over the late interval only. The unconstrained mean is lower in all three examples. In [Figure 2](../outputs/early.pdf), convexity gives an upper bound by interpolation between neighboring certified values and a lower bound by extending each chord outside its own interval. The lower bound also uses the unconstrained mean and the tangent at the full sweep. Numerical plot coordinates use interval midpoints for the turning times. The table gives outward enclosures.

Run `OPENBLAS_NUM_THREADS=1 python snapshot_rates.py --half > proposed-half.json` to generate new proposals with NumPy and SciPy. As with the single-class checker, the proof uses all grid edges even though the proposal code restricts its search.

### Strict cost of deadline optimality

Theorem 14 concerns a fixed number of slots $k\ge2$, the nested-stem family with $m$ marks and a fixed positive deadline after the mandatory stem. The guarantee required is the **optimal** limiting success probability at that deadline. An arbitrary smaller requirement can be compatible with minimum mean work.

The supporting linear bound uses the usual linear approximation of a convex objective, as in [Lan, equation (1.12)](https://arxiv.org/abs/1309.5550). Here the objective is half the squared norm and the remainder is exactly half the squared distance. The additional question is whether the linearized cost separates all paths forced to start with effort $z$ from the unconstrained minimizer. The ordering rule alone does not resolve this. The literature search for further deadline-specific comparisons was incomplete because the OpenAlex queries returned service errors. Priority remains open.

The proof checks three ways an apparently positive cost might disappear.

* **Very short visits.** Moving a fixed amount from only the second visit could fail if that visit is too short. Instead move the first $\delta$ units of subsequent effort, deleting any visits consumed in full. The cumulative effort at every later untouched endpoint remains unchanged.
* **Tied rates.** In a pairwise comparison the visit with smaller rate determines the hit-mass term of the minimum. At equality the same lower bound on savings holds in either orientation. Averaging the two orientations counts each required saving at least once and introduces a factor of one half.
* **A vanishing derivative.** A cubic lower bound rules out any flat initial interval, but would allow a zero initial derivative. Its role is to show that the minimizing function has essential infimum zero. Moving effort against this particular function then gives a uniform positive saving in the linearized cost. The resulting inequality applies to the full early range from zero through one sweep.

Run `python -I -S audit/verify_price.py` to check the numerical bounds. The [checker](../audit/verify_price.py) bounds the integral of a two-step function against the finite rate mixture using lower hit masses. The omitted tail is nonnegative. It subtracts the error allowed by the squared-distance bound and rounds the final lower bound down. The [tests](../tests/test_snapshot_price.py) also compare the individual pair costs before and after a transfer, including exact boundaries and transfers spanning several short visits.

| Slots | Certified lower bound on the initial derivative in the fraction visited |
|---:|---:|
| 2 | 0.002713 |
| 3 | 0.001854 |
| 4 | 0.001237 |

These are conservative lower bounds in stem lengths per unit fraction visited. For example, at half a sweep with two slots the linear inequality adds at least 0.0013565 stem lengths. The separate half-sweep certificate gives a stronger lower bound of $2.919598-2.899939=0.019659$ there. The benefit of the linear inequality is that it also applies arbitrarily close to zero.

### Initial success and imperfect graph search

Proposition 15 gives numerical bounds on the right derivative at time zero of the best success curve at minimum mean. Time starts after the initial stem and is measured in stem lengths. Take the tree limit at each fixed time first, then send time to zero. The numbers therefore describe the limiting curve. A first inspection in a particular finite tree need not have this rate.

The [initial-rate verifier](../audit/verify_initial.py) uses both sides of the mean certificate. Run `python -I -S audit/verify_initial.py` from the repository root. The two output margins check different statements.

* For the lower endpoint, integrate the square of the archived profile above the proposed cutoff. If the optimal profile vanished there, this integral alone would exceed the allowed squared distance between the two profiles. Truncating the archive before the unit tails only reduces this integral.
* For the upper endpoint, test a visit at any position in a path. Its starting effort affects its rate. At rate at least the proposed threshold its length lies in a bounded interval, and its ending survival is bounded away from zero even if it has earlier visits. The transfer of Theorem 14 can then move a fixed amount of later effort into that visit. Against an external rate above the visit's own rate, the transferred hit mass bounds both the increase in the first pair cost and the savings on the suffix. The [tests](../tests/test_snapshot_initial.py) include this case, positive starting efforts, ties and a transfer that deletes two visits.
* Center the test function only in the error term comparing the completed profiles. Both integrate to one. Centering before truncation could turn the omitted nonnegative contribution into a negative one. The verifier uses rational arithmetic, including degree-39 and degree-40 Taylor bounds and an outward square root. It checks the signs before converting the margins to decimals for display.

[Van Ee and Sitters, *Approximation Algorithms for Graph Search Problems with Imperfect Detection*](https://doi.org/10.1007/978-3-032-06706-7_15) (WAOA 2025, published 2026), §1.1 defines pathwise expected detection time (IGS-P) and deadline detection probability (IGS-O). Sections 2.1 and 2.3 give separate approximation reductions. Our box instance is a special case with unit inspection time, detection probability $1-e^{-1/m}$, and distance $(k-1)m$ between distinct vertices, including the starting vertex. The prior is uniform over the other vertices. Dividing elapsed time by $m^2$ recovers the first setup, all subsequent switches and all inspection costs. This comparison uses the random-target versions. Their adversarial formulation takes expectation over sensor outcomes only. The NLUS proof also allows private randomization.

For a direct finite check run `python -I -S audit/verify_two_locations.py`. With two possible target vertices, every policy optimal at time eight must complete two inspections at each on its all-miss path. The [checker](../audit/verify_two_locations.py) charges the forced prefix and the cheapest next 16 inspections, dropping positive costs thereafter. A competing sequence starts with three inspections, then switches after every six. The mean of this explicit sequence beats the lower bound for every deadline-optimal policy. Its own mean need not be optimal. [Tests](../tests/test_two_locations.py) compare the recurrence with enumeration through eight further inspections and check the geometric rescaling against direct costs.

The literature retry used Crossref and the previously collected citation lists for Lössner and Wegener. The full van Ee and Sitters paper was checked through its university repository. OpenAlex rate-limited the new queries. The graph model and the two separate objectives have precedents. Whether earlier work already gives this quantitative incompatibility remains open.

### One four-leaf policy across deadlines

Theorem 16 returns to the exact replay rules of Proposition 3. No limiting argument or detection noise is involved. The policy can see the topology but must use the same random search order across budgets. The two marks are fixed before the policy draws its coins.

[Disser, Klimm, Schewior and Weckbecker, §1](https://arxiv.org/abs/2305.01310v1) compare the optimum for each cardinality with the expected value of that prefix of one random order. Their competitive ratio is the optimum divided by the achieved value. We report its reciprocal. Here the budgets count forward steps, and a second leaf at the same depth can require different work depending on the saved configuration. The payoff is minimized over placements after averaging the searcher's coins. The exact four-leaf result uses these operations and does not establish priority over all tree search games.

On the original tree the following schedules have one slot. Each row is randomized by exchanging halves and independently exchanging siblings. Times count the first three distinct inspections on a run with no accepting flags.

| Schedule | Inspection times | Mean for sibling marks | Mean for split marks |
|---|---|---:|---:|
| A, save the local fork and inspect siblings first | 8, 9, 17 | 25/2 | 17/2 |
| B, save the common fork and inspect siblings first | 8, 12, 16 | 12 | 10 |
| C, cross halves then save the second local fork | 8, 12, 13 | 10 | 41/4 |

* **Minimum worst-case mean.** Mix A with probability 1/17 and C otherwise. The two columns agree at 345/34 steps. The guarantee at step 12 is 13/17.
* **Best guarantee at step 12 with least mean.** Mix B with probability 1/3 and C otherwise. The mean is 32/3 steps and the guarantee at step 13 is still 5/6.
* **Best guarantee at step 13.** Use C alone. Its mean is 41/4 and its step-12 guarantee is 3/4.
* **Best fraction of all separate optima.** Mix B with probability 1/8 and C otherwise. This gives 25/32 at step 12 and 15/16 at step 13. Dividing by 5/6 and 1 respectively gives 15/16 at both deadlines. No earlier or later deadline has a smaller fraction.

Run `python snapshot_four_leaf.py`. The [checker](../snapshot_four_leaf.py) keeps the ordered distinct inspections, the times they occurred, the current clock, the active position and the saved set. When the order and replay position agree, a history that reaches every inspection and the current state no later can perform the same continuation. This justifies deleting dominated histories without a preset work cutoff. There are finitely many replay positions and orders. Between new leaves a repeated position only adds nonnegative work. Three leaves suffice because a pair of marks cannot avoid a triple.

The checker enumerates legal moves before grouping by symmetry. It checks all six placements and solves the finite mixture problems by rational elimination at the vertices of the feasible region. For a required deadline it adds a separate lower bound for each placement payoff. Between consecutive inspection times the available payoffs are constant. [Tests](../tests/test_snapshot_four_leaf.py) check all 24 ordered triples on 27 length combinations, including returns to the first half after crossing. They also compare with an independent mask-based shortest-path calculation. The exact 1, 15/16, 1 pattern compares each slot count with its own deadline optima. At any given deadline a policy with more slots can always ignore them.

### Eight leaves with enough snapshots to avoid replay

Theorem 17 asks whether the four-leaf recovery at two slots extends to larger trees. Take a common stem followed by three binary levels with path lengths $x,y,z$ in order. The two marked leaves are fixed before the searcher draws its coins. For every slot budget of at least three, including unlimited storage, the best fraction of the separate deadline optima is $33/37$ when $x>z$ and $187/203$ when $x\\le z$. The middle length changes deadlines but drops out of the fraction. The result leaves the one- and two-slot games on these trees open.

On $H_3(2)$ the stem costs 8 steps and the remaining lengths are 5, 3 and 1. Consider the two deadlines that suffice for the upper bound here.

| Forward steps including stem | Best guarantee at that deadline | Guarantee of the simultaneous policy |
|---:|---:|---:|
| 22 | 1/2 | 33/74 |
| 30 | 15/22 | 45/74 |

At step 22 a search can have inspected three leaves in one half. This hits every pair in that half. But the three leaves already include siblings. By step 30 the search can no longer touch three different sibling pairs, since doing that with four leaves costs at least 31. For the optimal compromise, choose the orders `0145627`, `0214635`, `0246137` with respective probabilities 8/37, 13/37, 16/37 and independently swap children at each fork by fair coins. Each digit denotes a leaf numbered by its three-bit path. These probabilities work for every deadline when $x>z$.

Under uniform placement the same three slots suffice for one optimal order at all deadlines. Lexicographic traversal packs the first $j$ leaves into the fewest possible halves and sibling pairs. Under worst placement it matters which pairs of marks those leaves can miss. A common optimum fails even when the cost of every individual inspected set can be achieved by traversing each of its edges just once.

**Relation to expanding search.** [Angelopoulos, Dürr and Lidbetter](https://arxiv.org/abs/1602.06258v3) study randomized search by growing a connected set of edges from the root. They compare discovery time for a single hidden vertex with its distance from the root. [Griesbach, Hommelsheim, Klimm and Schewior](https://arxiv.org/abs/2301.03638v3) minimize a weighted sum of vertex exploration times. The rooted-subtree cost here agrees with expanding search. Theorem 17 compares first-hit probabilities for two hidden leaves against a separate minimax game at each deadline, using the simultaneous comparison discussed above for [incremental maximization](https://arxiv.org/abs/2305.01310v1). These comparisons do not establish historical priority.

**Reproduction.** Run `python -I -S audit/verify_eight.py`. The [checker](../audit/verify_eight.py) counts the 28 marked pairs in three symmetry classes and verifies that each proposed order needs at most three saved forks. It bounds the optimum at every deadline using eight distributions on the classes. A set touching $a$ halves, $b$ sibling pairs and $c$ leaves costs $ax+by+cz$ after the stem. Rewriting this as $a(x-z)+by+(a+c)z$ or $c(z-x)+by+(a+c)x$ gives nonnegative coefficients in the respective regimes. The checker covers all downward-closed families of affordable shapes for those coordinate orders, 21 per regime. This finite check includes ties and may allow extra families. The upper bound in the paper uses actual deadlines. [Tests](../tests/test_eight.py) independently check the nested-set inequalities, all mask costs on a unit-length replay tree and coverage of the deadline families on 125 length triples.

### A deadline gap at every depth

Theorem 18 compares the worst-placement success of one policy with the best guarantee available to a policy told the deadline. It applies to complete binary trees whose path lengths may vary between levels. The searcher knows the topology and number of marks. The placement is fixed before the random choices.

**A policy for any mark count.** Let $r$ be the smallest power of two at least as large as the mark count $s$. Group the leaves into subtrees of size $r$. Randomize the block order by applying the same random bitwise XOR to every block index in lexicographic order. Probe an independent uniform leaf in each block. The first pass requires one snapshot per binary level above the blocks. At each deadline this pass reaches as many distinct blocks as any policy can. A hider placing all marks in one random block bounds the optimal guarantee by the fraction of blocks reached. The searcher earns at least $1-(1-1/r)^s$ times that benchmark against every fixed placement.

For $s=r$, the probability factor is the reciprocal of the correlation gap for a uniform matroid of rank one in [Yan, Lemmas 4.2 and 4.3](https://arxiv.org/abs/1008.1843v2). In that calculation independent indicators of probability $1/s$ have probability $1-(1-1/s)^s$ of at least one success. Here selected blocks can be dependent, and marks inside a block share one probe. Conditioning on the block prefix, then averaging over its random position, connects the probability calculation to every replay deadline.

**Why more memory cannot remove the loss.** For two marks the policy gives 3/4 of every optimum using depth minus one slots. For every depth of at least three and at least two slots, the three deadlines of Theorem 17 still impose an upper bound. After paying to reach one eight-leaf subtree, spreading visits over several such subtrees cannot evade the cost of reaching quartets, sibling pairs and individual leaves. A searcher optimizing a single deadline can choose one subtree uniformly. A pair of marks spread over different subtrees is at least as easy to hit as the local worst case after accounting for that random choice.

On sixteen leaves with successive lengths 1, 2, 5, 1, a policy with seven slots attains the exact fraction 15/17. Unlimited slots have the same value. The two binding budgets below exclude any common stem.

| Forward steps | Best separate guarantee | One policy for all deadlines |
|---:|---:|---:|
| 16 | 1/4 | 15/68 |
| 23 | 7/20 | 21/68 |

This example falls below both eight-leaf values. Neither monotonicity in depth nor sharpness of the general 3/4 lower bound follows. The theorem concerns the specified tree model. Historical priority and independent proof review remain open.

**Reproduction.** Run `python snapshot_blocks.py` for the [block policy](../snapshot_blocks.py) on the replay simulator. The demonstration prints first and last probe times on all-reject runs. Run `python -I -S audit/verify_depth.py` for the [rational certificate](../audit/verify_depth.py). It evaluates all 65,536 inspected sets against four placement distributions, checks the pending forks and prefix costs of five orders, and compares their mixture to the resulting upper bounds on the separate optima. A tight comparison with a bound need not identify the exact optimum at that deadline. [Tests](../tests/test_depth.py) additionally verify the two decisive games and the inequality for all nested sets at those budgets, and check probe schedules for every mark count through depth five.

### What two bits buy on sixteen leaves

Theorem 19 minimizes over **all positive integer level lengths** on a complete binary tree of depth four with two hidden marks and at least eight slots. We compare success under worst placement with the best guarantee available separately at each deadline. A deterministic sender sees only the lengths. It selects a distribution on orders before the searcher draws private coins. No one supplies the deadline. The benchmark always knows the lengths and the deadline.

| Information available to select the order | Best fraction across lengths and deadlines |
|---|---:|
| One distribution shared by all trees | 495/571, about 86.6900% |
| One bit | At least 87.40% and strictly below 87.82% |
| Two bits | About 87.8260%, sharp |
| All four lengths | About 87.8260%, sharp |
| No advance message, order can adapt after the first leaf | About 87.8260%, sharp |

The two-bit result matches the **worst case over lengths**. Some individual trees admit higher guarantees. For instance Theorem 18 gives 15/17 on (1, 2, 5, 1). The new extremal example (300, 5, 3, 12) gives exactly 10755099489913800/12245920326195881. It lowers the upper endpoint for the infimum over all depths with sufficient memory. The general 3/4 lower bound still applies.

**Why the order restriction matters.** Proposition 20 works at any binary depth with at least half as many snapshots as leaves. Choose the first leaf uniformly and keep the forks on its path. The arities reveal every level length. On a miss, sample a fresh order from a fully informed, symmetrized policy. XOR every leaf label by the difference between the sampled first leaf and the one already visited. On the all-reject run the shift is uniform conditional on the sampled order, so the translated order has the same law. This argument preserves the distribution of first-hit times against each fixed placement. The simulator charges for every edge of the first path.

**What the computer verifies.** Run from the repository root.

```sh
python -I -S audit/verify_sixteen.py
python snapshot_advice.py
python -m unittest discover -s tests -p test_sixteen.py
```

* The [data](../audit/sixteen.json) contain integer weights, with leaf indices written as hexadecimal digits. Each entry of `menu` gives weighted orders and priors on the four pair classes. Class order runs from siblings through pairs in opposite halves. The verifier normalizes weights internally. The `upper` entries map deadlines on (300, 5, 3, 12) to mixtures of inspected sets and weights on the four class scores. Each row of `pairs` additionally specifies a length vector and a deadline.
* For the lower bounds the [checker](../audit/verify_sixteen.py) reduces costs to counts of touched subtrees of sizes 8, 4, 2 and 1. On each region of lengths, order those shapes by cost on the generating rays. Every budget gives a downward-closed family. Checking all such families can include extra cases, which only strengthens the test. The zero-bit calculation covers 1,922 families. With two bits, eight comparison outcomes map to four policies. The one-bit lower bound uses the test of whether the final length is at least the sum of the first two.
* For upper bounds the checker computes the best weighted score of any order by deleting the last leaf of each of 65,536 subsets. In a joint test, the **same order** is used for several length vectors. Every pair among (1, 1, 1, 10), (1, 2, 1, 1) and (300, 5, 3, 12) has a joint upper bound below the full-information value. One bit must group two of them together. The one-bit value itself remains open.
* The [tests](../tests/test_sixteen.py) independently construct 231 classes of subsets under tree symmetries. A second recurrence credits a whole hit score when an edge crosses a deadline, using explicit enumeration of all 120 marked pairs. It reproduces the upper certificates. The tests also replay every listed order, check the selector on 625 length vectors including ties, and test the [adaptive implementation](../snapshot_advice.py) with each possible accepting leaf.
* During discovery we optimized flows between symmetry classes of inspected sets, treating a unit flow as a mixture of paths that add one leaf at a time. We split regions when different length comparisons conflicted and recovered integer weights for feasible strategies. The published checks use exact arithmetic and do not require the exploratory optimizer.

**Literature comparison.** [Mikkelsen, Definition 1 and the discussion following it](https://arxiv.org/abs/1511.05886v2) describes how advice strings partition inputs and select algorithms. Here a deterministic message about lengths selects a randomized order before any private randomness. [Disser, Klimm, Megow and Stiller](https://arxiv.org/abs/1307.2806v1) fix item orders for a knapsack of unknown capacity. Their process can discard an item that fails to fit. Here inspections share path costs and a deadline truncates the execution. [Angelopoulos and Lidbetter](https://arxiv.org/abs/1908.02132v1) allow expanding search to resume from visited points and compare search time for one point to its distance from the root. The present benchmark compares probabilities of hitting either of two marks across all deadlines. These distinctions identify the claim to check for priority. They do not establish novelty or replace independent review.

### How advice grows with depth

Theorems 21 and 22 of the [working paper](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/manuscript.pdf) use complete binary trees with two fixed hidden marks. The binary depth is $d$. Unary paths give each level a prescribed traversal cost. Entering a block is so expensive that the searcher can inspect all the leaves of that block before it can afford a second entrance. A message may describe the path lengths. Neither party knows where the marks are.

The benchmark knows both the tree and the deadline and maximizes the minimum hit probability over placements. A single policy must achieve the stated fraction of that optimum at **every** deadline. For example, if the optimum is 20%, the 80% requirement means at least 16% success. The order of first inspections must be drawn before the traversal. Execution can use measured costs to decide where to save a configuration.

| Information available for choosing the order | Result on this family |
| --- | --- |
| A deterministic message selecting a distribution | Exactly $\lceil\log_2(1+\lfloor(d-10)/6\rfloor)\rceil$ bits to attain 80% with at least three slots |
| A randomized message, even with shared coins | Any fixed improvement over 75% requires $\Omega(\log d)$ bits |
| An arbitrarily slowly diverging bit budget | Three slots suffice to approach 75% |
| The observed arities during traversal | Three slots and zero advice attain 81%, even against the unlimited-slot optimum |

For example, there are two possible block sizes at depth 16 and ten at depth 64. The corresponding exact deterministic costs are one bit and four bits. The lower bounds allow unlimited snapshot storage. The three-slot strategies keep the block root and use two other slots during the first seven inspections. Ordinary bookkeeping and random bits are free in this model.

**Why the threshold is 75%.** Count how often a prefix hits a uniform pair in a uniform small subtree. Scale that probability by the number of leaves and divide by prefix length. Call the result $z$. If the actual block is large, the early deadlines require an average $z$ close to at least $2u$ for a target ratio $u$. If the actual blocks are small, the deadlines after successive block entrances require a large number of hits per entrance. The paper converts this condition into a lower bound of approximately $u$ on the average of $z(2-z)$ with respect to logarithmic prefix length. Concavity then requires $u\le 4u(1-u)$ for widely separated sizes sharing a distribution. For positive $u$ this gives $u\le 3/4$.

For randomized messages the same statistic distinguishes two ranges of sizes separated by a fixed factor. Applied at successive binary cuts, this recovers each bit of the size index with an advantage over guessing given the preceding bits. The entropy argument uses this advantage to lower-bound the message length. In the other direction one common order samples half of each aligned group. Individual messages handle the smallest blocks. The group size can thus grow as slowly as the advice budget permits. The [finite-depth result below](#the-finite-advantage-and-shared-randomness) strengthens this construction to zero advice.

#### Checking the construction

```sh
python -I -S audit/verify_scale.py
python snapshot_scale.py
python -m unittest discover -s tests -p test_scale.py
```

* The [exact calculation](../audit/verify_scale.py) enumerates 1,198 distinct cost and pair-count profiles for one through seven leaves. The minimum certified early ratio is 9/11. It also checks the two-deadline contradiction and the numerical example in the entropy proof.
* The [simulator](../snapshot_scale.py) charges each unary chain in full and reveals its length after traversal. At depth 16 the advised and adaptive runs with the same seed inspect 39,296 leaves for size 512 and 39,320 for size 32,768. The common order inspects the same 32,768 leaves in the same sequence on both trees. These runs stop at the end of the first pass on an all-reject trace.
* The [tests](../tests/test_scale.py) independently enumerate representative leaf sets under child swaps, count pair hits, verify replay costs and stop on actual flags. The asymptotic bounds rely on the proofs in the paper.

**Prior work.** [Mikkelsen, §8.2 and Theorem 9](https://arxiv.org/abs/1511.05886v2) gives the randomized lower bound for string guessing with known history. The problem-specific step here is obtaining a predictor from deadline guarantees using a statistic of an inspection order. In [Miller and Pelc, §1](https://arxiv.org/abs/1506.07952v1) the oracle knows the treasure node. In [Pelc and Yadav](https://arxiv.org/abs/1811.06823v2) the oracle knows the treasure position and the terrain. The block-size message here is independent of the placement, and the objective compares success probabilities at all deadlines. This comparison leaves historical priority open.

### The finite advantage and shared randomness

Theorems 23 and 24 in the [manuscript](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/manuscript.pdf) resolve the fixed-message question for the two-mark family above. Throughout this comparison the searcher commits to a distribution on orders before seeing the tree. The executor can still use the observed arities to decide which configurations to save. An advice message depends only on the block size and allowed coins. The adversary fixes the marks before the coins are drawn.

**Zero advice suffices to reach the threshold.** The guarantee exceeds 75% at every finite depth. Its excess tends to zero. With $m$ distributions selected deterministically, $1\le m\le d$, the optimum excess is $2^{-\Theta(d/m)}$. The constants in the exponent need not agree. For a target of $3/4+\epsilon$ up to 80%, this gives the bit count to within an additive constant.

The earlier half-group rule loses a probe near a deadline. Randomly shifting the **first** quota by six leaves when the group size is 512 leaves gives a surplus at those boundaries. For an interval with smallest and largest permitted sizes $s,R$, the order uses a complete pass with probability $s/(65536R)$. Otherwise it takes the shifted first quota and half of every subsequent group. In the shifted pass, the larger first quota has probability 33/64. The complete pass supplies a strict improvement at deadlines when complete blocks fit. The opposite bound averages two sets of deadlines with a power-law weight. A pointwise inequality limits the combined score on a small and a large tree, even with unlimited slots.

**Randomizing the message.** The following bounds concern the excess over 75%. The alphabet size $m$ is fixed independently of depth.

| Coins | Bound on the optimal excess |
| --- | --- |
| Private, $m\ge2$ messages | At most $O_m((\log d/d)^{1/(m-1)})$ |
| Shared, two messages | At least $\Omega(1/((\log d)^2\log\log d))$ |
| Shared, any fixed alphabet | At most $O_m(1/\log d)$ |

Thus one bit with shared coins eventually outperforms **any fixed number** of bits with private coins. All of these excesses vanish. This result gives no practical crossover depth. It counts the bit sent and permits free prior shared randomness. [Theorem 25](#the-cost-of-sharing-a-random-seed) quantifies the cost of sharing those coins.

With independent coins the sender selects a point in a fixed-dimensional probability simplex. Two widely separated sizes must have nearby points, and the two-tree inequality still applies with a small loss. With shared coins a random prefix parity lets a single message answer many noisy comparisons of the true size with group ranks. A slight change to each quota converts this bias into a gain in worst-placement success. The comparison answers may be correlated. The proof handles this by replacing random group counts at a deadline by the counts of a fixed half-group pass, with an explicit error bound.

**Relation to communication complexity.** [Srinivasan and Yehudayoff](https://arxiv.org/abs/2309.08703v1) prove a sharp discrepancy bound for the greater-than matrix. The upper bound here applies their theorem to a matrix whose rows are tree sizes and whose columns are tests of the precommitted order. [Lalonde, Mande and de Wolf](https://arxiv.org/abs/2107.11806v2) study public and private coins for Equality and the cost of reducing shared randomness. The task here involves a family of comparisons and success at every deadline. These links identify ingredients and related models. Independent proof review and a broader priority check are pending.

#### Reproducing the finite checks

```sh
python -I -S audit/verify_threshold.py
python snapshot_threshold.py
python -m unittest discover -s tests -p test_threshold.py
```

At depth 16, each sign of the initial shift gives the same first-pass order on the 512- and 32,768-leaf block trees. The [simulator](../snapshot_threshold.py) uses three snapshots and inspects 32,762 or 32,774 leaves before ending the shifted pass. It also demonstrates the comparison receiver on a depth-128 example by generating the initial quotas only.

The [exact checks](../audit/verify_threshold.py) cover the finite constants, the boundary residues at size 512 and the numerical comparisons used in the proof. The [tests](../tests/test_threshold.py) include explicit replay and stopping tests, all four-bit comparison inputs and coin outcomes, and a weighted check on 720 small permutations. These examples check components of the construction. The asymptotic statements depend on the mathematical proofs.

### The cost of sharing a random seed

[Theorem 25](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/manuscript.pdf) counts a second resource in the one-bit advice problem. The sender knows the block size, the receiver precommits to an order, and they have a common sequence of independent fair bits. The two marks are fixed before the coins. Only the single message bit carries information from the sender. Each party can also flip private coins for free.

**What carries over from dynamic dictionaries?** [Yingchareonthawornchai and Zuzic, *Constant-Time Dynamic Dictionaries Need Randomness*](https://arxiv.org/abs/2612.15100v1) prove in Theorem 1.1 that a deterministic membership dictionary with linear space and twice the rounded-up binary logarithm of capacity as word length needs at least order $N\log\log\log N$ cell probes on some sequence of at most $2N$ operations. NLUS counts forward transitions and allows free bookkeeping. A deterministic program can carry out many dictionary operations without changing its active configuration. The dictionary bound therefore does not give a lower bound on NLUS transitions.

Two steps in that proof are worth distinguishing.

* **Pinning, Lemma 4.2.** The authors classify cells by first-probe load and sample within classes so the same chosen set works for many advice strings. Here we choose a row of masks for each comparison position. The table must preserve the comparison bias for every input difference at once. The table argument below uses a separate probability calculation.
* **Chase and replay, Section 3.4 and Lemma 4.3.** The authors record escapes, store changes to the memory and answer a key using one of several later states. Insertions preserve positive membership, and the game tolerates bounded false positives. The NLUS verifier requires an actual observed mark. Even if the searcher knows which path to follow, an index or edit log cannot supply a saved configuration in the forward-only model. The [word-oracle analysis](#compressed-histories-and-the-value-of-one-word) treats reconstruction in a separate model.

**How much sharing suffices?** Let $D_d$ be the optimal excess above 75% with one message bit and unrestricted public randomness. The minimum budget for retaining half of $D_d$ is $\Theta(\log\log d)$ shared bits in the worst case. The upper bound adapts [Newman's public-coin sampling argument, discussed by Lalonde, Mande and de Wolf in Theorem 1.5 and Section 3](https://arxiv.org/abs/2107.11806v2). Early deadlines can have exponentially small hit probabilities. Random child swaps bound each conditional pair score by twice the deadline optimum, so sampling controls the ratio even there. The lower bound uses the probabilities of sending a one for each possible seed. Too few seeds force two widely separated block sizes to induce nearly identical laws of seed and message.

The explicit three-slot construction instead preserves the order of the lower bound from Theorem 24. It can also be mixed with the zero-advice policy. This takes at most three shared flips **on average** and costs another factor of order $\log\log d$ in the guaranteed excess. An occasional run still needs the full index. The best unrestricted public-coin excess remains unknown.

#### Verifying a fixed table

```sh
python -m audit.verify_seeds
python -m unittest discover -s tests -p test_seeds.py
```

The [generator](../snapshot_seeds.py) proposes a reproducible table. The [checker](../audit/verify_seeds.py) uses integer Walsh transforms to sum signed parity contributions. For every nonzero XOR difference it bounds the combined effect of positions below the first difference, including the worst signs. No randomness assumption about the generator is used to certify the table.

| Quantity | Checked example |
| --- | ---: |
| Binary depth | 524,284 |
| Comparison input width before padding | 20 bits |
| Masks per active position | 1,024 |
| Nonzero XOR differences | 1,048,575 |
| Largest sum in (G) | 470 |
| Maximum allowed | 512 |
| Shared bits per run | 23 |
| Transmitted bits | 1 |

The 23 shared bits index a fixed table and the mode, position and orientation choices. The fixed table itself is part of the protocol description. The guarantee from this calculation is at least $3/4+2^{-29}$ of the optimum at each deadline. The example verifies the table inequalities only. The [tests](../tests/test_seeds.py) also compare the transform with direct enumeration on small inputs, reject a bad proposal, check the mean coin budget and replay short prefixes at depth 40.

The dictionary authors describe their Lean verification process in Appendix B. These NLUS checks cover finite statements and implementation behavior. The asymptotic proof awaits independent review and has no Lean verification.

### Compressed histories and the value of one word

[Theorem 26 through Proposition 29](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/manuscript.pdf) examine what happens when a searcher can save an arbitrary encoding of past states. The model and costs change from Theorem 1. The topology is public, the $s$-word root vector is zero, and each edge overwrites a single coordinate in cyclic order with a fixed hidden word. A child request returns the overwritten coordinate's new value. Testing a leaf is a separate request. Every request needs the full correct input vector, and failed attempts count. A searcher also pays for each persistent data word it changes.

The budget consists of $ps+b$ data words with $0\le b<s$, including the active vector, plus a specified logarithmic number of control bits for fixed $p$. Local computation is free. The lower bound even lets a searcher propose a vector computed on demand from arbitrary stored data. The proof takes a worst case over hidden labels and a single hidden mark. It would be inappropriate to interpret this as a guarantee about compression of predictable program states.

#### Three comparisons

* **Worst case over trees.** Put $X=(C/(b+1))^{1/p}$. Theorem 26 gives optimal work of order $CX$ for fixed $p$ under its size and word-length hypotheses. A branch search stops replaying early enough to cover each remaining subtree with a stack of displaced words. The stack stores the old coordinate value for each edge, so one undo writes at most one word.
* **Original nested stems.** For $N=m^p$ leaves and $s\le m/2$, the optimal work is of order $N(1+m/2^b)$ for sufficiently long words. A log of $b$ changes can cover a bottom subtree of height $b$ before another long descent. The replay term halves with each extra word until the linear term dominates.
* **Stretched stems and private paths.** Stretch each stem by $s=\log_2 m$ and give each original leaf $s-1$ private unary steps before verification. At $(p+1)s-1$ words the optimum is of order $smN$. At $(p+1)s$ words it is of order $sN$. The latter budget holds all $p$ fork vectors and the active vector. The ratio grows with $m$ even though a single additional word is a vanishing fraction of a vector. This compares worst cases at the same public topology and control budget.

In the last two comparisons the sufficient word length is $64(p+1)s\lceil\log_2(C+2)\rceil$ bits. A word grows with the instance. Theorem 26 allows shorter words when $b$ is away from the ends of its range. Fixed-width hardware and smaller words are open cases.

#### Why arbitrary encodings are covered

The proof assigns symbols to edge updates. A vector at depth $t$ depends on exactly the most recent $\min(t,s)$ symbols of its path, plus any unchanged root coordinates. At a cut, keep the symbols needed later as inputs before the corresponding edge is traversed again. Lemma 27 bounds how many such symbols a small memory can support. For independent hidden words, too many would let one encode the word assignment in too few bits. A decoder can read an omitted word from the first valid request that needs it. Until then every request requiring that unknown word must fail. This handles guesses, shared coordinates and several omitted words in the same request.

Lemma 28 converts this bound to time. After a group holds enough symbols, fewer than $s$ may remain outside. Reaching a new group then forces another descent. Every skipped depth on that descent consumes a distinct symbol held at the cut. Groups that never hold enough symbols admit the same argument recursively. The lower bound on requests already accounts for arbitrary reordering and does not require charging any writes.

#### Experiments

```sh
python snapshot_history.py
python -m audit.verify_history
python -m unittest discover -s tests -p test_history.py
```

The [simulator](../snapshot_history.py) uses a fixed pseudorandom stream for reproducibility. Rows below use $p=2$, $m=32$, $s=5$ and all 1,024 leaf tests on rejection. Both schedules in the stretched case use the same hidden word assignment. Undo counts report completed stack restores. Their writes are already included in the changed words column.

| Tree | Data words | Requests | Changed words | Undos | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 10 | 45,056 | 49,152 | 0 | 94,208 |
| Original | 12 | 13,824 | 15,680 | 1,536 | 29,504 |
| Original | 14 | 6,400 | 7,744 | 1,920 | 14,144 |
| Stretched | 14 | 184,320 | 188,416 | 0 | 372,736 |
| Stretched | 15 | 20,640 | 24,896 | 0 | 45,536 |

The observed 8.19-fold reduction on the last two rows compares explicit schedules. It does not determine the finite optimum. Python memory and elapsed time are outside these counts. The [symbolic solver](../audit/verify_history.py) separately minimizes calls by breadth-first search, including all eviction choices at capacity. It checks all ranks on six small instances. The [tests](../tests/test_history.py) cover the decoder, adaptive failed guesses, early stopping, exact undo writes, irregular trees and closed-form request counts.

#### Relation to prior work

* [Yingchareonthawornchai and Zuzic, Lemma 4.3](https://arxiv.org/abs/2612.15100v1) replay a later lookup using recorded changes. Here a stopped search has to supply a complete, exact vector. Cyclic updates give the undo routine its coordinate for free. The dynamic dictionary lower bound does not imply the word-oracle result.
* [Alwen, Blocki and Pietrzak, Claim A.5](https://arxiv.org/abs/1705.05313v2) and [Beame and Kornerup, Definition A.4 and Propositions A.5–A.6](https://arxiv.org/abs/2301.05680v2) describe the ex post facto pebbling and memory arguments. The present proof uses that method. The graph here has one vertex per update, with dependencies on the last $s$ edges. The quantity to bound is the number of distinct leaf tests reached with an arbitrary order.
* [Vanderzwet, Sections 3–5](https://arxiv.org/abs/1305.6376v1) discusses black, black-white and fractional pebbling for tree evaluation. Our symbolic game retains whole edge symbols and permits simultaneous discards when adding a symbol. An arbitrary encoding enters through the preceding counting argument.
* [Mazzucchi](https://arxiv.org/abs/2609.05428v1) studies incremental rollback in speculative simulation. [Waddington and Constantinescu](https://arxiv.org/abs/2505.09810v1) analyze lossless compression for incremental tensor checkpoints. Both motivate separating update volume from snapshot count. The word oracle abstracts away actual memory instrumentation and compression ratios.

The remaining priority question is whether existing pebbling or checkpointing bounds already imply the coverage estimate for this dependency graph and the resulting work tradeoff. The finite checks do not resolve that question.

### Logarithmic words and packed undo records

Theorem 30 extends the worst-case result to words of at least $128(p+1)\lceil\log_2(C+2)\rceil$ bits under a somewhat tighter restriction on vector size. Lemma 31 names an entire vector by its vertex and first request time when all its edges are first used together. Lemma 32 charges repeated descents even if distinct vectors overlap. In the overlap case a searcher moving up inside the cluster has to supply earlier versions of the overwritten words.

Theorem 33 answers a different question. Keep the topology fixed when comparing adjacent budgets. Set $s=\log_2 m$ and use $H_{p,s+v}(m)$ with $0\le v\le s$. Relative to Proposition 29 this adds $v$ private steps at each leaf and scales the stems by $(s+v)/s$. With one word missing, a searcher can trade low bits of displaced words for more stack entries. Exact validation at the parent lets it try the omitted bits. At a sufficiently large constant times logarithmic width, this reduces work on the original tree by a polynomial factor, although the additional word still gives a polynomial advantage.

The cutoff for retaining the full order-$m$ advantage is $s^2/(w-s)$ extra steps, up to a bounded shortfall. For example, take $p=1$, $w=512s$ and let $s$ grow. The sufficient width condition eventually holds, and the cutoff is $s/511$. Padding by $\lceil s/511\rceil$ suffices. At $v=0$ the savings grow without bound. Theorem 34 below determines the exponent at fixed $w/s$.

The sharper counting argument uses two lists of first-use times. Their order follows from the path depths. Each clock counts attempts naming vertices of a single bottom copy, including failures. This avoids paying for the global horizon on each time and keeps the charges disjoint when different copies are interleaved. The method builds on the [ex post facto pebbling argument](https://arxiv.org/abs/1705.05313v2) discussed above. The [dictionary paper](https://arxiv.org/abs/2612.15100v1) motivated looking at updates between observations. Here every attempted reconstruction must pass an exact vector check. [Komarath, Sarma and Sawlani](https://arxiv.org/abs/1604.05510v1) study reversible pebbling with predecessors required for removal and a unique sink objective. Our symbolic lower bound permits free discards, and tests can occur in any order. These comparisons leave historical priority open.

#### Reproduction

Run the following from the repository root with standard Python.

```sh
python snapshot_packed.py
python -m audit.verify_packed
python -m audit.verify_windows
python -m unittest discover -s tests
```

For 256 leaves, eight 32-bit words per vector and 15 data words, the [simulator](../snapshot_packed.py) gives the following complete rejection costs on the same seeded labels. Each request, including a failed guess, costs one unit. Each changed persistent data word costs one more.

| Leaves per replay | Low bits omitted per word | Failed guesses | All requests | Writes | Total |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 0 | 528,384 | 532,214 | 1,060,598 |
| 2 | 4 | 17,050 | 284,442 | 268,525 | 552,967 |
| 4 | 8 | 249,658 | 385,722 | 136,619 | 522,341 |
| 8 | 10 | 1,187,962 | 1,258,394 | 70,789 | 1,329,183 |

The [request check](../audit/verify_packed.py) uses edge counts and sums the low bits of the original displaced words directly. The [local check](../audit/verify_windows.py) enumerates a fixed initial test, up to three further inside calls and an outside jump with varying prefix overlap on four small shapes. Of 121,316 traces, 118,663 supply a second fresh window and 2,653 require the ordered lists. It also checks the rounding and bit inequalities at 498 parameter choices with exact fractions. Neither check establishes a lower bound on its own. The example width is below the theorem's sufficient constant, and the schedules reserve control space for routing and guesses even though it could hold extra data in this example. The table compares algorithms and does not determine an optimum or wall-clock performance.

### The savings exponent at fixed word width ratio

The 21 December working revision extends the analysis in Section 4. Theorem 34 and Proposition 35 give matching work bounds on the stretched tree family under the same width assumption as Theorem 33. Let $m=2^s$, $N=m^p$, $a=s+v$, $0\le v\le s$, and let $d=s-1-b$ count the missing words beyond the first. For a budget of $ps+b$ words the claimed optimal worst-case expected work is $\Theta_p(smN2^{-z_d})$ with

$$
z_d=\sqrt{(w+v)^2+2\bigl(s^2-(w-s)v-dw\bigr)_+}-(w+v).
$$

When the expression inside the positive part is small, evaluate the difference by multiplying numerator and denominator by the sum of the two terms. The [integer implementation](../snapshot_depth_log.py) takes an exact square root rounded down and works even when constructing the tree is infeasible.

#### Why depth matters

In a cluster with $2^u$ leaves, level $j$ has $2^{\min(j,u)}$ edges. A return at the top level can afford more guesses than a return repeated at every leaf. Omitting $s-\min(j,u)$ bits per displacement equalizes the maximum validation work across levels. Summing the bit savings contributes the quadratic term $u^2/2$, up to linear terms that shift the depth by only a bounded amount.

For the lower bound the searcher need not follow any stack discipline. After a first test, consider the first high-depth input outside each of the nested clusters around the leaf. If leaving a cluster costs little, the searcher must reveal live labels either by reaching successively shallower depths or by supplying a vector on an outside path. A block of depth decreases can be named by the rank of one request among proposals at its final depth. At most $2^i$ test intervals can cover the same request before exiting a cluster of size $2^i$. Counting ranks with weights $2^{-i}$ prevents double charging, even when subtrees are interleaved. The weighted simplex estimate in Section 4 gives the same quadratic as the construction.

For $v=d=0$ and $w=512s$, the factor saved over the order-$smN$ baseline is $m^{\sqrt{512^2+2}-512}$ up to constant factors. Its exponent is about 0.00195. The width hypothesis eventually holds here for $p=1$. For $v=0$ the transition back to order-$smN$ work occurs within a bounded shortfall of $s^2/w$ additional missing words. These are asymptotic results about exact vector validation and independent hidden updates. They do not imply a comparable gain on arbitrary virtual machines.

#### Finite checks

Run the following from the repository root.

~~~sh
python snapshot_depth_log.py
python -m audit.verify_depth_log
python -m unittest discover -s tests
~~~

The two schedules on each pair of rows use identical seeded labels, cluster size and total omitted bits. Both inspect every leaf. The balanced schedule minimizes a bound on validation requests for that cluster size by choosing the least expensive one-bit increase at each step.

| Leaves | Word bits | Leaves per replay | Omitted bits per full stack | Schedule | Failures | All requests | Writes | Work |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 256 | 12 | 32 | 60 | Uniform | 36,924 | 58,164 | 21,359 | 79,523 |
| 256 | 12 | 32 | 60 | Balanced | 26,908 | 48,148 | 21,359 | 69,507 |
| 512 | 24 | 16 | 96 | Uniform | 566,624 | 724,864 | 158,668 | 883,532 |
| 512 | 24 | 16 | 96 | Balanced | 509,536 | 667,776 | 158,730 | 826,506 |

These small widths allow an executable comparison below the theorem's sufficient constant. The [local audit](../audit/verify_depth_log.py) checks 121,316 short traces on the four shapes used by the earlier audit. It finds 118,663 cases with a second fresh window, 345 with sufficient depth decrease alone and 2,308 requiring extra edges of the outside window. It checks interval multiplicity on all 40,320 orders of eight leaves. The [tests](../tests/test_depth_log.py) also compare the validation bound to exhaustive small profiles and check every undo budget at $s=4096$ for three padding choices. These checks cover particular parts of the proof. Independent review and historical priority remain open.

### Scheduling programs by the positions of choices

**V3 update, 1 January 2027.** [Appendix A](../manuscript.pdf) proves the constant-one bound for positive atomic costs and separates admission from full traversal. The theorem numbers and earlier factor-two argument below refer to the [December manuscript](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/manuscript.pdf).

**Follow-up, 22 December 2026.** The [NLUS–Nodus study](nlus-nodus.md) proposes replacing the factor two in the converse below with one. It also compares the smallest sufficient threshold with total forward work on known profiles. The original manuscript statement remains below for reference.

Theorem 37 of the December manuscript uses the entire branching profile of a path. For a candidate that takes $t$ transitions let $w_i=2^{-b_i}$, where $b_i$ counts the choices consumed through transition $i$. Divide the path into at most $k+1$ successive nonempty segments. Charge each segment its length divided by $w_i$ at its last transition. Let $P_k$ be the minimum possible maximum charge. With zero slots this is just $t2^{b_t}$.

At budget $B$ the [scheduler](../snapshot_segments.py) takes the longest segment that fits, saves the current configuration if a further segment is possible, and continues. On a replay it increments just the consumed choice prefix. No prior branch count is supplied. A longer first segment leaves less distance to traverse to any given later endpoint. This proves greedy feasibility. The endpoints at a common segment index form an antichain, so one phase costs at most $(k+1)B$ forward steps.

The converse applies to every run, including ones that use different checkpoints. For $W$ steps, the total mass of visited leaves with $P_k\ge B$ is at most $2W/B$. For a path with sufficiently large leaf mass, the first failed extensions under a strict budget give $k+1$ consecutive lengths, each at least half the budget times its endpoint mass. Cutting at the first such crossing gives an antichain. Subtrees that at some point contain the active configuration and every slot pay for their mass through the repeated prefix. The remaining subtrees admit a projection with one fewer slot. Small-mass leaves can use the cost of their incoming edge.

On trees with the same arity at every vertex of a given depth and a common leaf depth $t$, the first $j$ distinct leaves take optimal work of order $t+jP_k/N$ for fixed $k$, where $N$ is the leaf count. A single lexicographic order with fixed segment boundaries achieves this across all ranks. For example, put ten binary decisions after 10,240 unary transitions. The zero-slot score is 10,496,000. The one-slot score is 10,240. Saving the state at the end of the unary prefix lets each subsequent traversal start there.

#### Connection to NLUS

Theorem 38 runs an independent phase for each prefix-free program $p$ at stage $s$ with budget $2^{s-|p|}$ whenever $|p|\le s$. Kraft's inequality bounds the total transition cost per stage. The search discovers a verified witness in fewer than

$$
4(k+1)\min_{(p,\pi)\ {\rm accepting}}2^{|p|}P_k(v_{p,\pi})
$$

VM and verifier transitions. At zero slots this gives the bound $4\cdot 2^{L_R(x)}$ without a choice-count code. Program enumeration, parsing, initialization, counters and snapshot traffic are separate costs. The controller keeps the choice prefix and is not constant-space. The matching product lower bound in the paper uses opaque programs with a common profile. It does not rule out an alternative short program for the same relation.

#### Comparison with related work

* [Orseau et al., 2018, Sections 3 and 5](https://arxiv.org/abs/1811.10928) use depth divided by probability for LevinTS and suggest iterative deepening with a transposition table to alleviate memory use. The zero-slot score is already present in that work. Our implementation replays each maximal admitted route from its segment entry and charges those repeats.
* [Orseau, Hutter and Lelis, 2025, Section 4.1](https://arxiv.org/abs/2412.05196v2) define slenderness, summing the inverse probability at every step. The new score instead measures the most expensive segment in a partition, with the number of parts limited by slots.
* [Orseau, Hutter and Lelis, 2026, equation (4)](https://arxiv.org/abs/2612.27053v1) measure a segment by its length divided by the endpoint probability conditional on its starting point. Their best-first algorithm shares time among virtual searches. Our segment charge uses the original root probability, so it accounts for having to process many starting points with the same slot index.

This comparison leaves historical priority open. The fixed-slot converse and its applicability to arbitrary inspection orders are particularly important to check independently.

#### Executable evidence

Run the following from the repository root with Python 3.10 or newer.

~~~sh
python snapshot_segments.py
python -m audit.verify_segments
python -m unittest discover -s tests
~~~

The [audit](../audit/verify_segments.py) enumerates all 190 unordered unary/binary shapes with two through nine vertices and considers zero, one and two slots. It checks the path score against all partitions. A shortest-path solver over active vertex, saved set and inspected leaves checks the mass bound for all 4,494 nonempty visited-set and slot combinations. The greedy scheduler matched the admitted nodes and phase budget on 3,575 phases at and immediately below score thresholds.

| Slots | Earlier echo transitions | New echo transitions | New bytes saved | New bytes restored | Three-program transitions |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 290,637 | 300,736 | 0 | 0 | 808,168 |
| 1 | 186,173 | 149,184 | 252,240 | 757,648 | 407,344 |
| 2 | 141,005 | 114,912 | 626,496 | 1,218,240 | 380,056 |

Each column sums 64 six-bit targets. The supplied echo program emits the six choices. At two slots the earlier schedule saved 163,432 bytes and restored 683,376, so the new transition saving comes at a higher copying cost. In the three-program language code 0 loops forever, while codes 10 and 11 echo five choices and append a fixed zero or one. The scheduler must find both a program and a tape. The tests replay recovered pairs on the equality VM. A separate run enumerates the full VM grammar through the first hit for each two-bit target. Its winning programs simply emit constants. All counts depend on the specified language and verifier.

### Offline replay with equally sized checkpoints

The [standalone working note](../replay/note.pdf) isolates the case of a known tree, arbitrary child order, positive forward costs, free root reset and equal slots. Its two optimization questions are how many occurrences of each subtree to pay for and in which order to execute them. The resulting schedule is optimal for full coverage under these operations. The note does not address the time to a typical first hit, unknown trees or heterogeneous-size caches.

* [Manne et al., CHEX](https://arxiv.org/abs/2202.08429v1), Problem 1, Theorem 1 and Sections 4–5, pose multiversion replay. The bin-packing construction assigns different sizes to checkpoints. A direct comparison also has to account for restore-switch semantics. We allow immediate release on restoration before entering a child. Our result gives depth-first first visits under the stated slot rules. We leave the general CHEX problem and its conjecture open.
* [Sethi and Ullman](https://doi.org/10.1145/321607.321620) are a classical precedent for using register requirements to order subcomputations. [Komarath, Sarma and Sawlani](https://arxiv.org/abs/1604.05510v1) discuss irreversible tree pebbling and study reversible pebbling. Computing the rank of a fixed occurrence tree is a different step from choosing a minimum-cost unfolding when a prefix can be executed repeatedly.
* [Mancini et al.](https://arxiv.org/abs/2307.15383) study simulation campaigns. The earlier [comparison of scheduling assumptions](#why-the-lower-bounds-require-a-different-check) is relevant to the roles of order and available memory.
* [StateCake](https://arxiv.org/abs/2612.14411v1) is an example of a system for managing branched recurrent state. Transferring the present model would require checking snapshot size, in-place updates, copy cost, branch availability and the obligation to finish every branch. No recurrent model was benchmarked here.

On 21 December 2026 the targeted literature search covered arXiv queries on multiversion replay, execution trees, prefix caches, checkpointing and tree pebbling. OpenAlex searches included the 13 indexed works citing CHEX, one of which was the NLUS preprint itself. The search does not establish priority. The specific result to look for is the recurrence for **marginal savings over the number of roots of maximum allowed rank**, including the constructive recovery of a schedule without an allocation table. A result for arbitrary degrees or more general machines might imply it even if that work uses different terminology.

The [review and reproduction guide](../replay/README.md) separates arithmetic complexity, measured compression time and the use of published cell weights for a counterfactual comparison.

### Checkpoint charges and traversal order

The [charged replay note](../replay/charges.pdf) contrasts two models with one active state, equal slots, free reset and release, and a known tree. The free-transfer planner admits depth-first first visits. With a uniform save fee even one slot can favor a different order. The [order experiment](../audit/order_gap.py) also tests equal read and write prices with a compensating increase to the root edge.

* [Manne et al., CHEX](https://arxiv.org/abs/2202.08429v1), Problem 1, gives zero cost to checkpoint, restore-switch and eviction. Section 5 distinguishes the ex-ancestor condition in Definition 3 from the additional depth-first first-appearance requirement in Definition 4. The stated conjecture concerns the former condition. Our example addresses the latter ordering restriction under positive fees and our own operations. It leaves the CHEX conjecture open.
* [Mancini, Melatti and Tronci](https://arxiv.org/abs/2307.15383v1) describe ordering and intermediate-state storage heuristics for simulation campaigns. Their setting motivates testing every scenario. The paid replay proof permits arbitrary interleaving, and the optimization counts creation and reuse separately.

On 22 December 2026 targeted arXiv searches paired checkpointing with depth-first order, multiversion replay, execution trees and simulation campaigns. We rechecked the two papers above. Priority remains open, particularly for optimization with a fixed charge per branching occurrence and for earlier separations between unrestricted and depth-first traversal. The separate SQLite fixture measures planning under copy costs. It does not measure the order gap.

### The cost of requiring depth-first order

The [sharp ratio paper](../replay/ratio.pdf) concerns the ratio of two optima on the same input. Only the first-visit ordering rule changes. Its upper bound permits arbitrary nonnegative restore fees. The lower family uses free restores and grows the common price scale. The scheduling objective differs from selecting a traversal that minimizes adjacent dissimilarity.

* [CHEX](https://arxiv.org/abs/2202.08429v1) defines first-appearance order and uses depth-first replay heuristics. The [comparison above](#checkpoint-charges-and-traversal-order) describes the different pricing assumptions. The ratio does not answer the ex-ancestor conjecture.
* [Bar-Joseph, Gifford and Jaakkola](https://doi.org/10.1093/bioinformatics/17.suppl_1.s22) optimize leaf order subject to a hierarchical tree. This is relevant to the local pairing step. Here an ordered terminal can stand for several occurrences, and we must also preserve their slot requirements and account for every forward and restore charge.

Targeted arXiv and OpenAlex searches on 22 December 2026 included tree traversal with checkpoints, recomputation, multiversion replay and compatible leaf ordering. Search coverage is limited. The priority question concerns the sharp dependence on save price spread, including a lower bound for every fixed positive slot count. An earlier theorem for a more general cost model could imply this result. We do not claim novelty for the pairing lemma by itself.
