"""The Stability Auditor (report 75, 2026-12-25; wip/t16 d0b206af): the runner's flock with the twelfth note on a KEEPING machine.

flock (the owner's order of 2026-12-25, guard.LOCK_ORDER) strikes a twelfth vibraphone over eleven ringing ones. A FASCIA strike is walked
first on its strike block and runs. JUNCTION and SILT are the two machines whose refused strike is KEPT and struck again on later blocks,
and a kept strike keeps the age of the block it was first struck on (perc.program, "unkept"): from the second block on it is an aged
voice, and with LOCK_ORDER an aged held voice on an UNLOCKED track is walked after every held locked one. Here track 11 is JUNCTION (AUD_KIND:
HAT, CLAP, KICK, ...) or SILT (AUD_KIND=SILT), struck at block 26 with the frame short from block 25 (flock's own shape), and the locks
are AUD_LOCKS (hex; bit t = track t + 1 locked). Printed: track 11's blocks heard, the first block its strike is heard, who is silent at
the end, the worst end against P - TAIL.

K 1.3, TAIL 328,000 (flock's own), GUARD AUD_GMODE (0 SAFE, 2 OFF).

    AUD_KIND=HAT AUD_E=196000 AUD_LOCKS=7ff DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_flock_kept.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import os, sys
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
KIND = os.environ.get("AUD_KIND", "HAT")
ES = [int(x) for x in os.environ.get("AUD_E", "196000").split(",")]
LOCKS = [int(x, 16) for x in os.environ.get("AUD_LOCKS", "0,7ff,fff").split(",")]
GMODE = int(os.environ.get("AUD_GMODE", 0))
NB = int(os.environ.get("AUD_NB", 60))
SHOW = [int(x) for x in os.environ.get("AUD_SHOW", "0,1,2,10").split(",") if x]     # these tracks' blocks heard, too (0-based)
STRIKE = int(os.environ.get("AUD_STRIKE", 26))


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    m2, fx, dsp, V = M.m2, M.fx, M.dsp, M.V
    P, K, TAILP, N = 666_667, 1.3, 328_000, 12
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    vib = M.fsc_audition()["03_vibraphone"][0]
    if KIND == "VIB":                            # flock's own twelfth note (FASCIA: a strike is not kept)
        kn = None
    elif KIND == "SILT":
        from dnfw.silt import bench as SB
        kn = SB.panel_knobs()
    else:
        from dnfw.junction import bench as DB
        kn = DB.panel_knobs(KIND)

    def run(E, locks):
        b_now, ends, kept = {"b": 0}, [], []

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            if b_now["b"] > 0:
                ends.append((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF)
            kept.append(m2.word(r.state, G.KEPT_NOW) or 0)
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - (60_000 if b_now["b"] < STRIKE - 1 else E)) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, GMODE | locks << 16)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            fas = {t: (vib, 50.0 + 2 * t, 1.0) for t in range(N - 1)}
            trig = (b // 2 - 1,) if b in range(2, 24, 2) else (N - 1,) if b == STRIKE else ()
            if KIND == "VIB":
                return M.fsc_frame(sound, machines, {**fas, N - 1: (vib, 50.0 + 2 * (N - 1), 1.0)}, trig=trig)
            if KIND == "SILT":
                return M.sl_frame(sound, machines, {N - 1: (kn, 55.0, 127)}, trig=trig, fascias=fas)
            return M.dd_frame(sound, machines, {N - 1: (kn, 55.0)}, trig=trig, fascias=fas)
        rr = M.run_blocks(init, fb, NB, extra_hooks=hooks)
        rr.pop("state", None)

        def pk(b, t):
            return V.peak(rr["fsc"][b][t]["out"]) if b < len(rr.get("fsc", [])) and t in rr["fsc"][b] else 0.0
        line = "".join("h" if pk(b, N - 1) > 1e-5 else "." for b in range(NB))
        first = next((b for b in range(STRIKE, NB) if pk(b, N - 1) > 1e-5), None)
        gone = [t for t in range(N) if not any(pk(b, t) > 1e-5 for b in range(NB - 8, NB))]
        keptb = [b - 1 for b, w in enumerate(kept) if b > STRIKE and w >> (N - 1) & 1]
        for t in SHOW:
            print(f"      track {t + 1:2d} " + "".join("h" if pk(b, t) > 1e-5 else "." for b in range(NB)), flush=True)
        print(f"    {KIND} gmode {GMODE} ENTRY {E} locks {locks:03x}: track 12 {line}  first heard {first} (struck {STRIKE}); kept on blocks {keptb[:12]}"
              f"; silent at the end {gone}; worst end {max(ends)} (line {P - TAILP}) ok {rr['ok']}", flush=True)
    for E in ES:
        for lk in LOCKS:
            run(E, lk)
    return {"ok": True, "checks": {}}


M.step_jhatk = step
M.main(sys.argv[1:] + ["--steps", "jhatk", "--no-selmap", "--tag", "audFLOCK"])
