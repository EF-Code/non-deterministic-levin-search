# Manuscript, Zenodo and arXiv submission

Emmanuel Francis, *Non-deterministic Levin Universal Search: Finding Hidden Witnesses with a Fixed Snapshot Budget*. Zenodo preprint, 2026. [All versions](https://doi.org/10.5281/zenodo.25407331) · [Version 1, issued 19 December 2026](https://doi.org/10.5281/zenodo.25407332).

The PDF and source bundle here follow the GitHub working revision. The 21 December revision adds Sections 4 and 7. Use a version-specific DOI when referencing an archived result. The all-versions DOI follows Zenodo releases and does not track individual GitHub merges.

The [working paper](../manuscript.pdf) proves a distinct-leaf lower bound for free-order witness search under a fixed snapshot budget. It derives a matching upper exponent, relates it to classical pointer simulation, and reports both VM transitions and serialized bytes across 64 targets. For the nested-stem family it also determines the optimal expected work when several leaves accept and their locations are sampled uniformly. Proposition 3 gives the optimal fixed-deadline success probabilities for two uniform or adversarially placed marks on the four-leaf tree. Proposition 4 shows that the gap persists along a growing family, even when the placements give each leaf the same probability of being marked. Theorem 5 gives the asymptotically optimal deadlines for any fixed success probability on this one-snapshot family. Theorem 6 extends the deadline calculation to every fixed positive slot count. Run `python snapshot_deadlines.py` from the repository root to reproduce the allocation constants and the simulated step counts. Theorem 7 gives converging bounds on the optimal worst-case mean. Proposition 8 gives the sharp guarantee at each earlier deadline under an optimal terminal policy. Theorem 9 identifies the joint guarantees at any fixed list of deadlines with those of a [symmetric box search in the limit](../docs/snapshot-prior-art.md#search-with-switching-costs). Run `python snapshot_switch_search.py` for the finite box comparison.

Theorem 10 gives tighter bounds on the limiting mean by ordering visits according to their detection probability per unit cost. Run `python -I -S audit/verify_rates.py` to check these intervals with standard Python. The [visit-order audit](../docs/snapshot-prior-art.md#ordering-visits-to-bound-expected-work) explains the proof and how to regenerate the proposed schedules.

Theorem 11 characterizes the optimal mean given several deadline requirements. Proposition 12 calculates the extra mean work required for optimal success at a sufficiently late deadline. Run `python -I -S audit/verify_profile.py` for the [certified comparison](../docs/snapshot-prior-art.md#expected-work-under-deadline-constraints). Run `python plot_profile.py` with Matplotlib 3.10.8 and NumPy for [Figure 1](../outputs/profile.pdf).

Theorem 13 covers partial sweeps and proves that the least mean required for optimal success first reaches a local maximum and then a local minimum as the deadline grows. Run `python -I -S audit/verify_early.py` for the [turning points and half-sweep intervals](../docs/snapshot-prior-art.md#early-deadlines-and-the-two-turning-points) and `python plot_early.py` for [Figure 2](../outputs/early.pdf).

Theorem 14 rules out a common optimum for mean work and success at any fixed positive time after the stem for two or more slots. Run `python -I -S audit/verify_price.py` to verify the [linear lower bounds](../docs/snapshot-prior-art.md#strict-cost-of-deadline-optimality).

Proposition 15 bounds the initial success rate under mean optimization. Run `python -I -S audit/verify_initial.py` to check the intervals and `python -I -S audit/verify_two_locations.py` for the finite graph example. The [proof notes](../docs/snapshot-prior-art.md#initial-success-and-imperfect-graph-search) explain the order of limits and the graph model.

Theorem 16 gives a sharp simultaneous guarantee across all deadlines on a family of four-leaf trees and computes the minimum mean work. Run `python snapshot_four_leaf.py` to reproduce the [exact finite games](../docs/snapshot-prior-art.md#one-four-leaf-policy-across-deadlines) with zero, one and two slots.

Theorem 17 shows that even unlimited snapshots cannot achieve all the separate deadline optima on symmetric eight-leaf trees with two hidden marks. Run `python -I -S audit/verify_eight.py` to check the two sharp fractions. [Worked example and comparison with expanding search](../docs/snapshot-prior-art.md#eight-leaves-with-enough-snapshots-to-avoid-replay).

Theorem 18 gives bounds across all depths, a policy for arbitrary mark counts and an exact sixteen-leaf example. Run `python snapshot_blocks.py` and `python -I -S audit/verify_depth.py`. [Proof outline, prior work and reproduction](../docs/snapshot-prior-art.md#a-deadline-gap-at-every-depth).

Theorem 19 determines the worst simultaneous fraction over all sixteen-leaf level lengths with at least eight snapshots. It proves a sharp two-bit threshold for selecting orders in advance. Proposition 20 shows why adaptive selection needs no advance message. Run `python -I -S audit/verify_sixteen.py` and `python snapshot_advice.py`. The [certificate and code](https://github.com/EF-Code/non-deterministic-levin-search/tree/39e21be28320303c95f512407fc8ef8f3ab48674) are pinned separately from the TeX archive. [Explanation and prior work](../docs/snapshot-prior-art.md#what-two-bits-buy-on-sixteen-leaves).

Theorem 21 gives the exact deterministic advice cost of choosing an order that attains 80% of every deadline optimum on a family of growing binary depth. An adaptive search attains 81% with three snapshots. Theorem 22 proves a 75% asymptotic threshold, including a lower bound with shared coins. Run `python -I -S audit/verify_scale.py` and `python snapshot_scale.py` for the [finite checks and replay experiment](../docs/snapshot-prior-art.md#how-advice-grows-with-depth).

Theorem 23 resolves the fixed-message question. A single precommitted order law with zero advice exceeds 75% at every finite depth, and its optimal excess decays exponentially. Theorem 24 shows that one advice bit with shared randomness eventually beats every fixed number of bits with independent randomness. Run `python -I -S audit/verify_threshold.py` and `python snapshot_threshold.py` for the [checks and literature comparison](../docs/snapshot-prior-art.md#the-finite-advantage-and-shared-randomness).

Theorem 25 gives matching asymptotic bounds on the number of shared bits needed to retain half the optimal one-bit advantage over 75%. Run `python -m audit.verify_seeds` for the [finite comparison table and connection to dynamic dictionaries](../docs/snapshot-prior-art.md#the-cost-of-sharing-a-random-seed).

Theorem 26 and Lemmas 27–28 establish the work bound for a separate oracle model in which one word changes per transition. Proposition 29 shows that completing a saved vector with one extra word can reduce optimal work by an unbounded factor. Run `python snapshot_history.py` and `python -m audit.verify_history` for the [charged schedules and exact small-tree checks](../docs/snapshot-prior-art.md#compressed-histories-and-the-value-of-one-word).

Theorem 30 and Lemmas 31–32 extend the analysis to logarithmic word lengths. Theorem 33 locates the padding threshold for retaining the full one-word advantage. Run `python snapshot_packed.py`, `python -m audit.verify_packed` and `python -m audit.verify_windows` for the [experiment and proof checks](../docs/snapshot-prior-art.md#logarithmic-words-and-packed-undo-records).

Theorem 34 matches the work bounds up to constant factors and determines the exponent when word width grows proportionally to vector length. Proposition 35 extends the bound across all undo budgets. Run `python snapshot_depth_log.py` and `python -m audit.verify_depth_log` for the [equal-budget comparison and local checks](../docs/snapshot-prior-art.md#the-savings-exponent-at-fixed-word-width-ratio).

Theorem 37 gives a path score for fixed-slot replay and a converse for the mass of inspected leaves. Theorem 38 applies the scheduler to unknown programs and choices, recovering the Levin transition bound with no saved configurations. Run `python snapshot_segments.py` and `python -m audit.verify_segments` for the [VM comparisons and exact checks](../docs/snapshot-prior-art.md#scheduling-programs-by-the-positions-of-choices).

Run `python -I -S audit/verify_mean.py` from the repository root to verify the earlier Theorem 7 bounds with standard Python. [Proof and literature audit](../docs/snapshot-prior-art.md#audit-of-the-fixed-slot-results-13-december-2026) Run `python snapshot_mean.py` with NumPy and SciPy to reproduce the numerical bounds (tested with NumPy 2.3.5 and SciPy 1.17.0). The checker uses integer arithmetic to validate the solver’s proposed time prices and search schedules. The reproducibility section links to the experimental revision and commands. Appendix A gives the machine simulation and path compiler.

## Submission fields

**Title**

```text
Non-deterministic Levin Universal Search: Finding Hidden Witnesses with a Fixed Snapshot Budget
```

**Author**

```text
Emmanuel Francis
```

**Abstract**

```text
How much replay is unavoidable with $k$ saved configurations? In a forward-only binary tree simulator, the optimal worst-case work to reach a verified goal of slenderness cost at most $C$ is $\Theta_k(C^{1+1/(k+1)})$. A finer bound uses the positions of choices. Partition the path into at most $k+1$ segments, minimizing the maximum segment length divided by the probability of reaching its endpoint. An online scheduler attains this score up to a factor depending on $k$. A converse bounds the probability mass of inspected leaves above any score threshold. The bounds match on trees whose leaves have a common branching profile. Applied to Non-deterministic Levin Universal Search (NLUS), the scheduler finds a verified witness in fewer than $4\cdot 2^{L_R(x)}$ simulated transitions even with zero snapshots, where $L_R$ charges program bits, consumed choice bits and rounded log runtime. On 64 six-bit targets, two slots reduce transitions from 300,736 to 114,912. In a separate word oracle, each transition replaces one hidden word of an $s$-word vector. With $ps+b$ data words, $0\le b<s$, and logarithmic control space, arbitrary encodings give optimal work $\Theta_p(C(C/(b+1))^{1/p})$ for suitable word and vector sizes. On a nested family we determine the savings from partial undo records up to constant factors. For several hidden marks we compare uniform and worst-case placement. A symmetric box search with switching costs characterizes the least limiting worst-case mean subject to multiple deadlines for $k\ge2$. With two marks on a depth-$d$ family, the optimal advantage over $75\%$ of every deadline optimum with $m$ deterministically selected order distributions is $2^{-\Theta(d/m)}$ for $m\le d$. One advice bit with shared coins eventually beats every fixed number with private coins. Preserving half the optimal one-bit advantage takes $\Theta(\log\log d)$ shared bits.
```

**Suggested primary category** is cs.CC (Computational Complexity). The main theorem is a resource tradeoff with matching upper and lower bounds in a specified computation model. The traversal algorithm also makes cs.DS (Data Structures and Algorithms) a possible cross-list. [Category descriptions](https://arxiv.org/category_taxonomy)

**Optional comments field**

```text
68 pages, 3 figures. Code and reproducibility materials at https://github.com/EF-Code/non-deterministic-levin-search
```

**License and endorsement.** The manuscript discloses Codex assistance in its reproducibility section. The rights holder chooses the distribution license in the submission form. That choice is irrevocable for the posted version. The submission flow indicates whether the account needs endorsement for the category. [Metadata instructions](https://info.arxiv.org/help/prep.html) · [License options](https://info.arxiv.org/help/license/index.html) · [Endorsement](https://info.arxiv.org/help/endorsement.html)

## Source upload and build

The [source archive](nlus-source.tar.gz) contains the LaTeX manuscript and all three PDF figures at the paths used by LaTeX. The bibliography is embedded. Build in an empty directory with pdfLaTeX and the standard packages listed in the manuscript preamble.

```sh
tar -xzf /path/to/nlus-source.tar.gz
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error manuscript.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error manuscript.tex
```

To regenerate the archive from the repository root with GNU tar and gzip, run the following command.

```sh
tar --format=ustar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --mode=0644 -cf - manuscript.tex outputs/pilot.pdf outputs/profile.pdf outputs/early.pdf | gzip -n > paper/nlus-source.tar.gz
```

For this source archive, arXiv's open-source preflight parser returned `success` locally, selected `manuscript.tex` as the sole top-level file, and identified `outputs/profile.pdf`, `outputs/early.pdf` and `outputs/pilot.pdf`. Two clean pdfLaTeX passes with TeX Live 2025/dev (Debian), `SOURCE_DATE_EPOCH=1796169600` and `FORCE_SOURCE_DATE=1`, reproduced the 68-page repository PDF byte for byte. The archive SHA-256 is `c35565e8144c49c205bfaae9478cd5559f0ba42be426c877fbed7fa0e513fd5c`. The author can inspect arXiv's own processed PDF in the submission preview. [Parser revision](https://github.com/arXiv/submission-tools/tree/551938973e3b0900a320b2aa2003c44da74c72ac/tex2pdf-tools) · [arXiv TeX instructions](https://info.arxiv.org/help/submit_tex.html)
