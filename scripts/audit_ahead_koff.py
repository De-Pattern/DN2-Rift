"""Audit of a kept note-off under render ahead (arch/ahead; guard.keep_triggers' KEPT_OFF, v0.52's N-B1 and K-B1):
the runner's koff scene (one SILT voice bowed on track 0 from block 2; a note-off on a block the guard leaves out; a
new note soon after), with the busy frames, the note-off's block and the new note's block given. v0.52's rule: a
note-off kept from a left-out block goes to the next frame, unless that frame strikes the slot (a note wins). With
render ahead the left-out block is the slot's DUE block (frame m - L), and "the next frame" is the live one, m + 1:
a note struck in frames m - L + 1 .. m is already in the slot's history, so the old note's note-off lands after it.
Nothing in the DSP code is changed; it runs on whatever tree --repo names.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_ahead_koff.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--busy 50,51,52] [--k 40] [--off 50] [--note 51] [--nb 120] [--gmode 0] [--json OUT.json]

--busy  the frames whose clock runs --k times as fast (every admission test fails there: the scene's own way of
        leaving a block out; GUARD --gmode, 0 SAFE the default). --note -1: no new note (the control: the bow stops).
Prints the track's peak a block and three levels: bowed (blocks 40 to 49), the least through 80 to 110, the most
through 100 to 110, as the runner's koff does.
"""
import json, sys, pathlib
args = sys.argv[1:]


def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default


A = dict(busy=[int(x) for x in opt("--busy", "50,51,52").split(",") if x], K=float(opt("--k", "40")), off=int(opt("--off", "50")),
         note=int(opt("--note", "51")), nb=int(opt("--nb", "120")), gmode=int(opt("--gmode", "0")))
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_koff(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.silt import bench as SIB
    from dnfw.fascia import ahead as AHm
    a = AUD
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    sil = SIB.panel_knobs()
    nb = a["nb"]
    b_now = {"b": 0}
    rows = {}

    def kof(b):
        return a["K"] if b in a["busy"] else 1

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        b = b_now["b"]
        base = (b + 1) * P
        rows[b] = {"skips": m2.word(r.state, G.SKIPS), "kept_off": m2.word(r.state, G.KEPT_OFF), "kept": m2.word(r.state, G.KEPT),
                   "drops": m2.word(r.state, G.DROPS), "C": m2.word(r.state, AHm.C) if AHm.AHEAD_L else None}
        m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + kof(b) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, a["gmode"])
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})

    def fb(b):
        b_now["b"] = b
        trig = [0] if b == 2 or b == a["note"] else []
        return st_frame(sound, machines, {}, trig=trig, offs=[0] if b == a["off"] else [], silts={0: (sil, 50.0)})
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    rr.pop("state", None)
    pk = [fsc_peak(rr, b, 0) for b in range(nb)]
    lv = (max(pk[40:50]), min(pk[80:110]), max(pk[100:110]))
    print(f"    koff audit L {AHm.AHEAD_L} GUARD {('SAFE', 'LOOSE', 'OFF')[a['gmode']]} busy {a['busy']} at K {a['K']}, note-off at {a['off']}, new note at {a['note']}: "
          f"ok={rr['ok']} bowed {lv[0]:.4f}, least 80..110 {lv[1]:.4f}, most 100..110 {lv[2]:.4f}", flush=True)
    lo, hi = max(0, a["off"] - 4), min(nb, a["off"] + 24)
    print("      peaks " + f"{lo}..{hi - 1}: " + " ".join(f"{x:.3f}" for x in pk[lo:hi]), flush=True)
    for b in range(lo, min(hi, a["off"] + 10)):
        r_ = rows.get(b, {})
        print(f"      frame {b}: at its start skips {r_.get('skips')} KEPT {r_.get('kept'):#x} KEPT_OFF {r_.get('kept_off'):#x} drops {r_.get('drops')} C[0] {r_.get('C')}", flush=True)
    AUD_RES.update({"L": AHm.AHEAD_L, "levels": lv, "peaks": pk, "rows": rows})
    return {"ok": True, "checks": {}, "numbers": {"levels": list(lv)}}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_koff", "exec"), M.__dict__)
M.step_koff = M.step_aud_koff
rc = M.main(args + ["--steps", "koff", "--no-selmap", "--tag", "audKOFF"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
