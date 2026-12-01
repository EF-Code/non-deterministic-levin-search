# Static checkpoints: a charged reconstruction model

**Date:** 1 December 2026. **Status:** restricted offline benchmark and elementary cost analysis; novelty unestablished.

The [storage baseline](storage-baseline.md) showed why removing the frontier or counting saved states is insufficient. This continuation fixes a small comparison class in which checkpoint creation, copying, reconstruction, and storage have explicit prices. It supplies an exact reference optimum for that class, not an optimal NLUS algorithm.

## 1. Comparison class

The input is a finite rooted tree T of opaque deterministic configurations. Each nonroot node has one parent. Known data are:

- State size s_v>=1 bits, transition work t_v>0 for the parent-to-v edge, and transition scratch size z_v>=0. Root edge work is zero.
- A nonnegative integer request frequency f_v: how often configuration v must be reconstructed.
- An explicitly declared pool P of legal checkpoint nodes, excluding the root.
- A fixed reserve H for the immutable root, input/program descriptions, tree/workload data, a route table, and execution-control storage.

All requests must be served. Their order is immaterial under the policy below; this is **not first-witness search**. In an actual search, checkpoint construction could discover a witness early and change the remaining workload. That behavior is outside this benchmark. Workloads and costs are known to the offline planner.

Choose C subset P before serving requests. Construct each checkpoint **independently from the root**, save its full state and identifier, and retain it until the workload finishes. Do not reuse one checkpoint to build another. Every request begins with a source restore, even if the active configuration from the previous request would help. It then follows the unique path to its target. No dynamic eviction, partial-state checkpoint, state compression, or undo is allowed.

These restrictions make setup additive and isolate a reproducible comparison. More general policies may do better. The oracle's result is not a lower bound on their work; a policy class that can emulate this static procedure has optimum work no greater than this static optimum.

## 2. Storage and operation ledger

Let iota=max(1,ceil(log2 |T|)) be the identifier width. Reserve

\[
A=\max\{s_r,\ \max_{v\ne r}(s_{parent(v)}+s_v+z_v)\}
\]

bits for active states and transition scratch. This conservatively allows both old and new states at once. The checkpoint-store requirement is

\[
M(C)=H+A+\sum_{c\in C}(s_c+\iota).
\]

The declared budget requires M(C)<=B. The active reserve is provisioned globally even for edges not used by a particular plan; this is a sufficient reservation convention, not a minimal peak-memory theorem. During setup, creating a saved copy needs space for both the active state and the new checkpoint. The final reservation covers that transient copy.

H is a **contractual model parameter**. A concrete implementation must justify its description, route-table, control, and workspace layout. The reference only enforces H>=s_r; it cannot verify that arbitrary supplied H covers the rest. Our controls use synthetic H values and therefore do not establish a total-bit bound for the Python implementation, the VM, or the offline planner. Python object overhead is not represented.

Work prices are explicit: copying a state costs its bit count; writing a checkpoint identifier or reading a request's route costs iota; traversing an edge costs its declared t_v. Edge work must include the transition and relevant per-edge execution administration in an application. Supplied profiles are not verified as realizable VM or bit-operation costs. The examples are abstract model instances, not physical speed measurements.

Source routes are chosen by the offline planner, with a dense route table included in H. Planning, route computation, and loading the fixed problem representation are outside the reported reconstruction work. There is no end-to-end runtime claim. This separation prevents treating exhaustive optimization as a free online scheduler.

## 3. Exact static objective

Write d(a,v) for the sum of edge work from ancestor a to v. A selected checkpoint c has setup work

\[
a_c=s_r+d(r,c)+s_c+\iota.
\]

Root reconstruction is always available. For a request to v, choose the cheapest legal ancestor source:

\[
q_C(v)=\iota+\min\left\{s_r+d(r,v),\
\min_{c\in C:\ c\preceq v}[s_c+d(c,v)]\right\}.
\]

The total modeled work is

\[
W(C)=\sum_{c\in C}a_c+\sum_v f_v q_C(v).
\]

**Proposition 1.** Under the specified independent-build, reset-per-request policy, W(C) is the exact reconstruction work and M(C) is a sufficient reservation. Enumerating every feasible subset, including the empty set, returns an exact static optimum. In particular, its work is at most W(empty).

**Proof.** Each build restores the root, follows one path, and saves one payload and identifier, giving a_c. Requests do not share active state, so their cheapest legal source can be chosen independently. Summing their costs gives W. No more than the full checkpoint set and the active/scratch reserve coexist. The empty set is feasible whenever H+A<=B. Exhaustive minimization then proves the claim. ∎

[`checkpoint_model.py`](../checkpoint_model.py) implements these formulas and an exhaustive oracle limited explicitly to 16 candidates. It raises an error when fixed/active reserves do not fit, rather than treating that condition as an unsolvable search problem. Equal-cost plans are ordered by reserved bits and then checkpoint IDs. This is an exponential reference, not a scalable planner.

## 4. Benefit has diminishing returns, but need not increase

Define g_c(v)=max(0,q_empty(v)-[iota+s_c+d(c,v)]) for ancestor checkpoints and zero otherwise. Then

\[
F(C):=W(\emptyset)-W(C)
=\sum_v f_v\max_{c\in C}g_c(v)-\sum_{c\in C}a_c,
\]

where the maximum of an empty set is zero.

**Proposition 2.** F is normalized and submodular, but is not necessarily monotone or nonnegative.

**Proof.** For each target, adding checkpoint c raises the current maximum benefit by max(0,g_c(v)-current_max). This increment decreases as the existing set grows. Nonnegative weighted sums preserve that diminishing-return inequality. Subtracting the additive setup cost changes each marginal by the same a_c and preserves submodularity. A checkpoint whose setup exceeds its reuse benefit has negative marginal gain. ∎

This is the familiar maximum-benefit/facility-location structure minus an opening cost. Submodularity is not claimed as a new NLUS result. The independent-build assumption is important: allowing arbitrary sharing during checkpoint construction changes the setup objective, and this proof does not automatically apply. No monotone-greedy approximation guarantee is claimed for F.

## 5. Worked controls

All work below includes the stated identifier charges.

| Workload | Root replay | Select every candidate, restore cheapest ancestor | Exact static optimum |
|---|---:|---:|---:|
| One request after an expensive prefix | 14 | 18 | 14, no checkpoint |
| Ten identical requests after that prefix | 140 | 54 | 54, one checkpoint |
| Ten requests with an expensive checkpoint payload | 50 | 154 | 50, no checkpoint |
| Shallower small checkpoint and deeper large checkpoint | 150 | 178 | 64, shallower checkpoint only |

For the first two controls, the chain is r→a→v, edge work is (10,1), all state sizes are 1, and a is the only candidate. The identifier width is 2. Building a costs 14; serving from a costs 4 per request, versus 14 from root. Reuse must amortize setup.

For the last control, the chain is r→a→b→v with edge work (10,1,1) and state sizes (1,1,100,1). Candidates are a and b. Serving v from a costs 5; serving it from the deeper b costs 103. The closest checkpoint in tree depth is therefore not necessarily the cheapest source. Constructing both costs 128 before service begins. These are model counterexamples, not claims about measured VM behavior.

## 6. Validation and provenance

Run `python checkpoint_validation.py` to regenerate [the record](../checkpoint_results/validation.json) and [summary](../checkpoint_results/RESULTS.md). The checker compares formulas with a separate event walker using explicit root-to-node paths, restore/save events, and edge-by-edge reconstruction. It checks every checkpoint subset on 104 small inputs, every integer budget from the baseline reservation through the all-candidates reservation, and the submodularity inequality on all set pairs. Inputs comprise the four controls plus 100 seeded binary-tree instances with at most six nodes. Exact optimum comparisons reuse the candidate sets but independently account for their work.

The record contains all inputs, plan changes as the budget grows, parameters, Python version, and source hashes. Five regression tests cover amortization, source choice, temporary storage, budget boundaries, and invalid inputs. No historical experiment is overwritten. These finite checks support the implementation; they are not proof verification or representative performance benchmarks.

## 7. Prior-work boundary and decision

| Primary source inspected | Relevant overlap | Difference from this model |
|---|---|---|
| Kathuria and Sudarshan, [*Efficient and Provable Multi-Query Optimization*, PODS 2017](https://www.cse.iitb.ac.in/~sudarsha/Pubs-dir/mqo-kathuria-pods2017.pdf), abstract and §1 | Already studies choosing intermediate results to reuse, construction costs, and potentially negative submodular materialization benefit under stated assumptions. | Our tree/reset policy supplies a particularly simple maximum-benefit formula. We do not import its approximation or hardness theorems into our restricted problem. |
| Wang and Buyya, [*PrefixPlace*, arXiv:2608.01655](https://arxiv.org/abs/2608.01655), abstract | Prefix reuse under memory budgets, heterogeneous reconstruction/transfer costs, and a facility-location objective are already investigated. | Its multi-worker, prefix-complete KV placement model is not our independent full-state checkpoint model. No performance comparison or proof review was performed. |
| Hascoët et al., [*Profiling checkpointing schedules in adjoint ST-AD*, arXiv:2405.15590v2](https://arxiv.org/abs/2405.15590v2), metadata and abstract | Checkpoint placement on call trees trades storage against recomputation. | Adjoint data-flow reversal has a different request/dependency structure. Its statements about optimal placement cannot be transferred into an open-problem claim for NLUS. |

The Revolve publisher and author-index pages could not be opened (403/500); no Revolve theorem or exact-model equivalence is asserted on that basis. This ledger is a limited reading record, not an exhaustive survey of caching or pebbling.

**Research decision:** use this oracle as a small offline control, not as the paper's originality claim. A further experiment should obtain realizable state/transition profiles from the VM, validate H, and compare a concrete policy against this restricted optimum while reporting planning and execution costs separately. A claim about dynamic checkpointing, a total execution-space limit, or first-witness search needs a new interface/proof and a closer prior-work comparison. None is established by this continuation.

[Serialized VM profiles](../checkpoint_results/VM-PROFILES.md) now instantiate this comparison on four fixed workloads and document the encoded storage reserve and its limits.
