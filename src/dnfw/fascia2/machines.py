"""FASCIA 2 on the ColdFire: its pages, its option orders and the stock records its thirty controls ride (DESIGN.md 6, 7).
No numpy: the build will import this. Not wired into the build yet (2026-12-21).

A project saved with FASCIA 1 is read as it stands: nothing converts it. So the records and the option orders are chosen for
what an old track's words then mean. A control both have keeps its record. EXCT rides TYPA with the options in the order
that puts each of FASCIA 1's types on its likeness. The new controls ride records FASCIA 1's defaults leave at a harmless
value: LEV on SHIFT (64 unless it was turned), SPED on BODB (96), REL on SIDE (40); the rest rest at 0 there.
"""
from __future__ import annotations

from ..fascia import machines as FM

TYPE = 18                                  # FASCIA's own
LONG, SHORT = FM.LONG, FM.SHORT
PAGES = {
    "SYN1 EXCITE": ("EXCT", "HARD", "VEL", "PRES", "SPED", "AIR", "DUST", "CLIK"),
    "SYN2 BODY": ("BODY", "TUNE", "GEOM", "MATL", "MORPH", "POS", "DAMP", "DEC"),
    "SYN3 COUPLE": ("COUP", "FDBK", "BUZZ", "BEND", "TREM", "WATR", "SPRD", "VARY"),
    "SYN4 COLOUR": ("FOLD", "LPG", "CHAR", "ATK", "REL", "LEV"),
}
CONTROLS = tuple(c for page in PAGES.values() for c in page)
# the options as the knob passes them (the DSP turns each into model.py's index, EXCT_INDEX and BODY_INDEX)
CHOICES = {"EXCT": ("MALLET", "BLOW", "BOW", "DUST", "HAMMER", "PLUCK"),
           "BODY": ("MODAL", "TINE", "BAR", "COUPLED", "TUBE", "STRING"),
           "MATL": ("MEMB", "PLATE", "BELL", "CHIME", "GLASS")}
NEW = {"EXCT": "TYPA", "BODY": "BODA", "VEL": "MIX", "PRES": "TYPB", "SPED": "BODB", "AIR": "TZFM", "TREM": "RING",
       "SPRD": "FORM", "REL": "SIDE", "LEV": "SHIFT"}            # a new control -> the FASCIA 1 control whose record it takes
RIDES = {c: NEW.get(c, c) for c in CONTROLS}
SLOTS = {c: FM.SLOTS["STUNE" if c == "TUNE" else RIDES[c]] for c in CONTROLS}
FREE = tuple(c for c in FM.CONTROLS if c not in RIDES.values())      # FASCIA 1's records nothing rides: CTYP, XMOD


def option(c: str, k: int) -> int:
    n = len(CHOICES[c])
    return min((min(max(k, 0), 127) * n) >> 7, n - 1)


def knob_of(c: str, name: str) -> int:
    """the middle of an option's span"""
    ks = [k for k in range(128) if CHOICES[c][option(c, k)] == name]
    return (ks[0] + ks[-1]) // 2
