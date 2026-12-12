"""Audit of the runner's f23 step (stab/v0.57 fc38361, b2f3d5f): the same scene at the entry where the guard's test
only just lets the voice in.

The step runs a held voice whose cost jumps mid-note at three fixed entries (150,000, 250,000, 330,000 cycles of
stock work before ours) and checks that our part of every frame ends by P - TAIL. With guard.BUDGET a sounding walk
voice is let in while  now + 1.25 x WHOLE <= HARD , so the latest end is  HARD - 1.25 x X + Y  (+ what of ours runs
after the walk), X the voice's cost before the jump and Y after it. That worst case sits at one entry, which three
fixed entries only meet by chance. This script finds that entry by bisection for each machine and reports the frame's
end there, with BUDGET as the tree has it.

The scene, as f23's: one voice struck at block 1 on a light panel, the heavy panel from block JUMP on; the clock at
K cycles an instruction; a measured tail of 0.29 P poked each block. The entry is 150,000 until block RISE and E from
there (with --rest: three blocks at 440,000 first, so the voice is left out, rests REST_HOLD blocks and comes back
kept for REST_KEEP, in which guard.py's tested() asks WHOLE with no quarter; the jump falls inside those blocks)
(a strike is tested by another rule, against LIMIT with its floors, so the note must begin on a roomier frame:
stock load that rises during a held note). Nothing in the runner is changed on disk.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_f23_edge.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--k 3] [--machines SPALL,CONTOUR,ORGAN,STRATA,CONTOUR4] [--json OUT.json]
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
KS = [float(k) if "." in k else int(k) for k in opt("--k", "3").split(",")]
WANT = opt("--machines", "SPALL,CONTOUR,ORGAN,STRATA,CONTOUR4").split(",")
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
ITER = int(opt("--iter", "9"))
REST = "--rest" in args
if REST: args.remove("--rest")
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_f23_edge(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.spall import bench as SB
    from dnfw.contour import bench as CB
    from dnfw.strata import bench as STB
    P, TAILP, E0 = 666_667, 193_333, 150_000
    NB, RISE, JUMP = (60, 10, 54) if AUD_REST else (18, 4, 12)
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    organ_light = {"STOP": 4, "R16": 0, "R8": 127, "R4": 0, "CELESTE": 0, "TREM": 0}
    organ_full = {"STOP": 4, "R16": 127, "R8": 127, "R4": 127, "CELESTE": 80, "TREM": 60}
    tr = lambda b: (0,) if b == 1 else ()
    all_ = {
        "SPALL": (lambda kn, b: sp_frame(sound, machines, {0: (kn, 48.0)}, trig=tr(b)), SB.panel_knobs(), _spl_heavy()),
        "CONTOUR": (lambda kn, b: ct_frame(sound, machines, {0: (kn, 48.0)}, trig=tr(b)), CB.panel_knobs(), _ctr_heavy()),
        "CONTOUR4": (lambda kn, b: ct_frame(sound, machines, {0: (kn, 84.0)}, trig=tr(b)), CB.panel_knobs(), _ctr_heavy()),
        "ORGAN": (lambda kn, b: og_frame(sound, machines, {0: (kn, 60.0)}, trig=tr(b)), organ_light, organ_full),
        "STRATA": (lambda kn, b: st_frame(sound, machines, {0: (kn, 48.0)}, trig=tr(b)), STB.panel_knobs(), _str_heavy()),
    }
    res = {}
    for K in AUD_KS:
        for name in AUD_WANT:
            mk, light, heavy = all_[name]

            def run(E, K=K, mk=mk, light=light, heavy=heavy):
                b_now = {"b": 0}
                rows = []

                def ent(b):
                    if AUD_REST and RISE <= b < RISE + 3:
                        return 440_000                       # three blocks with no room: the voice is left out and rests
                    return E0 if b < RISE else E

                def clock(r):
                    base = (b_now["b"] + 1) * P
                    r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

                def at_perc(r):
                    b = b_now["b"]
                    if b > 0:
                        rows.append({"b": b - 1,
                                     "end": (m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF,
                                     "cost": (m2.word(r.state, FSC_L.cost) or 0) & G.COST_MASK,
                                     "whole": (m2.word(r.state, FSC_L.cost + G.WHOLE_OFF) or 0) & G.COST_MASK,
                                     "hard": m2.word(r.state, G.HARD), "limit": m2.word(r.state, G.LIMIT),
                                     "skips": m2.word(r.state, G.SKIPS), "kills": m2.word(r.state, G.KILLS)})
                    m2.poke(r.state, G.TAIL, TAILP)
                    base = (b + 1) * P
                    m2.poke(r.state, G.MARK0, int(base - ent(b)) & 0xFFFFFFFF)
                    m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
                    m2.poke(r.state, sets, SMg.SETS_MAGIC)
                    m2.poke(r.state, sets + 4, 0)            # SAFE
                hooks = {dsp.PERC_SW: at_perc}
                hooks.update({s_: clock for s_ in sites})

                def fb(b):
                    b_now["b"] = b
                    return mk(heavy if b >= JUMP else light, b)
                rr = run_blocks(init, fb, NB, extra_hooks=hooks)
                rr.pop("state", None)
                by = {r_["b"]: r_ for r_ in rows}
                for r_ in rows:
                    r_["end"] = r_["end"] - (1 << 32) if r_["end"] >> 31 else r_["end"]
                    r_["skipped"] = r_["b"] > 0 and r_["skips"] != by.get(r_["b"] - 1, {"skips": r_["skips"]})["skips"]
                return rr["ok"], by

            ok0, base_rows = run(E0)
            X = base_rows[JUMP - 1]["whole"]
            Y = max(base_rows[b]["cost"] for b in range(JUMP, NB - 1) if b in base_rows)
            YJ = base_rows[JUMP]["cost"]
            hard = base_rows[JUMP]["hard"]
            after_walk = base_rows[JUMP]["end"]              # at E0: the frame's end on the jump block
            lo, hi = E0, 440_000                              # lo: the voice runs on the jump block; hi: it does not
            worst = {"end": base_rows[JUMP]["end"], "E": E0}
            trail = []
            for _ in range(AUD_ITER):
                mid = (lo + hi) // 2
                okm, rows = run(mid)
                ran = not rows[JUMP]["skipped"] and rows[JUMP]["cost"] > (X + YJ) // 2
                ran_before = not rows[JUMP - 1]["skipped"]
                e = rows[JUMP]["end"]
                trail.append({"E": mid, "ran at the jump": ran, "ran the block before": ran_before, "end": e,
                              "ends": [rows[b]["end"] for b in range(JUMP - 2, min(NB - 1, JUMP + 4))],
                              "skipped": "".join("s" if rows[b]["skipped"] else "." for b in sorted(rows))})
                print(f"    edge {name} K {K} E {mid}: ran at the jump {ran}, end {e} (P - TAIL {P - TAILP}, HARD {hard})", flush=True)
                if ran:
                    lo = mid
                    if e > worst["end"]:
                        worst = {"end": e, "E": mid}
                else:
                    hi = mid
            row = {"X (WHOLE before the jump)": X, "Y at the jump": YJ, "Y worst after": Y, "HARD": hard,
                   "LIMIT": base_rows[JUMP]["limit"], "P - TAIL": P - TAILP,
                   "latest entry that lets it in": lo, "first found that does not": hi,
                   "worst end": worst["end"], "over P - TAIL by": worst["end"] - (P - TAILP),
                   "over HARD by": worst["end"] - hard, "Y - 1.25 X": YJ - (X + X // 4), "trail": trail,
                   "BUDGET": bool(G.BUDGET), "rest first": bool(AUD_REST),
                   "skipped, the run at 150,000": "".join("s" if base_rows[b]["skipped"] else "." for b in sorted(base_rows))}
            res[f"{name} K {K}"] = row
            print(f"    EDGE {name} K {K}: X {X}, Y {YJ} (later {Y}), Y - 1.25X {row['Y - 1.25 X']}; latest entry {lo}; "
                  f"worst end {worst['end']} = P - TAIL {row['over P - TAIL by']:+d}, HARD {row['over HARD by']:+d}", flush=True)
    AUD_RES.update(res)
    ok = all(v["over P - TAIL by"] <= 0 for v in res.values())
    return {"ok": ok, "checks": {f"{k}: our part ends by P - TAIL at the latest entry that lets the voice in (worst {v['worst end']})": v["over P - TAIL by"] <= 0 for k, v in res.items()}, "numbers": res}
'''
RES = {}
M.AUD_KS, M.AUD_WANT, M.AUD_ITER, M.AUD_RES, M.AUD_REST = KS, WANT, ITER, RES, REST
exec(compile(SRC, "step_f23_edge", "exec"), M.__dict__)
M.step_f23 = M.step_f23_edge
rc = M.main(args + ["--steps", "f23", "--no-selmap", "--tag", "audF23"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(RES, indent=1, default=str))
sys.exit(rc)
