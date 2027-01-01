# Hyperbolic dovetailing and the one-error NLUS bound

1 January 2027 · AI-assisted working argument for independent review

[Earlier proof, pp. 8–9](ranked-snapshots.pdf) · [Literature review](ranked-prior-art.md) · [Implementation](../hyperbolic.py) · [Checker](../audit/hyperbolic.py) · [Results](../audit/hyperbolic.json)

**The connection is an exact comparison of two coverage rules.** Fix the threshold in advance. Hyperbolic dovetailing supplies a sufficient set of local steps. Across all possible histories, every cell of that set can be needed. On any single history, one change in the allowance rule suffices to attain the smaller triangular worst-case count from the ranked note. This also reduces the auxiliary storage needed to attain that optimum.

## What is being compared?

Use a deterministic search on an opaque unary/binary tree with unit forward steps. Follow predictions on the main path. At fork $i$, numbered in order at main step $k_i$, the alternative takes the other edge and then follows predictions. Its duration $T_i$ includes the first edge and verification. Durations can be infinite. The searcher can reset for free, save one runnable state and restore it for free. It must observe acceptance. A failed alternative can terminate in rejection. Charge worst-case work including unsuccessful phases. An extra hit is allowed.

For positive integer $B$, cover the main terminal if its length is at most $B$. Only forks $k_i\le B$ matter. Compare the following promises on an alternative of finite length $t=T_i$.

* **Local product.** Require $it\le B$.
* **Strict best horizon.** Allow one error, price $P(t,m)=\max(t,m)$ and zero exceptions. Require a hit if some common path cutoff qualifies that terminal. The earliest such candidate cutoff is $k_i+t-1$. Later cutoffs only increase the preceding evidence. Thus the test is
$$
i\max\left(t,\ \max_{j<i}\min(T_j,k_i-k_j+t)\right)\le B.
$$

Take the empty maximum as zero. A promising alternative can follow many quick rejections. Their endings inform the scheduler without solving the search.

Write $f_i=\lfloor B/i\rfloor$, $q=\lfloor\sqrt B\rfloor$ and

$$
A(B)=\sum_{i=1}^B f_i,\qquad
H(B)=\sum_{i=1}^q(f_i-i+1)=\frac{A(B)+q}{2}.
$$

Here $H$ counts the positive pairs $i\le j$ with $ij\le B$. Reflection across the diagonal proves the last equality.

| Required coverage | Allowed scheduler | Exact worst-case forward work |
| --- | --- | ---: |
| Local product | Any deterministic search | $B+A(B)$ |
| Strict best horizon | Fixed allowances independent of alternative outcomes | $B+A(B)$ |
| Strict best horizon | Any deterministic search | $B+H(B)$ |

The optimal upper bounds all need just one saved configuration. The unrestricted lower bounds hold with arbitrarily many. The second row concerns a restricted class defined below. It is **not** a lower bound on every algorithm inspired by hyperbolic dovetailing.

## The full product table

At threshold $B$, the product-order list schedule has assigned local step $j$ to list $i$ whenever $ij\le B$, subject to termination. To implement its coverage on a tree, batch each row. Save the fork, execute the alternative for up to $f_i$ steps, restore, and continue along the main path. At most $B$ main steps and $A(B)$ alternative steps are used. This simulates the set of requested cells on rejection. It does not preserve their time order, the work to a particular early hit or the anytime guarantee of a single infinite schedule.

For the local product lower bound, take $B$ successive forks with disjoint alternatives of lengths $f_i$ and a main path of length $B$. Every terminal can be marked. On rejection every edge is necessary, since an unvisited terminal could be the only mark. The same work can be forced by marking the last new terminal.

For the middle row, a fixed scheduler commits to a local depth for each rank on a given main path. Unless it succeeds, it executes each row to its committed depth or to termination, whichever comes first. Depths may depend on the entire main path and $B$. They cannot depend on alternative outcomes. Allow any interleaving.

Fix the same $B$-fork main path. For each $i$ separately, let all preceding alternatives reject in one step and put a mark at distance $f_i$ on alternative $i$. This satisfies the strict test. Each committed depth must therefore be at least $f_i$. Now use those commitments on the single all-reject tree of lengths $f_i$. They force the full table. The key distinction is that a cell can be forced on **some** input even when the an adaptive rule can avoid paying for the entire table on **every** input for $B\ge 2$.

## A single change of rule attains the triangle

The earlier [general scheduler](../ranked_snapshots.py) keeps a list of prefix statistics. For the strict case it suffices to keep the maximum observed duration and the rank at which the following change occurs.

1. Start with maximum zero. At rank $i$, while the previous maximum is at most $f_i$, grant $f_i$ steps. Update the maximum using only the steps actually spent.
2. On the first violation set $r=i-1$ permanently. At this and every later rank $i$ grant $\max(0,f_i-(i-r))$ steps. Close the alternatives once the allowance is zero.
3. Batch each alternative at its fork as above. Continue the main path up to $B$ even after the alternatives close. Stop on verified acceptance.

**Coverage.** Before the change the product allowance suffices. At the change some $j\le r$ already used more than $f_{r+1}$ steps. Its full length exceeds $f_i$ for every $i>r$. To pass the strict test a candidate at $i$ must consequently have

$$
k_i-k_j+t\le f_i,\qquad
t\le f_i-(k_i-k_j)\le f_i-(i-r).
$$

This remains valid across gaps between forks and on a timeout. Once the right-hand side is nonpositive no later positive duration qualifies.

**Work.** The first $r$ observations are all at most $f_r$. The last had this allowance, and the preceding maximum passed its test. Their total is at most $r f_r\le B$, which pays for row one of the triangle. If no change occurs, use the entire observed prefix for $r$ and omit the tail. An empty prefix costs zero. At rank $r+k$ for $k\ge1$ the positive allowance satisfies

$$
f_{r+k}-k \le f_{1+k}-k.
$$

This is at most the length of triangular row $1+k$. Hence the alternative work is at most $H(B)$. Including the main path gives the upper bound. The algorithm uses a constant number of $O(\log(B+1))$-bit counters beyond one snapshot and the active state. This counts auxiliary storage in the abstract model. Arithmetic and copying are outside the forward cost.

**Sharpness.** Take a length-$B$ main path with forks at the first $q$ steps. At rank $i$ attach a disjoint alternative of length $f_i-i+1$. Its absolute terminal depth is $f_i$. At that horizon every earlier clipped duration is at most $f_i$, so every terminal qualifies. The same last-mark argument forces $B+H(B)$ work. This proves the last row independently of the general price recurrence. The grouping into rows comes from the upper-bound proof in the earlier note. Here the boundary is detected during execution.

**What the counters give up.** On rejection the earlier prefix-history test and the new rule agree through the unchanged prefix. After the change the history test still knows the same long predecessor $j$, so its granted steps are bounded by the new rule's allowance. The new rule in turn never exceeds the local product allowance. These are nested sets of visited edges. They need not coincide. For $B=4$, forks at steps 1 and 3 and durations 3 and 1, the exact test skips the second alternative. The counter rule tries it because it uses rank spacing one in place of step spacing two.

## Where the list analogy ends

With four consecutive forks, put the candidate at the fourth alternative of length one. Permute the first three durations. The list multiset, target rank, target length and target absolute depth all stay fixed.

| Durations in fork order | Longest earlier duration at cutoff 4 | Least strict threshold |
| --- | ---: | ---: |
| 1, 1, 4, 1 | 2 | 8 |
| 1, 4, 1, 1 | 3 | 12 |
| 4, 1, 1, 1 | 4 | 16 |

A symmetric function of list lengths cannot determine this admission test even with the target rank and depth supplied. Nor does the triangle prescribe a fixed list of eligible ranks. If all four alternatives last one step, rank four qualifies already at $B=4$ although $q=2$.

The exact worst-case saving over fixed commitments is $(A(B)-q)/2$. Since $A(B)=B\ln B+O(B)$ by [the divisor estimate](https://dlmf.nist.gov/27.11.E2), the ratio of the two worst-case costs tends to two. This compares maxima and makes no assertion about a factor of two on each input.

## Evidence and limits on attribution

Run `python -m audit.hyperbolic` from the repository root with assertions enabled. The checker enumerates 1,373 ordered unary/binary shapes with 2–10 vertices at thresholds 1 through the vertex count. It compares the product rule, the counter rule and the prefix-history rule, using explicit cutoffs as the strict eligibility oracle. All 24,780 eligible single marks were found. Across 12,825 cases the two adaptive traversals differed on 110 visited sets. The counter rule saw 103 terminal occurrences above threshold. The checker also tests extremal constructions through $B=256$.

| Threshold | Fixed product rows | Adaptive counters |
| ---: | ---: | ---: |
| 4 | 12 | 9 |
| 16 | 66 | 43 |
| 64 | 344 | 208 |
| 256 | 1,722 | 997 |

These are forward counts on the same consecutive-fork tree with lengths $f_i$ and the main terminal marked, using alternatives first. The smaller triangular tree above is what proves the unrestricted lower bound.

[Kirkpatrick's 2009 chapter](https://doi.org/10.1007/978-3-642-04128-0_46) introduced hyperbolic dovetailing. Its [opening pages](https://page-one.springer.com/pdf/preview/10.1007/978-3-642-04128-0_46) discuss interleaving multiple viable processes and intrinsic cost. [Acharya, introduction and Theorem 4](https://doi.org/10.5281/zenodo.25665996) describes the list schedule and a benchmark based on sorted lengths. [Schubr, §3.2](https://doi.org/10.5281/zenodo.25772365) explicitly specifies increasing product order and the divisor table. Their independent-copy restart objectives differ from deterministic coverage of marked terminals.

The statements proved here compare the explicit product schedule and admission rules. They do not rely on an interpretation of Kirkpatrick's numbered theorems. The publisher preview ends before those statements and the manuscript location indexed by [OpenAlex](https://api.openalex.org/works/W4249302711) was unavailable. Whether the full chapter or another source already implies the adaptive construction remains unresolved. No priority claim follows.
