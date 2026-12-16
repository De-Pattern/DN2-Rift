"""Audit (report 30; the DN2 mk2 handoff of 2026-12-16, its point 4, asked of the auditor in TAKEN-stability.md):
what a machine change with NO note costs the voices that are ringing.

Nothing in the DSP code is changed. The scene: --ring N tracks (0..N-1) hold a FASCIA note (track t struck at
block 2 + 4t, never released). One more track, --slot (default 8), carries no note at all (or one, --cnote B) and its
machine follows --seq, one entry every --seg blocks from block --at on: stock, fascia, strata or silt. The clock is
audit_post.py's: every EMUCLK read is ENTRY + K x instructions into the frame, TAIL and the GUARD setting poked each
block. A control run (--seq stock) gives the same blocks with no change.

Printed per block: our part's end against P - TAIL, SKIPS and KILLS as they moved, each ringing track heard or not,
the changing slot's cost word, WHOLE and STRIKE as the block found them (value, stamp), and every (start, cost)
pair the walk measured, in walk order.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_mchange.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--k 1.3] [--tail 328000] [--gmode 0] [--entries 150000] [--ring 3] [--slot 8] [--at 12] [--seg 8]
        [--seq stock,strata,stock,silt,stock,fascia,stock] [--nb 70] [--cnote B] [--patch 03_vibraphone] [--cpatch 03_vibraphone]
        [--poke COST:20:300000] [--json OUT.json]

--gmode is the GUARD setting: 0 SAFE (the default here), 1 LOOSE, 2 OFF.
--poke WORD:BLOCK:VALUE: the changing slot's COST or WHOLE word forced to VALUE cycles before BLOCK, its stamp kept
(emulator memory only): the poke test for a word that should fall once the slot's machine is gone.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(K=float(opt("--k", "1.3")), tail=int(opt("--tail", "328000")), gmode=int(opt("--gmode", "0")),
         entries=[int(x) for x in opt("--entries", "150000").split(",")], ring=int(opt("--ring", "3")),
         slot=int(opt("--slot", "8")), at=int(opt("--at", "12")), seg=int(opt("--seg", "8")),
         seq=opt("--seq", "stock,strata,stock,silt,stock,fascia,stock").split(","), nb=int(opt("--nb", "70")),
         cnote=int(opt("--cnote", "-1")), patch=opt("--patch", "03_vibraphone"),
         cpatch=opt("--cpatch", "03_vibraphone"),
         poke=[(w, int(b), int(v)) for w, b, v in (x.split(":") for x in opt("--poke", "").split(",") if x)])
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def _mc_sites():
    spec = json.loads((SHARC / "fascia.json").read_text(encoding="utf-8"))
    raw = (SHARC / "fascia.asm").read_text().splitlines()
    src = [(ln.split("//", 1)[0].strip(), ln) for ln in raw]
    src = [(c, ln) for c, ln in src if c and not c.startswith(".") and not c.endswith(":")]
    offs = spec["instruction_offsets"]
    base = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
    out = {}
    for k, (c, ln) in enumerate(src):
        if c != "R8 = EMUCLK;":
            continue
        nxt = src[k + 1][0]
        kind = ("dead" if "deadline" in ln else "before" if nxt == "DM(0x2de00c) = R8;" else
                "after" if nxt == "R9 = DM(0x2de00c);" else "end" if nxt == "DM(0x2de028) = R8;" else "other")
        out[base + offs[k + 1] // 2] = (kind, k)
    return out


def step_aud_mchange(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.strata import bench as STB
    from dnfw.silt import bench as SIB
    a = AUD
    P, K, TAILP = 666_667, a["K"], a["tail"]
    fsites = _mc_sites()
    other = (set(_after_emuclk("perc")) | set(_after_emuclk("smp"))) - set(fsites)
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    pad = fsc_audition()[a["patch"]][0]
    cpad = fsc_audition()[a["cpatch"]][0]
    skn, sil = STB.panel_knobs(DETH=127), SIB.panel_knobs()
    nb, C, R = a["nb"], a["slot"], a["ring"]

    def mach(b):
        if b < a["at"]:
            return "stock"
        return a["seq"][min((b - a["at"]) // a["seg"], len(a["seq"]) - 1)]
    changes = [b for b in range(1, nb) if mach(b) != mach(b - 1)]
    res = {}
    for E in a["entries"]:
        b_now = {"b": 0}
        rows = {}

        def now(r):
            return int((b_now["b"] + 1) * P + K * getattr(r, "steps_n", 0))

        def mk(site):
            kind, k = fsites[site]

            def h(r, kind=kind):
                t = now(r)
                rows[b_now["b"]]["ev"].append((kind, t - ((b_now["b"] + 1) * P - E)))
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(t & 0xFFFFFFFF)
            return h

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(now(r) & 0xFFFFFFFF)

        _W = {"COST": FSC_L.cost + 4 * C, "WHOLE": FSC_L.whole + 4 * C, "STRIKE": G.STRIKE + 4 * C}

        def at_perc(r, E=E):
            b = b_now["b"]
            if b > 0 and b - 1 in rows:
                pr = rows[b - 1]
                end = (m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF
                pr["end"] = end - (1 << 32) if end >> 31 else end
                pr["kills"] = m2.word(r.state, G.KILLS)
                pr["skips"] = m2.word(r.state, G.SKIPS)
                pr["hard"] = m2.word(r.state, G.HARD)
                pr["limit"] = m2.word(r.state, G.LIMIT)
            rows[b] = {"ev": [], "gw": {k_: m2.word(r.state, v_) or 0 for k_, v_ in _W.items()}}
            for w_, pb_, pv_ in a["poke"]:
                if pb_ == b:
                    old = m2.word(r.state, _W[w_]) or 0
                    m2.poke(r.state, _W[w_], (old & ~0xFFFFFF & 0xFFFFFFFF) | pv_)
            m2.poke(r.state, G.TAIL, TAILP)
            m2.poke(r.state, G.MARK0, ((b + 1) * P - E) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, now(r) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, a["gmode"])
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in other})
        hooks.update({s_: mk(s_) for s_ in fsites})

        def fb(b):
            b_now["b"] = b
            fas = {t: (pad, 48.0 + 5 * t, 0.9) for t in range(R)}
            m = mach(b)
            if m == "fascia":
                fas[C] = (cpad, 60.0, 0.9)
            spl = {C: (skn, 60.0)} if m == "strata" else {}
            sl_ = {C: (sil, 60.0)} if m == "silt" else {}
            trig = [t for t in range(R) if b == 2 + 4 * t]
            if b == a["cnote"]:
                trig.append(C)
            return st_frame(sound, machines, spl, trig=trig, fascias=fas, offs=[], silts=sl_)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        pk = lambda b, t: (V.peak(rr["fsc"][b][t]["out"]) if (b < len(rr.get("fsc", [])) and t in rr["fsc"][b]) else 0.0)
        table, k0, s0 = [], 0, 0
        for b in sorted(rows):
            r_ = rows[b]
            if "end" not in r_:
                continue
            bef = [e[1] for e in r_["ev"] if e[0] == "before"]
            aft = [e[1] for e in r_["ev"] if e[0] == "after"]
            heard = "".join("h" if pk(b, t) > 1e-5 else "." for t in range(R))
            table.append({"b": b, "machine": mach(b), "change": b in changes, "end": r_["end"], "over": r_["end"] - (P - TAILP),
                          "kills": r_["kills"] - k0, "skips": r_["skips"] - s0, "heard": heard, "slot_heard": pk(b, C) > 1e-5,
                          "hard": r_["hard"], "limit": r_["limit"],
                          "gw": {k_: (v_ & 0xFFFFFF, v_ >> 24) if k_ != "STRIKE" else (v_ & 0x3FFFF, v_ >> 18) for k_, v_ in r_["gw"].items()},
                          "voices": [(x, y - x) for x, y in zip(bef, aft)],
                          "checks": sum(1 for e in r_["ev"] if e[0] == "dead")})
            k0, s0 = r_["kills"], r_["skips"]
        lost = sum(t["heard"].count(".") for t in table if t["b"] >= 4 * R + 2)
        worst = max(t["end"] for t in table)
        res[f"ENTRY {E}"] = {"ok": bool(rr["ok"]), "changes": changes, "ringing blocks lost (after the last strike)": lost,
                             "kills": sum(t["kills"] for t in table), "skips": sum(t["skips"] for t in table),
                             "worst_end": worst, "worst over P - TAIL": worst - (P - TAILP), "table": table}
        print(f"    mchange K {K} GUARD {('SAFE', 'LOOSE', 'OFF')[a['gmode']]} TAIL {TAILP} ENTRY {E} ring {R} slot {C} seq {a['seq']} at {a['at']} seg {a['seg']}: "
              f"ok {rr['ok']}, ringing blocks lost {lost}, kills {res[f'ENTRY {E}']['kills']}, skips {res[f'ENTRY {E}']['skips']}, worst end {worst} (P - TAIL {worst - (P - TAILP):+d})", flush=True)
        for t in table:
            print(f"      b{t['b']:3d} {t['machine']:6s}{'*' if t['change'] else ' '} end {t['end']:7d} ({t['over']:+7d}) k{t['kills']} s{t['skips']} ring {t['heard']} slot {'h' if t['slot_heard'] else '.'} "
                  f"HARD {t['hard']} LIMIT {t['limit']} words {t['gw']} checks {t['checks']} voices {t['voices']}", flush=True)
    AUD_RES.update(res)
    return {"ok": True, "checks": {}, "numbers": {k: {kk: vv for kk, vv in v.items() if kk != "table"} for k, v in res.items()}}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_mchange", "exec"), M.__dict__)
M.step_fsingle = M.step_aud_mchange
rc = M.main(args + ["--steps", "fsingle", "--no-selmap", "--tag", "audMC"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
