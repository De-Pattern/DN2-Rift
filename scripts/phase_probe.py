"""Do these words move with the note's pitch? One voice, one long note, each word printed per block.
    PROOF_RUNNER=... pypy scripts/phase_probe.py SECTION7 TYPE NOTE[,NOTE] ADDR[,ADDR..] [BLOCKS] [slot=value,..]"""
import os, pathlib, struct, sys, tempfile
sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
import importlib.util as _u; _s = _u.spec_from_file_location("frame_tune", pathlib.Path(__file__).with_name("frame_tune.py")); _m = _u.module_from_spec(_s); _s.loader.exec_module(_m); _m.install(R)
s7, typ, notes, at = sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3].split(",")], [int(x, 0) for x in sys.argv[4].split(",")]
n = int(sys.argv[5]) if len(sys.argv) > 5 else 10
sets = {int(k): int(v, 0) for k, v in (x.split("=") for x in sys.argv[6].split(","))} if len(sys.argv) > 6 else {}
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); img = R.Image(dk, pathlib.Path(s7).read_bytes()); m4.PARK = os.environ.get('PARK') == '1'
if os.environ.get("DNFW_AUDIBLE") == "1":
    import sharc_audible; sharc_audible.install(m4, leave_scaled=os.environ.get("DNFW_G12_NOT") == "1")
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); init = R.init_on(snap, mach, img, warm=True)
STRIKES = [int(x) for x in os.environ.get("STRIKES", "1").split(",")]
OFFS = [int(x) for x in os.environ.get("OFFS", "").split(",") if x]
kids = []
for note in notes:
    pid = os.fork()
    if pid: kids.append(pid); continue
    state, i7, out = init, m2.word_reg(init, "I7"), []
    for b in range(n):
        f = R.base_frame(sound, machines, t0=typ, trigger=False); f.sound(0, {**machines.get(typ, {}), **sets}); f.header(R.FR.NOTE, 0, note << 8)
        if b in STRIKES: f.trigger(0, masks=(34, 38))
        if b in OFFS: f.trigger(0, masks=(36, 40))
        if os.environ.get('REL'): f.param(0, 85, int(os.environ['REL'], 0))
        r = m4.unpack_call(state, f.to_bytes(), i7=i7); fx.run(r, 8_000_000, m4.fixups()); state = r
        out.append([m2.word(r.state, a) or 0 for a in at])
    txt = f"note {note}\n"
    for k, a in enumerate(at):
        v = [o[k] for o in out]
        txt += f"  {a:#x}: " + " ".join(f"{x:#010x}" for x in v) + "\n     steps: " + " ".join(str((y - x + (1 << 31)) % (1 << 32) - (1 << 31)) for x, y in zip(v, v[1:])) + "\n"
    print(txt, flush=True); os._exit(0)
for k in kids: os.waitpid(k, 0)
