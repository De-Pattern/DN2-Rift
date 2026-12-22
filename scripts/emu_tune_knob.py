"""2026-12-21 (the owner: "make tune on these engines behave like the stock synth machine's tune knob", and "stepped to
detented increments just like stocks are when FUNC is held"): each RIFT machine's TUNE turned by its own encoder against
stock WaveTone's TUNE (the same record, 238, frame slot 25) on the ColdFire emulator (emu_encoder_trace.py; the modified
ColdFire alone, no DSP).

For each turn (TURNS: a plain turn, slow and fast, up and down; the same with [FUNC] held; with the encoder pushed) the
reference is a stock WaveTone track's TUNE on the build itself, at several phases of the turn against the timer wheel's
flush (LEADS), as emu_fine_knob's FREQ references. What must hold, per machine:
  - every knob step whose inputs a reference step had made the same change of the sound's word;
  - the value ends in stock's -60..+60 semitones;
  - with [FUNC] held, it moved, and every value it passed is a whole semitone (from 0);
  - record 238's range, default, flag, formatter and value type are the same after the turn as on the WaveTone track.
A fast turn is one or two bundles: few of its steps have a stock twin, so it checks the range and those few
(2026-12-21: over every turn 272 of 280 steps twinned, none differed). PASS/FAIL on the last line. --break offby1:
the negative control (must FAIL on the slow turns; a fast turn alone may not see it).
Usage: emu_tune_knob.py --build out/t10.syx [--machines FASCIA,CONTOUR] [--json OUT]"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from emu_fine_knob import inputs                                # noqa: E402

LEADS = tuple(156_000 * k for k in range(8))
LEADS_FAST = tuple(52_000 * k for k in range(24))   # a fast turn is one bundle: its phase decides what it holds (emu_fine_knob's)
WAVETONE, WT_PAGE_TAPS = 1, 0             # (the snapshot is on SYN's first page: a tap goes on to the next)
TUNE_REC, TUNE_SLOT, ZERO, LO, HI = 238, 25, 0x4000, 4 << 8, 124 << 8
FUNC = 17
MIN_SHARED = 0.6
# name: (plan, gap, held: None, FUNC or "push")
TURNS = {
    "plain": ("1*16", 1_000_000, None),
    "plain-down": ("-1*16", 1_000_000, None),
    "plain-fast": ("1*24", 50_000, None),
    "func": ("1*12", 1_000_000, FUNC),
    "func-down": ("-1*12", 1_000_000, FUNC),
    "push": ("1*12", 1_000_000, "push"),
}


def machines() -> dict:
    """name -> (type, taps of [SYN] to TUNE's page, its encoder), from each machine's own pages"""
    from dnfw.contour import machines as CTR
    from dnfw.fascia import machines as FSC
    from dnfw.fascia2 import machines as FS2
    from dnfw.junction import machines as JUN
    from dnfw.spall import machines as SPL
    from dnfw.strata import machines as STR
    out = {}
    for M in (FSC, CTR, JUN, SPL, STR):
        pages = (FS2 if M is FSC and not FSC.FASCIA_V1 else M).PAGES        # FASCIA 2's pages, on FASCIA's type
        for k, (_t, page) in enumerate(pages.items()):
            if "TUNE" in page:
                rows = getattr(M, "OWN_SLOTS", M.SLOTS)
                assert rows["TUNE"][:2] == (TUNE_REC, TUNE_SLOT), (M.LONG, rows["TUNE"])
                out[M.LONG.upper()] = (M.TYPE, k, page.index("TUNE"))
    return out


def trace(a, out, typ, taps, enc, turn, lead):
    plan, gap, hold = TURNS[turn]
    cmd = [sys.executable, "-u", str(HERE / "emu_encoder_trace.py"), "--build", a.build, "--machine", str(typ),
           "--rest", "0", "--records", str(TUNE_REC), "--regs", "0x400675c4", "--slot", str(TUNE_SLOT),
           "--page", "0,1", "--taps", str(taps), "--enc", str(enc), f"--detents={plan}", "--gap", str(gap),
           "--lead", str(lead), "--set", hex(ZERO), "--warm", "--json", str(out)]
    if hold is not None:
        cmd += ["--hold", str(41 + enc if hold == "push" else hold)]
    if a.snapshot:
        cmd += ["--snapshot", a.snapshot]
    p = subprocess.run(cmd, capture_output=True, text=True, env=os.environ)
    if p.returncode != 0 or not out.exists():
        raise SystemExit(f"FAIL: the trace did not run ({out.name}): {(p.stdout + p.stderr)[-800:]}")
    d = json.loads(out.read_text())
    steps = [(e[3], tuple(e[4])) for e in d["log"] if e[0] == "step"]
    outs = [int(e[3][0], 16) for e in d["log"] if e[0] == "regs 0x400675c4"]
    outs = [o - (1 << 32) if o >> 31 else o for o in outs]
    recs = {int(e[3][1], 16) for e in d["log"] if e[0] == "setter"}
    if recs - {TUNE_REC}:
        raise SystemExit(f"FAIL: {out.name}: the encoder turned records {sorted(recs)}, not TUNE's {TUNE_REC}")
    if len(outs) != len(steps):
        raise SystemExit(f"FAIL: {out.name}: {len(steps)} knob steps but {len(outs)} returns logged")
    return d, list(zip(steps, outs))


def judge(a, turn, refs, name, got, pool) -> dict:
    d, tch = got
    if a.brk == "offby1":
        tch = [(st, dv + 1) for st, dv in tch]
    bad, shared, fmap = [], 0, {}
    for rd, rch in pool:
        for st, dv in rch:
            fmap.setdefault(inputs(st), set()).add(dv)
    for key, outs in fmap.items():
        if len(outs) > 1:
            bad.append(f"stock's own steps with inputs {key} made {sorted(outs)}: the inputs do not decide it")
    for k, (st, dv) in enumerate(tch):
        if inputs(st) in fmap:
            shared += 1
            if dv not in fmap[inputs(st)]:
                bad.append(f"step {k} {st}: {dv:+d}, stock made {sorted(fmap[inputs(st)])}")
    vals = [d["start"]["value"]] + [s["value"] for s in d["steps"]] + [d["end"]["value"]]
    if vals[0] != ZERO:
        bad.append(f"started at {vals[0]:#06x}, not 0")
    if vals[-1] == ZERO:
        bad.append("the turn moved nothing")
    if not all(LO <= v <= HI for v in vals):
        bad.append(f"left stock's range: {[hex(v) for v in vals]}")
    if TURNS[turn][2] == FUNC and any(v & 0xFF for v in vals):
        bad.append(f"[FUNC] held: not whole semitones: {[hex(v) for v in vals]}")
    r, r0 = d["records_after"][str(TUNE_REC)], refs[0][0]["records_after"][str(TUNE_REC)]
    if r != r0:
        bad.append(f"record {TUNE_REC} is not stock's: {r} vs {r0}")
    # (a fast turn is one or two bundles, whose counts depend on the encoder's and the wheel's phase: every step with a
    # stock twin must match, but few have one. 2026-12-21: 272 of 280 steps twinned over all turns, none differed)
    if TURNS[turn][1] >= 200_000 and shared < MIN_SHARED * len(tch):
        bad.append(f"only {shared} of {len(tch)} steps had a stock step's inputs")
    return {"machine": name, "turn": turn, "steps": len(tch), "shared": shared, "end": vals[-1],
            "stock_ends": sorted({rd["end"]["value"] for rd, _ in refs}), "bad": bad}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", default=None)
    p.add_argument("--json", default=None)
    p.add_argument("--jobs", type=int, default=10)
    p.add_argument("--machines", default="all")
    p.add_argument("--turns", default=",".join(TURNS))
    p.add_argument("--break", dest="brk", default=None, choices=("offby1",))
    a = p.parse_args()
    ms = machines()
    if a.machines != "all":
        ms = {n: ms[n] for n in a.machines.split(",")}
    turns = a.turns.split(",")
    work = pathlib.Path(a.json or "out/tune_knob.json").with_suffix("")
    work.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        leads = {t: LEADS_FAST if TURNS[t][1] < 200_000 else LEADS for t in turns}
        ref = {(t, ld): ex.submit(trace, a, work / f"stock-{t}-{ld}.json", WAVETONE, WT_PAGE_TAPS, 0, t, ld)
               for t in turns for ld in leads[t]}
        tgt = {(n, t): ex.submit(trace, a, work / f"{n}-{t}.json", ty, taps, enc, t, 0)
               for n, (ty, taps, enc) in ms.items() for t in turns}
        pool = [ref[k].result() for k in ref]   # every stock step of every turn: stock's change for each inputs
        res = [judge(a, t, [ref[t, ld].result() for ld in leads[t]], n, tgt[n, t].result(), pool) for n in ms for t in turns]
    for r in res:
        print(("  ok    " if not r["bad"] else "  FAIL  ") + f"{r['machine']} {r['turn']}: {r['steps']} steps, "
              f"{r['shared']} with a stock step's inputs, 0 -> {(r['end'] - ZERO) / 256:+.3f} semitones (stock "
              f"{', '.join(f'{(e - ZERO) / 256:+.3f}' for e in r['stock_ends'])})"
              + (f"; {'; '.join(r['bad'][:3])}" if r["bad"] else ""), flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    bad = [r for r in res if r["bad"]]
    print(("FAIL" if bad else "PASS") + f": {len(res) - len(bad)}/{len(res)} turns: {', '.join(ms)}'s TUNE moves as a "
          f"stock WaveTone track's TUNE, plain and pushed, and by whole semitones with [FUNC] held")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
