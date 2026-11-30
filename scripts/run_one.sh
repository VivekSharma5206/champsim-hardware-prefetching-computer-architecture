#!/bin/bash
# usage: run_one.sh <config: nopref|ipstride|spp|ampm> <trace path>
cfg=$1; trace=$2
name=$(basename "$trace" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//')
out=$HOME/prefetch_project/results/$name
mkdir -p "$out"
$HOME/prefetch_project/ChampSim/bin/1C.fullBW.$cfg -w 50000000 -i 100000000 \
  --json "$out/$cfg.json" "$trace" > "$out/$cfg.txt" 2>&1
