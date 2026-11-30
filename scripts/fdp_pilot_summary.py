import json, os, glob, math
R = os.path.expanduser("~/prefetch_project/results/fdp_pilot"); V = ["ip", "fix1", "fix2", "fix3", "fix4", "fix5", "dyn", "dynacc"]
ipc = lambda r: r["cores"][0]["instructions"] / r["cores"][0]["cycles"]
tr = lambda r: sum(r["DRAM"][0][k] for k in ("RQ ROW_BUFFER_HIT", "RQ ROW_BUFFER_MISS", "WQ ROW_BUFFER_HIT", "WQ ROW_BUFFER_MISS"))
L = lambda p: json.load(open(p))[0]["roi"]
ws = [os.path.basename(d.rstrip("/")) for d in sorted(glob.glob(R + "/*/")) if all(os.path.exists(f"{d}{v}.json") for v in ["nopref"] + V)]
print(f"complete workloads: {len(ws)}/10")
print(f"{'workload':26s}" + "".join(f"{v:>8s}" for v in V) + "  best_static  fix3==ip")
cols = {v: [] for v in V}; best = []
for w in ws:
    b = ipc(L(f"{R}/{w}/nopref.json")); sp = {v: ipc(L(f"{R}/{w}/{v}.json")) / b for v in V}
    for v in V: cols[v].append(sp[v])
    bs = max(["fix1", "fix2", "fix3", "fix4", "fix5"], key=lambda v: sp[v]); best.append(max(sp[bs], sp["ip"]))
    print(f"{w[:26]:26s}" + "".join(f"{sp[v]:8.3f}" for v in V) + f"  {bs:>10s}  {ipc(L(f'{R}/{w}/fix3.json')) == ipc(L(f'{R}/{w}/ip.json'))}")
if ws:
    g = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs))
    print(f"{'GEOMEAN':26s}" + "".join(f"{g(cols[v]):8.3f}" for v in V) + f"  oracle(best of static/ip) {g(best):.3f}")
    print("dyn level histograms / counters:")
    for w in ws:
        for v in ("dyn", "dynacc"):
            print(f"  {w[:24]:24s} {v:7s}", open(f"{R}/{w}/{v}.hist").read().replace("\n", " ").strip() if os.path.exists(f"{R}/{w}/{v}.hist") else "")
