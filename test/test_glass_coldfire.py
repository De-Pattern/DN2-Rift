"""GLASS's ColdFire half (RIFT v0.18), as recorded in waverider_code.json (dnfw.glass.coldfire; PING's P2 tests).
RIFT v0.45: it offers ANALOG 2's filters, types 6..10 (dnfw.a2filters.design)."""

import json
import pathlib
import struct

import pytest

from dnfw.glass import coldfire as P
from dnfw.glass import pages as PP

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
LAY = SPEC["layout"]
if not P.ON:                                   # RIFT v0.28: RUBBER pulled
    pytest.skip("RUBBER is pulled (glass.coldfire.ON): no chunk; test_rubber_pulled holds the stock sites",
                allow_module_level=True)
CHUNK = SPEC["glass_chunk"]
CODE = bytes.fromhex(CHUNK["code"])


def _at(va: int, n: int) -> bytes:
    off = va - CHUNK["load"]
    assert 0 <= off and off + n <= len(CODE)
    return CODE[off:off + n]


def _edit(va: int) -> dict:
    hits = [e for e in SPEC["edits"] if e["va"] == va]
    assert len(hits) == 1, f"{va:#x}: {len(hits)} edits"
    return hits[0]


def test_chunk_place():
    assert CHUNK["load"] == P.LOAD == LAY["glass_slot"]
    assert P.LOAD + len(CODE) <= P.END
    # Waverider's page chunk ends before GLASS's begins
    wr = SPEC["chunk"]
    assert wr["load"] + len(bytes.fromhex(wr["code"])) <= P.LOAD
    assert LAY["glass_code_end"] <= LAY["glass_list"] < LAY["glass_name_rows"] < LAY["glass_end"]


def test_list_has_glass_last():
    n = len(P.LIST_NEW)
    got = struct.unpack(f">{n}i", _at(LAY["glass_list"], 4 * n))
    assert got == (0, 1, 4, 3, 5, 2, 6, 7, 8, 9, 10)    # RIFT v0.45: ANALOG 2's five (v0.24..v0.27: RUBBER's 6)
    assert LAY["glass_list_end"] == LAY["glass_list"] + 4 * n
    assert _edit(P.LIST_ALLOC)["new"] == "4878002c"
    assert _edit(P.LIST_CAP)["new"] == "41e8002c"
    assert _edit(P.LIST_BEGIN)["new"] == "4879" + f"{LAY['glass_list']:08x}"
    assert _edit(P.LIST_END)["new"] == "4879" + f"{LAY['glass_list_end']:08x}"


def _cstr(va: int) -> str:
    off = va - CHUNK["load"]
    return CODE[off:CODE.index(b"\0", off)].decode()


def test_names_rows_six_to_ten():
    from dnfw.a2filters import design as A2
    for t, want in A2.NAMES.items():                          # RIFT v0.45 (v0.24..v0.27: 6 Rubber RUBR)
        lo, sh, third = struct.unpack(">III", _at(LAY["glass_name_rows"] + 12 * t, 12))
        assert (_cstr(lo), _cstr(sh), third) == (*want, 0)
    for bound, base, _op, col in P.NAME_SITES:
        assert _edit(bound)["stock"] == "7205" and _edit(bound)["new"] == "720a"
        assert _edit(base + 2)["new"] == f"{LAY['glass_name_rows'] + col:08x}"


def test_load_keeps_six_to_ten_and_hooks():
    e = _edit(P.LOAD_BOUND)
    assert (e["stock"], e["new"]) == ("143c0007", "143c000c")
    assert _edit(P.SLOT_SITE)["new"] == "4ef9" + f"{LAY['glass_slot']:08x}"
    assert _edit(P.SLOT_SITE)["stock"] == P.SLOT_STOCK.hex()
    assert _edit(P.OVER_SITE)["new"] == "4eb9" + f"{LAY['glass_over']:08x}"
    assert _edit(P.OVER_SITE)["stock"] == P.OVER_STOCK.hex()


def test_guards_recorded():
    have = {(g["va"], g["bytes"]) for g in SPEC["guards"]}
    for va, want, _ in P.GUARDS:
        assert (va, want) in have


def test_renamed_records_are_filter_records():
    # Multi-Mode's (page 5) or the filter envelope's (page 13), never a machine's
    stock = (ROOT.parent / "sec111/section_3_MAIN_OS.bin")
    if not stock.exists():
        return
    d = stock.read_bytes()
    for names in PP.SETS.values():
        for rid, (_long, short) in names.items():
            page = struct.unpack(">i", d[0x401F7F94 - 0x40000400 + 60 * rid:][:4])[0]
            assert page in (5, 13), (rid, page)
            assert 1 <= len(short) <= 5
