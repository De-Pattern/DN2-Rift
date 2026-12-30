"""STRATA FIELD (docs/strata-field.md): the DSP program is its model, bit for bit; without the mark it is STRATA; and the program without FIELD is as it was"""
import pathlib
import subprocess
import sys

import numpy as np
import pytest

from dnfw.strata import field as FD
from dnfw.strata import live as L
from dnfw.strata import program as P

CHECK = pathlib.Path(__file__).resolve().parent.parent / "scripts/strata_field_check.py"


@pytest.mark.parametrize("name, blocks, mode", [("zero", 60, "on"), ("erod", 60, "on"), ("busy", 300, "on"), ("bed", 60, "on"), ("settle", 200, "on"),
                                                ("late", 200, "on"), ("random", 60, "on"), ("busy", 200, "mid"), ("random", 100, "mid"),
                                                ("erod", 60, "off"), ("discharge", 60, "off")])
def test_the_program_is_the_model(name, blocks, mode):
    r = subprocess.run([sys.executable, str(CHECK), name, str(blocks), mode], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr[-800:]


def test_off_at_build_strata_is_as_it_was():
    assert not P.FIELD and P.VOICE_WORDS == 319 and "frng" not in P.VOICE.off


def test_at_erod_0_field_is_strata():
    assert L.render(0.1, 48, EROD=0).tobytes() == L.render(0.1, 48, EROD=0, field=True).tobytes()


def test_the_cheap_curves_are_near_the_prototypes():
    u = np.linspace(0, 1, 101)
    assert max(abs(float(FD.Field.wait(np.float32(x))) + np.log(1 - 0.98 * x)) for x in u) < 0.06
    assert max(abs(x * (0.36 + 0.64 * x) - x ** 1.6) for x in u) < 0.03
    q = 1 - u
    assert max(abs(x * x * (0.516 + 0.484 * x) - x ** 2.4) for x in q) < 0.02
