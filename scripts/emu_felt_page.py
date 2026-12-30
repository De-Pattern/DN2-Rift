"""FELT on the panel (dnfw.felt.coldfire): the FLTR list as a player opens it, FELT picked from it, its page beside Lowpass 4's.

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

from emu_machine_sweep import ACTIVE, FLTR, FUNC, KIT, Run      # noqa: E402
from emulib.panel import DOWN, NO, UP, YES                      # noqa: E402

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
        r.panel.hold(FUNC, 3_000_000)
        r.panel.tap(FLTR, after=3_000_000)
        r.panel.let_go(FUNC)
        r.panel.settle(10_000_000)
    r.step = "the FLTR list"
    r.tap(FLTR)
    before = r.frame()
    open_list()
    opened = r.frame() != before
    r.panel.screen("felt_list_open")
    for _ in range(len(order) + 3):
        r.panel.tap(UP)
    rows, pages = [], {}
    for k, want in enumerate(order):
        r.step = f"row {k} (type {want})"
        if k:
            r.panel.tap(DOWN)
        r.panel.tap(YES)
        r.panel.settle(8_000_000)
        got = ftype()
        r.panel.screen(f"felt_row{k}_type{want}")
        r.tap(NO)
        r.tap(FLTR)
        r.panel.settle(5_000_000)
        r.panel.screen(f"felt_page_type{want}")
        pages[want] = r.frame()
        rows.append({"row": k, "want": want, "got": got})
        print(f"  {'ok  ' if got == want else 'FAIL'}  row {k}: type {want} picked, the track holds {got}", flush=True)
        open_list()
        # the list opens on the track's own row
    r.tap(NO)
    facts = {"the list opened": opened, "every row sets its type": all(x["want"] == x["got"] for x in rows),
             "no read below 0x40000000 by our code": not r.low, "no EXCEPTION": not r.faults}
    if dsp.FELT:
        facts["FELT's page is Lowpass 4's"] = pages.get(FC.TYPE) == pages.get(FC.CLONE) != pages.get(0)
    for f, ok in facts.items():
        print(f"  {'ok  ' if ok else 'FAIL'}  {f}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"ok": all(facts.values()), "facts": facts, "rows": rows, "low": r.low, "faults": r.faults}, indent=1))
    print("felt page: " + ("PASS" if all(facts.values()) else "FAIL"))
    return 0 if all(facts.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
