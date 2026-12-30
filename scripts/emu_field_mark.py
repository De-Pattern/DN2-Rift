"""STRATA FIELD's mark (dnfw.strata.machines FIELD_*) under the firmware's own code: stock's setter (0x40037326's write, through smp_quant) cannot change it
on a STRATA track, whatever the value; MACHINE SEL's own write can; FASCIA's VARY, the same record, still turns; stock's SAVE and LOAD carry it.

    (emu_felt_load.py's environment) ../digikit/.venv/bin/python scripts/emu_field_mark.py --build SECTION_3.bin --stock STOCK_SECTION_3 --snapshot boot400M.snap"""
import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]

import emu_boot_engine as E                                    # noqa: E402
from emu_felt_load import Machine, differences, platform       # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for n in ("--build", "--stock", "--snapshot"):
        ap.add_argument(n, required=True)
    a = ap.parse_args()
    from dnfw.strata import machines as SM                        # noqa: PLC0415
    sy = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    stock, img = pathlib.Path(a.stock).read_bytes(), pathlib.Path(a.build).read_bytes()
    m = Machine(a.snapshot)
    for va, b in differences(stock, img):
        m.write(va, bytes(b))
    for va, b in platform.runtime(img):
        m.write(va, b)
    m.flush()
    bad = []

    def told(ok, what):
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        if not ok:
            bad.append(what)
    AT = 0x14 + 2 * 64

    def live(ftype, word):
        s = bytearray(E.SOUND_BYTES)
        s[0xDE] = ftype
        s[AT:AT + 2] = struct.pack(">H", word)
        at = m.alloc(E.SOUND_BYTES + 16)
        m.write(at, bytes(s))
        return at

    # the setter's write itself: d0 the sound, d2 the slot, d3 the value, d4 the record (hooks.S smp_quant_hook): its C half gives the word written
    def setter(ftype, word, value, own=0):
        at = live(ftype, word)
        m.write(sy["fsc_q_off"], struct.pack(">I", own))
        got = m.call(sy["smp_quant"], at, 64, value, SM.FIELD_RECORD)
        m.write(sy["fsc_q_off"], bytes(4))
        return got & 0xFFFF
    vals = [0, 0x4000, 0x7F00, SM.FIELD_MARK, SM.FIELD_MARK + 1, *(v << 8 for v in range(0, 128, 9))]
    told(all(setter(SM.TYPE, SM.FIELD_MARK, v) == SM.FIELD_MARK for v in vals), f"FIELD stays on under {len(vals)} values from a CC, a knob or CONTROL ALL")
    told(all(setter(SM.TYPE, 0, v) == 0 for v in vals), "plain STRATA stays plain under the same, the mark's own value among them")
    told(setter(SM.TYPE, 0, SM.FIELD_MARK, 1) == SM.FIELD_MARK and setter(SM.TYPE, SM.FIELD_MARK, 0, 1) == 0, "MACHINE SEL's own write goes through, on and off")
    told(setter(18, 0x1000, 0x4000) == 0x4000, "FASCIA's VARY, the same record, still turns (the control)")
    for word in (SM.FIELD_MARK, 0):
        st, back = m.alloc(E.STORED + 16), m.alloc(E.SOUND_BYTES + 16)
        m.call(E.SAVE, st, live(SM.TYPE, word), 0)
        m.call(E.LOAD, back, st)
        d = bytes(m.read(back, E.SOUND_BYTES))
        got = struct.unpack_from(">H", d, AT)[0]
        told(d[0xDE] == SM.TYPE and got == word, f"SAVE and LOAD: type {d[0xDE]}, the word {got:#x} (saved {word:#x})")
    print("field mark: " + ("PASS" if not bad else "FAIL"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
