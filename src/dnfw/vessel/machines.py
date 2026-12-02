"""VESSEL on the ColdFire: its machine type, its names, and the records its 20 controls ride (RIFT v0.43, in
STRATA's place; owner 2026-12-02). No numpy: the build imports this.

Page 1, SYN1 RESONATOR (RESONATOR's core, unchanged): TUNE STRC BRIT DAMP / POS EXCT HIT LEV.
Page 2, SYN2 STRIKE: HAMR FELT ATCK STIF / UNIS SNAP DROP DTIM.
Page 3, SYN3 COLOUR: PD SHPE PDDC SATR (four free). A track is one machine or another, so they ride FASCIA's
records as ORGAN's first 20 do (STRATA's and SPALL's way).
"""

from __future__ import annotations

from ..fascia import machines as FM
from ..organ import machines as OM

TYPE = 30                                  # STRATA's 29 retired: a saved STRATA track opens as FM Tone
KIND = TYPE - 4
LONG, SHORT = "Vessel", "VSL"
LISTED = True

PAGES = {"SYN1 RESONATOR": ("TUNE", "STRC", "BRIT", "DAMP", "POS", "EXCT", "HIT", "LEV"),
         "SYN2 STRIKE": ("HAMR", "FELT", "ATCK", "STIF", "UNIS", "SNAP", "DROP", "DTIM"),
         "SYN3 COLOUR": ("PD", "SHPE", "PDDC", "SATR")}
CONTROLS = tuple(c for page in PAGES.values() for c in page)
RIDES = dict(zip(CONTROLS, list(OM.RIDES.values())[:len(CONTROLS)]))
SLOTS = {c: FM.SLOTS[RIDES[c]] for c in CONTROLS}
CHOICES: dict = {}
LABELS = {c: c for c in CONTROLS}
LONG_NAMES = {"TUNE": "Tune", "STRC": "Structure", "BRIT": "Brightness", "DAMP": "Damping", "POS": "Position",
              "EXCT": "Exciter", "HIT": "Hit", "LEV": "Level", "HAMR": "Hammer", "FELT": "Felt",
              "ATCK": "Piano Attack", "STIF": "Stiffness", "UNIS": "Unison", "SNAP": "Snap", "DROP": "Pitch Drop",
              "DTIM": "Drop Time", "PD": "Phase Distortion", "SHPE": "PD Shape", "PDDC": "PD Decay",
              "SATR": "Saturation"}
BOX: dict = {}
OPT_DEFAULTS: dict = {}
KNOB_DEFAULTS = dict(TUNE=64, STRC=0, BRIT=127, DAMP=110, POS=64, EXCT=64, HIT=100, LEV=100,
                     HAMR=0, FELT=0, ATCK=0, STIF=0, UNIS=0, SNAP=0, DROP=0, DTIM=40,
                     PD=0, SHPE=0, PDDC=40, SATR=0)
NO_LFO = tuple(c for c in CONTROLS if RIDES[c] in FM.NO_LFO)
BIPOLAR = ("TUNE",)
PAGE_TITLES = tuple(PAGES)
PAGE_SUBTITLES = tuple(f"{LONG} {t.split(' ', 1)[1].capitalize()}" for t in PAGES)
UNUSED_RECORDS = tuple(r for r in (FM.SLOTS[x][0] for x in FM.CONTROLS) if r not in {SLOTS[c][0] for c in CONTROLS}) \
    + tuple(OM.UNUSED_RECORDS)
FM_SLOT_FIRST, FM_SLOT_LAST, FM_OWNED = FM.FM_SLOT_FIRST, FM.FM_SLOT_LAST, FM.FM_OWNED

assert set(KNOB_DEFAULTS) | set(OPT_DEFAULTS) == set(CONTROLS)


def is_choice(c: str) -> bool:
    return c in CHOICES


def word_of(c: str, k: int) -> int:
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
    """the tables csrc/ reads, as STRATA's were, prefix vsl_"""
    q = chr(34)
    rows = [SLOTS[c] for c in CONTROLS]
    names: list[str] = []
    at = []
    for c in CONTROLS:
        at.append(len(names) if is_choice(c) else 0)
        if is_choice(c):
            names += list(CHOICES[c])
    if any(len(n) > 5 for n in names) or any(len(x) > 5 for x in LABELS.values()):
        raise ValueError("a VESSEL name is too long for its box or its label")
    names = names or ["-"]                 # no option controls: one placeholder (no zero-length array)
    dw = default_words()
    nolfo = [SLOTS[c][0] for c in NO_LFO] or [0]

    def arr(xs):
        return ", ".join(str(x) for x in xs)
    return "\n".join([
        "/* VESSEL (dnfw.vessel.machines) */",
        f"#define VSL_TYPE {TYPE}", f"#define VSL_KIND {KIND}", f"#define VSL_N {len(CONTROLS)}",
        f"#define VSL_PAGES {len(PAGES)}",
        f"static const unsigned short vsl_rid[VSL_N] = {{{arr(r for r, _s, _l, _t in rows)}}};",
        f"static const unsigned char vsl_slot[VSL_N] = {{{arr(s for _r, s, _l, _t in rows)}}};",
        f"static const unsigned char vsl_lo[VSL_N] = {{{arr(lo for _r, _s, lo, _t in rows)}}};",
        f"static const unsigned char vsl_top[VSL_N] = {{{arr(t for _r, _s, _l, t in rows)}}};",
        f"static const unsigned char vsl_choices[VSL_N] = {{{arr(len(CHOICES[c]) if is_choice(c) else 0 for c in CONTROLS)}}};",
        f"static const unsigned char vsl_choice_at[VSL_N] = {{{arr(at)}}};",
        f"static const char vsl_choice_name[{len(names)}][8] = {{{', '.join(q + n + q for n in names)}}};",
        f"static const char vsl_choice_box[{len(names)}][5] = {{{', '.join(q + n[:4] + q for n in names)}}};",
        f"static const unsigned char vsl_bipolar[VSL_N] = {{{arr(int(c in BIPOLAR) for c in CONTROLS)}}};",
        f"static const char vsl_label[VSL_N][6] = {{{', '.join(q + LABELS[c] + q for c in CONTROLS)}}};",
        f"static const unsigned short vsl_default[VSL_N] = {{{arr(dw[c] for c in CONTROLS)}}};",
        f"#define VSL_NOLFO_N {len(nolfo)}",
        f"static const unsigned short vsl_nolfo[VSL_NOLFO_N] = {{{arr(nolfo)}}};",
        "",
    ])
