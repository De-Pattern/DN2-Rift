"""FASCIA on the ColdFire (v0.45, type 18; dnfw.fascia.machines, docs/fascia.md): the panel
mirrors the model, each control sits on a stock record of the right shape, the choices' spans
and detent values are the model's, and every table that is indexed by machine type knows 18.
The ship gate's "fascia", "functurn" and "slides" steps are the behavioural evidence."""

import pathlib
import re
import struct

import pytest

from dnfw.fascia import machines as F

ROOT = pathlib.Path(__file__).resolve().parent.parent
STOCK_111 = ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip"
BASE, RECORDS, RECORD = 0x40000400, 0x401F7F94, 60


@pytest.fixture(scope="module")
def stock():
    if not STOCK_111.exists():
        pytest.skip("Digitone II 1.11 is not in 00_Resources")
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    return load(read_image(STOCK_111)).container.find(3).unpack()


def record(stock, rid):
    """(page, slot, min, max, default, cc, modulation mask) of stock record RID"""
    at = RECORDS - BASE + RECORD * rid
    w = struct.unpack(">15I", stock[at:at + RECORD])
    cc = w[6] >> 16
    return w[0], w[1], w[2], w[3], w[4], None if cc == 0xFFFF else cc, w[9]


def test_the_panel_is_the_models():
    from dnfw.fascia import model as M
    assert F.PAGES == M.PAGES and F.CHOICES == M.CHOICES and F.DEFAULTS == M.DEFAULTS
    assert len(F.CONTROLS) == 32 and set(F.CONTROLS) == set(M.DEFAULTS) == set(F.OWN_SLOTS)
    assert set(F.LONG_NAMES) == set(F.CONTROLS)


def test_each_control_on_its_own_stock_record(stock):
    rids = [F.OWN_SLOTS[c][0] for c in F.CONTROLS]
    slots = [F.OWN_SLOTS[c][1] for c in F.CONTROLS]
    assert len(set(rids)) == 32 and len(set(slots)) == 32
    for c in F.CONTROLS:
        rid, slot, lo, top = F.OWN_SLOTS[c]
        page, rslot, rmin, rmax, _df, cc, mask = record(stock, rid)
        assert rslot == slot, c                            # the record's own slot
        if F.STOCK_TUNE and c == "TUNE":                    # stock's TUNE, whole: its range, its 0, its LFO, its CC
            assert (rmin, rmax, _df) == (F.TUNE_LO, F.TUNE_HI, F.TUNE_ZERO) and mask and cc == F.CC[c] and page == 1
            continue
        assert (rmin >> 8, (rmax >> 8) - (rmin >> 8)) == (lo, top), c
        assert (mask == 0) == (c in F.NO_LFO), f"{c}: LFO destination {mask != 0}"   # RIFT: three are not
        assert cc == F.CC.get(c), c                         # a CC exactly where the record has one
        if F.is_choice(c):
            assert page == 1 and top in (100, 120)          # WaveTone's partial-range records
        else:
            assert rmin == 0 and rmax in (0x7F00, 0x7FFE), c   # the DSP reads word >> 8 as the panel's 0..127
            assert rmax >> 8 == 127, c
            assert page in (0, 1)
        if page == 0:
            assert F.FM_SLOT_FIRST <= slot <= F.FM_SLOT_LAST
            assert any(a <= rid <= b for a, b in F.FM_OWNED)
        else:
            assert 238 <= rid <= 262 and 25 <= slot <= 49


def test_fm_owned_is_exactly_fm_tones_records_on_slots_50_to_64(stock):
    on = sorted(r for r in range(321) if record(stock, r)[0] == 0
                and F.FM_SLOT_FIRST <= record(stock, r)[1] <= F.FM_SLOT_LAST)
    assert on == sorted(r for a, b in F.FM_OWNED for r in range(a, b + 1))


def test_choices_are_the_models_and_four_detents_reach_every_option():
    from dnfw.fascia import model as M
    for c in F.CHOICES:
        n = len(F.CHOICES[c])
        for k in range(128):
            assert F.option(c, k) == M.choice(c, k) == (k * n) >> 7
        for o in range(n):                                  # each option's detent value lands on it
            assert F.option(c, F.knob(c, F.rep_word(c, o))) == o
        top = F.SLOTS[c][3]
        seen = {F.option(c, F.knob(c, v << 8)) for v in range(top + 1)}
        assert seen == set(range(n))                        # every option reachable on the record


def test_defaults_are_the_models():
    from dnfw.fascia import model as M
    dw = F.default_words()
    for c in F.CONTROLS:
        k = F.knob(c, dw[c])
        if F.is_choice(c):
            assert F.option(c, k) == M.choice(c, M.DEFAULTS[c])
        else:
            assert k == M.DEFAULTS[c] and dw[c] == M.DEFAULTS[c] << 8


def test_coldfire_type_18():
    from dnfw.waverider import coldfire as CF
    from dnfw.waverider import pages as P
    from dnfw.mnm import machines as MM
    assert F.TYPE == 18 and F.TYPE in CF.NEW_TYPES and CF.TYPES_LAST == P.TYPES_LAST == 29   # RIFT v0.41: STRATA 29; RIFT v0.33: CHORUS 28; RIFT: CONTACT 27; v0.25: SPALL 26; v0.20: CONTOUR 25; RIFT: ORGAN, SILT, LIGATURE, DIGIDRUM after FASCIA; v0.17: THOLET's 23 gone, PLATEAU 24
    assert CF.MACHINE_NAMES[F.TYPE] == ("Fascia", "FSC")
    lst = list(CF.LIST_NEW)
    if not F.LISTED:
        assert F.TYPE not in lst
        return
    from dnfw.perc import program as PP
    if PP.RIFT:   # RIFT: after the stock four, before the samples
        from dnfw.ligature import machines as LGM
        from dnfw.junction import machines as RSM
        from dnfw.plateau import machines as PLM
        assert lst.index(F.TYPE) == lst.index(3) + 1 == lst.index(9) - (5 + LGM.LISTED + RSM.LISTED + PLM.LISTED + __import__('dnfw.contact.machines', fromlist=['x']).LISTED + __import__('dnfw.chorus.machines', fromlist=['x']).LISTED + __import__('dnfw.strata.machines', fromlist=['x']).LISTED + __import__('dnfw.strata.machines', fromlist=['x']).FIELD)   # RIFT v0.33: (CHORUS,); RIFT: then ORGAN, SILT, (LIGATURE,) (DIGIDRUM,) (PLATEAU,) (CONTACT,) the samples (v0.18: SMEAR first)
        # RIFT v0.17: THOLET's 23 never listed (a saved one loads as FM Tone); 0.62-t21: STRATA FIELD's row, a number no sound holds
        assert (23 in lst) == __import__('dnfw.strata.machines', fromlist=['x']).FIELD
    else:
        assert lst.index(F.TYPE) == lst.index(MM.TYPES[-1]) + 1 == lst.index(8) - 1   # after the MnM's, before the samples
    assert not CF.SAMPLER_FIRST <= F.TYPE <= CF.SAMPLER_LAST                   # the synth group: no divider
    assert f"cmpi.l  #{F.TYPE},%d0" in CF.SHIMS and f"cmpi.l  #{F.TYPE},%d3" in CF.SHIMS2


def test_header_kinds_names_and_tables():
    from dnfw.waverider import pages as P
    hdr = P.c_header()
    assert "#define WR_KINDS 25" in hdr and f"#define FSC_KIND {F.KIND}" in hdr   # RIFT v0.17: THOLET's kind 19 kept empty, PLATEAU's 20, CONTOUR's 21; v0.25: SPALL's 22
    assert "#define WR_NAMED_LO 208" in hdr and "#define WR_NAMED_HI 262" in hdr
    named = P.fsc_named()
    M = P._fsc                                 # the FASCIA the build has (fascia.current)
    for c in M.CONTROLS:
        assert named[M.OWN_SLOTS[c][0]] == (M.LONG_NAMES[c], c)
    for r in M.UNUSED_RECORDS:
        assert named[r] == ("Unused", "-")
    assert f"static const unsigned short fsc_rid[FSC_N] = {{{', '.join(str(M.OWN_SLOTS[c][0]) for c in M.CONTROLS[:3])}," in hdr
    # mnm_index and SMP_IDX give FASCIA's kind no row of theirs
    assert f"if (kind == {F.KIND})" not in hdr.split("mnm_index", 1)[1].split("}", 1)[0]
    src = P.source(0x46AC0000, 0x46AC0100)
    assert "fsc_descriptors:" in src and src.count("fsc_title_") >= 6


def test_dsp_silent_hook_and_lookup():
    from dnfw.waverider import dsp
    from dnfw.sampler import program as SP
    from dnfw.sampler import live as SL
    t = struct.unpack(f"<{dsp.MACHINE_TYPES + 1}I", dsp.lookup16())
    assert dsp.MACHINE_TYPES >= F.TYPE + 1 and t[1 + F.TYPE] == dsp.SMP_ENGINE_SLOT
    # v0.45: the mute branch is gone; smp.asm hands on to FASCIA's own program (fascia.asm)
    text = SP.program(SL.layout(), dsp.FSC_SW)
    assert not SP.FASCIA_MUTE and "fmute" not in text and f"JUMP {dsp.FSC_SW:#x};" in text


def test_slides_rows():
    from dnfw import slides as SL
    M = SL._fsc
    assert set(SL.FASCIA_SLIDE) == {M.OWN_SLOTS[c][1] for c in M.CONTROLS if not M.is_choice(c)}
    assert not set(SL.FASCIA_SLIDE) & set(SL.FASCIA_STEP) and len(SL.FASCIA_STEP) == (6 if F.FASCIA_V1 else 3)


def test_csrc_uses_four_detents_for_every_choice():
    fmt = (ROOT / "csrc/sampler/fmt.c").read_text()
    assert "#define FSC_DETENTS 4" in fmt and "fq_click ? 1 : FSC_DETENTS" in fmt
    assert max(len(v) for v in F.CHOICES.values()) == 10    # BODB: more than eight, still four


def test_docs_table_is_the_slot_table():
    doc = (ROOT / "docs/fascia.md").read_text()
    rows = re.findall(r"^\| (\w+) \| (\d+) \| (\d+) \| (\d+)\.\.(\d+) \|", doc, re.M)
    got = {c: (int(r), int(s), int(lo), int(hi) - int(lo)) for c, s, r, lo, hi in rows}
    assert got == {c: F.OWN_SLOTS[c] for c in F.CONTROLS}
