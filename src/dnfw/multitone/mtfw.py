"""RIFT's MTFW descriptor (the Multitone repository's spec/identity.md 3.4): what a RIFT build says it is.

Made at build time from RIFT's registry line (registry/firmwares.txt, line 4: w0ts . RIFT), the build's VERSION and
the machine types the build runs; passed to the C as MT_FW_DESC (dnfw.waverider.cpage, csrc/sampler/mtdesc.c), where
the conformance kit finds it (conformance/check.py BUILD --registry).
"""
from __future__ import annotations

import pathlib

from . import identity as I
from . import registry as R

RIFT = 4
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STOCK_TYPES = frozenset(range(5))               # FM TONE, WAVETONE, FM DRUM, SWARMER, MIDI
OLDEST = "0.1"                                  # the first RIFT whose projects this one opens


def registry() -> R.Registry:
    return R.load(HERE / "registry")


def version(text: str | None = None) -> str:
    """the build's version, VERSION's numbers (a suffix after '-' is not part of the identity)"""
    raw = (text if text is not None else (ROOT / "VERSION").read_text(encoding="ascii")).strip()
    return raw.split("-", 1)[0]


def types_run() -> frozenset[int]:
    """stock's types and every type 5..TYPES_LAST this build has an engine for (a gone type loads as FM Tone)"""
    from ..waverider import coldfire
    return STOCK_TYPES | frozenset(t for t in coldfire.NEW_TYPES if t not in coldfire.GONE_TYPES)


def declared(reg: R.Registry, number: int = RIFT) -> tuple[I.DeclaredRange, ...]:
    """every +Drive range RIFT writes: its own formats' and the formats its line implements"""
    line = reg.firmware(number)
    names = [m.id for m in reg.formats if m.owner == number] + list(line.formats)
    out = []
    for name in names:
        for r in reg.format(name).drive:
            out.append(I.DeclaredRange(r.lo.offset, r.hi.offset, r.lo.base, r.hi.base, name))
    return tuple(out)


def descriptor(text: str | None = None, run: frozenset[int] | None = None, date: str = "") -> I.Descriptor:
    reg = registry()
    line = reg.firmware(RIFT)
    v = I.pack_version(version(text))
    own = line.types[0]
    opens = (I.Opens("Elektron", "DN2", I.pack_version("1.0"), I.pack_version("1.12")),
             I.Opens(line.brand, line.name, I.pack_version(OLDEST), v))
    return I.Descriptor(I.Identity(RIFT, v, line.brand, line.name), own,
                        run if run is not None else types_run(), opens, declared(reg), date)


def c_initializer(d: I.Descriptor) -> str:
    """the descriptor's bytes as a C array initializer, for -DMT_FW_DESC=..."""
    return "{" + ",".join(str(b) for b in d.pack()) + "}"
