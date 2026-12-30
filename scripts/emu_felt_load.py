"""A FELT sound saved by this build, loaded by stock's own LOAD (0x400DD1EA) and by the build's, in the ColdFire emulator (dnfw.felt.coldfire).

    DT2_SECTIONS=../sec111 DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin DNFW_EMU_FLAGS='{"weakptr": false}' \\
        ../digikit/.venv/bin/python -u scripts/emu_felt_load.py --build SECTION_3.bin --stock ../sec111/section_3_MAIN_OS.bin \\
            --snapshot ../digikit/out/snapshots/dn2-1.11/boot400M.snap [--other NAME=SECTION_3.bin ...]

Stock (and every --other: DN2 mk2, an older RIFT) must read Lowpass 4 with the same FREQ and RESO, every byte but the unused slot 66 as in the same
sound saved on Lowpass 4; the build itself must read FELT. 2026-12-30, by hand: DN2 mk2 v1.16, RIFT v0.27, v0.61 and 0.62-t19 did too."""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import emu_boot_engine as E                                     # noqa: E402
from dnfw.felt import coldfire as FC                            # noqa: E402
from dnfw.mods import platform                                  # noqa: E402
from emulib.image import differences                            # noqa: E402
from emulib.machine import Machine                              # noqa: E402

VALUES = {**{k: 0x1100 + 0x100 * (k - 60) for k in range(66, 100)}, 68: 0x7F00}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for n in ("--build", "--stock", "--snapshot"):
        ap.add_argument(n, required=True)
    ap.add_argument("--other", action="append", default=[])
    a = ap.parse_args()
    stock = pathlib.Path(a.stock).read_bytes()

    def machine(img):
        m = Machine(a.snapshot)
        if img != stock:
            for va, b in differences(stock, img):
                m.write(va, bytes(b))
            for va, b in platform.runtime(img):
                m.write(va, b)
        m.flush()
        return m

    def save(m, ftype):
        s = bytearray(E.SOUND_BYTES)
        s[0xDE], s[E.FILTER_TYPE] = 1, ftype
        for k, v in VALUES.items():
            s[0x14 + 2 * k:0x16 + 2 * k] = v.to_bytes(2, "big")
        live, st = m.alloc(E.SOUND_BYTES + 16), m.alloc(E.STORED + 16)
        m.write(live, bytes(s))
        m.call(E.SAVE, st, live, 0)
        return bytes(m.read(st, E.STORED))

    def load(m, d):
        st, back = m.alloc(E.STORED + 16), m.alloc(E.SOUND_BYTES + 16)
        m.write(st, d)
        m.call(E.LOAD, back, st)
        return bytes(m.read(back, E.SOUND_BYTES))
    word = lambda b, k: int.from_bytes(b[0x14 + 2 * k:0x16 + 2 * k], "big")      # noqa: E731
    ours = machine(pathlib.Path(a.build).read_bytes())
    felt, lp4 = save(ours, FC.TYPE), save(ours, FC.CLONE)
    ok = load(ours, felt)[E.FILTER_TYPE] == FC.TYPE and load(ours, lp4)[E.FILTER_TYPE] == FC.CLONE
    print(f"  {'ok  ' if ok else 'FAIL'}  this build: FELT comes back as FELT, Lowpass 4 as Lowpass 4", flush=True)
    for name, img in [("stock", stock), *((o.split("=", 1)[0], pathlib.Path(o.split("=", 1)[1]).read_bytes()) for o in a.other)]:
        m = machine(img)
        x, y = load(m, felt), load(m, lp4)
        differ = {i for i in range(len(x)) if x[i] != y[i]}
        good = x[E.FILTER_TYPE] == y[E.FILTER_TYPE] == FC.CLONE and differ <= {FC.LIVE_66, FC.LIVE_66 + 1} and \
            [word(x, 67), word(x, 68)] == [VALUES[67], VALUES[68]]
        print(f"  {'ok  ' if good else 'FAIL'}  {name}: type {x[E.FILTER_TYPE]}, FREQ {word(x, 67):#x}, RESO {word(x, 68):#x}, "
              f"other bytes than a Lowpass 4 sound's: {sorted(map(hex, differ))}", flush=True)
        ok = ok and good
    # the control (REVIEW-v0.62-t20 C3): SAVE with stock's own store back in its place writes FELT's 6, which no other firmware reads as Lowpass 4
    ours.write(FC.SAVE_SITE, FC.SAVE_STOCK)
    ours.flush()
    raw = save(ours, FC.TYPE)
    seen = load(machine(stock), raw)[E.FILTER_TYPE]
    told = raw[FC.STORED_TYPE] == FC.TYPE and seen != FC.CLONE
    print(f"  {'ok  ' if told else 'FAIL'}  the control: without our SAVE stock reads type {seen}, not Lowpass 4", flush=True)
    ok = ok and told
    print("felt load: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
