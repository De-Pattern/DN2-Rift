"""The Stability Auditor (report 82): guard.CHANGE_LINE (F11, "a click when switching"; rc/v0.62-t18 3cf235f6, wip/t19 2c45f1c5) attacked.

Scenes for the runner's lsoak step (LSOAK_REPLAY, LSOAK_UNIT=1: K 1.28, TAIL 348,000) in which a track's machine changes
under a held note, and the track's own block read at our entry and at our end (`patch` adds AUD_TAILS, AUD_POKE to a
scratch tree's runner: the harness only). Nothing here touches firmware.

    audit_change_line.py patch SCRATCH/scripts/sharc_waverider_m5.py     # after audit_chord_wait.py patch (AUD_ENTRY)
    audit_change_line.py gen   SCENE OUT.json [--blocks 40] [--at 24]
    audit_change_line.py sum   TAILS.json [...] [--at 24] [--tracks 0]

Scenes (the first note on block 8, held; the change on block --at):
  A>B        track 0 is machine A to block at - 1, machine B from block at (A, B: fascia organ silt junction contour spall strata
             oneshot grid smear stock; "stock" is FM TONE with no note of its own in this harness: silent)
  A>B+       the same, B struck on the change's block
  A>B>A      back to A on block at + 1 (two changes on two blocks)
  kit        tracks 0..7 of the scoreboard's kinds, all struck on 8, all to stock on block at
  kit2       tracks 0..7, each to the next track's kind on block at
  hold:A     no change (for AUD_POKE)

Run (one at a time):
    cd SCRATCH; AUD_TAILS=0 AUD_TAILS_OUT=tails.json AUD_ENTRY=150000 AUD_NOCODA=1 LSOAK_REPLAY=scene.json LSOAK_UNIT=1 LSOAK_GMODE=0 \
      LSOAK_CHUNK=1000 LSOAK_TRACE=trace.json DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u \
      scripts/sharc_waverider_m5.py --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --steps lsoak
AUD_POKE="20:CHANGE_FROM:3fc00000" pokes a word (CHANGE_FROM, or CHANGE_SMP+n in words, or a hex address) at our entry of that block;
several joined by commas.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct

KINDS8 = ["fascia", "fascia", "junction", "junction", "silt", "spall", "strata", "contour"]
NOTES8 = [36.0, 60.0, 60.0, 43.0, 48.0, 60.0, 36.0, 60.0]

PATCH_TAILS = (
    '    hooks.update({s_: clock for s_ in sites})\n    state, i7 = init, m2.word_reg(init, "I7")\n    tot = {"om": 0,',
    '    hooks.update({s_: clock for s_ in sites})\n'
    '    if os.environ.get("AUD_TAILS"):                 # (the auditor: tracks\' own blocks at our entry and at our end; pokes)\n'
    '        from dnfw.perc import program as PPa_      # noqa: PLC0415\n'
    '        from dnfw.waverider import fxrest as FXa_  # noqa: PLC0415\n'
    '        aud_t_, aud_b_ = [int(x_) for x_ in os.environ["AUD_TAILS"].split(",")], {}\n'
    '        aud_w_ = {"CHANGE_FROM": getattr(FXa_, "CHANGE_FROM", 0), "BLOCKS": G.BLOCKS}\n'
    '        for k_ in range(16):\n'
    '            aud_w_[f"CHANGE_SMP+{k_}"] = getattr(FXa_, "CHANGE_SMP", 0) + 4 * k_\n'
    '            aud_w_[f"LASTS+{k_}"], aud_w_[f"AT+{k_}"] = G.LASTS + 4 * k_, G.AT + 4 * k_\n'
    '\n'
    '        def aud_grab_(r, key_):\n'
    '            d_ = aud_b_.setdefault(str(cur["b"]), {})\n'
    '            d_[key_] = {str(t_): [(m2.word(r.state, (m2.word(r.state, PPa_.BUFFERS + 4 * t_) or 0) + 4 * k_) or 0) & 0xFFFFFFFF\n'
    '                                  for k_ in range(32)] for t_ in aud_t_}\n'
    '            d_[key_ + "_w"] = {n_: (m2.word(r.state, a_) or 0) & 0xFFFFFFFF for n_, a_ in aud_w_.items()\n'
    '                               if a_ and (n_ in ("CHANGE_FROM", "BLOCKS") or int(n_.split("+")[1]) in aud_t_)}\n'
    '\n'
    '        def aud_head_(r, f0_=hooks[dsp.PERC_SW]):\n'
    '            f0_(r)\n'
    '            for pk_ in filter(None, os.environ.get("AUD_POKE", "").split(",")):\n'
    '                b_, w_, v_ = pk_.split(":")\n'
    '                if int(b_) == cur["b"]:\n'
    '                    m2.poke(r.state, aud_w_[w_] if w_ in aud_w_ else int(w_, 16), int(v_, 16))\n'
    '            aud_grab_(r, "head")\n'
    '\n'
    '        def aud_tail_(r):\n'
    '            aud_grab_(r, "tail")\n'
    '            pathlib.Path(os.environ.get("AUD_TAILS_OUT", "aud_tails.json")).write_text(json.dumps(aud_b_))\n'
    '        hooks[dsp.PERC_SW], hooks[dsp.PING_SW] = aud_head_, aud_tail_\n'
    '    state, i7 = init, m2.word_reg(init, "I7")\n    tot = {"om": 0,')

PATCH_AMP = (
    '        rr = run_blocks(state, fb, n, extra_hooks={**hooks, m3.DISPATCH: at_dispatch}, i7=i7)\n',
    '        rr = run_blocks(state, fb, n, extra_hooks={**hooks, m3.DISPATCH: at_dispatch}, i7=i7)\n'
    '        if os.environ.get("AUD_AMP_OUT"):               # (the auditor: track 0 at the stock amp stage\'s input and output, 32 floats a block)\n'
    '            pathlib.Path(os.environ["AUD_AMP_OUT"]).write_text(json.dumps({"amp_in": list(rr.get("amp_in", [])), "amp_out": list(rr.get("amp_out", []))}))\n')


def patch(path: str) -> None:
    p = pathlib.Path(path)
    s = p.read_text()
    for old, new in (PATCH_TAILS, PATCH_AMP):
        if new not in s:
            assert s.count(old) == 1, old
            s = s.replace(old, new)
    p.write_text(s)


def gen(scene: str, blocks: int, at: int) -> dict:
    ev = []

    def tk(kind, t=0, note=48.0):
        return {} if kind == "stock" else {str(t): [kind, None, note]}
    if scene in ("kit", "kit2"):
        before = {str(t): [KINDS8[t], None, NOTES8[t]] for t in range(8)}
        after = {} if scene == "kit" else {str(t): [KINDS8[(t + 2) % 8], None, NOTES8[t]] for t in range(8)}
        for b in range(blocks):
            ev.append([list(range(8)) if b == 8 else [], [], before if b < at else after])
        return {"seed": 0, "scene": scene, "events": ev}
    if scene.startswith("hold:"):
        for b in range(blocks):
            ev.append([[0] if b == 8 else [], [], tk(scene[5:])])
        return {"seed": 0, "scene": scene, "events": ev}
    struck = scene.endswith("+")
    parts = scene.rstrip("+").split(">")
    assert len(parts) in (2, 3), scene
    for b in range(blocks):
        kind = parts[0] if b < at else parts[1] if (len(parts) == 2 or b == at) else parts[2]
        trig = [0] if b == 8 or (struck and b == at) else []
        ev.append([trig, [], tk(kind)])
    return {"seed": 0, "scene": scene, "events": ev}


def flt(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def summarize(path: str, at: int, tracks: list[int], span: int = 2) -> dict:
    d = json.loads(pathlib.Path(path).read_text())
    out = {"file": path, "tracks": {}}
    for t in tracks:
        rows = []
        for b in range(at - 2, at + span + 1):
            e = d.get(str(b))
            if not e or "tail" not in e:
                continue
            tail = [flt(w) for w in e["tail"][str(t)]]
            head = [flt(w) for w in e["head"][str(t)]]
            prev = d.get(str(b - 1), {}).get("tail", {}).get(str(t))
            x0 = flt(prev[31]) if prev else 0.0
            steps = [abs(tail[0] - x0)] + [abs(tail[k] - tail[k - 1]) for k in range(1, 32)]
            # the block less a straight line from the last block's last sample to 0: what the new machine alone made, if a line was added
            less_line = [tail[k] - x0 * (1 - (k + 1) / 32) for k in range(32)]
            rows.append({"block": b, "prev_last": x0, "first": tail[0], "last": tail[31], "edge_step": steps[0],
                         "max_step_inside": max(steps[1:]), "peak": max(abs(v) for v in tail), "head_peak": max(abs(v) for v in head),
                         "peak_less_line": max(abs(v) for v in less_line), "finite": all(v == v and abs(v) < 1e30 for v in tail),
                         "words_head": {k: f"{v:08x}" for k, v in e.get("head_w", {}).items()},
                         "words_tail": {k: f"{v:08x}" for k, v in e.get("tail_w", {}).items()}})
        out["tracks"][t] = rows
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("patch")
    a.add_argument("path")
    a = sub.add_parser("gen")
    a.add_argument("scene")
    a.add_argument("out")
    a.add_argument("--blocks", type=int, default=40)
    a.add_argument("--at", type=int, default=24)
    a = sub.add_parser("sum")
    a.add_argument("files", nargs="+")
    a.add_argument("--at", type=int, default=24)
    a.add_argument("--tracks", default="0")
    a.add_argument("--span", type=int, default=2)
    a.add_argument("--json")
    a.add_argument("--words", action="store_true")
    args = ap.parse_args()
    if args.cmd == "patch":
        patch(args.path)
    elif args.cmd == "gen":
        pathlib.Path(args.out).write_text(json.dumps(gen(args.scene, args.blocks, args.at)))
    else:
        res = [summarize(f, args.at, [int(x) for x in args.tracks.split(",")], args.span) for f in args.files]
        for r in res:
            print(r["file"])
            for t, rows in r["tracks"].items():
                for w in rows:
                    print(f"  t{t} b{w['block']:3d} prev_last {w['prev_last']:+.6f} first {w['first']:+.6f} last {w['last']:+.6f} edge {w['edge_step']:.6f} "
                          f"inside {w['max_step_inside']:.6f} peak {w['peak']:.6f} less_line {w['peak_less_line']:.6f} head {w['head_peak']:.6f}"
                          f"{'' if w['finite'] else ' NONFINITE'}")
                    if args.words:
                        print(f"        entry {w['words_head']}  end {w['words_tail']}")
        if args.json:
            pathlib.Path(args.json).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
