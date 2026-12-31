"""The Stability Auditor (2026-12-31, report 98): words that are no numbers, and finite words too large, in the send effects'
inputs. RIFT's `step_fxrest` with trials put in before its own scenes (the step then returns early with them). It runs
whatever tree it stands in: the candidate (no guard at the effects' inputs) or a scratch tree with DN2 mk2's guard
(`b7e0f4fb`, `wr_fx_iloud`) ported. Two programs each time: the BUILD (fxrest's three calls) and PLAIN (the same image with
stock's own three calls back).

  mk2    DN2 mk2's own test: six bad words (NaN, a signalling NaN, both infinities) over the burst's second block, all three
         inputs; and the same run with zeros in those six places
  alone  the effects at rest, every input zeros but ONE word of ONE effect's input in ONE block (a quiet NaN in word 63):
         which effects ran, which outputs are ever broken
  awake  the same with the effects never at rest
  big    one block of a finite value (AUD_BIG, a comma list; default 1e19,1e30,3e38) in all 64 words of all three inputs

Per row and effect: the blocks it ran, the blocks whose output holds a word that is no number, whether the LAST block's does,
and the largest finite |output| of the last block.

    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_fx_nan.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
    AUD_ROWS=mk2,alone,awake,big   AUD_SETTLE=40   AUD_N=40 (blocks after the bad one)   AUD_PLAIN=0 leaves the control out   AUD_LINES=0 skips the count of the delay's lines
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


rep("                        m2.poke(r.state, e.inp + 4 * j, noise[64 * (b - HIT) + j] if on else 0)\n",
    "                        v_ = noise[64 * (b - HIT) + j] if on else 0\n"
    "                        bad_ = AUD.get('bad') or {}\n"
    "                        if (k, b) in bad_ and j in bad_[(k, b)]:\n"
    "                            v_ = bad_[(k, b)][j]\n"
    "                        m2.poke(r.state, e.inp + 4 * j, v_)\n")
TRIALS = r'''
    import struct as _s
    ROWS = os.environ.get('AUD_ROWS', 'mk2,alone,awake,big').split(',')
    SET_N, N_AFTER = int(os.environ.get('AUD_SETTLE', 40)), int(os.environ.get('AUD_N', 40))
    WITH_PLAIN = os.environ.get('AUD_PLAIN', '1') != '0'
    AUD['bad'] = None
    _, st_build = play(init, n=SET_N, hit=())
    progs = {'build': st_build}
    if WITH_PLAIN:
        _, st_plain = play(init_on(snap, m2mach, plain_img, warm=True), n=SET_N, hit=())
        progs['plain'] = st_plain

    def nonum(w):
        return w & 0x7F800000 == 0x7F800000

    def tell(rows):
        out = {}
        for k in range(3):
            brk = [b for b, x in enumerate(rows) if any(nonum(w) for w in x['out'].get(k, []))]
            last = [abs(_s.unpack('<f', _s.pack('<I', w))[0]) for w in rows[-1]['out'].get(k, []) if not nonum(w)]
            out[E3[k].name] = {'ran': sum(k in x['ran'] for x in rows), 'broken blocks': len(brk), 'first': brk[0] if brk else None, 'whole blocks from the bad one on': [b for b, x in enumerate(rows) if b >= HIT and not any(nonum(w) for w in x['out'].get(k, []))][:12],
                               'last block broken': bool(brk) and brk[-1] == len(rows) - 1, 'last block, largest finite': max(last) if last else None}
        return out

    def go(name, bad, **kw):
        res = {}
        for pn, st in progs.items():
            AUD['bad'] = bad
            rows, end_ = play(st, n=HIT + 1 + N_AFTER, **kw)
            AUD['bad'] = None
            res[pn] = tell(rows)
            if os.environ.get('AUD_LINES', '1') != '0' and ('delay' in name or name == 'mk2'):
                # the delay's two lines, every 4th word of the 524,288 (a NaN written there comes back at the delay's time, and again with its feedback)
                res[pn]['delay lines, words that are no numbers (of every 4th)'] = [sum(nonum(m2.word(end_.state, ln + 4 * j) or 0) for j in range(0, LINE_N, 4)) for ln in LINE]
            AUD.setdefault('rows', {})[(name, pn)] = rows
        print('AUDIT', name, json.dumps(res), flush=True)
        return res
    aud = {}
    if 'mk2' in ROWS:
        BAD = {0: 0x7FC00000, 5: 0x7F800000, 31: 0xFF800000, 32: 0xFFC00001, 47: 0x7F800001, 63: 0x7FFFFFFF}
        aud['mk2'] = go('mk2', {(k, HIT + 1): BAD for k in range(3)})
        aud['mk2 zeros'] = go('mk2 zeros', {(k, HIT + 1): dict.fromkeys(BAD, 0) for k in range(3)})
        same = {pn: all(x['out'] == y['out'] for x, y in zip(AUD['rows'][('mk2', pn)], AUD['rows'][('mk2 zeros', pn)])) for pn in progs}
        aud['mk2: the bad run is the zeros run bit for bit'] = same
        print('AUDIT mk2 same as zeros', json.dumps(same), flush=True)
    for k in range(3):
        if 'alone' in ROWS or 'alone' + E3[k].name in ROWS:       # (AUD_ROWS=alonedelay: that effect's row only)
            aud[f'alone, at rest, into the {E3[k].name}'] = go(f'alone rest {E3[k].name}', {(k, HIT): {63: 0x7FC00000}}, hit=(), rest_at=1)
        if 'awake' in ROWS:
            aud[f'alone, awake, into the {E3[k].name}'] = go(f'alone awake {E3[k].name}', {(k, HIT): {63: 0x7FC00000}}, hit=())
    if 'alone' in ROWS:
        z = {}
        for pn, st in progs.items():
            rows, _ = play(st, n=HIT + 1 + N_AFTER, hit=(), rest_at=1)
            z[pn] = {E3[k].name: all(x['out'] == y['out'] for x, y in zip(AUD['rows'][(f'alone rest {E3[k].name}', pn)], rows)) for k in range(3)}
        aud['alone at rest: the run is the silent run bit for bit'] = z
        print('AUDIT alone same as silent', json.dumps(z), flush=True)
    if 'big' in ROWS:
        for big in [float(x) for x in os.environ.get('AUD_BIG', '1e19,1e30,3e38').split(',')]:
            bits = _s.unpack('<I', _s.pack('<f', big))[0]
            aud[f'big {big:g}'] = go(f'big {big:g}', {(k, HIT): dict.fromkeys(range(64), bits) for k in range(3)}, hit=())
    return {"ok": True, "audit": aud}
'''
rep('    a, _ = play(pr["state"], n=HIT + 24)          # (cold: the settings move)\n',
    TRIALS + '    a, _ = play(pr["state"], n=HIT + 24)          # (cold: the settings move)\n')
M.AUD = {}
ns = M.__dict__
ns.setdefault("json", json); ns.setdefault("os", os)
exec(compile(src, "step_fxrest_audit", "exec"), ns)
rc = M.main(args + ["--steps", "fxrest", "--no-selmap", "--tag", os.environ.get("AUD_TAG", "audFXN")])
