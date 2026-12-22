"""fmt.c gives back stock's text of every record in fascia.machines.SHARED_RECORDS when the machine changes. A record one of
our machines rides and the list lacks would keep that machine's text on stock's (2026-12-21: 245, WaveTone's LEV2)."""
import importlib
import pathlib

import pytest

from dnfw.fascia import machines as FM

MACHINES = ("organ", "silt", "ligature", "junction", "contour", "spall", "strata", "contact", "chorus", "plateau")


@pytest.mark.parametrize("name", MACHINES)
def test_every_record_a_machine_rides_is_given_back(name):
    m = importlib.import_module(f"dnfw.{name}.machines")
    lost = {c: v[0] for c, v in m.SLOTS.items() if v[0] not in FM.SHARED_RECORDS}
    assert not lost, lost


def test_fascias_own_too_and_the_c_side_walks_that_list():
    assert {v[0] for v in FM.OWN_SLOTS.values()} <= set(FM.SHARED_RECORDS)
    c = (pathlib.Path(__file__).parent.parent / "csrc/sampler/fmt.c").read_text()
    assert "RECORD_FMT(fsc_shared[j]) = fsc_stock_fmt[j];" in c and "fsc_stock_fmt[j] = RECORD_FMT(fsc_shared[j]);" in c
