"""dnfw.waverider.dsp / live / harmonics: Milestone 5's section-7 builder and its contract.

The runner gate is scripts/sharc_waverider_m5.py; these need no runner, no WSL and
no firmware beyond the DN2 1.11 image (skipped cleanly when it is absent).
"""

from __future__ import annotations

import cmath
import hashlib
import json
import math
import pathlib
import re
import struct

import pytest

from dnfw.image import bootstream, sharc_object
from dnfw.waverider import dsp

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMAGE = ROOT / "00_Resources" / "00_Firmware" / "Digitone_II_OS1.11_dist.zip"
SHARC = ROOT / "csrc" / "waverider" / "sharc"


@pytest.fixture(scope="module")
def stock7() -> bytes:
    if not IMAGE.exists():
        pytest.skip(f"{IMAGE.name} not present")
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    sec = load(read_image(IMAGE)).container.find(7)
    return sec.unpack() or sec.raw_payload


@pytest.fixture(scope="module")
def built(stock7) -> bytes:
    return dsp.section7(stock7)


# -- the committed objects -----------------------------------------------------------------

def test_committed_objects_match_their_sources():
    spec = json.loads(dsp.CODE.read_text(encoding="utf-8"))
    for key, name in (("perc", "perc"), ("idle_load", "idle_load"), ("block_count", "block_count"),
                      ("entry_mark", "entry_mark"), ("ping", "ping"),   # (v0.26: RESONATOR and CZ gone; v0.27: GRAN)
                      # RIFT v0.5: and the machines' own programs (a regenerated fascia.asm whose
                      # object was not reassembled would ship the old DSP code: the runner caught it)
                      ("smp", "smp"), ("pvmix", "pvmix"), ("fascia", "fascia")):
        src = (SHARC / f"{name}.asm").read_bytes().replace(b"\r\n", b"\n")
        assert spec[key]["source_sha256"] == hashlib.sha256(src).hexdigest(), name
        csrc = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
        assert csrc["object_parcels_be"] == spec[key]["object_parcels_be"], name
    assert spec["entry_jump"]["source"] == "JUMP 0x16f600;"
    assert spec["idle_jump"]["source"] == "JUMP 0x16f500;" and spec["idle_jump"]["at_sw"] == "0xb88abb"


def test_fascia_asm_is_the_programs_as_they_now_are():
    """RIFT v0.5: csrc/waverider/sharc/fascia.asm (FASCIA's walk, ORGAN inside it) is written by
    scripts/gen_fascia_asm.py from dnfw.fascia.program and dnfw.organ.program: a program changed
    without regenerating it ships the old DSP code. Every line but the resolved jump targets."""
    import re
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import gen_fascia_asm as G

    def norm(ln):
        ln = re.sub(r"(JUMP|CALL) 0x[0-9a-f]+;\s*", r"\1 T; ", ln)
        # (v0.27: and Prog.call's own form, R12 = the return address, the guard's leaves in the walk)
        return re.sub(r"(I12|R12) = 0x[0-9a-f]+;\s*(// return address)", r"\1 = T; \2", ln)
    from dnfw.perc import asmopt
    import gen_smp_asm as GS
    for name, gen, on in (("fascia", G, asmopt.ON), ("smp", GS, asmopt.ON and asmopt.SMP)):
        text, file = gen.build(), (SHARC / f"{name}.asm").read_text()
        if on:                   # Fresh Eyes 3: the file is the text optimized, and says from which text and by which optimizer
            assert file.splitlines()[0] == asmopt.stamp(text), f"run scripts/gen_{name}_asm.py, then gen_waverider_sharc.py --assemble"
            assert asmopt.stamp(text + " ") != asmopt.stamp(text)
            continue
        want = [norm(ln) for ln in text.splitlines()]
        have = [norm(ln) for ln in file.splitlines()]
        assert have == want, f"run scripts/gen_{name}_asm.py, then gen_waverider_sharc.py --assemble"


def test_our_sources_avoid_dag1_m0_m3_in_memory_accesses():
    """No DM(..M0..M3..) access and no pre-modify read outside a DO loop (the two
    forms selas and selmap disagree on; docs/waverider-m5-dsp.md)."""
    import re
    for name in ("perc", "idle_load", "block_count", "entry_mark"):
        in_loop = False
        for line in (SHARC / f"{name}.asm").read_text().splitlines():
            code = line.split("//", 1)[0].strip().upper()
            if "DO " in code and "UNTIL" in code:
                in_loop = True
            assert not re.search(r"DM\s*\([^)]*\bM[0-3]\b", code), (name, line)
            # the one exception is the firmware's own return idiom, byte for byte
            # its `i12=dm(m7,i6)` (3b fe4d3f0e)
            if re.search(r"DM\s*\(\s*M\d+\s*,", code) and code != "I12 = DM(M7, I6);":
                assert in_loop, (name, line)
            if code.startswith(".WR5_LOOP_END"):
                in_loop = False


# -- the builder ------------------------------------------------------------------------------

def test_refuses_anything_but_stock(stock7):
    with pytest.raises(dsp.DspError):
        dsp.section7(stock7[:100] + bytes([stock7[100] ^ 1]) + stock7[101:])


def test_is_deterministic_and_walks(stock7, built):
    assert dsp.section7(stock7) == built
    w = bootstream.walk(built)
    assert w.complete and w.stopped_at == len(built)


def test_every_added_span_is_in_block_1s_free_tail_and_outside_every_stock_block(stock7):
    # Milestone 5c: M5's L1 block 2 silenced the instrument (docs/waverider-dsp-silence.md)
    stock_blocks = [b for b in bootstream.walk(stock7).blocks if b.count]
    for what, at, payload in dsp.spans():
        lo, hi = at - dsp.LOAD_ALIAS, at - dsp.LOAD_ALIAS + len(payload)
        assert 0x2DD52C <= lo and hi <= 0x2E8000, what          # above stock, below a 32 KB DM cache
        assert not (0x300000 <= lo < 0x320000), what            # nothing left in block 2
        for b in stock_blocks:
            assert not (b.target < at + len(payload) and at < b.target + b.count), what


def test_loaded_image_holds_our_bytes(built):
    for what, at, payload in dsp.spans():
        assert bootstream.read_span(built, at, len(payload)) == payload, what


def test_the_five_patches_and_nothing_else_in_the_stock_blocks(stock7, built):
    # (v0.59: the dead reverb core's drop rewrites one stock payload block; that is test_dead_reverb_core_dropped's.
    # Here the stream without it, whose stock blocks keep their offsets)
    if dsp.DEAD_REVERB:
        dsp.DEAD_REVERB = False
        try:
            built = dsp.section7(stock7)
        finally:
            dsp.DEAD_REVERB = True
    entry = bootstream.read_span(built, dsp.sw_to_load(dsp.ENTRY_SW), 8)
    assert entry == bytes.fromhex("3e06160000f60100")          # jump 0x16f600 (the block counter) ; nop
    # v0.13: the stock 8-entry lookup stays stock; its base pointer (sw 0x1c2958) moves to
    # a 16-entry copy with the same [-1] guard
    assert struct.unpack("<8I", bootstream.read_span(built, dsp.dm_to_load(dsp.LOOKUP_DM), 32)) == dsp.LOOKUP_STOCK
    n = dsp.MACHINE_TYPES                                        # 16 (v0.26: 17 with a type 16)
    lookup = struct.unpack(f"<{n + 1}I", bootstream.read_span(built, dsp.dm_to_load(dsp.LOOKUP16_DM - 4), 4 * n + 4))
    assert lookup[0] == struct.unpack("<I", bootstream.read_span(stock7, dsp.dm_to_load(dsp.LOOKUP_DM - 4), 4))[0] == 0
    from dnfw.perc import program as PP
    if PP.RIFT:   # RIFT: PERC's type (5) and the Monomachine's read FM Tone, as stock answers a type it lacks
        assert lookup[1:7] == (0, 1, 2, 3, 4, 0)
        assert all(lookup[1 + t] == 0 for t in dsp.MNM_TYPES)
    else:
        assert lookup[1:7] == (0, 1, 2, 3, 4, 5)
    # the sample machines (8..13) and the Monomachine's (6, 7, 14..) borrow PERC's engine
    # slot; nothing reads past slot 7
    assert dsp.SMP_ENGINE_SLOT == 5
    # v0.45: FASCIA (18) too (its program: dnfw.fascia.program, chained after smp.asm)
    assert all(lookup[1 + t] == 5 for t in (*dsp.SMP_TYPES, *(() if PP.RIFT else dsp.MNM_TYPES), *dsp.FASCIA_TYPES))
    # (2026-12-20, the auditor's F102: in RIFT a walk type out of the build, LIGATURE's 21 now, keeps the silent slot)
    from dnfw.fascia import machines as FMt
    assert all(v in (0, k) or (PP.RIFT and k >= FMt.TYPE and v == 5) for k, v in enumerate(lookup[1:])
               if k not in dsp.SMP_TYPES and k not in dsp.MNM_TYPES and k not in dsp.FASCIA_TYPES) and max(lookup) <= 7
    if PP.RIFT:
        assert all(lookup[1 + t] == 5 for t in range(FMt.TYPE, dsp.MACHINE_TYPES))
    assert bootstream.read_span(built, dsp.sw_to_load(dsp.LOOKUP_SITE_SW), 6) == dsp.objects()["lookup_ptr"]
    # the idle loop's back edge, jump (pc,-0x10) at sw 0xb88abb in L2, becomes JUMP 0x16f500
    site = dsp.l2_sw_to_load(dsp.IDLE_SITE_SW)
    assert bootstream.read_span(stock7, site, 6) == bytes.fromhex("3e07ff00f0ff")
    assert bootstream.read_span(built, site, 6) == bytes.fromhex("3e061600" "00f5")
    # the handler's call of the per-block routine: r4 = 0x268438 becomes JUMP 0x16f680
    call = dsp.sw_to_load(dsp.CALL_SITE_SW)
    assert bootstream.read_span(stock7, call, 6) == dsp.CALL_SITE_STOCK
    assert bootstream.read_span(built, call, 6) == dsp.objects()["emark_jump"]
    # the clamp min(R2, 4) stays stock: its R0 = 0x4 parcel pair at sw 0x1c294a
    clamp = dsp.sw_to_load(0x1C294A)
    assert bootstream.read_span(built, clamp, 4) == bootstream.read_span(stock7, clamp, 4) \
        == bytes.fromhex("800f0400")
    # the per-type setup table is not touched
    assert bootstream.read_span(built, 0x8052DB90, 24) == bootstream.read_span(stock7, 0x8052DB90, 24)
    # every stock block's payload differs from stock only at the two patches
    final = bootstream.walk(stock7).final
    head = built[:final.offset]
    diff = [k for k in range(final.offset) if head[k] != stock7[k]]
    entry_off = bootstream.spans(stock7, dsp.sw_to_load(dsp.ENTRY_SW), 8)[0][0]
    look_off = bootstream.spans(stock7, dsp.sw_to_load(dsp.LOOKUP_SITE_SW), 6)[0][0]
    idle_off = bootstream.spans(stock7, dsp.l2_sw_to_load(dsp.IDLE_SITE_SW), 6)[0][0]
    call_off = bootstream.spans(stock7, dsp.sw_to_load(dsp.CALL_SITE_SW), 6)[0][0]
    # v0.25: the driver's call of 0x1c9d3f becomes JUMP wr_pvmix (its two delay slots stay)
    pv = dsp.sw_to_load(dsp.PVMIX_SITE_SW)
    assert bootstream.read_span(stock7, pv, 18) == dsp.PVMIX_SITE_STOCK
    assert bootstream.read_span(built, pv, 18) == dsp.objects()["pvmix_jump"] + dsp.PVMIX_SITE_STOCK[6:]
    pv_off = bootstream.spans(stock7, pv, 6)[0][0]
    # RIFT v0.21: the stock reverb core's call becomes JUMP wr_mv (the master reverb; its delay slots stay)
    mv = dsp.l2_sw_to_load(dsp.MVERB_SITE_SW)
    assert bootstream.read_span(stock7, mv, 18) == dsp.MVERB_SITE_STOCK
    assert bootstream.read_span(built, mv, 18) == dsp.objects()["mverb_jump"] + dsp.MVERB_SITE_STOCK[6:]
    mv_off = bootstream.spans(stock7, mv, 6)[0][0]
    # RIFT v0.44: the per-track chain's MODIFY(I7, -16) becomes JUMP wr_rz (track routing; wr_rz performs it)
    rz = dsp.sw_to_load(dsp.ROUTE_SITE_SW)
    assert bootstream.read_span(stock7, rz, 6) == dsp.objects()["route_site_stock"]
    assert bootstream.read_span(built, rz, 6) == dsp.objects()["route_jump"]
    rz_off = bootstream.spans(stock7, rz, 6)[0][0]
    # RIFT 0.62-t3 (DN2 mk2's F28): the audio task's skip, IF NOT SZ JUMP (PC, 0xa), becomes IF NOT SZ JUMP wr_slip
    sl = dsp.sw_to_load(dsp.SLIP_SITE_SW)
    assert bootstream.read_span(stock7, sl, 6) == dsp.SLIP_SITE_STOCK
    assert bootstream.read_span(built, sl, 6) == dsp.objects()["slip_jump"]
    sl_off = bootstream.spans(stock7, sl, 6)[0][0]
    # 0.62-t14: the metronome player's call, CJUMP 0x1ca84e (DB), goes to metro.asm (its click into a buffer of its own)
    me = dsp.sw_to_load(dsp.METRO_SITE_SW)
    assert bootstream.read_span(stock7, me, 6) == dsp.METRO_SITE_STOCK
    assert bootstream.read_span(built, me, 6) == (dsp.METRO_SITE_NEW if dsp.METRO else dsp.METRO_SITE_STOCK)
    me_off = bootstream.spans(stock7, me, 6)[0][0]
    allowed = (set(range(sl_off, sl_off + 6)) | set(range(entry_off, entry_off + 8)) | set(range(look_off, look_off + 6))
               | set(range(idle_off, idle_off + 6)) | set(range(call_off, call_off + 6))
               | set(range(pv_off, pv_off + 6)) | set(range(mv_off, mv_off + 6))
               | set(range(rz_off, rz_off + 6)) | set(range(me_off, me_off + 6)))
    for site, stock_b, ours in dsp.fxrest_jumps() + dsp.chrest_jumps():      # 0.62-t15: the three send effects' calls; stock's track chain
        at = dsp.code_load(site)
        assert bootstream.read_span(stock7, at, 6) == stock_b and bootstream.read_span(built, at, 6) == ours != stock_b
        off = bootstream.spans(stock7, at, 6)[0][0]
        allowed |= set(range(off, off + 6))
    for _what, at, stock_b, ours in dsp.felt_patches():                      # 0.62-t20: the filters' two tables, their lengths, type 6's number
        n = len(stock_b)
        assert bootstream.read_span(stock7, at, n) == stock_b and bootstream.read_span(built, at, n) == ours != stock_b
        off = bootstream.spans(stock7, at, n)[0][0]
        allowed |= set(range(off, off + n))
    assert diff and set(diff) <= allowed


def test_ddr_spans_are_clear_of_the_stock_image_and_the_engine():
    from dnfw.md import core as MDK
    ddr = dsp.ddr_spans()
    # the Monomachine's scratch and state (zeros; v0.26: RESONATOR's and CZ's state and
    # tables went), PING's and PERC's tables (v0.27: SHFT's and GRAN's, GRAN's buffers went);
    # Waverider's wavetables went in v0.11. v0.26: the Machinedrum's shipped tables (the
    # host's pitch table, zpack) are not in the image: the ColdFire sends them at power-on.
    # v0.45: PING's tables went with PING
    from dnfw.perc import program as PP
    if PP.RIFT:   # RIFT: no PERC or Machinedrum tables, no P-I lines; (v0.57: FASCIA's sine over the link too)
        assert dsp.SHFT_TABLES_DDR not in [a for _, a, _ in ddr]
        lt = dsp.link_tables()
        off = dsp.SHFT_TABLES_DDR - dsp.LINK_TABLES_DDR
        assert lt[off:off + len(dsp._perc_sine())] == dsp._perc_sine()
        assert [a for _, a, _ in ddr] == [                       # (RIFT v0.44: PERC's exp2 and the DT2 reader's over the link)
                                          # (RIFT v0.49: FASCIA's, CONTOUR's, SPALL's and CONTACT's over the link)
                                          # (RIFT v0.16: ORGAN's over the link)
                                          # (RIFT v0.42: SILT's over the link)
                                          # (RIFT v0.41: LIGATURE's over the link)
                                          # (RIFT v0.43: JUNCTION's, in DIGIDRUM's place, over the link)
                                          *((dsp.PLATEAU_TABLES_DDR,) if __import__("dnfw.plateau.machines", fromlist=["x"]).ON_DSP else ()),
                                          # (RIFT v0.42: CHORUS's over the link)
                                          dsp.SMP_POOL_DDR, dsp.SMP_POOL_DDR + 8]
        sp = sorted((a, a + len(pl)) for _, a, pl in ddr)            # none overlaps another, all past the
        assert all(e <= a2 for (_a, e), (a2, _e) in zip(sp, sp[1:]))  # stock's DDR (its ceiling, 16 MB in)
        assert sp[0][0] >= dsp.DDR_FLOOR > 0x80530BE8
        idz = dsp.DSP_ID_DDR - ddr[-1][1] if dsp.DSP_ID else None   # (2026-12-20: zeros but the build's identity)
        last = ddr[-1][2] if idz is None else ddr[-1][2][:idz] + ddr[-1][2][idz + 32:]
        assert not any(last)
        assert struct.unpack_from("<II", ddr[-2][2]) == (0x31504D53, 0)
        l2 = {a: p for _, a, p in dsp.l2_spans()}
        assert dsp.MD_STATE_L2 not in l2 and dsp.MNM_DT_L2 not in l2
        assert not any(l2[dsp.MNM_SCRATCH_L2])            # the voice order's and FASCIA's bookkeeping
        return
        assert [a for _, a, _ in ddr] == [dsp.SHFT_TABLES_DDR,                      # v0.31: AMD's sine
                                          dsp.PERC_TABLES_DDR,
                                          dsp.SMP_TABLES_DDR,                       # v0.18: the DT2 reader's
                                          dsp.FSC_TABLES_DDR,                       # v0.45: FASCIA's
                                          dsp.MD_TABLES_DDR,
                                          dsp.MD_DELAY_DDR,                         # v0.32: P-I's lines, zeroed
                                          dsp.SMP_POOL_DDR, dsp.SMP_POOL_DDR + 8]   # v0.17: the MD's
        assert not any(ddr[-1][2])
        assert not any(ddr[4][2]) and not any(ddr[5][2])      # the MD's tables (the DSP fills them), P-I's lines
        assert dsp.MD_TABLES_DDR + len(ddr[4][2]) <= dsp.MD_DELAY_DDR
    # v0.32: the voices' working state in L2 (zeros), inside the room proven on units
    from dnfw.perc import live as PL
    L = PL.layout()
    l2 = {a: p for _, a, p in dsp.l2_spans()}
    assert L.md.state == dsp.MD_STATE_L2 and L.md.mnm.scratch == dsp.MNM_SCRATCH_L2
    assert L.md.delay == dsp.MD_DELAY_DDR                 # not state + 1 MB: L2 has no room for it
    assert not any(l2[dsp.MD_STATE_L2]) and len(l2[dsp.MD_STATE_L2]) == 16 * MDK.MD_STRIDE
    assert not any(l2[dsp.MNM_SCRATCH_L2]) and dsp.MD_STATE_L2 + 16 * MDK.MD_STRIDE <= dsp.MNM_SCRATCH_L2
    assert 0x20088400 <= dsp.MD_STATE_L2 and dsp.MNM_SCRATCH_L2 + dsp.MNM_SCRATCH_BYTES <= 0x200B0000
    # v0.43: the Monomachine render scratch in L1, after GRAN's state, inside the region (zeros
    # at boot: the region's tail is padding), its bookkeeping still in L2
    from dnfw.mnm import core as MNC
    m = L.md.mnm
    assert m.render == dsp.MNM_RENDER_DM and m.IN == dsp.MNM_RENDER_DM and m.scratch == dsp.MNM_SCRATCH_L2
    assert dsp.GRAN_STATE_DM + 16 * dsp.GRAN_STATE_STRIDE <= dsp.MNM_RENDER_DM
    assert MNC.RENDER_BYTES <= dsp.MNM_RENDER_BYTES and dsp.MNM_RENDER_DM + dsp.MNM_RENDER_BYTES <= dsp.REGION[1]
    assert all(dsp.MNM_RENDER_DM <= a < dsp.MNM_RENDER_DM + MNC.RENDER_BYTES
               for a in (m.IN, m.XB, m.YB, m.COEF, m.BUF, m.MIX, m.W1, m.W2, *m.W.values(), *m.DG.values()))
    tail = [(a, len(pl)) for _, a, pl in dsp.spans()]
    assert any(a <= dsp.dm_to_load(dsp.MNM_RENDER_DM) and dsp.dm_to_load(dsp.MNM_RENDER_DM + dsp.MNM_RENDER_BYTES) <= a + n
               for a, n in tail)
    # v0.17: the sample pool's directory begins with its magic, and holds nothing (the
    # +Drive's samples are loaded in; the test sounds are gone)
    assert struct.unpack_from("<II", ddr[-2][2]) == (0x31504D53, 0)
    # the stock stream loads DDR to 0x8052fbe0 and init writes up to 0x80530be8
    # (scripts/sharc_ddr_ceiling.py); ours start 16 MB in
    assert min(a for _, a, _ in ddr) >= dsp.DDR_FLOOR > 0x80530BE8


def test_perc_code_is_in_l2_above_the_stock_image_and_below_the_uncached_window(stock7, built):
    # scripts/sharc_l2_ceiling.py (2026-10-20, a fresh engine init and every stock machine):
    # nothing reads or writes L2 above the image's end, 0x2008823c
    # v0.13: the sample machines' code follows PERC's span
    spans = dsp.l2_spans()
    data = spans[2:]                             # v0.32: the voices' state, zeros, below the code
    spans = spans[:2]
    from dnfw.perc import program as PP
    perc_len = len(dsp.objects()["perc"]) + 128 if PP.RIFT else dsp.PERC_L2_SPAN   # RIFT: the head, then 128 B of NOPs
    assert [(at, len(pl)) for _, at, pl in spans] == [(dsp.PERC_L2_LOAD, perc_len),
                                                      (dsp.SMP_L2_LOAD, dsp.SMP_L2_SPAN)]
    assert dsp.PERC_L2_LOAD + perc_len <= dsp.SMP_L2_LOAD
    for _w, at, payload in data:
        if at == dsp.FSC_L2_LOAD:                # RIFT (SILT): fascia.asm in PERC's former room, after perc.asm
            assert dsp.PERC_L2_LOAD + perc_len <= at and at + len(payload) <= dsp.SMP_L2_LOAD
            continue
        if dsp.PARK and at == dsp.PARK_L2_LOAD:   # Fresh Eyes 2: park.asm and its state, under smp.asm, above fascia.asm
            assert dsp.FSC_L2_LOAD < at and at + len(payload) <= dsp.SMP_L2_LOAD
            assert bootstream.read_span(built, at, len(payload)) == payload
            continue
        assert dsp.L2_IMAGE_END + 0x10000 <= at and at + len(payload) <= dsp.PERC_L2_LOAD
        assert bootstream.read_span(built, at, len(payload)) == payload
    assert dsp.SMP_L2_LOAD == dsp.PERC_L2_LOAD + dsp.PERC_L2_SPAN
    for (what, at, payload), name in zip(spans, ("perc", "smp")):
        code = dsp.objects()[name]
        if name == "smp":                        # v0.25: wr_pvmix in the span's last 1 KB
            pv, room = dsp.pvmix_object(), dsp.PVMIX_L2_LOAD - at
            assert payload[room:room + len(pv)] == pv and not any(payload[room + len(pv):])
            assert len(payload) - room - len(pv) >= 64
            payload_code = payload[:room]
        else:
            payload_code = payload
        assert payload_code[:len(code)] == code and not any(payload_code[len(code):])
        assert len(payload_code) - len(code) >= 64
        assert dsp.L2_IMAGE_END + 0x10000 <= at and at + len(payload) <= dsp.L2_NOCACHE - 0x10000
        assert bootstream.read_span(built, at, len(payload)) == payload
    for b in bootstream.walk(stock7).blocks:
        if b.count and 0x20000000 <= b.target < 0x20100000:
            assert b.target + b.count <= dsp.L2_IMAGE_END
    assert dsp.PERC_SW == 0xBDA400 and dsp.l2_sw_to_load(dsp.PERC_SW) == dsp.PERC_L2_LOAD
    assert dsp.SMP_SW == 0xBF1800 and dsp.l2_sw_to_load(dsp.SMP_SW) == dsp.SMP_L2_LOAD


def test_the_region_is_written_end_to_end_and_code_is_nop_padded():
    from dnfw.glass import coldfire as _glc
    sp = dsp.spans()
    at = [a - dsp.LOAD_ALIAS for _, a, _ in sp]
    ends = [a - dsp.LOAD_ALIAS + len(p) for _, a, p in sp]
    assert at[0] == dsp.REGION[0] and ends[-1] == dsp.REGION[1]
    gaps = [(e, a) for e, a in zip(ends, at[1:]) if e != a]
    if _glc.ON:
        assert not gaps                                        # no unwritten gap
    else:                                                      # RIFT v0.46: the filters' room alone, after the tail's NOPs
        # (v0.48: up to the guard's LASTS words, loaded just below JUNCTION's METAL place)
        # (0.62-t20: FELT's code, tables and words stand in the middle of it)
        assert len(gaps) == 1 + dsp.FELT and gaps[-1][1] == dsp.GUARD_LASTS_DM and gaps[0][0] > dsp.PING_CODE_DM
        assert not dsp.FELT or (gaps[0][1], gaps[1][0]) == (dsp.FELT_CODE_DM, dsp.FELT_END_DM)
    obj = dsp.objects()
    code_spans = [x for x in sp if "asm" in x[0]]
    want = (obj["idle_load"], obj["block_count"], obj["entry_mark"], obj["page_slip"], obj["ping"], *((obj["a2f"],) if _glc.ON else ()),
            *((obj["felt"],) if dsp.FELT else ()))
    assert len(code_spans) == len(want)    # (0.62-t3: page_slip, DN2 mk2's F28) (the type lookup is data, not code; v0.26: RESONATOR, CZ gone; v0.27: GRAN; RIFT v0.45: a2f; v0.46: a2f out)
    # v0.11: Waverider's reader, loop and osc 2 are gone (their room is zeros); PERC is in L2
    for (what, _, payload), code in zip(code_spans, want):
        assert payload[:len(code)] == code
        assert len(payload) - len(code) >= 64 and not any(payload[len(code):]), what


def test_the_idle_only_stream_is_stock_but_the_stub(stock7):
    """section7_idle_only: the stock engine with the idle stub and nothing of Waverider."""
    built = dsp.section7_idle_only(stock7)
    w = bootstream.walk(built)
    assert w.complete and w.stopped_at == len(built)
    site = dsp.l2_sw_to_load(dsp.IDLE_SITE_SW)
    assert bootstream.read_span(built, site, 6) == bytes.fromhex("3e061600" "00f5")
    # idle-only: the handler's call of the per-block routine stays stock
    assert bootstream.read_span(built, dsp.sw_to_load(dsp.CALL_SITE_SW), 6) == dsp.CALL_SITE_STOCK
    code = dsp.objects()["idle_load"]
    assert bootstream.read_span(built, dsp.dm_to_load(dsp.IDLE_DM), len(code)) == code
    assert bootstream.read_span(built, dsp.dm_to_load(dsp.IDLE_STATE_DM), 0x20) == bytes(0x20)
    # none of Waverider: the entry and the lookup stay stock
    assert bootstream.read_span(built, dsp.sw_to_load(dsp.ENTRY_SW), 8) == dsp.ENTRY_STOCK
    lookup = struct.unpack("<8I", bootstream.read_span(built, dsp.dm_to_load(dsp.LOOKUP_DM), 32))
    assert lookup == dsp.LOOKUP_STOCK
    final = bootstream.walk(stock7).final
    diff = [k for k in range(final.offset) if built[k] != stock7[k]]
    idle_off = bootstream.spans(stock7, site, 6)[0][0]
    assert diff and set(diff) <= set(range(idle_off, idle_off + 6))


def test_the_idle_stub_is_placed_and_returns_where_its_source_says():
    """idle_load.asm: its skip lands on wr_idle_out, it returns to the idle loop's top,
    and its variables sit in the state block's free tail, clear of the render loop's."""
    spec = json.loads((SHARC / "idle_load.json").read_text(encoding="utf-8"))
    assert int(spec["load_sw"], 16) == dsp.IDLE_SW == 0x16F500
    be = bytes.fromhex(spec["object_parcels_be"])
    offs = spec["instruction_offsets"]
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / "idle_load.asm").read_text().splitlines()]
    src = [c for c in src if c and not c.startswith(".") and not c.endswith(":")]
    at = {c: dsp.IDLE_SW + o // 2 for c, o in zip(src, offs)}
    assert at["R8 = DM(0x2de100);"] == 0x16F57B                   # wr_idle_out.
    assert at["R8 = DM(0x2de10c);"] == 0x16F55A                   # wr_idle_after.
    assert be[offs[src.index("IF GE JUMP 0x16f53d;")]:][:6].hex() == "06220016f53d"
    assert at["R11 = DM(0x2de13c);"] == 0x16F53D                  # wr_idle_busy.
    assert be[offs[-1]:].hex() == "063e00b88aab" and dsp.IDLE_RETURN_SW == 0xB88AAB
    # its DM: 0x2de100..0x2de13f, inside the state block, after PERC's scratch, before PERC's state
    from dnfw.perc import machines as PM
    assert dsp.PERC_SCRATCH_DM + 4 * len(PM.SC_WORDS) <= dsp.IDLE_STATE_DM
    assert dsp.IDLE_STATE_DM + dsp.IDLE_STATE_BYTES <= dsp.STATE_DM + dsp.STATE_BYTES == dsp.PERC_STATE_DM
    stores = {c for c in src if c.startswith("DM(")}
    assert stores <= {"DM(0x2de100) = R8;", "DM(0x2de104) = R9;", "DM(0x2de108) = R10;", "DM(0x2de134) = R11;",
                      "DM(0x2de114) = R9;", "DM(0x2de10c) = R8;", "DM(0x2de110) = R9;",
                      "DM(0x2de128) = R9;", "DM(0x2de12c) = R9;",
                      "DM(0x2c49d4) = R9;", "DM(0x2c59d4) = R9;", "DM(0x2c49dc) = R9;", "DM(0x2c59dc) = R9;",
                      "DM(0x2c49e0) = R9;", "DM(0x2c59e0) = R9;"}


def test_the_block_counter_goes_on_to_perc():
    spec = json.loads((SHARC / "block_count.json").read_text(encoding="utf-8"))
    assert int(spec["load_sw"], 16) == dsp.COUNT_SW == 0x16F600
    be = bytes.fromhex(spec["object_parcels_be"])
    assert be[spec["instruction_offsets"][-1]:].hex() == "063e00bda400"   # JUMP 0xbda400, PERC in L2 (v0.11; RIFT v0.15: 16 KB lower; RIFT v0.41: in mverb's room)
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / "block_count.asm").read_text().splitlines()]
    stores = {c for c in src if c.startswith("DM(")}
    assert stores == {"DM(0x2de11c) = R8;", "DM(0x2de120) = R9;", "DM(0x2de118) = R8;",
                      "DM(0x2c49d8) = R8;", "DM(0x2c59d8) = R8;", "DM(0x2de124) = R8;"}
    assert dsp.IDLE_STATE_DM + dsp.IDLE_STATE_BYTES >= 0x2DE124 and dsp.IDLE_STATE_DM + dsp.IDLE_STATE_BYTES <= dsp.PERC_STATE_DM


def test_the_entry_mark_does_the_displaced_load_and_returns_to_the_call():
    spec = json.loads((SHARC / "entry_mark.json").read_text(encoding="utf-8"))
    assert int(spec["load_sw"], 16) == dsp.EMARK_SW == 0x16F680
    be = bytes.fromhex(spec["object_parcels_be"])
    offs = spec["instruction_offsets"]
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / "entry_mark.asm").read_text().splitlines()]
    if dsp.PARK:
        # Fresh Eyes 2 (DN2 mk2's F48): entry_mark jumps on to park.asm, which does the displaced load and jumps back to the cjump
        assert f"JUMP {dsp.PARK_SW:#x};" in src and len(be) - offs[-1] == 6
        park = json.loads((SHARC / "park.json").read_text(encoding="utf-8"))
        assert int(park["load_sw"], 16) == dsp.PARK_SW
        pbe = bytes.fromhex(park["object_parcels_be"])
        po = park["instruction_offsets"]
        assert pbe[po[-1]:].hex() == "063e001c9fbc"                 # JUMP 0x1c9fbc, the cjump
        assert sharc_object.load_bytes(pbe[po[-2]:po[-1]]) == dsp.CALL_SITE_STOCK  # r4 = 0x268438, as stock
    else:
        assert be[offs[-1]:].hex() == "063e001c9fbc"                # JUMP 0x1c9fbc, the cjump
        assert sharc_object.load_bytes(be[offs[-2]:offs[-1]]) == dsp.CALL_SITE_STOCK  # r4 = 0x268438, as stock
    assert {c for c in src if c.startswith("DM(")} == {"DM(0x2de138) = R9;", "DM(0x2de13c) = R9;"}
    assert dsp.IDLE_STATE_DM + dsp.IDLE_STATE_BYTES >= 0x2DE140


def test_park_saves_what_it_writes_and_writes_only_its_state_and_the_frame_words():
    # Fresh Eyes 2 (DN2 mk2's F48): R4 (the displaced load) aside, every register park.asm writes is saved first and
    # restored; its stores go to its own L2 state or, through I0 (R12, the frame source), to the frame's machine words
    # 37..44; it sits between fascia.asm's end and smp.asm, and the image carries it
    import re
    if not dsp.PARK:
        return
    lines = _code_lines("park")
    saved = {m.group(1) for ln in lines for m in [re.match(r"DM\(0x[0-9a-f]+\) = (R\d+);", ln)] if m}
    written = {m.group(1) for ln in lines for m in [re.match(r"([RFI]\d+) =", ln)] if m}
    written = {("R" + w[1:]) if w[0] == "F" else w for w in written} - {"R4"}
    assert written - {"I0", "I4"} <= saved and {"I0", "I4"} <= written
    assert not any(re.match(r"[RF]12 =", ln) for ln in lines)
    # each is restored from the word it was saved to, after the last of the work
    out = (SHARC / "park.asm").read_text().split("wr_pa_out.:")[1]
    for reg in saved - {"R0"}:
        at = next(m.group(1) for ln in lines for m in [re.match(rf"DM\((0x[0-9a-f]+)\) = {reg};", ln)] if m)
        assert f"{reg} = DM({at});" in out, reg
    lo, hi = dsp.PARK_STATE_L2, dsp.PARK_STATE_L2 + dsp.PARK_STATE_SPAN
    for ln in lines:
        m = re.match(r"DM\((0x[0-9a-f]+)\) =", ln)
        if m:
            assert lo <= int(m.group(1), 16) < hi, ln
    # its stores through a pointer, all of them: the frame's machine word (I0, offset 0); through I4 its own state's words
    # and stock's copy of the last frame; FM TONE's four phases, from the voice + 0xdc. Where the pointers go is checked
    # on the DSP by the runner's park scene (every word it changes)
    ptr = sorted({(m.group(2), int(m.group(1))) for ln in lines for m in [re.match(r"DM\((-?\d+), (I\d+)\) =", ln)] if m})
    phases = [("I0", k) for k in (-50, -17, 16, 49)] if dsp.PARK_PHASE else []
    assert ptr == sorted([("I0", 0), *phases, *(("I4", k) for k in range(4 if dsp.PARK_PHASE else 1))])
    fsc = len(dsp.objects()["fascia"])
    assert dsp.FSC_L2_LOAD + fsc + 256 <= dsp.PARK_L2_LOAD and dsp.PARK_STATE_L2 + dsp.PARK_STATE_SPAN <= dsp.SMP_L2_LOAD
    spans = {what: (at, len(payload)) for what, at, payload in dsp.l2_spans()}
    mine = [v for k, v in spans.items() if k.startswith("park.asm")]
    assert mine == [(dsp.PARK_L2_LOAD, dsp.PARK_ROOM + dsp.PARK_STATE_SPAN)]
    for what, (at, n) in spans.items():                 # nothing else of ours in L2 overlaps it
        if not what.startswith("park.asm"):
            assert at + n <= dsp.PARK_L2_LOAD or at >= dsp.PARK_L2_LOAD + dsp.PARK_ROOM + dsp.PARK_STATE_SPAN, what


def test_park_off_word_parks_nothing_and_clears_every_count():
    # the run-time switch (dsp.PARK_SWITCH): with the off word set the code reaches the mask's store with R13 = 0 and
    # every AGE word written, before any voice's own code
    if not (dsp.PARK and dsp.PARK_SWITCH):
        return
    text = (SHARC / "park.asm").read_text()
    off = dsp.PARK_STATE_L2 + 20
    a = text.index(f"R0 = DM({off:#x});")
    b = text.index("wr_pa_on.:")
    body = text[a:b]
    assert "R13 = 0x0;" in body and body.count(") = R13;") == 16 and "wr_pa_voice.:" not in body
    assert text.index("wr_pa_voice.:") > b and "wr_pa_store.:" in text


def _code_lines(name):
    lines = [ln.split("//", 1)[0].strip() for ln in (SHARC / f"{name}.asm").read_text().splitlines()]
    return [ln for ln in lines if ln and not ln.startswith(".") and not ln.endswith(":")]


@pytest.mark.parametrize("name,nxt", [("smp", "SMEAR_SW"), ("smear", "FSC_SW"), ("fascia", "PING_SW")])   # RIFT v0.16: smp -> SMEAR -> FASCIA
def test_smp_hands_on_to_ping_and_writes_only_saved_registers(name, nxt):
    # v0.13: PERC -> the sample machines -> (v0.26) PING, whose tail restores what PERC saved;
    # v0.45: the sample machines -> FASCIA (type 18) -> PING's tail
    lines = _code_lines(name)
    assert f"JUMP {getattr(dsp, nxt):#x};" in lines
    import re
    # the pointers a program post-modifies, by their L registers: stock may have left a circular buffer in one. smear.asm's three; since 2026-12-29
    # smp.asm's two (read_block); none of fascia.asm's
    own_l = {"smear": ("L0", "L3", "L5"), "smp": ("L0", "L3")}.get(name, ())
    for ln in lines:
        m = re.match(r"(I|M|L|B)(\d+) =", ln)
        if m:
            # v0.18: I0 (the DT2 decimator's coefficients), I3 (its interpolator's row) and I5
            # (its state): saved by PERC; used only pre-modified, DM(k, In), which no circular
            # buffer (L) touches
            assert f"{m.group(1)}{m.group(2)}" in ("I0", "I1", "I2", "I3", "I4", "I5", "I12") or (
                f"{m.group(1)}{m.group(2)}" in own_l), ln   # RIFT v0.16: made 0, given back
        assert not re.search(r"\b(R1[6-9]|R[2-9]\d|F1[6-9]|USTAT|MODE1|MODE2|LCNTR)\b", ln), ln
        m = re.search(r"DM\(I([035]), M", ln)
        assert not m or f"L{m.group(1)}" in own_l, ln
    # RIFT v0.45: FASCIA's tail CALLs a2f.asm (ANALOG 2's filters, which RTS back), once; nothing else calls
    calls = [ln for ln in lines if re.search(r"\bCALL\b|\bDO\b|\bRTS\b", ln)]
    from dnfw.glass import coldfire as _glc
    assert calls == ([f"CALL {dsp.A2F_SW:#x};"] if name == "fascia" and _glc.ON else []), calls   # RIFT v0.46: none with the filters out
    if own_l:                               # every L it zeroes, saved first and given back before the JUMP on
        first = min(i for i, ln in enumerate(lines) if re.search(r"DM\(I[035], M", ln))
        for r in own_l:
            sv = [i for i, ln in enumerate(lines) if re.match(rf"DM\(0x[0-9a-f]+\) = {r};", ln)]
            z = [i for i, ln in enumerate(lines) if ln == f"{r} = 0;"]
            back = [i for i, ln in enumerate(lines) if re.match(rf"{r} = DM\(0x[0-9a-f]+\);", ln)]
            jmp = lines.index(f"JUMP {getattr(dsp, nxt):#x};")
            assert sv and z and back and sv[0] < z[0] < first and z[0] < back[-1] < jmp
            assert [ln for ln in lines if re.match(rf"{r} =", ln)] == [f"{r} = 0;", lines[back[-1]]]


def test_perc_saves_what_ping_restores_and_hands_on_to_resonator():
    lines = _code_lines("perc")
    regs = [f"R{k}" for k in range(16)] + ["I0", "I1", "I2", "I3", "I4", "I5", "I12", "M0", "M1", "M2", "M3", "M4"]
    assert lines[:len(regs)] == [f"DM({0x2DDE00 + 4 * k:#x}) = {r};" for k, r in enumerate(regs)]
    assert f"JUMP {dsp.SMP_SW:#x};" in lines
    # only the registers saved there are written (and no M, L, B or DAG2 other than I12)
    import re
    for ln in lines:
        m = re.match(r"(I|M|L|B)(\d+) =", ln)
        if m:
            # v0.17: I3 (a slot's Machinedrum words) and I5 (a machine's output), both saved
            # (v0.24: and I0, the P-I machines', saved with the rest)
            assert f"{m.group(1)}{m.group(2)}" in ("I0", "I1", "I2", "I3", "I4", "I5", "I12"), ln
    assert not any(re.search(r"\bCALL\b|\bDO\b|\bRTS\b", ln) for ln in lines)


def test_no_source_is_left_with_its_branch_targets_unresolved():
    # v0.28: ping.asm regenerated without scripts/sharc_resolve_jumps.py assembled with
    # JUMP 0x0 throughout (the SHARC runner caught it); every shipped source is resolved
    import re
    for name in ("perc", "smp", "ping", "block_count", "pvmix", "entry_mark", "idle_load"):
        src = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
        assert not re.search(r"JUMP\s+0x0;|=\s*0x0;\s*// return address", src), name


def test_every_branch_to_a_label_lands_inside_its_own_code():
    # v0.28: the sample span grew, pvmix moved, and its jumps still named the old place
    # (the gate's runner caught it): a `JUMP 0x.. // -> label.` lands in its own object
    import json
    import re
    for name in ("perc", "smp", "ping", "pvmix", "block_count"):
        spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
        lo = int(spec["load_sw"], 16) if isinstance(spec["load_sw"], str) else spec["load_sw"]
        hi = lo + len(bytes.fromhex(spec["object_parcels_be"])) // 2
        src = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
        for m in re.finditer(r"JUMP\s+(0x[0-9a-fA-F]+);\s*//\s*->\s*\w+\.", src):
            assert lo <= int(m.group(1), 16) < hi, (name, m.group(0))


def test_the_voice_order_lives_in_the_monomachine_scratch_tail():
    # v0.29: the slots' keys, costs and order (dnfw.perc.program) in the Monomachine
    # scratch's free tail, past what dnfw.mnm.core uses, inside the scratch span
    from dnfw.perc import program as PP
    from dnfw.perc import live as PL
    L = PL.layout()
    assert PP.MNM_SCRATCH == dsp.MNM_SCRATCH_L2 == L.md.mnm.scratch
    used = max(L.md.mnm.DG.values()) + 4
    assert used <= PP.MNM_SCRATCH + PP.MNM_KEYS_OFF
    assert PP.MNM_SCRATCH + PP.SMP_I + 4 <= dsp.MNM_SCRATCH_L2 + dsp.MNM_SCRATCH_BYTES


def test_every_table_perc_reads_is_loaded_by_a_span():
    """v0.31: v0.28 dropped SHFT's tables, and with them the sine PERC's amp modulation
    reads (L.sin): AMD then read whatever the DDR held, and on the instrument any AMD above
    0 silenced everything until a reboot. Every table PERC's program reads must lie inside
    a span the image loads, byte for byte the model's."""
    from dnfw.perc import live as PL, machines as PM
    from dnfw.shft import live as SL
    L = PL.layout()
    spans = [(a, a + len(b), b) for _, a, b in dsp.ddr_spans()]
    # (v0.57: the sine comes over the link, read once the link's tables are in: those count as loaded too)
    spans.append((dsp.LINK_TABLES_DDR, dsp.LINK_TABLES_DDR + len(dsp.link_tables()), dsp.link_tables()))

    def loaded(lo, data):
        for a, z, b in spans:
            if a <= lo and lo + len(data) <= z:
                return b[lo - a:lo - a + len(data)] == data
        return False
    sdata, at = SL.tables_bytes()
    assert loaded(L.sin, sdata[at["sin"]:at["pow2"]]), "PERC's sine (AMD) is not loaded"
    from dnfw.perc import program as PP
    pdata, at_ = PM.tables_bytes()
    if PP.RIFT:   # RIFT v0.41: only the exp2 table the sample machines read is shipped (no PERC voice reads tan)
        pdata = pdata[:at_["tan"]]
        # RIFT v0.44: over the link (the sample voices wait for READY), where PERC's layout reads it
        o_ = L.tables - dsp.LINK_TABLES_DDR
        assert dsp.link_tables()[o_:o_ + len(pdata)] == pdata, "PERC's tables are not sent over the link"
        return
    assert loaded(L.tables, pdata), "PERC's tables are not loaded"


def test_v037_the_recorders_main_tap_is_one_place():
    """the tap pvmix fills and the recorder's MAIN reads: one address, in the DSP's map,
    in proven L2, past the DPRO tables' room"""
    from dnfw.sampler import machines as SM
    from dnfw.waverider import dsp
    assert SM.MAIN_TAP == dsp.MAIN_TAP_L2 == dsp.MNM_DT_L2 + dsp.MNM_DT_BYTES
    assert 0x20088400 <= dsp.MAIN_TAP_L2 and dsp.MAIN_TAP_L2 + dsp.MAIN_TAP_BYTES <= 0x200B0000


def test_rift_link_tables():
    """RIFT v0.16: ORGAN's and SMEAR's tables (v0.16: THOLET's too) come over the sample link (the DSP image's
    1 MiB): in the pool's table area, below READY, each where its program reads it"""
    from dnfw.sampler import machines as SM
    data = dsp.link_tables()
    from dnfw.smear import live as SL
    from dnfw.smear import ddr as SD
    # RIFT v0.26: without the FFT vocoder, its quarter sine and pairs are not sent
    # RIFT v0.41: LIGATURE's and STRATA's after SMEAR's voice tables, where the vocoder's would be
    assert not SL.VOC_ON
    from dnfw.ligature import program as LGP_
    from dnfw.strata import program as STP_
    # RIFT v0.42: SILT's and CHORUS's after STRATA's
    from dnfw.silt import ddr as SLD_
    from dnfw.chorus import ddr as CHD_
    from dnfw.ligature import machines as LGM_    # (2026-12-20: LIGATURE's tables sent only while it is in the build)
    lig_t = ((dsp.LIG_TABLES_DDR, LGP_.tables_bytes()),) if LGM_.ON_DSP else ()
    for at_, tb in (*lig_t, (dsp.STRATA_TABLES_DDR, STP_.tables_bytes()),
                    *(((dsp.SILT_TABLES_DDR, SLD_.tables_bytes()),) if dsp._slt_types.SILT_V1 else ()),
                    (dsp.CHORUS_TABLES_DDR, CHD_.tables_bytes())):
        o_ = at_ - dsp.LINK_TABLES_DDR
        assert data[o_:o_ + len(tb)] == tb and not any(a == at_ for _, a, _ in dsp.ddr_spans())
    assert dsp.STRATA_TABLES_DDR + len(STP_.tables_bytes()) <= dsp.SILT_TABLES_DDR
    assert dsp.SILT_TABLES_DDR + len(SLD_.tables_bytes()) <= dsp.CHORUS_TABLES_DDR
    # RIFT v0.43: JUNCTION's after CHORUS's
    from dnfw.junction import program as JNP_
    o_ = dsp.JUNCTION_TABLES_DDR - dsp.LINK_TABLES_DDR
    assert data[o_:o_ + len(JNP_.tables_bytes())] == JNP_.tables_bytes()
    assert dsp.CHORUS_TABLES_DDR + len(CHD_.tables_bytes()) <= dsp.JUNCTION_TABLES_DDR
    # RIFT v0.44: the sample machines' after JUNCTION's: PERC's exp2 (its tan's room kept, never sent), the DT2 reader's
    assert dsp.JUNCTION_TABLES_DDR + len(JNP_.tables_bytes()) <= dsp.PERC_TABLES_DDR
    from dnfw.perc import machines as PM_
    pd_, pat_ = PM_.tables_bytes()
    assert dsp.PERC_TABLES_DDR + len(pd_) <= dsp.SMP_TABLES_DDR
    for at_, tb in ((dsp.PERC_TABLES_DDR, pd_[:pat_["tan"]]), (dsp.SMP_TABLES_DDR, dsp._smp_tables())):
        o_ = at_ - dsp.LINK_TABLES_DDR
        assert data[o_:o_ + len(tb)] == tb and not any(a == at_ for _, a, _ in dsp.ddr_spans())
    from dnfw.sampler import live as SLV_
    assert SLV_.layout().T["exp2"] == dsp.PERC_TABLES_DDR and SLV_.layout().T["poly"] == dsp.SMP_TABLES_L2   # RIFT v0.49: read from L2 (copied from SMP_TABLES_DDR)
    # RIFT v0.49: FASCIA's, CONTOUR's, SPALL's and CONTACT's after the sample machines', in that order
    tail = ((dsp.FSC_TABLES_DDR, dsp._fsc_tables()), (dsp.CONTOUR_TABLES_DDR, dsp._ctr_tables()),
            (dsp.SPALL_TABLES_DDR, dsp._spl_tables()), *(((dsp.CONTACT_TABLES_DDR, dsp._cnt_tables()),) if dsp._cnt_types.ON_DSP else ()),
            (dsp.SHFT_TABLES_DDR, dsp._perc_sine()),      # stabilization (v0.57): the walk's sine, out of the image
            *(() if dsp._slt_types.SILT_V1 else ((dsp.SILT2_TABLES_DDR, dsp._silt2_tables()),)))   # SILT 2's, after it; SILT 1's not sent
    end = dsp.SMP_TABLES_DDR + len(dsp._smp_tables())
    for at_, tb in tail:
        assert at_ >= end
        o_ = at_ - dsp.LINK_TABLES_DDR
        assert data[o_:o_ + len(tb)] == tb and not any(a == at_ for _, a, _ in dsp.ddr_spans())
        end = at_ + len(tb)
    assert len(data) == ((end - dsp.LINK_TABLES_DDR + 63) & ~63)
    voff = dsp.SMEAR_VTABLES_DDR - dsp.LINK_TABLES_DDR
    assert data[voff:voff + len(SD.table_bytes("vtables"))] == SD.table_bytes("vtables")
    assert dsp.LINK_TABLES_DDR + len(data) <= dsp.LINK_READY_DDR
    assert dsp.LINK_TABLES_DDR + SM.TABLE_ROOM - 512 >= dsp.LINK_TABLES_DDR + len(data)
    from dnfw.organ import program as OP
    off = dsp.ORGAN_TABLES_DDR - dsp.LINK_TABLES_DDR
    assert data[off:off + len(OP.tables_bytes())] == OP.tables_bytes()
    assert not any(a == dsp.ORGAN_TABLES_DDR for _, a, _ in dsp.ddr_spans())


def test_v048_the_guards_last_samples_load_as_zeros():
    """RIFT v0.48: perc.guard.LASTS (16 words, the fade's last samples) is dsp.GUARD_LASTS_DM, inside a span the
    image loads as zeros, below JUNCTION's METAL place"""
    from dnfw.perc import guard as G
    assert G.LASTS == dsp.GUARD_LASTS_DM and dsp.GUARD_LASTS_DM + 64 <= dsp.JUNCTION_METAL_L1
    # RIFT v0.54 (REVIEW-v0.54 §6): AT, RUN and STRIKE fill the span to its last word
    assert G.AT == G.LASTS + 0x40 and G.RUN == G.LASTS + 0x80 and G.STRIKE + 0x40 == dsp.JUNCTION_METAL_L1
    span = [(a - dsp.LOAD_ALIAS, p) for _, a, p in dsp.spans() if a - dsp.LOAD_ALIAS <= G.LASTS < a - dsp.LOAD_ALIAS + len(p)]
    assert len(span) == 1
    a, p = span[0]
    assert not any(p[G.LASTS - a:G.LASTS - a + 64])
    # (the review's G-B1, G-B4: AT and RUN after it, in the same zero span, below METAL)
    assert G.AT == G.LASTS + 64 and G.RUN == G.AT + 64 and G.RUN + 64 <= a + len(p) <= dsp.JUNCTION_METAL_L1
    assert not any(p[G.AT - a:G.RUN - a + 64])
    assert G.BLOCKS == dsp.BLOCKS_DM


def test_v049_nothing_else_in_the_l2_table_span():
    """RIFT v0.49 (its review's 2M-C1): the DT2 reader's table and its flag (dsp.SMP_TABLES_L2 .. + the table + 4) lie
    in the Monomachine scratch's head; every RIFT word laid out in that scratch is past them"""
    from dnfw.perc import program as PP
    from dnfw.fascia import program as FP
    from dnfw.sampler import program as SP
    end = dsp.SMP_TABLES_L2 + len(SP.tables_bytes()) + 4
    assert dsp.SMP_TABLES_L2 == dsp.MNM_SCRATCH_L2 and end <= dsp.SMP_TABLES_L2_END
    offs = [v for k, v in vars(PP).items() if k.endswith("_OFF") and isinstance(v, int)] + [FP.MISC_OFF]
    assert offs and all(dsp.MNM_SCRATCH_L2 + o >= end for o in offs), sorted(hex(o) for o in offs)
    # 2026-12-16 (FASCIA lean, L2_TABLES; the Stability Auditor's report 32): FASCIA's table copy and its flag lie
    # after the DT2 reader's, inside the same span, and before every RIFT word
    fend = FP.l2_tables_flag() + 4
    assert end <= dsp.FSC_TABLES_L2 < fend <= dsp.SMP_TABLES_L2_END
    assert all(dsp.MNM_SCRATCH_L2 + o >= fend for o in offs), sorted(hex(o) for o in offs)


# -- v0.59: stock's dead reverb core dropped (the Stability Auditor's seventeenth report) -------------------------

def test_dead_reverb_core_dropped(stock7, built):
    """the four functions' entries are traps (JUMP (PC, 0)) and the rest of them zero; every other loaded byte is the
    image without the drop's; the stream is at least 3,800 bytes shorter"""
    assert dsp.DEAD_REVERB
    ends = {0x200054B6, 0x20006776}                  # the two zones' ends: a trap there too (REVIEW-v0.59 D-C1)
    for lo, hi in dsp.DEAD_REVERB_FUNCS:
        got = bootstream.read_span(built, lo, hi - lo)
        assert got[:6] == dsp.DEAD_TRAP
        if hi in ends:
            assert got[-6:] == dsp.DEAD_TRAP
            got = got[:-6]
        assert got[6:] == bytes(len(got) - 6)
    dsp.DEAD_REVERB = False
    try:
        kept = dsp.section7(stock7)
    finally:
        dsp.DEAD_REVERB = True
    assert len(kept) - len(built) >= 3_800
    lo0, hi0 = dsp.DEAD_REVERB_FUNCS[0][0] - 0x400, dsp.DEAD_REVERB_FUNCS[-1][1] + 0x400
    a, b = bootstream.read_span(kept, lo0, hi0 - lo0), bootstream.read_span(built, lo0, hi0 - lo0)
    for i in range(hi0 - lo0):
        if not any(lo <= lo0 + i < hi for lo, hi in dsp.DEAD_REVERB_FUNCS):
            assert a[i] == b[i], hex(lo0 + i)


def test_dead_reverb_core_has_no_caller_but_the_patched_site(stock7):
    """the one operand in the stock code naming the core (sw 0xb82d1a) is the call MVERB_SITE_SW replaces"""
    import re
    # (REVIEW-v0.59 D-C1: all four entries, each operand's place: the core's one outside reference is the patched
    # call; the helpers' are inside the dropped functions)
    for sw, n in ((0xB82D1A, 1), (0xB829F0, 1), (0xB82A17, 8), (0xB82C39, 2)):
        pat = bytes([sw >> 16, 0, sw & 0xFF, (sw >> 8) & 0xFF])
        at = [m.start() for m in re.finditer(re.escape(pat), stock7)]
        assert len(at) == n, (hex(sw), len(at))


def test_dsp_id_in_the_image():
    """2026-12-20: the build's identity (dsp.DSP_ID) is in the image at DSP_ID_DDR, in the directory page's free words
    (after LIBID's, before the command area), and cpage gives link.c exactly its sums"""
    from dnfw.waverider import dsp, cpage
    if not dsp.DSP_ID:
        return
    sp = [x for x in dsp.ddr_spans() if x[1] <= dsp.DSP_ID_DDR and dsp.DSP_ID_DDR + 32 <= x[1] + len(x[2])]
    assert len(sp) == 1
    o = dsp.DSP_ID_DDR - sp[0][1]
    assert [int.from_bytes(sp[0][2][o + 4 * k:o + 4 * k + 4], "little") for k in range(8)] == dsp.dsp_id_words()
    x = y = 0
    for w in dsp.dsp_id_words():
        x = (x + w) & 0xFFFFFFFF
        y = (y + x) & 0xFFFFFFFF
    assert (x, y) == dsp.dsp_id_sums()


def test_every_gate_step_is_one_the_runner_runs():
    """2026-12-22 (DN2 mk2's warning: its `frame` step was asked for beside another, never ran, and the part passed): every step the gate asks the
    SHARC runner for has its place in the runner's own source, so a part of several cannot drop one without a word"""
    import pathlib
    import re
    import sys
    root = pathlib.Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root / "scripts"))
    import gate_sharc as GS
    src = (root / "scripts/sharc_waverider_m5.py").read_text(encoding="utf-8")
    runs = set(re.findall(r'"(\w+)" in steps', src)) | set(re.findall(r'\(\(?"(\w+)", "', src))
    asked = {s for p in GS.parts() for s in p}
    assert len(asked) > 60 and not asked - runs, sorted(asked - runs)
    assert "no_such_step" not in runs


def test_t15_the_send_effects_calls_and_their_wrapper(stock7):
    """fxrest.asm: at stock's three calls (their bytes checked), in L2 clear of everything, its records as it loads, every
    register but the C runtime's scratch saved, every effect jumped to with its arguments"""
    from dnfw.waverider import dsp, fxrest as FX
    jumps = dsp.fxrest_jumps()
    assert [j[0] for j in jumps] == [0x1C1BE1, 0x1C1C58, 0x1C1D11]
    for (_site, sj, ours), e in zip(jumps, FX.EFFECTS):
        assert len(sj) == len(ours) == 6 and sj != ours
    out = dsp.section7(stock7)
    for site, sj, ours in jumps:
        assert bootstream.read_span(stock7, dsp.sw_to_load(site), 6) == sj
        assert bootstream.read_span(out, dsp.sw_to_load(site), 6) == ours
    spans = {w: (a, p) for w, a, p in dsp.l2_spans()}
    (at, payload), = [v for w, v in spans.items() if w.startswith("park.asm")]       # fxrest.asm lies in park.asm's room
    payload = payload[FX.LOAD - at:]
    assert FX.LOAD == dsp.FXR_L2_LOAD and payload.startswith(dsp.objects()["fxrest"])
    assert dsp.PARK_L2_LOAD + len(dsp.objects()["park"]) + 64 <= FX.LOAD and FX.STATE + FX.STATE_BYTES <= dsp.METRO_L2_LOAD
    state = payload[FX.ROOM:]
    for k, e in enumerate(FX.EFFECTS):
        w = struct.unpack_from("<16I", state, FX.rec(k) - FX.STATE)
        assert w[FX.R_AGE] == w[FX.R_COST] == 0 and w[FX.R_NEED] == e.need and w[FX.R_IN] == e.inp
        assert w[FX.R_OUT] == e.out and w[FX.R_COUNT] == e.count and w[FX.R_HEARD] == e.heard
        assert FX.R_SET + e.count <= 16
    lines = [ln.split("//", 1)[0] for ln in (pathlib.Path(__file__).resolve().parents[1] / "csrc/waverider/sharc/fxrest.asm").read_text().splitlines()]
    written = {m.group(1) for ln in lines for m in [re.match(r"\s*[RF](\d+) = ", ln)] if m}
    assert written <= {"0", "1", "2", "4", "8", "12"}, written
    assert {m.group(0) for ln in lines for m in [re.match(r"I\d+ = ", ln.strip())] if m} <= {"I0 = ", "I4 = ", "I12 = "}
    for e in FX.EFFECTS:
        assert any(f"JUMP {e.stock:#x};" in ln for ln in lines)
    # each longer than what it could still play: the delay's line, the plate's pre-delay and tank, in blocks
    assert FX.DELAY.need > 524288 // 32 and FX.REVERB.need > (16384 + 24000) // 32 and FX.CHORUS.need > 1280 // 32
