"""Every instruction run between two code addresses in block B, with the registers and memory words it changed.
PROOF_RUNNER=.. pypy scripts/step_view.py SECTION7 TYPE NOTE BLOCK LO HI [MAX]"""
import os, pathlib, struct, sys, tempfile
sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
s7, typ, note, at, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5], 0), int(sys.argv[6], 0)
top = int(sys.argv[7]) if len(sys.argv) > 7 else 200
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); img = R.Image(dk, pathlib.Path(s7).read_bytes()); m4.PARK = False
if os.environ.get("DNFW_AUDIBLE") == "1":
    import sharc_audible; sharc_audible.install(m4, leave_scaled=os.environ.get("DNFW_G12_NOT") == "1")
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); state = R.init_on(snap, mach, img, warm=True)
flt = lambda w: struct.unpack("<f", struct.pack("<I", w))[0]
val = lambda x: getattr(x, "value", None)
names = {**{k: f"R{k}" for k in range(16)}, **{16 + k: f"I{k}" for k in range(16)}, **{32 + k: f"M{k}" for k in range(16)}}
i7 = m2.word_reg(state, "I7"); out = []
for b in range(at + 1):
    f = R.base_frame(sound, machines, t0=typ, trigger=False); f.sound(0, machines.get(typ, {})); f.header(R.FR.NOTE, 0, note << 8)
    if b == 1: f.trigger(0, masks=(34, 38))
    r = m4.unpack_call(state, f.to_bytes(), i7=i7); fxs = m4.fixups()
    if b == at:
        cur = [None]; pre0 = fxs.pre
        def pre(q, insn):
            u = q.state.uregs
            if cur[0]:
                pc, t, raw, was, fields = cur[0]
                ch = " ".join(f"{names[k]}={val(u.get(k)):#x}({flt(val(u.get(k))):.5g})" for k in range(48) if val(u.get(k)) != val(was.get(k)) and val(u.get(k)) is not None)
                if len(out) < top: out.append(f"  {pc:#x} {t:9s} {raw:#014x} {ch}")
            pc = q.state.pc_sw
            cur[0] = (pc, insn.type_name, insn.raw or 0, dict(u), insn.fields) if lo <= pc <= hi else None
            return pre0(q, insn)
        fxs.pre = pre
    fx.run(r, 8_000_000, fxs); state = r
print("\n".join(out))
