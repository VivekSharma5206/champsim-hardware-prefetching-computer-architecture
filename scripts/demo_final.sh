#!/usr/bin/env bash
# Install in ~/prefetch_project/scripts. Usage: demo_final.sh [trace path]
set -euo pipefail
root="$HOME/prefetch_project"
trace=${1:-/mnt/d/champsim_traces/llama2.c-stories110M.1.champsimtrace.gz}
warmup=${WARMUP:-5000000}
measured=${SIM:-10000000}
baseline="$root/ChampSim/bin/1C.fullBW.nopref"
stride="$root/ChampSim/bin/1C.fullBW.ipstride"
fdp="$root/ChampSim_fdp/bin/1C.fullBW.fdp"

[[ -r "$trace" ]] || { echo "Cannot read trace: $trace" >&2; exit 1; }
for binary in "$baseline" "$stride" "$fdp"; do
    [[ -x "$binary" ]] || { echo "Missing executable: $binary" >&2; exit 1; }
done
[[ "$warmup" =~ ^[0-9]+$ && "$measured" =~ ^[1-9][0-9]*$ ]] || {
    echo "Use integer instruction counts for WARMUP and SIM (SIM must be positive)." >&2
    exit 1
}
# Give the variants the same defaults even when launched from an old tuning shell.
for variable in "${!FDP_@}"; do unset "$variable"; done

mkdir -p "$root/demo_out/final"
out=$(mktemp -d "$root/demo_out/final/run.XXXXXXXX")
echo "LIVE: $(basename "$trace") | $warmup warmup + $measured measured instructions"
echo "Logs and JSON: $out"

run_variant() {
    local label=$1
    shift
    "$@" -w "$warmup" -i "$measured" --hide-heartbeat --json "$out/$label.json" "$trace" >"$out/$label.log" 2>&1
}
labels=(nopref ipstride fix32 dynY)
pids=()
run_variant nopref "$baseline" & pids+=("$!")
run_variant ipstride "$stride" & pids+=("$!")
run_variant fix32 env FDP_LEVELS=1:28,1:30,1:32,1:36,1:40 FDP_LEVEL=3 "$fdp" & pids+=("$!")
run_variant dynY env FDP_LEVELS=1:3,1:5,1:8,1:16,1:32 FDP_BASE=1 FDP_ACCUP=1 FDP_OUT="$out/dynY.hist" "$fdp" & pids+=("$!")
failed=0
for i in "${!pids[@]}"; do
    if ! wait "${pids[i]}"; then
        echo "Failed: ${labels[i]}. See $out/${labels[i]}.log" >&2
        failed=1
    fi
done
(( failed == 0 )) || exit 1

python3 - "$out" <<'PY'
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])
print(f"{'Live config':<13}{'IPC':>9}{'Speedup':>11}{'DRAM requests':>16}{'Traffic':>11}")
for config in ("nopref", "ipstride", "fix32", "dynY"):
    with (folder / f"{config}.json").open() as source:
        roi = json.load(source)[0]["roi"]
    core = roi["cores"][0]
    ipc = core["instructions"] / core["cycles"]
    traffic = sum(channel[f"{queue} ROW_BUFFER_{event}"] for channel in roi["DRAM"]
                  for queue in ("RQ", "WQ") for event in ("HIT", "MISS"))
    if config == "nopref":
        base_ipc, base_traffic = ipc, traffic
    ratio = f"{traffic/base_traffic:.3f}x" if base_traffic else "n/a"
    print(f"{config:<13}{ipc:9.4f}{ipc/base_ipc:10.3f}x{traffic:16,d}{ratio:>11}")
PY
if [[ -s "$out/dynY.hist" ]]; then
    echo "LIVE: dynY controller histogram"
    cat "$out/dynY.hist"
fi

echo
echo "SAVED: ten-workload final comparison (50M warmup + 100M measured)"
cd "$root"
python3 scripts/fdp_sum.py full ipstride spp ampm pythia berti fix24 fix32 dynY dynZ
echo
echo "SAVED: why original stride still missed on Llama2"
python3 - <<'PY'
import csv
import sys
with open("results/attr_summary.csv", newline="") as source:
    for row in csv.DictReader(source):
        if row["workload"].lower().startswith("llama2") and row["config"] == "ipstride" and row["cache"] == "cpu0_L2C":
            total, late = int(row["total"]), int(row["late"])
            print(f"{late:,} of {total:,} remaining L2 demand misses were late ({late/total:.1%}).")
            break
    else:
        sys.exit("Llama2 ipstride row missing from results/attr_summary.csv")
PY
echo
echo "SAVED: dynZ controller histogram on mcf"
cat results/fdp_full/605.mcf_s-1554B/dynZ.hist
