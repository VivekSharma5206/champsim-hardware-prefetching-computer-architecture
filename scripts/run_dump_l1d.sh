#!/bin/bash
# L1D demand-load dump (virtual addresses, 50M warmup + 30M measured, max 6M records) -> /mnt/d/champsim_dumps_l1d; resumable
R=$HOME/prefetch_project; T=/mnt/d/champsim_traces; D=/mnt/d/champsim_dumps_l1d; mkdir -p $D
job() { t=$1
  w=$(basename "$t" | sed 's/\.champsimtrace\.xz$//; s/\.trace\.gz$//; s/\.champsimtrace\.gz$//'); mkdir -p $R/results/l1d/$w; j=$R/results/l1d/$w/dump_run.json
  [ -f $j ] && return
  L2_DUMP=$D/$w.l2dump.txt L2_DUMP_CACHE=cpu0_L1D L2_DUMP_MAX=6000000 $R/ChampSim_dump/bin/1C.fullBW.nopref_dump_l1d -w 50000000 -i 30000000 --hide-heartbeat --json $j.tmp $t > /dev/null 2>&1 && mv $j.tmp $j
}
export -f job; export R T D
ls $T/603.bwaves_s-891B.champsimtrace.xz $T/605.mcf_s-1554B.champsimtrace.xz $T/619.lbm_s-4268B.champsimtrace.xz $T/620.omnetpp_s-141B.champsimtrace.xz $T/623.xalancbmk_s-165B.champsimtrace.xz $T/649.fotonik3d_s-1176B.champsimtrace.xz $T/ligra_BFSCC*17000M*.xz $T/ligra_PageRankDelta*17000M*.xz $T/ligra_Triangle*.xz $T/llama2.c-stories110M.1.champsimtrace.gz | xargs -P 4 -n 1 bash -c 'job "$0"'
