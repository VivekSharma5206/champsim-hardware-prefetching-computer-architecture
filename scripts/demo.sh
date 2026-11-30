#!/bin/bash
# Mid-evaluation demo: the 4 L2-prefetcher configs on one trace over a SHORT window,
# then the metrics table and the access-pattern characterization (properties A, B, C).
# usage: demo.sh [trace]      env: WARMUP (default 5M), SIM (default 10M)
ROOT=$HOME/prefetch_project
TRACE=${1:-/mnt/d/champsim_traces/623.xalancbmk_s-165B.champsimtrace.xz}
W=${WARMUP:-5000000}; I=${SIM:-10000000}
name=$(basename "$TRACE" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//')
OUT=$ROOT/demo_out/$name
mkdir -p "$OUT"
echo "== 1/3  running 4 configs on $name (warmup $W, measured $I instructions) in parallel"
for c in nopref ipstride spp ampm; do
  $ROOT/ChampSim/bin/1C.fullBW.$c -w "$W" -i "$I" --hide-heartbeat --json "$OUT/$c.json" "$TRACE" > "$OUT/$c.txt" 2>&1 &
done
wait
echo
echo "== 2/3  metrics (IPC speedup, coverage, DRAM traffic, accuracy)"
python3 "$ROOT/scripts/compare.py" "$OUT"
echo
echo "== 3/3  L2 demand-access dump and characterization (A: PC-local delta, B: delta history, C: spatial footprint)"
L2_DUMP="$OUT/l2dump.txt" L2_DUMP_MAX=500000 "$ROOT/ChampSim_dump/bin/1C.fullBW.nopref_dump" -w "$W" -i "$I" --hide-heartbeat --json "$OUT/dump_run.json" "$TRACE" > "$OUT/dump_run.txt" 2>&1
python3 "$ROOT/scripts/analyze_dump.py" "$OUT/l2dump.txt"
echo
echo "demo output files are in $OUT (short-window numbers are for demonstration, not the report results)"
