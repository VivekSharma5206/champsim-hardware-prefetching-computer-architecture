import json, os, sys, csv, math

RES = os.path.expanduser("~/prefetch_project/results") if len(sys.argv) < 2 else sys.argv[1]
CFGS = ["nopref", "ipstride", "spp", "ampm", "pythia", "berti"]
PF = CFGS[1:]
PF_LEVEL = {"berti": "cpu0_L1D"}          # cache whose prefetch counters belong to that prefetcher (default: cpu0_L2C)

def stats(path, cfg):
    roi = json.load(open(path))[0]["roi"]
    core, l2, l1, llc, dram = roi["cores"][0], roi["cpu0_L2C"], roi["cpu0_L1D"], roi["LLC"], roi["DRAM"][0]
    k = core["instructions"] / 1000
    pf = roi[PF_LEVEL.get(cfg, "cpu0_L2C")]
    useful, fills, useless = pf["useful prefetch"], pf.get("prefetch fill", 0), pf["useless prefetch"]
    if cfg == "berti":
        late = max(useful - (fills - useless), 0)     # lower bound: L1D LOAD mshr_merge also counts demand-demand merges
    else:
        late = pf["LOAD"]["mshr_merge"][0] + pf["RFO"]["mshr_merge"][0]
    return {
        "instr": core["instructions"],
        "ipc": core["instructions"] / core["cycles"],
        "misses": l2["LOAD"]["miss"][0] + l2["RFO"]["miss"][0],
        "l1d_misses": l1["LOAD"]["miss"][0],
        "l2_mpki": (l2["LOAD"]["miss"][0] + l2["RFO"]["miss"][0]) / k,
        "llc_mpki": (llc["LOAD"]["miss"][0] + llc["RFO"]["miss"][0]) / k,
        "traffic": sum(dram[x] for x in ("RQ ROW_BUFFER_HIT", "RQ ROW_BUFFER_MISS", "WQ ROW_BUFFER_HIT", "WQ ROW_BUFFER_MISS")),
        "pf_issued": pf["prefetch issued"], "pf_fill": fills, "pf_useful": useful, "pf_useless": useless, "late": late,
        "acc_raw": useful / fills if fills else None,
        "acc_timely": (useful - late) / fills if fills else None,
        "late_frac": late / useful if useful else None,
    }

rows, skipped = [], []
for w in sorted(os.listdir(RES)):
    d = os.path.join(RES, w)
    if not os.path.isdir(d):
        continue
    if not all(os.path.exists(os.path.join(d, c + ".json")) for c in CFGS):
        skipped.append(w)
        continue
    s = {c: stats(os.path.join(d, c + ".json"), c) for c in CFGS}
    b = s["nopref"]
    for c in CFGS:
        x = s[c]
        x["workload"], x["config"] = w, c
        x["speedup"] = x["ipc"] / b["ipc"]
        x["coverage"] = None if c == "nopref" else (b["misses"] - x["misses"]) / b["misses"]
        x["cov_l1d"] = None if c == "nopref" else (b["l1d_misses"] - x["l1d_misses"]) / b["l1d_misses"]
        x["traffic_x"] = x["traffic"] / b["traffic"]
        rows.append(x)

def short(w):
    return w.split(".com-lj")[0] if "com-lj" in w else w

ws = list(dict.fromkeys(r["workload"] for r in rows))
get = {(r["workload"], r["config"]): r for r in rows}

def table(title, key, fmt, mean=None):
    print(f"\n{title}")
    print(f"{'workload':26s}" + "".join(f"{c:>10s}" for c in PF))
    for w in ws:
        print(f"{short(w):26s}" + "".join(f"{(fmt % get[(w, c)][key]) if get[(w, c)][key] is not None else 'n/a':>10s}" for c in PF))
    if mean == "geo":
        print(f"{'GEOMEAN':26s}" + "".join(f"{math.exp(sum(math.log(get[(w, c)][key]) for w in ws) / len(ws)):10.3f}" for c in PF))

print(f"workloads included ({len(ws)}): complete {len(CFGS)}/{len(CFGS)} only; skipped (incomplete): {skipped or 'none'}")
ins = [r["instr"] for r in rows]
print(f"measured instructions per run: min {min(ins)} max {max(ins)}")
print("\nBaseline (nopref)")
print(f"{'workload':26s}{'IPC':>8s}{'L2 MPKI':>10s}{'LLC MPKI':>10s}{'DRAM req':>12s}")
for w in ws:
    b = get[(w, "nopref")]
    print(f"{short(w):26s}{b['ipc']:8.3f}{b['l2_mpki']:10.2f}{b['llc_mpki']:10.2f}{b['traffic']:12d}")
table("IPC speedup vs nopref", "speedup", "%.3f", mean="geo")
wins = {c: 0 for c in PF}
for w in ws:
    wins[max(PF, key=lambda c: get[(w, c)]["speedup"])] += 1
print("best-IPC wins: " + ", ".join(f"{c} {n}" for c, n in wins.items()))
table("L2 demand-miss coverage (fraction)", "coverage", "%.3f")
table("L1D demand-load-miss coverage (fraction)", "cov_l1d", "%.3f")
table("DRAM traffic vs nopref (x)", "traffic_x", "%.2f", mean="geo")
table("Timely accuracy = (useful - late) / fills (berti: L1D counters, late is a lower bound)", "acc_timely", "%.3f")
table("Late fraction = late / useful (berti: lower bound)", "late_frac", "%.3f")

out = os.path.join(RES, "summary.csv")
cols = ["workload", "config", "ipc", "speedup", "l2_mpki", "llc_mpki", "coverage", "cov_l1d", "acc_raw", "acc_timely", "late_frac",
        "traffic", "traffic_x", "pf_issued", "pf_fill", "pf_useful", "pf_useless", "late", "instr"]
with open(out, "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    wr.writeheader()
    wr.writerows(rows)
print(f"\nwrote {out}")
