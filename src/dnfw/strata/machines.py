"""STRATA on the ColdFire: its machine type, its names, and the records its 24 controls ride.
No numpy: the build imports this.

Page 1, SYN1 MATTER: SCAN SIZE DENS MASS / COHE TURB EROD LEV.
Page 2, SYN2 SPECTRAL: MRPH BLUR TUNE SHFT / FORM WARP BED RING.
Page 3, SYN3 TIME: BRTH DETH SPRD FLOW / SETL SEED DRV VELS. A track is one machine or another, so
they ride FASCIA's records as ORGAN's first 24 do (SPALL's way).
"""

from __future__ import annotations

from ..fascia import machines as FM
from ..organ import machines as OM

TYPE = 29                                  # after CHORUS's 28
KIND = TYPE - 4
LONG, SHORT = "Strata", "STA"
LISTED = True

PAGES = {"SYN1 MATTER": ("SCAN", "SIZE", "DENS", "MASS", "COHE", "TURB", "EROD", "LEV"),
         "SYN2 SPECTRAL": ("MRPH", "BLUR", "TUNE", "SHFT", "FORM", "WARP", "BED", "RING"),
         "SYN3 TIME": ("BRTH", "DETH", "SPRD", "FLOW", "SETL", "SEED", "DRV", "VELS")}
CONTROLS = tuple(c for page in PAGES.values() for c in page)
RIDES = dict(zip(CONTROLS, list(OM.RIDES.values())[:len(CONTROLS)]))
# 2026-12-21 (the owner: TUNE as stock's, FUNC+turn by whole semitones): TUNE on stock's own record (238, slot 25,
# 1/256 semitone a unit), as FASCIA's and CONTOUR's; False: FASCIA's record, bip(knob) x 24 semitones
STOCK_TUNE = FM.STOCK_TUNE
SLOTS = {c: (FM.SLOTS["STUNE"] if STOCK_TUNE and c == "TUNE" else FM.SLOTS[RIDES[c]]) for c in CONTROLS}
CHOICES: dict = {}
# 2026-12-30, STRATA FIELD: the choice, a mark in the track's word of a record STRATA has no use for (237, FASCIA's VARY). Exactly this word is FIELD; any other,
# so every STRATA saved until now, is STRATA (docs/strata-field.md)
FIELD = __import__("os").environ.get("DNFW_FIELD", "1") == "1"      # 2026-12-30, STRATA FIELD in the build at all (DNFW_FIELD=0: STRATA as in 0.62-t20)
FIELD_RECORD, FIELD_SLOT, FIELD_MARK = 237, 64, 0x2B6D
FIELD_ROW, FIELD_LONG, FIELD_SHORT = 23, "Strata Field", "FLD"      # MACHINE SEL's row: a number no sound holds (THOLET's, gone); the track stays type 29
LABELS = {c: c for c in CONTROLS}
# (2026-12-28, Q-R-47: SIZE and SPRD were "Spread" and "Birth Spread" in the DEST list: now the knobs' own names)
LONG_NAMES = {"SCAN": "Material Scan", "SIZE": "Size", "DENS": "Density", "MASS": "Mass", "COHE": "Coherence",
              "TURB": "Turbulence", "EROD": "Erosion", "LEV": "Level", "MRPH": "Morph", "BLUR": "Blur",
              "TUNE": "Tune", "SHFT": "Shift", "FORM": "Formant", "WARP": "Warp", "BED": "Noise Bed",
              "RING": "Ring", "BRTH": "Birth", "DETH": "Death", "SPRD": "Spread", "FLOW": "Flow",
              "SETL": "Settle", "SEED": "Seed", "DRV": "Drive", "VELS": "Velocity"}
BOX: dict = {}
OPT_DEFAULTS: dict = {}
# RIFT v0.55 (the owner, 2026-12-09; QA's P-B1, Q-R-13): DETH 127 at MACHINE SEL, so the first note holds; v0.41..v0.54: 70
KNOB_DEFAULTS = dict(SCAN=0, SIZE=64, DENS=80, MASS=70, COHE=0, TURB=10, EROD=0, LEV=100,
                     MRPH=0, BLUR=0, TUNE=64, SHFT=64, FORM=64, WARP=64, BED=0, RING=0,
                     BRTH=8, DETH=127, SPRD=10, FLOW=0, SETL=64, SEED=0, DRV=0, VELS=64)
NO_LFO = tuple(c for c in CONTROLS if RIDES[c] in FM.NO_LFO and not (STOCK_TUNE and c == "TUNE"))
BIPOLAR = ("TUNE", "SHFT", "FORM", "WARP", "SETL", "VELS")
PAGE_TITLES = tuple(PAGES)
PAGE_SUBTITLES = tuple(f"{LONG} {t.split(' ', 1)[1].capitalize()}" for t in PAGES)
UNUSED_RECORDS = tuple(r for r in (FM.SLOTS[x][0] for x in FM.CONTROLS) if r not in {SLOTS[c][0] for c in CONTROLS}) \
    + tuple(r for r in OM.UNUSED_RECORDS if r not in {SLOTS[c][0] for c in CONTROLS})   # (2026-12-21: TUNE's 238 is ours)
FM_SLOT_FIRST, FM_SLOT_LAST, FM_OWNED = FM.FM_SLOT_FIRST, FM.FM_SLOT_LAST, FM.FM_OWNED

assert set(KNOB_DEFAULTS) | set(OPT_DEFAULTS) == set(CONTROLS)


def is_choice(c: str) -> bool:
    return c in CHOICES


def word_of(c: str, k: int) -> int:
    if STOCK_TUNE and c == "TUNE":              # the old knob's pitch, bip(k) x 24 semitones, to the 1/256 nearest
        b = max((min(max(int(k), 0), 127) - 64) / 63.0, -1.0)
        return FM.TUNE_ZERO + int(round(b * 24 * 256))
    return FM.word_of(RIDES[c], k)


def option(c: str, k: int) -> int:
    n = len(CHOICES[c])
    return min((min(max(k, 0), 127) * n) >> 7, n - 1)


def rep_word(c: str, o: int) -> int:
    ks = [k for k in range(128) if option(c, k) == o]
    return word_of(c, (ks[0] + ks[-1]) // 2)


def default_words() -> dict[str, int]:
    out = {c: word_of(c, KNOB_DEFAULTS[c]) for c in KNOB_DEFAULTS}
    out.update({c: rep_word(c, o) for c, o in OPT_DEFAULTS.items()})
    return out


def c_header() -> str:
    """the tables csrc/ reads, as SPALL's, prefix str_"""
    q = chr(34)
    rows = [SLOTS[c] for c in CONTROLS]
    names: list[str] = []
    at = []
    for c in CONTROLS:
        at.append(len(names) if is_choice(c) else 0)
        if is_choice(c):
            names += list(CHOICES[c])
    if any(len(n) > 5 for n in names) or any(len(x) > 5 for x in LABELS.values()):
        raise ValueError("a STRATA name is too long for its box or its label")
    names = names or ["-"]                 # no option controls: one placeholder (no zero-length array)
    dw = default_words()
    nolfo = [SLOTS[c][0] for c in NO_LFO] or [0]

    def arr(xs):
        return ", ".join(str(x) for x in xs)
    return "\n".join([
        "/* STRATA (dnfw.strata.machines) */",
        f"#define STR_TYPE {TYPE}", f"#define STR_KIND {KIND}", f"#define STR_N {len(CONTROLS)}",
        f"#define STR_PAGES {len(PAGES)}",
        f"static const unsigned short str_rid[STR_N] = {{{arr(r for r, _s, _l, _t in rows)}}};",
        f"static const unsigned char str_slot[STR_N] = {{{arr(s for _r, s, _l, _t in rows)}}};",
        f"static const unsigned char str_lo[STR_N] = {{{arr(lo for _r, _s, lo, _t in rows)}}};",
        f"static const unsigned char str_top[STR_N] = {{{arr(t for _r, _s, _l, t in rows)}}};",
        f"static const unsigned char str_choices[STR_N] = {{{arr(len(CHOICES[c]) if is_choice(c) else 0 for c in CONTROLS)}}};",
        f"static const unsigned char str_choice_at[STR_N] = {{{arr(at)}}};",
        f"static const char str_choice_name[{len(names)}][8] = {{{', '.join(q + n + q for n in names)}}};",
        f"static const char str_choice_box[{len(names)}][5] = {{{', '.join(q + n[:4] + q for n in names)}}};",
        f"static const unsigned char str_bipolar[STR_N] = {{{arr(int(c in BIPOLAR) for c in CONTROLS)}}};",
        f"static const char str_label[STR_N][6] = {{{', '.join(q + LABELS[c] + q for c in CONTROLS)}}};",
        f"static const unsigned short str_default[STR_N] = {{{arr(dw[c] for c in CONTROLS)}}};",
        f"#define STR_NOLFO_N {len(nolfo)}",
        f"static const unsigned short str_nolfo[STR_NOLFO_N] = {{{arr(nolfo)}}};",
        "",
    ])
