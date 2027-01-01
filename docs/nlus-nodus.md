# NLUS–Nodus study

**Choosing checkpoints for a known search profile** · Emmanuel Francis · 22 December 2026

[Research note (PDF)][pdf] · [Proof source][tex] · [Reproduction guide][study] · [Raw timing samples][samples] · [Weighted audit][audit]

The [Nodus compression experiment][study] separates two questions about replay. How small a threshold suffices to admit every candidate? Once the entire branching profile is known, where should the runner save states to finish with the least repeated work?

## One menu, three schedules

ND03 preserves a running DEFLATE encoder while searching three consecutive blocks with four predictor choices apiece. The experiment fixes the order of all 64 candidates, two checkpoint slots and the verification policy. The two alternative schedules checkpoint after the first and second blocks. The last-use variant also consumes the checkpoint when no future branch needs it.

| Six public inputs | Original phase | Aligned blocks | Aligned with last-use transfer |
| --- | ---: | ---: | ---: |
| Sum of per-input median times, seconds | 5.606 | 4.943 | 4.979 |
| Codec input bytes per pass | 173,419,312 | 151,741,144 | 151,741,144 |
| Predictor transforms per input | 96 | 84 | 84 |
| State copies per input | 208 | 80 | 60 |

The aligned schedule took 11.82% less time by this aggregate and finished sooner in all 30 paired trials. All candidate digests agreed with direct enumeration. Every winning archive was byte-identical. A seventh synthetic input is reported separately. The experiment changes traversal bookkeeping as well as checkpoint placement. The measurements do not establish a general speedup, a reduction in archive size or an advantage at every deadline.

## Implications for NLUS

The [segment theorem in the baseline manuscript][baseline] uses the maximum segment cost divided by its endpoint mass. On a tree with one arity and cost profile shared by all paths, let $M_i$ be the width at depth $i$ and $C_i$ the cumulative cost to that depth. For a segment from depth $d$ to $i$, its contribution to full-coverage work under common cuts is $M_i(C_i-C_d)$. Minimizing the maximum contribution and minimizing their sum can pick different boundaries. On the GPL fixture, the smallest sufficient unit threshold is 192 with 448 steps. Aligned cuts use threshold 320 and finish in 400 steps.

The study gives two proof proposals.

* **A stronger converse.** For distinct visited leaves $S$, forward work $W$, positive threshold $B$ and path score $P_k$, the proposed bound is $B\sum_{v\in S:\ P_k(v)\ge B}w(v)\le W$. This sharpens the factor two in Theorem 37 and allows positive atomic step costs. The proof uses the [occurrence ranks](../replay/charges.pdf) from the offline replay work. It charges one threshold at a time. The [study guide][study] gives a counterexample to summing arbitrary scores across all thresholds.
* **Worst case for longest-prefix greedy.** On common finite unary/binary profiles with equal mass splitting, the ratio between a single greedy phase at the least sufficient budget and optimal unrestricted full-coverage work has supremum $k+1$ for $k$ slots. The comparison counts forward work and excludes checkpoint transfers. It applies to this particular policy. The online witness scheduler still has to handle unknown paths and can stop at a first hit.

## Verify the record

Run <code>python -m audit.verify_segments</code> from the NLUS root. The [unit-cost checker](../audit/verify_segments.py) enumerates 190 unary/binary tree shapes with two through nine vertices, 4,494 nonempty leaf-mask and slot combinations, and 3,575 phases. It now checks the stronger constant. The separate [Nodus audit][audit] records 23,091 threshold comparisons for weighted and unit costs. The proposed proofs still require independent review. The [GitHub v3 manuscript](../manuscript.pdf) includes the converse and the sharp greedy ratio in Appendix A, with a separate [weighted shortest-path check](../audit/v3_replay.py). The codec measurements remain here.

The study inputs were [NLUS 8169c74][baseline] and [Nodus cce05c0][original]. The full record and integrated CLI are pinned to [Nodus 46b152d][release]. In a checkout of that revision, <code>python studies/nlus-nodus/report.py</code> reads the archived samples using only the standard library.

[pdf]: https://github.com/EF-Code/Nodus/blob/46b152da7de9c53285f3dd493fe4ee932adad005/studies/nlus-nodus/study.pdf
[tex]: https://github.com/EF-Code/Nodus/blob/46b152da7de9c53285f3dd493fe4ee932adad005/studies/nlus-nodus/study.tex
[study]: https://github.com/EF-Code/Nodus/tree/46b152da7de9c53285f3dd493fe4ee932adad005/studies/nlus-nodus
[samples]: https://github.com/EF-Code/Nodus/blob/46b152da7de9c53285f3dd493fe4ee932adad005/studies/nlus-nodus/results.jsonl
[audit]: https://github.com/EF-Code/Nodus/blob/46b152da7de9c53285f3dd493fe4ee932adad005/studies/nlus-nodus/audit.json
[baseline]: https://github.com/EF-Code/non-deterministic-levin-search/blob/8169c74273df308ebd963f6f67dbb964fcad5b8d/manuscript.pdf
[original]: https://github.com/EF-Code/Nodus/tree/cce05c0b6ee36a3d2c8be20094b7051bf54e226c
[release]: https://github.com/EF-Code/Nodus/tree/46b152da7de9c53285f3dd493fe4ee932adad005
