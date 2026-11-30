#!/bin/bash
# full-window dynZ runs (resumable)
R=$HOME/prefetch_project; T=/mnt/d/champsim_traces; O=$R/results/fdp_full
job() { t=$1
  w=$(basename "$t" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//'); mkdir -p $O/$w; out=$O/$w/dynZ
  [ -f $out.json ] && return
  export FDP_LEVELS="1:1,1:3,1:8,1:16,1:32" FDP_BASE=2 FDP_ACCUP=1 FDP_ACCDEC=1 FDP_ALOW=0.6
  FDP_OUT=$out.hist $R/ChampSim_fdp/bin/1C.fullBW.fdp -w 50000000 -i 100000000 --hide-heartbeat --json $out.json.tmp $t > /dev/null 2>&1 && mv $out.json.tmp $out.json
}
export -f job; export R T O
ls $T/603.bwaves_s-891B.champsimtrace.xz $T/605.mcf_s-1554B.champsimtrace.xz $T/619.lbm_s-4268B.champsimtrace.xz $T/620.omnetpp_s-141B.champsimtrace.xz $T/623.xalancbmk_s-165B.champsimtrace.xz $T/649.fotonik3d_s-1176B.champsimtrace.xz $T/ligra_BFSCC*17000M*.xz $T/ligra_PageRankDelta*17000M*.xz $T/ligra_Triangle*.xz $T/llama2.c-stories110M.1.champsimtrace.gz | xargs -P 4 -n 1 bash -c 'job "$0"'
