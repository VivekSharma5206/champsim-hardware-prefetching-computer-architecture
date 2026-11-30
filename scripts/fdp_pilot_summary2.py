import json, os, glob, math
R = os.path.expanduser("~/prefetch_project/results/fdp_pilot")
V = ["ip", "fix5", "dyn", "fix12", "fix16", "fix24", "dynU", "dynL", "dynX", "dynY"]
ipc = lambda r: r["cores"][0]["instructions"] / r["cores"][0]["cycles"]
tr = lambda r: sum(r["DRAM"][0][k] for k in ("RQ ROW_BUFFER_HIT", "RQ ROW_BUFFER_MISS", "WQ ROW_BUFFER_HIT", "WQ ROW_BUFFER_MISS"))
L = lambda w, v: json.load(open(f"{R}/{w}/{v}.json"))[0]["roi"]
g = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs))
ws = [os.path.basename(d.rstrip("/")) for d in sorted(glob.glob(R + "/*/")) if all(os.path.exists(f"{d}{v}.json") for v in ["nopref"] + V)]
print(f"complete workloads: {len(ws)}/10")
def table(title, fn, mean=True):
    print("\n" + title); print(f"{'workload':24s}" + "".join(f"{v:>8s}" for v in V)); cols = {v: [] for v in V}
    for w in ws:
        b = L(w, "nopref"); row = {v: fn(L(w, v), b) for v in V}
        for v in V: cols[v].append(row[v])
        print(f"{w[:24]:24s}" + "".join(f"{row[v]:8.3f}" for v in V))
    if ws and mean: print(f"{'GEOMEAN':24s}" + "".join(f"{g(cols[v]):8.3f}" for v in V))
table("IPC speedup vs nopref", lambda r, b: ipc(r) / ipc(b))
table("DRAM traffic vs nopref (x)", lambda r, b: tr(r) / tr(b))
table("accuracy = useful / (fills + late)", lambda r, b: r["cpu0_L2C"]["useful prefetch"] / max(r["cpu0_L2C"].get("prefetch fill", 0) + r["cpu0_L2C"].get("prefetch late", 0), 1), mean=False)
table("late fraction = late / useful", lambda r, b: r["cpu0_L2C"].get("prefetch late", 0) / max(r["cpu0_L2C"]["useful prefetch"], 1), mean=False)
print("\nlevel histograms (dynU dynL dynX dynY):")
for w in ws:
    for v in ("dynU", "dynL", "dynX", "dynY"):
        p = f"{R}/{w}/{v}.hist"; print(f"  {w[:22]:22s} {v:5s}", open(p).read().replace("\n", " ").strip() if os.path.exists(p) else "")
