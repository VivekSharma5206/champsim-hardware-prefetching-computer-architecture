import csv, os
R = os.path.expanduser("~/prefetch_project/results")
rows = list(csv.DictReader(open(R + "/attr_summary.csv")))
K = ["cold", "late", "evicted_unused", "dropped", "lower_level_only", "issued_not_effective", "redundant_then_missed", "used_then_missed", "not_predicted", "merged_demand"]
print("% of remaining demand misses (berti = L1D, others = L2C)")
print(f"{'workload':16s}{'cfg':9s}{'':4s}{'total':>10s}   cold  late  evic  drop  lowr issNF redun usedM npred  merged")
for w in sorted({r["workload"] for r in rows}):
    for c in ("ipstride", "spp", "ampm", "pythia", "berti"):
        lvl = "cpu0_L1D" if c == "berti" else "cpu0_L2C"
        r = next((x for x in rows if x["workload"] == w and x["config"] == c and x["cache"] == lvl), None)
        if r:
            t = int(r["total"]); print(f"{w[:15]:16s}{c:9s}{lvl[-3:]:4s}{t:10d}  " + "".join(f"{100 * int(r.get(k) or 0) / max(t, 1):6.1f}" for k in K))
