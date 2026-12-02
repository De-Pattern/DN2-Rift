"""v0.42's review (C1): the 2-G3 rule in guard.around (a machine with expect() keeps its floor at or under
OFF_MARGIN) runs; until v0.42 it sat inside the docstring. B1: the FUNC line's TRK reads the machine's own
cost word, not PERC's."""
import inspect
import pytest
from dnfw.perc import dsl, guard as G


def test_the_floor_rule_trips():
    p = dsl.Prog("emit")
    with pytest.raises(AssertionError):
        G.around(p, 0x1000, G.COST_SMP, 0x254a60, lambda: None, expect=lambda q: None,
                 floor=G.OFF_MARGIN + 1, trig=0x1004)


def test_the_floor_rule_lets_the_machines_through():
    # the control: at OFF_MARGIN it passes the rule (the program is emitted as far as it goes)
    p = dsl.Prog("emit")
    G.around(p, 0x1000, G.COST_SMP, 0x254a60, lambda: None, expect=lambda q: None,
             floor=G.OFF_MARGIN, trig=0x1004)


def test_the_rule_is_code_not_docstring():
    doc = inspect.getdoc(G.around) or ""
    assert "OFF_MARGIN)" not in doc


def test_trk_reads_the_machines_own_cost_word():
    from dnfw.sampler import program as SP
    src = inspect.getsource(SP)
    i = src.index("def cost():")
    body = src[i:i + 2000]
    assert "G.COST_PERC" not in body and "walk_cost" in body and "G.COST_SMP" in body
