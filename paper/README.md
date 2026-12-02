# Build the review manuscript

The [working paper](../manuscript.pdf) proves a distinct-leaf lower bound for free-order witness search under a fixed snapshot budget. It derives a matching upper exponent, relates it to classical pointer simulation, and reports both VM transitions and serialized bytes across 64 targets. For the nested-stem family it also determines the optimal expected work when several leaves accept and their locations are sampled uniformly. The reproducibility section links to the experimental revision and commands. Appendix A gives the machine simulation and path compiler.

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

The author line uses the project's existing EF-Code byline. This edition is available for author and independent scientific review. Source packaging and local compilation establish that readers can rebuild the paper.
