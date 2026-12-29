"""The Stability Auditor (report 78): guard.AFTER_WAIT (the build session's trial "BP", wip/stage2b 74c9e17b) attacked.

Scenes for the runner's lsoak step (LSOAK_REPLAY, LSOAK_UNIT=1: K 1.28, TAIL 348,000), short ones, with the ENTRY
of every block given (the step draws it at random a chunk; `patch` adds AUD_ENTRY to a scratch tree's runner, the
harness only, and three guard words to its trace). Nothing here touches firmware.

    audit_chord_wait.py patch  SCRATCH/scripts/sharc_waverider_m5.py
    audit_chord_wait.py gen    SCENE OUT.json [--blocks 64]
    audit_chord_wait.py sum    TRACE.json [...] [--from 6] [--to 60] [--json OUT]

Scenes (the strike on block --at, 8 by default; use 40: a fresh SILT track clears its lines for 25 blocks and a note struck in them waits):
  chord8   the scoreboard's 8-track kinds (fascia, fascia, junction, junction, silt, spall, strata, contour), all struck at once
  chord8r  the same, every note released on block at + 4
  lone     one held FASCIA note, nothing else
  lonej    one held STRATA note, nothing else
  lones    one held SILT note on track 4, nothing else; silt4: the same with three FASCIA tracks struck on its block
  two      tracks 0-3 struck on block 8, tracks 4-7 on block at + 5 (inside the first chord's window)
  siltmat  one held SILT note on track 4 (block at), then a note of another material on block at + 40 (the old one fades, the lines clear, the note waits)
  siltnN   N SILT tracks (siltn16, siltn4 ...: tracks 0..N-1, a half step apart from note 48), all struck on block at and again on at + 48
           (report 85: a waiting block with fifteen behind it; Q-R-20's four tracks)
  kind:K[:NOTE]  one held note of machine K (fascia, organ, silt, junction, contour, spall, strata, ligature) on track 4 (report 88)
  siltm:M[:NOTE] one held SILT note on track 4 on material M (0 FIBER, 1 SILT, 2 SKIN, 3 FLUID) (report 88)
  siltk:NAME=V,...[:NOTE] the same with any panel words by number (siltk:MAT=0,MODE=2: FIBER in MASS-8) (report 88)
  each8    those eight machines on tracks 0..7, one held note each, struck four blocks apart from block at (report 88)
  pad      a held STRATA pad struck on block at - 18 (track 6), then tracks 0-5 struck on block at

Run (one at a time; about 2.5 s a block):
    cd SCRATCH; AUD_ENTRY=170000 LSOAK_REPLAY=chord8.json LSOAK_UNIT=1 LSOAK_GMODE=0 LSOAK_CHUNK=1000 LSOAK_TRACE=out.json \
      DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/sharc_waverider_m5.py \
      --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --steps lsoak
AUD_NOCODA=1 leaves the step's coda out (half the time). AUD_ENTRY: "170000", or ranges "0-8:150000,9-15:290000,16-:150000" (blocks; the last open range ends the list).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

KINDS8 = ["fascia", "fascia", "junction", "junction", "silt", "spall", "strata", "contour"]
NOTES8 = [36.0, 60.0, 60.0, 43.0, 48.0, 60.0, 36.0, 60.0]
EACH8 = ["fascia", "organ", "junction", "contour", "silt", "spall", "strata", "ligature"]

PATCH_ENTRY = (
    '                if os.environ.get("LSOAK_PARKED"):',
    '                if os.environ.get("AUD_ENTRY"):          # (the auditor: every block\'s ENTRY given)\n'
    '                    for part_ in os.environ["AUD_ENTRY"].split(","):\n'
    '                        rg_, _, v_ = part_.rpartition(":")\n'
    '                        a_, _, z_ = rg_.partition("-")\n'
    '                        if not rg_ or int(a_) <= b_ <= (int(z_) if z_ else 1 << 30):\n'
    '                            entry_of[b_] = int(v_)\n'
    '                if os.environ.get("LSOAK_PARKED"):')
PATCH_TRACE = (
    '                                 "offs": list(events[b_][1]),',
    '                                 "offs": list(events[b_][1]),\n'
    '                                 "whole": [w_(FSC_L.cost + G.WHOLE_OFF + 4 * t_) & G.COST_MASK for t_ in range(16)],\n'
    '                                 "lastbits": w_(G.LASTBITS), "trigprev": w_(G.TRIGPREV), "hard": w_(G.HARD),')


PATCH_PEAK = (
    '            for t, v in blk.items():\n                if v["out_mismatches"] or v["state_mismatches"]:',
    '            for t, v in blk.items():\n'
    '                if trace is not None and (c0 + k_b) in trace:      # (the auditor: each walk voice\'s own output peak)\n'
    '                    trace[c0 + k_b].setdefault("peak", {})[str(t)] = float(V.peak(v["out"]))\n'
    '                if v["out_mismatches"] or v["state_mismatches"]:')


PATCH_CODA = (
    '    if unit and tot["halt"] is None:              # (F90\'s coda)',
    '    if unit and tot["halt"] is None and not os.environ.get("AUD_NOCODA"):              # (F90\'s coda)')


def patch(path: str) -> None:
    p = pathlib.Path(path)
    s = p.read_text()
    for old, new in (PATCH_ENTRY, PATCH_TRACE, PATCH_PEAK, PATCH_CODA):
        if new in s:
            continue
        assert s.count(old) == 1, old
        s = s.replace(old, new)
    p.write_text(s)


def gen(scene: str, blocks: int, at: int = 8) -> dict:
    ev = []
    if scene in ("chord8", "chord8r", "two"):
        tracks = {str(t): [KINDS8[t], None, NOTES8[t]] for t in range(8)}
    elif scene == "lone":
        tracks = {"0": ["fascia", None, 48.0]}
    elif scene == "lonej":
        tracks = {"0": ["strata", None, 48.0]}
    elif scene in ("lones", "silt4"):                 # SILT alone on track 4 (lones), or behind three FASCIA tracks struck with it
        tracks = {"4": ["silt", None, 48.0]} if scene == "lones" else {**{str(t): ["fascia", None, 48.0] for t in range(3)}, "4": ["silt", None, 48.0]}
    elif scene == "pad":
        tracks = {str(t): [KINDS8[t], None, NOTES8[t]] for t in range(7)}
    elif scene.startswith("siltn"):                   # report 85: siltn16, siltn4 ...: N SILT tracks a half step apart
        nn = int(scene[5:])
        tracks = {str(t): ["silt", None, 48.0 + t] for t in range(nn)}
    elif scene == "siltmat":                          # report 81: SILT alone on track 4, struck on block at; on block at + 40 a note of another material
        from dnfw.silt import bench as SIB            # (run with PYTHONPATH=src in a tree)
        tracks = {"4": ["silt", SIB.panel_knobs(MAT=0), 48.0]}
        tracks2 = {"4": ["silt", SIB.panel_knobs(MAT=1), 55.0]}
    elif scene.startswith("kind:"):                   # report 88: one held note of a machine on track 4 (kind:silt, kind:organ:60 ...)
        pr = scene.split(":")
        tracks = {"4": [pr[1], None, float(pr[2]) if len(pr) > 2 else 48.0]}
    elif scene.startswith("siltm:"):                  # report 88: SILT on track 4 on material M (0 FIBER, 1 SILT, 2 SKIN, 3 FLUID), siltm:M[:NOTE]
        from dnfw.silt import bench as SIB            # (run with PYTHONPATH=src in a tree)
        pr = scene.split(":")
        tracks = {"4": ["silt", SIB.panel_knobs(MAT=int(pr[1])), float(pr[2]) if len(pr) > 2 else 48.0]}
    elif scene.startswith("siltk:"):                  # report 88: SILT on track 4 with panel words, siltk:MAT=0,MODE=2[:NOTE]
        from dnfw.silt import bench as SIB
        pr = scene.split(":")
        kw = {a.split("=")[0]: int(a.split("=")[1]) for a in pr[1].split(",")}
        tracks = {"4": ["silt", SIB.panel_knobs(**kw), float(pr[2]) if len(pr) > 2 else 48.0]}
    elif scene == "each8":                            # report 88: eight machines, one held note each, struck four blocks apart from block at
        tracks = {str(t): [k, None, 48.0] for t, k in enumerate(EACH8)}
    else:
        raise SystemExit(f"no scene {scene}")
    for b in range(blocks):
        trig, offs = [], []
        if scene in ("chord8", "chord8r") and b == at:
            trig = list(range(8))
        if scene == "chord8r" and b == at + 4:
            offs = list(range(8))
        if scene in ("lone", "lonej") and b == at:
            trig = [0]
        if scene == "lones" and b == at:
            trig = [4]
        if scene == "silt4" and b == at:
            trig = [0, 1, 2, 4]
        if scene == "two":
            trig = [0, 1, 2, 3] if b == at else [4, 5, 6, 7] if b == at + 5 else []
        if scene.startswith("siltn"):
            trig = list(range(int(scene[5:]))) if b in (at, at + 48) else []
        if scene == "pad":
            trig = [6] if b == at - 18 else [0, 1, 2, 3, 4, 5] if b == at else []
        if scene.split(":")[0] in ("kind", "siltm", "siltk") and b == at:
            trig = [4]
        if scene == "each8" and b >= at and (b - at) % 4 == 0 and (b - at) // 4 < 8:
            trig = [(b - at) // 4]
        if scene == "siltmat":
            trig = [4] if b in (at, at + 40) else []
            ev.append([trig, offs, tracks2 if b >= at + 40 else tracks])
            continue
        ev.append([trig, offs, tracks])
    return {"seed": 0, "scene": scene, "events": ev}


def rows(tr: dict, a: int, z: int) -> dict:
    bl = tr["blocks"]
    line = tr["line"]
    out = {"line": line, "tracks": {}, "worst_end": 0, "worst_at": None, "kills": 0, "over": 0}
    k0 = bl[a - 1]["kills"] if a else 0
    z = min(z, len(bl))
    for i in range(a, z):
        e = bl[i]["end"]
        if e < 0x80000000 and e > out["worst_end"]:
            out["worst_end"], out["worst_at"] = e, i
        out["over"] += e >= line and e < 0x80000000
    out["kills"] = bl[z - 1]["kills"] - k0
    out["kill_blocks"] = [i for i in range(max(a, 1), z) if bl[i]["kills"] != bl[i - 1]["kills"]]
    for t_s, kind in sorted(bl[0]["kinds"].items(), key=lambda kv: int(kv[0])):
        t = int(t_s)
        row, stolen_at, n = "", None, 0
        for i in range(a, z):
            b = bl[i]
            was = bl[i - 1]["strikes"][t] if i else 0
            struck = any(int(u) == t for u, _ in b["struck"])
            left = (b["strikes"][t] != 0) if struck else (b["strikes"][t] > was)
            st = b["stolen"][t]
            if st and stolen_at is None and not struck:
                stolen_at = i
            if struck:
                stolen_at = None if not st else i
            c = "S" if st else "." if left else "x" if b["cost"][t] > 1500 else "-"
            pk = b.get("peak", {}).get(str(t))
            if c == "x" and pk is not None and pk < 1e-5:
                c = "o"                            # ran, and its own output is silent
            if struck:
                c = c.upper()
                c = {"S": "$", ".": "!", "-": "~"}.get(c, c)
            n += c in "xX"
            row += c
        out["tracks"][t] = {"kind": kind, "row": row, "played": n, "stolen_at": stolen_at}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p_ = sp.add_parser("patch")
    p_.add_argument("runner")
    g_ = sp.add_parser("gen")
    g_.add_argument("scene")
    g_.add_argument("out")
    g_.add_argument("--blocks", type=int, default=64)
    g_.add_argument("--at", type=int, default=8, help="the strike's block (40: after a fresh SILT track's lines have cleared, 25 blocks)")
    s_ = sp.add_parser("sum")
    s_.add_argument("traces", nargs="+")
    s_.add_argument("--from", dest="a", type=int, default=6)
    s_.add_argument("--to", dest="z", type=int, default=64)
    s_.add_argument("--json")
    a = ap.parse_args()
    if a.cmd == "patch":
        patch(a.runner)
    elif a.cmd == "gen":
        pathlib.Path(a.out).write_text(json.dumps(gen(a.scene, a.blocks, a.at)))
    else:
        res = {}
        for f in a.traces:
            tr = json.loads(pathlib.Path(f).read_text())
            r = rows(tr, a.a, a.z)
            res[f] = r
            b0 = tr["blocks"]
            ents = sorted({b["entry"] for b in b0[a.a:a.z]})
            print(f"{f}: gmode {tr['gmode']} K {tr['K']} line {r['line']} hard {b0[-1].get('hard')} ENTRY {ents}; blocks {a.a}..{min(a.z, len(b0)) - 1}: "
                  f"worst end {r['worst_end']} (block {r['worst_at']}; {r['worst_end'] - r['line']:+d} of the line) over {r['over']} "
                  f"kills {r['kills']} at {r['kill_blocks']}")
            print("   x ran, o ran with a silent output (where the trace has peaks), . left out, S stolen, - idle; capitals and ! $ ~: the strike's block")
            for t, v in r["tracks"].items():
                print(f"   {t:2d} {v['kind']:9s} {v['row']}  ran {v['played']:2d}  stolen at {v['stolen_at']}")
        if a.json:
            pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
