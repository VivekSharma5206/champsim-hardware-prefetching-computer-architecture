#!/bin/bash
cd $HOME/prefetch_project
while pgrep -f "scripts/fdp_run5.sh" > /dev/null; do sleep 120; done
scripts/fdp_run5.sh        # no-op if finished, resumes if it was stopped
scripts/run_dump_l1d.sh
python3 scripts/analyze_all.py /mnt/d/champsim_dumps_l1d $HOME/prefetch_project/results/l1d > results/l1d_analysis.txt 2>&1
scripts/run_attr.sh
