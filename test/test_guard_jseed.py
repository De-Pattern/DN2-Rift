"""REVIEW-v0.61 J-B1: guard.JSEED_DOWN's seed (skipped(), the shared walk's copy) in the DSL's run mode.

JTYPE is written by JUNCTION's expect on a trigger block only, and by fascia_floor (FTAG) for every FASCIA slot on
every block. A JUNCTION voice left out on a block that does not trigger it must keep its measured strike record,
whatever JTYPE holds; a refused strike (a trigger block) seeds as v0.61 meant."""
import pytest

from dnfw.perc import guard as G
from dnfw.perc.dsl import Mem, Prog

T_WORD, COST, BUF, RESTS, STRIKES, TRIG, REL = 0x2F0000, 0x200A4000, 0x2F1000, 0x2F2000, 0x2F3000, 0x2F4000, 0x2F5000
OWN, OTHER = 25, 45                      # two TYPE records (a SNARE's, a HAT's), no knob hash
MEASURED = (OWN << G.STRIKE_SHIFT) | 40_000


def left_out(stamp, jtype, record, trig, t=3, trig_t=None):
    mem = Mem()
    mem.put(T_WORD, t)
    mem.put(G.GSTAMP, stamp)
    mem.put(G.JTYPE, jtype)
    mem.put(G.STRIKE + 4 * t, record)
    mem.put(TRIG, ((1 << (t if trig_t is None else trig_t)) << 16) if trig else 0)
    p = Prog("run", mem=mem)
    G.skipped(p, T_WORD, COST, BUF, rests=RESTS, rest_blocks=1, strikes=STRIKES, steal_at=G.STEAL_AT,
              stamped=True, trig=TRIG, short=True, released=REL, walk=True)
    return mem.get(G.STRIKE + 4 * t)


@pytest.mark.parametrize("jtype", [G.FTAG, OTHER, OWN])
def test_a_sounding_block_left_out_keeps_the_measured_record(jtype):
    assert left_out(G.EASE_STAMP, jtype, MEASURED, trig=False) == MEASURED


def test_a_refused_strike_of_another_tag_seeds_at_1():
    assert left_out(G.EASE_STAMP, OTHER, MEASURED, trig=True) == (OTHER << G.STRIKE_SHIFT) | 1


def test_a_seed_steps_once_and_a_measure_is_left():
    seed = (OWN << G.STRIKE_SHIFT) | 1
    assert left_out(G.EASE_STAMP, OWN, seed, trig=True) == (OWN << G.STRIKE_SHIFT) | 2
    assert left_out(G.EASE_STAMP, OWN, (OWN << G.STRIKE_SHIFT) | 2, trig=True) == (OWN << G.STRIKE_SHIFT) | 2
    assert left_out(G.EASE_STAMP, OWN, MEASURED, trig=True) == ((OWN << G.STRIKE_SHIFT) | 35_000 if G.JFALL else MEASURED)   # (F86: an eighth a block)


def test_another_slots_trigger_does_not_seed_this_one():
    assert left_out(G.EASE_STAMP, OTHER, MEASURED, trig=True, t=3, trig_t=5) == MEASURED


def test_fascias_slot_is_never_seeded():
    assert left_out(G.FSTAMP, G.FTAG, MEASURED, trig=True) == MEASURED


def test_the_control_fails_without_the_trigger_test(monkeypatch):
    """the negative control: v0.61 as first built (JSEED_STRUCK off) replaces the record on a sounding block"""
    monkeypatch.setattr(G, "JSEED_STRUCK", False)
    assert left_out(G.EASE_STAMP, G.FTAG, MEASURED, trig=False) == (G.FTAG << G.STRIKE_SHIFT) | 1
