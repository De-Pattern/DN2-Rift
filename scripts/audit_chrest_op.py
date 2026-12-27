"""The Stability Auditor (report 80): dsp.CHREST's wr_op (stock's one-pole over a block, sw 0xb80c39) against stock's own routine, with
what chrest_proof.py and the gate scene `chrest` do not give it: coefficients and states that are not the scene's own, and the registers
each call hands back. Run in a scratch tree at a commit that has dsp.CHREST (wip/t18 a18ab973 on), from its scripts/ directory's parent:

    cd SCRATCH; DT2_SECTIONS=../sec111 PYTHONPATH=src:scripts ../pypy-venv/bin/python -u /path/to/audit_chrest_op.py MODE [blocks]

MODE  see    nothing poked: what each call is given (the struct's b0, b1, a1, last input, last output; the pointers; the count)
      control  as poke, and on our image only one call's a1 is one unit in the last place off: the compare must see it
      poke   at every call's entry, on both images alike, the five words are set from a seeded generator (every 7th call a
             denormal state, every 11th a large one, every 13th a count of 0 is NOT forced: the count is stock's caller's)
Both modes: every word of the fast memory outside the stack and the two DDR ranges the scene compares, after every block; and
at each call's return address the registers R0-R15, I0-I15, M0-M15 of the two images side by side (which differ, by name).
Nothing here touches firmware: the two images are built in memory as chrest_proof.py builds them.
"""
import pathlib, random, struct, sys, tempfile, collections

sys.path.insert(0, str(pathlib.Path.cwd() / "scripts"))
import sharc_waverider_m5 as R                                   # noqa: E402
from sharc_waverider_m5 import dsp, fx, m1, m2, m4               # noqa: E402
from dnfw.image import bootstream                                # noqa: E402

H = pathlib.Path.cwd().parent                                     # the bench: SCRATCH beside the stock file and the emulator
IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
MODE = sys.argv[1]
NB = int(sys.argv[2]) if len(sys.argv) > 2 else 8
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); m4.PARK = False; R.OUT.mkdir(parents=True, exist_ok=True)
new = dsp.section7(stock); old = bytearray(new)
for site, was, _ours in dsp.chrest_jumps():
    bootstream.write_span(old, dsp.code_load(site), was)


def start(image):
    with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
        snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp))
        return R.init_on(snap, mach, R.Image(dk, bytes(image)))


bits = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]                    # noqa: E731
flt = lambda w: struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0]  # noqa: E731
vib = R.fsc_audition()["03_vibraphone"][0]; N = 6
REGS = [f"R{k}" for k in range(16)] + [f"I{k}" for k in range(16)] + [f"M{k}" for k in range(16)]
reg = lambda r, n: r.state.uregs[fx.UREG_CODES[n]].value & 0xFFFFFFFF            # noqa: E731
OVER, OD_RT, SENDS = 98, 99, (85, 86, 87, 88)
SCRATCH = ("R0", "R1", "R2", "R4", "R8", "R12", "I4", "I12", "I13", "M4", "M12")      # the C runtime's scratch registers


def words(b):
    w = []
    for t in (0, 3, 7, 12):
        w.append((t, OVER, 0x5000 if 2 <= b < 4 else 0))
        w.append((t, OD_RT, 0x7F00 if b >= 5 else 0))
    for t in (1, 3, 9):
        for k, s in enumerate(SENDS):
            w.append((t, s, 0x4000 + 0x700 * k if 3 <= b < 6 else 0))
    return w


class Side:
    def __init__(self, image, ours=False):
        self.ours = ours; self.st = start(image); self.calls = []; self.rets = []; self.sites = set(); self.n = 0

    def run(self, b, i7, ret_hooks):
        self.n = 0; self.calls = []; self.rets = []
        rng = random.Random(1000 + b)

        def at_op(r):
            a = reg(r, "R4"); i6 = reg(r, "I6")
            seen = [m2.word(r.state, a + 4 * k) or 0 for k in range(0x15, 0x1A)]
            ra = (m2.word(r.state, i6 - 4) or 0) & 0xFFFFFF
            self.sites.add(ra)
            self.calls.append((a, reg(r, "R8"), reg(r, "R12"), m2.word(r.state, i6 + 4), seen, ra))
            v = [rng.uniform(0.2, 1.0), rng.uniform(-0.9, 0.9), rng.uniform(-0.95, 0.95), rng.uniform(-1, 1), rng.uniform(-1, 1)]
            k = self.n
            if k % 7 == 3:
                v[3], v[4] = 1e-39, -3e-40
            if k % 11 == 5:
                v[1], v[4] = 3.0e19, 1.0e18
            if MODE == "control" and self.ours and b == 2 and k == 9:      # the control: one unit in the last place of a1, on our image only
                v[2] = flt(bits(v[2]) + 1)
            if MODE in ("poke", "control"):
                for j, x in enumerate(v):
                    m2.poke(r.state, a + 4 * (0x15 + j), bits(x))
            self.n += 1

        def at_ret(r):
            self.rets.append([reg(r, n) for n in REGS])
        hooks = {dsp.OP_SW: at_op}
        for s in ret_hooks:
            hooks[s] = at_ret
        f = R.FR.Frame(bytearray(R.fsc_frame(sound, machines, {t: (vib, 50.0 + 3 * t, 1.0) for t in range(N)}, trig=tuple(range(N)) if b == 1 else ())))
        for t, s, w in words(b):
            f.param(t, s, w)
        r = m4.unpack_call(self.st, f.to_bytes(), i7=i7)
        fx.run(r, 40_000_000, R.fixups(hooks))
        self.st = r


A, B = Side(new, True), Side(old)
I7 = m2.word_reg(A.st, "I7")
RANGES = (range(0x240000, 0x2FF000, 4), range(0x8045A000, 0x8045B000, 4), range(0x804ACF00, 0x804AD800, 4))
ret_hooks, bad, regdiff = set(), 0, collections.Counter()
for b in range(NB):
    A.run(b, I7, ret_hooks); B.run(b, I7, ret_hooks)
    diff = [a for rg in RANGES for a in rg if (x := m2.word(A.st.state, a) or 0) != (y := m2.word(B.st.state, a) or 0) and (x | y) & 0x7FFFFFFF]
    bad += bool(diff)
    zs = [a for rg in RANGES for a in rg if (x := m2.word(A.st.state, a) or 0) != (y := m2.word(B.st.state, a) or 0) and not (x | y) & 0x7FFFFFFF]
    if zs:                                           # zeros of the other sign: the scene's compare takes them as the same
        runs, s0, prev = [], zs[0], zs[0]
        for a in zs[1:] + [None]:
            if a is None or a != prev + 4:
                runs.append((s0, prev)); s0 = a
            prev = a
        print(f"    zeros of the other sign: {len(zs)} words (ours/stock at the first: {m2.word(A.st.state, zs[0]) or 0:#x}/{m2.word(B.st.state, zs[0]) or 0:#x}) in " + ' '.join(f'{u:#x}..{v:#x}' for u, v in runs[:12]) + (f' and {len(runs) - 12} more runs' if len(runs) > 12 else ''))
    same_calls = [c[:4] for c in A.calls] == [c[:4] for c in B.calls]
    print(f"block {b}: {len(A.calls)}/{len(B.calls)} calls (the same pointers and counts: {same_calls}); memory "
          f"{'the same' if not diff else 'DIFFERS at %d words: ' % len(diff) + ' '.join('%#x %.6g/%.6g' % (a, flt(m2.word(A.st.state, a)), flt(m2.word(B.st.state, a))) for a in diff[:6])}", flush=True)
    if b == 1 or (b == 0 and MODE == "see"):
        for k, c in enumerate(B.calls):
            print(f"    call {k}: struct {c[0]:#x} in {c[1]:#x} out {c[2]:#x} count {c[3]} b0 b1 a1 x1 y1 = {' '.join('%.6g' % flt(w) for w in c[4])} return to sw {c[5]:#x}")
    if ret_hooks:
        print(f"    returns seen: {len(A.rets)}/{len(B.rets)}")
        for k, (ra, rb) in enumerate(zip(A.rets, B.rets)):
            for n, x, y in zip(REGS, ra, rb):
                if x != y:
                    regdiff[n] += 1
                    if n not in SCRATCH:
                        print(f"    return {k}: {n} {x:#x} (ours) / {y:#x} (stock)")
    new_sites = {(s + 1) & 0xFFFFFF for s in A.sites | B.sites} | {s for s in A.sites | B.sites}
    ret_hooks |= new_sites
print("PASS" if not bad else "FAIL", f"{bad} of {NB} blocks differ in memory; return sites hooked {sorted(hex(s) for s in ret_hooks)}")
print("registers that differ at a return, and on how many returns:", dict(regdiff) or "none")
