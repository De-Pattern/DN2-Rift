"""The firmware's own frames for the SHARC runner's step `frame` (DN2 mk2's step cfframe, 2026-12-23; RIFT 0.62-t15).

The runner makes the frames of every other step itself (dnfw.waverider.frame), so a disagreement between that model and
what the ColdFire really sends would pass them all. Here the booted firmware builds them: track 1 set to each of RIFT's
machines with the words MACHINE SEL writes (poked into the live kit, copied by the OS's kit sync), [TRIG 1] pressed, and the
frame its audio handler builds read as it is sent: one struck (sN), one held after it (hN).

`steps()` is the menu harness's step list, `sequence()` the order the runner is given them in, `wrong()` what a frame has
that the kit does not."""
from __future__ import annotations

import importlib
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from dnfw.fascia import machines as FM           # noqa: E402
from dnfw.waverider import frame as FR           # noqa: E402

KIT = 0x4210C08C                                # the snapshot's live kit ([0x800052a0])
MACHINES = ("fascia" if FM.FASCIA_V1 else "fascia2", "organ", "silt", "junction", "contour", "spall", "strata")
LFO = (35, 43, 44)                             # the snapshot's sound has LFOs on these: they move, as on a unit
KEY = 25                                        # [TRIG 1]


def words(name: str) -> tuple[int, dict[int, int]]:
    """(machine type, {frame slot: default word}) of one machine"""
    m = importlib.import_module(f"dnfw.{name}.machines")
    slots = getattr(m, "OWN_SLOTS", None) or m.SLOTS
    return getattr(m, "TYPE", FM.TYPE), {slots[c][1]: w for c, w in m.default_words().items()}


def steps() -> list[str]:
    snd, out = KIT + 52, ["wait:3"]
    for i, name in enumerate(MACHINES):
        t, w = words(name)
        out += [f"poke:{snd + 0xDE:#x}:{t:02x}"] + [f"poke:{snd + 20 + 2 * s:#x}:{v:04x}" for s, v in sorted(w.items())]
        out += ["sync", "wait:4", f"press:{KEY}", "wait:4", f"frame:s{i}", "wait:2", f"frame:h{i}", f"release:{KEY}", "wait:4"]
    return out


def sequence(held: int = 5) -> list[str]:
    """(SILT's first note after power-on waits 24 blocks for its lines' clear, then swells: held longer)"""
    return [n for i, m in enumerate(MACHINES) for n in (f"s{i}", *([f"h{i}"] * (32 if m == "silt" else held)))]


def wrong(where) -> list[str]:
    """what the frames in WHERE (sN/hN.frame_be.bin) have that the kit does not"""
    out, at = [], lambda b, o: struct.unpack_from(">H", b, o)[0]        # noqa: E731
    for i, name in enumerate(MACHINES):
        t, w = words(name)
        for n in (f"s{i}", f"h{i}"):
            b = (pathlib.Path(where) / f"{n}.frame_be.bin").read_bytes()
            trig = at(b, FR.TRIG_NOTE)
            if (n[0] == "s") != (trig.bit_count() == 1) or n[0] == "h" and trig:
                out.append(f"{n} ({name}): trig word {trig:#06x}")
            types = [at(b, FR.MACHINE + 2 * v) for v in range(16)]
            mine = [v for v in range(16) if types[v] == t]
            if not mine or n[0] == "s" and not any(trig >> v & 1 for v in mine):
                out.append(f"{n} ({name}): no struck voice of type {t}: {types}")
            for v in mine:
                for s, want in sorted(w.items()):
                    got = at(b, FR.slot_offset(v, s))
                    if s not in LFO and abs(got - want) > (4 if s == 25 else 1):     # (the smoother's last place; TUNE's, 25, settles longer)
                        out.append(f"{n} ({name}): voice {v + 1} slot {s} is {got:#06x}, the kit says {want:#06x}")
    return out


if __name__ == "__main__":
    print("\n".join(wrong(sys.argv[1])) if len(sys.argv) > 1 else ",".join(steps()))
