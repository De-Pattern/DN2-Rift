# SPDX-License-Identifier: AGPL-3.0-or-later
"""FELT on the ColdFire: filter type 6, last in the FLTR list, on Lowpass 4's page (dnfw.glass.coldfire's sites, whose reading of stock's code holds).

1. **offered**: the FLTR list gets a 6 at its end;
2. **named**: the two name accessors read a table of seven rows, the six of stock's and ours;
3. **Lowpass 4 everywhere else**: param_set_slot_to_id, the page's descriptor and the response curve read type 6 as type 1, so the page, its knobs,
   their names, p-locks and modulation destinations are Lowpass 4's, untouched;
4. **saved as Lowpass 4 with a mark** (the owner, 2026-12-29: a sound saved with it must load on stock, DN2 mk2 and older RIFT without harm, and never
   at full RESO on Multi-Mode by surprise): SAVE writes type 1, and MARK into the stored word of parameter slot 66, which Lowpass 4 doesn't have (its
   records are FREQ and RESO alone). LOAD makes type 1 with that mark 6 again, and clears the live word. Any other firmware loads Lowpass 4 at the same
   FREQ and RESO. A stored 6 (RIFT v0.18 to v0.27's RUBBER, v0.45's SVF2) goes on loading as Multi-Mode.

The live sound keeps 6 in its filter byte, which the frame builder sends as it is; the DSP's half is dnfw.felt.program."""

from __future__ import annotations

import struct

from ..glass import coldfire as _G

TYPE, CLONE = 6, 1                          # Lowpass 4
LONG, SHORT = "Felt", "FELT"
MARK = 0x006D                               # not a value a knob, a p-lock or a stock default leaves there (knobs leave a low byte of 0, a 14-bit MIDI value
#                                             an even word). REVIEW-v0.62-t20 B1: a pick of another filter keeps the word (run, on stock and here), and there it is
#                                             that filter's third knob: this one reads 0 on each of them, in the range of all
LOAD, END = _G.LOAD, _G.END
LIST = _G.LIST_STOCK + (TYPE,)
STORED_TYPE, STORED_66, LIVE_TYPE, LIVE_66 = 245, 0x1C + 2 * 73, 223, 0x14 + 2 * 66

LOAD_SITE, LOAD_STOCK = 0x400DD2C6, bytes.fromhex("102b00f52200")       # moveb %a3@(245),%d0 ; movel %d0,%d1
SAVE_SITE, SAVE_STOCK = 0x400DD754, bytes.fromhex("156b00df00f5")       # moveb %a3@(223),%a2@(245)
BOUND = 8                                   # LOAD's bound of type + 1: -1..6 kept (stock's 7: -1..5)

GUARDS = tuple(g for g in _G.GUARDS if g[0] not in (0x4004CDD4, 0x4004CDE4, 0x4004CDEC, 0x4004CE08)) + (
    (0x400DD2BC, "143c0007", "LOAD: the filter type's bound"),
    (0x400DD2CC, "52817381b48152c1", "LOAD: %d1 = type + 1, as a byte, against the bound"),
    (0x400DD276, "35941a000c80", "LOAD: the stored words go into the sound's before the types are read"),
    (0x400DD74A, "3540003a", "SAVE: %d0 done with, just before the types are written"),
    (0x400DD75A, "156b00e000f6", "SAVE: the next byte is copied without %d0"),
)

SOURCE = f"""
| param_set_slot_to_id, from {_G.SLOT_SITE:#010x} by jmp: %a1 is the filter type; %d1 and %d2 are free
felt_slot:
    moveq   #{TYPE},%d2
    cmp.l   %a1,%d2
    bne.s   1f
    suba.l  %a1,%a1
    addq.l  #{CLONE},%a1
1:  moveq   #5,%d2
    cmp.l   %a1,%d2
    bcs.s   2f
    jmp     {_G.SLOT_ROW:#010x}
2:  jmp     {_G.SLOT_ZERO:#010x}

| the FLTR page's descriptor {_G.OVER_SITE:#010x}(filter), its first two instructions by jsr: the argument is at 8
felt_over:
    move.l  %sp@(8),%d0
    moveq   #{TYPE},%d1
    cmp.l   %d0,%d1
    bne.s   1f
    moveq   #{CLONE},%d0
1:  moveq   #5,%d1
    rts

| the FLTR page's response curve, from {_G.GRAPH_SITE:#010x} by jmp: %d4 is the type
felt_graph:
    moveq   #{TYPE},%d0
    cmp.l   %d4,%d0
    bne.s   1f
    moveq   #{CLONE},%d4
1:  moveq   #5,%d0
    cmp.l   %d4,%d0
    bcs.s   2f
    jmp     {_G.GRAPH_CASES:#010x}
2:  jmp     {_G.GRAPH_NONE:#010x}

| LOAD, from {LOAD_SITE:#010x} by jsr: %a3 the stored sound, %a2 the live one (its words already copied). %d0 = the type, %d1 = %d0
felt_load:
    move.b  %a3@({STORED_TYPE}),%d0
    mvz.b   %d0,%d1
    subq.l  #{TYPE},%d1
    bne.s   1f
    clr.l   %d0                             | an old 6: Multi-Mode, as since v0.28
    bra.s   9f
1:  addq.l  #{TYPE - 1},%d1
    bne.s   9f
    mvz.w   %a3@({STORED_66}),%d1
    cmp.l   #{MARK},%d1
    bne.s   9f
    clr.w   %a2@({LIVE_66})
    moveq   #{TYPE},%d0
9:  move.l  %d0,%d1
    rts

| SAVE, from {SAVE_SITE:#010x} by jsr: %a3 the live sound, %a2 the stored one (its words already copied). %d0 is free
felt_save:
    mvz.b   %a3@({LIVE_TYPE}),%d0
    subq.l  #{TYPE},%d0
    beq.s   1f
    move.b  %a3@({LIVE_TYPE}),%a2@({STORED_TYPE})
    rts
1:  move.w  #{MARK},%d0
    move.w  %d0,%a2@({STORED_66})
    moveq   #{CLONE},%d0
    move.b  %d0,%a2@({STORED_TYPE})
    rts
felt_code_end:

    .align 2
felt_list:
{chr(10).join(f"    .long {t}" for t in LIST)}
felt_list_end:
felt_name_long:
    .asciz  "{LONG}"
felt_name_short:
    .asciz  "{SHORT}"
    .align 2
felt_name_rows:
"""
LABELS = ("felt_slot", "felt_over", "felt_graph", "felt_load", "felt_save", "felt_code_end", "felt_list", "felt_list_end",
          "felt_name_long", "felt_name_short", "felt_name_rows")


def compose(content: bytearray, edit, assemble) -> dict:
    """the edits on CONTENT (the MAIN OS being composed), as dnfw.glass.coldfire.compose. -> {"layout", "chunk"}"""
    for va, want, why in GUARDS:
        _G._need(content, va, bytes.fromhex(want), why)
    _G._need(content, _G.LIST_STOCK_VA, b"".join(_G._long(t) for t in _G.LIST_STOCK), "the FLTR type list")
    for va, want in ((LOAD_SITE, LOAD_STOCK), (SAVE_SITE, SAVE_STOCK)):
        _G._need(content, va, want, "the stored filter type")
    blob = assemble(SOURCE + "\n    .align 2\n" + "\n".join(f"    .long {n}" for n in LABELS) + "\n", base=LOAD)
    head = blob[:-4 * len(LABELS)]
    lay = dict(zip(LABELS, struct.unpack(f">{len(LABELS)}I", blob[-4 * len(LABELS):])))
    if lay["felt_name_rows"] != LOAD + len(head):
        raise _G.ComposeError("the name table is not at the end of the assembly")
    rows = _G._read(content, _G.NAMES_STOCK_VA, _G.NAME_ROW * 6)
    if any(rows[_G.NAME_ROW * r + 8:_G.NAME_ROW * r + 12] != bytes(4) for r in range(6)):
        raise _G.ComposeError("a filter name row's third column is not 0")
    code = head + rows + _G._long(lay["felt_name_long"]) + _G._long(lay["felt_name_short"]) + bytes(4)
    lay["felt_end"] = LOAD + len(code)
    if lay["felt_end"] > END:
        raise _G.ComposeError(f"FELT's chunk ends past {END:#010x}")
    n = len(LIST)
    pea = lambda v: bytes.fromhex("4879") + _G._long(v)                       # noqa: E731
    jsr, jmp = (lambda n_: bytes.fromhex("4eb9") + _G._long(lay[n_])), (lambda n_: bytes.fromhex("4ef9") + _G._long(lay[n_]))
    edit(_G.LIST_ALLOC, bytes.fromhex("4878") + struct.pack(">H", 4 * n), f"FLTR type list: storage for {n} longs", bytes.fromhex("48780018"))
    edit(_G.LIST_END, pea(lay["felt_list_end"]), "FLTR type list: the copy's end", pea(_G.LIST_STOCK_VA + 24))
    edit(_G.LIST_CAP, bytes.fromhex("41e8") + struct.pack(">H", 4 * n), f"FLTR type list: the vector's capacity, {n} longs", bytes.fromhex("41e80018"))
    edit(_G.LIST_BEGIN, pea(lay["felt_list"]), "FLTR type list: the copy's start, FELT last", pea(_G.LIST_STOCK_VA))
    for bound, base, op, col in _G.NAME_SITES:
        _G._need(content, base, bytes.fromhex(op), "the name accessor's base instruction")
        edit(bound, bytes([0x72, TYPE]), f"filter name column {col // 4}: bound 5 -> {TYPE}", bytes.fromhex("7205"))
        edit(base + 2, _G._long(lay["felt_name_rows"] + col), f"filter name column {col // 4}: the seven-row table", _G._long(_G.NAMES_STOCK_VA + col))
    edit(_G.SLOT_SITE, jmp("felt_slot"), "param_set_slot_to_id: FELT resolves as Lowpass 4", _G.SLOT_STOCK)
    edit(_G.OVER_SITE, jsr("felt_over"), "the FLTR page's descriptor: FELT reads Lowpass 4's", _G.OVER_STOCK)
    edit(_G.GRAPH_SITE, jmp("felt_graph") + bytes.fromhex("4e71"), "the FLTR page's response curve: FELT draws Lowpass 4's", _G.GRAPH_STOCK)
    edit(_G.LOAD_BOUND, bytes([0x14, 0x3C, 0, BOUND]), "stored-sound LOAD: filter types -1..6 are kept (felt_load makes an old 6 a 0 first)", _G.LOAD_BOUND_STOCK)
    edit(LOAD_SITE, jsr("felt_load"), "stored-sound LOAD: a marked Lowpass 4 is FELT", LOAD_STOCK)
    edit(SAVE_SITE, jsr("felt_save"), "stored-sound SAVE: FELT is a marked Lowpass 4", SAVE_STOCK)
    return {"layout": lay, "chunk": {"load": LOAD, "code": bytes(code)}}
