"""What a struck sample voice costs against what SMP_FIT asks of it (report 77, 2026-12-26; wip/smp 0cb89f57).

Since 993ac225 / 8ccd79d6 a struck sample is asked SMP_FLOOR (30,000) against max(HARD, LIMIT), on GUARD OFF it may begin until 30,000
before HARD, and the voice has no deadline check of its own: a strike dearer than 30,000 ends that much past HARD. Step smpfull holds
"the dearest block under what is asked" on the runner's instruction clock (K x instructions) for ONESHOT, GRID and REPITCH at TUNE 0.
Here one sample track, three notes (blocks 6, 20, 34: the second and third over the sounding one), and for every block: heard or not,
the slot's cost word, where our part ended, and the block's instructions, L2 and DDR accesses.

AUD_MACH   ONESHOT (default), WERP, STRETCH, REPITCH, GRID, SLICE
AUD_WORDS  record=value,... over smp_words' defaults (238 TUNE 60 = 0; 256 SAMP; 240 BARS; 257 LOOP/SLICE; 254 PLAY ...)
AUD_E      ENTRY (default 150000); AUD_GMODE 0 SAFE (default), 2 OFF
AUD_MEM=1  the clock the guard reads counts the slow memory as rprof's model does: K x (instructions + 0.95 x (4 L2 + 10 DDR)),
           the runner's own hooks' reads left out. Without it: K x instructions (the gate scenes' clock).
AUD_POKE   block:value: the slot's cost word (guard.COST_SMP, slot 0) set to VALUE before our part of BLOCK (the poke test: does it fall?)
AUD_AT     block:record=value,...: from BLOCK on the record holds VALUE (a knob moved under a sounding note; report 96)
AUD_TIGHT  E2:from:to: blocks FROM to TO-1 have ENTRY E2 (the frame filling under a note, as smpfull's tight=)
AUD_HITS   the trigger blocks (default 6,20,34); AUD_NB blocks (default 44)

K 1.28, TAIL 348,000.

    AUD_MACH=ONESHOT AUD_MEM=1 DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_smp_cost.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import os, sys
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
MACH = os.environ.get("AUD_MACH", "ONESHOT")
WORDS = {int(a): int(b) for a, b in (x.split("=") for x in os.environ.get("AUD_WORDS", "").split(",") if x)}
E = int(os.environ.get("AUD_E", 150000))
GMODE = int(os.environ.get("AUD_GMODE", 0))
MEM = os.environ.get("AUD_MEM") == "1"
HITS = tuple(int(x) for x in os.environ.get("AUD_HITS", "6,20,34").split(","))
NB = int(os.environ.get("AUD_NB", 44))
POKE = {int(a): int(b) for a, b in (x.split(":") for x in os.environ.get("AUD_POKE", "").split(",") if x)}
TIGHT = [int(x) for x in os.environ.get("AUD_TIGHT", "").split(":") if x]      # E2:from:to: the ENTRY of blocks from..to-1
AT = [(int(a), int(b), int(c)) for a, b, c in (x.replace("=", ":").split(":") for x in os.environ.get("AUD_AT", "").split(",") if x)]


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg, program as SPg
    m2, fx, dsp = M.m2, M.fx, M.dsp
    P, K, TAILP = 666_667, 1.28, 348_000
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    counts, undo = M._count_memory()
    now, rows = {"b": 0}, {}

    def t(r):
        n = getattr(r, "steps_n", 0)
        if MEM:
            n = n + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"])
        return K * n

    def clock(r):
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((now["b"] + 1) * P + t(r)) & 0xFFFFFFFF)

    def at_perc(r):
        b = now["b"]
        if b:
            rows[b - 1].update(end=(m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF,
                               cost=m2.word(r.state, G.COST_SMP) or 0, hard=m2.word(r.state, G.HARD) or 0,
                               limit=m2.word(r.state, G.LIMIT) or 0,
                               start=((m2.word(r.state, G.START) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF,
                               skips=m2.word(r.state, G.SKIPS) or 0)
        base = (b + 1) * P
        m2.poke(r.state, G.TAIL, TAILP)
        m2.poke(r.state, G.MARK0, (base - (TIGHT[0] if TIGHT and TIGHT[1] <= b < TIGHT[2] else E)) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + t(r)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, GMODE)
        if b in POKE:
            m2.poke(r.state, G.COST_SMP, POKE[b])
        rows[b] = {"pre": (getattr(r, "steps_n", 0), counts["L2"], counts["DDR"])}

    def fb(b):
        if b:
            rows[b - 1]["tot"] = (None, counts["L2"], counts["DDR"])
        now["b"] = b
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        counts["on"] = True
        f = M.base_frame(sound, machines, t0=SMg.TYPE_OF[MACH], overrides=M.smp_words({**WORDS, **{r: x for bb, r, x in AT if b >= bb}}), trigger=b in HITS)
        f.put(M.SP.TEMPO_OFFSET, 120 * 120)
        return f.to_bytes()
    try:
        rr = M.run_blocks(init, fb, NB, extra_hooks={dsp.PERC_SW: at_perc, **{s_: clock for s_ in sites}})
    finally:
        counts["on"] = False
        undo()
    pk = [max(abs(float(v)) for v in blk[0]) for blk in rr["buffers"]]
    line = P - TAILP
    print(f"    audSMP {MACH} words {WORDS} ENTRY {E} GUARD {'OFF' if GMODE == 2 else 'SAFE' if GMODE == 0 else GMODE} clock "
          f"{'K x (instr + mem)' if MEM else 'K x instr'}; asked on a strike {SPg.SMP_FLOOR}; line {line}; ok {rr['ok']}", flush=True)
    for b in range(NB - 1):
        s = rows.get(b, {})
        if "end" not in s:
            continue
        tot = s.get("tot", (None, None, None))
        print(f"    block {b}{' TRIG' if b in HITS else ''}: heard {pk[b] > 3e-3} peak {pk[b]:.4f} cost {s['cost']} start {s['start']} skips {s['skips']} end {s['end']} "
              f"({s['end'] - line} past the line; HARD {s['hard']} LIMIT {s['limit']}); the block's L2 {tot[1]} DDR {tot[2]} (before our part: {s['pre']})",
              flush=True)
    costs = [rows[b]["cost"] for b in rows if "cost" in rows[b]]
    print(f"    audSMP dearest cost {max(costs)}; worst end {max(rows[b]['end'] for b in rows if 'end' in rows[b])}", flush=True)
    return {"ok": True, "checks": {"measured": True}, "numbers": {}}


M.step_jhatk = step
M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audSMP"])
