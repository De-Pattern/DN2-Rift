"""dlall's worst row with RIFT tracks BEHIND the cut voice (2026-12-23 night, report 67).

The gate's `dlall` cuts one voice alone on track 1 and times the walk from the jump to its end against the reserve
(P/32, 20,833 unit cycles). A unit's walk still has fifteen more slots to pass after the cut. This runs dlall's own
clock, hooks and cases (copied from step_dlall on `4fbd504d`; nothing in the tree changes) with the same machine on
N more tracks behind track 1, at rest (never struck) or sounding (struck with it), and prints, per case:

  solo      the gate's row: the reads of track 1's block, the time from the jump to the walk's end
  behind    the same jump with the N tracks behind

    AUD_BEHIND=15 AUD_SOUND=0 DLALL_ONLY=SILT PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_dlall_behind.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu [--json OUT.json]

AUD_JS=last: the jump at the last own check only (the quick row). AUD_SOUND=1: the tracks behind are struck with track 1 (sounding at the cut block). AUD_WHAT=ringing,strike (default
ringing). GUARD is the tree's default (SAFE) unless AUD_GMODE is set (2: OFF), poked each block before the walk.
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
NB = int(os.environ.get("AUD_BEHIND", 15))
SOUND = os.environ.get("AUD_SOUND", "0") == "1"
WHAT = os.environ.get("AUD_WHAT", "ringing").split(",")
GMODE = os.environ.get("AUD_GMODE")
HIST = os.environ.get("AUD_HIST") == "1"      # where the slots behind spend their time after the jump (the runner's _print_hist)
HISTS = []
RES = {}


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.junction import bench as DB
    from dnfw.strata import bench as SB2
    from dnfw.silt import bench as SLB
    m2, fx, dsp = M.m2, M.fx, M.dsp
    P, ROOM, BUSY, JUMP = 666_667, 666_667 // 32, 440_000, 190_000
    sites = set(M._after_emuclk("fascia"))
    free = dict(DENS=127, BLUR=127, DRV=127, EROD=60, FLOW=90, MRPH=40, FORM=100, SETL=20, TURB=90, DETH=127)

    def spread(spec, n):
        return {t: spec for t in range(n + 1)}

    def trg(tr, n):
        return tuple(range(n + 1)) if (tr and SOUND) else tr
    cases = {"CONTOUR": lambda tr, n: M.ct_frame(sound, machines, spread((M._ctr_heavy(), 48.0), n), trig=trg(tr, n)),
             "SPALL": lambda tr, n: M.sp_frame(sound, machines, spread((M._spl_heavy(), 48.0), n), trig=trg(tr, n)),
             "ORGAN": lambda tr, n: M.og_frame(sound, machines, spread((dict(STOP=4, R16=127, R8=127, R4=127, CELESTE=80, TREM=60), 60.0), n), trig=trg(tr, n)),
             "SILT": lambda tr, n: M.sl_frame(sound, machines, spread((SLB.panel_knobs(), 55.0, 110), n), trig=trg(tr, n)),
             "STRATA": lambda tr, n: M.st_frame(sound, machines, spread((M._str_heavy(), 48.0), n), trig=trg(tr, n)),
             "STRATA FREE": lambda tr, n: M.st_frame(sound, machines, spread((SB2.panel_knobs(**free), 48.0), n), trig=trg(tr, n)),
             **{f"JUNCTION {nm}": (lambda tr, n, nm=nm: M.dd_frame(sound, machines, spread((DB.panel_knobs(nm, **{**M.JN_PANEL, "PICK": 0}), 55.0), n), trig=trg(tr, n)))
                for nm in DB.LV.TYPES},
             **{nm: (lambda tr, n, k=k: M.f2_frame(sound, machines, spread((k, 60, 1.0), n), trg(tr, n))) for nm, k in M.f2_rprof_cases().items()}}
    only = os.environ.get("DLALL_ONLY")
    counts, undo = M._count_memory()
    counts["on"] = True

    def unit(r):
        return 1.28 * (getattr(r, "steps_n", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"]))

    def run(fb, n, at, jump, nb, again):
        now, reads, seen, when = {"b": 0}, {}, {}, {}

        def clock(r):
            b = now["b"]
            reads[b] = reads.get(b, 0) + 1
            when.setdefault(b, []).append(unit(r))
            eff = getattr(r, "steps_n", 0) + seen.get("busy", 0) * (b == at)
            if b == at and jump and reads[b] >= jump:
                seen.setdefault("from", unit(r))
                eff += JUMP + 70_000 * (at == 2)
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b + 1) * P + eff) & 0xFFFFFFFF)

        def at_walk(r):
            if GMODE is not None:
                m2.poke(r.state, G.GMODE, int(GMODE))
            if now["b"] == at:
                seen["busy"] = max(0, BUSY - 70_000 * (at == 2) - getattr(r, "steps_n", 0))

        def at_perc(r):
            base = (now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_end(r):
            when.setdefault(now["b"], []).append(unit(r))
            if now["b"] == at and "from" in seen:
                if "to" not in seen and HIST:
                    HISTS.append((fx.PCHIST, counts["mhist"]))
                    fx.PCHIST, counts["mhist"] = None, None
                seen.setdefault("to", unit(r))

        def frame(b):
            now["b"] = b
            if HIST and jump and b == at:        # (fx.run reads PCHIST once a block: the whole cut block; the slots behind all come after the jump)
                fx.PCHIST, counts["mhist"] = {}, {}
            return fb((0,) if b in (2, again) else (), n)
        hooks = {dsp.PERC_SW: at_perc, dsp.FSC_SW: at_walk, dsp.PING_SW: at_end, **{a_: clock for a_ in sites}}
        rr = M.run_blocks(init, frame, nb, extra_hooks=hooks)
        st = rr.pop("state", None)
        kills = m2.word(st.state, G.KILLS) if rr["ok"] and st is not None else None
        pk = {}
        for b in range(nb if rr["ok"] else 0):
            fs = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            pk[b] = {t: round(max((abs(float(v)) for v in (fs.get(t, {}).get("out") or [0.0])), default=0.0), 4) for t in range(n + 1)}
        return rr["ok"], kills, when, pk, round(seen["to"] - seen["from"]) if "to" in seen else None

    for name, fb in cases.items():
        if only and not any(name == x or (x.endswith("*") and name.startswith(x[:-1])) for x in only.split(",")):
            continue
        nb, again, ring = (72, 44, 38) if name.startswith("SILT") else (30, 24, 12)
        if "strike" not in WHAT:
            nb = ring + 4
            again = nb + 10
        ok, k0, when0, pk0, _ = run(fb, 0, -1, 0, nb, again)
        row = RES.setdefault(name, {"behind": NB, "sounding": SOUND, "gmode": GMODE or "default (SAFE)"})
        if not ok:
            print(f"    {name}: the solo control did not return", flush=True)
            continue
        okc, kc, whenc, pkc, _ = run(fb, NB, -1, 0, nb, again)
        row["control behind: kills"] = kc
        for what, at in (("ringing", ring), ("strike", 2)):
            if what not in WHAT:
                continue
            tm = when0[at]
            n0 = len(tm) - 1
            own = list(range(2, n0 - 1))
            tmc = whenc.get(at, []) if okc else []
            print(f"    {name} {what}: solo reads {n0} (own checks {len(own)}), the solo block {round(tm[-1] - tm[0])} from its admission to the walk's end; "
                  f"with {NB} behind ({'sounding' if SOUND else 'at rest'}) reads {len(tmc) - 1}, the block {round(tmc[-1] - tmc[0]) if tmc else None}; "
                  f"heard at block {at}: solo {pk0[at]}, behind {sum(1 for v in pkc.get(at, {}).values() if v > 1e-4)} of {NB + 1}", flush=True)
            row[f"{what}: solo reads"] = n0
            row[f"{what}: solo block"] = round(tm[-1] - tm[0])
            row[f"{what}: reads with behind"] = len(tmc) - 1
            row[f"{what}: block with behind (no jump)"] = round(tmc[-1] - tmc[0]) if tmc else None
            if not own:
                print(f"    {name} {what}: no check of its own", flush=True)
                js = [1]
            else:
                js = sorted({own[0], own[len(own) // 2], own[-1], n0 - 1})
                if os.environ.get("AUD_JS") == "last":      # (the quick row: the last own check only)
                    js = [own[-1]]
            gap = max((b_ - a_ for a_, b_ in zip(tm[1:n0 - 3], tm[2:n0 - 2])), default=0.0)
            row[f"{what}: gap between two checks (solo)"] = round(gap)
            for j in js:
                oks, ks, _w, pks, ls = run(fb, 0, at, j, nb, again)
                okb, kb, wb, pkb, lb = run(fb, NB, at, j, nb, again)
                heard = sum(1 for v in pkb.get(at, {}).values() if v > 1e-4) if okb else None
                heard1 = sum(1 for v in pkb.get(at + 1, {}).values() if v > 1e-4) if okb else None
                lab = f"read {j} of {n0}" + (" (after its last own check)" if j == n0 - 1 else f" (own check {j - 1} of {len(own)})")
                print(f"    {name} {what}, jump at {lab}: solo KILLS {ks}, {ls} to the walk's end; with {NB} behind KILLS {kb}, {lb} to the walk's end "
                      f"({'PAST' if (lb or 0) > ROOM else 'within'} P/32 = {ROOM}); with the gap {round(gap)} before it: {round((lb or 0) + gap)}; "
                      f"tracks heard on the cut block {heard}, the next {heard1}", flush=True)
                if HIST and len(HISTS) >= 2:
                    (hs, ms), (hb, mb) = HISTS[-2], HISTS[-1]
                    M._print_hist({k: hb.get(k, 0) - hs.get(k, 0) for k in set(hb) | set(hs)}, f"{name}: the cut block, {NB} behind less solo (instructions)")
                    for g_ in ("L2", "DDR"):
                        M._print_hist({k[0]: mb.get(k, 0) - ms.get(k, 0) for k in set(mb) | set(ms) if k[1] == g_},
                                      f"{name}: the same, {g_} accesses")
                    d_ = {k: mb.get(k, 0) - ms.get(k, 0) for k in set(mb) | set(ms)}
                    top = [(hex(k[0]), k[1], v) for k, v in sorted(d_.items(), key=lambda kv: -abs(kv[1]))[:40] if v]
                    print(f"      top PCs (pc, region, accesses, {NB} behind less solo): {top}", flush=True)
                    row[f"{what} jump {j}/{n0}: memory by PC, behind less solo"] = top
                tb = wb.get(at, []) if okb else []
                steps_ = [round(y - x) for x, y in zip(tb[j - 1:], tb[j:])]      # from the jumped read on: each read to the next, the last to the walk's end
                print(f"      the reads after the jump, each to the next (the last: to the walk's end): {steps_}", flush=True)
                row[f"{what} jump {j}/{n0}: reads after"] = steps_
                row[f"{what} jump {j}/{n0}"] = dict(solo_kills=ks, solo_left=ls, behind_kills=kb, behind_left=lb, heard_cut=heard, heard_next=heard1,
                                                    returns=bool(okb))
    undo()
    return {"ok": True, "checks": {"measured": True}, "numbers": RES}


M.step_dlall = step
rc = M.main(args + ["--steps", "dlall", "--no-selmap", "--tag", "audBEHIND"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(RES, indent=1))
