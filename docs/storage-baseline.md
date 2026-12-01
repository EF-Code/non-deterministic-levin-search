# Storage and reconstruction: baseline before a new claim

**Date:** 1 December 2026. **Decision:** investigate total storage only after accounting for ordinary depth-first reconstruction. The bounds below are elementary consequences of established methods, not claimed original results. This note does not add a storage-bounded VM scheduler.

## Closest comparators

The [previous continuation](semantic-paths.md) uses a best-first queue with a retained configuration for each generated frontier node. Reducing that queue is not, by itself, a new search method.

| Source | Relevant existing result | Boundary for this project |
|---|---|---|
| Korf, [Iterative-Deepening-A*, IJCAI 1985](https://ijcai.org/proceedings/1985/208), §3 | Repeated cost-limited DFS stores the current path rather than the full frontier. | Path storage must be measured in configurations or bits; it is not automatically constant memory. |
| Orseau et al., [LevinTS v2](https://arxiv.org/html/1811.10928v2), §5 | Discusses queue memory and iterative deepening with a transposition table. | Applying iterative deepening to Levin search is already suggested explicitly. |
| Helmert et al., [IBEX, IJCAI 2019](https://ijcai.org/proceedings/2019/174), abstract and §§1–2 | Controls expansion budgets and cost limits to address re-expansion and threshold-overshoot problems. | Our bound below is in terms of a self-counting priority, not the optimal-solution/sublevel-size benchmark of IBEX. We do not claim to improve it. |

Those passages were inspected in this continuation. The IBEX PDF endpoint failed to load, so its proceedings-hosted text was used; its full proofs were not reviewed. This is a focused comparison, not an exhaustive checkpointing or pebbling literature review.

## 1. A frontier is not required for the logical guarantee

Use the same binary computation tree and prior as in [semantic-paths.md](semantic-paths.md). Let C be either C_D or C_S from that note. Recall:

- C is monotone along a path and C(root)=1.
- Each sublevel set T_B={v:C(v)<=B} has at most B nodes.
- C(v)>=d(v)+1, so a finite threshold gives a finite-depth search.

Run depth-first search with thresholds B=1,2,4,... . At each threshold visit only nodes in T_B, restart at the root, and return any verified goal. Retain ancestor configurations and generate children one at a time. A node visit means admission within the threshold; attempted children above the threshold are counted separately.

**Proposition 1 (doubling baseline).** Given a goal g with C*=C(g), this procedure finds some goal after fewer than 4C* admitted visits and fewer than 8C* attempted child edges, absent other resource limits. It need not return the minimum-priority goal or follow the best-first visit order.

**Proof.** Let K=ceil(log2 C*) and B*=2^K. Monotonicity ensures g and all its ancestors are admitted by phase K. A phase admits at most 2^k nodes. Thus

\[
V\leq\sum_{k=0}^K2^k=2B^*-1<4C^*.
\]

Each admitted node attempts at most two children, so G<=2V<8C*. This includes attempts rejected by the threshold; they are not silently free. Stopping early can only lower these counts. ∎

For either known NLUS path bound, substitute that bound for C*. This recovers the same asymptotic priority-dependent guarantee using conventional iterative deepening. It is not a new theorem about nondeterminism.

Why this does not evade the IBEX overshoot issue: we assume |T_B|<=B and bound work by **C***. A cost value can greatly exceed the actual size |T_C*|. A bound O(C*) need not be O(|T_C*|), nor does it preserve optimal solution cost. We are solving verified witness search, where any valid witness suffices.

## 2. What the storage statement actually says

Define D_B=max{d(v):C(v)<=B}. For a literal DFS implementation that retains the current ancestor path and creates at most one temporary child, at most D_B+2 configurations are live. A child rejected by the threshold can add that extra temporary configuration. D_B<=B-1.

Let S_B bound the serialized size of **every attempted configuration**, including a possible over-threshold child. Include its program description, input representation, tape, output, verifier state, and registers. If data are shared, count their shared storage separately rather than deleting it from the accounting. For these dyadic priorities, a conservative abstract storage bound is

\[
(D_B+2)S_B+O((D_B+1)\log(B+2))
\]

bits, for configurations plus DFS metadata. Counting descriptions and input inside every configuration overestimates a shared representation but is a valid conservative convention. Any transition/parser scratch space must also fit the S_B convention or be added separately. This is not a bound on Python allocations and is not enforced by the current VM interface.

Likewise, a bound on visits does not price state copies. If root construction costs I and each child attempt, including copying, successor computation, and scratch handling, costs at most F_B, then a conservative implementation-time accounting is

\[
O((K+1)I+G F_B+V\log(B+2)).
\]

Here goal inspection is a constant flag check because verification is already represented by transitions. F_B is a required implementation bound, not an assumed constant. The metadata term uses dyadic integer arithmetic. Free restoration of an overwritten state is not assumed: the retained ancestor configuration is the source for each new child copy.

An undo log is a different representation and needs its own proof. It must restore overwritten tape symbols, head and program counters, output length, verifier progress, and any allocator or description state used by the claimed cost model. We have not implemented or proved such a total-storage guarantee.

## 3. Two examples prevent misleading claims

### A shallow witness does not bound explored depth

Let the root split mass equally. Its first child starts an infinite unary chain; its second child starts a full binary subtree with goals only at global depth h, h>=1. On the chain, a depth-d node has C_S=1+2d. Every depth-h binary goal has C*=2^(h+1)-1. At the first successful doubling threshold B*=2^(h+1), DFS explores the chain first through depth

\[
D_{\rm chain}=\lfloor(B^*-1)/2\rfloor=2^h-1.
\]

Thus retained-path DFS can store exponentially many ancestor configurations relative to the goal depth h, despite discarding the best-first frontier. For h=6, the goal depth is 6 but the chain reaches depth 63. This disproves the inference “DFS uses O(goal depth) configurations” in this setting. It is not a lower bound for every implementation: compressing a unary segment or using undo/replay changes the representation.

### Reconstructing every visited state can cost a quadratic factor

Consider a unary chain with a goal at depth D. Its slenderness priority is C*=D+1. A particular reconstruction policy resets to the root for **every admitted node visit** and executes that node's entire path. In the successful phase alone its edge-execution work is

\[
R_{\rm final}=\sum_{d=0}^D d=D(D+1)/2.
\]

By contrast, retained-path DFS traverses D forward edges in that phase. Across phases, replay-on-visit has R=sum_visits d(v)<=D_B V<4D_B C*, plus root-initialization costs for every replay. This prices only path execution; address storage and bookkeeping are additional. It is a statement about that replay policy, not a lower bound on all low-memory search. In particular, a unary chain itself needs no repeated replay to be searched with one mutable state.

## 4. Finite checks and next decision

[`storage_baseline_checks.py`](../storage_baseline_checks.py) exhaustively checks the counting inequalities on every ordered unary/binary tree through nine nodes, every goal location, and both existing priorities. It separately checks the shallow-goal/deep-chain example and the replay identity. [`audit/storage-baseline-checks.json`](../audit/storage-baseline-checks.json) records the parameters, summary, and source hash. These are checks of abstract counting, not VM experiments or memory measurements; rerunning the script overwrites only that record.

The immediate novelty proposal “remove the frontier with iterative deepening while preserving an O(C*) guarantee” should be discarded as a new-contribution claim. A worthwhile next proposal must specify a **total bit budget**, a legal state-restoration interface, and whether it competes with a fixed strategy or an offline optimum. It must compare against retained-path DFS, replay, and applicable checkpoint/pebbling results under identical priors and charged operations. No such separation or optimal tradeoff is established here.

Before implementing another scheduler, the next research decision is to fix that interface and find the closest checkpoint theorem. Alternatively, the current artifact can be consolidated for external assessment as an executable expository study. Its suitability for publication remains unestablished by these self-checks.

The subsequent [static checkpoint model](checkpoints.md) fixes a restricted offline interface and supplies an exact small-instance oracle. It explicitly charges build and restore costs and identifies overlap with materialization/submodular optimization. Its synthetic profiles and declared storage reserve are not yet a total-space result for an executable NLUS scheduler.
