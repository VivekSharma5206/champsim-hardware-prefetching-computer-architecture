# Extra characterization requested by the project text:
#  A: per-PC table for the most important load PCs (L2 misses, most frequent delta, its share of that PC's accesses)
#  B: the most frequent recurring ordered delta sequences (length N) per workload
# usage: analyze_extra.py                -> all dumps in /mnt/d/champsim_dumps, CSVs written to ~/prefetch_project/results
#        analyze_extra.py <dump> [...]   -> just those files, CSVs written to /tmp/extra_test
import sys, os, glob, csv, collections, random

TOP_PC, N, TOP_SEQ = 10, 4, 5
DUMPS = "/mnt/d/champsim_dumps"

def fmt_seq(s):
    return " ".join(f"{d:+d}" for d in s)

def analyze(path):
    pc_last, pc_acc, pc_miss = {}, collections.Counter(), collections.Counter()
    pc_pairs, pc_xpage, pc_trig = collections.Counter(), collections.Counter(), collections.Counter()
    pc_deltas = collections.defaultdict(collections.Counter)
    page_state = {}                       # page -> [last offset, last <=N deltas]
    page_deltas = collections.defaultdict(list)   # for the shuffled control
    seq_count = collections.Counter()
    windows = recurring = n = misses = 0
    with open(path) as f:
        for row in f:
            if row[0] == "#":
                continue
            _, pc_s, ln_s, _, hit_s = row.split()
            pc, ln, hit = int(pc_s, 16), int(ln_s, 16), int(hit_s)
            n += 1
            misses += (hit == 0)
            page, off = ln >> 6, ln & 63
            # ---- A (same definitions as analyze_dump.py)
            pc_acc[pc] += 1
            if hit == 0:
                pc_miss[pc] += 1
            if pc in pc_last:
                plast, pdelta = pc_last[pc]
                pc_pairs[pc] += 1
                if plast >> 6 == page:
                    d = ln - plast
                    pc_deltas[pc][d] += 1
                    if d != 0 and d == pdelta:
                        pc_trig[pc] += 1
                else:
                    d = None
                    pc_xpage[pc] += 1
                pc_last[pc] = (ln, d)
            else:
                pc_last[pc] = (ln, None)
            # ---- B: sequences of N consecutive non-zero deltas inside one page
            st = page_state.get(page)
            if st is None:
                page_state[page] = [off, ()]
            else:
                d = off - st[0]
                if d != 0:
                    page_deltas[page].append(d)
                    hist = (st[1] + (d,))[-N:]
                    if len(hist) == N:
                        windows += 1
                        c = seq_count[hist]
                        if c > 0:
                            recurring += 1
                        seq_count[hist] = c + 1
                    st[0], st[1] = off, hist
    pcs = []
    for pc, m in pc_miss.most_common(TOP_PC):
        pairs = max(pc_pairs[pc], 1)
        td, tc = pc_deltas[pc].most_common(1)[0] if pc_deltas[pc] else (None, 0)
        pcs.append({"pc": f"{pc:x}", "accesses": pc_acc[pc], "misses": m, "top_delta": td if td is not None else "",
                    "top_delta_share": tc / pairs, "trigger_rate": pc_trig[pc] / pc_acc[pc], "cross_page": pc_xpage[pc] / pairs,
                    "miss_share": m / max(misses, 1)})
    # control: shuffle the deltas inside every page (destroys their order, keeps their frequencies)
    rng = random.Random(1)
    ctl = collections.Counter()
    for lst in page_deltas.values():
        rng.shuffle(lst)
        for i in range(len(lst) - N + 1):
            ctl[tuple(lst[i:i + N])] += 1
    ctl_top5 = sum(c for _, c in ctl.most_common(TOP_SEQ))
    top = seq_count.most_common(TOP_SEQ)
    seqs = [{"rank": i + 1, "sequence": fmt_seq(s), "count": c, "share": c / max(windows, 1)} for i, (s, c) in enumerate(top)]
    summ = {"records": n, "misses": misses, "windows": windows, "distinct_seq": len(seq_count),
            "recurrence_rate": recurring / max(windows, 1), "top1_share": sum(c for _, c in top[:1]) / max(windows, 1),
            "top5_share": sum(c for _, c in top) / max(windows, 1),
            "control_distinct": len(ctl), "control_top5_share": ctl_top5 / max(windows, 1)}
    return pcs, seqs, summ

def main():
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(DUMPS, "*.l2dump.txt")))
    out = os.path.expanduser("~/prefetch_project/results") if len(sys.argv) == 1 else "/tmp/extra_test"
    os.makedirs(out, exist_ok=True)
    rows_pc, rows_seq, rows_sum = [], [], []
    for p in files:
        w = os.path.basename(p).replace(".l2dump.txt", "")
        w = w.split(".com-lj")[0] if "com-lj" in w else w
        pcs, seqs, summ = analyze(p)
        print(f"\n=== {w}: {summ['records']} records, {summ['windows']} windows of {N} deltas, {summ['distinct_seq']} distinct, "
              f"recurrence {100*summ['recurrence_rate']:.1f}%, top-1 {100*summ['top1_share']:.1f}%, top-5 {100*summ['top5_share']:.1f}%\n"
              f"    shuffled control: {summ['control_distinct']} distinct (actual {summ['distinct_seq']}), top-5 share {100*summ['control_top5_share']:.1f}% (actual {100*summ['top5_share']:.1f}%)", flush=True)
        for s in seqs:
            print(f"   #{s['rank']}  {s['sequence']:24s} {s['count']:9d}  ({100*s['share']:.1f}%)")
        for r in pcs[:3]:
            print(f"   PC {r['pc']:>8s}: {r['misses']} misses ({100*r['miss_share']:.1f}% of all), top delta {r['top_delta']}, share {100*r['top_delta_share']:.1f}%, trigger {100*r['trigger_rate']:.1f}%")
        rows_pc += [{"workload": w, **r} for r in pcs]
        rows_seq += [{"workload": w, **s} for s in seqs]
        rows_sum.append({"workload": w, **summ})
    for name, rows in (("per_pc.csv", rows_pc), ("sequences.csv", rows_seq), ("extra_summary.csv", rows_sum)):
        with open(os.path.join(out, name), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            wr.writeheader()
            wr.writerows(rows)
    print("\nwrote per_pc.csv, sequences.csv, extra_summary.csv to", out)

if __name__ == "__main__":
    main()
