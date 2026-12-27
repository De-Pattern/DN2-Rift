"""guard.AFTER_WAIT (the voice budget's stage 2, second part, 2026-12-26): a note of the last chord that finds no room waits AFTER_WAIT blocks, its
expected cost eased, before it is stolen; every other voice is stolen as before. keep_triggers and skipped() in the DSL's run mode."""
import pytest

from dnfw.perc import guard as G
from dnfw.perc.dsl import Mem, Prog

T_WORD, COST, BUF, RESTS, STRIKES, TRIG, REL = 0x2F0000, 0x200A4000, 0x2F1000, 0x2F2000, 0x2F3000, 0x2F4000, 0x2F5000
FASCIA, JUNCTION = G.FSTAMP, 5
COST0 = 16_000


def strike(mem, block, bits):
    mem.put(G.BLOCKS, block)
    mem.put(TRIG, bits << 16)
    G.keep_triggers(Prog("run", mem=mem), TRIG)


def out(mem, t, stamp):
    """slot T left out on this block; True: stolen"""
    mem.put(T_WORD, t)
    mem.put(G.GSTAMP, stamp)
    G.skipped(Prog("run", mem=mem), T_WORD, COST, BUF, rests=RESTS, rest_blocks=1, strikes=STRIKES, steal_at=G.STEAL_AT,
              stamped=True, trig=TRIG, short=True, released=REL, walk=True)
    return mem.get(RESTS + 4 * t) != 0


def start(slots, stamp):
    mem = Mem()
    mem.put(G.LASTSTRIKE, 0)
    for t in slots:
        for at in (COST, COST + G.WHOLE_OFF):
            mem.put(at + 4 * t, stamp << G.STAMP_SHIFT | COST0)
    return mem


def stolen_after(mem, t, stamp, first, blocks=30):
    for n in range(1, blocks):
        if n > 1:
            strike(mem, first + n - 1, 0)
        if out(mem, t, stamp):
            return n
    return None


@pytest.mark.parametrize("stamp", [FASCIA, JUNCTION])
def test_a_chords_note_waits(stamp):
    mem = start((3,), stamp)
    strike(mem, 100, 0b1111)
    assert stolen_after(mem, 3, stamp, 100) == G.AFTER_WAIT


def test_a_chord_struck_over_two_blocks_keeps_its_first_notes():
    mem = start((3,), FASCIA)
    strike(mem, 100, 0b1000)
    strike(mem, 101, 0b0011)                   # (the rest of the chord: LASTBITS' low half is these two alone)
    assert mem.get(G.LASTBITS) & 0xFFFF == 0b0011 and mem.get(G.LASTBITS) >> 16 == 0b1011
    assert stolen_after(mem, 3, FASCIA, 101) == G.AFTER_WAIT


@pytest.mark.parametrize("stamp,n", [(FASCIA, G.STEAL_RELEASED), (JUNCTION, G.STEAL_SHORT)])
def test_an_older_voice_is_stolen_as_before(stamp, n):
    mem = start((3,), stamp)
    strike(mem, 100, 0b0111)
    assert stolen_after(mem, 3, stamp, 100) == n


def test_the_next_chord_starts_a_new_list():
    mem = start((3,), FASCIA)
    strike(mem, 100, 0b1000)
    for b in range(101, 101 + G.STRIKE_QUIET + 1):
        strike(mem, b, 0)
    strike(mem, 101 + G.STRIKE_QUIET + 1, 0b0001)
    assert mem.get(G.LASTBITS) >> 16 == 0b0001
    assert stolen_after(mem, 3, FASCIA, 101 + G.STRIKE_QUIET + 1) == G.STEAL_RELEASED


def test_its_whole_is_eased_twice_and_keeps_its_stamp():
    mem = start((3, 4), FASCIA)
    strike(mem, 100, 0b1000)
    for n in range(4):
        out(mem, 3, FASCIA)
        out(mem, 4, FASCIA)
    w, other = mem.get(COST + G.WHOLE_OFF + 12), mem.get(COST + G.WHOLE_OFF + 16)
    assert w >> G.STAMP_SHIFT == FASCIA and w & G.COST_MASK == COST0 * 9 // 16      # (EASE_AT times a quarter)
    assert other & G.COST_MASK == COST0                                             # not of the chord: as before
