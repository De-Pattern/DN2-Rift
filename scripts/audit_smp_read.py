"""The sample reader a block at a time (wip/smpread 925bc7b8: READ_BLOCK, READ_RAMPS, stretch_block, REST_FAST, SMP_SLOW, guard.around's SOUNDS),
report 92, 2026-12-29. audit_smp_cost.py's scene (one sample track on slot 0, smpfull's frame) with:

AUD_UNIT=A,F  the unit's memory on the clock the guard reads, as lsoak's LSOAK_MEM: K x instructions + A a DDR access + F a line fill of a data
              cache of 128 sets x 2 ways x 64 bytes, cold at our entry of each block (34,160: the fit to the owner's photos of 0.62-t18; a fit, no proof)
AUD_EAT       block:ENTRY,...: the ENTRY from that block on (a frame that gets tight under a ringing note)
AUD_AT        block:record=value;block:record=value: a knob moved from that block on (254 PLAY, 238 TUNE, 256 SAMP, 257 LOOP, ...)
and per block: the DSP's output against the host model (bit for bit, the runner's own compare), DDR accesses and line fills.

Everything else as audit_smp_cost.py: AUD_MACH, AUD_WORDS, AUD_E, AUD_GMODE (0 SAFE, 2 OFF), AUD_MEM, AUD_POKE, AUD_HITS, AUD_NB. K 1.28, TAIL 348,000.
ENTRY here is what is poked into MARK0; the block's stock instructions before our part come on top (the tool prints each voice's real start).

    AUD_UNIT=34,160 DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_smp_read.py \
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
UNIT = [float(x) for x in os.environ["AUD_UNIT"].split(",")] if os.environ.get("AUD_UNIT") else None
AT = [(int(x.split(":")[0]), int(x.split(":")[1].split("=")[0]), int(x.split("=")[1])) for x in os.environ.get("AUD_AT", "").split(";") if x]
EAT = sorted((int(a), int(b)) for a, b in (x.split(":") for x in os.environ.get("AUD_EAT", "").split(",") if x))
POKE = {int(a): int(b) for a, b in (x.split(":") for x in os.environ.get("AUD_POKE", "").split(",") if x)}


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg, program as SPg
    m2, fx, dsp = M.m2, M.fx, M.dsp
    P, K, TAILP = 666_667, 1.28, 348_000
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    counts, undo = M._count_memory()
    now, rows = {"b": 0}, {}
    cs = {"sets": {}, "fills": 0}

    def csim(a):
        if a < 0x80000000:
            return
        ln = a >> 6
        ws = cs["sets"].setdefault(ln % 128, [])
        if ln in ws:
            ws.remove(ln)
        else:
            cs["fills"] += 1
        ws.append(ln)
        if len(ws) > 2:
            ws.pop(0)
    if UNIT:
        counts["csim"] = csim

    def t(r):
        n = getattr(r, "steps_n", 0)
        if UNIT:
            return K * n + UNIT[0] * (counts["DDR"] - now.get("d0", 0)) + UNIT[1] * cs["fills"]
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
        cs["sets"], cs["fills"], now["d0"] = {}, 0, counts["DDR"]          # (cold at our entry)
        m2.poke(r.state, G.TAIL, TAILP)
        e_ = E
        for b0, e1 in EAT:
            if b >= b0:
                e_ = e1
        m2.poke(r.state, G.MARK0, (base - e_) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + t(r)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, GMODE)
        if b in POKE:
            m2.poke(r.state, G.COST_SMP, POKE[b])
        rows[b] = {"pre": (getattr(r, "steps_n", 0), counts["L2"], counts["DDR"])}

    def fb(b):
        if b:
            rows[b - 1]["tot"] = (None, counts["L2"], counts["DDR"] - now.get("d0", 0), cs["fills"])
        now["b"] = b
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        counts["on"] = True
        w = dict(WORDS)
        for b0, rec, val in AT:
            if b >= b0:
                w[rec] = val
        f = M.base_frame(sound, machines, t0=SMg.TYPE_OF[MACH], overrides=M.smp_words(w), trigger=b in HITS)
        f.put(M.SP.TEMPO_OFFSET, 120 * 120)
        return f.to_bytes()
    try:
        rr = M.run_blocks(init, fb, NB, extra_hooks={dsp.PERC_SW: at_perc, **{s_: clock for s_ in sites}})
    finally:
        counts["on"] = False
        undo()
    pk = [max(abs(float(v)) for v in blk[0]) for blk in rr["buffers"]]
    line = P - TAILP
    ex = {}
    for b, blk in enumerate(rr.get("smp", [])):
        v = blk.get(0)
        if v:
            ex[b] = (v["out_mismatches"], v["state_mismatches"])
    print(f"    audSMP against the host model: {len(ex)} blocks compared, {sum(1 for x in ex.values() if x[0])} with output mismatches, "
          f"{sum(1 for x in ex.values() if x[1])} with state mismatches: {sorted(b for b, x in ex.items() if x[0] or x[1])[:20]}", flush=True)
    print(f"    audSMP {MACH} words {WORDS} ENTRY {E} GUARD {'OFF' if GMODE == 2 else 'SAFE' if GMODE == 0 else GMODE} clock "
          f"{'unit ' + str(UNIT) if UNIT else 'K x (instr + mem)' if MEM else 'K x instr'}; asked on a strike {SPg.SMP_FLOOR}; line {line}; ok {rr['ok']}", flush=True)
    for b in range(NB - 1):
        s = rows.get(b, {})
        if "end" not in s:
            continue
        tot = s.get("tot", (None, None, None, None))
        print(f"    block {b}{' TRIG' if b in HITS else ''}: heard {pk[b] > 3e-3} peak {pk[b]:.4f} cost {s['cost']} start {s['start']} skips {s['skips']} end {s['end']} "
              f"({s['end'] - line} past the line; HARD {s['hard']} LIMIT {s['limit']}); our part's DDR {tot[2]} fills {tot[3]} L2(block) {tot[1]}; model {ex.get(b)}",
              flush=True)
    costs = [rows[b]["cost"] for b in rows if "cost" in rows[b]]
    print(f"    audSMP dearest cost {max(costs)}; worst end {max(rows[b]['end'] for b in rows if 'end' in rows[b])}", flush=True)
    return {"ok": True, "checks": {"measured": True}, "numbers": {}}


M.step_jhatk = step
M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audSMP"])
