"""RIFT v0.34 (fair turns; the v0.34 release review's B1 and C2): perc.program.mnm_ages in the DSL's run mode,
with a stand-in for the guard (of the slots that are ours, the last in ORDER is left out each block, room for
all but one, its bit set in guard.LASTSKIP as guard.skipped() does). The turn goes round every held voice, not
between the last two; without LASTSKIP (the control) the same voice is left out every block; released voices
keep giving way first. After the review's qa/v0.34 docs/qa/v0.34/fair_turns.py."""
import struct
import types

from dnfw.perc import dsl, guard as G, machines as M, program as PP
from dnfw.contour import machines as _CTR
from dnfw.fascia import machines as _FSC
from dnfw.silt import machines as _SLT

FSC = _FSC.TYPE                                     # Multitone (2026-12-10): the types from their modules (36, 38, 41)

SCR = PP.MNM_SCRATCH
L = types.SimpleNamespace(md=types.SimpleNamespace(mnm=types.SimpleNamespace(scratch=SCR)))
BUF = 0x300000


def _set_type(mem, u, typ):
    a = M.FRAME + 148 + 2 * u
    w = mem.get(a & ~3)
    w = (w & 0x0000FFFF) | (typ << 16) if a & 2 else (w & 0xFFFF0000) | typ
    mem.put(a & ~3, w)


def _run(types_, blocks, released=(), fair=True):
    mem = dsl.Mem()
    for u in range(16):
        _set_type(mem, u, types_.get(u, 0))
        mem.put(PP.BUFFERS + 4 * u, BUF + 0x100 * u)
        for k in range(32):
            mem.put(BUF + 0x100 * u + 4 * k, struct.unpack("<I", struct.pack("<f", 0.5))[0])
    left = []
    for b in range(blocks):
        mem.put(PP.TRIG_WORD, (sum(1 << u for u in types_) << 16) if b == 0 else 0)
        mem.put(PP.OFF_WORD, sum(1 << u for u in released) if b == 1 else 0)
        if not fair:
            mem.put(G.LASTSKIP, 0)
        PP.mnm_ages(dsl.Prog("run", mem), L)
        if G.FAIR_TURNS:
            assert mem.get(G.LASTSKIP) == 0
        ours = [u for u in (mem.get(SCR + PP.ORDER_OFF + 4 * i) for i in range(16)) if u in types_]
        out = ours[-1] if b >= 2 else None
        if out is not None:
            mem.put(G.LASTSKIP, 1 << out)
        left.append(out)
    return left[2:]


THREE = {0: _SLT.TYPE, 1: FSC, 2: _CTR.TYPE}                   # SILT, FASCIA, CONTOUR (the runner's mixcut)


def test_the_turn_goes_round_all_held_voices_or_the_same_one_waits():
    """RIFT v0.35 (owner: the clean stop, not turns): with FAIR_TURNS off the same voice (the last in the order)
    waits every block, so the guard stops it cleanly after STEAL_AT; on, the turn goes round them all"""
    if G.FAIR_TURNS:
        assert _run(THREE, 14) == [2, 1, 0] * 4
        assert _run({u: FSC for u in range(5)}, 22) == [4, 3, 2, 1, 0] * 4
    else:
        assert _run(THREE, 14) == [2] * 12
        assert _run({u: FSC for u in range(5)}, 22) == [4] * 20


def test_the_control_without_turns_leaves_the_same_voice_out():
    assert _run(THREE, 14, fair=False) == [2] * 12


def test_released_voices_still_give_way_first():
    assert _run(THREE, 14, released=(2,)) == [2] * 12


def test_the_control_with_turns_switched_on_rotates(monkeypatch):
    """RIFT v0.34 (the v0.35 review's C1: the control controlled nothing with turns off): the same three voices
    with FAIR_TURNS switched on take turns, so the off result above is the switch's, not the setup's"""
    monkeypatch.setattr(G, "FAIR_TURNS", True)
    assert _run(THREE, 14) == [2, 1, 0] * 4


def test_the_fx_machines_are_walked_first():
    """RIFT v0.41 (QA's deep read of v0.39, B4): CONTACT and CHORUS sit on one long note; by age they were last in
    the order and the first left out on a short block (a click on the effect). Now walked first, among themselves by
    age (the newest FX note first); the synth voices keep their order behind them. The control: the same slots as
    FASCIA voices age as before."""
    from dnfw.contact import machines as CN
    from dnfw.chorus import machines as CH
    mem = dsl.Mem()
    tys = {0: CN.TYPE, 1: FSC, 2: CH.TYPE, 3: FSC}
    for u in range(16):
        _set_type(mem, u, tys.get(u, 0))
        mem.put(PP.BUFFERS + 4 * u, BUF + 0x100 * u)
        for k in range(32):
            mem.put(BUF + 0x100 * u + 4 * k, struct.unpack("<I", struct.pack("<f", 0.5))[0])
    def order_after(trigs_by_block):
        for t in trigs_by_block:
            mem.put(PP.TRIG_WORD, t << 16)
            mem.put(PP.OFF_WORD, 0)
            PP.mnm_ages(dsl.Prog("run", mem), L)
        return [u for u in (mem.get(SCR + PP.ORDER_OFF + 4 * i) for i in range(16)) if u in tys]
    # FX on 0 and 2 struck long ago; FASCIA on 1 and 3 struck since (3 newest)
    got = order_after([0b0101, 0, 0, 0b0010, 0, 0b1000, 0])
    assert got[:2] == [0, 2], got
    assert got[2:] == [3, 1], got
    # the FX slots among themselves by age: slot 2 struck again, now the newest FX note, walked first
    got = order_after([0b0100])
    assert got[:2] == [2, 0], got
    # the control: the same history with the FX slots as FASCIA voices: they are the oldest, so last
    tys.update({0: FSC, 2: FSC})
    for u in (0, 2):
        _set_type(mem, u, FSC)
    got = order_after([0b0101, 0, 0, 0b0010, 0, 0b1000, 0])
    assert got[-2:] == [0, 2], got
