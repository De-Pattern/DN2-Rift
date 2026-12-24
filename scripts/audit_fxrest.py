"""The send effects' rest (fxrest.asm, 0.62-t15) attacked (2026-12-24, report 71). RIFT's `step_fxrest` on the tip with trials put in
before its own scenes (the step then returns early with them):

  A  the sends the guard reads at the walk's entry (PERC_SW) against the same words where the first effect is called, block by
     block, while one of track 1's settings after another is moved in the frame (which words are the sends, and are they final
     when the guard reads them)
  B  never at rest, the reverb's settings moved: fxrest's RAN word at each block's end (an effect left open is closed in the next
     frame, a whole frame long) and the three costs it measured
  C  a cost forced high (AUD_POKE, default 400,000) with a chorus send open: at rest (does the word fall?), then running
  D  the tempo word moved while all three rest: which of them run
  E  (AUD_ONLY=E) fxrest's own EMUCLK reads on the runner's memory clock (x AUD_K, default 1.0; no scene moves them: every
     other scene's clock sets R8 after `R8 = EMUCLK;` in perc, smp and fascia only): the three costs it measures, never at
     rest, silent and with a burst; then one reading with 300,000 added (an interrupt in the stretch), then rest with a send open

    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_fxrest.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import inspect, json, os, sys, textwrap
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
src = textwrap.dedent(inspect.getsource(M.step_fxrest))


def rep(a, b):
    global src
    assert src.count(a) == 1, (src.count(a), a)
    src = src.replace(a, b)


rep("            if move and b >= move[0]:\n", "            if AUD.get('frame'):\n                AUD['frame'](f, b)\n            if move and b >= move[0]:\n")
rep("            state = r\n            rows.append(row)\n",
    "            state = r\n            row['ranw'] = m2.word(r.state, FX.RAN) or 0\n"
    "            row['cost'] = [m2.word(r.state, FX.rec(k) + 4 * FX.R_COST) or 0 for k in range(3)]\n"
    "            row['age'] = [m2.word(r.state, FX.rec(k) + 4 * FX.R_AGE) or 0 for k in range(3)]\n"
    "            row['spent'] = m2.word(r.state, FX.SPENT) or 0\n            rows.append(row)\n")
TRIALS = r'''
    import struct as _s
    from dnfw.waverider import frame as _FR
    SENDW = [e.sends + 4 * t for e in E3 for t in range(16)] + [FX.INPUT_SENDS[0] + 4 * j for j in range(6)] + [FX.CHORUS_TO_DELAY, FX.CHORUS_TO_REVERB, FX.DELAY_TO_REVERB]
    aud = {}
    if os.environ.get('AUD_ONLY') == 'E':
        K_ = float(os.environ.get('AUD_K', '1.0'))
        spec = json.loads((SHARC / "fxrest.json").read_text(encoding="utf-8"))
        srcl = [ln.split("//", 1)[0].strip() for ln in (SHARC / "fxrest.asm").read_text().splitlines()]
        srcl = [c_ for c_ in srcl if c_ and not c_.startswith(".") and not c_.endswith(":")]
        offs = spec["instruction_offsets"]
        assert len(offs) == len(srcl), (len(offs), len(srcl))
        base_ = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
        after = {base_ + offs[k_ + 1] // 2: c_[:2] for k_, c_ in enumerate(srcl) if c_ in ("R4 = EMUCLK;", "R1 = EMUCLK;")}
        counts, undo = _count_memory()
        counts["on"] = True
        cur = {"b": 0, "spike": None}
        def cyc(r):
            return int(K_ * (getattr(r, "steps_n", 0) + 0.9 * (4 * counts["L2"] + 10 * counts["DDR"])))
        def mk(reg):
            def clock(r):
                v = cyc(r)
                if reg == "R4" and cur["spike"] == cur["b"] and not cur.get("done"):
                    v += 300000; cur["done"] = True
                r.state.uregs[fx.UREG_CODES[reg]] = fx.Const(v & 0xFFFFFFFF)
            return clock
        def abE(sends=False, rest_from=None):
            def ab(hooks, b, row):
                cur["b"] = b
                for sw_, reg in after.items():
                    hooks[sw_] = mk(reg)
                def at_perc(r):
                    m2.poke(r.state, G.MARK0, (b + 1) * 666_667)
                    for a_ in SENDW:
                        m2.poke(r.state, a_, 0x3F000000 if (sends and a_ == E3[0].sends + 8) else 0)
                    if rest_from is not None and b == rest_from:
                        for k_ in range(3):
                            m2.poke(r.state, FX.rec(k_) + 4 * FX.R_AGE, FAR)
                def aft(r):
                    row['held'] = (m2.word(r.state, FX.TAILX) or 0) - (m2.word(r.state, G.TAIL) or 0)
                    row['limit'] = m2.word(r.state, G.LIMIT) or 0
                    row['spent_last'] = m2.word(r.state, FX.SPENT_LAST) or 0
                hooks[dsp.PERC_SW], hooks[dsp.PING_SW] = at_perc, aft
            return ab
        if os.environ.get('AUD_G'):
            # G: the stretches themselves on the same clock: each effect's call, the plate's end, stock's caller going on; at rest too
            def abG(hooks, b, row):
                cur["b"] = b
                row['t'] = {}
                for sw_, reg in after.items():
                    hooks[sw_] = mk(reg)
                for k_, e in enumerate(E3):
                    old = hooks[e.stock]
                    hooks[e.stock] = lambda r, k_=k_, old=old: (old(r), row['t'].setdefault(('call', k_), cyc(r)))
                    first_ = hooks[e.site] if e.site in hooks else None
                    hooks[e.site] = lambda r, k_=k_, f_=first_: ((f_(r) if f_ else None), row['t'].setdefault(('site', k_), cyc(r)))
                    for q_ in range(7, 12):
                        old2 = hooks[e.site + q_]
                        hooks[e.site + q_] = lambda r, k_=k_, old2=old2: (old2(r), row['t'].setdefault(('back', k_), cyc(r)))
                hooks[base_] = lambda r: row['t'].setdefault(('plate_end',), cyc(r))
                hooks[MV_RESUME] = lambda r: row['t'].setdefault(('resume',), cyc(r))
            from dnfw.mverb import program as _MV
            MV_RESUME = _MV.RESUME_SW
            out_ = {}
            for name_, kw in (("running", {}), ("at rest", {"rest_at": 1})):
                q, _ = play(settled, n=6, hit=(), at_block=abG, **kw)
                t = q[4]['t']
                g = lambda *k: t.get(k)
                d = lambda a_, b_: (None if a_ is None or b_ is None else b_ - a_)
                out_[name_] = {"cost words": q[4]['cost'], "ran": sorted(q[4]['ran']),
                    "chorus: site to stock's caller going on": d(g('site', 0), g('back', 0)), "chorus: call to the delay's site": d(g('call', 0), g('site', 1)),
                    "delay: site to caller": d(g('site', 1), g('back', 1)), "delay: call to the reverb's site": d(g('call', 1), g('site', 2)),
                    "reverb: site to caller": d(g('site', 2), g('back', 2)), "reverb: call to the plate's end": d(g('call', 2), g('plate_end')),
                    "reverb: the plate's end to stock's caller going on": d(g('plate_end'), g('back', 2)), "reverb: resume to caller": d(g('resume'), g('back', 2)),
                    "the three, first site to the reverb's caller going on": d(g('site', 0), g('back', 2))}
            undo()
            print('AUDIT G', json.dumps(out_), flush=True)
            return {"ok": True, "audit": out_}
        try:
            q, _ = play(settled, n=14, hit=(), at_block=abE())
            aud['E silent, never at rest: costs by block'] = [x['cost'] for x in q]
            aud['E silent: spent at the block ends'] = [x['spent'] for x in q]
            q, _ = play(settled, n=HIT + 10, at_block=abE())
            aud['E a burst at block %d: costs by block' % HIT] = [x['cost'] for x in q]
            cur["spike"], cur["done"] = 6, False
            q, st_ = play(settled, n=40, hit=(), at_block=abE(sends=True, rest_from=12))
            aud['E one reading 300,000 long at block 6, a chorus send open, at rest from block 12: (block, ran, costs, held, LIMIT)'] = [
                (b, sorted(x['ran']), x['cost'], x.get('held'), x.get('limit')) for b, x in enumerate(q) if b in (4, 5, 6, 7, 8, 11, 12, 13, 20, 39)]
        finally:
            undo()
        print('AUDIT E', json.dumps(aud), flush=True)
        return {"ok": True, "audit": aud}
    # A
    idx = [i for i in range(25, 100) if i not in (93, 94)]
    def fa(f, b):
        if b >= 2:
            i = idx[(b - 2) // 2 % len(idx)]
            if (b - 2) // 2 < len(idx):
                _s.pack_into("<H", f, _FR.slot_offset(0, i), 0x5500)
    AUD['frame'] = fa
    seenA = []
    def abA(hooks, b, row):
        first = hooks[E3[0].site]
        def at_perc(r):
            row['s_perc'] = [m2.word(r.state, a_) or 0 for a_ in SENDW]
        def at_fx(r):
            first(r)
            row['s_fx'] = [m2.word(r.state, a_) or 0 for a_ in SENDW]
        hooks[dsp.PERC_SW], hooks[E3[0].site] = at_perc, at_fx
    rowsA, _ = play(settled, n=2 + 2 * len(idx) + 4, hit=(), at_block=abA)
    late, moved = [], []
    prev = None
    for b, x in enumerate(rowsA):
        sp, sf = x.get('s_perc'), x.get('s_fx')
        if sp is None or sf is None:
            late.append((b, 'no reading', sp is None, sf is None)); continue
        d = [(hex(SENDW[j]), hex(sp[j]), hex(sf[j])) for j in range(len(SENDW)) if sp[j] != sf[j]]
        if d:
            late.append((b, d))
        if prev is not None:
            m_ = [(hex(SENDW[j]), hex(prev[j]), hex(sf[j])) for j in range(len(SENDW)) if prev[j] != sf[j]]
            if m_:
                moved.append((b, idx[(b - 2) // 2] if 0 <= (b - 2) // 2 < len(idx) else None, m_))
        prev = sf
    aud['A'] = {'late (the guard read another value than the effect used)': late, 'moved (block, the setting moved in the frame, words)': moved,
                'send words at the end': [hex(v) for v in prev[:48]]}
    AUD['frame'] = None
    print('AUDIT A', json.dumps(aud['A']), flush=True)
    # B
    def fb(f, b):
        for i, v in ((41, (b * 0x1100) & 0x7F00), (42, 0x7F00 if b % 2 else 0), (43, (b * 0x900) & 0x7F00), (46, 0 if b % 3 == 0 else 0x7F00), (47, 0 if b % 4 == 0 else 0x7F00)):
            _s.pack_into("<H", f, PLATE_FRAME_PRE + 2 * (i - 41), v)
    AUD['frame'] = fb
    rowsB, _ = play(settled, n=40)
    AUD['frame'] = None
    aud['B'] = {'RAN at the block ends (0: closed)': sorted({x['ranw'] for x in rowsB}), 'ran': sorted({tuple(sorted(x['ran'])) for x in rowsB}),
                'costs, first and last block': [rowsB[0]['cost'], rowsB[-1]['cost']], 'costs highest': [max(x['cost'][k] for x in rowsB) for k in range(3)],
                'spent by block': [x['spent'] for x in rowsB]}
    rowsB2, _ = play(settled, n=40, hit=())
    aud['B']['settings still, silent: costs first/last, highest'] = [rowsB2[0]['cost'], rowsB2[-1]['cost'], [max(x['cost'][k] for x in rowsB2) for k in range(3)]]
    print('AUDIT B', json.dumps(aud['B']), flush=True)
    # C
    POKE = int(os.environ.get('AUD_POKE', 400000))
    def mkC():
        def abC(hooks, b, row):
            def at_perc(r):
                m2.poke(r.state, G.MARK0, (b + 1) * 666_667)
                if b == 2:
                    m2.poke(r.state, FX.rec(0) + 4 * FX.R_COST, POKE)
                for a_ in SENDW:
                    m2.poke(r.state, a_, 0x3F000000 if a_ == E3[0].sends + 8 else 0)
            def after(r):
                row['held'] = (m2.word(r.state, FX.TAILX) or 0) - (m2.word(r.state, G.TAIL) or 0)
                row['limit'] = m2.word(r.state, G.LIMIT) or 0
            hooks[dsp.PERC_SW], hooks[dsp.PING_SW] = at_perc, after
        return abC
    rest, _ = play(settled, n=40, hit=(), rest_at=1, at_block=mkC())
    run_, _ = play(settled, n=40, hit=(), at_block=mkC())
    aud['C'] = {'poke': POKE,
                'at rest, a chorus send open: (block, ran, chorus cost, held, LIMIT)': [(b, sorted(x['ran']), x['cost'][0], x.get('held'), x.get('limit')) for b, x in enumerate(rest) if b in (1, 2, 3, 10, 20, 39)],
                'running: (block, ran, chorus cost, held, LIMIT)': [(b, sorted(x['ran']), x['cost'][0], x.get('held'), x.get('limit')) for b, x in enumerate(run_) if b in (1, 2, 3, 10, 20, 39)]}
    print('AUDIT C', json.dumps(aud['C']), flush=True)
    # D
    def abD(hooks, b, row):
        first = hooks[E3[0].site]
        def at_fx(r):
            first(r)
            if b == 0:
                AUD['tempo0'] = m2.word(r.state, FX.TEMPO) or 0
            if b >= 5:
                m2.poke(r.state, FX.TEMPO, AUD['tempo0'] ^ (1 + (b & 1)))
        hooks[E3[0].site] = at_fx
    rowsD, _ = play(settled, n=12, hit=(), rest_at=1, at_block=abD)
    aud['D'] = {'tempo word': hex(AUD.get('tempo0', 0)), 'ran by block (the tempo word moved from block 5, its lowest bits, every block)': [sorted(x['ran']) for x in rowsD],
                'ages at the end': rowsD[-1]['age']}
    print('AUDIT D', json.dumps(aud['D']), flush=True)
    return {"ok": True, "audit": aud}
'''
rep("    echo = m2.word(settled.state, TIME) or 0\n", TRIALS + "    echo = m2.word(settled.state, TIME) or 0\n")
M.AUD = {}
ns = M.__dict__
ns.setdefault("json", json); ns.setdefault("os", os)
exec(compile(src, "step_fxrest_audit", "exec"), ns)
rc = M.main(args + ["--steps", "fxrest", "--no-selmap", "--tag", "audFXR"])
