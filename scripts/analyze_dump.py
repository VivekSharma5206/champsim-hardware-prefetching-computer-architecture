import sys, os, collections

TOP_K = 10
SKIP_SAME = bool(int(os.environ.get("SKIP_SAME_LINE", "0")))   # L1D: drop repeated accesses to the same line (delta 0)
ACTIVE_MIN_LINES = 4          # a page counts as "active" for property C if >= this many lines were touched

def popcount(x):
    return bin(x).count("1")

def analyze(path):
    n = misses = 0
    # ---- Property A (PC-local) state
    pc_last = {}                                   # pc -> (last line, last same-page delta or None)
    pc_acc, pc_miss = collections.Counter(), collections.Counter()
    pc_pairs, pc_xpage, pc_trig = collections.Counter(), collections.Counter(), collections.Counter()
    pc_deltas = collections.defaultdict(collections.Counter)
    # ---- Property B (ordered delta history, per 4KB page) state
    page_state = {}                                # page -> [last offset, last <=3 deltas]
    ctx = {k: {} for k in (1, 2, 3)}               # k -> {history tuple: [counts, best delta, best count]}
    b_total = 0
    b_pred = {0: 0, 1: 0, 2: 0, 3: 0}              # predictions made   (0 = "repeat last delta", stride-like)
    b_ok = {0: 0, 1: 0, 2: 0, 3: 0}                # predictions correct
    # ---- Property C (spatial footprint) state
    page_mask, page_first = {}, {}

    with open(path) as f:
        for row in f:
            if row[0] == "#":
                continue
            _, pc_s, ln_s, _, hit_s = row.split()
            pc, ln, hit = int(pc_s, 16), int(ln_s, 16), int(hit_s)
            n += 1
            misses += (hit == 0)
            page, off = ln >> 6, ln & 63
            if SKIP_SAME and pc_last.get(pc, (None, None))[0] == ln:
                continue

            # ---- A: per-PC delta between consecutive accesses of the same PC
            pc_acc[pc] += 1
            if hit == 0:
                pc_miss[pc] += 1
            if pc in pc_last:
                plast, pdelta = pc_last[pc]
                pc_pairs[pc] += 1
                if plast >> 6 == page:             # same page: delta is meaningful (physical addresses)
                    d = ln - plast
                    pc_deltas[pc][d] += 1
                    if d != 0 and d == pdelta:     # ip_stride's trigger: same non-zero stride twice in a row
                        pc_trig[pc] += 1
                else:
                    d = None
                    pc_xpage[pc] += 1
                pc_last[pc] = (ln, d)
            else:
                pc_last[pc] = (ln, None)

            # ---- B: deltas between consecutive accesses to the same page
            st = page_state.get(page)
            if st is None:
                page_state[page] = [off, ()]
            else:
                d = off - st[0]
                if d != 0:
                    hist = st[1]
                    b_total += 1
                    if hist:                       # k=0: just repeat the previous delta
                        b_pred[0] += 1
                        b_ok[0] += (hist[-1] == d)
                    for k in (1, 2, 3):
                        if len(hist) >= k:
                            key = hist[-k:]
                            e = ctx[k].get(key)
                            if e is not None:
                                b_pred[k] += 1
                                b_ok[k] += (e[1] == d)
                            else:
                                e = ctx[k][key] = [collections.Counter(), None, 0]
                            e[0][d] += 1           # learn AFTER predicting (causal)
                            if e[0][d] > e[2]:
                                e[1], e[2] = d, e[0][d]
                    st[0], st[1] = off, (hist + (d,))[-3:]

            # ---- C: footprint bitmap per page
            page_mask[page] = page_mask.get(page, 0) | (1 << off)
            page_first.setdefault(page, off)

    # ---------------- report ----------------
    kept = max(sum(pc_miss.values()), 1)   # misses left after the optional same-line filter
    print(f"records: {n}   L2 misses: {misses} ({100*misses/max(n,1):.1f}%)   distinct PCs: {len(pc_acc)}   distinct pages: {len(page_mask)}")
    print("\n== A. PC-local delta behaviour (top PCs by L2 misses)")
    print("   frac = top delta share of the PC's consecutive-access pairs; trig = share of accesses meeting ip_stride's trigger; xpage = pairs crossing a page")
    print(f"{'pc':>10s}{'accesses':>10s}{'misses':>9s}{'top delta':>11s}{'frac':>8s}{'trig':>8s}{'xpage':>8s}")
    for pc, m in pc_miss.most_common(TOP_K):
        pairs = max(pc_pairs[pc], 1)
        td, tc = pc_deltas[pc].most_common(1)[0] if pc_deltas[pc] else (None, 0)
        print(f"{pc:10x}{pc_acc[pc]:10d}{m:9d}{str(td):>11s}{100*tc/pairs:7.1f}%{100*pc_trig[pc]/pc_acc[pc]:7.1f}%{100*pc_xpage[pc]/pairs:7.1f}%")
    top_share = sum(m for _, m in pc_miss.most_common(TOP_K)) / kept
    wfrac = wtrig = 0.0
    for pc, m in pc_miss.items():
        pairs = max(pc_pairs[pc], 1)
        tc = pc_deltas[pc].most_common(1)[0][1] if pc_deltas[pc] else 0
        wfrac += m * tc / pairs
        wtrig += m * pc_trig[pc] / pc_acc[pc]
    print(f"   top-{TOP_K} PCs hold {100*top_share:.1f}% of all misses")
    print(f"   miss-weighted over ALL PCs: dominant-delta fraction {100*wfrac/kept:.1f}%, ip_stride trigger rate {100*wtrig/kept:.1f}%")

    print("\n== B. Ordered delta history (per-page delta stream; causal predictor, learns as it goes)")
    print(f"   transitions: {b_total}")
    names = {0: "repeat last delta (stride-like)", 1: "history of 1 delta", 2: "history of 2 deltas", 3: "history of 3 deltas"}
    for k in (0, 1, 2, 3):
        acc = 100 * b_ok[k] / max(b_total, 1)
        prec = 100 * b_ok[k] / max(b_pred[k], 1)
        print(f"   {names[k]:34s} correct {acc:5.1f}% of transitions   (made a prediction {100*b_pred[k]/max(b_total,1):5.1f}%, precision {prec:5.1f}%)")

    print("\n== C. Spatial footprints (64 lines per 4KB page)")
    active = [p for p, m in page_mask.items() if popcount(m) >= ACTIVE_MIN_LINES]
    print(f"   pages touched: {len(page_mask)}   active pages (>= {ACTIVE_MIN_LINES} lines): {len(active)}")
    if active:
        dens = sum(popcount(page_mask[p]) for p in active) / len(active)
        print(f"   avg lines touched per active page: {dens:.1f} / 64")
        cnt = collections.Counter(page_mask[p] for p in active)
        for m, c in cnt.most_common(3):
            print(f"   common footprint {m:016x}: {c} pages ({100*c/len(active):.1f}%)")
        groups = collections.defaultdict(collections.Counter)
        for p in active:
            groups[page_first[p]][page_mask[p]] += 1
        modal = {o: g.most_common(1)[0][0] for o, g in groups.items()}
        j = [popcount(page_mask[p] & modal[page_first[p]]) / popcount(page_mask[p] | modal[page_first[p]]) for p in active]
        print(f"   mean similarity (Jaccard) to the modal footprint of pages with the same first-touched offset: {sum(j)/len(j):.2f}")

    return {"records": n, "misses": misses,
            "A_frac": wfrac / kept, "A_trig": wtrig / kept, "A_top10": top_share,
            "B_stride": b_ok[0] / max(b_total, 1), "B_h1": b_ok[1] / max(b_total, 1),
            "B_h2": b_ok[2] / max(b_total, 1), "B_h3": b_ok[3] / max(b_total, 1),
            "C_active": len(active),
            "C_density": (sum(popcount(page_mask[p]) for p in active) / len(active)) if active else 0.0,
            "C_full": (sum(1 for p in active if page_mask[p] == (1 << 64) - 1) / len(active)) if active else 0.0,
            "C_jaccard": (sum(j) / len(j)) if active else 0.0}

if __name__ == "__main__":
    analyze(sys.argv[1])
