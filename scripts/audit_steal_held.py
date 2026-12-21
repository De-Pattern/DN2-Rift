"""Audit (2026-12-19, report 45): guard.STEAL_HELD with STEAL_HELD_OTHER (258670ac, D1) measured: which slot is
stolen, on which block, and why. audit_jpair.py's scene made general. Nothing in the DSP code is changed; the clock
and the guard's inputs are set as the runner's jhatk sets them (K, TAIL, MARK0 a period apart, ENTRY by block).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_steal_held.py --repo . --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--kinds HAT,KICK | --kinds none] [--fpatches 03_vibraphone,03_vibraphone]
        [--fstrikes "1;1"] [--fnotes 60,67] [--contact 4] [--entries 150000] [--bump 20:22:200000] [--gmode 0]
        [--k 1.28] [--tail 348000] [--nb 72] [--poke LASTBITS:BLOCK:0:VALUE] [--detail 1]

Tracks 0.. are JUNCTION (--kinds, as audit_jpair.py: track t hit at 2 + t * STAGGER + n * EVERY); then one FASCIA
track for each of --fpatches, struck on the blocks of its list in --fstrikes (tracks split by ";", blocks by "/")
and never released unless --foffs gives its note-off blocks (same form; the note-off alone, mask 36); --jfirst B: the
JUNCTION tracks' first hit (2); then, with --contact N, one CONTACT track (the FX machine, default knobs) with a trig at blocks
3 + n * N. --bump B0:B1:ENTRY: our entry on blocks B0..B1 (a stock burst; MARK0 stays a period apart, the entry clock moves). **--gmode is the GUARD setting: 0 SAFE
(the default here), 1 LOOSE, 2 OFF.** Each row: every track by block (h heard), the block each track's "stolen"
word (resting until its next note) is first found set, LASTBITS and TRIGPREV by block (--detail 1), the worst end
against P - TAIL, KILLS, SKIPS. --poke NAME:BLOCK:TRACK:VALUE forces WHOLE (a track's) or a guard word by name
(LASTBITS, TRIGPREV, ...) before a block."""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(kinds=[k for k in opt("--kinds", "HAT,KICK").split(",") if k and k != "none"], fpatches=[x for x in opt("--fpatches", "03_vibraphone").split(",") if x and x != "none"],
         fstrikes=[[int(y) for y in x.split("/") if y] for x in opt("--fstrikes", "1").split(";")], fnotes=[float(x) for x in opt("--fnotes", "60,67,64,72").split(",")],
         foffs=[[int(y) for y in x.split("/") if y] for x in opt("--foffs", "").split(";")], jfirst=int(opt("--jfirst", "2")),
         contact=int(opt("--contact", "0")), bump=[tuple(int(y) for y in x.split(":")) for x in opt("--bump", "").split(",") if x],
         entries=[int(x) for x in opt("--entries", "150000,170000,185000").split(",")], gmode=int(opt("--gmode", "0")),
         K=float(opt("--k", "1.28")), tail=int(opt("--tail", "348000")), nb=int(opt("--nb", "72")),
         detail=int(opt("--detail", "0")), poke=[(w, int(b), int(t), int(v)) for w, b, t, v in (x.split(":") for x in opt("--poke", "").split(",") if x)], every=int(opt("--every", "16")), stagger=int(opt("--stagger", "8")))
A["outs"] = opt("--outs", "")
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_steal(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB
    a = AUD
    P, K, TAILP, nb = 666_667, a["K"], a["tail"], a["nb"]
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kinds = a["kinds"]
    nj = len(kinds)
    nf = len(a["fpatches"])
    fts = list(range(nj, nj + nf))
    ct = (nj + nf) if a["contact"] else None
    nt = nj + nf + (1 if ct is not None else 0)
    fstr = {fts[i]: set(a["fstrikes"][i] if i < len(a["fstrikes"]) else a["fstrikes"][-1]) for i in range(nf)}
    from dnfw.contact import bench as CB
    from dnfw.fascia import bench as FBn
    hits = {t: [b for b in range(nb) if b >= a["jfirst"] + t * a["stagger"] and (b - a["jfirst"] - t * a["stagger"]) % a["every"] == 0] for t in range(nj)}
    foff = {fts[i]: set(a["foffs"][i]) if i < len(a["foffs"]) else set() for i in range(nf)}
    fpanels = {fts[i]: (dict(fsc_audition()[a["fpatches"][i]][0]), a["fnotes"][i % len(a["fnotes"])], 1.0) for i in range(nf)}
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
    for E0 in a["entries"]:
        b_now = {"b": 0}
        def dE():                                  # --bump: how much later than E0 our entry is on this block. MARK0 stays a
            b = b_now["b"]                         # period apart (report 44: a MARK0 that moves with ENTRY changes the PERIOD the
            for b0, b1, e in a["bump"]:            # guard measures, and so LIMIT and HARD); the clock at our entry moves instead
                if b0 <= b <= b1:
                    return e - E0
            return 0
        class _E:
            def __rsub__(self, base):
                return base - E0
        E = _E()
        gbits = []
        ends, trigs, words, kills, skips = [], [], [], [], []
        ev, rests, lims, asks, gws = {}, [], [], {}, []

        def ask(r, E=E):                           # R8: the clock the test starts from, R9: what it asks (cycles)
            s32 = lambda v: (lambda x: x - (1 << 32) if x >> 31 else x)(getattr(v, "value", 0) & 0xFFFFFFFF)
            base = (b_now["b"] + 1) * P
            asks.setdefault(b_now["b"], []).append(((s32(r.state.uregs[fx.UREG_CODES["R8"]]) - (base - E)) & 0xFFFFFFFF, s32(r.state.uregs[fx.UREG_CODES["R9"]])))

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + dE() + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def vclock(kind):
            def h(r, E=E):
                base = (b_now["b"] + 1) * P
                t = int(base + dE() + K * getattr(r, "steps_n", 0))
                ev.setdefault(b_now["b"], []).append((kind, t - (base - E)))
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(t & 0xFFFFFFFF)
            return h

        def at_perc(r, E=E):
            rests.append("".join("1" if m2.word(r.state, FSC_L.stolen + 4 * t_) else "0" for t_ in range(nt)))
            lims.append((m2.word(r.state, G.LIMIT), m2.word(r.state, G.HARD)))
            gws.append([((m2.word(r.state, FSC_L.whole + 4 * t_) or 0) & 0xFFFFFF, (m2.word(r.state, FSC_L.cost + 4 * t_) or 0) & 0xFFFFFF) for t_ in range(nt)])
            for w_, pb_, pt_, pv_ in a.get("poke", []):    # --poke WHOLE:BLOCK:TRACK:VALUE: that track's WHOLE word's cycles forced before BLOCK, its stamp kept
                if pb_ == b_now["b"] and w_ == "WHOLE":
                    old_ = m2.word(r.state, FSC_L.whole + 4 * pt_) or 0
                    m2.poke(r.state, FSC_L.whole + 4 * pt_, (old_ & 0xFF000000) | (pv_ & 0xFFFFFF))
                elif pb_ == b_now["b"]:
                    m2.poke(r.state, getattr(G, w_), pv_ & 0xFFFFFFFF)
            gbits.append((m2.word(r.state, G.LASTBITS) or 0, (lambda x: x - (1 << 32) if x >> 31 else x)(m2.word(r.state, G.TRIGPREV) or 0)))
            if b_now["b"] > 0:
                e_ = (m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF
                ends.append(e_ - (1 << 32) if e_ >> 31 else e_)
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + dE() + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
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
            tr += tuple(t for t in fts if b in fstr[t])
            if ct is not None and b >= 3 and (b - 3) % a["contact"] == 0:
                tr += (ct,)
            if ct is None:
                return dd_frame(sound, machines, {t: (DB.panel_knobs(kinds[t]), 55.0 + 2 * t) for t in range(nj)}, trig=tr,
                                fascias=fpanels or None, offs=tuple(t for t in fts if b in foff[t]))
            assert nj == 0, "--contact: no JUNCTION tracks (cn_frame)"
            return cn_frame(sound, machines, {ct: CB.panel_knobs()}, trig=tr, fascias=fpanels or None)
        fx.PCHIST = {}
        try:
            rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        finally:
            fx.PCHIST = None
        rr.pop("state", None)
        pk = {t: [(V.peak(rr["fsc"][b][t]["out"]) if (b < len(rr.get("fsc", [])) and t in rr["fsc"][b]) else 0.0) for b in range(nb)] for t in range(nt)}
        if AUD.get("outs"):                         # (report 54) --outs FILE: every track's samples by block (a stolen voice's ending)
            import pathlib as _pl
            _pl.Path(AUD["outs"]).write_text(json.dumps({str(t): [([float(x) for x in rr["fsc"][b][t]["out"]] if (b < len(rr.get("fsc", [])) and t in rr["fsc"][b]) else None) for b in range(nb)] for t in range(nt)}))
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
        name = lambda t: (kinds[t] if t < nj else ("CONTACT" if t == ct else "FASCIA"))
        row["stolen_at"] = {}
        for t in range(nt):
            st = [b for b in range(1, len(rests)) if rests[b][t] == "1" and rests[b - 1][t] == "0"]
            row["stolen_at"][t] = [b - 1 for b in st]      # found set at the next block's entry: set during b - 1
        for t in fts:
            hf = [x > 1e-5 for x in pk[t]]
            first = hf.index(True) if True in hf else None
            lastb = (len(hf) - 1 - hf[::-1].index(True)) if True in hf else None
            row.setdefault("fascia", {})[t] = {"heard": sum(hf), "first": first, "last": lastb,
                "holes": (sum(1 for b in range(first, lastb + 1) if not hf[b]) if first is not None else None)}
        res[f"ENTRY {E0}"] = row
        print(f"    steal {'+'.join(kinds) or '-'} + {'+'.join(a['fpatches']) or '-'}{' + CONTACT/' + str(a['contact']) if ct is not None else ''} fstrikes {a['fstrikes']} bump {a['bump']} poke {a['poke']} K {K} TAIL {TAILP} GUARD {('SAFE', 'LOOSE', 'OFF')[a['gmode']]} ENTRY {E0}:", flush=True)
        for t in range(nt):
            extra = f"  late {row['late'][kinds[t] + str(t)]}" if t < nj else (f"  heard {row['fascia'][t]['heard']} first {row['fascia'][t]['first']} last {row['fascia'][t]['last']} holes {row['fascia'][t]['holes']}" if t in fts else "")
            print(f"      track {t} {name(t):7s} {row['heard'][t]}{extra}  stolen at {row['stolen_at'][t]}", flush=True)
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
                 "asks": asks.get(b, []), "whole_cost_before": gws[b] if b < len(gws) else None,
                 "lastbits_trigprev_before": gbits[b] if b < len(gbits) else None}
            row["blocks"].append(d)
            if a.get("detail"):
                print(f"        b{b:3d} {''.join(('h' if pk[t][b] > 1e-5 else '.') for t in range(nt))} end {d['end']} voices {vo} rests {d['rest_after']} LIMIT/HARD {d['limit_hard']} SKIPS {d['skips_after']} STRIKE {d['strike']} asks (clock, asked) {d['asks']} WHOLE,COST before {d['whole_cost_before']} LASTBITS,TRIGPREV before {d['lastbits_trigprev_before'] and (hex(d['lastbits_trigprev_before'][0]), d['lastbits_trigprev_before'][1])}", flush=True)
    AUD_RES.update(res)
    return {"ok": True, "checks": {}, "numbers": res}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_steal", "exec"), M.__dict__)
setattr(M, "step_fsingle", M.step_aud_steal)
rc = M.main(args + ["--steps", "fsingle", "--no-selmap", "--tag", "audSTEAL"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
