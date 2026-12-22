"""FASCIA 2's records: each its own, and what a track saved with FASCIA 1 becomes when its words are read as FASCIA 2's."""
import numpy as np
import pytest

from dnfw.fascia import machines as FM
from dnfw.fascia2 import live as LV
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


def test_the_defaults_and_names():
    assert set(M2.DEFAULTS) == set(M2.LONG_NAMES) == set(M2.CONTROLS)
    for c, v in M.DEFAULTS.items():
        got = M2.DEFAULTS[c]
        want = {"EXCT": M.EXCITERS, "BODY": M.BODIES, "MATL": M.MATERIALS}.get(c)
        assert (M2.CHOICES[c][M2.option(c, got)] == want[v]) if want else got == v, c
    assert all(len(M2.BOX.get(n, n)) <= 4 and len(n) <= 7 for o in M2.CHOICES.values() for n in o)
    assert len({M2.BOX.get(n, n) for n in M2.CHOICES["EXCT"]}) == 6 == len({M2.BOX.get(n, n) for n in M2.CHOICES["BODY"]})


def test_the_c_header_has_its_thirty_and_the_shared_records():
    h = M2.c_header()
    assert "#define FSC_N 30\n" in h and f"#define FSC_SHARED_N {len(FM.SHARED_RECORDS)}\n" in h
    assert not set(M2.UNUSED_RECORDS) & {v[0] for v in M2.SLOTS.values()} and {246, 250} <= set(M2.UNUSED_RECORDS)


ON = dict(HARD=60, VEL=64, PRES=60, SPED=60, AIR=40, DUST=60, CLIK=50, GEOM=40, MATL=1, MORPH=40, POS=30, DAMP=60, DEC=60, COUP=60,
          FDBK=50, BUZZ=50, BEND=40, TREM=50, WATR=50, SPRD=70, VARY=50, FOLD=30, LPG=50, CHAR=40, ATK=10, REL=30, LEV=90)


@pytest.mark.parametrize("body", M.BODIES)
@pytest.mark.parametrize("exct", M.EXCITERS)
def test_a_control_shown_dead_is_dead_and_no_other(exct, body):
    """every other control on, one moved to both ends: the 60 blocks (a note-off at 40) equal bit for bit, or not"""
    base = dict(ON, EXCT=M.EXCITERS.index(exct), BODY=M.BODIES.index(body))

    def blocks(p, ref=None):
        v, out = LV.Voice(p, 72.0, 0.7, seed=3), []
        for b in range(60):
            if b == 40:
                v.note_off()
            y = np.asarray(v.block())
            if ref is not None and not np.array_equal(y, ref[b]):
                return False
            out.append(y)
        return out
    ref = blocks(base)
    dead = {c for c in ON if all(blocks(dict(base, **{c: x}), ref) for x in ((0, 3) if c == "MATL" else (5, 120)))}
    assert dead == M2.dead(exct, body)


def test_the_masks_follow_the_knobs_order():
    ms = M2.inert_masks()
    i = M2.CHOICES["EXCT"].index("BOW") * 6 + M2.CHOICES["BODY"].index("STRING")
    assert {c for j, c in enumerate(M2.CONTROLS) if ms[i] >> j & 1} == M2.dead("BOW", "STRING") and len(ms) == 36
