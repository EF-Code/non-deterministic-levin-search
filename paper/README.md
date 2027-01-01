# NLUS manuscript v3

**Emmanuel Francis · 1 January 2027 · GitHub working revision**

[Read the 25-page PDF](../manuscript.pdf) · [LaTeX](../manuscript.tex) · [Standalone source archive](nlus-source.tar.gz) · [Verification script](verify-v3.sh)

## What changed since v2

The central question is how to schedule a program's predicted and unpredicted branches when the cutoff that admits a witness is unknown. A cutoff limits depth along a path. A threshold limits the witness score. Forward work counts all explored steps, including failed attempts and replay.

| Location | Result | Evidence or implementation |
| --- | --- | --- |
| §§2–3, Theorems 1–2 | Rank alternatives across parents at each discrepancy level. Derive the storage threshold, price of stalls and finite recurrence. | [Ranked phases](../ranked_snapshots.py), [checks](../audit/ranked-snapshots.json) |
| §4, Theorem 3 | With enough snapshots, the exact worst case across cutoffs equals the largest admissible tree by edge count. | [Online search](../multi_horizon.py), [coverage](../audit/multi-horizon.json) |
| §5, Theorems 4–5 | For one error, count the upper triangle of the product table. Distinguish fixed commitments from adaptive coverage. | [Product comparison](../docs/hyperbolic.md), [checks](../audit/best-horizon.json) |
| §6, Theorem 6 | For two errors, derive matching orders of forward work for zero, one and at least two slots. | [Construction and audit](../docs/two-errors.md), [small maxima](../audit/cutoff-frontier.json) |
| §7, Theorem 7 | Allocate work over unknown prefix programs, with an unconditional uniform fallback. | [Ranked VM](../ranked_snapshot_vm.py), [uniform segments](../snapshot_segments.py) |
| §8 | Report exhaustive finite checks and VM comparisons, including one example favoring retries. | [84 targets](../vm_results/ranked-snapshots.csv), [two-error retries](../audit/cutoff-vm.json) |
| Appendix A, Theorems 8–9 | Strengthen the replay converse and quantify the cost of greedy coverage on common profiles. | [Unit costs](../audit/verify_segments.py), [weighted check](../audit/v3_replay.py), [results](../audit/v3-replay.json) |

**Replay corrections and scope.** V2 Theorem 37 gave the valid weaker bound $2W/B$. The v3 proof gives $W/B$ for the mass of distinct leaves above a single threshold with positive atomic step costs. The simulator starts with empty slots. The appendix gives counterexamples for a free preloaded checkpoint and for summing leaf-specific scores. It also derives a stronger distinct-leaf charge on nested stems and shows why an optimal admission threshold can lead to excess full-coverage work. The universal guarantee counts simulator and verification transitions. Snapshot traffic and scheduler arithmetic require separate accounting.

**Continuity with earlier versions.** The longer studies of multiple marks, deadlines, advice and word-oracle reconstruction remain in [the December manuscript](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/manuscript.pdf). Its [theorem index and commands](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/paper/README.md) and [source bundle](https://github.com/EF-Code/non-deterministic-levin-search/blob/67bdc1efa0e7bcb8d3e67d664596ca57f15221e2/paper/nlus-source.tar.gz) retain the old numbering.

## Companion material

* **Offline checkpointing** assumes a known execution tree and requires all leaves. See [free transfers](../replay/note.pdf), [charged transfers](../replay/charges.pdf), [depth-first order](../replay/ratio.pdf) and [planner controls](../replay/README.md).
* **NLUS–Nodus** compares checkpoint placement for a fixed compression menu. See the [study and pinned Nodus record](../docs/nlus-nodus.md). The execution times and codec outputs concern that menu.

Independent mathematical review and historical priority are open. The [prior-work comparison](../docs/ranked-prior-art.md) records the limits of the literature search. The PDF discloses AI assistance.

## Metadata for the next Zenodo version

Use **v3** in the [existing Zenodo series](https://doi.org/10.5281/zenodo.25407331). [V2](https://doi.org/10.5281/zenodo.25516620) was issued on 22 December 2026 and [v1](https://doi.org/10.5281/zenodo.25407332) on 19 December 2026. Those DOIs identify earlier releases. This GitHub revision does not assign a new DOI. The publication date should reflect the actual release.

**Title**

```text
Non-deterministic Levin Universal Search: Ranked Search with Limited Snapshots and Unknown Time Cutoffs
```

**Author** Emmanuel Francis

**Abstract**

```text
A deterministic searcher runs a program that requests binary choices. At each fork a predictor suggests one direction. How much forward work suffices to find a verified witness when the searcher can save only a few configurations and does not know when to stop unsuccessful runs? We rank deviations from the predictor separately at each level of a computation tree. For a fixed cap of $h$ deviations and a strict ranked threshold $B$, the untruncated search takes linear worst-case work with $h$ saved states. With $s<h$ saved states the optimal order is $B^{1+1/(s+1)}$. Allowing each witness to qualify at its own time cutoff changes the answer. With one deviation and one saved state the exact worst case is $B$ plus the number of positive integer pairs $i\le j$ with $ij\le B$. With two deviations the optimal orders for zero, one and at least two saved states are respectively $B^2\log B$, $B^{3/2}$ and $B^{5/4}$. A packing argument bounds how often later branches can start earlier in absolute time. We combine these guarantees with prefix-program scheduling, sharpen a replay converse for weighted paths and test the algorithms by enumeration and on a virtual machine. The lower bounds concern hidden acceptance in a forward-only tree.
```

**Suggested version note**

> This revision develops ranked NLUS under snapshot limits and unknown time cutoffs. It gives an exact one-error count and matching two-error bounds, strengthens the weighted replay converse, and adds reproducible tree and virtual-machine checks. Offline checkpoint planning and the Nodus compression experiments are maintained as companion studies.

For arXiv, the suggested primary category is cs.CC, with cs.DS a possible cross-list. [TeX guidance](https://info.arxiv.org/help/submit_tex.html) · [Submission metadata](https://info.arxiv.org/help/prep.html)

## Reproduce the PDF and measurements

The archive contains a single self-contained `manuscript.tex` with embedded bibliography. The earlier pilot and deadline figures are no longer inputs. Run the following from the repository root for an isolated two-pass build and byte comparison.

```sh
bash paper/verify-v3.sh --build-only
```

For the JSON and CSV checks as well, run `bash paper/verify-v3.sh` with Python 3.10+ and assertions enabled. The script prints the segment controls for comparison with Appendix A. Run the repository tests separately with `python -m unittest discover -s tests`. The finite checks share code and cannot establish unrestricted theorems.

To build from the standalone archive in a clean directory, run

```sh
tar -xzf /path/to/nlus-source.tar.gz
export SOURCE_DATE_EPOCH=1798761600 FORCE_SOURCE_DATE=1
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error manuscript.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error manuscript.tex
```

To recreate the archive after editing, run this from the repository root with GNU tar and gzip.

```sh
tar --format=ustar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --mode=0644 -cf - manuscript.tex | gzip -n > paper/nlus-source.tar.gz
```

The clean build with pdfTeX 1.40.26 on TeX Live 2025/dev (Debian) reproduced the PDF byte for byte. Other toolchains may change the bytes. The [local arXiv preflight parser](https://github.com/arXiv/submission-tools/tree/551938973e3b0900a320b2aa2003c44da74c72ac/tex2pdf-tools) returned `success` and selected `manuscript.tex` alone. No submission was made.

| File | SHA-256 |
| --- | --- |
| `manuscript.pdf` | `e127ca9caa92b02c03a837d587786276b8388d8e0315c92e0c5828cd9c7f959d` |
| `nlus-source.tar.gz` | `b5921ca5b0d6d57f374ac1968205e8f5ac532e00856f430fc442977b14651697` |
