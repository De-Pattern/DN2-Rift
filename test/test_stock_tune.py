"""2026-12-21 (the owner: TUNE as the stock machines'): FASCIA, CONTOUR, STRATA, SPALL and JUNCTION read stock's TUNE
record (238, frame slot 25: 1/256 semitone a unit, -60..+60). The DSP equals these models bit for bit (the runner)."""

import importlib

import numpy as np
import pytest

from dnfw.fascia import machines as FM

MACHINES = ("fascia", "contour", "strata", "spall", "junction")


def semis(name: str, w: int) -> float:
    if name == "junction":                       # its knob is the word / 256, a semitone a step, 64 its middle
        from dnfw.junction import bench as B
        from dnfw.junction import machines as M
        words = [M.default_words()[c] for c in M.CONTROLS]
        words[M.CONTROLS.index("TUNE")] = w
        return float(np.float32(np.float32(B.knobs_seen(words)[M.CONTROLS.index("TUNE")]) - np.float32(64.0)))
    return float(importlib.import_module(f"dnfw.{name}.live").tune_semis(w))


@pytest.mark.parametrize("name", MACHINES)
def test_tune_is_stocks_word_in_semitones(name):
    M = importlib.import_module(f"dnfw.{name}.machines")
    row = getattr(M, "OWN_SLOTS", M.SLOTS)["TUNE"]
    assert M.STOCK_TUNE and row[:2] == (238, 25) and "TUNE" not in M.NO_LFO
    assert M.default_words()["TUNE"] == FM.TUNE_ZERO
    assert 238 not in M.UNUSED_RECORDS        # named, offered to the LFOs
    assert semis(name, 0x4000) == 0.0
    for n in range(-60, 61):                     # every semitone, so every octave, exactly
        assert semis(name, 0x4000 + 256 * n) == n
    ws = range(FM.TUNE_LO, FM.TUNE_HI + 1)       # a unit of the word is 1/256 semitone, everywhere
    vs = np.array([semis(name, w) for w in (ws if name != "junction" else range(0x3F00, 0x4101))])
    assert np.all(np.diff(vs) == 1.0 / 256.0)
    assert semis(name, 0x7F00) == 60.0 and (name == "junction" or semis(name, 0x0200) == -60.0)   # clamped at stock's ends


@pytest.mark.parametrize("name", ("contour", "spall", "fascia"))
def test_an_old_panels_pitch_is_kept(name):
    """the old knob k was 0.375 (k - 64) semitones: a panel written with knob values plays the same pitch"""
    w = FM.TUNE_ZERO + 96 * (100 - 64)
    assert semis(name, w) == 0.375 * 36
    if name != "fascia":
        assert importlib.import_module(f"dnfw.{name}.machines").word_of("TUNE", 100) == w
