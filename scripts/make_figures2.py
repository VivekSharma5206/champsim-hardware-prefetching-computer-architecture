import csv, json, os, re, sys, math, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

BASE = os.path.expanduser("~/prefetch_project") if len(sys.argv) < 2 else sys.argv[1]
DUMP_L2, DUMP_L1D = ("/mnt/d/champsim_dumps", "/mnt/d/champsim_dumps_l1d") if len(sys.argv) < 4 else (sys.argv[2], sys.argv[3])
RES, OUT = BASE + "/results", BASE + "/figures"
os.makedirs(OUT, exist_ok=True)

def lab(w):
    if w.startswith("ligra_"):
        m = re.search(r"drop_\d+M", w)
        return w.split(".")[0] + (f" ({m.group(0)})" if m else "")
    return w
def short(w): return w.split(".com-lj")[0] if ".com-lj" in w else w
f = lambda x: float(x) if x not in ("", None) else float("nan")
gm = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs))

rows = list(csv.DictReader(open(RES + "/summary.csv")))
ws = list(dict.fromkeys(r["workload"] for r in rows))
S = {(r["workload"], r["config"]): r for r in rows}
PF5 = [("ipstride", "ip_stride"), ("spp", "spp_dev"), ("ampm", "va_ampm_lite"), ("pythia", "pythia"), ("berti", "berti (L1D)")]

def jload(p):
    r = json.load(open(p))[0]["roi"]; d = r["DRAM"][0]
    return r["cores"][0]["instructions"] / r["cores"][0]["cycles"], sum(d[k] for k in ("RQ ROW_BUFFER_HIT", "RQ ROW_BUFFER_MISS", "WQ ROW_BUFFER_HIT", "WQ ROW_BUFFER_MISS"))
SP, TR = {}, {}
for w in ws:
    b_ipc, b_tr = f(S[(w, "nopref")]["ipc"]), f(S[(w, "nopref")]["traffic"])
    for c, _ in PF5:
        SP[(w, c)], TR[(w, c)] = f(S[(w, c)]["speedup"]), f(S[(w, c)]["traffic_x"])
    for v in ("fix24", "fix32", "dynY", "dynZ"):
        p = f"{RES}/fdp_full/{w}/{v}.json"
        if os.path.exists(p):
            i, t = jload(p); SP[(w, v)], TR[(w, v)] = i / b_ipc, t / b_tr

def heat(ax, M, rowl, coll, vmin, vmax, fmt="%.2f", best_row=False):
    im = ax.imshow(M, vmin=vmin, vmax=vmax, cmap="viridis", aspect="auto")
    ax.set_xticks(range(len(coll))); ax.set_xticklabels(coll, rotation=30, ha="right", fontsize=8)
    ax.set_yticks(range(len(rowl))); ax.set_yticklabels(rowl, fontsize=8)
    mid = (vmin + vmax) / 2
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if not np.isnan(M[i, j]):
                ax.text(j, i, fmt % M[i, j], ha="center", va="center", fontsize=7, color="white" if M[i, j] < mid else "black")
        if best_row and not np.all(np.isnan(M[i])):
            j = int(np.nanargmax(M[i])); ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor="red", lw=2))
    return im

# ---- Fig 6: IPC speedup heatmap incl. FDP variants (red box = best per row)
cols = PF5 + [("dynY", "FDP-ip_stride dynY"), ("dynZ", "FDP-ip_stride dynZ")]
M = np.array([[SP.get((w, c), np.nan) for c, _ in cols] for w in ws] +
             [[gm([SP[(w, c)] for w in ws]) if all((w, c) in SP for w in ws) else np.nan for c, _ in cols]])
fig, ax = plt.subplots(figsize=(11, 7))
im = heat(ax, M, [lab(w) for w in ws] + ["GEOMEAN"], [n for _, n in cols], 0.9, float(np.nanmax(M)), best_row=True)
ax.set_title("Fig. 6: IPC speedup over no prefetcher (red box = best per row)"); fig.colorbar(im, ax=ax, fraction=0.03)
fig.tight_layout(); fig.savefig(OUT + "/fig6_speedup_heatmap.png", dpi=150); plt.close(fig)

# ---- Fig 6b: coverage and timely accuracy
fig, axes = plt.subplots(1, 2, figsize=(15, 6))
for ax, key, title in ((axes[0], "coverage", "L2 demand-miss coverage"), (axes[1], "acc_timely", "timely accuracy (berti: L1D counters)")):
    M = np.array([[min(f(S[(w, c)][key]), 1.0) for c, _ in PF5] for w in ws])
    im = heat(ax, M, [lab(w) for w in ws], [n for _, n in PF5], 0, 1)
    ax.set_title("Fig. 6b: " + title)
fig.tight_layout(); fig.savefig(OUT + "/fig6b_coverage_accuracy.png", dpi=150); plt.close(fig)

# ---- Fig 7: stream predictability, L2 vs L1D
def load_dump(path):
    return {r["workload"]: r for r in csv.DictReader(open(path))} if os.path.exists(path) else {}
D2 = load_dump(RES + "/dump_summary.csv")
D1 = load_dump(RES + "/l1d_skip/dump_summary.csv") or load_dump(RES + "/l1d/dump_summary.csv")
K = [("A_trig", "A: ip_stride\ntrigger"), ("B_stride", "B: repeat\nlast delta"), ("B_h2", "B: history\nof 2 deltas"), ("C_jaccard", "C: footprint\nsimilarity")]
panels = [(D2, "L2 demand-load stream (physical addresses)")] + ([(D1, "L1D demand-load stream (virtual addresses,\nsame-line repeats removed)")] if D1 else [])
fig, axes = plt.subplots(1, len(panels), figsize=(7.5 * len(panels), 6.5), squeeze=False)
for ax, (D, title) in zip(axes[0], panels):
    M = np.array([[f(D[short(w)][k]) if short(w) in D else np.nan for k, _ in K] for w in ws])
    im = heat(ax, M, [lab(w) for w in ws], [n for _, n in K], 0, 1); ax.set_title("Fig. 7: " + title, fontsize=10)
fig.tight_layout(); fig.savefig(OUT + "/fig7_stream_predictability.png", dpi=150); plt.close(fig)

# ---- Fig 8: miss attribution (stacked, % of remaining demand misses; berti at L1D, others at L2C)
AP = RES + "/attr_summary.csv"
if not os.path.exists(AP):
    AP = RES + "/attr_summary_v2.csv"
A = list(csv.DictReader(open(AP)))
print("attribution file:", AP)
CATS = [c for c in ("cold", "late", "evicted_unused", "dropped", "lower_level_only", "issued_not_effective", "redundant_then_missed", "filled_then_gone",
                    "used_then_missed", "not_predicted", "merged_demand") if c in A[0]]
cm = plt.get_cmap("tab20")
fig, axes = plt.subplots(2, 5, figsize=(22, 9))
for ax, w in zip(axes.flat, ws):
    for i, (c, n) in enumerate(PF5):
        lvl = "cpu0_L1D" if c == "berti" else "cpu0_L2C"
        r = next((x for x in A if x["workload"] == w and x["config"] == c and x["cache"] == lvl), None)
        if not r: continue
        t = max(int(r["total"]), 1); bottom = 0
        for k, cat in enumerate(CATS):
            v = 100 * int(r[cat]) / t
            ax.bar(i, v, bottom=bottom, color=cm(k), width=0.75, label=cat if (w == ws[0] and i == 0) else None); bottom += v
    ax.set_xticks(range(len(PF5))); ax.set_xticklabels([n for _, n in PF5], rotation=40, ha="right", fontsize=7)
    ax.set_title(lab(w), fontsize=8); ax.set_ylim(0, 100)
fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="lower center", ncol=6, fontsize=8)
fig.suptitle("Fig. 8: why demand misses remain under each prefetcher (% of remaining misses)")
fig.tight_layout(rect=(0, 0.06, 1, 0.97)); fig.savefig(OUT + "/fig8_miss_attribution.png", dpi=130); plt.close(fig)

# ---- Fig 9: FDP-ip_stride summary
NM = [("ipstride", "ip_stride"), ("fix24", "static\ndeg 24"), ("fix32", "static\ndeg 32"), ("dynY", "FDP\ndynY"), ("dynZ", "FDP\ndynZ"), ("spp", "spp_dev"), ("ampm", "va_ampm"), ("pythia", "pythia"), ("berti", "berti\n(L1D)")]
fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
for ax, D, title, base in ((axes[0], SP, "geomean IPC speedup", 1.0), (axes[1], TR, "geomean DRAM traffic (x nopref)", 1.0)):
    vals = [gm([D[(w, c)] for w in ws]) if all((w, c) in D for w in ws) else float("nan") for c, _ in NM]
    bars = ax.bar(range(len(NM)), vals, color=["#1f77b4", "#aec7e8", "#aec7e8", "#2ca02c", "#98df8a"] + ["#7f7f7f"] * 4)
    for b, v in zip(bars, vals): ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(range(len(NM))); ax.set_xticklabels([n for _, n in NM], fontsize=8); ax.set_title(title); ax.axhline(base, color="k", lw=0.8, ls="--")
    ax.set_ylim(0.9 if "speedup" in title else 0.95, max(v for v in vals if v == v) * 1.08)
fig.suptitle("Fig. 9: FDP-controlled ip_stride vs ip_stride, static depth, and the other prefetchers")
fig.tight_layout(); fig.savefig(OUT + "/fig9_fdp_summary.png", dpi=150); plt.close(fig)

# ---- Fig 12: coverage vs IPC speedup (one point per workload and prefetcher)
fig, ax = plt.subplots(figsize=(9, 6))
for (c, n), col in zip(PF5, ["#1f77b4", "#2ca02c", "#d62728", "#9467bd", "#ff7f0e"]):
    ax.scatter([100 * f(S[(w, c)]["coverage"]) for w in ws], [SP[(w, c)] for w in ws], label=n, color=col, s=40)
ax.axhline(1.0, color="k", lw=0.8, ls="--"); ax.set_xlabel("L2 demand-miss coverage (%)"); ax.set_ylabel("IPC speedup"); ax.legend(); ax.grid(alpha=0.3)
ax.set_title("Fig. 12: coverage vs IPC speedup (one point per workload and prefetcher)")
fig.tight_layout(); fig.savefig(OUT + "/fig12_coverage_vs_speedup.png", dpi=150); plt.close(fig)

# ---- Fig 10/11: per-PC delta histograms for the top PCs of each workload
def pc_delta_fig(dump_dir, fname, title, skip_same):
    fig, axes = plt.subplots(len(ws), 3, figsize=(13, 2.3 * len(ws)))
    xs = list(range(-8, 9)) + ["other", "x-page"]
    for ri, w in enumerate(ws):
        path = f"{dump_dir}/{w}.l2dump.txt"
        for ax in axes[ri]: ax.set_visible(False)
        if not os.path.exists(path): continue
        last, dl, acc, xp = {}, collections.defaultdict(collections.Counter), collections.Counter(), collections.Counter()
        with open(path) as fh:
            for row in fh:
                if row[0] == "#": continue
                p = row.split(); pc, ln = int(p[1], 16), int(p[2], 16)
                prev = last.get(pc)
                if prev is not None:
                    if skip_same and prev == ln: continue
                    if prev >> 6 == ln >> 6: dl[pc][ln - prev] += 1
                    else: xp[pc] += 1
                last[pc] = ln; acc[pc] += 1
        tot = sum(acc.values()) or 1
        for ci, (pc, n) in enumerate(acc.most_common(3)):
            ax = axes[ri][ci]; ax.set_visible(True)
            inpage = dl[pc]; vals = [inpage.get(d, 0) for d in range(-8, 9)]
            other = sum(inpage.values()) - sum(vals); den = max(sum(inpage.values()) + xp[pc], 1)
            ys = [100 * v / den for v in vals + [other, xp[pc]]]
            ax.bar(range(len(xs)), ys, color=["#1f77b4"] * 17 + ["#999999", "#d62728"])
            ax.set_xticks(range(len(xs))); ax.set_xticklabels([str(x) for x in xs], fontsize=5, rotation=90)
            ax.set_title(f"{lab(w)[:34]}  PC 0x{pc:x}  ({100 * n / tot:.0f}% of accesses)", fontsize=6); ax.tick_params(axis="y", labelsize=6)
    fig.suptitle(title, y=0.995); fig.tight_layout(rect=(0, 0, 1, 0.99)); fig.savefig(OUT + "/" + fname, dpi=110); plt.close(fig)
    print("wrote", fname, flush=True)
pc_delta_fig(DUMP_L2, "fig10_pc_delta_L2.png", "Fig. 10: per-PC line-delta distribution (L2 demand loads, in-page deltas in cache lines; red = crosses a page)", False)
pc_delta_fig(DUMP_L1D, "fig11_pc_delta_L1D.png", "Fig. 11: per-PC line-delta distribution (L1D demand loads, virtual addresses, same-line repeats removed)", True)
print("done; figures in", OUT)
