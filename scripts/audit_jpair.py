"""Audit (2026-12-18, report 39): several JUNCTION voices beside a held FASCIA note, the scene report 38 asked for
before trial H (F88) is turned on. Nothing in the DSP code is changed; the clock and the guard's inputs are set as
the runner's jhatk sets them (K, TAIL, ENTRY constant in a run, MARK0 periodic).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_jpair.py --repo . --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--kinds HAT,KICK] [--fpatch 03_vibraphone | --fpatch none] [--fevery 0]
        [--entries 150000,170000,185000] [--gmode 0] [--k 1.28] [--tail 348000] [--nb 72] [--every 16] [--stagger 8]

Tracks 0.. are JUNCTION at the bench panel of each KIND; track t is hit at blocks 2 + t * STAGGER + n * EVERY. The
next track is FASCIA's --fpatch, struck at block 1 (and every --fevery blocks after, 0: once) and never released.
**--gmode is the GUARD setting: 0 SAFE (the default here), 1 LOOSE, 2 OFF.**

A hit starts on the first block within 6 of its trigger on which JUNCTION's strike routine (j_trig) was entered for
that track and the track is heard. j_trig's entries in a block are given to the tracks with a hit waiting, in track
order (the walk's order); when fewer entered than wait, the track whose STRIKE record changed takes it, and a row
that is still unsure prints "?". Rows: each track by block (h heard), late per hit (None: never started), our worst
end against P - TAIL, KILLS and SKIPS at the end (--detail 1: every block's end, each walk voice's start and cost in
walk order, the walk's rest words after it for the tracks here (1: resting until its next note), LIMIT and HARD,
SKIPS, each JUNCTION track's STRIKE record, every walk test's clock and what it asked, each track's WHOLE and COST
words as the block found them; --poke WHOLE:BLOCK:TRACK:VALUE forces a track's WHOLE before a block), and for the FASCIA track the blocks heard and its holes (silent
blocks between heard ones: the guard leaving the held note out)."""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(kinds=opt("--kinds", "HAT,KICK").split(","), fpatch=opt("--fpatch", "03_vibraphone"), fevery=int(opt("--fevery", "0")),
         entries=[int(x) for x in opt("--entries", "150000,170000,185000").split(",")], gmode=int(opt("--gmode", "0")),
         K=float(opt("--k", "1.28")), tail=int(opt("--tail", "348000")), nb=int(opt("--nb", "72")),
         detail=int(opt("--detail", "0")), poke=[(w, int(b), int(t), int(v)) for w, b, t, v in (x.split(":") for x in opt("--poke", "").split(",") if x)], every=int(opt("--every", "16")), stagger=int(opt("--stagger", "8")), fnote=float(opt("--fnote", "60")))
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_jpair(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB
    a = AUD
    P, K, TAILP, nb = 666_667, a["K"], a["tail"], a["nb"]
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kinds = a["kinds"]
    nj = len(kinds)
    ft = nj if a["fpatch"] != "none" else None
    hits = {t: [b for b in range(nb) if b >= 2 + t * a["stagger"] and (b - 2 - t * a["stagger"]) % a["every"] == 0] for t in range(nj)}
    fpanel = (dict(fsc_audition()[a["fpatch"]][0]), a["fnote"], 1.0) if ft is not None else None
    regs = _asm_regions("fascia")
    trig_pc = min(pc for pc, r_ in regs.items() if r_ == "rt:j_trig")
    res = {}
    spec_ = json.loads((SHARC / "fascia.json").read_text(encoding="utf-8"))
    src_ = [ln.split("//", 1)[0].strip() for ln in (SHARC / "fascia.asm").read_text().splitlines()]
    src_ = [c for c in src_ if c and not c.startswith(".") and not c.endswith(":")]
    base_ = int(spec_["load_sw"], 0) if isinstance(spec_["load_sw"], str) else spec_["load_sw"]
    offs_ = spec_["instruction_offsets"]
    vsites = {}
    for k_, c in enumerate(src_):
        if c == "R8 = EMUCLK;" and src_[k_ + 1] in ("DM(0x2de00c) = R8;", "R9 = DM(0x2de00c);"):
            vsites[base_ + offs_[k_ + 1] // 2] = "before" if src_[k_ + 1].startswith("DM") else "after"
    asites = [base_ + offs_[k_] // 2 for k_, c in enumerate(src_) if c == "R8 = R8 + R9;"]   # every walk test's add (audit_post --ask 2)
    for E in a["entries"]:
        b_now = {"b": 0}
        ends, trigs, words, kills, skips = [], [], [], [], []
        ev, rests, lims, asks, gws = {}, [], [], {}, []

        def ask(r, E=E):                           # R8: the clock the test starts from, R9: what it asks (cycles)
            s32 = lambda v: (lambda x: x - (1 << 32) if x >> 31 else x)(getattr(v, "value", 0) & 0xFFFFFFFF)
            base = (b_now["b"] + 1) * P
            asks.setdefault(b_now["b"], []).append((s32(r.state.uregs[fx.UREG_CODES["R8"]]) - (base - E) & 0xFFFFFFFF, s32(r.state.uregs[fx.UREG_CODES["R9"]])))

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def vclock(kind):
            def h(r, E=E):
                base = (b_now["b"] + 1) * P
                t = int(base + K * getattr(r, "steps_n", 0))
                ev.setdefault(b_now["b"], []).append((kind, t - (base - E)))
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(t & 0xFFFFFFFF)
            return h

        def at_perc(r, E=E):
            rests.append("".join("1" if m2.word(r.state, FSC_L.stolen + 4 * t_) else "0" for t_ in range(nj + 1)))
            lims.append((m2.word(r.state, G.LIMIT), m2.word(r.state, G.HARD)))
            gws.append([((m2.word(r.state, FSC_L.whole + 4 * t_) or 0) & 0xFFFFFF, (m2.word(r.state, FSC_L.cost + 4 * t_) or 0) & 0xFFFFFF) for t_ in range(nj + 1)])
            for w_, pb_, pt_, pv_ in a.get("poke", []):    # --poke WHOLE:BLOCK:TRACK:VALUE: that track's WHOLE word's cycles forced before BLOCK, its stamp kept
                if pb_ == b_now["b"] and w_ == "WHOLE":
                    old_ = m2.word(r.state, FSC_L.whole + 4 * pt_) or 0
                    m2.poke(r.state, FSC_L.whole + 4 * pt_, (old_ & 0xFF000000) | (pv_ & 0xFFFFFF))
            if b_now["b"] > 0:
                e_ = (m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF
                ends.append(e_ - (1 << 32) if e_ >> 31 else e_)
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, a["gmode"])
            words.append([m2.word(r.state, G.STRIKE + 4 * t) or 0 for t in range(nj)])
            trigs.append(fx.PCHIST.get(trig_pc, 0))
            kills.append(m2.word(r.state, G.KILLS) or 0); skips.append(m2.word(r.state, G.SKIPS) or 0)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})
        hooks.update({s_: vclock(k_) for s_, k_ in vsites.items()})
        if a.get("detail"):
            hooks.update({s_: ask for s_ in asites if s_ not in hooks})

        def fb(b):
            b_now["b"] = b
            tr = tuple(t for t in range(nj) if b in hits[t])
            if ft is not None and (b == 1 or (a["fevery"] and b > 1 and (b - 1) % a["fevery"] == 0)):
                tr += (ft,)
            return dd_frame(sound, machines, {t: (DB.panel_knobs(kinds[t]), 55.0 + 2 * t) for t in range(nj)}, trig=tr,
                            fascias=({ft: fpanel} if ft is not None else None))
        fx.PCHIST = {}
        try:
            rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        finally:
            fx.PCHIST = None
        rr.pop("state", None)
        nt = nj + (1 if ft is not None else 0)
        pk = {t: [(V.peak(rr["fsc"][b][t]["out"]) if (b < len(rr.get("fsc", [])) and t in rr["fsc"][b]) else 0.0) for b in range(nb)] for t in range(nt)}
        late = {t: {} for t in range(nj)}
        unsure = False
        waiting = {t: [] for t in range(nj)}
        for b in range(nb):
            for t in range(nj):
                if b in hits[t]:
                    waiting[t] = [b]               # a new hit replaces one that never started
            n_ent = (trigs[b + 1] - trigs[b]) if b + 1 < len(trigs) else 0
            cand = [t for t in range(nj) if waiting[t] and b - waiting[t][0] < 6]
            if n_ent and cand:
                if n_ent >= len(cand):
                    take = cand
                else:
                    ch = [t for t in cand if b + 1 < len(words) and words[b + 1][t] != words[b][t]]
                    take = ch[:n_ent] if len(ch) >= n_ent else cand[:n_ent]
                    unsure = unsure or len(ch) != n_ent
                for t in take:
                    if pk[t][b] > 1e-5:
                        late[t][waiting[t][0]] = b - waiting[t][0]
                        waiting[t] = []
        for t in range(nj):
            for h in hits[t]:
                late[t].setdefault(h, None)
        worst = max(ends) if ends else None
        row = {"late": {kinds[t] + str(t): [late[t][h] for h in hits[t]] for t in range(nj)}, "worst_end": worst,
               "over": (worst - (P - TAILP)) if worst is not None else None, "kills": kills[-1] if kills else None,
               "skips": skips[-1] if skips else None, "unsure": unsure, "ok": bool(rr["ok"]),
               "heard": {t: "".join("h" if x > 1e-5 else "." for x in pk[t]) for t in range(nt)}}
        if ft is not None:
            hf = [x > 1e-5 for x in pk[ft]]
            first = hf.index(True) if True in hf else None
            lastb = (len(hf) - 1 - hf[::-1].index(True)) if True in hf else None
            row["fascia_heard"] = sum(hf)
            row["fascia_holes"] = (sum(1 for b in range(first, lastb + 1) if not hf[b]) if first is not None else None)
            row["fascia_last"] = lastb
        res[f"ENTRY {E}"] = row
        print(f"    jpair {'+'.join(kinds)}{' + ' + a['fpatch'] if ft is not None else ''} K {K} TAIL {TAILP} GUARD {('SAFE', 'LOOSE', 'OFF')[a['gmode']]} ENTRY {E}:", flush=True)
        for t in range(nt):
            print(f"      track {t} {(kinds[t] if t < nj else 'FASCIA'):7s} {row['heard'][t]}" + (f"  late {row['late'][kinds[t] + str(t)]}" if t < nj else f"  heard {row['fascia_heard']} holes {row['fascia_holes']} last {row['fascia_last']}"), flush=True)
        print(f"      worst end {worst} (P - TAIL {P - TAILP}: {row['over']:+d})  KILLS {row['kills']} SKIPS {row['skips']}{'  ?' if unsure else ''}", flush=True)
        row["blocks"] = []
        for b in range(nb):
            e_ = ev.get(b, [])
            vo, cur_ = [], None
            for kind, t in e_:
                if kind == "before":
                    cur_ = t
                elif cur_ is not None:
                    vo.append((cur_, t - cur_)); cur_ = None
            d = {"b": b, "end": ends[b] if b < len(ends) else None, "voices": vo,
                 "rest_after": rests[b + 1] if b + 1 < len(rests) else None, "limit_hard": lims[b] if b < len(lims) else None,
                 "skips_after": skips[b + 1] if b + 1 < len(skips) else None,
                 "strike": [w & G.STRIKE_COST for w in (words[b + 1] if b + 1 < len(words) else [])],
                 "asks": asks.get(b, []), "whole_cost_before": gws[b] if b < len(gws) else None}
            row["blocks"].append(d)
            if a.get("detail"):
                print(f"        b{b:3d} {''.join(('h' if pk[t][b] > 1e-5 else '.') for t in range(nt))} end {d['end']} voices {vo} rests {d['rest_after']} LIMIT/HARD {d['limit_hard']} SKIPS {d['skips_after']} STRIKE {d['strike']} asks (clock, asked) {d['asks']} WHOLE,COST before {d['whole_cost_before']}", flush=True)
    AUD_RES.update(res)
    return {"ok": True, "checks": {}, "numbers": res}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_jpair", "exec"), M.__dict__)
setattr(M, "step_fsingle", M.step_aud_jpair)
rc = M.main(args + ["--steps", "fsingle", "--no-selmap", "--tag", "audJPAIR"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
