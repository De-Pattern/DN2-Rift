"""TUNE across stock's whole range (the Stability Auditor's F114, report 58; from its scripts/audit_tune_live.py): each machine whose TUNE is stock's knob,
its DSP program against its float32 model at words the old knob could not reach: -60 and +60 semitones, an odd fine byte, and high notes on top."""
import importlib

import numpy as np
import pytest

from dnfw.fascia import machines as FM

LO, HI, Z = FM.TUNE_LO, FM.TUNE_HI, FM.TUNE_ZERO
CELLS = ((0, LO), (60, LO), (60, Z + 0x55), (60, Z + 36 * 256 + 0x80), (127, HI), (36, Z - 37 * 256 - 3))


@pytest.mark.parametrize("name,panel", [("contour", {}), ("contour", {"FDBK": 127}), ("spall", {}), ("strata", {}), ("strata", {"COHE": 90}),
                                        *(("junction", t) for t in ("KICK", "SNARE", "HAT", "CYMBAL"))])
def test_tune_across_its_range(name, panel, monkeypatch):
    B = importlib.import_module(f"dnfw.{name}.bench")
    word, old = {}, B.DM.word_of
    monkeypatch.setattr(B.DM, "word_of", lambda c, k: word["w"] if c == "TUNE" else old(c, k))
    for note, w in CELLS:
        word["w"] = w
        kn = B.panel_knobs(panel) if name == "junction" else B.panel_knobs(**panel)
        a, b, first = B.compare(lambda k: kn, {1: float(note), 7: float(note)}, 12)
        assert first is None and np.isfinite(np.asarray(a)).all() and np.isfinite(np.asarray(b)).all(), (note, hex(w))
