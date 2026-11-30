#!/bin/bash
set -eo pipefail
cd ~/prefetch_project/ChampSim_attr
./config.sh --join chain ../configs/nopref.json ../configs/ipstride.json ../configs/spp.json ../configs/ampm.json ../configs/berti.json
make -j4 2>&1 | cut -c1-120 | tail -1
./config.sh ../configs/pythia.json
make -j4 2>&1 | cut -c1-120 | tail -1
ls bin
if pgrep -f "bin/1C.fullBW" > /dev/null; then echo "simulations still running - not launching"; exit 1; fi
cd ~/prefetch_project/results
if [ -d attr ]; then mv attr attr_v2; mv attr_summary.csv attr_summary_v2.csv; fi
cd ~/prefetch_project
nohup scripts/run_attr.sh > results/attr3.log 2>&1 &
sleep 5; echo "attribution v3 launched"
