"""scripts/pattern_heard.py's count, on traces made by hand (REVIEW-v0.62-t17 B4: until 2026-12-26 a stolen voice counted as a playing one)"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import pattern_heard as H      # noqa: E402


def trace(rows):
    """rows: (struck, left out since it last ran, stolen, in the skip mask) a block, slot 0; its cost word stays at 9,000 as a stolen voice's does"""
    return {"blocks": [{"struck": [[0, "fascia"]] if s else [], "strikes": [n], "stolen": [st], "skipmask": m, "cost": [9000], "kinds": {"0": "fascia"}} for s, n, st, m in rows]}


def played(rows):
    return H.played(trace(rows))["fascia"]


def test_a_note_that_plays():
    assert played([(1, 0, 0, 0)] + [(0, 0, 0, 0)] * 19) == [20]


def test_a_note_stolen_two_blocks_after_its_strike():
    assert played([(1, 0, 0, 0), (0, 1, 0, 1), (0, 2, 1, 0)] + [(0, 3 + k, 1, 0) for k in range(20)]) == [1]


def test_left_out_under_the_masks_threshold():
    """the mask does not name it (under AUDIBLE_COST); its counter goes up"""
    assert played([(1, 0, 0, 0)] + [(0, 1 + k, 0, 0) for k in range(10)] + [(0, 0, 0, 0)] * 5) == [6]


def test_the_harness_starting_the_slot_again_is_not_the_note():
    assert played([(1, 0, 0, 0), (0, 1, 0, 0), (0, 2, 1, 0)] + [(0, 0, 0, 0)] * 30) == [1]


def test_a_strike_that_waits_two_blocks():
    assert played([(1, 1, 0, 1), (0, 2, 0, 1), (0, 0, 0, 0)] + [(0, 0, 0, 0)] * 9) == [10]
