"""FASCIA 2's records: each its own, and what a track saved with FASCIA 1 becomes when its words are read as FASCIA 2's."""
from dnfw.fascia import machines as FM
from dnfw.fascia2 import machines as M2
from dnfw.fascia2 import model as M


def test_the_pages_and_options_are_the_models():
    assert M2.PAGES == M.PAGES
    for c, names in (("EXCT", M.EXCITERS), ("BODY", M.BODIES), ("MATL", M.MATERIALS)):
        assert sorted(M2.CHOICES[c]) == sorted(names)
    assert M2.CHOICES["MATL"] == M.MATERIALS


def test_every_control_has_a_record_of_its_own():
    ids = [s[0] for s in M2.SLOTS.values()]
    assert len(set(ids)) == len(ids) == 30
    assert set(ids) <= {s[0] for s in FM.OWN_SLOTS.values()}          # no record FASCIA did not already ride
    assert M2.SLOTS["TUNE"] == FM.OWN_SLOTS["TUNE"] and set(M2.FREE) == {"CTYP", "XMOD"}


def old(c1: str, option1: str) -> int:
    """the knob FASCIA 1's detent left for an option"""
    o = FM.CHOICES[c1].index(option1)
    return FM.knob(c1, FM.rep_word(c1, o))


def test_an_old_tracks_exciter_and_body():
    ex = {o: M2.CHOICES["EXCT"][M2.option("EXCT", old("TYPA", o))] for o in FM.CHOICES["TYPA"]}
    assert list(ex.values()) == ["MALLET", "BLOW", "BOW", "DUST", "HAMMER", "PLUCK"], ex
    body = {o: M2.CHOICES["BODY"][M2.option("BODY", old("BODA", o))] for o in FM.CHOICES["BODA"]}
    print(body)
    assert body["VIBE"] == "BAR" and body["STRING"] == "STRING" and body["TUBE"] == "TUBE" and body["MEMB"] == "MODAL"
    assert body["BELL"] == body["CHIME"] == "COUPLED"


def test_an_old_default_track_is_heard():
    q = {c: FM.DEFAULTS[M2.RIDES[c]] for c in M2.CONTROLS if c != "TUNE"}
    assert q["LEV"] == 64 and q["REL"] == 40 and q["SPED"] > 64
    from dnfw.fascia2 import live as L
    import numpy as np
    p = {c: v for c, v in q.items() if c not in M2.CHOICES}
    p.update(EXCT=M.EXCITERS.index(M2.CHOICES["EXCT"][M2.option("EXCT", q["EXCT"])]), BODY=M.BODIES.index(M2.CHOICES["BODY"][M2.option("BODY", q["BODY"])]),
             MATL=M2.option("MATL", q["MATL"]))
    y = L.Voice(p, 60.0, 0.8).render(0.2)
    assert np.isfinite(y).all() and np.abs(y).max() > 0.05, np.abs(y).max()
