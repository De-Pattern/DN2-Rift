"""Which instructions touch these words? DM reads and writes by PC over a few blocks, frame words set as asked.
    [DNFW_AUDIBLE=1] pypy scripts/who_reads.py SECTION7 BLOCKS LO-HI[,LO-HI..] [frameoff=value,..] [TYPE]"""
import os, pathlib, sys, tempfile
sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
s7, n = sys.argv[1], int(sys.argv[2]); rng = [tuple(int(y, 0) for y in x.split("-")) for x in sys.argv[3].split(",")]
puts = {int(k, 0): int(v, 0) for k, v in (x.split("=") for x in sys.argv[4].split(","))} if len(sys.argv) > 4 and sys.argv[4] != "-" else {}
typ = int(sys.argv[5]) if len(sys.argv) > 5 else 4
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); img = R.Image(dk, pathlib.Path(s7).read_bytes()); m4.PARK = False
import sharc_core.memory as mem
hits, pc = {}, [0]
def wrap(name, kind):
    orig = getattr(mem, name)
    def w(st, addr, *a, **kw):
        r = orig(st, addr, *a, **kw); v = getattr(addr, "value", addr)
        if isinstance(v, int):
            v &= 0xFFFFFFF
            v = v - 0x8000000 if 0x8000000 <= v < 0x8400000 else v
            for lo, hi in rng:
                if lo <= v < hi: hits.setdefault((pc[0], kind), set()).add(v)
        return r
    for m in list(sys.modules.values()):
        try:
            if getattr(m, name, None) is orig: setattr(m, name, w)
        except Exception: pass
for nm in dir(mem):
    if callable(getattr(mem, nm)) and ("read" in nm or "write" in nm) and nm.startswith("_dm"): wrap(nm, "W" if "write" in nm else "R")
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); state = R.init_on(snap, mach, img, warm=True)
i7 = m2.word_reg(state, "I7")
for b in range(n):
    f = R.base_frame(sound, machines, t0=typ, trigger=False); f.sound(0, machines.get(typ, {}))
    for k, v in puts.items(): f.put(k, v)
    r = m4.unpack_call(state, f.to_bytes(), i7=i7); fxs = m4.fixups(); pre0 = fxs.pre
    def pre(q, insn): pc[0] = q.state.pc_sw; return pre0(q, insn)
    fxs.pre = pre; fx.run(r, 8_000_000, fxs); state = r
for (p, k), v in sorted(hits.items()): print(f"{p:#x} {k} {len(v)} words {min(v):#x}..{max(v):#x}")
