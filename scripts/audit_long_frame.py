"""Audit F3: what one long frame does to the guard's LIMIT (the SHARC runner, the DSP's own code).

Each block the clock's words are set as a 666,667-cycle frame would leave them and idle_load's AFTER is moved on
by our time plus a stock tail: BASE on every block but one, SPIKE on block AT. LIMIT, HARD and TAIL are read at
the sample machines' entry, and compared with the integer recursion read off guard.tail_limit. The recursion is
then run on to say how long the sag lasts.

    DT2_SECTIONS=../sec111 PYTHONPATH=src:scripts PYPY scripts/audit_long_frame.py --image ../Digitone_II_OS1.11.syx \
        [--blocks 40] [--base 190000] [--spike 450000] [--at 8] [--json OUT]
"""
import json, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
BLOCKS, BASE, SPIKE, AT = int(opt("--blocks", 40)), int(opt("--base", 190000)), int(opt("--spike", 450000)), int(opt("--at", 8))
LAST = int(opt("--frames", 1))            # how many frames in a row read SPIKE (1: one long frame)
OUT = opt("--json", "")
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
P = 666_667

def model(tails, ours=100_000):
    from dnfw.perc import guard as G
    two = getattr(G, "TAIL_TWO", False)
    tail, r1, out = 0, 0, []
    for d in tails:
        if 0 < d < (P >> 1) + (P >> 3) + (P >> 4):
            if two:
                d, r1 = min(d, r1), d
            tail = max(tail, d)
        tail -= tail >> 12
        lim = min((P >> 1) + (P >> 4) + (P >> 5) + (P >> 7), max(P - tail - (P >> 3), P >> 2))
        hard = max(lim, P - tail - (P >> 4)) if tail else max(lim, P - (P >> 2))
        out.append((lim, hard, tail))
    return out

def step(init, sound, machines, blocks):
    from dnfw.perc import guard as G
    from dnfw.waverider import dsp
    m2 = M.m2
    tails = [SPIKE if AT <= b < AT + LAST else BASE for b in range(BLOCKS)]
    blk, got = {"b": -1}, []
    def at_perc(r):
        blk["b"] += 1
        mark0 = m2.word(r.state, G.MARK0) or 0
        m2.poke(r.state, G.PREV, (mark0 - P) & 0xFFFFFFFF)
        pm = m2.word(r.state, G.PREV_MARK) or 0
        m2.poke(r.state, G.OURS_END, (pm + 100_000) & 0xFFFFFFFF)
        pa = m2.word(r.state, G.PREV_AFTER) or 0
        m2.poke(r.state, G.AFTER, (pa + 100_000 + tails[min(blk["b"], BLOCKS - 1)]) & 0xFFFFFFFF)
    def at_smp(r):
        got.append((m2.word(r.state, G.LIMIT) or 0, m2.word(r.state, G.HARD) or 0, m2.word(r.state, G.TAIL) or 0))
    fb = lambda b: M.base_frame(sound, machines).to_bytes()
    rr = M.run_blocks(init, fb, BLOCKS, extra_hooks={dsp.PERC_SW: at_perc, dsp.SMP_SW: at_smp})
    rr.pop("state", None)
    want = model(tails)
    same = [g == w for g, w in zip(got, want)]
    # the recursion run on: frames until a voice expected at E fits again above an entry of ENTRY
    long_tails = [SPIKE if AT <= b < AT + LAST else BASE for b in range(6000)]
    lm = model(long_tails)
    back = {}
    for entry, e in ((222_000, 62_000), (222_000, 108_000), (222_000, 30_000)):
        fits = [lim - entry >= e for lim, _, _ in lm]
        before = fits[AT - 1]
        first_out = next((k for k in range(AT, 6000) if not fits[k]), None)
        n = None if first_out is None else next((k for k in range(first_out, 6000) if fits[k]), None)
        back[f"entry {entry} expect {e}"] = {"fit before": before, "first block out": first_out,
                                             "blocks out": 0 if first_out is None else None if n is None else n - first_out,
                                             "seconds": 0 if first_out is None else None if n is None else round((n - first_out) / 1500, 3)}
    numbers = {"dsp (LIMIT, HARD, TAIL) by block": got, "model": want[:BLOCKS], "recovery": back,
               "LIMIT before, at and after the long frame": [got[AT - 1][0], got[AT][0], got[-1][0]] if len(got) > AT else None}
    checks = {"every block returns": bool(rr["ok"]),
              "the DSP's LIMIT, HARD and TAIL equal the recursion on every block": len(got) == BLOCKS and all(same),
              "LIMIT stays above the stock's entry (222,000) through the long frame": len(got) > AT and min(g[0] for g in got[AT:]) >= 222_000}
    print("    long frame:", json.dumps(numbers["LIMIT before, at and after the long frame"]), json.dumps(back), flush=True)
    if OUT:
        pathlib.Path(OUT).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1))
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}

M.step_sanitize = lambda init, sound, machines: step(init, sound, machines, BLOCKS)
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audF3"]))
