"""chrest.asm against stock's own track chain (docs/stability/idle-chain.md): the same frames on this build's DSP image and on the same image with stock's three
instructions put back; every word of the fast memory outside the stack compared after every block, and the instructions counted.
    pypy scripts/chrest_proof.py [blocks]        slots: pypy scripts/chrest_proof.py --slots"""
import os, pathlib, struct, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
from dnfw.image import bootstream
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); m4.PARK = False; R.OUT.mkdir(parents=True, exist_ok=True)
new = dsp.section7(stock); old = bytearray(new)
for site, was, _ours in dsp.chrest_jumps(): bootstream.write_span(old, dsp.code_load(site), was)
def start(image):
    with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
        snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); return R.init_on(snap, mach, R.Image(dk, bytes(image)))
flt = lambda w: struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0]
vib = R.fsc_audition()["03_vibraphone"][0]; N = 6
HOOK = {}
def block(state, words, b, count, offs=()):
    f = R.FR.Frame(bytearray(R.fsc_frame(sound, machines, {t: (vib, 50.0 + 3 * t, 1.0) for t in range(N)}, trig=tuple(range(N)) if b in (1, 25) else (), offs=offs)))
    for t, s, w in words: f.param(t, s, w)
    r = m4.unpack_call(state, f.to_bytes(), i7=I7); fxs = R.fixups(dict(HOOK)); pre0 = fxs.pre
    def pre(q, insn): count[0] += 1; return pre0(q, insn)
    fxs.pre = pre; fx.run(r, 40_000_000, fxs); return r
if sys.argv[1:] == ["--slots"]:
    st = start(old); I7 = m2.word_reg(st, "I7"); seen = {}
    def at_od(r): a = m2.reg(r.state, "R4") if hasattr(m2, "reg") else r.state.uregs[fx.UREG_CODES["R4"]].value; seen.setdefault(a, [flt(m2.word(r.state, a + 4 * k)) for k in range(3)])
    HOOK[dsp.OD_SW] = at_od
    base = None
    for b, s in enumerate([None, None, *(s for s in range(66, 100) if s not in (93, 94) for _ in (0, 1))]):
        seen.clear(); st = block(st, [] if s is None else [(0, s, 0x5000)], b, [0]); x = [seen[a] for a in sorted(seen)][:1]
        g = [flt(m2.word(st.state, a)) for a in range(0x2578C0, 0x257A00, 4)]
        if s is None: base = x, g; print(len(seen), "calls", x); continue
        d = [(hex(0x2578C0 + 4 * k), round(v, 4), round(w, 4)) for k, (v, w) in enumerate(zip(base[1], g)) if abs(v - w) > 1e-6]
        if x != base[0] or d: print(s, "od", x, "mixer", d[:5])
    raise SystemExit
nb = int(sys.argv[1]) if len(sys.argv) > 1 else 48
OVER, OD_RT, SENDS = 98, 99, (85, 86, 87, 88)
def words(b):
    w = []
    for t in (0, 3, 7, 12):                                           # two that sound, two that do not
        w.append((t, OVER, 0x5000 if 8 <= b < 14 else (0x2000 if b % 2 else 0) if 28 <= b < 34 else 0x3000 if 38 <= b < 41 else 0))
        w.append((t, OD_RT, 0x7F00 if 20 <= b < 26 or b >= 36 else 0))
    for t in (1, 3, 9):
        for k, s in enumerate(SENDS): w.append((t, s, 0x4000 + 0x700 * k if 10 + k <= b < 18 or (30 <= b < 36 and b % 2) else 0))
    return w
A = start(new); B = start(old); I7 = m2.word_reg(A, "I7"); ca, cb, bad, saved = [0], [0], 0, []
took = {"od": 0, "od to stock": 0, "sends": 0, "sends to stock": 0}
LO, HI = 0x240000, 0x2FF000
for b in range(nb):
    HOOK.clear(); na, nb_ = ca[0], cb[0]
    HOOK[dsp.OD_SW] = lambda r: took.__setitem__("od to stock", took["od to stock"] + 1)
    A = block(A, words(b), b, ca); HOOK.clear(); B = block(B, words(b), b, cb); saved.append((cb[0] - nb_) - (ca[0] - na))
    diff = [a for a in (*range(LO, HI, 4), *range(0x8045A000, 0x8045B000, 4), *range(0x804ACF00, 0x804AD800, 4)) if (x := m2.word(A.state, a)) != (y := m2.word(B.state, a)) and not (((x or 0) | (y or 0)) & 0x7FFFFFFF == 0)]
    peak = max(abs(flt(m2.word(B.state, a))) for a in range(0x257EE8, 0x258EE8, 4))
    if diff: bad += 1
    print(f"block {b}: {'differs at ' + str(len(diff)) + ' words, ' + ' '.join(f'{a:#x} {flt(m2.word(A.state, a)):.4g}/{flt(m2.word(B.state, a)):.4g}' for a in diff[:6]) if diff else 'the same'}; {saved[-1]} instructions fewer; peak {peak:.3f}", flush=True)
print("PASS" if not bad else "FAIL", f"{bad} of {nb} blocks differ; saved {min(saved)} to {max(saved)}; overdrive calls that went to stock {took['od to stock']} of {16 * nb}")
