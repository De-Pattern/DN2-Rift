"""FASCIA 2 on the ColdFire: its pages, its option orders and the stock records its thirty controls ride (DESIGN.md 6, 7).
No numpy: the build imports this (fascia.current), with fascia.machines.FASCIA_V1 False. The names are fascia.machines'.

A project saved with FASCIA 1 is read as it stands: nothing converts it. So the records and the option orders are chosen for
what an old track's words then mean. A control both have keeps its record. EXCT rides TYPA with the options in the order
that puts each of FASCIA 1's types on its likeness. The new controls ride records FASCIA 1's defaults leave at a harmless
value: LEV on SHIFT (64 unless it was turned), SPED on BODB (96), REL on SIDE (40); the rest rest at 0 there.
"""
from __future__ import annotations

import sys

from ..fascia import machines as FM

TYPE, KIND, LISTED = FM.TYPE, FM.KIND, FM.LISTED        # FASCIA's own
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
OWN_SLOTS = SLOTS
FM_SLOT_FIRST, FM_SLOT_LAST, FM_OWNED = FM.FM_SLOT_FIRST, FM.FM_SLOT_LAST, FM.FM_OWNED
FREE = tuple(c for c in FM.CONTROLS if c not in RIDES.values())      # FASCIA 1's records nothing rides: CTYP, XMOD


def option(c: str, k: int) -> int:
    n = len(CHOICES[c])
    return min((min(max(k, 0), 127) * n) >> 7, n - 1)


def knob_of(c: str, name: str) -> int:
    """the middle of an option's span"""
    ks = [k for k in range(128) if CHOICES[c][option(c, k)] == name]
    return (ks[0] + ks[-1]) // 2


is_choice = CHOICES.__contains__
# as the DSP and the page read them: 0..127, a choice's the middle of its span (fascia2.model.DEFAULTS, held equal by the test)
DEFAULTS = {"EXCT": knob_of("EXCT", "MALLET"), "HARD": 70, "VEL": 64, "PRES": 64, "SPED": 64, "AIR": 20, "DUST": 0, "CLIK": 0,
            "BODY": knob_of("BODY", "BAR"), "TUNE": 64, "GEOM": 40, "MATL": knob_of("MATL", "MEMB"), "MORPH": 0, "POS": 30,
            "DAMP": 60, "DEC": 69, "COUP": 0, "FDBK": 0, "BUZZ": 0, "BEND": 0, "TREM": 0, "WATR": 0, "SPRD": 64, "VARY": 0,
            "FOLD": 0, "LPG": 0, "CHAR": 20, "ATK": 0, "REL": 40, "LEV": 100}
PAGE_TITLES = tuple(PAGES)
PAGE_SUBTITLES = tuple(f"{LONG} {t.split(' ', 1)[1].capitalize()}" for t in PAGES)
BIPOLAR = ("TUNE",)
BOX = {"MALLET": "MALT", "HAMMER": "HAMR", "PLUCK": "PLCK", "MODAL": "MODL", "COUPLED": "COUP", "STRING": "STRG",
       "PLATE": "PLAT", "CHIME": "CHIM", "GLASS": "GLAS"}
LONG_NAMES = {"EXCT": "Exciter", "HARD": "Hardness", "VEL": "Velocity to Hard", "PRES": "Pressure", "SPED": "Bow Speed",
              "AIR": "Air", "DUST": "Dust", "CLIK": "Click", "BODY": "Body", "TUNE": "Tune", "GEOM": "Geometry",
              "MATL": "Material", "MORPH": "Morph", "POS": "Position", "DAMP": "Damping", "DEC": "Decay",
              "COUP": "Coupling", "FDBK": "Feedback", "BUZZ": "Buzz", "BEND": "Bend", "TREM": "Tremolo", "WATR": "Water",
              "SPRD": "Spread", "VARY": "Variation", "FOLD": "Fold", "LPG": "Low Pass Gate", "CHAR": "Character",
              "ATK": "Attack", "REL": "Release", "LEV": "Level"}
NO_LFO = tuple(c for c in CONTROLS if RIDES[c] in FM.NO_LFO)
CC = {c: FM.CC[RIDES[c]] for c in CONTROLS if RIDES[c] in FM.CC}
UNUSED_RECORDS = tuple(sorted(({v[0] for v in FM.OWN_SLOTS.values()} | set(FM.UNUSED_RECORDS)) - {v[0] for v in SLOTS.values()}))


def knob(c: str, word: int) -> int:
    return FM.knob("STUNE" if c == "TUNE" else RIDES[c], word)


def word_of(c: str, k: int) -> int:
    if c == "TUNE":
        return FM.TUNE_ZERO + 96 * (min(max(int(k), 0), 127) - 64)
    return FM.word_of(RIDES[c], k)


def rep_word(c: str, o: int) -> int:
    ks = [k for k in range(128) if option(c, k) == o]
    return word_of(c, (ks[0] + ks[-1]) // 2)


def default_words() -> dict[str, int]:
    return {c: word_of(c, DEFAULTS[c]) for c in CONTROLS}


# the controls an exciter, or a body, never hears (measured on live.Voice with every other control on: test_fascia2_machines
# plays them): shown "--" (the owner's decision 2, as SILT's and JUNCTION's)
DEAD_EXCT = {"MALLET": ("PRES", "SPED", "AIR"), "HAMMER": ("PRES", "SPED", "AIR"), "PLUCK": ("VEL", "PRES", "SPED", "AIR"),
             "BOW": ("HARD", "VEL", "AIR"), "BLOW": ("HARD", "VEL", "SPED"), "DUST": ("HARD", "VEL", "PRES", "SPED", "AIR")}
DEAD_BODY = {"BAR": ("MATL", "MORPH", "COUP", "SPRD"),
             "TINE": ("MATL", "MORPH", "DAMP", "COUP", "TREM", "SPRD", "VARY"),
             "STRING": ("MATL", "MORPH", "BEND", "TREM", "WATR", "VARY"),
             "TUBE": ("MATL", "MORPH", "COUP", "BEND", "TREM", "WATR", "SPRD", "VARY"),
             "MODAL": ("GEOM", "COUP", "TREM", "SPRD"), "COUPLED": ("GEOM", "TREM")}
DEAD_PAIR = {("BOW", "TUBE"): ("POS",), ("BLOW", "TUBE"): ("POS",), ("DUST", "TUBE"): ("POS",), ("DUST", "STRING"): ("POS",)}


def dead(exct: str, body: str) -> set:
    return {*DEAD_EXCT[exct], *DEAD_BODY[body], *DEAD_PAIR.get((exct, body), ())}


def inert_masks() -> list[int]:
    """bit j: control j does nothing; [EXCT's option x 6 + BODY's]"""
    return [sum(1 << CONTROLS.index(c) for c in dead(e, b)) for e in CHOICES["EXCT"] for b in CHOICES["BODY"]]


def c_header() -> str:
    return FM.c_header(sys.modules[__name__]) + "\n".join([
        f"#define FSC_J_EXCT {CONTROLS.index('EXCT')}", f"#define FSC_J_BODY {CONTROLS.index('BODY')}",
        f"#define FSC_EXCTS {len(CHOICES['EXCT'])}", f"#define FSC_BODIES {len(CHOICES['BODY'])}",
        f"static const unsigned int fsc_inert[FSC_EXCTS * FSC_BODIES] = {{{', '.join(hex(m) + 'u' for m in inert_masks())}}};", ""])
