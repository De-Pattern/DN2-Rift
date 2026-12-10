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


# Multitone (2026-12-10): ERASE ALL MOD DATA on RIFT, Wishes' (its mtfw.py, unchanged below)
# 2026-11-26, ERASE ALL MOD DATA (csrc/sampler/eraseall.c; the User's decision C13): every firmware's formats and
# sections = every registered +Drive range of every line but stock's, less Multitone's root, stamps and slots (the
# kernel's own MTRO, MTWS, MTSL: the firmwares themselves stay; REMOVE FIRMWARE takes one) and Wishes' move record
# (DN2V: ERASE MOD DATA never erases it either, dmove.h).
ERASE_KEEP = ("MTRO", "MTWS", "MTSL", "DN2V")
_BASES = {"": 0, "CEIL": 1, "END": 2}


def erase_all(reg: R.Registry | None = None) -> list[tuple[int, int, int, int]]:
    """the spans ERASE ALL MOD DATA erases: (lo base, lo offset, hi base, hi offset), hi EXCLUDED; a base is 0 (an
    absolute sector), 1 (the library ceiling) or 2 (the device's end, its last sector + 1 at offset 0)"""
    reg = reg or registry()
    kernel = [r for name in ERASE_KEEP[:3] for r in reg.format(name).drive]
    moves = list(reg.format(ERASE_KEEP[3]).drive)
    if any(r.lo.base or r.hi.base for r in kernel + moves):
        raise ValueError("a kept range relative to the ceiling or the end: ERASE ALL MOD DATA cannot subtract it")
    # the kernel's whole part (root, stamps, slots and the room between them), then the move record
    cut = [(min(r.lo.offset for r in kernel), max(r.hi.offset for r in kernel) + 1)]
    cut += [(r.lo.offset, r.hi.offset + 1) for r in moves]
    absolute: list[list[int]] = []
    other: list[tuple[int, int, int, int]] = []
    for f in reg.firmwares:
        if f.number == 0:
            continue
        for r in f.drive:
            if r.lo.base or r.hi.base:
                # relative to the ceiling or the end: every kept range must lie below it (they are all low today)
                if r.lo.base == "" and any(b > r.lo.offset for _, b in cut):
                    raise ValueError(f"line {f.id}: a relative range that a kept range reaches into")
                # END + n is the sector (sectors - 1 + n); CEIL + n is (ceiling + n): kept as an excluded end
                lo = (_BASES[r.lo.base], r.lo.offset - (1 if r.lo.base == "END" else 0))
                hi = (_BASES[r.hi.base], r.hi.offset + (0 if r.hi.base == "END" else 1))
                other.append((*lo, *hi))
                continue
            spans = [[r.lo.offset, r.hi.offset + 1]]
            for a, b in cut:
                nxt = []
                for s, e in spans:
                    if b <= s or e <= a:
                        nxt.append([s, e])
                        continue
                    if s < a:
                        nxt.append([s, a])
                    if b < e:
                        nxt.append([b, e])
                spans = nxt
            absolute += spans
    merged: list[list[int]] = []
    for s, e in sorted(absolute):
        if merged and merged[-1][1] == s:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    return [(0, s, 0, e) for s, e in merged] + other


def erase_all_initializer(reg: R.Registry | None = None) -> str:
    """erase_all's spans as a C initializer of u32 words, 4 a span (negative offsets as two's complement)"""
    return "{" + ",".join(str(v & 0xFFFFFFFF) for span in erase_all(reg) for v in span) + "}"
