"""FASCIA 2's slot (fascia2.slot) beside live.Voice: the frame's records, trigs and note-offs in, the slot's buffer out."""
import struct

import numpy as np
import pytest

from dnfw.fascia import bench as FB
from dnfw.fascia import live as L1
from dnfw.fascia import machines as FM
from dnfw.fascia import program as FP
from dnfw.fascia2.bench import SlotRef, panel, words
from dnfw.fascia2 import machines as M2
from dnfw.fascia2 import model as M
from dnfw.fascia2 import program as P
from dnfw.fascia2 import slot as S
from dnfw.perc.dsl import Mem, bits, flt

TABLES = 0x83000000                                   # (this test's own place for them)
LIGHT_AT = 0x83F00000                                 # (and for the word that says LIGHT)

class Rig:
    def __init__(self, t=3):
        self.t, self.L = t, S.Layout(FP.layout(), TABLES, 0x82500000, 0x5000)
        self.L.quiet = self.L.light = None
        data = S.tables_bytes()
        self.w = {TABLES + 4 * j: struct.unpack_from("<I", data, 4 * j)[0] for j in range(len(data) // 4)}
        self.w.update({self.L.sin + 4 * j: bits(float(x)) for j, x in enumerate(L1.SIN_T)})
        self.w.update({S.BUFFERS + 4 * j: FB.BUF0 + 128 * j for j in range(16)})
        self.mem = Mem(lambda a: self.w.get(a, 0))
        self.ref = SlotRef(t)

    def frame(self, w, trig, off, note, vel):
        f, t = FB.Frame(), self.t
        for c, x in w.items():
            f.half(168 + 2 * M2.SLOTS[c][1] + 146 * t, x)
        f.half(FP.NOTE_OFFSET + 2 * t, FB.note_word(note))
        f.half(FP.VEL_OFFSET + 2 * t, vel << 8)
        for a, x in f.w.items():
            self.mem.put(a, x)
        self.mem.put(FP.TRIG_WORD, (1 << (16 + t)) if trig else 0)
        self.mem.put(FP.OFF_WORD, (1 << t) if off else 0)

    def dsp(self):
        # the other slots' voices come through the same words in L1 between this one's blocks (2026-12-28): whatever is not carried is lost
        for at in range(self.L.base, self.L.state_end, 4):
            self.mem.put(at, 0x7FC0BAD0)
        S.run_voice(self.L, self.t, self.mem)
        at = FB.BUF0 + 128 * self.t
        return np.array([flt(self.mem.get(at + 4 * j)) for j in range(32)], np.float32)


def play(steps, t=3, light=None):
    """STEPS: (panel, trig, off, note, vel) a block"""
    r, a, b = Rig(t), [], []
    if light is not None:
        r.L.light = LIGHT_AT
    for j, (k, trig, off, note, vel) in enumerate(steps):
        w = words(k)
        r.mem.put(LIGHT_AT, int(light is not None and light[j]))
        r.frame(w, trig, off, note, vel)
        a.append(r.dsp())
        b.append(r.ref.block(w, trig, off, note, vel, light is not None and light[j]))
    a, b = np.concatenate(a), np.concatenate(b)
    d = np.nonzero(a.view(np.uint32) != b.view(np.uint32))[0]
    assert not len(d), (int(d[0]), a[d[0]], b[d[0]])
    return a


def test_the_builds_tables_are_the_programs(monkeypatch):
    from dnfw.waverider import dsp
    monkeypatch.setattr(FM, "FASCIA_V1", True)
    one = dsp._fsc_tables()
    monkeypatch.setattr(FM, "FASCIA_V1", False)
    assert dsp._fsc_tables() == S.tables_bytes() != one            # (stale: scripts/gen_fascia_asm.py writes tables.json)


def test_the_tables_fit_fascia_1s_room():
    assert S.TABLE_WORDS <= FP.TABLE_WORDS, (S.TABLE_WORDS, FP.TABLE_WORDS)
    assert S.layout().end <= FP.layout().rets


@pytest.mark.parametrize("body", M.BODIES)
@pytest.mark.parametrize("exct", ("MALLET", "BOW"))
def test_a_note_struck_again_and_released(body, exct):
    k = panel(BODY=body, EXCT=exct, VARY=60, CHAR=40)
    a = play([(k, j in (0, 9), j == 14, 57 if j < 9 else 64, 100 if j < 9 else 70) for j in range(18)])
    assert np.abs(a[:288]).max() > 1e-3 and np.isfinite(a).all()          # (a string is first heard a period in: 218 samples)


def test_the_knobs_move_while_it_sounds():
    ks = [panel(BODY="MODAL", FDBK=f, LPG=g, FOLD=o, TREM=r, LEV=100) for f, g, o, r in
          ((0, 0, 0, 0), (60, 0, 0, 0), (60, 80, 0, 50), (0, 80, 60, 50), (0, 0, 60, 0))]
    play([(ks[j // 2], j == 0, False, 52, 110) for j in range(10)])


MOVING = [dict(), dict(BEND=90), dict(BEND=90, WATR=80), dict(MORPH=70), dict(MORPH=20, WATR=50), dict(), dict(FDBK=70), dict(FDBK=70, MORPH=60), dict(BEND=60)]


@pytest.mark.parametrize("body", M.BODIES)
@pytest.mark.parametrize("exct", ("HAMMER", "BOW"))
def test_only_what_changed_is_carried(body, exct):
    """slot.carry_lean: every control that writes a mode's words, up and back while a note sounds, and a note over it"""
    ks = [panel(BODY=body, EXCT=exct, LEV=100, SPRD=80, **m) for m in MOVING]
    a = play([(ks[j // 3 % len(ks)], j in (0, 40), j == 50, 52 if j < 40 else 66, 110) for j in range(60)])
    assert np.isfinite(a).all() and np.abs(a).max() > 1e-3


@pytest.mark.parametrize("left", P.MODE_MOVES)
def test_a_word_not_carried_is_heard(left, monkeypatch):
    """the control: one of MODE_MOVES left behind, or MORPH's block taken for one that moved nothing, and the note is another"""
    monkeypatch.setattr(P, "MODE_MOVES", tuple(w for w in P.MODE_MOVES if w != left))
    with pytest.raises(AssertionError):
        test_only_what_changed_is_carried("MODAL", "HAMMER")


def test_an_idle_slot_is_silent_and_reads_nothing():
    a = play([(panel(), False, j == 1, 60, 100) for j in range(3)], t=12)
    assert not a.any()


@pytest.mark.parametrize("body", M.BODIES)
def test_light_is_latched_at_the_strike(body):
    """struck LIGHT, the word cleared while it sounds, then struck again in full (COUPLED: both sets kept block to block)"""
    k = panel(BODY=body, EXCT="HAMMER", VARY=60, GEOM=70, COUP=70, SPRD=90)
    steps = [(k, j in (0, 16), False, 57, 100) for j in range(24)]        # (a string: silent for its first period)
    a = play(steps, light=[j < 3 for j in range(24)])
    b = play(steps)
    assert np.array_equal(a[:512], b[:512]) == (body in ("TINE", "TUBE")) and np.abs(a[:512]).max() > 1e-3


@pytest.mark.parametrize("mark0", (5_000_000, 100_000))              # (100,000: the clock wrapped during the frame before)
@pytest.mark.parametrize("own", (0, 13_000, 31_000))
@pytest.mark.parametrize("over,light", ((0, 0), (-1, 1), (-110_000, 1), (300_000, 0)))
def test_light_by_the_last_frames_spare_time(mark0, over, light, own):
    """OWN: what this slot's last note cost in that frame: the answer is the same whatever it was (the auditor's F131)"""
    from dnfw.perc import guard as G
    spare = G.LIGHT_SPARE + S.FULL_NOTE + over - own
    r = Rig()
    r.L.light = "guard"
    for a, x in ((G.MARK0, mark0), (G.PERIOD, 666_667), (G.LIMIT, 500_000), (G.OURS_END, mark0 - 666_667 + 500_000 - spare)):
        r.mem.put(a, x & 0xFFFFFFFF)
    r.mem.put(r.L.cost + 4 * r.t, own | 5 << G.STAMP_SHIFT)      # (stamped, as the guard keeps it)
    r.mem.put(G.BLOCKS, 900)
    r.mem.put(G.AT + 4 * r.t, 899)                               # (it ran in the last frame)
    k = panel(BODY="MODAL")
    r.frame(words(k), True, False, 57, 100)
    a = r.dsp()
    assert r.mem.get(r.L.C["light"]) == light and r.mem.get(r.L.C["nm"]) == (6 if light else 12)
    assert np.array_equal(a, r.ref.block(words(k), True, False, 57, 100, bool(light)))


@pytest.mark.parametrize("ran,at,add,light", [(899, 0, 0, 0), (898, 0, 0, 1), (0, 0, 0, 1),                 # a slot that did not run gets no credit
                                              (899, 900, 25_000, 1), (899, 900, -25_000, 0), (899, 899, 25_000, 0)])  # this frame's notes; the last one's
def test_light_counts_the_frames_own_notes_and_no_dead_slot(ran, at, add, light):
    """REVIEW-v0.62-t15 B8: room for a full note only with the slot's own last cost given back (10,000 of it needed)"""
    from dnfw.perc import guard as G
    own = 20_000
    r = Rig()
    r.L.light = "guard"
    mark0, spare = 5_000_000, G.LIGHT_SPARE + S.FULL_NOTE - 10_000
    for a, x in ((G.MARK0, mark0), (G.PERIOD, 666_667), (G.LIMIT, 500_000), (G.OURS_END, mark0 - 666_667 + 500_000 - spare),
                 (r.L.cost + 4 * r.t, own | 5 << G.STAMP_SHIFT), (G.BLOCKS, 900), (G.AT + 4 * r.t, ran), (G.LIGHT_AT, at), (G.LIGHT_ADD, add)):
        r.mem.put(a, x & 0xFFFFFFFF)
    r.frame(words(panel(BODY="MODAL")), True, False, 57, 100)
    r.dsp()
    assert r.mem.get(r.L.C["light"]) == light
    was = (add if at == 900 else 0) - (own if ran == 899 else 0)
    assert r.mem.get(G.LIGHT_ADD) == (was + (S.FULL_NOTE * 5 // 8 if light else S.FULL_NOTE)) & 0xFFFFFFFF and r.mem.get(G.LIGHT_AT) == 900


# (the walk's strikes, rprof NOHOOK, 2026-12-21; the colours: every one up, with FDBK 60)
MEASURED = {("STRING", ""): 14_434, ("STRING", "BOW"): 15_102, ("STRING", "COLOURS"): 25_501,
            ("TUBE", ""): 14_441, ("TUBE", "BOW"): 14_679, ("TUBE", "COLOURS"): 22_789,
            ("TINE", ""): 14_825, ("TINE", "BOW"): 17_638, ("TINE", "COLOURS"): 24_596,
            ("BAR", ""): 18_368, ("BAR", "BOW"): 21_352, ("BAR", "COLOURS"): 29_345,
            ("MODAL", ""): 21_707, ("MODAL", "BOW"): 25_179, ("MODAL", "COLOURS"): 31_363,
            ("COUPLED", ""): 26_621, ("COUPLED", "BOW"): 30_641, ("COUPLED", "COLOURS"): 37_438}      # (rprof, 2026-12-22, at d34cbb24)
ALL_UP = dict(FDBK=60, BUZZ=60, CLIK=70, TREM=50, FOLD=40, LPG=60, WATR=70, BEND=50, DUST=40)


def floor_of(k, t=5):
    from dnfw.perc.dsl import Prog, s32
    r = Rig(t)
    r.frame(words(k), True, False, 57, 100)
    r.mem.put(r.L.t_word, t)
    p = Prog("run", mem=r.mem)
    p.r[8:12] = [0x1234 + i for i in range(4)]
    S.strike_floor(p, r.L.t_word)
    assert p.r[8:12] == [0x1234 + i for i in range(4)]
    return s32(p.r[13])


@pytest.mark.parametrize("body,how", MEASURED)
def test_the_floor_is_over_every_measured_strike(body, how):
    k = panel(BODY=body, EXCT="BOW" if how == "BOW" else "HAMMER", **(ALL_UP if how == "COLOURS" else {}))
    assert 1.149 * MEASURED[body, how] <= floor_of(k) <= S.FLOOR


def test_the_floor_follows_the_patch():
    plain = floor_of(panel(BODY="BAR"))
    assert plain == S.FLOOR_BODY
    for e in M.EXCITERS:
        assert (floor_of(panel(BODY="TINE", EXCT=e)) - plain) == (S.FLOOR_FED if e in ("BOW", "BLOW") else 0), e
    for b in M.BODIES:
        assert (floor_of(panel(BODY=b)) - plain) == (S.FLOOR_COUPLED if b == "COUPLED" else 0), b
    for c in S.FLOOR_COLOURS:
        assert floor_of(panel(BODY="BAR", **{c: 1})) - plain == S.FLOOR_COLOUR, c
    assert floor_of(panel(BODY="BAR", FDBK=1)) - plain == S.FLOOR_FED
    assert floor_of(panel(BODY="COUPLED", EXCT="BOW", **ALL_UP)) == S.FLOOR
