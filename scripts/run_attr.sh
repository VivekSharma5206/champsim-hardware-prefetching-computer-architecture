#!/bin/bash
# Miss-attribution runs (ChampSim_attr binaries, full window, 3 jobs at a time) -> results/attr/<trace>/<cfg>.{json,attr.txt}
R=$HOME/prefetch_project; T=/mnt/d/champsim_traces
job() { cfg=$1; trace=$2
  name=$(basename "$trace" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//')
  out=$R/results/attr/$name; mkdir -p "$out"
  [ -f "$out/$cfg.json" ] && return
  ATTR_OUT="$out/$cfg.attr.txt" $R/ChampSim_attr/bin/1C.fullBW.$cfg -w 50000000 -i 100000000 --hide-heartbeat --json "$out/$cfg.json.tmp" "$trace" > /dev/null 2>&1 && mv "$out/$cfg.json.tmp" "$out/$cfg.json"
}
export -f job; export R
TR=$(ls $T/603.bwaves_s-891B.champsimtrace.xz $T/605.mcf_s-1554B.champsimtrace.xz $T/619.lbm_s-4268B.champsimtrace.xz $T/620.omnetpp_s-141B.champsimtrace.xz $T/623.xalancbmk_s-165B.champsimtrace.xz $T/649.fotonik3d_s-1176B.champsimtrace.xz $T/ligra_BFSCC*17000M*.xz $T/ligra_PageRankDelta*17000M*.xz $T/ligra_Triangle*.xz $T/llama2.c-stories110M.1.champsimtrace.gz)
for t in $TR; do for c in ipstride spp ampm pythia berti; do echo "$c $t"; done; done | xargs -P 3 -L 1 bash -c 'job "$0" "$1"'
