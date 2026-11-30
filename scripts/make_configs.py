# Generates the five ChampSim configs used in the project from the repo's own no-prefetcher config.
# Only two fields differ from dpc4/1C.fullBW.nopref.json: L2C.prefetcher and executable_name.
import json, os, sys

root = os.path.expanduser("~/prefetch_project")
out = sys.argv[1] if len(sys.argv) > 1 else f"{root}/configs"
os.makedirs(out, exist_ok=True)
base = json.load(open(f"{root}/ChampSim/dpc4/1C.fullBW.nopref.json"))   # L1D, LLC prefetchers already "no"

def write(name, l2_prefetcher):
    d = json.loads(json.dumps(base))                  # deep copy
    d["L2C"]["prefetcher"] = l2_prefetcher            # the only prefetcher we change
    d["executable_name"] = f"1C.fullBW.{name}"
    with open(f"{out}/{name}.json", "w") as f:
        json.dump(d, f, indent=1)

for name, pref in (("nopref", "no"), ("ipstride", "ip_stride"), ("spp", "spp_dev"), ("ampm", "va_ampm_lite"), ("nopref_dump", "no")):
    write(name, pref)
write("pythia", "pythia")                       # Pythia at L2C only
d = json.loads(json.dumps(base))
d["L1D"]["prefetcher"] = "berti"                 # Berti at L1D only (L2C, LLC stay "no")
d["L1D"]["virtual_prefetch"] = True
d["executable_name"] = "1C.fullBW.berti"
with open(f"{out}/berti.json", "w") as f:
    json.dump(d, f, indent=1)
write("fdp", "fdp_ip_stride")                  # FDP-controlled ip_stride at L2C
d = json.loads(json.dumps(base))
d["L1D"]["virtual_prefetch"] = True              # L1D hook sees virtual addresses (no prefetcher; used for the L1D access dump)
d["executable_name"] = "1C.fullBW.nopref_dump_l1d"
with open(f"{out}/nopref_dump_l1d.json", "w") as f:
    json.dump(d, f, indent=1)
print("wrote 9 configs to", out)
