"""A block that STARTS late (report 73, 2026-12-25; wip/t16 f3f1e355): what the guard gives it, and what it asks of the next block.

The guard takes the frame's length as MARK0 less the last MARK0 (guard.entry) and measures every limit from this block's own MARK0. The frame
ticks are fixed, 666,667 apart: a block that starts X late has X less before the next tick, and the block after it, started on time, has all of it.
Here one held FASCIA 2 voice (COUPLED, every colour up) plays at a steady ENTRY; block AUD_LATE starts AUD_X late (its MARK0 and its clock moved
together, as step lateguard's model: a block starts at its tick or when the one before it ended), the next on time. Printed for each block: the
PERIOD, LIMIT and HARD words the guard made, where the block ended from its own start and from its tick, and whether the voice ran.

AUD_CHAIN=1: the blocks after start late too, by as much as the one before them (with stock's tail, TAIL) ran past its tick.
AUD_TRIAL=1: what a fixed frame and this block's lateness would give, by the guard's own inputs (a harness lever, not DSP code): the last
MARK0 set one frame back on every block (the reading is always 666,667) and the lateness added to TAIL for that block (HARD and LIMIT fall by it).
AUD_STRUCK=e: the note is struck at ENTRY e (the full voice), and ENTRY rises 5,000 a block from block 6 to AUD_E (else struck at AUD_E).
AUD_RISE=n: no late block; ENTRY rises n a block from AUD_E, to find the ENTRY at which the voice is first left out (the edge).

K 1.28, TAIL 348,000, GUARD SAFE (the step's own; SETS not sent).

    AUD_E=150000 AUD_LATE=40 AUD_X=60000 DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_late_start.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import os, sys
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
E0, LATE, X = int(os.environ.get("AUD_E", 150000)), int(os.environ.get("AUD_LATE", 40)), int(os.environ.get("AUD_X", 60000))
RISE, NB = int(os.environ.get("AUD_RISE", 0)), int(os.environ.get("AUD_NB", 0))
LATES = [int(x) for x in os.environ.get("AUD_LATES", "").split(",") if x]     # lateness of blocks LATE, LATE+1, ... (else X alone)
CHAIN = os.environ.get("AUD_CHAIN") == "1"   # a later block starts when the one before it (and stock's tail) ended, if that is past its tick
TRIAL = os.environ.get("AUD_TRIAL") == "1"
TRIGS = [int(x) for x in os.environ.get("AUD_TRIGS", "").split(",") if x]     # report 74: the note struck again on these blocks (LIGHT's test, if_crowded)
INTEG = os.environ.get("AUD_INTEG") == "1"   # report 74, a harness lever: PREV set so every block's reading is P plus its own lateness (what a kept lateness would read)
GMODE = int(os.environ["AUD_GMODE"]) if "AUD_GMODE" in os.environ else None   # report 75
STRUCK = int(os.environ.get("AUD_STRUCK", 0))   # the ENTRY the note is struck at (the full voice), rising to AUD_E by 5,000 a block from block 6


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.fascia2 import bench as B2, machines as F2M
    from dnfw.fascia import bench as FB
    m2, fx, dsp = M.m2, M.fx, M.dsp
    FR, FSM, FSP = M.FR, M.FSM, M.FSP
    P, K, TAILP = 666_667, 1.28, 348_000
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    nb = NB or (LATE + 8 if not RISE else 60)
    lates = LATES or [X]

    carried = {}

    def late(b):
        forced = 0 if RISE or not LATE <= b < LATE + len(lates) else lates[b - LATE]
        return max(forced, carried.get(b, 0)) if CHAIN else forced       # (report 74: AUD_LATES and AUD_CHAIN together, the later of the two)

    def entry_of(b):
        if RISE:
            return E0 + RISE * max(0, b - 10)
        return min(E0, STRUCK + 5_000 * max(0, b - 6)) if STRUCK else E0     # (struck with room, then the frame fills, 5,000 a block)

    def frame(trig):
        f = M.base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
        f.header(FR.MACHINE, 0, FSM.TYPE)
        pan = B2.panel(BODY="COUPLED", EXCT="HAMMER", **M.F2_COLOURS)
        for c, w in B2.words(pan).items():
            f.param(0, F2M.SLOTS[c][1], w)
        f.header(FR.NOTE, 0, FB.note_word(60))
        f.header(FSP.VEL_OFFSET, 0, 100 << 8)
        if trig:
            f.trigger(0)
        return f.to_bytes()

    now, seen = {"b": 0}, {}

    def base(b):
        return (b + 1) * P + late(b)

    def clock(r):
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base(now["b"]) + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        b = now["b"]
        if GMODE is not None:                # report 75: the GUARD setting sent (0 SAFE, 2 OFF), as the ColdFire's two words
            from dnfw.sampler import machines as SMg
            m2.poke(r.state, dsp.SMP_POOL_DDR + SMg.SETS_AREA, SMg.SETS_MAGIC)
            m2.poke(r.state, dsp.SMP_POOL_DDR + SMg.SETS_AREA + 4, GMODE)
        if b:
            seen[b - 1]["end"] = ((m2.word(r.state, G.OURS_END) or 0) - seen[b - 1]["mark0"]) & 0xFFFFFFFF
            seen[b - 1].update(limit=m2.word(r.state, G.LIMIT) or 0, hard=m2.word(r.state, G.HARD) or 0, period=m2.word(r.state, G.PERIOD) or 0)
            if CHAIN and b > LATE:           # the block before ended END from its start, itself LATE after its tick; stock's tail follows
                carried[b] = max(0, seen[b - 1]["late"] + seen[b - 1]["end"] + TAILP - P)
        mark0 = (base(b) - entry_of(b)) & 0xFFFFFFFF
        # the trial: the frame's length always P (PREV set a frame back), this block's lateness added to the tail it must leave room for
        m2.poke(r.state, G.TAIL, TAILP + (late(b) if TRIAL else 0))
        if b == 0 or TRIAL:
            m2.poke(r.state, G.PREV, (mark0 - P) & 0xFFFFFFFF)
        if INTEG and b:
            m2.poke(r.state, G.PREV, (mark0 - P - late(b)) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK0, mark0)
        m2.poke(r.state, G.MARK, int(base(b) + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        seen[b] = {"mark0": mark0, "late": late(b), "entry": entry_of(b)}

    def frames(b):
        now["b"] = b
        return frame(b == 2 or b in TRIGS)
    rr = M.run_blocks(init, frames, nb, extra_hooks={dsp.PERC_SW: at_perc, **{x: clock for x in sites}})
    line = P - TAILP
    for b in range(nb):
        x = rr["fsc"][b].get(0, {}) if b < len(rr["fsc"]) else {}
        s = seen.get(b, {})
        if RISE or TRIGS or b >= LATE - 3 or b < 5:
            end = s.get("end")
            pk = M.V.peak(x["out"]) if "out" in x else None
            past = None if end is None else end + s["late"] - line
            print(f"    block {b}: late {s.get('late')} ENTRY {s.get('entry')} PERIOD {s.get('period')} LIMIT {s.get('limit')} HARD {s.get('hard')}; "
                  f"ended {end} from its start, {past} past the line of its tick ({line}); on {x.get('on')} light {x.get('light')} "
                  f"peak {None if pk is None else round(pk, 5)} first {round(float(x['out'][0]), 4) if 'out' in x else None} last {round(float(x['out'][-1]), 4) if 'out' in x else None}", flush=True)
    return {"ok": True, "checks": {"measured": True}, "numbers": {}}


M.step_jhatk = step
M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audLATE"])
