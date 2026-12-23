"""How far does the note's value travel? Two runs, two notes; every memory write logged per block; the writes whose value differs, by
code address, in the order they run. PROOF_RUNNER=.. pypy scripts/note_flow.py SECTION7 TYPE NOTE,NOTE BLOCKS"""
import collections, json, os, pathlib, struct, sys, tempfile
sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
import importlib.util as _u
_s = _u.spec_from_file_location("frame_tune", pathlib.Path(__file__).with_name("frame_tune.py")); _m = _u.module_from_spec(_s); _s.loader.exec_module(_m); _m.install(R)
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
s7, typ, notes, n = sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3].split(",")], int(sys.argv[4])
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); img = R.Image(dk, pathlib.Path(s7).read_bytes()); m4.PARK = False
if os.environ.get("DNFW_AUDIBLE") == "1":
    import sharc_audible; sharc_audible.install(m4, leave_scaled=os.environ.get("DNFW_G12_NOT") == "1")
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); init = R.init_on(snap, mach, img, warm=True)
NOTE = 0x241298 + 0x1387C
log = []
class Log(dict):
    pass
def run(note):
    state, i7, blocks = init, m2.word_reg(init, "I7"), []
    for b in range(n):
        f = R.base_frame(sound, machines, t0=typ, trigger=False); f.sound(0, machines.get(typ, {})); f.header(R.FR.NOTE, 0, note << 8)
        if b == 1: f.trigger(0, masks=(34, 38))
        r = m4.unpack_call(state, f.to_bytes(), i7=i7); fxs = m4.fixups(); rows = []
        pre0 = fxs.pre
        ov = [r.state.uregs.copy()]
        def pre(runner, insn, rows=rows):
            u = runner.state.uregs                       # which registers the last instruction changed, and to what
            last = ov[0]
            if u is not last:
                for k in range(0, 48):
                    x = u.get(k) if hasattr(u, "get") else u[k]
                    y = last.get(k)
                    if x is not y and getattr(x, "value", None) != getattr(y, "value", None):
                        rows.append((pcs[0], k, getattr(x, "value", None)))
                ov[0] = dict(u)
            pcs[0] = runner.state.pc_sw
            return pre0(runner, insn)
        pcs = [0]; fxs.pre = pre
        res = fx.run(r, 8_000_000, fxs); state = r
        blocks.append((res[2], rows))
    return blocks
got = {}
A, B = run(notes[0]), run(notes[1])
name = lambda k: f"R{k}" if k < 16 else f"I{k - 16}" if k < 32 else f"M{k - 32}"
f32 = lambda w: struct.unpack("<f", struct.pack("<I", w))[0] if w is not None else None
for b, ((na, ra), (nb, rb)) in enumerate(zip(A, B)):
    print(f"block {b}: {na} / {nb} instructions, {len(ra)} / {len(rb)} register changes", flush=True)
    if b < n - 1: continue
    occ = [collections.defaultdict(list) for _ in range(2)]              # each place's values in order, wherever the paths part
    first = {}
    for w, rows in enumerate((ra, rb)):
        for i, (pc, k, v) in enumerate(rows):
            occ[w][(pc, k)].append(v)
            if w == 0: first.setdefault((pc, k), i)
    rows = []
    for key in occ[0].keys() & occ[1].keys():
        x, y = occ[0][key], occ[1][key]
        d = [j for j, (p, q) in enumerate(zip(x, y)) if p != q]
        if d: rows.append((first[key], key, len(d), len(x), x[d[0]], y[d[0]]))
    for at, (pc, k), d, t, x, y in sorted(rows)[:int(os.environ.get("SHOW", 90))]:
        print(f"   {pc:#x} {name(k)} {d} of {t}: {x:#x} / {y:#x}  ({f32(x):.5g} / {f32(y):.5g})" if x is not None and y is not None else f"   {pc:#x} {name(k)} {x} {y}")
    print(f"   {len(rows)} places; code addresses from {min(r[1][0] for r in rows):#x} to {max(r[1][0] for r in rows):#x}")
