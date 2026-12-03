"""A probe (RIFT v0.43, v0.42's review B3; not a gate step): on the coupled emulator, from the UI snapshot with
the build's code loaded, the periods until the link's power-on tables are sent (smp_tables 1 -> 2)."""
import json, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emu_coupled import Coupled, AUDIO_HZ   # noqa: E402
build, n = sys.argv[1], int(sys.argv[2])
lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
c = Coupled(build, str(HERE.parent.parent / "digikit/out/snapshots/dn2-1.11/ui800M-v014.snap"),
            str(HERE.parent.parent / "Digitone_II_OS1.11.syx"))
seen, t0 = [], time.time()
for k in range(n):
    c.period()
    st = c.long(lay["smp_tables"])
    st = st - (1 << 32) if st >= 1 << 31 else st
    if not seen or seen[-1][1] != st:
        seen.append((k, st)); print(f"period {k} ({k / AUDIO_HZ * 1000:.0f} ms): smp_tables {st}", flush=True)
    if st == 2:
        break
print(json.dumps({"changes": seen, "periods": k + 1, "ms": (k + 1) / AUDIO_HZ * 1000, "wall_s": time.time() - t0}))
