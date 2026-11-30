#!/bin/bash
# usage: run_dump.sh <trace path>  -> /mnt/d/champsim_dumps/<trace>.l2dump.txt
trace=$1
name=$(basename "$trace" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//')
mkdir -p /mnt/d/champsim_dumps "$HOME/prefetch_project/results/$name"
L2_DUMP="/mnt/d/champsim_dumps/$name.l2dump.txt" $HOME/prefetch_project/ChampSim_dump/bin/1C.fullBW.nopref_dump \
  -w 50000000 -i 100000000 --json "$HOME/prefetch_project/results/$name/dump_run.json" "$trace" \
  > "$HOME/prefetch_project/results/$name/dump_run.txt" 2>&1
