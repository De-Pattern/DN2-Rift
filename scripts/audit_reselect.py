"""Audit copy of scripts/emu_reselect.py (stab/v0.57), read only: the same MACHINE SEL scene on both processors, but the
frame's machine word is also printed at the start (every track's), over three periods after each pick before the
[TRIG] is held, and for every period of the held trigger (frame_types_each in the JSON). emu_reselect.py only checks
the word for a pick of one of our types; this shows it for a stock pick after one of ours (TO-BUILD A9, 2026-12-12).

    DT2_SYX=../Digitone_II_OS1.11.syx DT2_SECTIONS=../sec111 DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin \\
      DNFW_EMU_FLAGS='{"weakptr": false}' ../digikit/.venv/bin/python -u scripts/audit_reselect.py \\
        --build RELEASED.syx --snapshot BOOTED.snap --stock ../Digitone_II_OS1.11.syx [--dsp] --picks 2,18,0,19,2 --hold 6

RELEASED.syx is a gated build from the `builds` branch (the auditor builds nothing); BOOTED.snap is
scripts/emu_machine_boot.py's for it. Run from a worktree at that build's source commit.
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
    p.add_argument("--hold", type=int, default=24, help="periods the [TRIG] is held after each pick")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    from dnfw.waverider import coldfire as CF                   # noqa: PLC0415
    from dnfw.waverider import frame as FR                       # noqa: PLC0415
    import emu_coupled as EC                                     # noqa: PLC0415
    rows = list(CF.LIST_NEW)
    picks = [int(x) for x in a.picks.split(",")]
    c = EC.Coupled(a.build, a.snapshot, a.stock, a.digikit if a.dsp else None, dsp=a.dsp)
    pn = c.panel
    pn.settle(20_000_000)
    track = c.read(ACTIVE, 1)[0]
    print(f"active track {track + 1}; picks {picks}", flush=True)
    # every write to this track's machine word in the frame: the writing pc, the value, how often, and the phase it
    # was first seen in (2026-12-12, TO-BUILD A9)
    from unicorn import UC_HOOK_MEM_WRITE                        # noqa: PLC0415
    from unicorn.m68k_const import UC_M68K_REG_PC, UC_M68K_REG_A0, UC_M68K_REG_A1   # noqa: PLC0415
    W_AT = FRAME_CF + FR.header_offset(FR.MACHINE, track)
    writes, phase = {}, {"p": "start"}

    def wrote(uc, access, addr, size, value, _u):
        k = (uc.reg_read(UC_M68K_REG_PC), addr - W_AT, size, value & 0xFFFFFFFF, phase["p"])
        if k not in writes:
            writes[k] = [0, uc.reg_read(UC_M68K_REG_A0), uc.reg_read(UC_M68K_REG_A1)]
        writes[k][0] += 1
    c.uc.hook_add(UC_HOOK_MEM_WRITE, wrote, begin=W_AT, end=W_AT + 1)

    def kit_type():
        kit = c.long(KIT)
        return struct.unpack(">b", c.read(kit + 52 + 1163 * track + 0xDE, 1))[0]

    def frame_word(array):
        off = FR.header_offset(array, track)
        return struct.unpack(">H", c.read(FRAME_CF + off, 2))[0]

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
    for _ in range(4):
        c.period()
    print(f"  start: kit type {kit_type()} (row 0 is type {rows[0]}); frame machine word {frame_word(FR.MACHINE)}; "
          f"every track's: {[struct.unpack('>H', c.read(FRAME_CF + FR.header_offset(FR.MACHINE, t), 2))[0] for t in range(16)]}", flush=True)
    out, ok = [], True
    for i, t in enumerate(picks):
        phase["p"] = f"pick {i} (type {t})"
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
        pre = []
        for _ in range(3):
            c.period()
            pre.append(frame_word(FR.MACHINE))
        print(f"    after pick {i} (type {t}), before the trigger: frame machine word over 3 periods {pre}", flush=True)
        kit = c.long(KIT)
        snd = c.read(kit + 52 + 1163 * track, 1163)              # the track's sound after the pick (its parameters)
        pn.hold(key(25 + track), 1_000_000)
        types, trigs, peaks = [], 0, []
        for k in range(a.hold):
            c.period()
            types.append(frame_word(FR.MACHINE))
            if frame_word(FR.TRIG_NOTE):
                trigs += 1
            if a.dsp:
                try:
                    peaks.append(max((abs(x) for x in c.last_bufs[track]), default=0.0))
                except Exception:                                 # noqa: BLE001
                    peaks.append(None)
        pn.let_go(key(25 + track), 1_000_000)
        for _ in range(8):
            c.period()
        heard = sum(1 for x in peaks if x and x > 1e-4)
        row = {"i": i, "want": t, "kit_type": got, "sound": snd.hex(), "frame_types": sorted(set(types)), "frame_types_each": types, "frame_before_trigger": pre, "trigger_periods": trigs,
               "heard_periods": heard if a.dsp else None, "peaks": [round(x, 5) if x else x for x in peaks]}
        # (the frame's machine word is the DSP's dispatch type: the sample machines share 8; RIFT walk types all 18: the walk dispatch, the machine itself travels on the link)
        good = got == t and (t < 18 or set(types) == {18}) and trigs >= 1 and (not a.dsp or heard >= a.hold // 2)
        row["ok"] = good
        ok = ok and good
        out.append(row)
        print(f"  {'ok  ' if good else 'FAIL'}  pick {i}: type {t}: kit {got}, frame {sorted(set(types))}, "
              f"trigger in {trigs} periods" + (f", heard in {heard}/{a.hold}" if a.dsp else ""), flush=True)
    print("  writes to the frame's machine word (pc, offset, size, value, first phase: count, a0, a1):", flush=True)
    for k, v in sorted(writes.items(), key=lambda kv: (kv[0][4], kv[0][0])):
        print(f"    pc {k[0]:#010x} +{k[1]} size {k[2]} value {k[3]:#x} in {k[4]}: x{v[0]} a0 {v[1]:#010x} a1 {v[2]:#010x}", flush=True)
    res = {"ok": ok, "track": track, "writes": [[*k, *v] for k, v in writes.items()], "picks": out, "faults": [str(f) for f in c.faults()][:5]}
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    print(f"\nreselect: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
