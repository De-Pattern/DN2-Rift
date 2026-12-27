"""2026-12-27 (DN2 mk2, the stability auditor's F83): a store over our own DSP code is seen by its address (scripts/sharc_memmap.py on_code)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import sharc_memmap as MM  # noqa: E402
from dnfw.waverider import dsp  # noqa: E402


def test_a_write_on_any_object_of_ours_is_seen():
    names = {n for _lo, _hi, n in MM.code_bytes()}
    assert {"perc", "fascia", "smp", "ping", "park"} <= names
    for lo, hi, n in MM.code_bytes():
        assert (lo, n) in MM.on_code([lo]) and (hi - 4, n) in MM.on_code([hi - 4])


def test_the_addresses_are_where_the_code_is():
    at = {n: lo for lo, _hi, n in MM.code_bytes()}
    assert at["ping"] == 2 * dsp.PING_SW and at["perc"] == 0x20000000 + 2 * (dsp.PERC_SW - 0xB80000)
    assert at["park"] == dsp.PARK_L2_LOAD


def test_data_of_ours_is_not_code():
    from dnfw.perc import guard as G
    assert not MM.on_code([G.MARK0, G.MARK, G.CUTFP, G.SFP, dsp.MNM_SCRATCH_L2 + 0x3000])
