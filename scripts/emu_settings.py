"""RIFT v0.31, RIFT SETTINGS under digikit's ColdFire emulator (csrc/sampler/rec.c's keys,
smp_page.c's set_draw, csrc/jump/jump.c's sector, csrc/sampler/link.c's K_SETS): the gate's check.

    DT2_SECTIONS=../sec111 DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin \\
    DNFW_EMU_FLAGS='{"weakptr": false}' ../digikit/.venv/bin/python -u scripts/emu_settings.py \\
        --build out/b --snapshot ../digikit/out/snapshots/dn2-1.11/ui800M-v014.snap \\
        --json out/settings.json [--png-dir out/settings]

The owner (2026-11-28): "i want an option to lessen or remove it for users", "lets put it in +drive
settings". The +Drive is played by Python (emu_erase.py's harness). Checked:

- **ui**: the browser opened as a person opens it, +DRIVE, RIGHT: the menu, ERASE MOD DATA selected;
  DOWN: SETTINGS; YES: RIFT SETTINGS, the GUARD LOOSE (v0.31: the default). RIGHT: OFF, RIGHT: OFF
  still, LEFT: LOOSE, LEFT: SAFE, LEFT: SAFE still, YES: LOOSE, YES: OFF, YES: SAFE (round), YES: LOOSE. Each change asks the DSP's words again
  (smp_sets_asked) and writes the settings sector (SET_SECTOR: 'DN2S', version 1, flags bit 0
  DIRECT JUMP kept as it was, bits 1..2 the GUARD, the check word), and nothing else is written;
  a key that changes nothing writes nothing. NO: back to the menu, SETTINGS still selected; UP,
  YES: ERASE's first question as before (v0.39's keys), NO: nothing erased; LEFT: the menu shut.
- **boot** (v0.31: LOOSE unless a GUARD was chosen, bit 3): a power-on on each sector: none
  (LOOSE), each mode chosen (kept), an older build's (bit 0 only: LOOSE, DIRECT JUMP on), v0.30's
  SAFE without bit 3 (LOOSE), bits 1..2 = 3 chosen (not a mode: LOOSE), a bad check word
  (ignored: LOOSE, DIRECT JUMP off). Each boot asks the DSP's words once the sector is
  read (smp_sets_asked, smp_sets_due), and writes nothing.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import emu_erase as E                                   # noqa: E402  (its +Drive, harness, browser)

SET = 0x6FF000
MAGIC, VERSION = 0x444E3253, 1
failures: list[str] = []
report: dict = {"checks": {}}


def check(name, ok, detail=""):
    report["checks"][name] = {"ok": bool(ok), "detail": detail}
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def sector(flags, good=True):
    w = [MAGIC, VERSION, flags]
    chk = (~w[0] ^ w[1] ^ w[2]) & 0xFFFFFFFF
    w.append(chk if good else chk ^ 1)
    return b"".join(struct.pack(">I", x) for x in w) + bytes(512 - 16)


def flags_of(disk):
    b = disk.get(SET)
    m, v, f, c = struct.unpack(">4I", b[:16])
    ok = m == MAGIC and v == VERSION and c == (~m ^ v ^ f) & 0xFFFFFFFF and not any(b[16:])
    return f if ok else None


def func_line(machine, panel, lay, screens):
    """stabilization (the Stability Auditor's F3 and F10, 2026-12-11): FUNC held on RIFT SETTINGS draws the DSP's
    timing as the idle packet gives it, now with LIMIT's lowest since FUNC went down (LO), the voices wiped (WIPE)
    and the stock's tail (TAIL). The emulator runs no audio periods: the words are set by hand, as the link would
    leave them, and each one is changed alone; each change must change the screen, and FUNC let go must give the
    page's own lines back."""
    w = lambda n, v, size: machine.write(lay[n], v.to_bytes(size, "big"))      # noqa: E731

    def shot(name):                                     # the frame's pixels (the path is kept for the report)
        screens[name] = panel.screen(f"settings_{name}")
        fr = panel.capture.frames if panel.capture else None
        return bytes(fr[-1]) if fr else b""
    w("smp_periods", 0x10000, 4)
    w("smp_gtime_seen", 0x10000, 4)
    # (REVIEW-v0.57 S-B1: drawn at their longest: a negative WORST, three-digit counters past 999 shown as 999, a
    # three-digit TAIL; the shot "func_long" is kept for a look at the edges)
    gt = [270_000 // 16, 222_000 // 16, 193_000 // 16, 0x8000 - 12_000 // 16]
    machine.write(lay["smp_gtime"], b"".join(v.to_bytes(2, "big") for v in gt))
    w("smp_limit_lo", 270_000 // 16, 2)
    if "smp_tail_raw" in lay:                           # (report 11, Ask 3: the tail's last reading, three digits)
        w("smp_tail_raw", 344_000 // 16, 2)
    w("smp_kills", 4321, 2)
    w("smp_blown_count", 0, 4)
    if "smp_dsp_id" in lay:                             # (2026-12-21: 0.62-t8's gate) the emulator's DSP never answers the
        w("smp_dsp_id", 2, 4)                           # identity ask; a unit with this build's DSP has 2, where the
    panel.settle(6_000_000)                             # bottom line is D/W/T. 3 and 4 draw "DSP ID n" there (below)
    shots = {"off": shot("func_off")}
    w("smp_func_held", 1, 4)
    panel.settle(6_000_000)
    shots["held"] = shot("func_held")
    if "smp_drops" in lay:
        w("smp_drops", 0, 2)
    for name, (sym, v, size) in {"lo": ("smp_limit_lo", 150_000 // 16, 2), "wipe": ("smp_blown_count", 1500, 4),
                                 "tail": ("smp_gtime", None, 0), "raw": ("smp_tail_raw", 251_000 // 16, 2),
                                 "drop": ("smp_drops", 1234, 2)}.items():
        if sym not in lay:
            continue
        if sym == "smp_gtime":
            machine.write(lay[sym] + 4, (99_000 // 16).to_bytes(2, "big"))   # word 2: the tail
        else:
            w(sym, v, size)
        panel.settle(6_000_000)
        shots[name] = shot(f"func_{name}")
    # 2026-12-27 (RIFT-B-063): the title's corner, FUNC held: why the unit last restarted (the reset status register, a byte)
    was = bytes(machine.read(0xEC090001, 1))
    machine.write(0xEC090001, b"\x08")
    panel.settle(6_000_000)
    shots["reset08"] = shot("func_reset08")
    machine.write(0xEC090001, b"\x20")
    panel.settle(6_000_000)
    shots["reset20"] = shot("func_reset20")
    check("FUNC held: the corner shows the reset status register (R08, then R20)", bool(shots["reset20"]) and shots["reset20"] != shots["reset08"],
          "the screen did not change with the register")
    machine.write(0xEC090001, was)                      # (the lines below are compared with the shots above)
    panel.settle(6_000_000)
    if "smp_dsp_id" in lay:                             # F104.2: another firmware's DSP (3) shown in D/W/T's place
        w("smp_dsp_id", 3, 4)
        panel.settle(6_000_000)
        shots["dspid"] = shot("func_dspid3")
        w("smp_dsp_id", 2, 4)
        panel.settle(6_000_000)
        shots["dspid_back"] = shot("func_dspid2")
    w("smp_func_held", 0, 4)
    panel.settle(6_000_000)
    shots["let_go"] = shot("func_letgo")
    check("FUNC held on RIFT SETTINGS: the timing lines in place of the page's own", bool(shots["held"]) and shots["held"] != shots["off"],
          "the screen did not change")
    for name, label in (("lo", "LIMIT's lowest (LO)"), ("wipe", "the voices wiped (WIPE)"), ("tail", "the stock's tail (TAIL)"),
                        ("raw", "the tail's last reading (T held/raw)"), ("drop", "the struck notes dropped (DROP)")):
        if name not in shots:
            continue
        order = [n for n in ("held", "lo", "wipe", "tail", "raw", "drop") if n in shots]
        prev = order[order.index(name) - 1]
        check(f"FUNC held: {label} drawn (its word changed alone changes the screen)", shots[name] != shots[prev],
              "the screen did not change")
    if "dspid" in shots:
        last = [n for n in ("held", "lo", "wipe", "tail", "raw", "drop") if n in shots][-1]
        check("FUNC held: another firmware's DSP (DSP ID 3) drawn in the bottom line's place", shots["dspid"] != shots[last],
              "the screen did not change")
        check("FUNC held: this build's DSP (2) gives the D/W/T line back", shots["dspid_back"] == shots[last],
              "the screen differs")
    check("FUNC let go: the page's own lines back", bool(shots["off"]) and shots["let_go"] == shots["off"], "the screen differs")


def run_ui(a, lay, SMx):
    from emulib.panel import DOWN, LEFT, NO, RIGHT, UP, YES, Panel
    disk = E.Disk()
    disk.put(SET, sector(1))                            # DIRECT JUMP on: kept through every change
    machine, st = E.harness(a, disk, ready=False)
    panel = Panel(machine, png_dir=a.png_dir or "out/settings")
    i32 = lambda n: struct.unpack(">i", machine.read(lay[n], 4))[0]          # noqa: E731
    u8 = lambda n: machine.read(lay[n], 1)[0]                                # noqa: E731
    f0 = len(E.faults(machine))
    panel.settle(20_000_000)
    E.browser(machine, panel, lay, SMx)
    machine.write(E.BLK_READY, struct.pack(">I", 1))
    panel.settle(8_000_000)
    check("the browser opens on its two stores", i32("smp_fb_open") == 1 and i32("smp_fb_store") == -1,
          f"open {i32('smp_fb_open')}, store {i32('smp_fb_store')}")
    check("the settings sector read: DIRECT JUMP on, the GUARD LOOSE (none chosen)", u8("jmp_on") == 1 and u8("jmp_guard") == 1,
          f"jump {u8('jmp_on')}, guard {u8('jmp_guard')}")
    if i32("smp_fb_cur") != 0:
        panel.tap(UP, after=4_000_000)
    screens = report.setdefault("screens", {})
    panel.tap(RIGHT, after=6_000_000)
    screens["menu"] = panel.screen("settings_menu")
    check("+DRIVE, RIGHT: the menu, ERASE MOD DATA selected", i32("smp_fb_menu") == 3 and i32("smp_fb_mcur") == 0,
          f"menu {i32('smp_fb_menu')}, row {i32('smp_fb_mcur')}")
    panel.tap(DOWN, after=6_000_000)
    screens["menu_settings"] = panel.screen("settings_menu_row2")
    check("DOWN: SETTINGS selected", i32("smp_fb_menu") == 3 and i32("smp_fb_mcur") == 1,
          f"menu {i32('smp_fb_menu')}, row {i32('smp_fb_mcur')}")
    panel.tap(YES, after=6_000_000)
    screens["loose"] = panel.screen("settings_loose")
    check("YES: RIFT SETTINGS, the GUARD LOOSE", i32("smp_fb_menu") == 7 and u8("jmp_guard") == 1,
          f"menu {i32('smp_fb_menu')}, guard {u8('jmp_guard')}")
    if "smp_limit_lo" in lay:
        func_line(machine, panel, lay, screens)

    steps = [(RIGHT, "RIGHT", 2), (RIGHT, "RIGHT", 2), (LEFT, "LEFT", 1), (LEFT, "LEFT", 0), (LEFT, "LEFT", 0),
             (YES, "YES", 1), (YES, "YES", 2), (YES, "YES", 0), (YES, "YES", 1)]
    names = ("SAFE", "LOOSE", "OFF")
    for key, kname, want in steps:
        asked, sets, mark, was = i32("smp_sets_asked"), i32("smp_guard_sets"), len(disk.log), u8("jmp_guard")
        panel.tap(key, after=6_000_000)
        panel.settle(6_000_000)                        # jmp_poll writes the sector on the UI pass
        g = u8("jmp_guard")
        writes = [x for x in disk.log[mark:] if x[0] != "R"]
        changed = want != was
        f = flags_of(disk)
        if changed:
            ok = (g == want and i32("smp_sets_asked") == asked + 1 and i32("smp_guard_sets") == sets + 1
                  and writes == [("W", SET, 1)] and f == (1 | want << 1 | 8) and i32("smp_fb_menu") == 7)
        else:
            ok = g == want and i32("smp_sets_asked") == asked and not writes and i32("smp_fb_menu") == 7
        check(f"{kname}: the GUARD {names[want]}" + (", the DSP's words asked again, the sector written (DIRECT JUMP kept)"
                                                     if changed else ", nothing asked or written"),
              ok, f"guard {g}, asked +{i32('smp_sets_asked') - asked}, writes {writes}, flags {f}")
        screens[f"{kname.lower()}_{names[want].lower()}_{len(screens)}"] = panel.screen(f"settings_{names[want].lower()}")
    # RIFT v0.51: MASTER CLIP, the second row: DOWN selects it; RIGHT ON, RIGHT ON still, LEFT OFF, YES ON, YES OFF; each
    # change asks the DSP's words again and writes the sector with bit 4 (the GUARD's bits kept); UP: the GUARD's row
    panel.tap(DOWN, after=6_000_000)
    check("DOWN: MASTER CLIP's row, OFF", i32("smp_set_row") == 1 and u8("jmp_clip") == 0,
          f"row {i32('smp_set_row')}, clip {u8('jmp_clip')}")
    screens["clip_row"] = panel.screen("settings_clip_off")
    for key, kname, want in [(RIGHT, "RIGHT", 1), (RIGHT, "RIGHT", 1), (LEFT, "LEFT", 0), (YES, "YES", 1), (YES, "YES", 0)]:
        asked, sets, mark, was, g0 = i32("smp_sets_asked"), i32("smp_clip_sets"), len(disk.log), u8("jmp_clip"), u8("jmp_guard")
        panel.tap(key, after=6_000_000)
        panel.settle(6_000_000)
        c = u8("jmp_clip")
        writes = [x for x in disk.log[mark:] if x[0] != "R"]
        f = flags_of(disk)
        if want != was:
            ok = (c == want and i32("smp_sets_asked") == asked + 1 and i32("smp_clip_sets") == sets + 1
                  and writes == [("W", SET, 1)] and f == (1 | g0 << 1 | 8 | want << 4) and u8("jmp_guard") == g0)
        else:
            ok = c == want and i32("smp_sets_asked") == asked and not writes and u8("jmp_guard") == g0
        check(f"{kname}: MASTER CLIP {'ON' if want else 'OFF'}" + (", the DSP's words asked again, the sector written (bit 4; the GUARD kept)"
                                                                if want != was else ", nothing asked or written"),
              ok, f"clip {c}, asked +{i32('smp_sets_asked') - asked}, writes {writes}, flags {f}")
        if want:
            screens[f"clip_on_{len(screens)}"] = panel.screen("settings_clip_on")
    # 2026-12-23: PARK VOICES, the third row: ON by default; each change asks the DSP's words again (the fourth: 1 off) and
    # writes the sector with bit 5 (set: off), the GUARD's bits and MSTR DRIVE's kept
    panel.tap(DOWN, after=6_000_000)
    check("DOWN: PARK VOICES' row, ON", i32("smp_set_row") == 2 and u8("jmp_park") == 1,
          f"row {i32('smp_set_row')}, park {u8('jmp_park')}")
    screens["park_on"] = panel.screen("settings_park_on")
    panel.tap(DOWN, after=6_000_000)
    check("DOWN again: still the last row", i32("smp_set_row") == 2, f"row {i32('smp_set_row')}")
    for key, kname, want in [(LEFT, "LEFT", 0), (LEFT, "LEFT", 0), (RIGHT, "RIGHT", 1), (YES, "YES", 0), (YES, "YES", 1)]:
        asked, sets, mark, was = i32("smp_sets_asked"), i32("smp_park_sets"), len(disk.log), u8("jmp_park")
        g0, c0 = u8("jmp_guard"), u8("jmp_clip")
        panel.tap(key, after=6_000_000)
        panel.settle(6_000_000)
        v = u8("jmp_park")
        writes = [x for x in disk.log[mark:] if x[0] != "R"]
        f = flags_of(disk)
        if want != was:
            ok = (v == want and i32("smp_sets_asked") == asked + 1 and i32("smp_park_sets") == sets + 1 and writes == [("W", SET, 1)]
                  and f == (1 | g0 << 1 | 8 | c0 << 4 | (0 if want else 32)))
        else:
            ok = v == want and i32("smp_sets_asked") == asked and not writes
        ok = ok and u8("jmp_guard") == g0 and u8("jmp_clip") == c0
        check(f"{kname}: PARK VOICES {'ON' if want else 'OFF'}" + (", the DSP's words asked again, the sector written (bit 5)"
                                                                if want != was else ", nothing asked or written"),
              ok, f"park {v}, asked +{i32('smp_sets_asked') - asked}, writes {writes}, flags {f}")
        if not want:
            screens[f"park_off_{len(screens)}"] = panel.screen("settings_park_off")
    # RIFT v0.53: MSTR DRIVE LONGHAND takes the master overdrive knob from each frame (block 16 slot 68, the mirror at
    # 0x800068e4 + 34 + 202 x 16 + 2 x 68): the frame's word (CTL_FRAME u16 1320) is 0 for the stock master and the knob
    # goes to the DSP's settings words when it moves; STOCK leaves the frame's word as the knob has it
    # (REVIEW-v0.53 M-B1: the builder copies the mirror into the frame after the hook, so the hook reads and zeroes the
    # mirror's cell; emu_movd checks the frame itself with stock's ISR)
    FRAME_MOVD = 0x8000762E
    def movd_case(on, knob):
        for key in (UP, UP, DOWN):                  # (three rows since 2026-12-23: MSTR DRIVE is the middle one)
            panel.tap(key, after=2_000_000)
        while u8("jmp_clip") != on:
            panel.tap(YES, after=6_000_000)
        f0, s0, a0 = i32("ms_frames"), i32("ms_movd_sends"), i32("smp_sets_asked")
        # (this harness runs no audio interrupt: the mirror's word as the smoother writes it, then the hook called as the
        # interrupt calls it, its stock copy of 0 bytes)
        machine.write(FRAME_MOVD, struct.pack(">H", knob << 8))
        E.guest_call(machine, lay["ms_frame"], 0x80005E60, 0x80005E60, 0)
        word = struct.unpack(">H", machine.read(FRAME_MOVD, 2))[0]
        return {"frames": i32("ms_frames") - f0, "word": word, "movd": u8("ms_movd"), "sends": i32("ms_movd_sends") - s0,
                "asked": i32("smp_sets_asked") - a0}
    r_on = movd_case(1, 64)
    check("LONGHAND, the overdrive knob at 64: the frame's word 0 for the stock master, 64 sent to the DSP",
          r_on["frames"] > 0 and r_on["word"] == 0 and r_on["movd"] == 64 and r_on["sends"] == 1 and r_on["asked"] >= 1, json.dumps(r_on))
    r_off = movd_case(0, 64)
    check("STOCK: the frame's word as the knob has it (the stock overdrive), nothing sent for it",
          r_off["frames"] > 0 and r_off["word"] == 64 << 8 and r_off["sends"] == 0, json.dumps(r_off))
    machine.write(FRAME_MOVD, struct.pack(">H", 0))
    panel.tap(UP, after=6_000_000)
    check("UP: the GUARD's row again", i32("smp_set_row") == 0, f"row {i32('smp_set_row')}")
    panel.tap(NO, after=6_000_000)
    check("NO: back to the menu, SETTINGS still selected", i32("smp_fb_menu") == 3 and i32("smp_fb_mcur") == 1,
          f"menu {i32('smp_fb_menu')}, row {i32('smp_fb_mcur')}")
    mark = len(disk.log)
    panel.tap(UP, after=4_000_000)
    panel.tap(YES, after=6_000_000)
    check("UP, YES: ERASE MOD DATA's first question, as before", i32("smp_fb_menu") == 4,
          f"menu {i32('smp_fb_menu')}")
    panel.tap(NO, after=6_000_000)
    panel.tap(RIGHT, after=4_000_000)
    panel.tap(LEFT, after=4_000_000)
    writes = [x for x in disk.log[mark:] if x[0] != "R"]
    check("NO: nothing erased; RIGHT, LEFT: the menu shut", i32("smp_fb_menu") == 0 and not writes
          and i32("smp_er_state") == 0 and i32("smp_er_lock") == 0, f"menu {i32('smp_fb_menu')}, writes {writes}")
    # [+]/[-] together open the +Drive menu on SETTINGS (owner, 2026-11-29).
    PLUS, MINUS = (6, 5), (6, 7)        # codes 52 and 54 (digikit's devices/digitone-ii.toml: channel 6's exceptions)
    panel.tap(NO, after=6_000_000)      # the browser shut (its store level's NO), the list with it
    panel.tap(PLUS, after=6_000_000)
    check("[+] alone: the browser stays shut", i32("smp_fb_open") == 0 and i32("smp_combo_opens") == 0,
          f"open {i32('smp_fb_open')}, opens {i32('smp_combo_opens')}")
    # one wire channel carries both keys as one mask: [+] goes down with [-] still held (panelin's `held`)
    PI, mm = panel.panelin, panel.m
    # (v0.34, the v0.33 re-cut review's R-B5) a quick roll, [+] 40 ms after [-]: the menu stays shut.
    # This emulator runs no audio periods, so the frame counter is moved on by hand (the review's S-C2):
    # 60 frames between the presses, 60 more with both down, then [+] let go
    FR = 0x4058E8D4

    def frames_on(n):
        machine.write(FR, struct.pack(">I", (machine.long(FR) + n) & 0xFFFFFFFF))
    mm.pc = PI.press(mm.m, panel.profile, 6, 7)
    panel.settle(200_000)
    frames_on(60)
    mm.pc = PI.press(mm.m, panel.profile, 6, 5, held=1 << 7)
    panel.settle(1_000_000)
    frames_on(60)
    panel.settle(2_000_000)
    mm.pc = PI.release(mm.m, panel.profile, 6, 5, held=1 << 7)
    panel.settle(1_000_000)
    mm.pc = PI.release(mm.m, panel.profile, 6, 7)
    panel.settle(6_000_000)
    check("a quick roll, [-] then [+] within 120 ms: the browser stays shut", i32("smp_fb_open") == 0
          and i32("smp_combo_opens") == 0, f"open {i32('smp_fb_open')}, opens {i32('smp_combo_opens')}")
    # [-] held 179 frames, then [+]: one frame short, shut
    mm.pc = PI.press(mm.m, panel.profile, 6, 7)
    panel.settle(4_000_000)
    frames_on(179)
    mm.pc = PI.press(mm.m, panel.profile, 6, 5, held=1 << 7)
    panel.settle(2_000_000)
    mm.pc = PI.release(mm.m, panel.profile, 6, 5, held=1 << 7)
    panel.settle(2_000_000)
    mm.pc = PI.release(mm.m, panel.profile, 6, 7)
    panel.settle(6_000_000)
    check("[-] held 179 frames (one short of 120 ms), then [+]: the browser stays shut", i32("smp_fb_open") == 0
          and i32("smp_combo_opens") == 0, f"open {i32('smp_fb_open')}, opens {i32('smp_combo_opens')}")
    # (the review's S-B5) both put down together and held: opens once both have been down 180 frames
    mm.pc = PI.press(mm.m, panel.profile, 6, 7)
    panel.settle(200_000)
    mm.pc = PI.press(mm.m, panel.profile, 6, 5, held=1 << 7)
    panel.settle(2_000_000)
    shut_at_once = i32("smp_fb_open") == 0
    frames_on(180)
    panel.settle(4_000_000)
    together = (i32("smp_fb_open"), i32("smp_fb_menu"), i32("smp_combo_opens"))
    mm.pc = PI.release(mm.m, panel.profile, 6, 5, held=1 << 7)
    panel.settle(2_000_000)
    mm.pc = PI.release(mm.m, panel.profile, 6, 7)
    panel.settle(6_000_000)
    check("[-] and [+] together, held 120 ms: the +Drive menu (decided in the poll), once", shut_at_once
          and together == (1, 3, 1) and i32("smp_combo_opens") == 1, f"at once shut {shut_at_once}, then {together}, "
          f"opens {i32('smp_combo_opens')}")
    for _ in range(3):
        if i32("smp_fb_open"):
            panel.tap(NO, after=6_000_000)
    check("NO: the browser shut again", i32("smp_fb_open") == 0, f"open {i32('smp_fb_open')}, menu {i32('smp_fb_menu')}")
    # [-] held 300 frames (200 ms), then [+]: on the press
    mm.pc = PI.press(mm.m, panel.profile, 6, 7)
    panel.settle(4_000_000)
    frames_on(300)
    held = (i32("smp_held_hi"), i32("smp_lst_open"), u8("rec_overlay"), i32("smp_fb_open"))
    mm.pc = PI.press(mm.m, panel.profile, 6, 5, held=1 << 7)
    panel.settle(2_000_000)
    mm.pc = PI.release(mm.m, panel.profile, 6, 5, held=1 << 7)
    panel.settle(4_000_000)
    mm.pc = PI.release(mm.m, panel.profile, 6, 7)
    panel.settle(6_000_000)
    check("[-] held, [+]: the +Drive menu, SETTINGS selected", i32("smp_fb_open") == 1 and i32("smp_fb_menu") == 3
          and i32("smp_fb_mcur") == 1 and i32("smp_combo_opens") == 2,
          f"open {i32('smp_fb_open')}, menu {i32('smp_fb_menu')}, row {i32('smp_fb_mcur')}, opens {i32('smp_combo_opens')}, "
          f"held_hi/list/overlay/open with [-] down {held}")
    panel.tap(YES, after=6_000_000)
    check("YES: RIFT SETTINGS, the GUARD as it was", i32("smp_fb_menu") == 7 and u8("jmp_guard") == 1,
          f"menu {i32('smp_fb_menu')}, guard {u8('jmp_guard')}")
    panel.tap(NO, after=6_000_000)
    check("NO: back to the menu", i32("smp_fb_menu") == 3, f"menu {i32('smp_fb_menu')}, guard {u8('jmp_guard')}")
    panel.tap(LEFT, after=4_000_000)
    check("LEFT: the menu shut, the GUARD untouched", i32("smp_fb_menu") == 0 and u8("jmp_guard") == 1,
          f"menu {i32('smp_fb_menu')}, guard {u8('jmp_guard')}")
    check("the GUARD LOOSE (chosen) and DIRECT JUMP on, on the +Drive", flags_of(disk) == 11, f"flags {flags_of(disk)}")
    check("no fault, no harness error", len(E.faults(machine)) == f0 and not st.get("errors"),
          f"faults {len(E.faults(machine)) - f0}, errors {st.get('errors')}")
    return disk


def boot_once(a, lay, disk):
    from emulib.panel import Panel
    machine, st = E.harness(a, disk)
    panel = Panel(machine, png_dir=a.png_dir or "out/settings")
    i32 = lambda n: struct.unpack(">i", machine.read(lay[n], 4))[0]          # noqa: E731
    u8 = lambda n: machine.read(lay[n], 1)[0]                                # noqa: E731
    f0 = len(E.faults(machine))
    mark = len(disk.log)
    panel.settle(30_000_000)
    return {"guard": u8("jmp_guard"), "clip": u8("jmp_clip"), "park": u8("jmp_park"), "jump": u8("jmp_on"), "asked": i32("smp_sets_asked"),
            "loaded": i32("jmp_loaded"), "writes": [x for x in disk.log[mark:] if x[0] == "W" and x[1] == SET],
            "faults": len(E.faults(machine)) - f0, "errors": st.get("errors")}


def run_boot(a, lay, after_ui):
    cases = [("no settings sector", None, 1, 0),
             ("LOOSE chosen, DIRECT JUMP on", sector(1 | 1 << 1 | 8), 1, 1),
             ("OFF chosen", sector(2 << 1 | 8), 2, 0),
             ("SAFE chosen", sector(8), 0, 0),
             ("an older build's sector (bit 0 only)", sector(1), 1, 1),
             ("v0.30's SAFE, none chosen (no bit 3)", sector(0), 1, 0),
             ("v0.30's OFF, no bit 3", sector(2 << 1), 1, 0),
             ("GUARD bits 3 chosen (not a mode)", sector(3 << 1 | 8), 1, 0),
             ("a bad check word", sector(1 | 2 << 1 | 8, good=False), 1, 0),
             ("the ui run's +Drive", "ui", 1, 1),
             ("MASTER CLIP on (bit 4), OFF chosen", sector(2 << 1 | 8 | 16), 2, 0),
             ("PARK VOICES off (bit 5), LOOSE chosen", sector(1 << 1 | 8 | 32), 1, 0)]
    rows = {}
    for name, sec, guard, jump in cases:
        if sec == "ui":
            d = after_ui
            d.log, d.cmds, d.on_trim = [], [], None
        else:
            d = E.Disk()
            if sec is not None:
                d.put(SET, sec)
        r = boot_once(a, lay, d)
        rows[name] = r
        check(f"power-on, {name}: the GUARD {('SAFE', 'LOOSE', 'OFF')[guard]}, DIRECT JUMP {'on' if jump else 'off'}, "
              f"the DSP's words asked, nothing written",
              r["loaded"] == 1 and r["guard"] == guard and r["jump"] == jump and r["asked"] >= 1 and not r["writes"]
              and r["clip"] == (1 if "bit 4" in name else 0) and r["park"] == (0 if "bit 5" in name else 1)
              and r["faults"] == 0 and not r["errors"], json.dumps(r)[:300])
    report["boot"] = rows


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--png-dir", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    for k in ("jmp_guard", "jmp_clip", "smp_set_row", "smp_clip_sets", "smp_sets_asked", "smp_sets_due", "smp_guard_sets", "jmp_loaded", "jmp_park", "smp_park_sets"):
        if k not in lay:
            check(f"the layout has {k}", False)
    if failures:
        print("settings: FAIL " + ", ".join(failures))
        return 1
    sys.path.insert(0, str(HERE.parent / "src"))
    from dnfw.sampler import machines as SMx                    # noqa: PLC0415
    random.seed(31)
    disk = run_ui(a, lay, SMx)
    run_boot(a, lay, disk)
    report["failures"] = failures
    report["ok"] = not failures
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1, default=str) + "\n")
    print(f"settings: {'PASS' if not failures else 'FAIL ' + ', '.join(failures)} ({len(report['checks'])} checks)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
