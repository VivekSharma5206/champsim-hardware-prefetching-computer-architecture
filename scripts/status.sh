#!/bin/bash
cd ~/prefetch_project/results || exit 1
date +%H:%M
for d in */; do d=${d%/}; n=$(ls $d/{nopref,ipstride,spp,ampm}.json 2>/dev/null | wc -l); echo "$n/4  ${d:0:50}"; done
echo "--- running (elapsed, config, trace):"
ps -eo etime,args | grep [f]ullBW | sed 's#/home/nisch/prefetch_project/ChampSim[_a-z]*/bin/1C.fullBW.##; s#/mnt/d/champsim_traces/##' | cut -c1-100
