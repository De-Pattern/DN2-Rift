"""RIFT v0.44: SETUP > ROUTE AUDIO TO on the build's own power-on, driven by its keys (after kittito's
scripts/emu_route_screen.py, his v0.640..v0.642 cases; the per-pattern routes and the FX page's shortcuts,
which RIFT does not port, left out).

    DT2_SYX=.. DT2_SECTIONS=../sec111 DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin \\
    DNFW_EMU_FLAGS='{"weakptr": false}' ../digikit/.venv/bin/python -u \\
        scripts/emu_route_screen.py --snapshot BOOTED.snap --stock STOCK_SECTION_3 [--png-dir DIR] [--json OUT]

BOOTED.snap is scripts/emu_machine_boot.py's. Hold a track's [TRIG], press its targets' [TRIG]s.

- SETUP (FUNC + FLTR) opens with no EXCEPTION, ROUTE AUDIO TO is the TRACK section's first row (before PLAY
  MODE), and YES opens our screen (route.c's draw runs on it);
- 1 > 2, 4 > 5 6, 11 > 10 12 13 16, 13 > 15: exactly those targets, the held track held while its [TRIG] is down
  and let go with it;
- 2 > 1 refused (a loop), 11's sixth target refused (five at most), neither changing anything;
- the record the DSP gets (ro_words[ro_cur]): its magic, the masks, every source before its targets, its sum;
- NO closes it, YES opens it again with the routes kept; the title bar drawn as stock's, ROUTE 1 TO ... while
  [TRIG] 1 is held;
- a route pressed again goes;
- no read below 0x40000000 by our code, no EXCEPTION. The screens are kept (--png-dir).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(os.environ.get("DNFW_SCRIPTS", pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_machine_sweep as S                                  # noqa: E402
from emulib.panel import DOWN, NO, UP, YES                     # noqa: E402

OWNER = {0: [1], 3: [4, 5], 10: [9, 11, 12, 15], 12: [14]}     # his example, tracks from 0
PATTERN_ROWS = 5                    # v0.642: stock's SETUP builder makes five section-1 rows before the TRACK section
ROUTE_MAGIC, ROUTE_WORDS, ROUTE_MASKS, ROUTE_ORDER = 0x5254, 15, 1, 9   # dnfw.route.program's (test_route_program)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--stock", required=True)
    ap.add_argument("--png-dir", default="out/route_screens")
    ap.add_argument("--json")
    a = ap.parse_args()
    from dnfw.mods import waverider as W
    lay = W.SPEC["layout"]
    stock = pathlib.Path(a.stock).read_bytes()
    r = S.Run(a.snapshot, stock, a.png_dir)
    P = r.panel
    facts: dict[str, bool] = {}
    notes: dict[str, object] = {}

    def u32(addr):
        return struct.unpack(">I", bytes(r.uc.mem_read(addr, 4)))[0]

    def masks():
        m = struct.unpack(">16H", bytes(r.uc.mem_read(lay["ro_mask"], 32)))
        return {s: [t for t in range(16) if m[s] >> t & 1] for s in range(16) if m[s]}

    def held():
        return struct.unpack(">i", bytes(r.uc.mem_read(lay["ro_held"], 4)))[0]

    draws = [0]
    from unicorn import UC_HOOK_CODE
    r.uc.hook_add(UC_HOOK_CODE, lambda *x: draws.__setitem__(0, draws[0] + 1),
                  begin=lay["ro_draw"], end=lay["ro_draw"])

    down: dict[int, int] = {}

    def send(key, is_down, after):
        ch, bit = key
        m = down.get(ch, 0)
        m = m | (1 << bit) if is_down else m & ~(1 << bit)
        down[ch] = m
        P.m.pc = P.panelin.buttons(P.m.m, P.profile, ch, m)
        P.settle(after)

    def trig(k):
        return S.code_key(S.TRIG1 + k)

    def route(src, dsts, shot=None):
        send(trig(src), True, 3_000_000)
        ok = held() == src
        for d in dsts:
            send(trig(d), True, 2_000_000)
            send(trig(d), False, 3_000_000)
        ok = ok and held() == src
        if shot:
            P.screen(shot)
        send(trig(src), False, 3_000_000)
        return ok and held() == -1

    r.step = "open"
    P.settle(4_000_000)
    P.hold(S.FUNC, 3_000_000)
    P.tap(S.FLTR, after=3_000_000)
    P.let_go(S.FUNC)
    P.settle(8_000_000)
    for _ in range(24):                     # past the top: the cursor stays on the first row
        P.tap(UP, after=1_500_000)
    for _ in range(PATTERN_ROWS):           # v0.642: the PATTERN section's rows, then the TRACK section's first
        P.tap(DOWN, after=1_500_000)
    P.screen("route_00_setup_track_first")
    n0 = draws[0]
    P.tap(YES, after=8_000_000)
    P.screen("route_01_open")
    facts["SETUP opens and ROUTE AUDIO TO, the TRACK section's first row (before PLAY MODE), opens our screen"] = (
        u32(lay["ro_view"]) != 0 and draws[0] > n0 and not r.faults)
    facts["nothing routed at the start"] = masks() == {}

    r.step = "owner"
    held_ok = route(0, [1], "route_02_hold1")
    held_ok &= route(3, [4, 5])
    held_ok &= route(10, [9, 11, 12, 15], "route_03_hold11")
    held_ok &= route(12, [14])
    P.settle(4_000_000)
    P.screen("route_04_owner_example")
    got = masks()
    notes["owner"] = got
    facts["the owner's example routed exactly: 1>2, 4>5 6, 11>10 12 13 16, 13>15"] = got == OWNER
    facts["a held [TRIG] is the held track until it is let go"] = held_ok
    # RIFT v0.44 (the release review's R-B1): each route made to a track whose machine is not an FX machine
    # (CONTACT, CHORUS: the sound's machine byte) is kept and said (NO FX); none refused
    from dnfw.contact import machines as _CM
    from dnfw.chorus import machines as _HM
    kit = u32(0x800052A0)
    kind = {t: struct.unpack(">b", bytes(r.uc.mem_read(kit + 52 + 1163 * t + 0xDE, 1)))[0] for t in range(16)} if kit else {}
    want_noted = sum(1 for ts in OWNER.values() for t in ts if kind.get(t) not in (_CM.TYPE, _HM.TYPE))
    notes["noted"] = (u32(lay["ro_noted"]), want_noted, kind)
    facts["v0.44: each route made to a track with no FX machine is kept and says NO FX, the others not; none refused"] = (
        bool(kind) and u32(lay["ro_noted"]) == want_noted and u32(lay["ro_refused"]) == 0)

    r.step = "refused"
    ref0 = u32(lay["ro_refused"])
    route(1, [0], "route_05_loop")
    loop_ok = u32(lay["ro_refused"]) == ref0 + 1 and masks() == OWNER
    route(10, [13, 8], "route_06_max5")
    five = {**OWNER, 10: [9, 11, 12, 13, 15]}
    max_ok = u32(lay["ro_refused"]) == ref0 + 2 and masks() == five
    facts["2>1 refused (a loop), nothing changed"] = loop_ok
    facts["a sixth target refused (five at most), the fifth kept"] = max_ok

    r.step = "record"
    P.settle(4_000_000)
    cur = u32(lay["ro_cur"]) & 1
    words = [u32(lay["ro_words"] + 4 * (cur * ROUTE_WORDS + k)) for k in range(ROUTE_WORDS)]
    want = [0] * ROUTE_WORDS
    for s_, ts in five.items():
        for t in ts:
            want[ROUTE_MASKS + s_ // 2] |= 1 << (t + 16 * (s_ & 1))
    order = [words[ROUTE_ORDER + i // 4] >> (8 * (i & 3)) & 0xFF for i in range(16)]
    pos = {t: i for i, t in enumerate(order)}
    facts["the DSP's record: magic, masks, every source before its targets, sum"] = (
        words[0] >> 16 == ROUTE_MAGIC
        and words[ROUTE_MASKS:ROUTE_ORDER] == want[ROUTE_MASKS:ROUTE_ORDER]
        and sorted(order) == list(range(16))
        and all(pos[s] < pos[t] for s, ts in five.items() for t in ts)
        and words[-1] == sum(words[:-1]) & 0xFFFFFFFF)
    notes["record"] = [f"{w:08x}" for w in words]

    r.step = "reopen"
    P.tap(NO, after=8_000_000)
    P.screen("route_07_closed")
    n1 = draws[0]
    P.tap(YES, after=8_000_000)
    P.screen("route_08_reopened")
    facts["NO closes it, YES opens it again with the routes kept"] = draws[0] > n1 and masks() == five

    # the title bar (stock's way: the top seven rows inverted), ROUTE 1 TO ... while [TRIG] 1 is held
    r.step = "title"

    def band():
        lit = set(P.panel.lit(bytes(P.capture.frames[-1]))) if P.capture and P.capture.frames else set()
        return sum(1 for x in range(128) for y in range(7) if (x, y) in lit) / (128 * 7), lit
    title_band, _ = band()
    send(trig(0), True, 3_000_000)
    P.screen("route_09_held_1")
    held_band, held_px = band()
    send(trig(0), False, 3_000_000)
    P.screen("route_10_let_go")
    _, free_px = band()
    top_rows = lambda px: {p for p in px if p[1] < 7}                # noqa: E731
    notes["title band lit"] = round(title_band, 3)
    facts["the title bar drawn as stock's (the top seven rows lit but its text), TRACK ROUTING, and ROUTE 1 TO ... "
          "while [TRIG] 1 is held (the bar's text changes)"] = (
        title_band > 0.6 and held_band > 0.6 and top_rows(held_px) != top_rows(free_px))

    r.step = "unroute"
    route(12, [14], "route_11_unrouted")
    facts["a route pressed again goes (13 > 15 taken away)"] = 12 not in masks() and masks().get(10) == five[10]

    facts["no read below 0x40000000 by our code"] = not r.low
    facts["no EXCEPTION"] = not r.faults
    ok = all(facts.values())
    for k, v in facts.items():
        print(f"  {'ok  ' if v else 'FAIL'}  {k}")
    if not ok:
        print("  routes:", notes.get("owner"), "noted:", notes.get("noted"), "faults:", r.faults[:3], "low:", r.low[:3])
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"ok": ok, "facts": facts, "notes": notes,
                                                    "faults": r.faults[:8], "low": r.low[:8]}, indent=1))
    print(f"\n  route screen: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
