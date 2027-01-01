#!/usr/bin/env bash
# Run from the repository root. Keep every generated file outside the checkout.
set -euo pipefail
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export SOURCE_DATE_EPOCH=1798761600 FORCE_SOURCE_DATE=1
test "$(tar -tzf paper/nlus-source.tar.gz)" = manuscript.tex
tar -xzf paper/nlus-source.tar.gz -C "$scratch"
cmp manuscript.tex "$scratch/manuscript.tex"
(
    cd "$scratch"
    for pass in 1 2; do
        pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error manuscript.tex > "build-$pass.log" ||
            { tail -30 "build-$pass.log"; exit 1; }
    done
    if grep -E 'Warning|Overfull|Underfull' manuscript.log; then exit 1; fi
)
cmp manuscript.pdf "$scratch/manuscript.pdf"
echo "Clean source build matches manuscript.pdf"
if [[ ${1:-} == --build-only ]]; then exit 0; fi
for name in ranked_snapshots best_horizon hyperbolic multi_horizon cutoff_frontier cutoff_vm v3_replay; do
    python -m "audit.$name" > "$scratch/$name.json"
    cmp "audit/${name//_/-}.json" "$scratch/$name.json"
    echo "$name matches"
done
python -m audit.verify_segments
python ranked_snapshot_vm.py > "$scratch/ranked.csv"
cmp vm_results/ranked-snapshots.csv "$scratch/ranked.csv"
echo "Ranked VM counts match"
python snapshot_segments.py
