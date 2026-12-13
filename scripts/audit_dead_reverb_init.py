"""The Stability Auditor (2026-12-13, eighteenth report): does the DSP's engine init ever enter the dead reverb core?

The gate's SHARC parts start from a cached engine-init snapshot made on the STOCK image (sharc_waverider_m5.py
snapshot_path / init_on), so sharc_memmap.py's DEAD_CODE assert never sees init run. This runs the init itself
(sharc_waverider_voice.py's run_init, fresh, no cache) with a hook on every instruction address of
dsp.DEAD_REVERB_FUNCS and counts the hits. --which stock: the stock stream (the snapshot's own run, repeated);
--which rift: this tree's dsp.section7(stock), traps in place. Read-only; builds nothing.

    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_dead_reverb_init.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --which rift
"""
import argparse, json, pathlib, sys, tempfile, hashlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "src"))
import sharc_waverider_voice as m2          # noqa: E402
from dnfw.waverider import dsp, testtable   # noqa: E402
m1, fx = m2.m1, m2.fx

ap = argparse.ArgumentParser()
ap.add_argument("--image", type=pathlib.Path, required=True); ap.add_argument("--digikit", type=pathlib.Path, required=True)
ap.add_argument("--which", choices=("stock", "rift"), default="rift"); ap.add_argument("--json")
a = ap.parse_args()
dk = m1.Digikit(a.digikit); fx.bind(str(a.digikit / "tools"))
stock = m1.dn2_section7(a.image)
stream = stock if a.which == "stock" else dsp.section7(stock)
with tempfile.TemporaryDirectory(dir=m2.OUT) as tmp:
    code, _, _ = m1.reader_code(False, pathlib.Path(tmp))
mach = m2.Machine(dk, stream, code, testtable.table())
ADDRS = [sw for lo, hi in dsp.dead_code_sw() for sw in range(lo, hi)]
hits = {}
_fix = m2.Machine.fixups

def fixups(accelerate):
    f = _fix(accelerate)
    for sw in ADDRS:
        f.hooks[sw] = (lambda r, sw=sw: hits.__setitem__(sw, hits.get(sw, 0) + 1))
    return f
m2.Machine.fixups = staticmethod(fixups)
with tempfile.TemporaryDirectory(dir=m2.OUT) as tmp:
    res = m2.run_init(mach, pathlib.Path(tmp) / "init.snap", True, 0)
out = {"which": a.which, "stream_sha256": hashlib.sha256(stream).hexdigest(), "stream_len": len(stream),
       "machine_sha": mach.sha[:12], "ok": res["ok"], "instructions": res["instructions"], "halt": res["halt"],
       "wall_s": res.get("wall_s"), "hooked": len(ADDRS), "ranges_sw": [[hex(lo), hex(hi)] for lo, hi in dsp.dead_code_sw()],
       "hits": sum(hits.values()), "hit_addresses": [hex(k) for k in sorted(hits)][:16]}
print(json.dumps(out, indent=1), flush=True)
if a.json:
    pathlib.Path(a.json).write_text(json.dumps(out, indent=1) + "\n")
