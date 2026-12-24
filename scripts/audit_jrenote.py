"""JUNCTION's strike record after a cheap hit, then a dear one (0.62-t15: program.RENOTE, HIT_CACHE), report 70, 2026-12-24.

A JUNCTION slot's strike is asked 1.25 x its last MEASURED strike of the same tag (TYPE record + QUAL, TOPO, O4, PULS, O2), at least half the
type's table, less the half credit. Since t15 a hit with the last hit's knobs and another note takes the short way (j_renote), and one with the
same note too the shorter still (the cache). Both are measured into the record. This asks: the next hit with a knob moved that is NOT in the tag
(DEC by default) takes the whole way: is it asked at its own price or at the cheap record's, and where does the walk end against HARD?

One track, slot 0. Strikes at blocks 2 (cold), 10 and 18 (the prefix's kind: AUD_PRE=renote|again|whole), then the hit at block 26 in variants
(renote, again, DEC moved, O2 moved (another tag: the table)), each over a sweep of ENTRY at that block (AUD_E=lo,hi,step) and at a generous one.
K 1.28, TAIL 348,000 (AUD_TAIL), GUARD SAFE (AUD_GMODE=2: OFF).

    AUD_TY=KICK DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_jrenote.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu [--json OUT.json]

Clock and hooks are step_jhatk's (copied; nothing in the tree changes).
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
TYS = os.environ.get("AUD_TY", "KICK,SNARE").split(",")
GMODE = int(os.environ.get("AUD_GMODE", 0))
PRE = os.environ.get("AUD_PRE", "renote")
TAILP = int(os.environ.get("AUD_TAIL", 348_000))
K = float(os.environ.get("AUD_K", 1.28))
ESW = [int(x) for x in os.environ.get("AUD_E", "0,0,1").split(",")]
VARS = os.environ.get("AUD_VARS", "renote,again,dec,o2").split(",")
MOVE = os.environ.get("AUD_MOVE", "DEC")
E0 = int(os.environ.get("AUD_E0", 100_000))
RES = {}


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB, program as DP, machines as DM
    m2, fx, dsp, V = M.m2, M.fx, M.dsp, M.V
    P = 666_667
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    regs = M._asm_regions("fascia")
    names = sorted({r_ for r_ in regs.values() if r_.startswith("rt:j_")})
    entry = {nm: min(pc for pc, r_ in regs.items() if r_ == nm) for nm in names}
    HIT = 26

    def seg(state, b0, nb, frame_of, e_of):
        b_now = {"b": b0}
        rows = {}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            b = b_now["b"]
            rows[b] = dict(strike=m2.word(r.state, G.STRIKE) or 0, skips=m2.word(r.state, G.SKIPS) or 0, kills=m2.word(r.state, G.KILLS) or 0,
                           limit=m2.word(r.state, G.LIMIT) or 0, hard=m2.word(r.state, G.HARD) or 0,
                           end_prev=((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF,
                           ent={nm: fx.PCHIST.get(pc, 0) for nm, pc in entry.items()})
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b + 1) * P
            m2.poke(r.state, G.MARK0, (base - e_of(b)) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, GMODE)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(i):
            b_now["b"] = b0 + i
            return frame_of(b0 + i)
        rr = M.run_blocks(state, fb, nb, extra_hooks=hooks)
        pk = {b0 + i: (V.peak(rr["fsc"][i][0]["out"]) if (i < len(rr.get("fsc", [])) and 0 in rr["fsc"][i]) else 0.0) for i in range(nb)}
        return rr.get("state"), rows, pk, rr["ok"]

    for ty in TYS:
        base_kn = DB.panel_knobs(ty)
        i_mv, i_o2 = DM.CONTROLS.index(MOVE), DM.CONTROLS.index("O2")
        mv = list(base_kn); mv[i_mv] = min(127, mv[i_mv] + 9) if mv[i_mv] < 118 else mv[i_mv] - 9
        o2 = list(base_kn); o2[i_o2] = min(127, o2[i_o2] + 9) if o2[i_o2] < 118 else o2[i_o2] - 9
        notes_pre = {"renote": (55.0, 57.0, 59.0), "again": (55.0, 55.0, 55.0), "whole": (55.0, 57.0, 59.0)}[PRE]
        mv2 = list(base_kn); mv2[i_mv] = min(127, mv2[i_mv] + 5) if mv2[i_mv] < 118 else mv2[i_mv] - 5

        def pre_frame(b):
            n = notes_pre[0] if b < 10 else notes_pre[1] if b < 18 else notes_pre[2]
            kn = base_kn
            if PRE == "whole":                         # every prefix hit the whole way: the moved knob toggles
                kn = base_kn if b < 10 else mv2 if b < 18 else base_kn
            return M.dd_frame(sound, machines, {0: (kn, n)}, trig=(0,) if b in (2, 10, 18) else ())
        fx.PCHIST = {}
        try:
            st, rows, pk, ok = seg(init, 0, HIT, pre_frame, lambda b: E0)
            row = RES.setdefault(ty, {"prefix": PRE, "gmode": GMODE, "K": K, "tail": TAILP})
            costs = {}
            for h in (2, 10, 18):
                a, z = rows[h], rows[h + 1]
                costs[h] = z["strike"] & G.STRIKE_COST
                ran = [nm for nm in names if z["ent"][nm] > a["ent"][nm]]
                print(f"  {ty} prefix hit at {h}: STRIKE cost {costs[h]} tag {z['strike'] >> G.STRIKE_SHIFT:#x}; ran {ran}; end {z['end_prev']} limit {a['limit']} hard {a['hard']}", flush=True)
            row["prefix costs"] = costs
            last = rows[HIT - 1]
            table = DP.EXPECT[ty]
            c = costs[18]
            cap = getattr(DP, "EXPECT_CAP", {}).get(ty, table)
            ask = max(min(c + (c >> 2), cap), table >> 1)
            credit = max(last["hard"] - last["limit"], 0) // 2 if getattr(DP, "HALF_CREDIT", False) else 0
            print(f"  {ty}: the record {c}; the ask by guard_expect {ask} (table {table}, cap {cap}), less the credit {credit}: {ask - credit}; LIMIT {last['limit']} HARD {last['hard']}", flush=True)
            row.update(ask=ask, credit=credit, limit=last["limit"], hard=last["hard"], table=table)
            variants = {"renote": (base_kn, 62.0), "again": (base_kn, notes_pre[2]), "dec": (mv, 62.0), "o2": (o2, 62.0)}
            es = [E0] + ([] if ESW[0] == ESW[1] else list(range(ESW[0], ESW[1] + 1, ESW[2])))
            for vn in VARS:
                kn, n = variants[vn]
                for E in es:
                    def fr(b, kn=kn, n=n):
                        return M.dd_frame(sound, machines, {0: (kn, n)}, trig=(0,) if b == HIT else ())
                    _s, r2, pk2, ok2 = seg(st, HIT, 4, fr, lambda b, E=E: E if b == HIT else E0)
                    a, z = r2[HIT], r2[HIT + 1]
                    ran = [nm[3:] for nm in names if z["ent"][nm] > a["ent"][nm]]
                    left = z["skips"] - a["skips"]
                    kills = r2[HIT + 3]["kills"] - a["kills"]
                    kills0 = z["kills"] - a["kills"]
                    cost = z["strike"] & G.STRIKE_COST
                    late = next((b - HIT for b in range(HIT, HIT + 3) if r2[b + 1]["ent"].get("rt:j_trig", 0) > r2[b]["ent"].get("rt:j_trig", 0)
                                 or r2[b + 1]["ent"].get("rt:j_cym", 0) > r2[b]["ent"].get("rt:j_cym", 0)), None)
                    print(f"    {ty} {vn} E {E}: returns {ok2}; ran {ran}; left out {left}; KILLS +{kills0} (+{kills} in 3 blocks); STRIKE cost after {cost}; "
                          f"end {z['end_prev']} (- E: {z['end_prev'] - E}) against LIMIT {a['limit']} HARD {a['hard']} "
                          f"({'PAST HARD' if z['end_prev'] > a['hard'] else 'past LIMIT' if z['end_prev'] > a['limit'] else 'within'}); "
                          f"peaks {[round(pk2[b], 4) for b in sorted(pk2)]}; started +{late}", flush=True)
                    row.setdefault(vn, {})[E] = dict(ok=bool(ok2), ran=ran, left=left, kills=kills0, kills3=kills, cost=cost, end=z["end_prev"], limit=a["limit"], hard=a["hard"],
                                                     peaks=[pk2[b] for b in sorted(pk2)], late=late)
        finally:
            fx.PCHIST = None
    return {"ok": True, "checks": {"measured": True}, "numbers": RES}


M.step_jhatk = step
rc = M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audJREN"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(RES, indent=1))
