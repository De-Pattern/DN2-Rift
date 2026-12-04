"""RIFT v0.45: ANALOG 2's filters (dnfw.a2filters, w0ts's dn2-wishes, from Optimist, GPL-3.0-only): the pass's
program in run mode (the contract a2f.asm is held to by the SHARC runner) against its float32 reference
(dnfw.a2filters.ref.pass_ref), word for word; where it lives in RIFT; FASCIA's tail calls it."""

from __future__ import annotations

import math

from dnfw.a2filters import design as DS
from dnfw.a2filters import live as AL
from dnfw.a2filters import program as P
from dnfw.a2filters import ref as R


def _img(typ, rec):
    img = AL.Image()
    img.route([0, 1, 2] + [0x7FFF] * 13)
    for s in range(3):
        img.ftype(s, typ if s != 2 else 0)            # slot 2: a stock filter, left alone
        img.record(s, **rec)
        img.note(s, 48.0 + 7 * s)
    return img


def _block(img, b):
    img.mem.put(P.TRIGW, img.mem.get(P.TRIGW) & 0xFFFF)
    if b in (0, 9):
        img.trig([0, 1])
    for s in range(3):
        img.buffer(s, [0.4 * math.sin(0.07 * (32 * b + j) * (s + 1)) for j in range(32)])


def test_the_program_is_its_reference_word_for_word():
    rec = dict(mode1=0.3, freq=0.55, res=0.8, mode2=0.7, atk=0.02, dec=0.3, frq2=0.6, res2=0.5, env=0.9, key=0.5)
    for typ in DS.TYPES:
        a, b = _img(typ, rec), _img(typ, rec)
        for k in range(12):
            _block(a, k)
            _block(b, k)
            AL.run(a.mem)
            R.pass_ref(b.mem)
            for s in range(3):
                assert a.read_buffer(s) == b.read_buffer(s), (DS.TYPES[typ], k, s)
            for w in range(P.STATE, P.SCRATCH, 4):
                assert a.mem.get(w) == b.mem.get(w), (DS.TYPES[typ], k, hex(w))


def test_a_stock_filter_slot_is_untouched_and_the_filters_change_the_sound():
    rec = dict(mode1=0.0, freq=0.3, res=0.6, mode2=0.0, atk=0.0, dec=0.5, frq2=0.9, res2=0.2, env=0.5, key=0.0)
    for typ in DS.TYPES:
        img = _img(typ, rec)
        _block(img, 0)
        x = [img.read_buffer(s) for s in range(3)]
        AL.run(img.mem)
        assert img.read_buffer(2) == x[2]
        assert img.read_buffer(0) != x[0]


def test_rift_places_it_in_l1_after_the_shared_tail_and_fascia_calls_it():
    from dnfw.waverider import dsp
    assert P.STATE == dsp.A2F_STATE_DM and P.TABLES + len(P.state_bytes()) - (P.TABLES - P.STATE) <= P.STATE + P.STATE_SPAN
    assert dsp.A2F_CODE_DM + 0x3000 <= dsp.A2F_STATE_DM and dsp.A2F_STATE_DM + P.STATE_SPAN <= dsp.MNM_RENDER_DM
    assert dsp.A2F_STATE_DM + P.STATE_SPAN <= dsp.REGION[1]
    asm = (dsp.ROOT / "csrc/waverider/sharc/fascia.asm").read_text() if hasattr(dsp, "ROOT") else None
    if asm is not None:
        assert f"CALL {dsp.A2F_SW:#x};" in asm
    assert DS.TYPES == {6: "SVF", 7: "LADR", 8: "OTA", 9: "DIOD", 10: "MS20"}
    assert P.TYPE0 == 6 and all(P.ADMIT.values())
