import glob, io, os, sys, csv, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_dump import analyze

DUMPS = "/mnt/d/champsim_dumps" if len(sys.argv) < 2 else sys.argv[1]
RES = os.path.expanduser("~/prefetch_project/results") if len(sys.argv) < 3 else sys.argv[2]

rows, pending = [], []
for p in sorted(glob.glob(os.path.join(DUMPS, "*.l2dump.txt"))):
    full = os.path.basename(p).replace(".l2dump.txt", "")
    if not os.path.exists(os.path.join(RES, full, "dump_run.json")):   # run still in progress -> partial file
        pending.append(full)
        continue
    with contextlib.redirect_stdout(io.StringIO()):
        m = analyze(p)
    m["workload"] = full.split(".com-lj")[0] if "com-lj" in full else full
    rows.append(m)

print(f"analysed {len(rows)} dumps; still running / skipped: {pending or 'none'}")
print(f"{'workload':24s}{'records':>9s}{'A frac':>8s}{'A trig':>8s}{'B str':>7s}{'B h1':>7s}{'B h2':>7s}{'B h3':>7s}{'C dens':>8s}{'C full':>8s}{'C jac':>7s}")
for m in rows:
    print(f"{m['workload']:24s}{m['records']:9d}{m['A_frac']:8.2f}{m['A_trig']:8.2f}{m['B_stride']:7.2f}{m['B_h1']:7.2f}{m['B_h2']:7.2f}{m['B_h3']:7.2f}{m['C_density']:8.1f}{m['C_full']:8.2f}{m['C_jaccard']:7.2f}")
print("A frac = miss-weighted dominant-delta fraction; A trig = miss-weighted ip_stride trigger rate; B = causal predictor accuracy (str = repeat last delta, h1/h2/h3 = history length); C dens = lines touched per active page (of 64), C full = share of fully touched pages, C jac = footprint similarity")
if rows:
    out = os.path.join(RES, "dump_summary.csv")
    with open(out, "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["workload"] + [k for k in rows[0] if k != "workload"])
        wr.writeheader()
        wr.writerows(rows)
    print("wrote", out)
