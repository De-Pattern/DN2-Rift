"""SILT's LIGHT (0.62-t15: silt.program.LIGHT, guard.if_crowded, latched at the strike), report 70, 2026-12-24.

if_crowded reads what the LAST frame left before LIMIT, and that frame holds this slot's own sounding note. So on one track played as a line:
a full note crowds the frame, the next note is LIGHT, the LIGHT note leaves room, the next is full again. This plays that line.

One SILT track, held notes struck every AUD_STEP blocks (default 12), AUD_N notes; ENTRY constant (AUD_E; "auto": phase 1 measures the full
and the LIGHT note's cost and puts ENTRY halfway between the two edges). K 1.28, TAIL 348,000, GUARD SAFE (AUD_GMODE=2: OFF).
AUD_PANEL: mass (MODE MASS, QUAL DEEP, VOICES 127; default) or solo (the default panel).
AUD_OWN=1: the trial (0 DSP bytes written; a hook): the crowded test made as if this slot's own last cost were not in the last frame and a full
note's (AUD_FULL, cycles) were, by moving OURS_END for the strike block alone.

    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_silt_light.py --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import json, os, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
OUT = opt("--json", "")
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
GMODE = int(os.environ.get("AUD_GMODE", 0))
TAILP = int(os.environ.get("AUD_TAIL", 348_000))
K = float(os.environ.get("AUD_K", 1.28))
STEP = int(os.environ.get("AUD_STEP", 12))
N = int(os.environ.get("AUD_N", 6))
EARG = os.environ.get("AUD_E", "auto")
PANEL = os.environ.get("AUD_PANEL", "mass")
OWN = os.environ.get("AUD_OWN") == "1"
WARM = int(os.environ.get("AUD_WARM", 28))        # SILT sounds only once its tables are whole (about 25 blocks from the runner's start)
FORCE = int(os.environ["AUD_FORCE"]) if "AUD_FORCE" in os.environ else None
SEE = True
FIX = os.environ.get("AUD_FIX", "")
RES = {}


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.silt import bench as SLB
    m2, fx, dsp, V = M.m2, M.fx, M.dsp, M.V
    P = 666_667
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kn = SLB.panel_knobs(MODE="MASS", QUAL="DEEP", VOICES=127) if PANEL == "mass" else SLB.panel_knobs()
    notes = (55.0, 57.0, 59.0, 60.0, 62.0, 64.0, 65.0, 67.0)

    def run(nb, hits, e_of, own=None):
        b_now = {"b": 0}
        rows = {}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            b = b_now["b"]
            end_prev = ((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF
            rows[b] = dict(end_prev=end_prev, limit=m2.word(r.state, G.LIMIT) or 0, cost_prev=(m2.word(r.state, M.FSC_L.cost) or 0) & G.COST_MASK,
                           skips=m2.word(r.state, G.SKIPS) or 0, kills=m2.word(r.state, G.KILLS) or 0)
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b + 1) * P
            if own is not None and b in hits and b > hits[0]:
                # the trial: the last frame as if this slot's own note had cost a full note's (OURS_END moved by the difference)
                oe = m2.word(r.state, G.OURS_END) or 0
                m2.poke(r.state, G.OURS_END, (oe - rows[b]["cost_prev"] + own) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK0, (base - e_of(b)) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, GMODE)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})
        if FORCE is not None:                     # the gate's own way (step f2's "LIGHT when the frame before left little"): OURS_END set before the walk

            def force(r):
                lim, per, m0 = (m2.word(r.state, a) or 0 for a in (G.LIMIT, G.PERIOD, G.MARK0))
                rows[b_now["b"]]["seen_at_walk"] = (lim, per, (m0 - (m2.word(r.state, G.OURS_END) or 0)) & 0xFFFFFFFF)
                m2.poke(r.state, G.OURS_END, (m0 - per + lim - FORCE) & 0xFFFFFFFF)
            hooks[dsp.SMEAR_SW] = force
        elif FIX:                                   # trial (hooks only, 0 DSP bytes written): the walk sees the LAST frame's end, as if_crowded means to
            def fix(r):                               # A: as it was; A2: this slot's own last cost taken out and a full note's (AUD_FULL) put in
                b = b_now["b"]
                lim, per, m0 = (m2.word(r.state, a) or 0 for a in (G.LIMIT, G.PERIOD, G.MARK0))
                end = rows[b]["end_prev"]
                if FIX == "A2" and rows[b]["cost_prev"] > 8000:
                    end = end - rows[b]["cost_prev"] + int(os.environ.get("AUD_FULL", 41_800))
                rows[b]["spare_at_walk"], rows[b]["period"] = lim - end, per
                m2.poke(r.state, G.OURS_END, (m0 - per + end) & 0xFFFFFFFF)
            hooks[dsp.SMEAR_SW] = fix
        elif SEE:
            def see(r):
                lim, per, m0, oe = (m2.word(r.state, a) or 0 for a in (G.LIMIT, G.PERIOD, G.MARK0, G.OURS_END))
                rows[b_now["b"]]["spare_at_walk"] = lim - ((oe - m0 + per) & 0xFFFFFFFF)
                rows[b_now["b"]]["period"] = per
            hooks[dsp.SMEAR_SW] = see

        def fb(b):
            b_now["b"] = b
            n = notes[sum(1 for h in hits if h <= b) - 1 if b >= hits[0] else 0]
            return M.sl_frame(sound, machines, {0: (kn, n, 110)}, trig=(0,) if b in hits else ())
        rr = M.run_blocks(init, fb, nb, extra_hooks=hooks)
        pk = [(V.peak(rr["fsc"][b][0]["out"]) if (b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b]) else 0.0) for b in range(nb)]
        return rows, pk, rr["ok"]

    def note_rows(rows, hits, nb, tag):
        out = []
        for i, h in enumerate(hits):
            last = min(h + STEP, nb) - 1
            ends = [rows[b + 1]["end_prev"] for b in range(h + 3, last) if b + 1 in rows]
            costs = [rows[b + 1]["cost_prev"] for b in range(h + 3, last) if b + 1 in rows]
            spare = rows[h]["limit"] - rows[h]["end_prev"]
            if "spare_at_walk" in rows[h]:
                print(f"      (as the DSP holds it before the walk on block {h}: LIMIT - (OURS_END - MARK0 + PERIOD) = {rows[h]['spare_at_walk']}, PERIOD {rows[h]['period']})", flush=True)
            row = dict(hit=h, spare_before=spare, spare_at_walk=rows[h].get("spare_at_walk"), limit=rows[h]["limit"], end_mean=round(sum(ends) / max(len(ends), 1)), cost_mean=round(sum(costs) / max(len(costs), 1)),
                       cost_max=max(costs, default=0), strike_end=rows[h + 1]["end_prev"] if h + 1 in rows else None)
            out.append(row)
            print(f"    {tag} note {i + 1} at block {h}: the frame before left {spare} before LIMIT {row['limit']} ({'crowded' if spare < G.LIGHT_SPARE else 'room'}); "
                  f"its blocks: cost word mean {row['cost_mean']} max {row['cost_max']}, our end mean {row['end_mean']}; strike block's end {row['strike_end']}", flush=True)
        return out

    # phase 1: a full note (room), then one struck after a crowded frame (ENTRY raised for the block before it alone would move PERIOD: instead the whole
    # second half runs at a high ENTRY until the strike, then back)
    if EARG == "auto":
        hits = (WARM + 2, WARM + 2 + STEP)
        rows, pk, ok = run(WARM + 2 + 2 * STEP, hits, lambda b: 20_000)
        a = note_rows(rows, hits, WARM + 2 + 2 * STEP, "phase 1 (ENTRY 20,000)")
        lim = a[0]["limit"]
        full = a[0]["end_mean"] - 20_000
        # a crowded strike: ENTRY for the whole run so that the full note leaves 30,000
        e2 = lim - 30_000 - full
        rows, pk, ok = run(WARM + 2 + 2 * STEP, hits, lambda b: e2)
        b_ = note_rows(rows, hits, WARM + 2 + 2 * STEP, f"phase 1 (ENTRY {e2}: the full note leaves 30,000)")
        light = b_[1]["end_mean"] - e2
        print(f"  our end less ENTRY: a full note {full}, a LIGHT note {light} (K {K}); LIMIT {lim}; LIGHT_SPARE {G.LIGHT_SPARE}", flush=True)
        RES["phase1"] = dict(full=full, light=light, limit=lim, rows=[a, b_])
        E = lim - G.LIGHT_SPARE - (full + light) // 2
    else:
        E = int(EARG); full = int(os.environ.get("AUD_FULL", 0))
    hits = tuple(WARM + 2 + STEP * i for i in range(N))
    nb = WARM + 2 + STEP * N
    rows, pk, ok = run(nb, hits, lambda b: E, own=(int(os.environ.get("AUD_FULL", full)) if OWN else None))
    c = note_rows(rows, hits, nb, f"the line (ENTRY {E}{', trial OWN' if OWN else ''})")
    RES["line"] = dict(E=E, own=OWN, ok=bool(ok), rows=c, skips=rows[nb - 1]["skips"], kills=rows[nb - 1]["kills"], peaks=pk)
    print(f"  the line: returns {ok}; skips {rows[nb - 1]['skips']}, kills {rows[nb - 1]['kills']}", flush=True)
    return {"ok": True, "checks": {"measured": True}, "numbers": RES}


M.step_jhatk = step
rc = M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audSLIGHT"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(RES, indent=1))
