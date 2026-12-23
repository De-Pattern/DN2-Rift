"""Which instructions change these words, from which pointer? PROOF_RUNNER=.. pypy scripts/who_writes.py SECTION7 TYPE BLOCKS ADDR[-ADDR],.."""
import os, pathlib, struct, sys, tempfile
sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
import importlib.util as _u
_s = _u.spec_from_file_location("frame_tune", pathlib.Path(__file__).with_name("frame_tune.py")); _m = _u.module_from_spec(_s); _s.loader.exec_module(_m); _m.install(R)
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
s7, typ, n, at = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), []
for x in sys.argv[4].split(","):
    a = [int(y, 0) for y in x.split("-")]; at += range(a[0], a[-1] + 1, 4)
tr = int(os.environ.get("TRACK", 0))
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); img = R.Image(dk, pathlib.Path(s7).read_bytes()); m4.PARK = False
if os.environ.get("DNFW_AUDIBLE") == "1":
    import sharc_audible; sharc_audible.install(m4, leave_scaled=os.environ.get("DNFW_G12_NOT") == "1")
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); state = R.init_on(snap, mach, img, warm=True)
i7 = m2.word_reg(state, "I7"); val = lambda x: getattr(x, "value", None)
for b in range(n):
    f = R.base_frame(sound, machines, t0=typ if tr == 0 else 4, trigger=False)
    f.header(R.FR.MACHINE, tr, typ); f.sound(tr, machines.get(typ, {}))
    if b == 1: f.trigger(tr, masks=(34, 38))
    r = m4.unpack_call(state, f.to_bytes(), i7=i7); fxs = m4.fixups(); pre0 = fxs.pre
    seen = {a: m2.word(r.state, a) for a in at}; last = [None]; hits = {}
    def pre(q, insn):
        if last[0] is not None and last[0][3]:
            for a in at:
                w = m2.word(q.state, a)
                if w != seen[a]:
                    pc, u, t, _ = last[0]
                    near = [f"I{k}={val(u.get(16 + k)):#x}" for k in range(16) if val(u.get(16 + k)) and 0 <= (a - (val(u.get(16 + k)) & 0xFFFFFFF)) < 0x600]
                    hits.setdefault((a, pc), [0, f"{seen[a]:#x}->{w:#x} {t} raw {insn.raw or 0:#x} " + " ".join(near) + " M " + " ".join(f"{(val(u.get(32 + k)) or 0):#x}" for k in range(8))])[0] += 1
                    seen[a] = w
        last[0] = (q.state.pc_sw, dict(q.state.uregs), insn.type_name, insn.type_name[0] in "1345679" or insn.type_name in ("10a", "14a", "15a", "15b", "16a", "16b"))
        return pre0(q, insn)
    fxs.pre = pre; fx.run(r, 8_000_000, fxs); state = r
    print(f"block {b}"); [print(f"  {a:#x} by {pc:#x} x{c}: {t}") for (a, pc), (c, t) in hits.items()]
