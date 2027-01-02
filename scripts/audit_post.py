"""Audit of the measured-deadline proposal (docs/stability/edge.md on stab/v0.58, "What would settle it", item 2, as
revised under "Measured after"): FASCIA's deadline at  P - TAIL - POST - P/64 , POST the time from FASCIA's last
deadline check to OURS_END on a block, held at its peak and eased by 1/4096 a block (as TAIL is).

Nothing in the DSP code is changed. Every `R8 = EMUCLK;` in fascia.asm is hooked (as the runner's fsingle does) and
each read is logged with its kind: before (a walk voice begins), after (its cost), end (end_mark), dead (a deadline
check). With --rule post the clock a deadline check reads is moved by  max(HARD, LIMIT) - D , so the check, which
compares against max(HARD, LIMIT), fires exactly when the clock passes D = P - TAIL - POST - P/64; POST is kept here
in Python by the proposal's rule from the block before. The admission tests are the tree's own (against HARD).
--rule today leaves the clock alone (the deadline at HARD) and only measures.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_post.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--scene f|fc|cf|ff] [--k 1] [--tail 328000] [--entries 183000,215000] [--gmode 2] [--rule today|post]
        [--post0 0] [--nb 40] [--every 8] [--json OUT.json] [--patch NAME] [--patch2 NAME --swap 18]
        [--poke WHOLE:13:250000] [--panel2 ... --swap 13 --back 14] [--off0 B] [--off1 B] [--notes 60,67,74 --vel 0.7]

--patch2 (2026-12-12, the twelfth report): the slot's patch changes to NAME at block --swap (a strike block when
--swap % --every == 2), as a sound lock or a preset change does; the rows then show the post stage's cost word
(guard.POSTC[t], v0.58) and FASCIA's STRIKE[t] carried from one patch to the other. --panel "WATR=127,RING=127"
sets knobs over --patch's own; --panel2 the same for the patch from --swap on (with no --patch2: the same patch with
those knobs moved, at a block that is not a strike: a knob turned in a held note).

**--gmode is the GUARD setting: 0 SAFE, 1 LOOSE, 2 OFF. The default, 2, is GUARD OFF.** (Reports 11 to 13 called the
default SAFE; corrected 2026-12-12 21:50 ET. Pass --gmode 0 for SAFE.)

Environment (2027-01-01, report 100): AUD_MEM=34,160 puts the runner's lsoak memory model on this tool's clock (a DDR access 34 cycles, a line fill of
the modelled data cache 160; the build session's fit to three photos, no proof); without it the clock counts instructions only, as in every report
before. AUD_MOVE="SIZX:30:100:9,..." (scenes cN, tN, pN): those knobs on a triangle with their fraction, as an LFO's words; AUD_MOVE_AT=B from block B.
With a tree that has organ.program.PIPES_L2 the rows' words also show OKW, OWHOLE, OBASE (pipes_l2's three), and --poke takes them raw.

Scenes: s one SILT voice (its default panel); j:KIND one JUNCTION voice (KICK, SNARE, ...); f one FASCIA voice (the vibraphone) on track 0; fc the same with a CONTOUR voice on track 1 struck at
--cstrike (default block 20) ; ff two FASCIA voices (tracks 0 and 1, the second struck at --cstrike).
"""
import json, sys, pathlib
# AUD_STRIKE0=B (2027-01-02, report 102): the strike blocks are those with b % --every == B (default 2); B past --nb: no strike
# AUD_SPANEL (2027-01-01, report 101) scenes s, sN: SILT's panel, e.g. AUD_SPANEL='{"MAT":"FLUID","DENS":127}'
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(scene=opt("--scene", "f"), K=float(opt("--k", "1")), tail=int(opt("--tail", "328000")),
         entries=[int(x) for x in opt("--entries", "183000").split(",")], gmode=int(opt("--gmode", "2")),
         rule=opt("--rule", "today"), post0=int(opt("--post0", "0")), nb=int(opt("--nb", "40")),
         every=int(opt("--every", "8")), cstrike=int(opt("--cstrike", "20")), patch=opt("--patch", "03_vibraphone"),
         cheavy=int(opt("--cheavy", "0")), floor=int(opt("--floor", "0")), e0=int(opt("--e0", "0")), rise=int(opt("--rise", "0")),
         fired=int(opt("--fired", "0")), adm=int(opt("--adm", "0")),
         patch2=opt("--patch2", ""), swap=int(opt("--swap", "18")),
         panel=opt("--panel", ""), panel2=opt("--panel2", ""), words=int(opt("--words", "0")),
         oafill=float(opt("--oafill", "0")), back=int(opt("--back", "0")),
         poke=[(w, int(b), int(v)) for w, b, v in (x.split(":") for x in opt("--poke", "").split(",") if x)],
         stagger=int(opt("--stagger", "0")), off0=int(opt("--off0", "0")), ring=[int(x) for x in opt("--ring", "2,4,6").split(",") if x], offafter=int(opt("--offafter", "0")), off1=int(opt("--off1", "0")), poke_t=int(opt("--poke-t", "0")), poke_stamp=int(opt("--poke-stamp", "0")))   # --poke-t 1 --poke-stamp 6: track 1's word, CONTOUR's stamp (0: FASCIA's)
A["notes"] = [float(x) for x in opt("--notes", "").split(",") if x]
A["vel"] = float(opt("--vel", "1.0"))
A["jalt"] = opt("--jalt", "")
A["ask"] = int(opt("--ask", "0"))   # (2026-12-17, report 36) --ask 1: FASCIA's guard test by block: the clock (rel), R9 asked after the mask, LIMIT
A["f2panel"] = json.loads(opt("--f2panel", "{}"))   # (2026-12-21, report 59) the f2xN scene's panel
A["f2panel2"] = json.loads(opt("--f2panel2", "{}"))
A["dump"] = opt("--dump", "")   # (2026-12-16, report 33) --dump FILE.json: track 0's output samples by block, per ENTRY
A["mark"] = opt("--mark", "periodic")   # (2026-12-14, report 21) periodic: the frame's start mark (MARK0) stays one period apart
# whatever --e0/--rise/--spike do to ENTRY, as on a unit (the handler's call is the audio clock's; a later entry is more
# stock work after it). moving: the scripts' behaviour until report 20: our entry stayed one period apart and MARK0 moved
# back by the change in ENTRY, so the DSP measured a SHORT frame on a step up (LIMIT and HARD low for that block) and a
# long one after a spike. Every --e0/--rise/--spike row of reports 15 to 20 was made with "moving".
_sp = opt("--spike", "")
A["spike"] = [int(x) for x in _sp.split(":")[0].split(",")] if _sp else []
A["spike_e"] = int(_sp.split(":")[1]) if _sp else 0
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
STEP = opt("--as-step", "fsingle")
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def _aud_sites():
    name = "fascia"
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    raw = [ln for ln in (SHARC / f"{name}.asm").read_text().splitlines()]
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
    if AUD.get("ask"):
        for k, (c, ln) in enumerate(src):
            if c == "R9 = MIN(R9, R11);" and src[k + 1][0] == "R8 = R8 + R9;":
                out[base + offs[k + 1] // 2] = ("ask", k)
    if AUD.get("ask") == 2:            # (2026-12-17, report 37) --ask 2: every walk test's add (any machine's), not FASCIA's alone
        for k, (c, ln) in enumerate(src):
            if c == "R8 = R8 + R9;" and (base + offs[k] // 2) not in out:
                out[base + offs[k] // 2] = ("ask", k)
    return out


def step_aud_post(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.contour import bench as CB
    a = AUD
    P, K, TAILP = 666_667, a["K"], a["tail"]
    fsites = _aud_sites()
    other = (set(_after_emuclk("perc")) | set(_after_emuclk("smp"))) - set(fsites)
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    def _pan(name, over):                      # --panel / --panel2 "WATR=127,RING=127": knobs set over the patch's own
        d = dict(fsc_audition()[name][0])
        d.update({k: int(v) for k, v in (x.split("=") for x in over.split(",") if x)})
        return d
    bell1 = (_pan(a["patch"], a["panel"]), 60.0, 1.0)
    bell2 = (_pan(a["patch2"] or a["patch"], a["panel2"]), 60.0, 1.0) if (a["patch2"] or a["panel2"]) else bell1   # --patch2 NAME --swap B: the slot's patch from block B on
    nb, every = a["nb"], a["every"]
    strikes = [b for b in range(nb) if b % every == int(__import__('os').environ.get('AUD_STRIKE0', '2'))]   # AUD_STRIKE0=B (2027-01-02, report 102): the strike blocks are b % --every == B, not 2 (B past --nb: no strike at all)
    res = {}
    for E in a["entries"]:
        b_now = {"b": 0}
        rows = {}
        st = {"post": float(a["post0"]), "D": None}

        def ent(E=E):
            if a.get("spike") and b_now["b"] in a["spike"]:      # --spike B[,B]:ENTRY : those blocks alone at ENTRY (one busy frame)
                return a["spike_e"]
            rp = __import__("os").environ.get("AUD_RAMP", "")    # AUD_RAMP=B0:STEP:EVERY (2027-01-01, report 101): from block B0 the ENTRY climbs STEP every EVERY blocks (a staircase, to find where a voice leaves)
            if rp:
                b0_, st_, ev_ = (int(x) for x in rp.split(":"))
                if b_now["b"] >= b0_:
                    return E + st_ * (1 + (b_now["b"] - b0_) // ev_)
            return a["e0"] if (a["e0"] and b_now["b"] < a["rise"]) else E

        # AUD_MEM=34,160 in the environment (2027-01-01, report 100): the runner's lsoak memory clock (LSOAK_MEM, F160's model: A cycles a DDR access, F a line
        # fill of a data cache of 128 sets of 2 ways of 64 bytes, cold at each block from our entry on). 34,160 is the build session's fit to the owner's
        # three photos of 0.62-t18: a fit, no proof. Without it the clock counts instructions only (every row before report 100)
        _mp = [float(x) for x in __import__("os").environ["AUD_MEM"].split(",")] if __import__("os").environ.get("AUD_MEM") else None
        _ms = {"sets": {}, "fills": 0}
        _mc = None
        if _mp:
            _mc, _mundo = _count_memory()

            def _csim(a_):
                if a_ < 0x80000000:
                    return
                ln = a_ >> 6
                ws = _ms["sets"].setdefault(ln % 128, [])
                if ln in ws:
                    ws.remove(ln)
                else:
                    _ms["fills"] += 1
                ws.append(ln)
                if len(ws) > 2:
                    ws.pop(0)
            _mc["csim"] = _csim

        def now(r):
            return int(base_of() + K * getattr(r, "steps_n", 0) + ((_mp[0] * _mc["DDR"] + _mp[1] * _ms["fills"]) if _mp else 0))

        def base_of(E=E):
            return (b_now["b"] + 1) * P + ((ent() - E) if a["mark"] == "periodic" else 0)

        def mk(site):
            kind, k = fsites[site]

            def h(r, kind=kind, k=k, E=E):
                if kind == "ask":              # R8: the clock gbefore left (not rel), R9: the expectation after the mask
                    v8, v9 = r.state.uregs[fx.UREG_CODES["R8"]], r.state.uregs[fx.UREG_CODES["R9"]]
                    s32 = lambda v: (lambda x: x - (1 << 32) if x >> 31 else x)(getattr(v, "value", 0) & 0xFFFFFFFF)
                    rows[b_now["b"]].setdefault("ask", []).append((s32(v8), s32(v9), m2.word(r.state, G.LIMIT)))
                    return
                t = now(r)
                rel = t - (base_of() - ent())
                if _mp and "mem_first" not in rows[b_now["b"]]:   # (our part up to FASCIA's first clock read: DDR accesses, L2 accesses, line fills, and that read's time)
                    rows[b_now["b"]]["mem_first"] = (_mc["DDR"], _mc["L2"], _ms["fills"], rel)
                rows[b_now["b"]]["ev"].append((kind, k, rel))
                if kind == "dead" and a["rule"] == "post":
                    hm = max(m2.word(r.state, G.HARD), m2.word(r.state, G.LIMIT))
                    D = int(P - TAILP - max(st["post"], a["floor"]) - P // 64)
                    st["D"] = D
                    rows[b_now["b"]]["line"] = D
                    t += hm - D
                elif kind == "dead":
                    rows[b_now["b"]]["line"] = max(m2.word(r.state, G.HARD), m2.word(r.state, G.LIMIT))
                elif kind in ("before", "after") and a["rule"] == "post" and a["adm"]:
                    hm = max(m2.word(r.state, G.HARD), m2.word(r.state, G.LIMIT))
                    t += hm - int(P - TAILP - max(st["post"], a["floor"]) - P // 64)
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(t & 0xFFFFFFFF)
            return h

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(now(r) & 0xFFFFFFFF)

        def at_perc(r, E=E):
            b = b_now["b"]
            if b > 0 and b - 1 in rows:
                pr = rows[b - 1]
                end = (m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF
                pr["end"] = end - (1 << 32) if end >> 31 else end
                pr["kills"] = m2.word(r.state, G.KILLS)
                pr["skips"] = m2.word(r.state, G.SKIPS)
                pr["hard"] = m2.word(r.state, G.HARD)
                pr["stolen"] = "".join("1" if m2.word(r.state, FSC_L.stolen + 4 * t_) else "0" for t_ in range(8))   # the walk's rest words after the block, tracks 0 to 7 (1: resting until its next note)
                if a.get("words"):             # --words 1 (2026-12-12, the fifteenth report): body A's peak and level, the
                    import struct as _s          # voice's dead word and the largest |OA| in the scratch array, after the block
                    from dnfw.fascia import program as _FP
                    _L = _FP.layout()
                    vb_ = _L.state               # track 0's voice
                    fw = lambda ad: _s.unpack("<f", _s.pack("<I", m2.word(r.state, ad) & 0xFFFFFFFF))[0]
                    pr["A_peak"] = fw(vb_ + 4 * (_FP.VOICE["A"] + _FP.BODY["peak"]))
                    pr["A_level"] = fw(vb_ + 4 * (_FP.VOICE["A"] + _FP.BODY["level"]))
                    pr["dead"] = m2.word(r.state, vb_ + 4 * _FP.VOICE["dead"])
                    pr["OA"] = [fw(_L.A["OA"] + 4 * j) for j in range(_FP.BLOCK)]
                    wa_ = vb_ + 4 * _FP.VOICE["WA"]   # WATR's level match: the note's running sums and the gain from them
                    pr["WA"] = [fw(wa_ + 4 * _FP.WAT[f]) for f in ("ss", "sw", "g")]
                dead = [e for e in pr["ev"] if e[0] == "dead"]
                st["post"] -= st["post"] / 4096.0
                if dead:
                    hm_ = pr.get("line")
                    fired = [e for e in dead if hm_ is not None and e[2] > hm_]
                    pr["fired_at"] = fired[0][2] if fired else None
                    pr["post_fired"] = pr["end"] - fired[0][2] if fired else None
                    ref = fired[0][2] if (fired and a["fired"]) else dead[-1][2]
                    pr["post_read"] = pr["end"] - ref
                    st["post"] = max(st["post"], pr["post_read"])
                pr["post_held"] = int(st["post"])
            rows[b] = {"ev": [], "D": st["D"]}
            # --poke WORD:BLOCK:VALUE[,..] (2026-12-13, the seventeenth report): track 0's guard word forced to VALUE
            # cycles before block BLOCK (WHOLE and COST with FASCIA's stamp, STRIKE with FASCIA's tag), emulator
            # memory only; every row shows the three words as the block found them
            _pt = a.get("poke_t", 0)
            _W = {"WHOLE": FSC_L.whole + 4 * _pt, "COST": FSC_L.cost + 4 * _pt, "STRIKE": G.STRIKE + 4 * _pt}
            if getattr(G, "PEAK_OFF", 0):      # (2026-12-14, report 21: the trial tree's PEAK[t], poked raw)
                _W["PEAK"] = FSC_L.strikes + G.PEAK_OFF + 4 * _pt
            if getattr(G, "CUTFP", 0):         # (2026-12-16, report 29: the patch fingerprints, raw: the panel this slot's voice
                _W["CUTFP"] = G.CUTFP + 4 * _pt  # was last cut on (v0.61 WIP: or left out on), the one it was last struck with
                _W["SFP"] = G.SFP + 4 * _pt
            if getattr(G, "FSTRUCKW", 0):      # (2026-12-17, report 35: F79's "struck this block" word, one for the walk, raw)
                _W["FSTRUCK"] = G.FSTRUCKW
            if getattr(dsp, "ORGAN_L2_CTL", 0):   # (2027-01-01, report 100: ORGAN's tables in L2, organ.program.pipes_l2: the next chunk, whole, the base; raw)
                _W.update(OKW=dsp.ORGAN_L2_CTL, OWHOLE=dsp.ORGAN_L2_CTL + 4, OBASE=dsp.ORGAN_L2_CTL + 8)
            rows[b]["gw"] = {k_: m2.word(r.state, v_) or 0 for k_, v_ in _W.items()}
            for w_, pb_, pv_ in a.get("poke", []):
                if pb_ == b and w_ == "STRIKEC":   # (2026-12-18, report 38) --poke STRIKEC:B:V: the STRIKE record's cost bits
                    _sw = m2.word(r.state, G.STRIKE + 4 * _pt) or 0     # forced to V, its tag kept (a JUNCTION record's own tag)
                    m2.poke(r.state, G.STRIKE + 4 * _pt, (_sw & ~G.STRIKE_COST & 0xFFFFFFFF) | (pv_ & G.STRIKE_COST))
                    continue
                if pb_ == b:
                    m2.poke(r.state, _W[w_], pv_ if w_ in ("PEAK", "CUTFP", "SFP", "FSTRUCK", "OKW", "OWHOLE", "OBASE") else (pv_ | (G.FTAG << G.STRIKE_SHIFT)) if w_ == "STRIKE" else (pv_ | ((a.get("poke_stamp") or G.FSTAMP) << G.STAMP_SHIFT)))
            if a.get("oafill"):                # --oafill X: the shared scratch array OA holds X before the block (as a
                import struct as _s2             # louder voice on another track would leave it); emulator memory only
                from dnfw.fascia import program as _FP2
                for j in range(_FP2.BLOCK):
                    m2.poke(r.state, _FP2.layout().A["OA"] + 4 * j, _s2.unpack("<I", _s2.pack("<f", a["oafill"]))[0])
            if _mp:
                rows[b]["mem_prev"] = (_mc["DDR"], _mc["L2"], _ms["fills"])   # (the block before's counts, our part)
                _mc.update(DDR=0, L2=0, L1=0, on=True)
                _ms.update(sets={}, fills=0)
            m2.poke(r.state, G.TAIL, TAILP)
            m2.poke(r.state, G.MARK0, (base_of() - ent()) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, now(r) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, a["gmode"])
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in other})
        hooks.update({s_: mk(s_) for s_ in fsites})

        def fb(b):
            b_now["b"] = b
            tr = (0,) if b in strikes else ()
            bell = bell2 if (b >= a["swap"] and not (a["back"] and b >= a["back"])) else bell1
            if a.get("notes"):                 # --notes "60,67,74" (2026-12-16, report 30): each strike takes the next
                n_ = len([s_ for s_ in strikes if s_ <= b])        # note of the list (the calibration page's retrig_F
                bell = (bell[0], a["notes"][max(0, n_ - 1) % len(a["notes"])], a.get("vel", 1.0))   # goes up in fifths); --vel V   # --back B: --panel2's knobs go back at block B
            if a["scene"].startswith("f2x"):   # f2xN (2026-12-21, report 59): N FASCIA 2 tracks (a tree with FASCIA_V1 False),
                from dnfw.fascia import bench as FB2_               # --f2panel JSON over fascia2.bench.panel(), notes 48 + 5 t, all
                from dnfw.fascia2 import bench as B2_, machines as F2M_   # struck on the strike blocks (--stagger S), --off0 B: track 0's note-off
                n_ = int(a["scene"][3:])
                w_ = B2_.words(B2_.panel(**(a["f2panel2"] if (a.get("f2panel2") and a["swap"] and b >= a["swap"]) else a.get("f2panel", {}))))   # --f2panel2 JSON --swap B: the panel from block B on (a lock on a later step)
                f = base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
                for t in range(n_):
                    f.header(FR.MACHINE, t, FSM.TYPE)
                    for c_, x_ in w_.items():
                        f.param(t, F2M_.SLOTS[c_][1], x_)
                    f.header(FR.NOTE, t, FB2_.note_word(48 + 5 * t))
                    f.header(FSP.VEL_OFFSET, t, 110 << 8)
                    if (b - t * a["stagger"]) in strikes:
                        f.trigger(t)
                if a["off0"] and b == a["off0"]:
                    f.trigger(0, masks=(36,))
                return f.to_bytes()
            if a["scene"] == "f":
                return fsc_frame(sound, machines, {0: bell}, trig=tr)
            if a["scene"] == "pv":             # pv (2026-12-16, report 33): fsingle's pair: --patch struck on track 0 on the
                vib_ = (dict(fsc_audition()["03_vibraphone"][0]), 67.0, 1.0)   # strike blocks, a vibraphone held on track 1 from block 1
                return fsc_frame(sound, machines, {0: bell, 1: vib_}, trig=tr + ((1,) if b == 1 else ()))
            if a["scene"] == "ff":
                return fsc_frame(sound, machines, {0: bell, 1: (bell[0], 67.0, 1.0)}, trig=tr + ((1,) if b == a["cstrike"] else ()),
                                 offs=((0,) if (a["off0"] and b == a["off0"]) else ()) + ((1,) if (a["off1"] and b == a["off1"]) else ()))   # --off0 B / --off1 B (2026-12-13, the nineteenth report): that track's note-off at block B (budget stage 2's released voice)
            if a["scene"] == "s":
                from dnfw.silt import bench as SIB
                return sl_frame(sound, machines, {0: (SIB.panel_knobs(**__import__("json").loads(__import__("os").environ.get("AUD_SPANEL", "{}"))), 55.0, 110)}, trig=tr)
            if a["scene"][0] == "s" and a["scene"][1:].isdigit():   # sN (2026-12-13, the eighteenth report; Q-R-20):
                from dnfw.silt import bench as SIB                 # N SILT tracks, one note each, all struck on the strike
                n_ = int(a["scene"][1:])                           # blocks (--stagger S: track t struck t * S blocks later)
                sg_ = a["stagger"]
                trn = tuple(t for t in range(n_) if (b - t * sg_) in strikes)
                return sl_frame(sound, machines, {t: (SIB.panel_knobs(**__import__("json").loads(__import__("os").environ.get("AUD_SPANEL", "{}"))), 48.0 + 5 * t, 110) for t in range(n_)}, trig=trn)
            if a["scene"][0] == "o" and a["scene"][1:].isdigit():   # oN (the eighteenth report; Q-R-19): N ORGAN tracks on
                if "opanel" not in a:                              # jorgan's held pipe organ preset, all struck on the strike blocks
                    import importlib.util
                    from dnfw.organ import live as OL_
                    sp_ = importlib.util.spec_from_file_location("organ_ref", ROOT / "scripts" / "organ_ref.py")
                    OR_ = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(OR_)
                    a["opanel"] = {c: int(v) for c, v in zip(OL_.CONTROLS, OR_.CASES["INFINITE"][0])}
                n_ = int(a["scene"][1:])
                trn = tuple(t for t in range(n_) if (b - t * a["stagger"]) in strikes)
                return og_frame(sound, machines, {t: (a["opanel"], 48.0 + 2 * t) for t in range(n_)}, trig=trn)
            if a["scene"][0] in "ptc" and a["scene"][1:].isdigit():   # pN SPALL, tN STRATA, cN CONTOUR (2026-12-23, report 64): N tracks of one
                n_ = int(a["scene"][1:])                              # machine on a heavy panel, notes 48 + 3 t, struck on the strike blocks (--stagger)
                trn = tuple(t for t in range(n_) if (b - t * a["stagger"]) in strikes)
                _kw = {k_: int(v_) for k_, v_ in (x.split("=") for x in (a.get("panel") or "").split(",") if x)}
                _init = bool(__import__("os").environ.get("AUD_INIT"))             # AUD_INIT=1 in the environment: the machine's default panel; AUD_HEAVY_AT=B in the environment: the heavy one from block B (a knob, a lock or an LFO turning COHE, RING and BED on in a held note)
                if __import__("os").environ.get("AUD_HEAVY_AT") and b >= int(__import__("os").environ["AUD_HEAVY_AT"]) and b < int(__import__("os").environ.get("AUD_LIGHT_AT", "1000000")):   # AUD_LIGHT_AT=B (report 65): the default panel again from block B
                    _kw, _init = {}, False
                if __import__("os").environ.get("AUD_MOVE"):   # AUD_MOVE="SIZX:30:100:9,LEV:40:120:5" in the environment (2027-01-01, report 100): those knobs on a triangle
                    _heavy = {"c": _ctr_heavy, "t": _str_heavy, "p": _spl_heavy}[a["scene"][0]]()   # between lo and hi, PERIOD blocks a half wave, with their fraction (an LFO's words), from block AUD_MOVE_AT on; over --panel's knobs or the heavy panel's
                    _ctl = {"c": CB.DM.CONTROLS, "t": __import__("dnfw.strata.bench", fromlist=["x"]).DM.CONTROLS, "p": __import__("dnfw.spall.bench", fromlist=["x"]).DM.CONTROLS}[a["scene"][0]]
                    if not _kw and not _init:
                        _kw = dict(zip(_ctl, _heavy))
                    if b >= int(__import__("os").environ.get("AUD_MOVE_AT", "0")):
                        for m_ in __import__("os").environ["AUD_MOVE"].split(","):
                            kn_, lo_, hi_, per_ = m_.split(":")
                            ph_ = (b % (2 * int(per_))) / int(per_)
                            _kw[kn_] = float(lo_) + (float(hi_) - float(lo_)) * (ph_ if ph_ <= 1 else 2 - ph_)
                    _init = False
                if _init:
                    _kw = {"TUNE": 64} if a["scene"][0] == "c" else {"DENS": __import__("dnfw.strata.machines", fromlist=["x"]).KNOB_DEFAULTS["DENS"]} if a["scene"][0] == "t" else {"DENS": __import__("dnfw.spall.machines", fromlist=["x"]).KNOB_DEFAULTS["DENS"]}
                if a["scene"][0] == "p":
                    from dnfw.spall import bench as SPB_
                    return sp_frame(sound, machines, {t: ((SPB_.panel_knobs(**_kw) if _kw else _spl_heavy()), 48.0 + 3 * t) for t in range(n_)}, trig=trn)
                if a["scene"][0] == "t":
                    from dnfw.strata import bench as STB_
                    # AUD_FIELD=0,2 in the environment (2026-12-30, report 95): those tracks carry STRATA FIELD's mark (a tree whose st_frame takes field=);
                    # AUD_FIELD_OFF_AT=B: the mark leaves from block B (the choice changed under the note)
                    _fl = tuple(int(x_) for x_ in __import__("os").environ.get("AUD_FIELD", "").split(",") if x_)
                    if _fl and b >= int(__import__("os").environ.get("AUD_FIELD_OFF_AT", "1000000")):
                        _fl = ()
                    return st_frame(sound, machines, {t: ((STB_.panel_knobs(**_kw) if _kw else _str_heavy()), 48.0 + 3 * t) for t in range(n_)}, trig=trn, **({"field": _fl} if _fl else {}))
                kn_ = CB.panel_knobs(**_kw) if _kw else _ctr_heavy()
                return ct_frame(sound, machines, {t: (kn_, 48.0 + 3 * t) for t in range(n_)}, trig=trn)
            if a["scene"] == "d7":             # d7 (2026-12-13, the nineteenth report): dcrush's seven JUNCTION tracks with
                from dnfw.junction import bench as JB7             # note-offs, which dcrush's frames never send. --ring "2,4,6":
                if "dd_offs" not in a:                             # those tracks struck on the strike blocks and released
                    import inspect                                 # --offafter blocks later; the others struck at --cstrike
                    s_ = inspect.getsource(dd_frame).replace("def dd_frame(", "def _aud_dd_frame(").replace("fascias=None)", "fascias=None, offs=())", 1)
                    s_ = s_.replace("    return f.to_bytes()", "    for t in offs:\n        f.trigger(t, masks=(36,))\n    return f.to_bytes()")
                    assert "offs=()" in s_ and "masks=(36,)" in s_
                    exec(s_, globals())
                    a["dd_offs"] = 1
                kinds_ = [("KICK", {}), ("SNARE", dict(WIRE=112)), ("HAT", dict(OPEN=60)), ("CLAP", dict(REBD=100)),
                          ("CYMBAL", dict(RING=120)), ("TOM", {}), ("CYMBAL", dict(DEC=127))]
                ring_ = a["ring"]
                rest_ = [t for t in range(7) if t not in ring_]
                trn = tuple(t for t in ring_ if b in strikes) + tuple(t for t in rest_ if b >= a["cstrike"] and (b - a["cstrike"]) % every == 0)
                ofs = tuple(t for t in ring_ if a["offafter"] and (b - a["offafter"]) in strikes) + tuple(t for t in rest_ if a["offafter"] and b - a["offafter"] >= a["cstrike"] and (b - a["offafter"] - a["cstrike"]) % every == 0)
                return _aud_dd_frame(sound, machines, {t: (JB7.panel_knobs(ty, **kw), 48.0 + 3 * t) for t, (ty, kw) in enumerate(kinds_)}, trig=trn, offs=ofs)
            if a["scene"].startswith("j:"):
                from dnfw.junction import bench as JB
                # (2026-12-18, report 38) --jalt "O2=90": every other hit (the 2nd, 4th ...) and the blocks up to the next
                # hit play the panel with these knobs moved, as a parameter lock on alternate steps does
                # (2026-12-22, report 62) --panel "O4=127,PNCH=127": the scene's own panel with these knobs moved, on every hit
                _kw = {k_: int(v_) for k_, v_ in (x.split("=") for x in (a.get("panel") or "").split(",") if x)}
                if a.get("jalt") and ((b - 2) // every) % 2 == 1 and b >= 2:
                    _kw.update({k_: int(v_) for k_, v_ in (x.split("=") for x in a["jalt"].split(",") if x)})
                return dd_frame(sound, machines, {0: (JB.panel_knobs(a["scene"][2:], **_kw), 55.0)}, trig=tr)
            kn = _ctr_heavy() if a["cheavy"] else CB.panel_knobs()
            return ct_frame(sound, machines, {1: (kn, 48.0)}, trig=tr + ((1,) if b == a["cstrike"] else ()),
                            fascias={0: bell})
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        heard = [b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-5 for b in range(nb)]
        heard1 = "".join("h" if (b < len(rr.get("fsc", [])) and 1 in rr["fsc"][b] and V.peak(rr["fsc"][b][1]["out"]) > 1e-5) else "." for b in range(nb))
        print(f"    track 0 by block: {''.join('h' if x else '.' for x in heard)}", flush=True)
        if a.get("dump"):
            a.setdefault("_outs", {})[str(E)] = [[(V.bits_f32(x) if isinstance(x, int) else float(x)) for x in rr["fsc"][b_][0]["out"]] if (b_ < len(rr.get("fsc", [])) and 0 in rr["fsc"][b_]) else [] for b_ in range(nb)]
            a.setdefault("_outs1", {})[str(E)] = [[(V.bits_f32(x) if isinstance(x, int) else float(x)) for x in rr["fsc"][b_][1]["out"]] if (b_ < len(rr.get("fsc", [])) and 1 in rr["fsc"][b_]) else [] for b_ in range(nb)]
        print(f"    track 1 by block: {heard1}", flush=True)
        byt, byz = {}, {}
        if (a["scene"][0] in "sodptc" and a["scene"][1:].isdigit()) or a["scene"].startswith("f2x"):
            for t_ in range(int(a["scene"][3:] if a["scene"].startswith("f2x") else a["scene"][1:])):
                pk_ = [(V.peak(rr["fsc"][b][t_]["out"]) if (b < len(rr.get("fsc", [])) and t_ in rr["fsc"][b]) else 0.0) for b in range(nb)]
                byt[t_] = pk_
                # each block's trailing exact zeros (a block its deadline cut ends in them) and its largest sample-to-sample
                # step, the block boundary's included, as a fraction of the note's peak so far
                tz_, st_, last_, top_ = [], [], 0.0, 1e-9
                for b in range(nb):
                    o_ = [V.bits_f32(x) if isinstance(x, int) else float(x) for x in rr["fsc"][b][t_]["out"]] if (b < len(rr.get("fsc", [])) and t_ in rr["fsc"][b]) else []
                    z_ = 0
                    for x in reversed(o_):
                        if x != 0.0:
                            break
                        z_ += 1
                    top_ = max([top_] + [abs(x) for x in o_])
                    st_.append(round(max([abs(x - y) for x, y in zip(o_, [last_] + o_[:-1])] or [0.0]) / top_, 3))
                    tz_.append(z_ if any(o_) else -1)
                    last_ = o_[-1] if o_ else 0.0
                byz[t_] = (tz_, st_)
                print(f"    track {t_} by block: {''.join('h' if x > 1e-5 else '.' for x in pk_)}  started {sum(1 for s_ in strikes if any(x > 1e-5 for x in pk_[s_ + t_ * a['stagger']:s_ + t_ * a['stagger'] + 3]))}/{len(strikes)}", flush=True)
        table = []
        for b in sorted(rows):
            r_ = rows[b]
            if "end" not in r_:
                continue
            dead = [e[2] for e in r_["ev"] if e[0] == "dead"]
            bef = [e[2] for e in r_["ev"] if e[0] == "before"]
            aft = [e[2] for e in r_["ev"] if e[0] == "after"]
            table.append({"b": b, "strike": b in strikes, "heard": bool(heard[b]), "end": r_["end"], "over": r_["end"] - (P - TAILP),
                          "checks": len(dead), "first_check": dead[0] if dead else None, "last_check": dead[-1] if dead else None,
                          "post_read": r_.get("post_read"), "line": r_.get("line"), "fired_at": r_.get("fired_at"), "post_fired": r_.get("post_fired"), "dead_times": dead, "post_held": r_.get("post_held"), "D": r_["D"], "hard": r_["hard"],
                          "mem_prev": r_.get("mem_prev"), "mem_first": r_.get("mem_first"), "kills": r_["kills"], "skips": r_["skips"], "stolen": r_.get("stolen"), "gw": {k_: (v_ if k_ in ("PEAK", "CUTFP", "SFP") else v_ & 0xFFFFFF if k_ != "STRIKE" else v_ & 0x3FFFF) for k_, v_ in r_.get("gw", {}).items()}, "A_peak": r_.get("A_peak"), "A_level": r_.get("A_level"), "dead": r_.get("dead"), "OA": r_.get("OA"), "WA": r_.get("WA"), "out_peak": float(V.peak(rr["fsc"][b][0]["out"])) if (b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b]) else None, "before": bef, "after": aft, "ev": [(e[0], e[1], e[2]) for e in r_["ev"] if e[0] != "dead"], "ask": r_.get("ask")})
        worst = max(t["end"] for t in table)
        started = sum(1 for s_ in strikes if any(heard[s_:s_ + 3]))
        k0 = 0
        for t in table:
            t["killed"] = t["kills"] != k0; k0 = t["kills"]
        res[f"ENTRY {E}"] = {"started": started, "strikes": len(strikes), "worst_end": worst, "P - TAIL": P - TAILP,
                             "worst over P - TAIL": worst - (P - TAILP), "heard_blocks": sum(heard),
                             "blocks_killed": sum(t["killed"] for t in table), "ok": bool(rr["ok"]), "table": table,
                             "by_track_started": {t_: sum(1 for s_ in strikes if any(x > 1e-5 for x in pk_[s_ + t_ * a["stagger"]:s_ + t_ * a["stagger"] + 3])) for t_, pk_ in byt.items()},
                             "by_track_peak": {t_: [round(x, 6) for x in pk_] for t_, pk_ in byt.items()},
                             "by_track_trailing_zeros": {t_: z_[0] for t_, z_ in byz.items()}, "by_track_step": {t_: z_[1] for t_, z_ in byz.items()},
                             "by_track_heard": {t_: "".join("h" if x > 1e-5 else "." for x in pk_) for t_, pk_ in byt.items()}}
        print(f"    MARK0 {a['mark']}", flush=True)
        print(f"    post {a['scene']} K {K} {a['rule']} GUARD {('SAFE', 'LOOSE', 'OFF')[a['gmode']]} ENTRY {E}: started {started}/{len(strikes)}, heard {sum(heard)}/{nb}, "
              f"killed blocks {res[f'ENTRY {E}']['blocks_killed']}, worst end {worst} = P - TAIL {worst - (P - TAILP):+d}", flush=True)
        for t in table:
            print(f"      b{t['b']:3d} {'S' if t['strike'] else ' '}{'h' if t['heard'] else '.'}{'K' if t['killed'] else ' '} end {t['end']:7d} ({t['over']:+7d}) "
                  f"checks {t['checks']:2d} first {t['first_check']} last {t['last_check']} line {t['line']} fired {t['fired_at']} post {t['post_read']} (from the firing check {t['post_fired']}) held {t['post_held']} "
                  + (f"A peak {t['A_peak']:.6g} level {t['A_level']:.4g} dead {t['dead']} max|OA| {max(abs(x) for x in t['OA']):.6g} WATR ss {t['WA'][0]:.4g} sw {t['WA'][1]:.4g} g {t['WA'][2]:.4g} out peak {t['out_peak']} " if t.get("OA") else "") +
                  (f"ask {t.get('ask')} " if a.get("ask") else "") + f"words {t['gw']} stolen {t.get('stolen')} " f"voices {[(x, y - x) for x, y in zip(t['before'], t['after'])]} ev {[(e[0][0], e[1], e[2]) for e in t['ev']]}", flush=True)
    a.pop("opanel", None); a.pop("dd_offs", None)
    AUD_RES.update(res)
    return {"ok": True, "checks": {}, "numbers": {k: {kk: vv for kk, vv in v.items() if kk != "table"} for k, v in res.items()}}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_post", "exec"), M.__dict__)
setattr(M, "step_" + STEP, M.step_aud_post)     # --as-step f23: on a tree whose runner has no fsingle (stab/v0.57)
rc = M.main(args + ["--steps", STEP, "--no-selmap", "--tag", "audPOST"])
if A.get("dump"):
    pathlib.Path(A["dump"]).write_text(json.dumps({"t0": A.pop("_outs", {}), "t1": A.pop("_outs1", {})}))
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
