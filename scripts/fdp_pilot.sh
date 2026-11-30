#!/bin/bash
# FDP pilot: short-window sweep (3M warmup + 10M measured) -> results/fdp_pilot/<trace>/<variant>.json (resumable)
R=$HOME/prefetch_project; T=/mnt/d/champsim_traces; O=$R/results/fdp_pilot; mkdir -p $O
job() { v=$1; t=$2
  w=$(basename "$t" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//'); mkdir -p $O/$w; out=$O/$w/$v
  [ -f $out.json ] && return
  fdp=$R/ChampSim_fdp/bin/1C.fullBW.fdp
  case $v in
    nopref) cmd=$R/ChampSim/bin/1C.fullBW.nopref;;
    ip) cmd=$R/ChampSim_fdp/bin/1C.fullBW.ipstride;;
    fix[1-5]) export FDP_LEVEL=${v#fix}; cmd=$fdp;;
    dyn) cmd=$fdp;;
    dynacc) export FDP_ACCDEC=1; cmd=$fdp;;
  esac
  FDP_OUT=$out.hist $cmd -w 3000000 -i 10000000 --hide-heartbeat --json $out.json.tmp $t > /dev/null 2>&1 && mv $out.json.tmp $out.json
}
export -f job; export R T O
TR=$(ls $T/603.bwaves_s-891B.champsimtrace.xz $T/605.mcf_s-1554B.champsimtrace.xz $T/619.lbm_s-4268B.champsimtrace.xz $T/620.omnetpp_s-141B.champsimtrace.xz $T/623.xalancbmk_s-165B.champsimtrace.xz $T/649.fotonik3d_s-1176B.champsimtrace.xz $T/ligra_BFSCC*17000M*.xz $T/ligra_PageRankDelta*17000M*.xz $T/ligra_Triangle*.xz $T/llama2.c-stories110M.1.champsimtrace.gz)
for t in $TR; do for v in nopref ip fix1 fix2 fix3 fix4 fix5 dyn dynacc; do echo "$v $t"; done; done | xargs -P 4 -L 1 bash -c 'job "$0" "$1"'
