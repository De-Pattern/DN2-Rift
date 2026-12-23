"""Why does a note after a park differ? The words of memory that differ at the strike, and which of them carry the difference.

One prefix (park.asm on) up to the block before the voice is first parked; then two arms to the second note: parked, and
not (park.asm stepped over). At the strike the two memories are compared word by word. Then the parked arm is run on from
there with groups of the differing words set to the unparked arm's: a group that makes the note bit for bit the same holds the cause.

    PROOF_RUNNER=~/dn2/fe2/mk2w/scripts pypy scripts/park_why.py --section7 F --park LOAD,SW,STATE --type 0 [--second 36] [--set 33=0]
"""
from __future__ import annotations

import argparse
import math
import os
import pathlib
import struct
import sys
import tempfile
import time

sys.path.insert(0, os.environ.get("PROOF_RUNNER") or str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R                                   # noqa: E402
from sharc_waverider_m5 import dsp, fx, m1, m2, m4               # noqa: E402
import importlib.util as _u
_s = _u.spec_from_file_location("frame_tune", pathlib.Path(__file__).with_name("frame_tune.py")); _m = _u.module_from_spec(_s); _s.loader.exec_module(_m); _m.install(R)

flt = lambda w: struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]            # noqa: E731


def words(state) -> dict[int, int]:
    """every word written since the snapshot's image, by its address & ~3"""
    return {a: m2.word(state, a) or 0 for a in {k & ~3 for k in state.overlay if isinstance(k, int)}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", type=pathlib.Path, default=pathlib.Path.home() / "dn2/Digitone_II_OS1.11.syx")
    ap.add_argument("--digikit", type=pathlib.Path, default=pathlib.Path.home() / "dn2/digikit-wt-sharcemu")
    ap.add_argument("--section7", type=pathlib.Path)
    ap.add_argument("--park", default="")
    ap.add_argument("--type", type=int, default=0)
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--hold", type=int, default=3)
    ap.add_argument("--second", type=int, default=36)
    ap.add_argument("--note-blocks", type=int, default=8)
    ap.add_argument("--set", default="")
    ap.add_argument("--restore", default="", help="only these words, groups split by /: how near does each group bring the note?")
    a = ap.parse_args()
    dk = m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    m4.IMAGE = a.image
    stock = m1.dn2_section7(a.image)
    sound, machines = m4.init_sound(a.image)
    page = {**machines.get(a.type, {}), **{int(k): int(v, 0) for k, v in (x.split("=") for x in a.set.split(",") if x)}}
    img = R.Image(dk, a.section7.read_bytes() if a.section7 else dsp.section7(stock))
    if a.park:
        dsp.PARK = True
        dsp.PARK_L2_LOAD, dsp.PARK_SW, dsp.PARK_STATE_L2 = (int(x, 0) for x in a.park.split(","))
    t0 = time.time()

    def frame(b):
        f = R.base_frame(sound, machines, t0=a.type, trigger=False)
        f.sound(0, page)
        f.param(0, 85, 2 << 8)
        if b in (a.first, a.second):
            f.trigger(0, masks=(34, 38))
        elif b == a.first + a.hold:
            f.trigger(0, masks=(36, 40))
        return f.to_bytes()

    def step(state, b, park, i7):
        m4.PARK = park
        r = m4.unpack_call(state, frame(b), i7=i7)
        res = fx.run(r, 8_000_000, m4.fixups())
        if not (res[0] == "halt" and res[1].pc_sw == m4.UNPACK_RETURN):
            raise SystemExit(f"block {b}: stopped: {res[0]}")
        buf = m2.word(r.state, 0x254A60) or 0
        return r, [m2.word(r.state, buf + 4 * k) or 0 for k in range(32)]

    mask = lambda r: (m2.word(r.state, dsp.PARK_STATE_L2 + 8) or 0) & 1                 # noqa: E731
    R.OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
        snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp))
        state = R.init_on(snap, mach, img, warm=True)
    i7 = m2.word_reg(state, "I7")
    b = 0
    while True:                                                 # the prefix: until the block that parks it
        new, _ = step(state, b, True, i7)
        if mask(new):
            break
        state, b = new, b + 1
        if b >= a.second:
            raise SystemExit("never parked")
    print(f"first parked at block {b}, {time.time() - t0:.0f} s", flush=True)
    arm = {False: state, True: new}
    for park in (False, True):
        for q in range(b + (1 if park else 0), a.second):
            arm[park], _ = step(arm[park], q, park, i7)
    w0, w1 = words(arm[False].state), words(arm[True].state)
    diff = {k: (w0.get(k, m2.word(arm[False].state, k) or 0), w1.get(k, m2.word(arm[True].state, k) or 0)) for k in w0.keys() | w1.keys()}
    own = (dsp.PARK_STATE_L2, dsp.PARK_STATE_L2 + 0x100)                  # park.asm's own state is meant to differ
    diff = {k: v for k, v in diff.items() if v[0] != v[1] and not own[0] <= k < own[1]}
    u0, u1 = arm[False].state.uregs, arm[True].state.uregs
    print('registers that differ:', [(k, u0.get(k), u1.get(k)) for k in u0 if u0.get(k) != u1.get(k)][:40])
    odd = [k for k in arm[False].state.overlay if not isinstance(k, int)]
    print('other overlay keys:', len(odd), odd[:4])
    keys = sorted(diff)
    runs = []
    for k in keys:
        if runs and k - runs[-1][-1] <= 64:
            runs[-1].append(k)
        else:
            runs.append([k])
    print(f"{len(keys)} words differ at the strike, in {len(runs)} groups, {time.time() - t0:.0f} s")
    for g in runs[:60]:
        print(f"  {g[0]:#x}..{g[-1]:#x} {len(g)} words  e.g. " + ", ".join(
            f"{k:#x}: {diff[k][0]:#010x}/{diff[k][1]:#010x} ({flt(diff[k][0]):.3g}/{flt(diff[k][1]):.3g})" for k in g[:3]), flush=True)

    def play(start, park, patch=()):
        r = start
        if patch:
            r = r.fresh_call(m4.UNPACK, regs={}, return_address=m4.UNPACK_CALLER)
            for k in patch:
                m2.poke(r.state, k, diff[k][0])
        out = []
        for q in range(a.second, a.second + a.note_blocks):
            r, x = step(r, q, park, i7)
            out.append(x)
        return out
    ref = play(arm[False], False)
    pk = max(abs(flt(x)) for o in ref for x in o)

    def far(o):
        return max(abs(flt(x) - flt(y)) for p, q in zip(ref[1:], o[1:]) for x, y in zip(p, q))
    print(f"unparked note's peak {pk:.4f}; parked note differs by {far(play(arm[True], True)):.2e}, {time.time() - t0:.0f} s", flush=True)
    if a.restore:
        for g in a.restore.split("/"):
            ks = [k for k in (int(x, 0) for x in g.split(",")) if k in diff]
            o = play(arm[True], True, ks)
            each = [max(abs(flt(x) - flt(y)) for x, y in zip(p, q)) for p, q in zip(ref, o)]
            lev = [max(abs(flt(x)) for x in p) for p in ref]
            print(f"restored {[hex(k) for k in ks]}: differs by {far(o):.2e}; by block " + " ".join(f"{d:.0e}/{v:.0e}" for d, v in zip(each, lev)), flush=True)
        return 0
    todo = keys
    d = far(play(arm[True], True, todo))
    print(f"with every differing word restored: {d:.2e}", flush=True)
    if d == 0:                                                  # bisect by groups: drop what is not needed
        need = [list(g) for g in runs]
        n = max(1, len(need) // 2)
        while n >= 1:
            i = 0
            while i < len(need):
                trial = need[:i] + need[i + n:]
                if far(play(arm[True], True, [k for g in trial for k in g])) == 0:
                    need = trial
                else:
                    i += n
            n //= 2
        print(f"needed: {len(need)} groups, {time.time() - t0:.0f} s")
        for g in need:
            for k in g:
                print(f"  {k:#x}: unparked {diff[k][0]:#010x} parked {diff[k][1]:#010x} ({flt(diff[k][0]):.6g} / {flt(diff[k][1]):.6g})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
