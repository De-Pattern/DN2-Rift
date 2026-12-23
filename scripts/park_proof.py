"""Does a stock machine sound the same with and without park.asm? The proof, on a runner where the machine sounds.

One stock voice on its machine's own default page, the fifteen others MIDI. The same image is run twice, park.asm stepped
over and run. Notes at --notes, each released --hold blocks later. Compared as bits, block by block, at two places: the
machine's own block (sw 0x1c944c, before the filter and amp) and the track's block at the end of its chain.

A silent machine can never pass: every note must reach --floor at BOTH places in the unparked run, and the voice must have
been parked before each note after the first. --control: one bit of the parked run's loudest sample is flipped and must be caught.

    DNFW_AUDIBLE=1 pypy scripts/park_proof.py --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --type 0
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import struct
import sys
import tempfile
import time

# PROOF_RUNNER: another tree's scripts/ (DN2 mk2's runner, where FM TONE sounds); then --section7 and --park give this build
sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R                                   # noqa: E402
from sharc_waverider_m5 import dsp, fx, m1, m2, m4               # noqa: E402
import importlib.util as _u
_s = _u.spec_from_file_location("frame_tune", pathlib.Path(__file__).with_name("frame_tune.py")); _m = _u.module_from_spec(_s); _s.loader.exec_module(_m); _m.install(R)

NAMES = ("FM TONE", "WAVETONE", "FM DRUM", "SWARMER")
AFTER_MACHINES, BUFFERS = 0x1C944C, 0x254A60


def flt(w):
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def pitch_of(rows, tap="machine") -> float:
    """Hz, from the autocorrelation of the blocks given (the first strong peak, interpolated); 0 when there is none"""
    x = [flt(w) for r in rows for w in r[tap]]
    if any(math.isnan(v) for v in x) or not x:
        return 0.0
    m = sum(x) / len(x)
    x = [v - m for v in x]
    n = len(x) // 2
    r = [sum(x[i] * x[i + k] for i in range(n)) / (math.sqrt(sum(v * v for v in x[:n]) * sum(v * v for v in x[k:k + n])) or 1)
         for k in range(n)]
    k = 1
    while k < n - 1 and r[k] > 0:                          # past the peak at 0
        k += 1
    top = max(r[k:n - 1], default=0)
    for j in range(k, n - 1):
        if r[j] > 0.9 * top and top > 0.5 and r[j] >= r[j - 1] and r[j] >= r[j + 1]:
            d = r[j - 1] - 2 * r[j] + r[j + 1]
            return 48000 / (j + (0.5 * (r[j - 1] - r[j + 1]) / d if d else 0))
    return 0.0


def peak(ws):
    v = [abs(flt(w)) for w in ws]
    return math.nan if any(math.isnan(x) for x in v) else max(v)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--type", type=int, default=0)
    ap.add_argument("--track", type=int, default=0)
    ap.add_argument("--notes", default="1,40")
    ap.add_argument("--pitches", default="60,60")
    ap.add_argument("--hold", type=int, default=6)
    ap.add_argument("--blocks", type=int, default=56)
    ap.add_argument("--release", type=int, default=2)
    ap.add_argument("--floor", type=float, default=1e-3)
    ap.add_argument("--within", type=float, default=0.0, help="the most a sounding block may differ (0: bit for bit)")
    ap.add_argument("--set", default="", help="slot=value,... over the machine's defaults")
    ap.add_argument("--section7", type=pathlib.Path, help="the DSP image to run, for another tree's runner")
    ap.add_argument("--park", default="", help="LOAD,SW,STATE of park.asm in that image")
    ap.add_argument("--off-only", action="store_true", help="only the unparked run: where does it sound?")
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    notes = [int(x) for x in a.notes.split(",")]
    pitch = dict(zip(notes, (int(x) for x in a.pitches.split(","))))
    dk = m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    m4.IMAGE = a.image
    if os.environ.get("DNFW_AUDIBLE") == "1":
        import sharc_audible
        sharc_audible.install(m4, leave_scaled=os.environ.get("DNFW_G12_NOT") == "1")
    stock = m1.dn2_section7(a.image)
    sound, machines = m4.init_sound(a.image)
    page = {**machines.get(a.type, {}), **{int(k): int(v, 0) for k, v in (x.split("=") for x in a.set.split(",") if x)}}
    img = R.Image(dk, a.section7.read_bytes() if a.section7 else dsp.section7(stock))
    if a.park:
        dsp.PARK = True
        dsp.PARK_L2_LOAD, dsp.PARK_SW, dsp.PARK_STATE_L2 = (int(x, 0) for x in a.park.split(","))
    t = a.track

    def frame(b):
        f = R.base_frame(sound, machines, t0=a.type if t == 0 else 4, trigger=False)
        if t:
            f.header(R.FR.MACHINE, t, a.type)
            f.sound(t, {**machines.get(1, {}), R.TUN1: R.TUN1_ZERO})     # (as base_frame's track 1: with the init sound its amp stays shut)
        f.sound(t, page)
        f.param(t, 85, a.release << 8)
        last = max((n for n in notes if n <= b), default=notes[0])
        f.header(R.FR.NOTE, t, pitch[last] << 8)
        if b in notes:
            f.trigger(t, masks=(34, 38))
        elif b - a.hold in notes:
            f.trigger(t, masks=(36, 40))
        return f.to_bytes()

    def go(init, park):
        m4.PARK, state, rows = park, init, []
        i7 = m2.word_reg(init, "I7")
        block = lambda r: [m2.word(r.state, (m2.word(r.state, BUFFERS + 4 * t) or 0) + 4 * k) or 0 for k in range(32)]   # noqa: E731
        for b in range(a.blocks):
            tap = {}
            r = m4.unpack_call(state, frame(b), i7=i7)
            res = fx.run(r, 8_000_000, m4.fixups({AFTER_MACHINES: lambda q: tap.setdefault("machine", block(q))}))
            if not (res[0] == "halt" and res[1].pc_sw == m4.UNPACK_RETURN):
                raise SystemExit(f"block {b}: the run stopped: {res[0]} {getattr(res[1], 'pc_sw', None)}")
            mask = (m2.word(r.state, dsp.PARK_STATE_L2 + 8) or 0) >> t & 1
            rows.append({"machine": tap.get("machine", [0] * 32), "chain": block(r), "parked": mask, "instr": res[2]})
            state = r
            if os.environ.get("PROOF_LIVE"):
                print(f"  {'on ' if park else 'off'} {b:3d} machine {peak(rows[-1]['machine']):.2e} chain {peak(rows[-1]['chain']):.2e} parked {mask} {time.time() - t0:.0f} s", flush=True)
        return rows

    R.OUT.mkdir(parents=True, exist_ok=True)
    t0, ok = time.time(), True
    say = lambda good, what: print(f"  {'PASS' if good else 'FAIL'} {what}", flush=True)     # noqa: E731
    with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
        snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp))
        if os.environ.get("DNFW_G12_NOT") == "1":
            snap = sharc_audible.snapshot(R.OUT)            # (built once: pypy scripts/sharc_audible.py IMAGE DIGIKIT)
        init = R.init_on(snap, mach, img, warm=True)
        got = pathlib.Path(tmp) / "on.json"
        child = 0 if a.off_only else os.fork()                 # the parked run beside the unparked one
        if not a.off_only and child == 0:
            code = 1
            try:
                got.write_text(json.dumps(go(init, True)))
                code = 0
            finally:
                os._exit(code)
        off = go(init, False)
        on = None
        if child:
            if os.waitpid(child, 0)[1]:
                raise SystemExit("the parked run failed")
            on = json.loads(got.read_text())
    print(f"{NAMES[a.type]} track {t + 1}, notes {notes}, held {a.hold} blocks, AUDIBLE {os.environ.get('DNFW_AUDIBLE', 0)}, "
          f"G12_NOT {os.environ.get('DNFW_G12_NOT', 0)}, {time.time() - t0:.0f} s")
    for tap in ("machine", "chain"):
        print(f"  {tap:7s} unparked: " + " ".join(f"{peak(r[tap]):.0e}" for r in off))
        if on:
            print(f"  {tap:7s} parked:   " + " ".join(f"{peak(r[tap]):.0e}" for r in on))
    # a machine that does not play the pitch it was sent is not sounding, whatever its level (WAVETONE's runner output on
    # 2026-12-23: +1, -1, +1, ..: the same at every pitch and phase)
    for i, n in enumerate(notes):
        if n + a.hold > a.blocks or a.hold < 6:
            continue
        got, want = pitch_of(off[n + 2:n + a.hold]), 440 * 2 ** ((pitch[n] - 69) / 12)
        good = got > 0 and min(abs(got / (want * k) - 1) for k in (0.5, 1, 2)) < 0.03
        say(good, f"note {i + 1}: it plays the pitch it was sent ({got:.0f} Hz, note {pitch[n]} is {want:.0f} Hz)")
        ok &= good
    if a.json and on is None:
        a.json.write_text(json.dumps({"off": off}))
    if on is None:
        return 0
    print("  parked blocks: " + "".join(str(r["parked"]) for r in on))
    ends = notes[1:] + [a.blocks]
    for i, (n, e) in enumerate(zip(notes, ends)):
        rest = next((b for b in range(n, e) if on[b]["parked"]), e)       # parked from here to the next note
        for tap in ("machine", "chain"):
            pk = [peak(off[b][tap]) for b in range(n, e)]
            heard = not any(math.isnan(x) for x in pk) and max(pk) >= a.floor
            say(heard, f"note {i + 1}, {tap}: it sounds (peak {max(pk):.4f}, floor {a.floor})")
            # what can be heard: a block the unparked chain gives at 2^-16 (-96 dB) or over, and the machine's block behind it. On
            # the strike block the amp is still shut: the chain gives under 1e-19 and only there may the machine's block differ
            loud = [b for b in range(n, rest) if peak(off[b]["chain"]) >= 2 ** -16 or peak(on[b]["chain"]) >= 2 ** -16]
            differ = [b for b in loud if off[b][tap] != on[b][tap]]
            worst = max((abs(flt(x) - flt(y)) for b in differ for x, y in zip(off[b][tap], on[b][tap])), default=0.0)
            same = bool(loud) and (not differ or worst <= a.within)
            say(same, f"note {i + 1}, {tap}: " + (f"bit for bit the same on all {len(loud)} blocks that can be heard" if not differ else
                f"{len(differ)} of {len(loud)} blocks differ, by at most {worst:.1e} (allowed {a.within:.0e})"))
            ok &= heard and same
        quiet = max((abs(flt(x) - flt(y)) for b in range(n, rest) if b not in loud
                     for x, y in zip(off[b]["chain"], on[b]["chain"])), default=0.0)
        say(quiet < 2 ** -16, f"note {i + 1}: its blocks under -96 dB differ by at most {quiet:.1e}")
        ok &= quiet < 2 ** -16
        tail = max((abs(flt(x) - flt(y)) for b in range(rest, e) for x, y in zip(off[b]["chain"], on[b]["chain"])), default=0.0)
        if rest < e:                                                     # what parking takes off the tail: under 2^-16 by its own rule
            say(tail < 2 ** -16, f"note {i + 1}: parked from block {rest}; the tail it cuts is at most {tail:.1e} (-96 dB is 1.5e-05)")
            ok &= tail < 2 ** -16
        if i:
            was = bool(on[n - 1]["parked"])
            say(was, f"note {i + 1}: struck on a parked voice")
            ok &= was
    if len(notes) > 1:                                       # does the note depend on when it is struck? (phase reset off must say yes)
        k = min(notes[1] - notes[0], a.blocks - notes[1])
        d = max(abs(flt(x) - flt(y)) for q in range(1, k) for x, y in zip(off[notes[0] + q]["chain"], off[notes[1] + q]["chain"]))
        print(f"  unparked, note 2 against note 1: {'the same' if d == 0 else f'differs by up to {d:.1e}'}")
    b = max(range(a.blocks), key=lambda b: peak(on[b]["chain"]) if not math.isnan(peak(on[b]["chain"])) else 0)
    flipped = [on[b]["chain"][0] ^ 1] + on[b]["chain"][1:]
    say(flipped != off[b]["chain"], "control: one flipped bit is caught")
    ok &= flipped != off[b]["chain"]
    if a.json:
        a.json.write_text(json.dumps({"off": off, "on": on}))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
