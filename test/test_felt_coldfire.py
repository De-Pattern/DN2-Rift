"""FELT's ColdFire half (dnfw.felt.coldfire) as recorded in waverider_code.json, and its DSP tables."""
import json
import pathlib
import struct

import pytest

from dnfw.felt import coldfire as F
from dnfw.glass import coldfire as G
from dnfw.waverider import dsp

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
pytestmark = pytest.mark.skipif(not dsp.FELT, reason="FELT is out of the build")


def _edit(va):
    hits = [e for e in SPEC["edits"] if e["va"] == va]
    assert len(hits) == 1, f"{va:#x}: {len(hits)} edits"
    return hits[0]


def test_the_list_keeps_stocks_order_with_felt_last_and_names_it():
    lay, chunk = SPEC["layout"], SPEC["felt_chunk"]
    code = bytes.fromhex(chunk["code"])
    at = lambda va, n: code[va - chunk["load"]:va - chunk["load"] + n]            # noqa: E731
    assert struct.unpack(">7I", at(lay["felt_list"], 28)) == (*G.LIST_STOCK, 6)
    assert _edit(G.LIST_ALLOC)["new"] == "4878001c" and _edit(G.LIST_CAP)["new"] == "41e8001c"
    lo, sh, third = struct.unpack(">III", at(lay["felt_name_rows"] + 72, 12))
    assert at(lo, 5) == b"Felt\0" and at(sh, 5) == b"FELT\0" and third == 0
    assert chunk["load"] + len(code) <= F.END


def test_the_save_and_load_sites():
    lay = SPEC["layout"]
    assert _edit(F.LOAD_SITE)["new"] == f"4eb9{lay['felt_load']:08x}" and _edit(F.SAVE_SITE)["new"] == f"4eb9{lay['felt_save']:08x}"
    assert _edit(G.LOAD_BOUND)["new"] == "143c0008"


def test_the_marks_word_is_not_lowpass_4s():
    """the parameter records of page 6 (Lowpass 4) are slots 67 and 68 alone, so slot 66's stored word is free"""
    stock = ROOT.parent / "sec111/section_3_MAIN_OS.bin"
    if not stock.exists():
        pytest.skip("no stock section here")
    d, base = stock.read_bytes(), 0x40000400
    recs = [struct.unpack(">2i", d[0x401F7F94 - base + 60 * k:][:8]) for k in range(321)]
    assert sorted(slot for page, slot in recs if page == 6) == [67, 68]
    saved = struct.unpack(">100I", d[0x401FCF20 - base:][:400])
    loaded = struct.unpack(">107I", d[0x401FD0B0 - base:][:428])
    assert 2 * (saved[66] + 14) == F.STORED_66 and [k for k, v in enumerate(loaded) if v == 66] == [(F.STORED_66 - 0x1C) // 2]
    assert F.MARK & 1 and F.MARK >> 8 == 0             # (no knob's or 14-bit value; and 0 to every other filter's knob there, type 4's 0..2 too)


def test_the_dsps_tables_are_stocks_with_one_more():
    t = struct.unpack("<16I", dsp._felt_tables())
    assert t[:7] == dsp.FILTER_SETUP and t[8:15] == dsp.FILTER_LOOP
    assert t[7] == dsp.FILTER_SETUP[dsp.FILTER_LP4] and t[15] == dsp.FELT_SW
    assert dsp.FELT_CODE_DM + len(dsp.objects()["felt"]) + 64 <= dsp.FELT_TABLES_DM
    assert [len(s) == len(o) for _w, _a, s, o in dsp.felt_patches()] == [True] * 5


def test_no_other_edit_is_on_the_filter_sites_and_ping_stays_out():
    """(what test_waverider_mod asks of these sites while no filter of ours has them)"""
    sites = (G.LIST_ALLOC, G.LIST_END, G.LIST_CAP, G.LIST_BEGIN, 0x400DC3A4, 0x400DC3B6, 0x400DC3CA, 0x400DC3DE, G.LOAD_BOUND,
             G.SLOT_SITE, G.OVER_SITE, G.GRAPH_SITE, F.LOAD_SITE, F.SAVE_SITE)
    for va in sites:
        assert len([e for e in SPEC["edits"] if e["va"] <= va < e["va"] + len(e["new"]) // 2]) == 1, hex(va)
    assert not any(e["va"] < G.LIST_STOCK_VA + 24 and G.LIST_STOCK_VA < e["va"] + len(e["new"]) // 2 for e in SPEC["edits"])
    assert "ping_chunk" not in SPEC and not any(k.startswith(("ping_", "glass_")) for k in SPEC["layout"])
