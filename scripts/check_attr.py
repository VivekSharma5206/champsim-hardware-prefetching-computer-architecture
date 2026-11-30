import json, os, csv, glob
R = os.path.expanduser("~/prefetch_project/results"); CF = ["ipstride", "spp", "ampm", "pythia", "berti"]
ipc = lambda r: r["cores"][0]["instructions"] / r["cores"][0]["cycles"]
rows, bad, done = [], 0, 0
for d in sorted(glob.glob(R + "/attr/*/")):
    w = os.path.basename(d.rstrip("/"))
    for c in CF:
        if not os.path.exists(f"{d}{c}.json") or not os.path.exists(f"{d}{c}.attr.txt"):
            continue
        done += 1
        a = json.load(open(f"{d}{c}.json"))[0]["roi"]; o = json.load(open(f"{R}/{w}/{c}.json"))[0]["roi"]
        ok = (ipc(a) == ipc(o))
        for line in open(f"{d}{c}.attr.txt"):
            p = line.split(); lvl = p[0]; dct = {k: int(v) for k, v in (x.split("=") for x in p[1:])}
            j = o[lvl]; exp = j["LOAD"]["miss"][0] + j["RFO"]["miss"][0]
            ok = ok and dct["total"] == exp and sum(v for k, v in dct.items() if k != "total") == exp
            rows.append({"workload": w, "config": c, "cache": lvl, **dct})
        if not ok:
            bad += 1; print("MISMATCH", w, c)
print(f"attribution runs done {done}/50, mismatches {bad}")
if rows:
    with open(R + "/attr_summary.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
    print("wrote", R + "/attr_summary.csv")
