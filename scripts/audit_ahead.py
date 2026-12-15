"""Audit of render ahead (arch/ahead, src/dnfw/fascia/ahead.py, docs/stability/ahead.md): the runner's ahead2 scene
(two vibraphone voices on tracks 0 and 1 struck in turn every 16 blocks, released 8 blocks later) with the things the
gate's scene holds still made to move. Nothing in the DSP code is changed; it runs on whatever tree --repo names
(AHEAD_L 2 on arch/ahead; a scratch copy with AHEAD_L 0 regenerated is v0.59's walk).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_ahead.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--gmode 0] [--k 1.3] [--tail 328000] [--entries 60000,100000] [--nb 100] [--gap 16] [--gate 8]
        [--spike 40,41:400000] [--every 12:6:300000] [--idle 1] [--poke WHOLE:30:0:20000] [--mem 1] [--json OUT.json]

--gmode is the GUARD setting: 0 SAFE (the default here and on a unit), 1 LOOSE, 2 OFF.
--spike B[,B]:E   those frames alone enter at E (one busy frame of stock's); --every N:PH:E  every frame with
                  b % N == PH enters at E (a stock track's own strike every N blocks).
                  The frame's start mark stays one period apart (as on a unit): a later entry is more stock work.
--idle 1          no note is struck: what our walk costs with two silent FASCIA slots (OURS_END - our entry).
--mem 1           counts every data access a frame by region: L2, DDR, and DDR inside render ahead's own span
                  (the runner's clock counts instructions only; docs/dsp-cost.md: on a unit an L2 access costs about 4
                  and a DDR access about 10).
--poke W:B:T:V    before frame B, slot T's word W (WHOLE, COST: the low 24 bits kept under the stamp) is set to V.

Per frame it prints each slot's backlog C at the frame's start (0: its last frame's block is already rendered; L + 1:
its due block is still to render, v0.59's case), our part's end from the frame's mark, and the block's verdict per
track against the same scene at ENTRY 10,000 with no spike: clean (c: equal), shifted (s: equal to the reference's
block 1 to 6 earlier: the voice was left out that many blocks with its state kept, so it sounds whole but late), a
hole (H: silent where the voice sounds) or crushed (X: none of these: a cut or faded block). A note "starts" when the
reference's first block of it is heard, clean or shifted, within 4 blocks.
"""
import json, sys, pathlib
args = sys.argv[1:]


def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default


_sp, _ev = opt("--spike", ""), opt("--every", "")
A = dict(K=float(opt("--k", "1.3")), tail=int(opt("--tail", "328000")), gmode=int(opt("--gmode", "0")),
         entries=[int(x) for x in opt("--entries", "60000").split(",")], nb=int(opt("--nb", "100")),
         gap=int(opt("--gap", "16")), gate=int(opt("--gate", "8")), idle=int(opt("--idle", "0")),
         spike=[int(x) for x in _sp.split(":")[0].split(",")] if _sp else [], spike_e=int(_sp.split(":")[1]) if _sp else 0,
         every=[int(x) for x in _ev.split(":")] if _ev else [],
         poke=[(w, int(b), int(t), int(v)) for w, b, t, v in (x.split(":") for x in opt("--poke", "").split(",") if x)],
         patch=opt("--patch", "03_vibraphone"), patch1=opt("--patch1", ""), dump=[int(x) for x in opt("--dump", "").split(":") if x], verbose=int(opt("--verbose", "1")), mem=int(opt("--mem", "0")))
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_ahead(init, sound, machines):
    import numpy as np
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.fascia import ahead as AHm
    a = AUD
    Lh = AHm.AHEAD_L
    P, K, TAILP = 666_667, a["K"], a["tail"]
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    vib = fsc_audition()[a["patch"]][0]
    vib1 = fsc_audition()[a["patch1"]][0] if a["patch1"] else vib      # --patch1 (2026-12-15): track 1's own patch
    nb, gap, gate = a["nb"], a["gap"], a["gate"]
    strikes = {t: ([] if a["idle"] else [s for i, s in enumerate(range(2, nb - 4, gap)) if i % 2 == t]) for t in (0, 1)}
    notes = {0: 60.0, 1: 67.0}

    def run(E, moving):
        b_now = {"b": 0}
        rows = {}

        def ent():
            b = b_now["b"]
            if moving and b in a["spike"]:
                return a["spike_e"]
            if moving and a["every"] and b % a["every"][0] == a["every"][1]:
                return a["every"][2]
            return E

        def base_of():
            return (b_now["b"] + 1) * P + (ent() - E)

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base_of() + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            b = b_now["b"]
            if b > 0 and b - 1 in rows:
                rows[b - 1]["end"] = (m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF
                rows[b - 1]["skips1"], rows[b - 1]["kills1"] = m2.word(r.state, G.SKIPS), m2.word(r.state, G.KILLS)
            if b > 0 and b - 1 in rows:
                rows[b - 1]["mem"] = dict(AUD_MEM)
            for k_ in AUD_MEM:
                AUD_MEM[k_] = 0
            rows[b] = {"E": ent(), "C": [m2.word(r.state, AHm.C + 4 * t_) for t_ in (0, 1)] if Lh else None,
                       "whole": [(m2.word(r.state, FSC_L.cost + G.WHOLE_OFF + 4 * t_) or 0) & G.COST_MASK for t_ in (0, 1)],
                       "cost": [(m2.word(r.state, FSC_L.cost + 4 * t_) or 0) & G.COST_MASK for t_ in (0, 1)],
                       "hard": m2.word(r.state, G.HARD), "skips0": m2.word(r.state, G.SKIPS), "kills0": m2.word(r.state, G.KILLS),
                       "kept": m2.word(r.state, G.KEPT)}
            if moving:
                for w, pb, t_, v in a["poke"]:
                    if pb == b:
                        ad = FSC_L.cost + 4 * t_ + (G.WHOLE_OFF if w == "WHOLE" else 0)
                        old = m2.word(r.state, ad) or 0
                        m2.poke(r.state, ad, (old & ~G.COST_MASK & 0xFFFFFFFF) | (v & G.COST_MASK))
            m2.poke(r.state, G.TAIL, TAILP)
            m2.poke(r.state, G.MARK0, (base_of() - ent()) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base_of() + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, a["gmode"])
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            tr = tuple(t for t in (0, 1) if b in strikes[t])
            of = tuple(t for t in (0, 1) if b - gate in strikes[t])
            return fsc_frame(sound, machines, {0: (vib, notes[0], 1.0), 1: (vib1, notes[1], 1.0)}, trig=tr, offs=of)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        outs = {t: [np.asarray(rr["fsc_real"][b][t] if b < len(rr.get("fsc_real", [])) and t in rr["fsc_real"][b] else [0.0] * BLOCK, np.float32)
                    for b in range(nb)] for t in (0, 1)}
        return rr, outs, rows

    rr0, ref, rows0 = run(10_000, False)
    res = {}
    if a["idle"]:
        e_ = [rows0[b]["end"] - 10_000 for b in sorted(rows0) if "end" in rows0[b]]
        print(f"    ahead audit L {Lh} idle (two FASCIA slots, no note, GUARD {('SAFE', 'LOOSE', 'OFF')[a['gmode']]}, K {K}): our walk from entry to OURS_END, "
              f"blocks 4 on: min {min(e_[4:])}, max {max(e_[4:])}, the first four {e_[:4]}", flush=True)
        AUD_RES["idle"] = {"L": Lh, "ours": e_}
        return {"ok": True, "checks": {}, "numbers": {}}
    for E in a["entries"]:
        rr, got, rows = run(E, True)
        if not rr["ok"]:
            print(f"    ahead audit ENTRY {E}: did not run: {rr.get('halt')}", flush=True)
            continue
        verdict = {t: ["."] * nb for t in (0, 1)}
        tot = {t: {"clean": 0, "shifted": 0, "hole": 0, "crush": 0, "starts": 0, "strikes": len(strikes[t])} for t in (0, 1)}
        for t in (0, 1):
            for b in range(nb):
                if V.peak(ref[t][b]) <= 1e-6:
                    continue
                g = got[t][b]
                j = next((j for j in range(0, 7) if b - j >= 0 and np.array_equal(g, ref[t][b - j])), None)
                k = "clean" if j == 0 else "shifted" if j else "hole" if V.peak(g) <= 1e-7 else "crush"
                tot[t][k] += 1
                verdict[t][b] = {"clean": "c", "shifted": "s", "hole": "H", "crush": "X"}[k]
            for s0 in strikes[t]:                  # a note starts: its first sounding block of the reference is heard within 4 blocks
                r0 = next((b for b in range(s0, min(s0 + 4, nb)) if not np.array_equal(ref[t][b], ref[t][b - 1]) and V.peak(ref[t][b]) > 1e-6), None)
                if r0 is not None and any(V.peak(got[t][b]) > 1e-6 and verdict[t][b] in "cs" for b in range(r0, min(r0 + 4, nb))):
                    tot[t]["starts"] += 1
        ends = [rows[b]["end"] for b in sorted(rows) if "end" in rows[b]]
        worst = max(ends)
        late_frames = [b for b in sorted(rows) if "end" in rows[b] and rows[b]["end"] > P - TAILP]
        res[f"ENTRY {E}"] = {"L": Lh, "tracks": tot, "worst_end": worst, "P - TAIL": P - TAILP, "frames_past_P_minus_TAIL": late_frames,
                             "verdict": {t: "".join(v) for t, v in verdict.items()},
                             "C": {t: "".join(str(rows[b]["C"][t]) if rows[b]["C"] else "-" for b in sorted(rows)) for t in (0, 1)},
                             "rows": [{"b": b, **{k: v for k, v in rows[b].items()}} for b in sorted(rows)]}
        print(f"    ahead audit L {Lh} GUARD {('SAFE', 'LOOSE', 'OFF')[a['gmode']]} K {K} TAIL {TAILP} ENTRY {E} spike {a['spike']}:{a['spike_e']} every {a['every']} poke {a['poke']}: "
              + "; ".join(f"track {t}: clean {tot[t]['clean']}, shifted {tot[t]['shifted']}, holes {tot[t]['hole']}, crushed {tot[t]['crush']}" for t in (0, 1))
              + f"; worst end {worst} (P - TAIL {P - TAILP}); frames past it {len(late_frames)}", flush=True)
        for t in (0, 1):
            print(f"      track {t} blocks : {''.join(verdict[t])}", flush=True)
            print(f"      track {t} C      : {res[f'ENTRY {E}']['C'][t]}", flush=True)
        if a["dump"]:                              # --dump B0:B1: each track's peak, reference and got, and which reference block each got block equals
            b0_, b1_ = a["dump"]
            for t in (0, 1):
                for b in range(b0_, min(b1_, nb)):
                    eq = [j for j in range(-3, 8) if 0 <= b - j < nb and np.array_equal(got[t][b], ref[t][b - j])]
                    print(f"      dump t{t} b{b:3d}: ref peak {V.peak(ref[t][b]):.4g}  got peak {V.peak(got[t][b]):.4g}  got == ref[b - j] for j in {eq}"
                          f"  maxdiff {float(np.max(np.abs(got[t][b] - ref[t][b]))):.3g}", flush=True)
        if a["mem"]:
            hb = [b for b in sorted(rows) if "mem" in rows[b] and b >= nb - 12]
            av = {k_: sum(rows[b]["mem"][k_] for b in hb) / max(1, len(hb)) for k_ in AUD_MEM}
            res[f"ENTRY {E}"]["mem_last12"] = av
            print(f"      data accesses a frame, the last 12 frames' mean (every code, stock's too): {({k_: round(v_, 1) for k_, v_ in av.items()})}; "
                  f"docs/dsp-cost.md's unit model adds 0.95 x (4 x L2 + 10 x DDR) = {0.95 * (4 * av['l2'] + 10 * (av['ddr'] + av['ahead_span'])):.0f} cycles to the instructions", flush=True)
        if a["verbose"] > 1:
            for b in sorted(rows):
                r_ = rows[b]
                print(f"      b{b:3d} E {r_['E']:6d} C {r_['C']} whole {r_['whole']} cost {r_['cost']} hard {r_['hard']} end {r_.get('end')} skips {r_.get('skips1', 0) - r_['skips0']} kills {r_.get('kills1', 0) - r_['kills0']} kept {r_['kept']:#x}", flush=True)
    AUD_RES.update(res)
    return {"ok": True, "checks": {}, "numbers": {k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in res.items()}}
'''
RES = {}
MEM = {"l2": 0, "ddr": 0, "ahead_span": 0}
M.AUD, M.AUD_RES, M.AUD_MEM = A, RES, MEM
if A["mem"]:                                   # --mem 1: every data access counted by region (sharc_memmap.py's wrapping)
    import sharc_memmap as MM  # noqa: E402
    from dnfw.fascia import ahead as _AH  # noqa: E402
    _bind = M.fx.bind

    def _bound(*a_, **kw):
        r_ = _bind(*a_, **kw)
        import sharc_core.memory as mem
        if getattr(mem._dm_read, "_aud", None) is None:
            o_r, o_w = mem._dm_read, mem._dm_write

            def cnt(address):
                x = getattr(address, "value", address)
                if not isinstance(x, int):
                    return
                if MM.ALIAS <= x < MM.ALIAS + 0x400000:
                    x -= MM.ALIAS
                if MM.L2[0] <= x < MM.L2[1]:
                    MEM["l2"] += 1
                elif MM.DDR[0] <= x < MM.DDR[1]:
                    MEM["ahead_span" if _AH.AH <= x < _AH.END else "ddr"] += 1

            def r(state, address, width, *args, **kw2):
                cnt(address)
                return o_r(state, address, width, *args, **kw2)

            def w(state, address, width, value):
                cnt(address)
                return o_w(state, address, width, value)
            r._aud = w._aud = True
            for m_ in list(sys.modules.values()):
                for name, new, old in (("_dm_read", r, o_r), ("_dm_write", w, o_w)):
                    if getattr(m_, name, None) is old:
                        try:
                            setattr(m_, name, new)
                        except (AttributeError, TypeError):
                            pass
        return r_
    M.fx.bind = _bound
exec(compile(SRC, "step_aud_ahead", "exec"), M.__dict__)
M.step_ahead2 = M.step_aud_ahead
rc = M.main(args + ["--steps", "ahead2", "--no-selmap", "--tag", "audAHEAD"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
