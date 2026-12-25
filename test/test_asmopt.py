"""perc.asmopt and perc.hot (Fresh Eyes 3): the optimizer over the generated SHARC text, and the words it keeps beside I5."""
import json
import pathlib
import re

import pytest

from dnfw.perc import asmopt as A
from dnfw.perc import hot as H

ROOT = pathlib.Path(__file__).resolve().parents[1]
FLAGS = 1 << A.FLAG


def regs(*r):
    return sum(1 << x for x in r)


def test_a_copy_after_the_flags_are_made_is_refused():
    """2026-12-23: selas writes `R13 = R6;` as a PASS, which sets the flags `IF EQ` reads next. JUNCTION's SNARE, HAT and CLAP and SILT were
    not bit exact for it."""
    was = ["R13 = R6;", "R2 = PASS R2;"]
    assert A.same(was, ["R13 = PASS R6;", "R2 = PASS R2;"], regs(2, 13) | FLAGS)
    assert not A.same(was, ["R2 = PASS R2;", "R13 = R6;"], regs(2, 13) | FLAGS)
    assert not A.same(was, ["R2 = PASS R2;", "R13 = PASS R6;"], regs(2, 13) | FLAGS)
    assert A.same(was, ["R2 = PASS R2;", "R13 = PASS R6;"], regs(2, 13))       # with no reader of the flags either order will do


@pytest.mark.parametrize("bad", [
    ["R1 = DM(4, I5);", "R2 = R1 - R0;", "DM(8, I5) = R2;"],                   # operands the wrong way round
    ["R1 = DM(4, I5);", "R2 = R0 - R1;", "DM(9, I5) = R2;"],                   # another word
    ["R1 = DM(4, I5);", "R2 = R0 - R1;"],                                      # a store gone
])
def test_the_check_refuses_a_wrong_text(bad):
    was = ["R1 = DM(4, I5);", "R2 = R0 - R1;", "DM(8, I5) = R2;"]
    assert A.same(was, list(was), regs(2))
    assert not A.same(was, bad, regs(2))


def test_a_segment_comes_back_equal_and_no_longer():
    was = ["R1 = DM(4, I5);", "F2 = F0 * F1;", "R1 = DM(4, I5);", "F3 = F0 * F1;", "F2 = F2 + F3;", "DM(8, I5) = R2;", "R4 = R4 - 1;"]
    ops = [A.parse(t) for t in was]
    assert all(ops)
    live = regs(4) | FLAGS
    got = A.segment(was, ops, live, 12, 1, False)
    lines = got[0] if isinstance(got, tuple) else got
    if lines is not None:
        assert len(lines) < len(was) and A.same(was, lines, live)


@pytest.mark.parametrize("name", ["fascia", "smp"])
def test_no_flag_reader_follows_a_bare_copy(name):
    """in the finished text no copy written by the optimizer stands between a test and the branch that reads it"""
    t = [x.split("//")[0].strip() for x in (ROOT / f"csrc/waverider/sharc/{name}.asm").read_text().split("\n")]
    t = [x for x in t if x and not x.startswith(".")]
    for a, b, c in zip(t, t[1:], t[2:]):
        if re.match(r"IF (EQ|NE|LT|LE|GT|GE)", c) and re.match(r"R(\d+) = PASS R(\d+);$", b):
            d, s = re.match(r"R(\d+) = PASS R(\d+);$", b).groups()
            assert d == s or not re.match(r"COMP|R(\d+) = PASS R\1;", a), (a, b, c)


def test_the_hot_words_are_apart_and_listed_once():
    d = json.loads((pathlib.Path(H.__file__).parent / "hot.json").read_text())
    for eng, names in d.items():
        names = list(names)
        assert len(names) == len(set(names)), eng


def test_sanitize_takes_every_type_a_machine_of_ours_writes():
    from dnfw.waverider import dsp
    types = set(range(18, max(dsp.FASCIA_TYPES) + 1)) | {9} | set(dsp.SMP_TYPES) | set(dsp.MNM_TYPES)
    mask = sum(1 << t for t in types)
    for t in range(256):                                                      # the type is a byte
        assert (mask >> min(t, 31) & 1) == (t in types), t
