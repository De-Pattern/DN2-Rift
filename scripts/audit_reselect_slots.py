"""(audit_reselect.py with every voice slot logged; a file of its own because two audit passes overlapped on
2026-12-12 and both changed audit_reselect.py.) Audit copy of scripts/emu_reselect.py (stab/v0.57), read only: the same MACHINE SEL scene on both processors, but the
frame's machine word is also printed at the start (every track's), over three periods after each pick before the
[TRIG] is held, and for every period of the held trigger (frame_types_each in the JSON). emu_reselect.py only checks
the word for a pick of one of our types; this shows it for a stock pick after one of ours (TO-BUILD A9, 2026-12-12).

    DT2_SYX=../Digitone_II_OS1.11.syx DT2_SECTIONS=../sec111 DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin \\
      DNFW_EMU_FLAGS='{"weakptr": false}' ../digikit/.venv/bin/python -u scripts/audit_reselect.py \\
        --build RELEASED.syx --snapshot BOOTED.snap --stock ../Digitone_II_OS1.11.syx [--dsp] --picks 2,18,0,19,2 --hold 6

Added 2026-12-12 evening (the fourteenth report): every voice slot's word and its source byte (0x8000487c + 153 * slot)
at the end of each hold, each write to those source bytes, `--frames OUT.json` (every period's raw frame),
`--level HEX` (force the LEVEL words the DSP reads), `--smoother-model` (stock's smoother 0x400db12a as the instrument
computes it: emu_slides.py's model), `--frame-param IDX=HEX` (force a slot parameter in the frame the DSP reads),
`--poke-param IDX=HEX` (write a word of the track's sound) and, with --dsp, each slot's buffer peak.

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
    p.add_argument("--level", default=None, help="hex: force every slot's LEVEL word (frame 116 + 2s) to this before the DSP "
                   "reads the frame (the runner's own frames carry 6400; this harness's carry about 02ea)")
    p.add_argument("--smoother-model", action="store_true",
                   help="run stock's parameter smoother 0x400db12a as the instrument computes it (emu_slides.py's model, "
                        "copied): digikit's EMAC halves fractional products, so under the emulator every smoothed frame "
                        "word settles at 2.9 % of its value. The state is also set to its source one period into each "
                        "hold, so a note need not wait 100 periods of glide (a harness aid, not the instrument)")
    p.add_argument("--poke-param", default=None, help="IDX=HEX[,IDX=HEX]: after each pick, before the trigger, write these "
                   "parameter words into the track's sound (sound + 20 + 2 * IDX), e.g. 81=0000 for the amp attack")
    p.add_argument("--frame-param", default=None, help="IDX=HEX[,IDX=HEX]: force these slot parameters (frame indices 25..99) "
                   "on every slot in the frame the DSP reads, e.g. 81=0000: the amp attack, 0x7232 in this booted state")
    p.add_argument("--fsc", action="store_true", help="with --dsp (2026-12-12, the fifteenth report): FASCIA's own voice on "
                   "this track each held period, read from the DSP: every voice slot that is `on` with its `blocks` word, and the largest |Z| "
                   "(the shared scratch array of the last FASCIA voice run), so a pick's periods cannot be the "
                   "note before's tail in the track buffer")
    p.add_argument("--gap", type=int, default=8, help="periods after the release before the next pick (8); the track "
                   "buffer's peak over the last of them is printed")
    p.add_argument("--frames", default=None, help="write every period's raw frame (hex) from the first pick on, with its phase")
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
    # the word's source (2026-12-12 evening, A9): stock's composer (0x4002757c) reads byte 0 of a 153-byte block per
    # VOICE SLOT at 0x8000487c + 153 * slot, which stock's delivery 0x4002549c(sound, slot) fills from sound + 222 at a
    # note-on (csrc/include/dn2_111.h). So the frame's word s is voice slot s's machine, not track s's. Every write
    # to byte 0 of each slot's block is logged: slot, value, the return address on the stack, the phase.
    SRC0, SRC_STRIDE = 0x8000487C, 153
    from unicorn.m68k_const import UC_M68K_REG_A7                # noqa: PLC0415
    src_writes = {}

    def src_wrote(uc, access, addr, size, value, _u):
        if (addr - SRC0) % SRC_STRIDE:
            return
        sp = uc.reg_read(UC_M68K_REG_A7)
        ret = struct.unpack(">I", bytes(uc.mem_read(sp, 4)))[0]
        k = ((addr - SRC0) // SRC_STRIDE, (value >> (8 * (size - 1))) & 0xFF, uc.reg_read(UC_M68K_REG_PC), ret, phase["p"])
        src_writes[k] = src_writes.get(k, 0) + 1
    c.uc.hook_add(UC_HOOK_MEM_WRITE, src_wrote, begin=SRC0, end=SRC0 + SRC_STRIDE * 16)

    def all_words():
        return [struct.unpack('>H', c.read(FRAME_CF + FR.header_offset(FR.MACHINE, t), 2))[0] for t in range(16)]

    def src_bytes():
        return [struct.unpack('>b', c.read(SRC0 + SRC_STRIDE * s, 1))[0] for s in range(16)]

    if a.level:
        lv = struct.pack(">H", int(a.level, 16)) * 16

        def force_level(fb):
            return fb[:FR.LEVEL] + lv + fb[FR.LEVEL + 32:]
        c.frame_filter = force_level
    SM_STATE, SM_SRC, SM_OUT, SM_N = 0x8000DE60, 0x80003AF0, 0x800068E4, 1734
    sm_calls = {"n": 0}
    if a.smoother_model:
        from unicorn import UC_HOOK_CODE                         # noqa: PLC0415
        from unicorn.m68k_const import UC_M68K_REG_D0            # noqa: PLC0415

        def smoother(uc_, address, size, user):
            sm_calls["n"] += 1
            src = struct.unpack(f">{SM_N}H", c.read(SM_SRC, 2 * SM_N))
            st = list(struct.unpack(f">{SM_N}i", c.read(SM_STATE, 4 * SM_N)))
            outw = []
            for q in range(SM_N):
                v = (0x7C29 * st[q] + 0x3D7 * (src[q] << 16)) >> 15
                v = max(-0x80000000, min(0x7FFFFFFF, v))
                st[q] = v
                outw.append(((v + 0x8000) >> 16) & 0xFFFF)
            c.poke(SM_STATE, struct.pack(f">{SM_N}i", *st))
            for tt in range(16):
                for off in (42, 58, 74):
                    outw[(off + 202 * tt) // 2] = src[(off + 202 * tt) // 2]
            c.poke(SM_OUT, struct.pack(f">{SM_N}H", *outw))
            c.poke(0x80007670, c.read(SM_SRC + 3468, 0x990))
            sp = uc_.reg_read(UC_M68K_REG_A7)
            ret = struct.unpack(">I", bytes(uc_.mem_read(sp, 4)))[0]
            uc_.reg_write(UC_M68K_REG_A7, sp + 4)
            uc_.reg_write(UC_M68K_REG_D0, SM_OUT)
            uc_.reg_write(UC_M68K_REG_PC, ret)
        c.uc.hook_add(UC_HOOK_CODE, smoother, begin=0x400DB12A, end=0x400DB12A)

    def sm_seed():
        src = struct.unpack(f">{SM_N}H", c.read(SM_SRC, 2 * SM_N))
        c.poke(SM_STATE, struct.pack(f">{SM_N}i", *[x << 16 for x in src]))
    if a.frame_param:
        fp = [(int(kv.split("=")[0]), struct.pack(">H", int(kv.split("=")[1], 16))) for kv in a.frame_param.split(",")]
        prev_filter = c.frame_filter

        def force_params(fb):
            fb = bytearray(prev_filter(fb) if prev_filter else fb)
            for ix, wd in fp:
                for sl in range(16):
                    o = FR.slot_offset(sl, ix)
                    fb[o:o + 2] = wd
            return bytes(fb)
        c.frame_filter = force_params
    frames = []
    if a.frames:
        _period = c.period

        def period_logged(*x, **k):
            r = _period(*x, **k)
            frames.append([phase["p"], phase.get("s", ""), c.last_frame.hex()])
            return r
        c.period = period_logged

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
        phase["s"] = "before"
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
        if a.poke_param:
            kit_ = c.long(KIT)
            for kv in a.poke_param.split(","):
                ix, hx = kv.split("=")
                c.poke(kit_ + 52 + 1163 * track + 20 + 2 * int(ix), struct.pack(">H", int(hx, 16)))
        got = kit_type()
        pre = []
        for _ in range(3):
            c.period()
            pre.append(frame_word(FR.MACHINE))
        print(f"    after pick {i} (type {t}), before the trigger: frame machine word over 3 periods {pre}", flush=True)
        kit = c.long(KIT)
        snd = c.read(kit + 52 + 1163 * track, 1163)              # the track's sound after the pick (its parameters)
        phase["s"] = "held"
        pn.hold(key(25 + track), 1_000_000)
        types, trigs, peaks, slot_peaks = [], 0, [], [0.0] * 16
        fsc_rows = []
        for k in range(a.hold):
            c.period()
            if a.smoother_model and k == 0:
                sm_seed()
            types.append(frame_word(FR.MACHINE))
            if frame_word(FR.TRIG_NOTE):
                trigs += 1
            if a.dsp:
                try:
                    peaks.append(max((abs(x) for x in c.last_bufs[track]), default=0.0))
                except Exception:                                 # noqa: BLE001
                    peaks.append(None)
                for sl in range(16):
                    slot_peaks[sl] = max(slot_peaks[sl], max((abs(x) for x in c.last_bufs[sl]), default=0.0))
                if a.fsc:
                    from dnfw.fascia import program as FPG       # noqa: PLC0415
                    FL = FPG.layout()
                    vbs = [(FL.state if s_ < 8 else FL.state2) + FPG.STRIDE * (s_ & 7) for s_ in range(16)]
                    import struct as _st                         # noqa: PLC0415
                    held_w = all_words()                         # (a slot whose frame word is not 18 holds another machine's
                    on_ = [(s_, c.dsp_word(vbs[s_] + 4 * FPG.VOICE["blocks"]),   # state: its words read as FASCIA's mean nothing)
                            round(_st.unpack("<f", _st.pack("<I", c.dsp_word(vbs[s_] + 4 * FPG.VOICE["lim"])))[0], 6),
                            c.dsp_word(FL.lasttype + 4 * s_) if hasattr(FL, "lasttype") else None)   # (the walk's record of the slot's machine last block)
                           for s_ in range(16)                   # lim: the voice's own output peak follower (its limiter's)
                           if held_w[s_] == 18 and c.dsp_word(vbs[s_] + 4 * FPG.VOICE["on"]) == 1]
                    fsc_rows.append((on_, max((abs(x) for x in c.dsp_floats(FL.A["Z"], FPG.BLOCK)), default=0.0)))
        held_words, held_src = all_words(), src_bytes()
        phase["s"] = "released"
        pn.let_go(key(25 + track), 1_000_000)
        gap_peak = 0.0
        for g_ in range(a.gap):
            c.period()
            if a.dsp and g_ == a.gap - 1:
                gap_peak = max((abs(x) for x in c.last_bufs[track]), default=0.0)
        if a.dsp:
            print(f"    pick {i} (type {t}): the track buffer's peak in the last of {a.gap} periods after the release {gap_peak:.3g}", flush=True)
        if a.fsc and fsc_rows:
            print(f"    pick {i} (type {t}): FASCIA's own voice each held period ([(slot on, its blocks, its lim, the walk's last type there)], max |Z| (shared scratch: another walk machine's when one runs after)): "
                  f"{[(o, round(z, 6)) for o, z in fsc_rows]}", flush=True)
        print(f"    pick {i} (type {t}): every slot's frame word at the end of the hold {held_words}; the source bytes {held_src}; "
              f"8 periods after the release {all_words()}", flush=True)
        heard = sum(1 for x in peaks if x and x > 1e-4)
        row = {"i": i, "want": t, "kit_type": got, "sound": snd.hex(), "frame_types": sorted(set(types)), "frame_types_each": types, "frame_before_trigger": pre, "all_slots_held": held_words, "slot_peaks": [round(x, 6) for x in slot_peaks], "source_bytes_held": held_src, "trigger_periods": trigs,
               "heard_periods": heard if a.dsp else None, "fsc_own": fsc_rows, "gap_peak": gap_peak, "peaks": [round(x, 5) if x else x for x in peaks]}
        # (the frame's machine word is the DSP's dispatch type: the sample machines share 8; RIFT walk types all 18: the walk dispatch, the machine itself travels on the link)
        good = got == t and (t < 18 or set(types) == {18}) and trigs >= 1 and (not a.dsp or heard >= a.hold // 2)
        row["ok"] = good
        ok = ok and good
        out.append(row)
        if a.dsp:
            print(f"    pick {i}: each slot's buffer peak over the hold {[round(x, 5) for x in slot_peaks]}", flush=True)
        print(f"  {'ok  ' if good else 'FAIL'}  pick {i}: type {t}: kit {got}, frame {sorted(set(types))}, "
              f"trigger in {trigs} periods" + (f", heard in {heard}/{a.hold}" if a.dsp else ""), flush=True)
    print("  writes to the frame's machine word (pc, offset, size, value, first phase: count, a0, a1):", flush=True)
    for k, v in sorted(writes.items(), key=lambda kv: (kv[0][4], kv[0][0])):
        print(f"    pc {k[0]:#010x} +{k[1]} size {k[2]} value {k[3]:#x} in {k[4]}: x{v[0]} a0 {v[1]:#010x} a1 {v[2]:#010x}", flush=True)
    print("  writes to byte 0 of a voice slot's block (slot, value, pc, return address, phase: count):", flush=True)
    for k, v in sorted(src_writes.items(), key=lambda kv: (kv[0][4], kv[0][0])):
        print(f"    slot {k[0]} value {k[1]} pc {k[2]:#010x} ret {k[3]:#010x} in {k[4]}: x{v}", flush=True)
    if a.smoother_model:
        print(f"  the smoother's model ran {sm_calls['n']} times", flush=True)
    res = {"ok": ok, "smoother_model_calls": sm_calls["n"], "source_writes": [[*k, v] for k, v in src_writes.items()], "track": track, "writes": [[*k, *v] for k, v in writes.items()], "picks": out, "faults": [str(f) for f in c.faults()][:5]}
    if a.frames:
        pathlib.Path(a.frames).write_text(json.dumps(frames))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    print(f"\nreselect: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
