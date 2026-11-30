#!/bin/bash
# pilot 3 (short window) then full-window FDP runs; resumable
R=$HOME/prefetch_project; T=/mnt/d/champsim_traces
job() { m=$1; v=$2; t=$3
  w=$(basename "$t" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//')
  if [ $m = short ]; then O=$R/results/fdp_pilot; W="-w 3000000 -i 10000000"; else O=$R/results/fdp_full; W="-w 50000000 -i 100000000"; fi
  mkdir -p $O/$w; out=$O/$w/$v
  [ -f $out.json ] && return
  case $v in
    fix24) export FDP_LEVELS="1:12,1:16,1:24,1:32,1:48" FDP_LEVEL=3;;
    dynY)  export FDP_LEVELS="1:3,1:5,1:8,1:16,1:32" FDP_BASE=1 FDP_ACCUP=1;;
    dynZ)  export FDP_LEVELS="1:1,1:3,1:8,1:16,1:32" FDP_BASE=2 FDP_ACCUP=1 FDP_ACCDEC=1 FDP_ALOW=0.6;;
    dynZ5) export FDP_LEVELS="1:1,1:3,1:8,1:16,1:32" FDP_BASE=2 FDP_ACCUP=1 FDP_ACCDEC=1 FDP_ALOW=0.5;;
    dynZB) export FDP_LEVELS="1:1,1:3,1:8,1:16,1:32" FDP_BASE=2 FDP_ACCUP=1 FDP_ACCDEC=1 FDP_ALOW=0.6 FDP_BW=1;;
  esac
  FDP_OUT=$out.hist $R/ChampSim_fdp/bin/1C.fullBW.fdp $W --hide-heartbeat --json $out.json.tmp $t > /dev/null 2>&1 && mv $out.json.tmp $out.json
}
export -f job; export R
TR=$(ls $T/603.bwaves_s-891B.champsimtrace.xz $T/605.mcf_s-1554B.champsimtrace.xz $T/619.lbm_s-4268B.champsimtrace.xz $T/620.omnetpp_s-141B.champsimtrace.xz $T/623.xalancbmk_s-165B.champsimtrace.xz $T/649.fotonik3d_s-1176B.champsimtrace.xz $T/ligra_BFSCC*17000M*.xz $T/ligra_PageRankDelta*17000M*.xz $T/ligra_Triangle*.xz $T/llama2.c-stories110M.1.champsimtrace.gz)
{ for t in $TR; do for v in dynZ dynZ5 dynZB; do echo "short $v $t"; done; done
  for t in $TR; do for v in fix24 dynY; do echo "full $v $t"; done; done; } | xargs -P 4 -L 1 bash -c 'job "$0" "$1" "$2"'
