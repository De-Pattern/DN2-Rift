"""The deadline that moves with the RIFT slots behind (guard.HARD_BEHIND, `40aa71db` to `2648d473`), attacked (2026-12-24, report 68).

The gate's `dlall` (since 40aa71db) has the cut voice FIRST with fifteen of the same behind it, at rest. This asks the rows it has not:

  AUD_TRK=k        the cut voice on walk position k of sixteen RIFT tracks (15: fifteen already passed, none behind; 8: both)
  AUD_EVENT=strike the other tracks are struck ON the cut block (a strike that arrives after the deadline)
  AUD_EVENT=sound  the other tracks struck with it (sounding at the cut block)
  AUD_EVENT=change the other tracks change machine on the cut block (STRATA to SILT; the STRATA case only)
  AUD_GMODE=2      GUARD OFF (default: the tree's, SAFE)

and prints, per jump (the cut track's last reads of the clock on the ringing block): KILLS, HARD as the DSP held it at that read, the time from the
jump to the walk's end, and the room the guard kept there: hard_margin(P) + HARD_BEHIND x (RIFT slots behind).

    AUD_TRK=15 DLALL_ONLY=STRATA DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_dlall_slots.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu [--json OUT.json]

Clock, hooks and jump are step_dlall's (copied; nothing in the tree changes). K 1.28.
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
TRK = int(os.environ.get("AUD_TRK", 0))
NT = int(os.environ.get("AUD_NT", 16))
EVENT = os.environ.get("AUD_EVENT", "none")
GMODE = os.environ.get("AUD_GMODE")
NJ = int(os.environ.get("AUD_NJ", 3))
STRIKE = os.environ.get("AUD_AT") == "strike"      # the cut block is the strike block (block 2); with AUD_EVENT=sound: sixteen strikes on one block
RES = {}


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.junction import bench as DB
    from dnfw.silt import bench as SLB
    m2, fx, dsp = M.m2, M.fx, M.dsp
    L = M.FSC_L
    P, BUSY, JUMP = 666_667, int(os.environ.get("AUD_BUSY", 440_000)), int(os.environ.get("AUD_JUMP", 190_000))
    sites = set(M._after_emuclk("fascia"))
    silt = (SLB.panel_knobs(), 55.0, 110)
    cases = {"CONTOUR": lambda ts, tr, ch: M.ct_frame(sound, machines, {t: (M._ctr_heavy(), 48.0) for t in ts}, trig=tr),
             "SPALL": lambda ts, tr, ch: M.sp_frame(sound, machines, {t: (M._spl_heavy(), 48.0) for t in ts}, trig=tr),
             "ORGAN": lambda ts, tr, ch: M.og_frame(sound, machines, {t: (dict(STOP=4, R16=127, R8=127, R4=127, CELESTE=80, TREM=60), 60.0) for t in ts}, trig=tr),
             "SILT": lambda ts, tr, ch: M.sl_frame(sound, machines, {t: silt for t in ts}, trig=tr),
             "STRATA": lambda ts, tr, ch: M.st_frame(sound, machines, {t: (M._str_heavy(), 48.0) for t in ts if not (ch and t != TRK)}, trig=tr,
                                                     silts=({t: silt[:2] for t in ts if t != TRK} if ch else None)),
             **{f"JUNCTION {nm}": (lambda ts, tr, ch, nm=nm: M.dd_frame(sound, machines, {t: (DB.panel_knobs(nm, **{**M.JN_PANEL, "PICK": 0}), 55.0) for t in ts}, trig=tr))
                for nm in DB.LV.TYPES},
             **{nm: (lambda ts, tr, ch, k=k: M.f2_frame(sound, machines, {t: (k, 60, 1.0) for t in ts}, tr)) for nm, k in M.f2_rprof_cases().items()}}
    only = os.environ.get("DLALL_ONLY")
    counts, undo = M._count_memory()
    counts["on"] = True

    def unit(r):
        return 1.28 * (getattr(r, "steps_n", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"]))

    def run(fb, ts, at, jump, nb, event):
        now, reads, seen, when, who, hard = {"b": 0}, {}, {}, {}, {}, {}
        others = tuple(t for t in ts if t != TRK)

        def clock(r):
            b = now["b"]
            reads[b] = reads.get(b, 0) + 1
            when.setdefault(b, []).append(unit(r))
            if b == at or at < 0:
                who.setdefault(b, []).append((m2.word(r.state, L.order_i), m2.word(r.state, L.C["t"])))
                hard.setdefault(b, []).append(m2.word(r.state, G.HARD))
            eff = getattr(r, "steps_n", 0) + seen.get("busy", 0) * (b == at)
            if b == at and jump and reads[b] >= jump:
                seen.setdefault("from", unit(r))
                eff += JUMP + 70_000 * STRIKE
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b + 1) * P + eff) & 0xFFFFFFFF)

        def at_walk(r):
            if GMODE is not None:
                m2.poke(r.state, G.GMODE, int(GMODE))
            if now["b"] == at:
                seen["busy"] = max(0, BUSY - 70_000 * STRIKE - getattr(r, "steps_n", 0))

        def at_perc(r):
            base = (now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_end(r):
            when.setdefault(now["b"], []).append(unit(r))
            if now["b"] == at and "from" in seen:
                seen.setdefault("to", unit(r))
                seen.setdefault("hard_end", m2.word(r.state, G.HARD))

        def frame(b):
            now["b"] = b
            tr = (TRK,) if b == 2 else ()
            if event == "sound" and b == 2:
                tr = tuple(ts)
            if event == "strike" and b == RING:
                tr = others
            return fb(ts, tr, event == "change" and b >= RING)
        hooks = {dsp.PERC_SW: at_perc, dsp.FSC_SW: at_walk, dsp.PING_SW: at_end, **{a_: clock for a_ in sites}}
        rr = M.run_blocks(init, frame, nb, extra_hooks=hooks)
        st = rr.pop("state", None)
        kills = m2.word(st.state, G.KILLS) if rr["ok"] and st is not None else None
        pk = {}
        for b in range(nb if rr["ok"] else 0):
            fs = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            pk[b] = {t: round(max((abs(float(v)) for v in (fs.get(t, {}).get("out") or [0.0])), default=0.0), 4) for t in ts}
        return dict(ok=rr["ok"], kills=kills, when=when, who=who, hard=hard, pk=pk, left=round(seen["to"] - seen["from"]) if "to" in seen else None,
                    hard_end=seen.get("hard_end"))

    for name, fb in cases.items():
        if only and not any(name == x or (x.endswith("*") and name.startswith(x[:-1])) for x in only.split(",")):
            continue
        global RING
        RING = 2 if STRIKE else 38 if name.startswith("SILT") else 12
        nb = RING + 4
        ts = list(range(NT))
        c = run(fb, ts, RING, 0, nb, EVENT)          # the control: no jump; who reads the clock where
        row = RES.setdefault(f"{name} trk {TRK} of {NT} event {EVENT}", {"gmode": GMODE or "default (SAFE)"})
        if not c["ok"]:
            print(f"    {name}: the control did not return", flush=True)
            continue
        who, tm, hd = c["who"][RING], c["when"][RING], c["hard"][RING]
        mine = [i + 1 for i, (_o, t) in enumerate(who) if t == TRK]            # 1-based read numbers of the cut track
        pos = sorted({o for o, _t in who})
        per = {}
        for (o, t) in who:
            per[t] = per.get(t, 0) + 1
        print(f"    {name}, track {TRK} of {NT}, event {EVENT}, GUARD {GMODE or 'SAFE'}: reads on the ringing block {len(who)}; by track {per}; "
              f"the cut track's reads {mine}; HARD at each track's first read {[hd[[t for _o, t in who].index(t_)] for t_ in sorted(per)]}; "
              f"the block {round(tm[-1] - tm[0])} from the first read to the walk's end; heard {sum(1 for v in c['pk'][RING].values() if v > 1e-4)} of {NT}; KILLS {c['kills']}", flush=True)
        row["control"] = dict(reads=len(who), by_track=per, mine=mine, hard_at_first_read={t_: hd[[t for _o, t in who].index(t_)] for t_ in sorted(per)},
                              block=round(tm[-1] - tm[0]), kills=c["kills"], steps=[round(y - x) for x, y in zip(tm, tm[1:])])
        if not mine:
            continue
        order = [t for i, (_o, t) in enumerate(who) if i == 0 or who[i - 1][1] != t]
        behind = len(order) - 1 - order.index(TRK) if TRK in order else None
        gap = max((tm[b_ - 1] - tm[a_ - 1] for a_, b_ in zip(mine[1:], mine[2:])), default=0.0)      # (between two checks: the first read is its admission)
        room = G.hard_margin(P) + G.HARD_BEHIND * (behind or 0)
        row["RIFT slots behind the cut track in this block's order"] = behind
        row["tracks in the order they first read"] = order
        row["gap"] = round(gap)
        for j in (mine[-(NJ + 1):-1] if len(mine) > 2 else mine):      # (its last read is after its last check)
            x = run(fb, ts, RING, j, nb, EVENT)
            hj = x["hard"].get(RING, [None] * j)[j - 1] if x["ok"] else None
            tb = x["when"].get(RING, []) if x["ok"] else []
            steps_ = [round(y - x_) for x_, y in zip(tb[j - 1:], tb[j:])]
            heard = sum(1 for v in x["pk"].get(RING, {}).values() if v > 1e-4) if x["ok"] else None
            heard1 = sum(1 for v in x["pk"].get(RING + 1, {}).values() if v > 1e-4) if x["ok"] else None
            left = x["left"] or 0
            print(f"      jump at read {j} (the cut track's {mine.index(j) + 1} of {len(mine)}): returns {x['ok']}, KILLS {c['kills']} -> {x['kills']}, HARD at the read {hj}, "
                  f"at the walk's end {x['hard_end']}; {left} to the walk's end, with the gap {round(gap)}: {round(left + gap)}; the room kept {room} "
                  f"({'PAST' if left + gap > room else 'within'}; without the gap {'PAST' if left > room else 'within'}); heard {heard}, next block {heard1}", flush=True)
            print(f"        reads after the jump, each to the next: {steps_}", flush=True)
            row[f"jump {j}"] = dict(returns=bool(x["ok"]), kills=x["kills"], hard_at_read=hj, hard_end=x["hard_end"], left=left, with_gap=round(left + gap), room=room,
                                    heard=heard, heard_next=heard1, steps=steps_)
    undo()
    return {"ok": True, "checks": {"measured": True}, "numbers": RES}


RING = 12
M.step_dlall = step
rc = M.main(args + ["--steps", "dlall", "--no-selmap", "--tag", "audSLOTS"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(RES, indent=1))
