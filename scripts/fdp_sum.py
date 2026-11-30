# usage: fdp_sum.py pilot ip dynY dynZ ...   |   fdp_sum.py full ipstride spp ampm pythia berti fix24 dynY
import json, os, sys, glob, math
R = os.path.expanduser("~/prefetch_project/results"); mode = sys.argv[1]; V = sys.argv[2:]
pats = [R + "/fdp_pilot/{w}/{v}.json"] if mode == "pilot" else [R + "/fdp_full/{w}/{v}.json", R + "/{w}/{v}.json"]
find = lambda w, v: next((p.format(w=w, v=v) for p in pats if os.path.exists(p.format(w=w, v=v))), None)
root = R + "/fdp_pilot" if mode == "pilot" else R
ws = [os.path.basename(os.path.dirname(p)) for p in sorted(glob.glob(root + "/*/nopref.json"))]
ws = [w for w in ws if all(find(w, v) for v in ["nopref"] + V)]
L = lambda p: json.load(open(p))[0]["roi"]
ipc = lambda r: r["cores"][0]["instructions"] / r["cores"][0]["cycles"]
tr = lambda r: sum(r["DRAM"][0][k] for k in ("RQ ROW_BUFFER_HIT", "RQ ROW_BUFFER_MISS", "WQ ROW_BUFFER_HIT", "WQ ROW_BUFFER_MISS"))
g = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs))
print(f"complete workloads: {len(ws)}/10")
for title, fn in (("IPC speedup vs nopref", lambda r, b: ipc(r) / ipc(b)), ("DRAM traffic vs nopref (x)", lambda r, b: tr(r) / tr(b))):
    print("\n" + title); print(f"{'workload':24s}" + "".join(f"{v:>9s}" for v in V)); cols = {v: [] for v in V}
    for w in ws:
        b = L(find(w, "nopref")); row = {v: fn(L(find(w, v)), b) for v in V}
        for v in V: cols[v].append(row[v])
        print(f"{w[:24]:24s}" + "".join(f"{row[v]:9.3f}" for v in V))
    if ws: print(f"{'GEOMEAN':24s}" + "".join(f"{g(cols[v]):9.3f}" for v in V))
print("\nlevel histograms:")
for w in ws:
    for v in V:
        h = find(w, v)[:-5] + ".hist"
        if v.startswith("dyn") and os.path.exists(h): print(f"  {w[:22]:22s} {v:6s}", open(h).read().replace("\n", " ").strip())
