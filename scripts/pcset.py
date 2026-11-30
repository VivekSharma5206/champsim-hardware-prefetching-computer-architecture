import lzma, struct, sys, collections

N = 3_000_000   # first 3M instructions of each trace (64-byte records; ip is the first 8 bytes)

def pcs(path):
    with lzma.open(path) as f:
        data = f.read(64 * N)
    return collections.Counter(ip for (ip,) in struct.iter_unpack("<Q56x", data[: len(data) // 64 * 64]))

sets = {}
for p in sys.argv[1:]:
    c = pcs(p)
    sets[p] = c
    top = ", ".join(f"{pc:x}" for pc, _ in c.most_common(3))
    print(f"{p.split('/')[-1][:34]:36s} records {sum(c.values()):8d}  distinct PCs {len(c):6d}  top PCs {top}")
names = list(sets)
print()
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        a, b = set(sets[names[i]]), set(sets[names[j]])
        print(f"PC overlap (Jaccard) {names[i].split('/')[-1][:20]:22s} vs {names[j].split('/')[-1][:20]:22s}: {len(a & b) / len(a | b):.2f}  ({len(a & b)} shared of {len(a | b)})")
