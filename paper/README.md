# Manuscript and arXiv submission

The [working paper](../manuscript.pdf) proves a distinct-leaf lower bound for free-order witness search under a fixed snapshot budget. It derives a matching upper exponent, relates it to classical pointer simulation, and reports both VM transitions and serialized bytes across 64 targets. For the nested-stem family it also determines the optimal expected work when several leaves accept and their locations are sampled uniformly. Proposition 3 gives the optimal fixed-deadline success probabilities for two uniform or adversarially placed marks on the four-leaf tree. Proposition 4 shows that the gap persists along a growing family, even when the placements give each leaf the same probability of being marked. Theorem 5 gives the asymptotically optimal deadlines for any fixed success probability on this one-snapshot family. The reproducibility section links to the experimental revision and commands. Appendix A gives the machine simulation and path compiler.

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
How much deterministic replay is unavoidable when a searcher can retain only $k$ configurations of a nondeterministic computation? In a forward-only binary tree simulator, the optimal worst-case work to reach a verified goal of slenderness cost at most $C$ is $\Theta_k(C^{1+1/(k+1)})$ for fixed $k$. Classical pointer simulation yields the upper exponent. For the lower bound we construct trees with $m^{k+1}$ leaves on which visiting any $j$ distinct leaves requires at least $mj$ forward transitions, in any order and with adaptive checkpoints. A uniformly hidden goal gives the same exponent in expectation. For multiple uniformly placed goals, a prefix schedule gives optimal expected work up to constants. On a one-snapshot family with $m$ marks among $m^2$ leaves, the least deadline for success probability $1-e^{-1}$ is asymptotic to $m^2$ under uniform placement and $2m^2$ for a guarantee over all placements. The upper bound applies to the program-and-choice tree of Non-deterministic Levin Universal Search (NLUS). On a supplied program, our virtual machine verifies all 64 six-bit equality targets using 290,637 transitions in total with zero snapshot slots, 186,173 with one, and 141,005 with two. The one- and two-slot schedules restore 598,192 and 683,376 bytes, respectively.
```

**Suggested primary category** is cs.CC (Computational Complexity). The main theorem is a resource tradeoff with matching upper and lower bounds in a specified computation model. The traversal algorithm also makes cs.DS (Data Structures and Algorithms) a possible cross-list. [Category descriptions](https://arxiv.org/category_taxonomy)

**Optional comments field**

```text
13 pages, 1 figure. Code and reproducibility materials at https://github.com/EF-Code/non-deterministic-levin-search
```

**License and endorsement.** The manuscript discloses Codex assistance in its reproducibility section. The rights holder chooses the distribution license in the submission form. That choice is irrevocable for the posted version. The submission flow indicates whether the account needs endorsement for the category. [Metadata instructions](https://info.arxiv.org/help/prep.html) · [License options](https://info.arxiv.org/help/license/index.html) · [Endorsement](https://info.arxiv.org/help/endorsement.html)

## Source upload and build

The [source archive](nlus-source.tar.gz) contains the LaTeX manuscript and the PDF figure at the path used by LaTeX. The bibliography is embedded. Build in an empty directory with pdfLaTeX and the standard packages listed in the manuscript preamble.

```sh
tar -xzf /path/to/nlus-source.tar.gz
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error manuscript.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error manuscript.tex
```

To regenerate the archive from the repository root with GNU tar and gzip, run the following command.

```sh
tar --format=ustar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --mode=0644 -cf - manuscript.tex outputs/pilot.pdf | gzip -n > paper/nlus-source.tar.gz
```

For this source archive, arXiv's open-source preflight parser returned `success` locally, selected `manuscript.tex` as the sole top-level file, and identified `outputs/pilot.pdf` as its figure. Two clean pdfLaTeX passes with TeX Live 2025/dev (Debian), `SOURCE_DATE_EPOCH=1796169600` and `FORCE_SOURCE_DATE=1`, reproduced the 13-page repository PDF byte for byte. The archive SHA-256 is `ece2189053200d56464a058471461c7af78c9ca155e29b77471f2d032b2fbf5c`. The author can inspect arXiv's own processed PDF in the submission preview. [Parser revision](https://github.com/arXiv/submission-tools/tree/551938973e3b0900a320b2aa2003c44da74c72ac/tex2pdf-tools) · [arXiv TeX instructions](https://info.arxiv.org/help/submit_tex.html)
