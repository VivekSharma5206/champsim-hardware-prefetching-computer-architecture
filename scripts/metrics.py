import json, sys

def summarize(path):
    with open(path) as f:
        roi = json.load(f)[0]["roi"]          # measured phase only
    core, l2, dram = roi["cores"][0], roi["cpu0_L2C"], roi["DRAM"][0]
    instr, cycles = core["instructions"], core["cycles"]
    demand_misses = l2["LOAD"]["miss"][0] + l2["RFO"]["miss"][0]
    return {
        "ipc": instr / cycles,
        "l2_demand_mpki": demand_misses / (instr / 1000),
        "dram_reads": dram["RQ ROW_BUFFER_HIT"] + dram["RQ ROW_BUFFER_MISS"],
        "dram_writes": dram["WQ ROW_BUFFER_HIT"] + dram["WQ ROW_BUFFER_MISS"],
        "pf_requested": l2["prefetch requested"],
        "pf_issued": l2["prefetch issued"],
        "pf_useful": l2["useful prefetch"],
        "pf_useless": l2["useless prefetch"],
    }

if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p)
        for k, v in summarize(p).items():
            print(f"  {k}: {v}")
