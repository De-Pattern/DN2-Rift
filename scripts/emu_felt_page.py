"""FELT on the panel (dnfw.felt.coldfire): MACHINE SEL's FLTR column as a player opens it, FELT picked from it, its page beside Lowpass 4's.

    DT2_SECTIONS=../sec111 DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin DNFW_EMU_FLAGS='{"weakptr": false}' \\
        ../digikit/.venv/bin/python -u scripts/emu_felt_page.py --snapshot BOOTED.snap --stock ../sec111/section_3_MAIN_OS.bin [--png-dir DIR]

BOOTED.snap is scripts/emu_machine_boot.py's for this build (the list's rows are built at boot). Every row of the list is picked in order with YES:
the active track's filter byte must become that row's type; the FLTR page is drawn after each. FELT's page must be Lowpass 4's, pixel for pixel, at
the same settings; no read below 0x40000000 by code of ours, and no EXCEPTION."""
import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]

from emu_machine_sweep import ACTIVE, FLTR, KIT, Run      # noqa: E402
from emulib.panel import DOWN, NO, RIGHT, UP, YES                    # noqa: E402

FILTER = 0xDF


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--png-dir", default=None)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    from dnfw.felt import coldfire as FC                         # noqa: PLC0415
    from dnfw.waverider import dsp                               # noqa: PLC0415
    order = FC.LIST if dsp.FELT else FC.LIST[:-1]
    r = Run(a.snapshot, pathlib.Path(a.stock).read_bytes(), a.png_dir)
    r.step = "settle"
    r.panel.settle(20_000_000)
    track = r.m.read(ACTIVE, 1)[0]
    ftype = lambda: struct.unpack(">b", r.m.read(r.m.long(KIT) + 52 + 1163 * track + FILTER, 1))[0]      # noqa: E731

    def open_list():
        """MACHINE SEL ([FUNC] + [SYN]) and RIGHT to its FLTR column: the cursor on the track's own type, put at Multi-Mode here, the first row"""
        r.m.write(r.m.long(KIT) + 52 + 1163 * track + FILTER, bytes(1))
        r.machine_sel()
        r.panel.tap(RIGHT)
        r.panel.settle(3_000_000)

    def pick(k, want):
        """YES on row K (a YES on the type a track already has closes MACHINE SEL, stock's: so never that)"""
        r.panel.tap(YES)
        got = ftype()
        rows.append({"row": k, "want": want, "got": got})
        print(f"  {'ok  ' if got == want else 'FAIL'}  row {k}: type {want} picked, the track holds {got}", flush=True)
    rows, pages = [], {}
    r.step = "the FLTR column"
    before = r.frame()
    open_list()
    opened = r.frame() != before
    r.panel.screen("felt_list")
    for k in range(1, len(order)):
        r.step = f"row {k} (type {order[k]})"
        r.panel.tap(DOWN)
        pick(k, order[k])
    r.panel.screen("felt_list_last")
    for _ in range(len(order) - 1):
        r.panel.tap(UP)
    pick(0, order[0])
    for want in (0, FC.CLONE, *((FC.TYPE,) if dsp.FELT else ())):
        r.step = f"the FLTR page of type {want}"
        if want:
            open_list()
            for _ in range(order.index(want)):
                r.panel.tap(DOWN)
            pick(order.index(want), want)
        r.panel.tap(NO)
        shown = []                              # [FLTR] turns between the page's two: both, in either order
        for k in (1, 2):
            r.tap(FLTR)
            r.panel.settle(4_000_000)
            r.panel.screen(f"felt_page{k}_type{want}")
            shown.append(r.frame())
        pages[want] = frozenset(shown)
    facts = {"the list opened": opened, "every row sets its type": all(x["want"] == x["got"] for x in rows),
             "no read below 0x40000000 by our code": not r.low, "no EXCEPTION": not r.faults}
    if dsp.FELT:
        facts["FELT's two pages are Lowpass 4's, and not Multi-Mode's"] = len(pages[0]) == 2 and pages[FC.TYPE] == pages[FC.CLONE] != pages[0]
    for f, ok in facts.items():
        print(f"  {'ok  ' if ok else 'FAIL'}  {f}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"ok": all(facts.values()), "facts": facts, "rows": rows, "low": r.low, "faults": r.faults}, indent=1))
    print("felt page: " + ("PASS" if all(facts.values()) else "FAIL"))
    return 0 if all(facts.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
