"""Budget stage 2 (the owner's order, 2026-12-25: a locked track's released note first, then the oldest unlocked voice, the oldest locked one
last): the DSP walks VOICES, and must know which track each plays and which are locked. Proven here on both processors running together
(emu_coupled), before anything is built on it:

  1. the DSP's table, s16 DM(0x257898 + 2 v), as its block left it, is the ColdFire's voice -> track table (0x80005308 + 4 v) as the ISR left it,
     every block, while pads are played on tracks with and without locked voices;
  2. the lock counts are the kit's bytes KIT + 23840 + 1 + 5 t (stock's 0x4002a5c2 takes them): voices are handed to the locked tracks from
     voice 0 in track order, so a mask of the locked voices follows from the sixteen counts alone; it is checked against the allocator's own
     masks (0x4059c970 + 4 t; the shared pool 0x4059c96c);
  3. a note on a locked track lands on its own voices only, an unlocked one's on the pool's.

  4. which are locked reaches the DSP: the settings' second word, its high half (link.c voice_locks), is the locked tracks' voices.

--break table: the frame's track words are rotated by one voice before the DSP reads them, and link 1 must fail; --break locks:
the locks expected are one voice off, and link 4 must fail."""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
from emu_coupled import Coupled                                 # noqa: E402
from emu_coupled_flex import install_smoother_model             # noqa: E402
from dnfw.sampler import machines as SM                         # noqa: E402
from dnfw.waverider import dsp as D                             # noqa: E402

KIT, SLOT_TRACK, KB_ON = 0x800052A0, 0x80005308, 0x42431A9C
DSP_TRACK = 0x257898
VOICES_CFG, SET_VOICES = 23840, 0x4002A5C2
POOL, OWN = 0x4059C96C, 0x4059C970
FRAME_TRACKS = 0xA5A


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", default=str(HERE.parent.parent / "Digitone_II_OS1.11.syx"))
    p.add_argument("--snapshot", default=str(HERE.parent.parent / "digikit/out/snapshots/dn2-1.11/ui800M-v014.snap"))
    p.add_argument("--break", dest="brk", default=None, choices=("table", "locks"))
    p.add_argument("--json", default=None)
    p.add_argument("--quick", action="store_true", help="the gate's: the locked scene alone, two notes a track")
    a = p.parse_args()
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True)
    c.watchdog()
    install_smoother_model(c)
    rep, fail = {"links": {}, "break": a.brk}, []

    def link(name, ok, detail=""):
        rep["links"][name] = {"ok": bool(ok), "detail": detail}
        print(("  ok    " if ok else "  FAIL  ") + name + (f" -- {detail}" if detail else ""), flush=True)
        if not ok:
            fail.append(name)

    if a.brk == "table":
        def rot(fr):
            w = fr[FRAME_TRACKS:FRAME_TRACKS + 32]
            return fr[:FRAME_TRACKS] + w[2:] + w[:2] + fr[FRAME_TRACKS + 32:]
        c.frame_filter = rot
    key = lambda code: divmod(code - 1, 8)                       # noqa: E731
    P = c.panel.panelin
    seen, wrong, moved, last = 0, [], set(), [None]

    def table():
        cf = list(struct.unpack(">16i", c.read(SLOT_TRACK, 64)))
        w = [c.dsp_word(DSP_TRACK + 4 * k) & 0xFFFFFFFF for k in range(8)]
        ds = [x for v in w for x in (v & 0xFFFF, v >> 16)]
        return cf, [x - 65536 if x > 32767 else x for x in ds]

    def periods(n):
        nonlocal seen
        for _ in range(n):
            if not c.period():
                return
            cf, ds = table()
            seen += 1
            moved.add(tuple(cf))
            if ds not in (cf, last[0]) and last[0] is not None:     # (a change reaches the DSP with the next frame)
                wrong.append((c.blocks, cf, ds) if len(wrong) < 6 else None)
            last[0] = cf

    def held(code, on, n=3):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *key(code))
        periods(n)

    def track(t):
        held(16, True); held(25 + t, True); held(25 + t, False); held(16, False)

    kit = c.long(KIT)
    cfg = bytearray(c.read(kit + VOICES_CFG, 1 + 5 * 16))
    print("  the kit's voice settings:", cfg.hex(" "), flush=True)
    counts = [cfg[1 + 5 * t] for t in range(16)]
    for scene, locks in (("as the project has them", None), ("tracks 1 and 3 with 2 and 3 voices", {0: 2, 2: 3}))[a.quick:]:
        if locks:
            for t in range(16):
                cfg[1 + 5 * t] = locks.get(t, 0)
            c.poke(kit + VOICES_CFG, bytes(cfg))
            c.call(SET_VOICES, kit + VOICES_CFG)
            c.call(0x4002A682)                                   # rebuilt at the next note, as stock's own change does
            counts = [cfg[1 + 5 * t] for t in range(16)]
        want, at = [], 0
        for n in counts:
            want.append(((1 << n) - 1) << at & 0xFFFF)
            at = min(16, at + n)
        got = {}
        for t in (0, 1, 2, 3):
            track(t)
            if not c.read(KB_ON, 1)[0]:
                held(18, True); held(18, False)
            for k in (33, 35) if a.quick else (33, 35, 37):
                c.poke(SLOT_TRACK, struct.pack(">16i", *[15] * 16))      # (track 16 plays nothing here: what stands after is this note's)
                periods(2)
                held(k, True, 6)
                cf, _ = table()
                got.setdefault(t, set()).update(v for v in range(16) if cf[v] == t)
                held(k, False, 6)
        own = [c.long(OWN + 4 * t) & 0xFFFF for t in range(16)]
        link(f"{scene}: the allocator's own masks are the counts laid from voice 0", own == want, f"counts {counts}, masks {[hex(x) for x in own]}")
        locked = 0
        for x in want:
            locked |= x
        bad = {t: sorted(vs) for t, vs in got.items()
               if want[t] and any(not want[t] >> v & 1 for v in vs) or not want[t] and any(locked >> v & 1 for v in vs)}
        link(f"{scene}: each track's notes land on its own voices, the unlocked ones' on the pool", all(got.values()) and not bad,
             f"{ {t + 1: sorted(v) for t, v in got.items()} }")
        at = D.SMP_POOL_DDR + SM.SETS_AREA
        for waited in range(400):                                # (the link sends it when it has nothing older to send)
            magic, word = c.dsp_word(at) & 0xFFFFFFFF, c.dsp_word(at + 4) & 0xFFFFFFFF
            has = word >> 16 if magic == SM.SETS_MAGIC else 0
            if has == (locked if a.brk != "locks" else locked << 1 | 1):
                break
            periods(1)
        link(f"{scene}: the DSP has the locked voices", has == (locked if a.brk != "locks" else locked << 1 | 1),
             f"locked {locked:#x}, the DSP's {has:#x} (magic {magic:#x}), {waited} blocks after")
    link("the DSP's table is the ColdFire's of this block or the one before", seen > 100 and len(moved) > 2 and not wrong,
         f"{seen} blocks, {len(moved)} different tables, {len(wrong)} wrong {wrong[:2]}")
    rep["halt"], rep["faults"] = c.halt, [str(f) for f in c.faults()[:5]]
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    ok = not fail and not c.halt
    print(("PASS" if ok else "FAIL") + (f": {fail[0]}" if fail else "") + (f" (halt: {c.halt})" if c.halt else ""), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
