"""Audit of render ahead at a machine change (arch/ahead; FADE_ON_CHANGE, the auditor's F11, v0.58): one FASCIA voice
held on track 4 (a pad, a low note), and at block --switch the track's machine becomes a stock one with no strike.
v0.58's fade starts from LASTS, the voice's last RENDERED sample; with render ahead the listener is AHEAD_L blocks
behind that sample. The script reads the track's own buffer (what stock's tail mixes) at the start of the next frame
and prints, around the change, each block's first and last sample and the step across each block boundary, beside the
largest step between two neighbouring samples inside the held note (the signal's own slope).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_ahead_switch.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--switch 30] [--nb 40] [--note 43] [--patch 08_glass_harmonica] [--json OUT.json]
GUARD SAFE, K 1, no stock load (the frame is empty: every block is rendered in its own frame, backlog 0).
"""
import json, sys, pathlib
args = sys.argv[1:]


def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default


A = dict(sw=int(opt("--switch", "30")), nb=int(opt("--nb", "40")), note=float(opt("--note", "43")),
         patch=opt("--patch", "08_glass_harmonica"), to=opt("--to", "stock"), strike=int(opt("--strike", "0")))   # --strike N: the new machine is struck N - 1 blocks after the change (1: on the change's block)   # --to strata (2026-12-15): the new machine is a walk machine (STRATA, no strike)
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_switch(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.perc import program as PPg
    from dnfw.sampler import machines as SMg
    from dnfw.fascia import ahead as AHm
    a = AUD
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    pad = fsc_audition()[a["patch"]][0]
    nb, S = a["nb"], a["sw"]
    b_now = {"b": 0}
    bufs = {}
    rings = {}

    def clock(r):
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b_now["b"] + 1) * P + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        b = b_now["b"]
        if b > 0:
            ad = m2.word(r.state, PPg.BUFFERS + 4 * 4) or 0
            bufs[b - 1] = [V.bits_f32(m2.word(r.state, ad + 4 * k) or 0) for k in range(BLOCK)]
            if AHm.AHEAD_L:                        # (2026-12-15) the slot's ring as the last frame left it: each entry's peak, and its backlog
                rings[b - 1] = ([max(abs(V.bits_f32(m2.word(r.state, AHm.RING + 4 * AHm.SLOT + e_ * 128 + 4 * k) or 0)) for k in range(BLOCK))
                                 for e_ in range(AHm.R)], m2.word(r.state, AHm.C + 4 * 4))
        m2.poke(r.state, G.MARK0, ((b + 1) * P) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int((b + 1) * P + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, 0)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})

    def fb(b):
        b_now["b"] = b
        spl_ = {}
        if a["to"] == "strata" and b >= S:
            from dnfw.strata import bench as STB_
            spl_ = {4: (STB_.panel_knobs(), a["note"])}
        return st_frame(sound, machines, spl_, trig=[4] if b == 2 or (a["strike"] and b == S + a["strike"] - 1) else [], offs=[],
                        fascias={4: (pad, a["note"], 1.0)} if b < S else {})
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    real = rr.get("fsc_real", [])
    same = sum(1 for b in range(4, S - 1) if b < len(real) and 4 in real[b] and [float(x) for x in real[b][4]] == [float(x) for x in bufs.get(b, [])])
    held = [x for b in range(S - 12, S - 3) for x in bufs[b]]
    slope = max(abs(held[i + 1] - held[i]) for i in range(len(held) - 1))
    peak = max(abs(x) for x in held)
    rows = []
    for b in range(S - 5, min(S + 4, nb - 1)):
        w, prev = bufs[b], bufs[b - 1]
        rows.append({"b": b, "first": w[0], "last": w[-1], "peak": max(abs(x) for x in w), "step_in": w[0] - prev[-1],
                     "max_step_inside": max(abs(w[i + 1] - w[i]) for i in range(BLOCK - 1))})
    for b in range(S - 3, min(S + 9, nb - 1)):
        tp = real[b].get(4) if b < len(real) else None
        rg = rings.get(b)
        print(f"      frame {b}: the runner's tap of track 4 peak {('%.5f' % max(abs(float(x)) for x in tp)) if tp is not None else 'none'}"
              + (f"; after it the slot's ring entries' peaks (entry = frame & 3) {['%.5f' % x for x in rg[0]]}, backlog {rg[1]}; the entry emitted this frame is {(b - AHm.AHEAD_L) & 3}" if rg else ""), flush=True)
    worst = max(rows, key=lambda r_: abs(r_["step_in"]))
    print(f"    ahead switch audit L {AHm.AHEAD_L} GUARD SAFE K 1 (FASCIA {a['patch']} note {a['note']} held on track 4, to {'a stock machine' if a['to'] == 'stock' else 'STRATA'} at block {S}, {('struck %d blocks later' % (a['strike'] - 1)) if a['strike'] else 'no strike'}): "
          f"the buffer read at the next frame's start equals the runner's tap on {same} of {S - 5} held blocks; the held note's peak {peak:.5f}, its largest sample-to-sample step {slope:.5f}; "
          f"the largest step across a block boundary around the change {worst['step_in']:+.5f} at block {worst['b']} ({abs(worst['step_in']) / max(slope, 1e-12):.1f} x the note's own slope, {abs(worst['step_in']) / max(peak, 1e-12):.2f} of its peak)", flush=True)
    for r_ in rows:
        print(f"      b{r_['b']:3d}{' <- the change' if r_['b'] == S else ''}: first {r_['first']:+.5f} last {r_['last']:+.5f} peak {r_['peak']:.5f} step in {r_['step_in']:+.5f} largest step inside {r_['max_step_inside']:.5f}", flush=True)
    AUD_RES.update({"L": AHm.AHEAD_L, "rows": rows, "slope": slope, "peak": peak, "tap_equal_blocks": same,
                    "blocks": {b: bufs[b] for b in range(S - 5, min(S + 4, nb - 1))}})
    return {"ok": True, "checks": {}, "numbers": {}}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_switch", "exec"), M.__dict__)
M.step_mswitch = M.step_aud_switch
rc = M.main(args + ["--steps", "mswitch", "--no-selmap", "--tag", "audAHSW"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
