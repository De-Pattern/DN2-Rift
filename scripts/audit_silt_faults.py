"""report 101 (2027-01-01): SILT's three fixes of 0.62-t25 (f5ba25f3f: DRIP_FREE, DRIP_SOFT, MORPH_GLIDE, TREMO_BITE) attacked in the program
(silt.bench.Dsp, the program's own interpreter: no stock image, no guard, no frame clock).

  cover   how often each new branch runs in a scene, and the program against the model over it (live.py's source gets two counters, in memory only)
  poke    a non-finite or huge word forced into each of the three new state words under a held note: is the output finite, when is it the control's again
  renote  the new words across a second note: what they hold at its strike, and the first blocks' largest step against the same note on a fresh voice

    cd TREE; PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_silt_faults.py cover|poke|renote [--blocks N]
"""
import sys, importlib.util, pathlib, json
import numpy as np
args = sys.argv[1:]
what = args[0] if args else "cover"
NB = int(args[args.index("--blocks") + 1]) if "--blocks" in args else 1500
COUNT = {"drip": 0, "swap": 0, "glide": 0, "bite": 0}
src = pathlib.Path("src/dnfw/silt/live.py").read_text()
marks = (("                                j = q\n", "                                j = q; _AUD['swap'] += 1\n"),
         ("                    uu = rng2.u()\n", "                    uu = rng2.u(); _AUD['drip'] += 1\n"),
         ("                s.mo_g += (s.mo_c - s.mo_g) * F(MORPH_GLIDE)\n", "                s.mo_g += (s.mo_c - s.mo_g) * F(MORPH_GLIDE); _AUD['glide'] += 1\n"),
         ("            atk = mn(atk, F(TREMO_BITE))", "            _AUD['bite'] += 1; atk = mn(atk, F(TREMO_BITE))"))
for a, b in marks:
    assert src.count(a) == 1, a
    src = src.replace(a, b)
spec = importlib.util.spec_from_file_location("dnfw.silt.live", "src/dnfw/silt/live.py")
mod = importlib.util.module_from_spec(spec); mod._AUD = COUNT
sys.modules["dnfw.silt.live"] = mod
exec(compile(src, "src/dnfw/silt/live.py", "exec"), mod.__dict__)
import dnfw.silt; dnfw.silt.live = mod
from dnfw.silt import bench as B, program as P
from dnfw.perc import guard as GD
LV = mod; V = P.VOICE
assert B.LV is mod


def addr(dsp, name, i=0):
    return (dsp.L.state if not hasattr(dsp.L, "voice") else dsp.L.voice(0)) + 4 * (V[name] + i)


def f32(x):
    return float(np.array([x & 0xFFFFFFFF], dtype=np.uint32).view(np.float32)[0])


PANELS = {
    "FLUID default": dict(MAT="FLUID"),
    "FLUID DENS 127": dict(MAT="FLUID", DENS=127),
    "FLUID DENS 127 COHE 127 VISC 0 GRAIN 127 PRESS 127 (the test's)": dict(MAT="FLUID", DENS=127, COHE=127, VISC=0, GRAIN=127, PRESS=127),
    "FLUID DENS 127 TREMO (the test's)": dict(MAT="FLUID", DENS=127, GEST="TREMO"),
    "FLUID DENS 127 MASS-8": dict(MAT="FLUID", DENS=127, MODE="MASS-8"),
    "FLUID DENS 127 SWARM MORPH 80": dict(MAT="FLUID", DENS=127, MODE="SWARM", MORPH=80),
    "FIBER MORPH 80 (the test's)": dict(MAT="FIBER", MORPH=80),
    "FIBER MORPH 127 MASS-8": dict(MAT="FIBER", MORPH=127, MODE="MASS-8"),
    "FIBER TREMO (the test's)": dict(MAT="FIBER", GEST="TREMO"),
    "FIBER TREMO SWARM": dict(MAT="FIBER", GEST="TREMO", MODE="SWARM"),
}


def knobs(panel):
    try:
        return B.panel_knobs(**panel)
    except Exception as e:            # noqa: BLE001
        return None


if what == "cover":
    rows = []
    only = args[args.index("--only") + 1].split(";") if "--only" in args else list(PANELS)
    for name in only:
        kn = knobs(PANELS[name])
        if kn is None:
            print(f"{name}: panel refused", flush=True); continue
        for k in COUNT: COUNT[k] = 0
        ev = {4: 48.0, NB // 2: 55.0, NB // 2 + 40: 43.0}
        a, b, first = B.compare(lambda k: kn, ev, NB, offs=(NB // 2 - 20, NB - 200), vels={4: 127, NB // 2: 90, NB // 2 + 40: 60})
        row = dict(panel=name, blocks=NB, first_mismatch=first, **COUNT, peak=float(np.abs(b).max()), finite=bool(np.isfinite(a).all()))
        rows.append(row); print(json.dumps(row), flush=True)
    if "--json" in args:
        pathlib.Path(args[args.index("--json") + 1]).write_text(json.dumps(rows, indent=1))

if what == "poke":
    BAD = {"qNaN": 0x7FC00000, "+Inf": 0x7F800000, "3e38": 0x7F61B1E6, "-3e38": 0xFF61B1E6, "1e6": 0x49742400, "1200.0": 0x44960000, "1.0": 0x3F800000}
    import os
    QUICK = os.environ.get("AUD_QUICK", "")       # AUD_QUICK="mo_g,drs1": those words only, no second note
    cases = [("FLUID DENS 127", dict(MAT="FLUID", DENS=127), ("drk", "drs1", "aval")),
             ("FIBER MORPH 80", dict(MAT="FIBER", MORPH=80), ("mo_g", "mo_c"))]
    rows = []
    for pname, panel, words in cases:
        kn = B.panel_knobs(**panel)
        def run(poke=None, at=60, blocks=NB, second=None):
            dsp = B.Dsp(); out = []; tr = []
            for k in range(blocks):
                f = B.Frame(); f.silt(0, B.knobs_words(kn), 48.0, k == 5 or k == second, 127, False); f.w[GD.BLOCKS] = k + 1
                dsp.crowded(False)
                if poke and k == at:
                    dsp.mem.put(addr(dsp, poke[0]), poke[1])
                out.append(dsp.block(f, [0])[0].copy())
                tr.append(tuple(dsp.mem.get(addr(dsp, w)) for w in ("drk", "drs1", "mo_g")))
            return out, tr
        ctl, _ = run()
        cpk = max(float(np.abs(x).max()) for x in ctl)
        for w in words:
            if QUICK and w not in QUICK.split(","):
                continue
            for bn, bv in BAD.items():
                out, tr = run((w, bv))
                nonfin = [k for k, x in enumerate(out) if not np.isfinite(x).all()]
                pk = max((float(np.abs(x[np.isfinite(x)]).max()) if np.isfinite(x).any() else 0.0) for x in out[60:])
                silent_from = next((k for k in range(60, len(out)) if not any(np.any(x) for x in out[k:])), None)
                same_from = next((k for k in range(60, len(out)) if all(np.array_equal(out[j], ctl[j]) for j in range(k, len(out)))), None)
                endw = [f"{f32(x):.3g}" for x in tr[-1]]
                # a second note after the poke: does the voice play again?
                if QUICK:
                    row = dict(panel=pname, word=w, value=bn, nonfinite_blocks=len(nonfin), peak_after=pk, control_peak=cpk, silent_from=silent_from,
                               same_as_control_from=same_from, words_at_end=endw)
                    rows.append(row); print(json.dumps(row), flush=True)
                    continue
                out2, tr2 = run((w, bv), second=NB - 300)
                ctl2, _ = run(second=NB - 300)
                tail2 = max(float(np.abs(x[np.isfinite(x)]).max()) if np.isfinite(x).any() else float("nan") for x in out2[NB - 300:])
                ctail2 = max(float(np.abs(x).max()) for x in ctl2[NB - 300:])
                row = dict(panel=pname, word=w, value=bn, nonfinite_blocks=len(nonfin), first_nonfinite=nonfin[:1], peak_after=pk, control_peak=cpk,
                           silent_from=silent_from, same_as_control_from=same_from, words_at_end=endw, second_note_peak=tail2, control_second_peak=ctail2,
                           second_nonfinite=sum(1 for x in out2[NB - 300:] if not np.isfinite(x).all()))
                rows.append(row); print(json.dumps(row), flush=True)
    if "--json" in args:
        pathlib.Path(args[args.index("--json") + 1]).write_text(json.dumps(rows, indent=1))

if what == "renote":
    rows = []
    for pname, panel in (("FIBER MORPH 80", dict(MAT="FIBER", MORPH=80)), ("FIBER MORPH 127", dict(MAT="FIBER", MORPH=127)), ("FLUID DENS 127", dict(MAT="FLUID", DENS=127)),
                         ("FLUID DENS 127 MORPH 80", dict(MAT="FLUID", DENS=127, MORPH=80))):
        kn = B.panel_knobs(**panel)
        for glide in (LV.MORPH_GLIDE, 0.0):
            LV.MORPH_GLIDE_SAVED = LV.MORPH_GLIDE
            def model(first, n=400, at=200):
                v = LV.SlotVoice(0); out = []; w = []
                for k in range(n):
                    trig = (k == 4 and first) or k == at
                    out.append(np.array(v.dsp_block(kn, trig, 48.0 if k < at else 72.0, 127, k == at - 30 and first)).reshape(-1))
                    vv = v.v if hasattr(v, "v") else v
                    w.append((float(getattr(vv, "mo_g", 0)), float(getattr(vv, "mo_c", 0)), float(getattr(vv, "drk", 0)), float(getattr(vv, "drs1", 0))))
                return np.concatenate(out), w
            old = LV.MORPH_GLIDE; LV.MORPH_GLIDE = glide
            try:
                y2, w2 = model(True); y1, w1 = model(False)
            finally:
                LV.MORPH_GLIDE = old
            seg2, seg1 = y2[200 * 32:216 * 32 * 1], y1[200 * 32:216 * 32]
            d2 = np.abs(np.diff(y2.astype(np.float64), 2)); d1 = np.abs(np.diff(y1.astype(np.float64), 2))
            row = dict(panel=pname, glide=glide, words_at_second_strike_after_a_note=w2[199], on_a_fresh_voice=w1[199],
                       mo_g_first_blocks_after=[round(x[0], 2) for x in w2[200:212]], mo_g_fresh=[round(x[0], 2) for x in w1[200:212]],
                       corner_second_note=float(d2[200 * 32:260 * 32].max() / max(np.percentile(d2[200 * 32:], 99.9), 1e-9)),
                       corner_fresh=float(d1[200 * 32:260 * 32].max() / max(np.percentile(d1[200 * 32:], 99.9), 1e-9)))
            rows.append(row); print(json.dumps(row), flush=True)
    if "--json" in args:
        pathlib.Path(args[args.index("--json") + 1]).write_text(json.dumps(rows, indent=1))
