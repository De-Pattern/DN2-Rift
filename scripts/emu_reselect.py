"""Stabilization: MACHINE SEL back and forth with a note held, both processors (a tester's v0.48 video).

The video: a one-note pattern plays while the track's machine is changed through MACHINE SEL's list. Every stock
machine plays at once; FASCIA, when it comes up, loads silent; the next machine plays; back to FASCIA, it plays; and
so on, some selections silent. A DSP-only scene (the runner's `mswitch`) does not reproduce it (v0.51's tree passes),
so this runs the real MACHINE SEL on the ColdFire (emu_machine_sweep's way) with the coupled emulator
(scripts/emu_coupled.py): after each pick the track's [TRIG] is held for HOLD periods and each period's frame (the
track's machine word, its trigger) and, with the DSP, the track's own output are recorded.

    DT2_SECTIONS=../sec111 DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin DNFW_EMU_FLAGS='{"weakptr": false}' \\
      ../digikit/.venv/bin/python -u scripts/emu_reselect.py --build BUILD.syx --snapshot BOOTED.snap \\
        --stock ../Digitone_II_OS1.11.syx [--dsp] [--picks 18,19,18,20,18,0,18] [--json OUT]

BOOTED.snap is scripts/emu_machine_boot.py's for this build (MACHINE SEL's rows are built at boot).
Every pick of FASCIA must be heard (with --dsp) and must put type 18 and a trigger in the frame.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from emulib.panel import DOWN, NO, UP, YES                      # noqa: E402

FUNC, SRC = (2, 0), (0, 1)
ACTIVE = 0x42431A6C
KIT = 0x800052A0
FRAME_CF = 0x80005E60
FRAME_BYTES = 2688


def key(code):
    return ((code - 1) // 8, (code - 1) % 8)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--digikit", default=str(HERE.parent.parent / "digikit-wt-sharcemu"))
    p.add_argument("--dsp", action="store_true", help="run the DSP too (about 11 s a period)")
    p.add_argument("--picks", default="18,19,18,20,18,0,18,2,18")
    p.add_argument("--hold", type=int, default=48, help="periods the [TRIG] is held after each pick (the Stability Auditor's F39: "
                   "the booted sound's amp attack is slow, 24 periods did not reach the line)")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    from dnfw.waverider import coldfire as CF                   # noqa: PLC0415
    from dnfw.waverider import frame as FR                       # noqa: PLC0415
    import emu_coupled as EC                                     # noqa: PLC0415
    rows = list(CF.LIST_NEW)
    picks = [int(x) for x in a.picks.split(",")]
    c = EC.Coupled(a.build, a.snapshot, a.stock, a.digikit if a.dsp else None, dsp=a.dsp)
    # (F39: stock's smoother as the instrument computes it; digikit's EMAC halves fractional products, so raw every
    # smoothed frame word fell to 2.9 % of the sound's value and no pick could be heard)
    import emu_coupled_flex as ECF                               # noqa: PLC0415
    ECF.install_smoother_model(c)
    pn = c.panel
    pn.settle(20_000_000)
    track = c.read(ACTIVE, 1)[0]
    print(f"active track {track + 1}; picks {picks}", flush=True)

    def kit_type():
        kit = c.long(KIT)
        return struct.unpack(">b", c.read(kit + 52 + 1163 * track + 0xDE, 1))[0]

    def frame_word(array, slot=None):
        off = FR.header_offset(array, track if slot is None else slot)
        return struct.unpack(">H", c.read(FRAME_CF + off, 2))[0]

    def note_slots():
        """F39: the note-trigger mask is one word (bit s = voice slot s), not a word per track"""
        m = frame_word(FR.TRIG_NOTE, 0)
        return [s_ for s_ in range(16) if m >> s_ & 1]

    def machine_sel():
        pn.hold(FUNC, 3_000_000)
        pn.tap(SRC, after=3_000_000)
        pn.let_go(FUNC)
        pn.settle(10_000_000)
    # the cursor to the top once and that row picked (FM TONE), so the menu's cursor is known: afterwards MACHINE SEL
    # opens on the current machine's row (emu_machine_sweep's way)
    machine_sel()
    for _ in range(len(rows) + 4):
        pn.tap(UP)
    pn.tap(YES)
    pn.settle(10_000_000)
    pn.tap(NO)
    pn.settle(5_000_000)
    cursor = 0
    print(f"  start: kit type {kit_type()} (row 0 is type {rows[0]})", flush=True)
    out, ok = [], True
    for i, t in enumerate(picks):
        machine_sel()
        want = rows.index(t)
        # the menu opens with the cursor on the track's current machine (the last pick); move from there
        for _ in range(abs(want - cursor)):
            pn.tap(DOWN if want > cursor else UP)
        pn.tap(YES)
        pn.settle(10_000_000)
        pn.tap(NO)
        pn.settle(5_000_000)
        cursor = want
        got = kit_type()
        kit = c.long(KIT)
        snd = c.read(kit + 52 + 1163 * track, 1163)              # the track's sound after the pick (its parameters)
        pn.hold(key(25 + track), 1_000_000)
        types, trigs, peaks, slots = [], 0, [], []
        own = []                                                   # (F39 follow-up: FASCIA's own voice on the note's slot)
        for k in range(a.hold):
            c.period()
            ns = note_slots()
            if ns:
                trigs += 1
                slots = ns
            if slots:                                              # (the machine word of the note's slot, F39)
                types.append(frame_word(FR.MACHINE, slots[0]))
            if a.dsp and t == 18 and slots:
                # (the Stability Auditor's note on 65d42e7: the track's buffer can hold the note before's tail; for a
                # FASCIA pick read the note's own voice from the DSP: its slot `on`, its `blocks` counting, its `lim`)
                from dnfw.fascia import program as FPG             # noqa: PLC0415
                FL = FPG.layout()
                s_ = slots[0]
                vb = (FL.state if s_ < 8 else FL.state2) + FPG.STRIDE * (s_ & 7)
                own.append((c.dsp_word(vb + 4 * FPG.VOICE["on"]), c.dsp_word(vb + 4 * FPG.VOICE["blocks"]),
                            struct.unpack("<f", struct.pack("<I", c.dsp_word(vb + 4 * FPG.VOICE["lim"]) & 0xFFFFFFFF))[0]))
            if a.dsp:
                try:
                    peaks.append(max((abs(x) for x in c.last_bufs[track]), default=0.0))
                except Exception:                                 # noqa: BLE001
                    peaks.append(None)
        pn.let_go(key(25 + track), 1_000_000)
        for _ in range(24):                                       # (a gap, so the next pick's buffer holds no tail)
            c.period()
        heard = sum(1 for x in peaks if x and x > 1e-4)
        row = {"i": i, "want": t, "kit_type": got, "sound": snd.hex(), "frame_types": sorted(set(types)), "slots": slots, "trigger_periods": trigs,
               "heard_periods": heard if a.dsp else None, "fascia_own": own, "peaks": [round(x, 5) if x else x for x in peaks]}
        # (F39: the note's slot carries the kit's type, 18..29 for ours too; the DSP's lookup turns it into the walk's
        # dispatch. Heard: a quarter of the hold over 1e-4 (the attack rises over the first periods))
        good = got == t and (set(types) == {t} or (t < 18 and len(set(types)) == 1)) and trigs >= 1 and (not a.dsp or heard >= a.hold // 4)
        if a.dsp and t == 18:                                      # FASCIA's own voice: on, counting, sounding
            ons = [x for x in own if x[0] == 1]
            row_own = len(ons) >= a.hold // 2 and ons and ons[-1][1] > ons[0][1] and max(x[2] for x in ons) > 1e-3
            good = good and bool(row_own)
        row["ok"] = good
        ok = ok and good
        out.append(row)
        print(f"  {'ok  ' if good else 'FAIL'}  pick {i}: type {t}: kit {got}, frame {sorted(set(types))}, "
              f"trigger in {trigs} periods" + (f", heard in {heard}/{a.hold}" if a.dsp else ""), flush=True)
    res = {"ok": ok, "track": track, "picks": out, "faults": [str(f) for f in c.faults()][:5]}
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    print(f"\nreselect: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
