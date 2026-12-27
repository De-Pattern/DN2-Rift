"""guard.AFTER_WAIT (the voice budget's stage 2, second part, 2026-12-26): a NEW note (its key's age: struck within STRIKE_QUIET blocks) that finds no
room waits AFTER_WAIT blocks, its expected cost eased, before it is stolen; nothing is stolen sooner than without the rule. keep_triggers and skipped()
in the DSL's run mode, the ages as perc.program.mnm_ages keeps them."""
import pytest

from dnfw.perc import guard as G, program as PP
from dnfw.perc.dsl import Mem, Prog
from dnfw.waverider import dsp as D

T_WORD, COST, BUF, RESTS, STRIKES, TRIG, REL = 0x2F0000, 0x200A4000, 0x2F1000, 0x2F2000, 0x2F3000, 0x2F4000, 0x2F5000
KEYS = D.MNM_SCRATCH_L2 + PP.MNM_KEYS_OFF
FASCIA, JUNCTION = G.FSTAMP, 5
COST0 = 16_000


class Run:
    def __init__(self, stamps):
        self.mem, self.b, self.stamps = Mem(), 100, stamps
        self.mem.put(G.LASTSTRIKE, 0)
        self.age = dict.fromkeys(stamps, 1000)
        for t, st in stamps.items():
            for at in (COST, COST + G.WHOLE_OFF):
                self.mem.put(at + 4 * t, st << G.STAMP_SHIFT | COST0)

    def block(self, strikes=()):
        self.b += 1
        self.mem.put(G.BLOCKS, self.b)
        self.mem.put(TRIG, sum(1 << t for t in strikes) << 16)
        G.keep_triggers(Prog("run", mem=self.mem), TRIG)
        for t in self.stamps:
            self.age[t] = 0 if t in strikes else self.age[t] + 1
            if t in strikes:
                self.mem.put(STRIKES + 4 * t, 0)
            self.mem.put(KEYS + 4 * t, self.age[t] << 4 | t)

    def out(self, t):
        """slot T left out on this block; True: stolen"""
        self.mem.put(T_WORD, t)
        self.mem.put(G.GSTAMP, self.stamps[t])
        G.skipped(Prog("run", mem=self.mem), T_WORD, COST, BUF, rests=RESTS, rest_blocks=1, strikes=STRIKES, steal_at=G.STEAL_AT,
                  stamped=True, trig=TRIG, short=True, released=REL, walk=True)
        return self.mem.get(RESTS + 4 * t) != 0

    def stolen_after(self, t, blocks=40):
        """left out from this block on -> the block on which it is stolen, counted from 1; None: never"""
        for n in range(1, blocks):
            if self.out(t):
                return n
            self.block()
        return None


@pytest.mark.parametrize("stamp", [FASCIA, JUNCTION])
def test_a_chords_note_waits(stamp):
    r = Run({3: stamp})
    r.block((0, 1, 2, 3))
    r.block()                                  # (it was struck: from the block after on it finds no room)
    assert r.stolen_after(3) == G.AFTER_WAIT


def test_a_chord_struck_over_two_blocks_keeps_its_first_notes():
    r = Run({3: FASCIA})
    r.block((3,))
    r.block((0, 1))
    assert r.stolen_after(3) == G.AFTER_WAIT


@pytest.mark.parametrize("ran", [0, 1, 3])
def test_a_lone_held_note_is_never_stolen(ran):
    """guardmark's STEAL, and REVIEW-v0.62-t17 B2: no other note was struck, so nothing needs its room"""
    r = Run({3: FASCIA})
    r.block((3,))
    for _ in range(ran):
        r.block()
    assert r.stolen_after(3) is None


@pytest.mark.parametrize("stamp,n", [(FASCIA, G.STEAL_RELEASED), (JUNCTION, G.STEAL_SHORT)])
def test_an_older_voice_is_stolen_as_before(stamp, n):
    r = Run({3: stamp})
    r.block((0, 1, 2))
    assert r.stolen_after(3) == n


@pytest.mark.parametrize("gap", [2, 5, G.STRIKE_QUIET])
def test_a_run_of_strikes_does_not_keep_an_old_voice(gap):
    """REVIEW-v0.62-t17 B3: strikes a few blocks apart; the first note of the run is old by the end of it"""
    r = Run({3: FASCIA})
    r.block((3,))
    for k in range(12):
        for _ in range(gap - 1):
            r.block()
        r.block((k % 3,))
    assert r.stolen_after(3) == G.STEAL_RELEASED


def test_its_whole_is_eased_twice_and_keeps_its_stamp():
    r = Run({3: FASCIA, 4: FASCIA})
    r.block((3, 0))
    for _ in range(4):
        r.out(3)
        r.out(4)
        r.block()
    w, other = r.mem.get(COST + G.WHOLE_OFF + 12), r.mem.get(COST + G.WHOLE_OFF + 16)
    assert w >> G.STAMP_SHIFT == FASCIA and w & G.COST_MASK == COST0 * 9 // 16      # (EASE_AT times a quarter)
    assert other & G.COST_MASK == COST0                                             # an old voice: as before


@pytest.mark.parametrize("ran", [1, 3])
def test_a_voice_that_ran_after_its_strike_keeps_its_whole(ran):
    """the auditor's F146: its WHOLE is its true price; eased, it got in for single blocks and was never stolen"""
    r = Run({3: FASCIA})
    r.block((0, 3))
    for _ in range(ran + 1):                   # (it plays RAN blocks after its strike's, then finds no room)
        r.block()
    r.out(3)
    assert r.mem.get(COST + G.WHOLE_OFF + 4 * 3) & G.COST_MASK == COST0
    r = Run({3: FASCIA})
    r.block((0, 3))
    for _ in range(ran + 1):
        r.block()
    assert r.stolen_after(3) == (G.AFTER_WAIT if ran == 1 else 5)      # (four: past STRIKE_QUIET the wait is over)
