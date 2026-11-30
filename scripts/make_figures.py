import csv, math, os, sys
import matplotlib
matplotlib.use("Agg")                      # no display needed (WSL)
import matplotlib.pyplot as plt

BASE = os.path.expanduser("~/prefetch_project") if len(sys.argv) < 2 else sys.argv[1]
RES, OUT = os.path.join(BASE, "results"), os.path.join(BASE, "figures")
os.makedirs(OUT, exist_ok=True)
CFG = ["ipstride", "spp", "ampm"]
LABEL = {"ipstride": "ip_stride (PC-local stride)", "spp": "spp_dev (delta history)", "ampm": "va_ampm_lite (access map)"}
COLOR = {"ipstride": "#1f77b4", "spp": "#2ca02c", "ampm": "#d62728"}

def short(w):
    if w.startswith("ligra_"):
        return w[6:].split(".com-lj")[0]
    if w.startswith("llama2"):
        return "llama2-110M"
    return w.split("_s-")[0]

def num(x):
    return float(x) if x not in ("", None) else None

rows = list(csv.DictReader(open(os.path.join(RES, "summary.csv"))))
get = {(r["workload"], r["config"]): r for r in rows}
ws = list(dict.fromkeys(r["workload"] for r in rows))
names = [short(w) for w in ws]

def grouped(ax, key, ylabel, title, geomean=False, hline=None, ylim=None):
    n = len(ws) + (1 if geomean else 0)
    width = 0.27
    for k, c in enumerate(CFG):
        vals = [num(get[(w, c)][key]) for w in ws]
        if geomean:
            vals.append(math.exp(sum(math.log(v) for v in vals) / len(vals)))
        ax.bar([i + (k - 1) * width for i in range(n)], vals, width, label=LABEL[c], color=COLOR[c])
    ax.set_xticks(range(n))
    ax.set_xticklabels(names + (["GEOMEAN"] if geomean else []), rotation=35, ha="right")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if hline is not None:
        ax.axhline(hline, color="k", lw=0.8, ls="--")
    if ylim:
        ax.set_ylim(*ylim)
    ax.grid(axis="y", alpha=0.3)

# Fig 1: IPC speedup
fig, ax = plt.subplots(figsize=(12, 4.8))
grouped(ax, "speedup", "IPC speedup over no prefetcher", "Fig. 1: IPC speedup per workload (L2 prefetcher only; baseline = no prefetcher)", geomean=True, hline=1.0)
ax.legend()
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig1_speedup.png"), dpi=200); plt.close(fig)

# Fig 2: coverage vs speedup (does coverage predict performance?)
fig, ax = plt.subplots(figsize=(9, 5.8))
for c in CFG:
    xs = [100 * num(get[(w, c)]["coverage"]) for w in ws]
    ys = [num(get[(w, c)]["speedup"]) for w in ws]
    ax.scatter(xs, ys, label=LABEL[c], color=COLOR[c], s=45)
    for w, x, y in zip(ws, xs, ys):
        if (c == "ampm" and short(w) in ("605.mcf", "623.xalancbmk", "llama2-110M")) or (c == "ipstride" and short(w) == "llama2-110M") or (c == "spp" and short(w) == "649.fotonik3d"):
            ax.annotate(f"{short(w)} ({c})", (x, y), textcoords="offset points", xytext=(-6, 7) if x > 60 else (6, 5), ha="right" if x > 60 else "left", fontsize=8)
ax.axhline(1.0, color="k", lw=0.8, ls="--")
ax.set_xlabel("L2 demand-miss coverage (%)"); ax.set_ylabel("IPC speedup"); ax.set_xlim(-3, 80)
ax.set_title("Fig. 2: L2 demand-miss coverage vs IPC speedup (one point per workload and prefetcher)")
ax.legend(); ax.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig2_coverage_vs_speedup.png"), dpi=200); plt.close(fig)

# Fig 3: DRAM traffic
fig, ax = plt.subplots(figsize=(12, 4.8))
grouped(ax, "traffic_x", "DRAM read+write requests (x no-prefetcher)", "Fig. 3: memory traffic relative to no prefetcher", geomean=True, hline=1.0)
ax.legend()
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig3_traffic.png"), dpi=200); plt.close(fig)

# Fig 4: timely accuracy and late fraction
fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
grouped(axes[0], "acc_timely", "(useful - late) / prefetch fills", "Fig. 4a: timely accuracy", ylim=(0, 1.25))
grouped(axes[1], "late_frac", "late / useful prefetches", "Fig. 4b: late fraction of useful prefetches", ylim=(0, 1.05))
axes[0].legend(fontsize=8, ncol=3, loc="upper center")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig4_accuracy_lateness.png"), dpi=200); plt.close(fig)

# Fig 5: predictability heatmap from the L2 access dumps
drows = {r["workload"]: r for r in csv.DictReader(open(os.path.join(RES, "dump_summary.csv")))}
cols = [("A_trig", "A: ip_stride\ntrigger rate"), ("B_stride", "B: repeat last\ndelta"), ("B_h2", "B: history of\n2 deltas"), ("C_jaccard", "C: footprint\nsimilarity")]
key = lambda w: w.split(".com-lj")[0] if "com-lj" in w else w
M = [[float(drows[key(w)][c]) for c, _ in cols] for w in ws]
fig, ax = plt.subplots(figsize=(7.5, 5.5))
im = ax.imshow(M, vmin=0, vmax=1, cmap="viridis", aspect="auto")
ax.set_xticks(range(len(cols))); ax.set_xticklabels([l for _, l in cols], fontsize=8)
ax.set_yticks(range(len(ws))); ax.set_yticklabels(names)
for i in range(len(ws)):
    for j in range(len(cols)):
        ax.text(j, i, f"{M[i][j]:.2f}", ha="center", va="center", color="white" if M[i][j] < 0.6 else "black", fontsize=8)
ax.set_title("Fig. 5: access-pattern predictability (from L2 demand-access dumps)")
fig.colorbar(im, ax=ax, fraction=0.04)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig5_predictability.png"), dpi=200); plt.close(fig)
print("wrote figures to", OUT)
