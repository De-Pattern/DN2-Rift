"""STRATA FIELD's row in MACHINE SEL (rec.c str_field_*, dnfw.strata.machines FIELD_*), by key, and its mark through stock's SAVE and LOAD.

    (emu_felt_page.py's environment) ../digikit/.venv/bin/python -u scripts/emu_field_row.py --snapshot BOOTED.snap --stock STOCK_SECTION_3 [--png-dir DIR]

The track is STRATA (type 29) on both rows; the mark in slot 64 is the choice. From one to the other the sound's every other word stays; a YES on the row a
track is on closes the menu and changes nothing, reopened too; from another machine the sound is STRATA's defaults with the mark; to another machine the
mark goes."""
import argparse
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]

from emu_machine_sweep import ACTIVE, KIT, Run               # noqa: E402
from emulib.panel import DOWN, NO, UP, YES                    # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--png-dir", default=None)
    p.add_argument("--part", default=None, metavar="I/N", help="only every machine whose place in the list is I modulo N, after FIELD (the parts run at once)")
    p.add_argument("--keepers", action="store_true", help="only the machines whose commit leaves the mark's word as it is (they kept it once, 2026-12-30)")
    p.add_argument("--copy", action="store_true", help="only the copies: [TRK] + [RECORD], another track, [TRK] + [STOP]; [TRK] + [PLAY] clears")
    p.add_argument("--pattern", action="store_true", help="only pattern changes, stopped: [PTN] + [TRIG 2] (another kit) and back to [TRIG 1]")
    a = p.parse_args()
    from dnfw.strata import machines as SM                        # noqa: PLC0415
    from dnfw.waverider import coldfire as CF                    # noqa: PLC0415
    order, S = CF.LIST_NEW, SM.TYPE
    at, bad = order.index(S), []
    assert order[at + 1] == SM.FIELD_ROW
    part = None
    if a.part:
        i, n_ = map(int, a.part.split("/"))
        part = lambda k, want: k % n_ == i                                        # noqa: E731
    if a.keepers:
        from dnfw.sampler import machines as SMg                                 # noqa: PLC0415
        keep = {26, 28, 4, SMg.TYPE_OF["REPITCH"]}                               # SPALL, CHORUS, MIDI, REPITCH
        assert keep <= set(order)
        part = lambda k, want: want in keep                                       # noqa: E731
    r = Run(a.snapshot, pathlib.Path(a.stock).read_bytes(), a.png_dir)
    r.step = "settle"
    r.panel.settle(20_000_000)
    track = r.m.read(ACTIVE, 1)[0]
    sound = lambda: r.m.long(KIT) + 52 + 1163 * track                    # noqa: E731
    slots = lambda: list(struct.unpack(">100H", r.m.read(sound() + 0x14, 200)))      # noqa: E731
    KNOB = next(s[1] for c, s in SM.SLOTS.items() if s[0] != SM.FIELD_RECORD)

    def told(ok, what):
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        if not ok:
            bad.append(what)

    def yes(name):
        r.step = name
        r.panel.tap(YES)
        r.panel.settle(10_000_000)
        r.panel.screen(name)
        w = slots()
        return r.types()[track], w[64] == SM.FIELD_MARK, w

    def every(part):
        """from FIELD to other machines, then to STRATA and to FIELD again: the mark is never left"""
        cur, left, n = at + 1, [], 0
        for k, want in enumerate(order):
            if k in (at, at + 1) or not part(k, want):
                continue
            n += 1
            for go in (k, at, at + 1):
                for _ in range(abs(go - cur)):
                    r.panel.tap(DOWN if go > cur else UP)
                cur = go
                t, m, _w = yes(f"every_{want}_{go}")
                if (t, m) != ((want, False) if go == k else (S, go == at + 1)):
                    left.append((want, go, t, m))
        told(n and not left, f"FIELD to {n} other machines, each time to STRATA and to FIELD again: the type and the mark right {left or ''}")

    def done():
        told(not r.low and not r.faults, f"no read below 0x40000000 by our code ({len(r.low)}), no EXCEPTION ({len(r.faults)})")
        print("field row: " + ("PASS" if not bad else "FAIL"))
        return 1 if bad else 0
    r.machine_sel()
    for _ in range(len(order) + 4):
        r.panel.tap(UP)
    if r.types()[track] == S:                      # (the gate's snapshot: YES on the row a track is on would close the menu)
        assert order[0] != S
        t, _m, _w = yes("another_first")
        told(t == order[0], f"the track was STRATA: type {t} first")
    for _ in range(at):
        r.panel.tap(DOWN)
    t, m, fresh = yes("strata")
    if a.copy:
        key = lambda c: ((c - 1) // 8, (c - 1) % 8)                              # noqa: E731
        TRK, REC, PLAY, STOP, TRIG1 = map(key, (16, 19, 20, 21, 25))

        def trk(k, name):
            r.step = name
            r.panel.hold(TRK, 3_000_000)
            r.panel.tap(k)
            r.panel.let_go(TRK)
            r.panel.settle(10_000_000)
            r.panel.screen(name)
        words = lambda t: list(struct.unpack(">100H", r.m.read(r.m.long(KIT) + 52 + 1163 * t + 0x14, 200)))      # noqa: E731
        r.m.write(sound() + 0x14 + 2 * KNOB, struct.pack(">H", 0x3300))
        r.panel.tap(DOWN)
        yes("field")
        r.panel.tap(NO)
        to, src = (track + 5) % 16, words(track)
        old = (r.types()[to], words(to)[64])
        trk(REC, "copied")
        trk(key(25 + to), "other_track")
        told(r.m.read(ACTIVE, 1)[0] == to, f"track {to + 1} chosen, before: type {old[0]}, slot 64 {old[1]:#x}")
        trk(STOP, "pasted")
        told((r.types()[to], words(to)[64]) == (S, SM.FIELD_MARK) and words(to)[KNOB] == 0x3300,
             f"a FIELD track pasted there: type {r.types()[to]}, slot 64 {words(to)[64]:#x}, the turned knob {words(to)[KNOB]:#x}")
        told(words(track) == src, "the track it came from is as it was")
        trk(PLAY, "cleared")
        told(r.types()[to] == S and words(to)[KNOB] != 0x3300 and words(to)[64] != SM.FIELD_MARK, f"[TRK] + [PLAY] there: type {r.types()[to]}, slot 64 {words(to)[64]:#x}, the knob {words(to)[KNOB]:#x}")
        return done()
    if a.pattern:
        PTN = (2, 6)

        def ptn(n, name):
            r.step = name
            r.panel.hold(PTN, 3_000_000)
            r.panel.tap(((24 + n - 1) // 8, (24 + n - 1) % 8))
            r.panel.let_go(PTN, 3_000_000)
            r.panel.settle(40_000_000)
            r.panel.screen(name)
            return r.types()[track], slots()
        r.m.write(sound() + 0x14 + 2 * KNOB, struct.pack(">H", 0x3300))
        r.panel.tap(DOWN)
        yes("field")
        r.panel.tap(NO)
        t1, a1 = r.types()[track], slots()
        r.m.write(sound() + 0x14 + 2 * KNOB, struct.pack(">H", 0x3300))
        t2, a2 = ptn(2, "a02")
        told((t2, a2) != (t1, a1) and a2[64] != SM.FIELD_MARK, f"A02 has its own kit: type {t2}, slot 64 {a2[64]:#x}, the knob {a2[KNOB]:#x}")
        t3, a3 = ptn(1, "a01")
        told((t3, a3[64], a3[KNOB]) == (S, SM.FIELD_MARK, 0x3300), f"A01 again: type {t3}, slot 64 {a3[64]:#x}, the knob {a3[KNOB]:#x}")
        told(a3 == a1, f"... every word of the sound as it was {[(k, hex(x), hex(y)) for k, (x, y) in enumerate(zip(a1, a3)) if x != y]}")
        return done()
    if part:
        r.panel.tap(DOWN)
        yes("field")
        every(part)
        return done()
    told((t, m) == (S, False), f"STRATA picked: type {t}, mark {m}")
    r.m.write(sound() + 0x14 + 2 * KNOB, struct.pack(">H", 0x3300))
    r.panel.tap(DOWN)
    t, m, w = yes("field")
    told((t, m) == (S, True), f"FIELD picked from STRATA: type {t}, mark {m}, slot 64 {w[64]:#x}")
    moved = [k for k in range(100) if w[k] != fresh[k] and k not in (64, KNOB)]
    told(w[KNOB] == 0x3300 and not moved, f"... the sound stays: the turned knob {w[KNOB]:#x}, other words changed {moved}")
    shown = r.frame()
    t, m, w2 = yes("field_again")
    told((t, m) == (S, True) and w2 == w and r.frame() != shown, "YES on it again closes MACHINE SEL and changes nothing")
    r.panel.tap(NO)
    r.machine_sel()
    shown = r.frame()
    r.panel.screen("reopened")
    t, m, w2 = yes("reopened_yes")
    told((t, m) == (S, True) and w2 == w and r.frame() != shown, "reopened, the cursor is on it: YES closes and changes nothing")
    r.panel.tap(NO)
    r.machine_sel()
    r.panel.tap(UP)
    t, m, w = yes("back")
    told((t, m) == (S, False) and w[KNOB] == 0x3300 and w[64] == fresh[64], f"STRATA picked again: type {t}, mark {m}, the turned knob {w[KNOB]:#x}")
    r.panel.tap(DOWN)
    yes("field_2")
    r.panel.tap(DOWN)
    t, m, w = yes("next")
    told(t == order[at + 2] and not m, f"another machine: type {t}, mark {m}, slot 64 {w[64]:#x}")
    r.panel.tap(UP)
    r.panel.tap(UP)
    _t, _m, plain = yes("strata_from_other")
    r.panel.tap(DOWN)
    r.panel.tap(DOWN)
    yes("next_2")
    r.panel.tap(UP)
    t, m, w = yes("field_from_other")
    moved = [k for k in range(100) if w[k] != plain[k] and k != 64]
    told((t, m) == (S, True) and not moved, f"FIELD from another machine: type {t}, mark {m}; words other than STRATA's from the same machine: {moved}")
    return done()


if __name__ == "__main__":
    raise SystemExit(main())
