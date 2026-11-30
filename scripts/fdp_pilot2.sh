#!/bin/bash
# FDP pilot 2: more variants, same short window -> results/fdp_pilot/<trace>/<variant>.json (resumable)
R=$HOME/prefetch_project; T=/mnt/d/champsim_traces; O=$R/results/fdp_pilot; mkdir -p $O
job() { v=$1; t=$2
  w=$(basename "$t" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//'); mkdir -p $O/$w; out=$O/$w/$v
  [ -f $out.json ] && return
  HI="1:12,1:16,1:24,1:32,1:48"
  case $v in
    fix12) export FDP_LEVELS=$HI FDP_LEVEL=1;;
    fix16) export FDP_LEVELS=$HI FDP_LEVEL=2;;
    fix24) export FDP_LEVELS=$HI FDP_LEVEL=3;;
    dynU) export FDP_ACCUP=1;;
    dynL) export FDP_ACCUP=1 FDP_ACCDEC=1 FDP_ALOW=0.6;;
    dynX) export FDP_LEVELS="1:2,1:3,1:5,1:8,1:16" FDP_BASE=2 FDP_ACCUP=1;;
    dynY) export FDP_LEVELS="1:3,1:5,1:8,1:16,1:32" FDP_BASE=1 FDP_ACCUP=1;;
  esac
  FDP_OUT=$out.hist $R/ChampSim_fdp/bin/1C.fullBW.fdp -w 3000000 -i 10000000 --hide-heartbeat --json $out.json.tmp $t > /dev/null 2>&1 && mv $out.json.tmp $out.json
}
export -f job; export R T O
TR=$(ls $T/603.bwaves_s-891B.champsimtrace.xz $T/605.mcf_s-1554B.champsimtrace.xz $T/619.lbm_s-4268B.champsimtrace.xz $T/620.omnetpp_s-141B.champsimtrace.xz $T/623.xalancbmk_s-165B.champsimtrace.xz $T/649.fotonik3d_s-1176B.champsimtrace.xz $T/ligra_BFSCC*17000M*.xz $T/ligra_PageRankDelta*17000M*.xz $T/ligra_Triangle*.xz $T/llama2.c-stories110M.1.champsimtrace.gz)
for t in $TR; do for v in fix12 fix16 fix24 dynU dynL dynX dynY; do echo "$v $t"; done; done | xargs -P 4 -L 1 bash -c 'job "$0" "$1"'
