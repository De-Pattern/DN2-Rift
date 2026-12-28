"""0.62-t17's STRATA stop (the auditor's E3 and E4, 2026-12-27): fix_shift_imm writes the upper four bits selas leaves out of a negative shift's
count, in both forms, and nothing else; check_widths.short_count finds each shift left without them. The right encodings here are of the
form stock's code has (docs/waverider-dsp-compare.md, section 11)."""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_widths as W                        # noqa: E402
from sharc_waverider_m3 import fix_shift_imm    # noqa: E402

# (as selas writes it, as it must be)
PLAIN = ("023e0000f00b", "023e7800f00b")        # Rn = LSHIFT Rx BY -16
STORE = ("83be8180f898", "83bef980f898")        # .. beside a store: 0.62-t17's STRATA
LOAD = ("8b7e0400f8c4", "8b7e7c00f8c4")         # .. beside a load (the direction bit, the third byte's top one, is 0)
LEFT = ("023e0000050b", "83be81800898", "8b7e040008c4")     # to the left: right as they are


def bad(h: str) -> bool:
    return bool(W.short_count({"object_parcels_be": h, "instruction_offsets": [0]}))


@pytest.mark.parametrize("was,must", [PLAIN, STORE, LOAD])
def test_a_shift_to_the_right_gets_its_sign(was, must):
    assert fix_shift_imm(bytes.fromhex(was), [0]).hex() == must
    assert fix_shift_imm(bytes.fromhex(must), [0]).hex() == must     # once is enough
    assert bad(was) and not bad(must)


@pytest.mark.parametrize("h", LEFT)
def test_a_shift_to_the_left_is_left_alone(h):
    assert fix_shift_imm(bytes.fromhex(h), [0]).hex() == h
    assert not bad(h)


def test_only_at_an_instruction():
    """the same bytes inside another instruction's words are not a shift"""
    b = bytes.fromhex("0001" + STORE[0] + "0001")
    assert fix_shift_imm(b, [0, 8]) == b
    assert fix_shift_imm(b, [0, 2, 8]).hex() == "0001" + STORE[1] + "0001"


def test_the_exempt_object_is_in_no_build():
    """check_widths and check_shapes pass over reader.json, an early experiment's object from before the repair: nothing that makes a build may name it"""
    named = [str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.py") if "reader.json" in p.read_text()]
    assert not named, named
