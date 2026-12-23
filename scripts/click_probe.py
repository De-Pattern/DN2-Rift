"""The metronome's click in the runner: frame +0xa54 (event) and +0xa56 (volume), the main mix after each block's call.
    pypy scripts/click_probe.py SECTION7 EVENT,EVENT.. VOLUME [BLOCKS]"""
import os, pathlib, struct, sys, tempfile
sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
s7, ev, vol, n = sys.argv[1], [int(x, 0) for x in sys.argv[2].split(",")], int(sys.argv[3], 0), int(sys.argv[4]) if len(sys.argv) > 4 else 5
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); img = R.Image(dk, pathlib.Path(s7).read_bytes()); m4.PARK = False
flt = lambda w: struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0]
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); state = R.init_on(snap, mach, img, warm=True)
i7 = m2.word_reg(state, "I7")
for b in range(n):
    f = R.base_frame(sound, machines, t0=4, trigger=False); f.put(0xA54, ev[min(b, len(ev) - 1)]); f.put(0xA56, vol)
    r = m4.unpack_call(state, f.to_bytes(), i7=i7); fxs = m4.fixups(); pre0 = fxs.pre; at = [hex(m2.word(r.state, 0x2C0ECC) or 0)]
    last = [None, None]
    def pre(q, insn):
        if q.state.pc_sw == 0x1C3084: m2.poke(q.state, 0x2C0ECC, struct.unpack('<I', f.to_bytes()[0xA54:0xA58])[0])   # (the harness's TX page overlaps the frame: 0x1c268c zeroed it)
        w = m2.word(q.state, 0x2C0ECC)
        if last[0] is not None and w != last[0]: at.append(('changed by', last[1], hex(last[0]), hex(w or 0)))
        last[0], last[1] = w, hex(q.state.pc_sw)
        if q.state.pc_sw in (0x1C3084, 0x1C3087, 0x1CA84E, 0x1C309A):
            at.append((hex(q.state.pc_sw), [hex(getattr(q.state.uregs.get(k), "value", 0) or 0) for k in (2, 4, 8, 12, 21)], max(abs(flt(m2.word(q.state, 0x268438 + 4 * k))) for k in range(64))))
        return pre0(q, insn)
    fxs.pre = pre; fx.run(r, 8_000_000, fxs); state = r
    at = [x for x in at if isinstance(x, tuple) and x[0] in ('0x1ca84e', '0x1c309a')]
    if os.environ.get('WAV'): print([round(flt(m2.word(r.state, 0x268438 + 4 * k)), 5) for k in range(32)])
    print(b, at, "after the block", max(abs(flt(m2.word(r.state, 0x268438 + 4 * k))) for k in range(64)), flush=True)
