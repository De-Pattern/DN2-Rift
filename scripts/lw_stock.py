"""Does stock run its own 64-bit LOADS (PRM type 3b with LW), and from what data? Every 3b LW load in the code the runner reaches, counted over
stock's machines 0..4 struck and held. pypy scripts/lw_stock.py [BLOCKS]"""
import collections, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); img = R.Image(dk, stock)
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); state0 = R.init_on(snap, mach, img, warm=True)
i7 = m2.word_reg(state0, "I7"); hits, kinds, last = collections.Counter(), {}, [None]
WATCH = {0x1C11CB, *range(0x1A3322, 0x1A335C, 2)}
for typ in range(5):
    state = state0
    for b in range(n):
        f = R.base_frame(sound, machines, t0=typ, trigger=False); f.sound(0, machines.get(typ, {})); f.header(R.FR.NOTE, 0, 60 << 8)
        if b == 1: f.trigger(0, masks=(34, 38))
        r = m4.unpack_call(state, f.to_bytes(), i7=i7); fxs = m4.fixups(); pre0 = fxs.pre
        def pre(q, insn, pre0=pre0):
            pc = q.state.pc_sw
            if insn.type_name.startswith("3b") or pc in WATCH:
                hits[typ, pc, insn.type_name, insn.raw] += 1
            return pre0(q, insn)
        fxs.pre = pre; fx.run(r, 8_000_000, fxs); state = r
for (typ, pc, t, raw), k in sorted(hits.items()):
    lw = t.startswith("3b") and raw is not None and (raw >> 16 & 0x3F) == 0x3F
    print(f"type {typ} {pc:#x} {t} raw {raw:#x} x{k}{'  LW ' + ('store' if raw >> 31 & 1 else 'LOAD') if lw else ''}")
print("done", len(hits))
