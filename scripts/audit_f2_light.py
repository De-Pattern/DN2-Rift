"""FASCIA 2's LIGHT in the walk with nothing set by the scene (report 70, 2026-12-24; fascia2.slot.crowded, the same test as guard.if_crowded).

One FASCIA 2 track (COUPLED, SPRD 90: the gate's LIGHT case), struck at block 2, ENTRY AUD_E (default 20,000: the frame before leaves our voices
about 180,000 before LIMIT), K 1.28, TAIL 348,000, GUARD SAFE. Prints, per block: what the frame before left (our end read at PERC's entry), what the
DSP holds for it before the walk (LIMIT - (OURS_END - MARK0 + PERIOD)), and the voice's `light` word. The gate's scene sets OURS_END itself before
the walk (step f2, spare=); this does not.

    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_f2_light.py --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import os, sys
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
E = int(os.environ.get("AUD_E", 20_000))


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.fascia2 import bench as B2
    m2, fx, dsp = M.m2, M.fx, M.dsp
    P, K, TAILP, nb = 666_667, 1.28, 348_000, 8
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    b_now, rows = {"b": 0}, {}

    def clock(r):
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b_now["b"] + 1) * P + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        b = b_now["b"]
        rows[b] = dict(end_prev=((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF, limit=m2.word(r.state, G.LIMIT) or 0)
        m2.poke(r.state, G.TAIL, TAILP)
        base = (b + 1) * P
        m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, 0)

    def see(r):
        lim, per, m0, oe = (m2.word(r.state, a) or 0 for a in (G.LIMIT, G.PERIOD, G.MARK0, G.OURS_END))
        rows[b_now["b"]]["dsp"] = lim - ((oe - m0 + per) & 0xFFFFFFFF)
    hooks = {dsp.PERC_SW: at_perc, dsp.SMEAR_SW: see}
    hooks.update({s_: clock for s_ in sites})
    k = B2.panel(BODY="COUPLED", SPRD=90)

    def fb(b):
        b_now["b"] = b
        return M.f2_frame(sound, machines, {0: (k, 60, 100)}, (0,) if b == 2 else ())
    rr = M.run_blocks(init, fb, nb, extra_hooks=hooks)
    for b in range(nb):
        lt = rr["fsc"][b][0].get("light") if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] else None
        print(f"    block {b}: the frame before left {rows[b]['limit'] - rows[b]['end_prev']} before LIMIT {rows[b]['limit']}; the DSP holds {rows[b].get('dsp')} before the walk; "
              f"light {lt}", flush=True)
    return {"ok": True, "checks": {"measured": True}, "numbers": {}}


M.step_jhatk = step
M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audF2L"])
