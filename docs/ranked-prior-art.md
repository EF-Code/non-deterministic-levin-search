# What would already explain the ranked NLUS bounds?

**Literature review · 1 January 2027**

[Ranked snapshot note, Theorems 1–3](ranked-snapshots.pdf) · [Reproduction guide](ranked-snapshots.md) · [Earlier fixed-slot audit](snapshot-prior-art.md) · [Search record](ranked-literature-search.md)

**The strongest precedent is hyperbolic dovetailing.** Kirkpatrick introduced the scheduling idea in 2009. Two December 2026 preprints use it to study universal restarts. The integer pairs and their logarithmic growth have a long history. The specific question for NLUS is whether an earlier result forces the *triangular* count for witnesses on a shared path, with a single saved state and an unknown cutoff. The material checked here does not establish such an implication. A full comparison with Kirkpatrick's Theorems 4–7 remains the first priority.

[Follow-up comparison](hyperbolic.md) gives exact costs for fixed and adaptive product allowances under the same operations, with a counter-based implementation of the strict guarantee.

## 1. The closest overlap

Fix one program and input. A prediction at each fork identifies the main path. An alternative run starts at the first deviation and follows predictions thereafter. A *horizon* limits the absolute number of steps along a path, including verification. The *threshold* $B$ limits a score. The searcher may spend more than $B$ steps across paths.

The strict case in [the working note](ranked-snapshots.pdf) allows at most one deviation and no exceptional stalls. At a given rank the larger of the required duration and the longest preceding duration sets the price. Earlier durations are truncated at the same horizon as the candidate. Success means visiting a marked terminal. The guarantee must cover a mark if **any** horizon would admit it. The searcher sees one active state, can save one configuration, and can restore or reset for free. Only forward transitions cost work.

| Source and evidence | What carries over | What still needs proof for NLUS |
| --- | --- | --- |
| [David Kirkpatrick, Hyperbolic Dovetailing, ESA 2009](https://doi.org/10.1007/978-3-642-04128-0_46). [Publisher preview](https://page-one.springer.com/pdf/preview/10.1007/978-3-642-04128-0_46), pp. 516–517, plus the accounts below | Interleave processes with several possibly viable alternatives. Later papers describe visiting list $i$ to depth roughly $B/i$. | Compare the intrinsic cost on presented lists with ordered forks exposed on a shared computation. Check which partial lists can be resumed and what is observed on failure. |
| [Sunim Acharya, 26 December 2026](https://doi.org/10.5281/zenodo.25665996), introduction and Theorems 1 and 4 | Gives a detailed account of Kirkpatrick and applies the product order to independent runs. Claims sharp leading constant one for worst-case expected universal restart time relative to the known-law optimum. | The distributional benchmark permits fresh independent copies. NLUS can face a fixed adversarial mark, correlated runs and verified rejection. |
| [Scott Schubr, 29 December 2026](https://doi.org/10.5281/zenodo.25772365), §§1.1, 3.2, 5 and 6 | Equation (3.4) explicitly counts the full product table. The paper studies suspension, resumption fees and deadline guarantees under one unknown completion law. | An age-dependent fee does not record which ancestor is still available. A slot eviction can change the cost of returning to several branches at once. |
| [Scaman, Theorem 3](https://arxiv.org/abs/2304.11017v2) and [Starkov and Belan](https://arxiv.org/abs/2209.06611v4) | The former mixes quantile strategies using a summable allocation. The latter connects restart theory to stochastic first-passage processes in physics. | An expectation over independent retries cannot certify coverage of each eligible deterministic path. |

Acharya and Schubr are Zenodo preprints. The entries above describe their claims. The publisher preview for Kirkpatrick stops before the numbered bounds. The two preprints describing those bounds are useful leads, and neither substitutes for checking the original proof.

### Which part is classical?

Write $A(B)=\sum_{i=1}^B\lfloor B/i\rfloor$. This counts ordered positive pairs with $ij\le B$. Reflecting across the diagonal counts off-diagonal pairs twice and leaves $\lfloor\sqrt B\rfloor$ diagonal points. Thus the proposed **strict** one-error optimum in Theorem 3 can be written

$$
W_*(B)=B+\frac{A(B)+\lfloor\sqrt B\rfloor}{2}.
$$

The leading $B$ pays for the main run. At $B=16$ the full table has 50 entries, the diagonal has four and the triangular part has 27. The total is 43. The four alternative durations $16,7,3,1$ realize it at horizons $16,8,5,4$.

By [NIST DLMF 27.11.2](https://dlmf.nist.gov/27.11.E2), the classical divisor summatory estimate gives, **conditional on the NLUS equality**,

$$
W_*(B)=\tfrac12 B\ln B+(\gamma+\tfrac12)B+O(\sqrt B),
$$

where $\gamma$ is Euler's constant. This refinement is an immediate consequence of a known formula. It applies to the strict price with zero exceptions. The more general asymptotic in the working note leaves a price-dependent linear remainder.

### Why a product-order citation alone is insufficient

Suppose the first four predicted steps are forks, each opposite edge immediately terminates, and $B=4$. Put the only mark at the fourth alternative. In the strict model its local duration and all earlier durations are one. Its main-path score is four and its alternative score is $4\cdot1=4$. It qualifies. A filter that multiplies rank by **absolute** terminal depth would charge $4\cdot4=16$ and miss it.

Multiplying rank by **local** duration has the opposite problem. With the same four forks, make the first alternative last four steps and the others one each. At the fourth alternative's earliest feasible horizon the earlier length is four. Its strict score is 16, although its rank times local duration is four. A local product filter may therefore admit extra work. Extra visits are allowed, so this example alone cannot refute an upper bound.

The issue is the exact worst-case cost. For attempted durations $c_j$ and fork positions $k_j$, at candidate duration $t$ the preceding evidence is clipped to $\min(c_j,k_i-k_j+t)$. Theorem 2 compresses the positions to $k_i=i$ for the extremal calculation. Theorem 3 charges an initially short group of runs to the first row, then uses an earlier long run to bound the remaining rows. **This step from clipped histories to a triangle, and the one-slot realization, is the part to audit for priority.** A direct identification of every trajectory with a triangular table entry would skip that step.

## 2. The other two claims with close precedents

### Dividing a path into subsearches

[Ming Li's 2026 survey, §§2–4 and 7](https://pmc.ncbi.nlm.nih.gov/articles/PMC13114910/) distinguishes the prior on programs, a policy over paths and a distribution over subsearches. All three choices matter here.

- **Google DeepMind and University of Alberta.** [Orseau, Hutter and Lelis, Theorems 4 and 7](https://arxiv.org/abs/2612.27053v1) already bound visited nodes by a maximum over weighted subtask costs and give an existential best-first emulation within a logarithmic factor. This is the closest shape to the ranked score. A reduction would need to generate the required policy and weights from observations before the hit and implement returns within the slot cap. Counting nodes alone omits repeated forward steps.
- **KAUST and IDSIA.** [BONUS, Algorithm 1 and following discussion](https://arxiv.org/abs/2612.37003v1) uses probability-weighted prefix budgets and tracks changes to execution and model states. [OOPS, §§3–4](https://arxiv.org/abs/cs/0207097v2) gives the earlier storage mechanism. A single live state plus a stack of undo records may encode many restorable ancestors. Count the bytes and reversal work before comparing with fixed slots.
- **Discrepancy search.** [Harvey and Ginsberg](https://www.ijcai.org/proceedings/1995/0080.pdf) and [Cazenave, Algorithm 1](https://arxiv.org/abs/2210.00216v1) establish the preferred-action search pattern. [Pendurkar and Sharon](https://arxiv.org/abs/2601.03606v1) examine a pruned thought tree under generation budgets. [Xu et al.](https://arxiv.org/abs/2611.36539v1) cap expandable width per layer. Removing a branch can remove the unique admissible mark. A comparison must charge misses or retain the complete fallback.

The more specific NLUS claim concerns one shared ranking across **all parents at the same discrepancy count**. A positive level spending $w$ steps on $m$ runs can expose at most $w-m$ further deviations. Each forced first edge has already been used. To recover Theorem 1 a competing argument must also realize the maximizing profiles simultaneously on a single tree.

### Simulating the search with fewer saved states

[Ben-Amram and Petersen](https://doi.org/10.1145/1162349.1162353) and [Matias and Porat](https://arxiv.org/abs/cs/0306104v1) are prior sources for the pointer-simulation upper bound. The [earlier audit](snapshot-prior-art.md) explains the translation to changing paths. The current note also adapts the main manuscript's nested lower-bound construction. The exponent by itself is a weak priority claim. The sharper question is whether the **same storage-independent admission rule** has linear worst-case work exactly when the slot count reaches the discrepancy cap, under arbitrary inspection order.

[Gasparini and Iacopetta, Theorem 1](https://arxiv.org/abs/2612.07470v1) analyze expected retry count and reliability when a classical conclusion suffices for the next quantum round. This is a useful test of what a restartable state must contain. The NLUS proof assumes exact restoration. A summary sufficient for one continuation might fail when a different branch is requested.

## 3. OpenAI/math, including the physics papers

The [catalogue](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/CONTENTS.md) listed 821 manuscripts in 386 families at the [reviewed revision](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/README.md). The [history](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/history.md) records the Newtonian series on 31 December. OpenAI describes the collection as raw research data at different stages of verification. This review checked selected statements and formalization scopes. It did not rerun Lean or independently certify those results.

**The most direct physics connection is to the original program prior.** In [Universal computation and algorithmic randomness in Newtonian gravity](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Universal-computation-and-algorithmic-randomness-in-Newtonian-gravity-December-29-2026/paper.pdf), Theorem 1.1(ii) claims that in the specified six-or-more-body setting the unconditional probability of decoded output $w$ equals the sum of $2^{-|p|}$ over programs producing $w$ on a universal prefix-free machine relative to the mass-ratio oracle. Lemma 3.1 uses Kraft–Chaitin allocation for requests that arrive over time. Two details are essential.

1. Different programs can contribute to the same output. Output mass can be large even when most contributing programs are slow. The NLUS benchmark prices the time to **a verified witness**. A probability identity supplies no time bound on discovering it.
2. The allocation lemma suggests how a searcher might assign code space to newly discovered subsearches. One must prove a summable request budget and charge discovery delay. A subsearch revealed late cannot retroactively receive earlier execution time. The physical model supplies no free scheduling operation.

| Manuscript | What to take into NLUS | Boundary to preserve |
| --- | --- | --- |
| [137 · One-tape simulation](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Simulating-One-Tape-Time-in-Two-Fifths-Power-Space-September-25-2026/article.pdf), Theorem 1 and Lemma 5 | Split a block's contents from the short controller transcript. Verify replay consistency one block at a time. | The stated space bound is $O(T^{2/5}\operatorname{polylog}T)$ bits for a fixed one-writable-tape machine. Simulation time is unrestricted. The [Lean scope](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/lean/docs/137.md) covers capped and unknown-time outcomes. A restored runnable checkpoint is a stronger output. |
| [110 · Randomized k-server](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Squared-logarithmic-randomized-k-server-on-arbitrary-metrics-September-24-2026/Squared-logarithmic-randomized-k-server-on-arbitrary-metrics-September-24-2026.pdf), Theorem 1.1 | Compare online checkpoint placement to an offline schedule on a fixed sequence before letting the search choose its own requests. | Movement is metric and the request sequence is oblivious. Forward replay is directed. A saved ancestor can be reused after a restore. The [Lean scope](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/lean/docs/110.md) also specifies the additive constant. |
| [124 · Three-machine scheduling](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/A-polynomial-time-algorithm-for-three-machine-unit-job-scheduling-September-24-2026/paper.pdf), Theorem 1.1 | A bounded description of the boundary between completed and pending jobs can make an offline dynamic program feasible. | All unit jobs and dependencies are supplied. Three processors execute simultaneously. Three saved states have no such capability. |
| [229 · Four-state Potts broadcasting](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/The-Reconstruction-Threshold-for-the-Ferromagnetic-Four-State-Potts-Model-October-5-2026/four-state-potts.pdf), Theorem 1.1 and Appendix A | Study correlated prediction errors down a tree as a separate statistical control. Compare with the same marginal error rate under independent errors. | The observable is information about the root from the boundary. The [family's Lean page](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/lean/docs/229.md) covers supercritical **three-state** reconstruction. It does not certify the four-state threshold. |
| [376 · Finite instructions and shear flows](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Finite-Instructions-and-Solenoidal-Shear-Flows-September-27-2026/manuscript.pdf), Theorem 1.1 | Distinguish representation of a computation from a simulation that preserves resources. The manuscript encodes halting by a particle entering a strip. | No finite-precision, charged-time NLUS solver follows from reachability. The [formalization catalogue](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/lean/docs/376.md) distinguishes several different flow constructions. |
| [129 · Two-way nondeterministic complementation](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/An-exponential-state-lower-bound-for-two-way-nondeterministic-complementation-September-25-2026/paper.pdf), introduction | A warning about changing quantifiers. A search that finds a witness has a different obligation from a procedure that certifies there is none. | Its lower bound counts automaton states with a varying alphabet. NLUS permits external counters and does not infer nonexistence from an exhausted phase. |

## 4. Recent scheduling papers and what they actually optimize

The next comparison should separate the **outer budget**, the **cutoff along a path**, and the **checkpoint to restore**. Each affects a different part of the NLUS guarantee.

| Decision | Relevant result | How to use it |
| --- | --- | --- |
| How fast to grow a budget | [Lee et al., Theorem 1](https://arxiv.org/abs/2605.07349v1) and [Degryse et al.](https://arxiv.org/abs/2605.06106v2) study randomized online bidding with predictions. | A bid can represent a phase allowance for a fixed score with a sufficient threshold. Earlier hits only help an upper bound. Actual failed phases can cost less than a bid, so lower bounds require a separate reduction. Increasing the path horizon can lose a witness, as [page 7](ranked-snapshots.pdf) shows. |
| What is available at interruption | [Zaakour et al., Theorems 1–3](https://arxiv.org/abs/2612.43210v1) analyze random shifts of geometric contracts and the ratio of interruption time to expected longest completed contract. | Compare shifted and unshifted budgets. Their roughly 2.455 optimum measures a different objective from the probability of a verified hit by a deadline. |
| When preemption loses work | [Jäger et al., Theorems 1–2](https://arxiv.org/abs/2612.06462v1) charge a fraction of prior progress when resuming. [Benomar and Perchet, Amazon and Criteo collaborators, Theorems 1.1–1.2](https://arxiv.org/abs/2610.32503v2) limit how much work can follow a predicted order. | In NLUS, measure the lost suffix from the nearest retained ancestor. Test a fixed recall fraction as a control. Both scheduling objectives value completion across jobs. NLUS stops at the first verified success. |
| Which cutoff portfolio to deploy | [Schäpermeier](https://arxiv.org/abs/2504.11440v1) greedily covers remaining unsolved instances. [Wu and van Beek](https://doi.org/10.1007/978-3-540-74970-7_48) study learning restart policies on ensembles of backtracking instances (abstract checked). | Fit cutoff portfolios only on training trees. The earlier pair 48 and 128 was chosen on the six reported targets. Its low cost is evidence of sensitivity to tuning. |

## 5. Strong practical controls from labs and systems papers

**What is actually restorable?** [Premix, Pan et al., including Perplexity AI](https://arxiv.org/abs/2612.17776v1) models interdependent cache objects. Theorem 2 identifies usable restore points. Theorem 3's factor $9/8$ compares **competitive ratios** against the best deterministic online algorithm. Appendix B restricts the workload's rewinds and requires extra online memory. It would be incorrect to cite this as a guarantee of being within 12.5% of equal-memory offline cost on arbitrary trees.

[Zong, Shared Checkpoints and Hierarchical Replay](https://doi.org/10.5281/zenodo.25458953), Propositions 1 and 3, gives a particularly clean baseline. With cohorts fixed, advance to the deepest common record. If $n$ readers of one checkpoint are paired as fully as possible and the common checkpoint advances $z$ records, the additional replay saving is $z\lceil n/2\rceil$. For five readers and three records this saves nine updates. Adding the solo saving of 15 on top of pairing would overcount by six. This is a useful accounting check even when a searcher's cohorts change online.

| Source | Transfer to a controlled comparison |
| --- | --- |
| [FrontierReplay](https://arxiv.org/abs/2611.26020v1), [TreeChunk §2.2](https://arxiv.org/abs/2612.35191v1) and [DeltaBox, Shanghai Jiao Tong and Huawei](https://arxiv.org/abs/2605.22781v3) | Compare full images, a saved state plus a bounded replay log, and rebuilding a prefix. TreeChunk plans a known training traversal. DeltaBox separates file state from process state. Include the cost of retaining both. |
| [TOPAS](https://arxiv.org/abs/2608.25523v2), [SpliceServe](https://arxiv.org/abs/2612.45125v1) and [REDKNOT-MLA, REDnote AI](https://arxiv.org/abs/2612.46785v1) | Schedule prefix residence jointly with downstream work. Where reuse crosses different preceding contexts, require an exact continuation test. Equal average task accuracy can hide swaps in individual successes. |
| [Google DeepMind and Berkeley, Snell et al.](https://arxiv.org/abs/2408.03314v1), [Microsoft Research's DiVeR](https://arxiv.org/abs/2610.04933v2) and [OpenAI, Let's Verify Step by Step](https://arxiv.org/abs/2305.20050v1) | Estimate where more work or a better decision matters. Use learned scores to prioritize a complete search. Retain a separate deterministic acceptance test and bill each prediction. |
| [Wang et al., Where to Recompute, Proposition 1 and Theorem 2](https://arxiv.org/abs/2612.30824v2) and [Yuan et al.](https://arxiv.org/abs/2612.44885v1) | Measure how often the final answer changes after reopening the *same parent*. The latest safe checkpoint wins under equal success on safe prefixes, falling costs and a sufficient margin. Test those conditions. Include high-confidence wrong branches. |
| [Anthropic, Evidence from scaling agents](https://www.anthropic.com/institute/scaling-agents), Figure 10, and [Jordan's account of work with Anthropic](https://www.anthropic.com/research/tools-for-a-golden-library) | Report wall time and total work separately. Freeze theorem statements and the cost model before automatic proof attempts. These are a research report and a field account. |

## 6. Decisions before extending the theorem

1. **Check the original list theorem in full.** Compare success, intrinsic cost, presentation order, suspension and the effect of terminating with rejection. A proof that preserves these plus the one-slot constraint would narrow the claim further. Recovering a logarithm alone would leave the finite equality unresolved.
2. **Separate two proof obligations.** First check the finite vector inequality using natural numbers and integer division. Next prove that the online phase yields such a vector and every maximizing vector can be realized on an admissible tree. A machine check of the arithmetic alone would leave the operational claim open. [Harfi and Shafei](https://arxiv.org/abs/2612.18470v1) discuss this distinction between model, composition and cost semantics.
3. **Run a held-out replay comparison.** Split by program family before tuning. Vary the number and positions of stalls, verifier length and state size. Hold the terminal order fixed when comparing replay policies, then vary search order separately. Use root replay, the current ranked scheduler, a deepest-common-prefix policy, a training-only cutoff portfolio and the known-tree solver where feasible. Charge all trials through verification, transfer bytes, peak runnable states, controller memory and wall time. Record misses at the same deadline. Require exact agreement on continuations before claiming a drop-in restore policy.

The six-target loop example and 504-row VM study are [existing evidence](ranked-snapshots.md). The comparisons proposed here have not been run. The central open question remains how the required deterministic work changes when a second discrepancy exposes a new list of runs under the same finite storage cap.
