#!/bin/bash
# usage: run_batch.sh <trace> [<trace> ...]
# Runs nopref/ipstride/spp/ampm on each trace, 4 jobs at a time; skips runs whose .json exists.
S=$HOME/prefetch_project/scripts
for t in "$@"; do
  name=$(basename "$t" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//')
  for c in nopref ipstride spp ampm pythia berti; do
    [ -f "$HOME/prefetch_project/results/$name/$c.json" ] || echo "$c $t"
  done
done | xargs -P 4 -L 1 $S/run_one.sh
