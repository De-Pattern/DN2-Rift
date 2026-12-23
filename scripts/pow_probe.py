"""stock's powf (sw 0x1c0c95, called at 0x1c4f7x: R4 = base, R8 = exponent) in the runner against math: the fixups as they are, and its
steps traced. PROOF_RUNNER=.. pypy scripts/pow_probe.py ENTRY"""
import os, pathlib, struct, sys, tempfile
sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG); img = R.Image(dk, stock)
bits = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
flt = lambda w: struct.unpack("<f", struct.pack("<I", w))[0]
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); init = R.init_on(snap, mach, img, warm=True)
entry = int(sys.argv[1], 0)
for base, e in ((2.0, -0.75), (2.0, 0.25), (2.0, 1.0), (2.0, 0.0), (10.0, 0.5)):
    r = init.fresh_call(entry, regs={"R4": bits(base), "R8": bits(e), "R12": 0, "MODE1": 0}, return_address=0x123456)
    fxs = m4.fixups(); lines = []; last = [dict(r.state.uregs)]; pc = [None]; pre0 = fxs.pre
    def pre(q, insn):
        u = q.state.uregs
        ch = [f"R{k}={getattr(u.get(k), 'value', None) or 0:#x}({flt(getattr(u.get(k), 'value', None) or 0):.6g})" for k in range(16) if getattr(u.get(k), "value", None) != getattr(last[0].get(k), "value", None)]
        if ch and pc[0]: lines.append(f"      {pc[0]}: " + " ".join(ch))
        last[0] = dict(u); pc[0] = f"{q.state.pc_sw:#x} {insn.type_name} raw {insn.raw or 0:#x}"
        return pre0(q, insn)
    fxs.pre = pre
    res = fx.run(r, 5000, fxs, stop_at=[0x123456])
    got = flt(m2.word_reg(r, "R0") or 0)
    print(f"pow({base}, {e}) = {got:.7g}, want {base ** e:.7g}  {res[0]} {res[2]} instructions")
    if e in (-0.75, 0.25) and base == 2.0: print("\n".join(lines))
    print("   fixups:", dict(fxs.counts))
