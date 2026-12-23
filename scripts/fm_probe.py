"""Which emulator rule keeps FM TONE silent? One start-up, one forked run a variant, FM TONE's own page, note at block 1."""
import os, pathlib, struct, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
import sharc_audible as A
IMG, DK = pathlib.Path("../Digitone_II_OS1.11.syx"), pathlib.Path("../digikit-wt-sharcemu")
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG
stock = m1.dn2_section7(IMG); sound, machines = m4.init_sound(IMG); img = R.Image(dk, stock)
A.install(m4, leave_scaled=True); m4.PARK = False
f32 = lambda w: struct.unpack("<f", struct.pack("<I", w))[0]
base_pre0, base_mod = fx.Fixups._pre0, fx.Fixups.raw_modify
def mod_mk2(self, r, insn):                         # mk2's rule 1: both size bits clear, in 7b too
    raw = insn.raw or 0
    if insn.type_name == "7b" and ((raw >> 23) & 1 or (raw >> 7) & 1): return None
    return base_mod(self, r, insn)
def no_nw4b(self, r, insn):
    f = insn.fields
    if insn.type_name == "4b" and (fx.F(f, "l"), fx.F(f, "x"), fx.F(f, "w")) == (1, 1, 1): return None
    return base_pre0(self, r, insn)
def run(name, init, masks=(34, 38), blocks=5):
    state, i7, out = init, m2.word_reg(init, "I7"), []
    for b in range(blocks):
        f = R.base_frame(sound, machines, t0=0, trigger=False); f.sound(0, machines[0])
        if b == 1: f.trigger(0, **({"masks": masks} if masks else {}))
        tap = {}
        at = lambda q: tap.setdefault("m", max(abs(f32(m2.word(q.state, (m2.word(q.state, 0x254A60) or 0) + 4 * k) or 0)) for k in range(32)))
        fxs = m4.fixups({0x1C944C: at}); r = m4.unpack_call(state, f.to_bytes(), i7=i7); res = fx.run(r, 8_000_000, fxs)
        out.append(tap.get("m")); state = r
        if res[0] != "halt" or res[1].pc_sw != m4.UNPACK_RETURN: out.append(str(res[0])); break
    words = {hex(a): hex(m2.word(state.state, a) or 0) for a in (0x2412B4, 0x2412B8, 0x2412E8, 0x24131C, 0x241320, 0x241324, 0x241328, 0x241360)}
    print(name, [f"{x:.3g}" if isinstance(x, float) else x for x in out], words, flush=True)
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    old, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp))
    new = A.snapshot(R.OUT)
    jobs = [("as it is, new snapshot", new, (34, 38), None, None), ("all four masks", new, None, None, None),
            ("mk2's 7b rule", new, None, mod_mk2, None), ("without nw 4b", new, None, None, no_nw4b)]
    kids = []
    for name, snap, masks, mod, pre in jobs:
        pid = os.fork()
        if pid == 0:
            try:
                if mod: fx.Fixups.raw_modify = mod
                if pre: fx.Fixups._pre0 = pre
                run(name, R.init_on(snap, mach, img, warm=False), masks)
            except BaseException as e: print(name, "FAILED", type(e).__name__, e, flush=True)
            finally: os._exit(0)
        kids.append(pid)
    for k in kids: os.waitpid(k, 0)
