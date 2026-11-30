import json, sys, os

CFGS = ["nopref", "ipstride", "spp", "ampm"]

def stats(path):
    roi = json.load(open(path))[0]["roi"]
    core, l2, dram = roi["cores"][0], roi["cpu0_L2C"], roi["DRAM"][0]
    return {
        "ipc": core["instructions"] / core["cycles"],
        "instr": core["instructions"],
        "misses": l2["LOAD"]["miss"][0] + l2["RFO"]["miss"][0],
        "traffic": sum(dram[k] for k in ("RQ ROW_BUFFER_HIT", "RQ ROW_BUFFER_MISS",
                                         "WQ ROW_BUFFER_HIT", "WQ ROW_BUFFER_MISS")),
        "fills": l2.get("prefetch fill", 0),
        "useful": l2["useful prefetch"],
        "late": l2["LOAD"]["mshr_merge"][0] + l2["RFO"]["mshr_merge"][0],
    }

def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"

d = sys.argv[1]
s = {c: stats(os.path.join(d, c + ".json")) for c in CFGS}
b = s["nopref"]
print(f"{'config':9s}{'IPC':>7s}{'speedup':>9s}{'MPKI':>8s}{'cov':>8s}{'traffic':>10s}{'x':>6s}{'acc_raw':>9s}{'acc_timely':>12s}")
for c in CFGS:
    x = s[c]
    mpki = x["misses"] / (x["instr"] / 1000)
    cov = (b["misses"] - x["misses"]) / b["misses"]
    raw = x["useful"] / x["fills"] if x["fills"] else None
    timely = (x["useful"] - x["late"]) / x["fills"] if x["fills"] else None
    if c == "nopref":
        cov, raw, timely = None, None, None
    print(f"{c:9s}{x['ipc']:7.4f}{x['ipc'] / b['ipc']:9.4f}{mpki:8.2f}{pct(cov):>8s}"
          f"{x['traffic']:10d}{x['traffic'] / b['traffic']:6.2f}{pct(raw):>9s}{pct(timely):>12s}")
