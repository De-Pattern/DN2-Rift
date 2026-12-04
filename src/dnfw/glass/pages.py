"""RUBBER's (v0.24; GLASS's until v0.23) names on the FLTR page (RIFT v0.18; PING's P2 mechanism from the DN2 mk2 mod).

A GLASS (6) track's FLTR page is Multi-Mode's page (`dnfw.glass.coldfire`): the same records, which the
DSP side reads as GLASS's controls (`dnfw.glass.live`). While the active track's filter is GLASS,
`glass_names` (csrc/waverider/page.c, from the UI loop's poll) points the records whose meaning changes at
GLASS's names, so the page, the LFO and modulation destination lists and the header's parameter line say
what the knob does; the stock pointers go back as soon as it is not.

    page 1   ATK  DEC  .    .     /  FREQ RES  DRIV ENV     (v0.24: RUBBER)
    page 2   .    ABND DBND KEY.T /  BASE WDTH ...
"""

from __future__ import annotations

from ..a2filters import design as _A2

FILTER = 6
# RIFT v0.45: the filter machines are ANALOG 2's (filter types 6..10; w0ts's dn2-wishes, dnfw.ping.pages.A2F_NAMES
# there): Multi-Mode's page with four records renamed. Page 1: ATK DEC FRQ2 RES2 / FREQ RES MODE ENV; page 2:
# MOD2 . . KEY.T / BASE WDTH. RUBBER's names (v0.24..v0.27) were {47: ABND, 48: DBND, 38: DRIV} on filter 6
A2F_NAMES = {38: ("Filter Mode", "MODE"),     # Multi-Mode's Filter Type: filter 1's mode (LP12 LP24 BP HP NTCH)
             47: ("Filter 2 Freq", "FRQ2"),   # ... Sustain Level: filter 2's cutoff
             48: ("Filter 2 Reso", "RES2"),   # ... Release Time: filter 2's resonance
             44: ("Filter 2 Mode", "MOD2")}   # ... Env. Delay: filter 2's mode
SETS = {t: dict(A2F_NAMES) for t in _A2.TYPES}


def ids() -> list[int]:
    return sorted({rid for names in SETS.values() for rid in names})


def c_header() -> str:
    q = chr(34)
    order = ids()
    filters = sorted(SETS)

    def row(t, col):
        return "{" + ", ".join(q + SETS[t][r][col] + q if r in SETS[t] else "0" for r in order) + "}"
    from . import coldfire as _gc
    from . import program as _gp
    return (f"#define GLASS_ON {1 if _gc.ON else 0}\n"     # RIFT v0.29: the names' code only when a filter machine is in the build
            f"#define RUBBER_ON {1 if _gp.RUBBER else 0}\n"   # RIFT v0.45: RUBBER's cells and knob apart
            f"#define GLASS_SETS {len(filters)}\n"
            f"static const signed char glass_filters[GLASS_SETS] = {{{', '.join(map(str, filters))}}};\n"
            f"#define GLASS_NAMED {len(order)}\n"
            f"static const unsigned short glass_named_ids[GLASS_NAMED] = {{{', '.join(map(str, order))}}};\n"
            f"static const char *const glass_named_long[GLASS_SETS][GLASS_NAMED] = "
            f"{{{', '.join(row(t, 0) for t in filters)}}};\n"
            f"static const char *const glass_named_short[GLASS_SETS][GLASS_NAMED] = "
            f"{{{', '.join(row(t, 1) for t in filters)}}};\n")
