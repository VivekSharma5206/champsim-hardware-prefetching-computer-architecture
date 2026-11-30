#!/bin/bash
cd $HOME/prefetch_project
while pgrep -f "scripts/fdp_run3.sh" > /dev/null; do sleep 120; done
scripts/fdp_run3.sh      # no-op if finished, resumes if it was stopped
scripts/fdp_run4.sh
scripts/run_attr.sh
