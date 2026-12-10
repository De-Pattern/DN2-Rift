"""Multitone's record carrier on RIFT (2026-12-10, the User: "the whole record carrier"): Wishes' csrc/wishes, its
sites and edits on stock 1.12 (dn2-wishes' dnfw.waverider.coldfire, the wishes record), so a sound's, a kit's, a
pattern's, a song's and the project settings' records (Multitone's shared record, every firmware's section) survive a
RIFT save, and the kernel's project stamp is written at the settings' SAVE (csrc/wishes/stampw.c).

RIFT edits only its own section (4, registry line 4: WISH_SEC_OWN, cpage.py); every other section is carried byte for
byte. The table lives at pages.WISH_RAM (4.5 MB above RIFT's tables chunk, below the services and the kernel).

memcpy and memset stay stock: every reference to them in MAIN OS names the carrier's stubs except Overbridge's
(WISH_KEEP) and the frame ISR's copy RIFT's ms_frame already takes (WISH_HOOKED). The stored-sound LOAD site holds
RIFT's machine-type bound: its stub replays `moveq #TYPES_LAST + 2,%d2` (csrc/wishes/hooks.S, WR_LOAD_BOUND), so the
carrier owns those bytes and RIFT's own bound edit is not made."""
from __future__ import annotations

import struct

BASE = 0x40000400
WISH_MEMCPY = 0x40134770
WISH_MEMSET = 0x401347B8
WISH_KEEP = (0x400031A8,                # lea memcpy,%a3 in the Overbridge packet builder (0x40003118)
             0x40003436,                # lea memcpy,%fp in the Overbridge input (0x40003376)
             0x400CF958,                # jsr memcpy, a DSP-side block from 0x80001a20 (the audio interrupt's path)
             0x400D7ED4)                # move.l #memcpy,%d4, 108 B records (the audio interrupt's path)
WISH_HOOKED = (0x400275B2,)             # the frame ISR's copy after its voice loop: RIFT's ms_frame (MUTE_SITE) owns it
VOICE_COPY_SITE = 0x40027526            # pea 0x52 ; pea 84(%a5) ; pea 218(%a4) ; jsr (%a1) -> jsr ; bra.s 0x40027574
VOICE_COPY_STOCK = bytes.fromhex("48780052486d0054")
POST_COPY_SITE = 0x400275B6             # pea 0x12 ; pea 3330(%a2) ; pea 0x... -> lea 12(%sp) ; jsr ; bra.s 0x40027612
POST_COPY_STOCK = bytes.fromhex("48780012486a0d0248798000")
WISH_REFS = {WISH_MEMCPY: 694, WISH_MEMSET: 307}     # every reference in stock 1.12's MAIN OS (measured by Wishes)
WISH_OPS = {0x4EB9, 0x4EF9} | {0x41F9 | r << 9 for r in range(8)} | {0x203C | r << 9 for r in range(8)}
WISH_LOAD_SITE = 0x400DD3E6             # mvs.b 28(%a2),%d0 ; moveq #6,%d2 (a2 live, a3 stored)
WISH_LOAD_STOCK = bytes.fromhex("712a001c7406")
WISH_SAVE_SITE = 0x400DD888             # mvs.b 54(%a2),%d0 ; move.l (%a0,%d0.l*4),%d0 (a2 stored, a3 live)
WISH_SAVE_STOCK = bytes.fromhex("712a003620300c00")
ITEM_SITES = (
    (0x400DDF52, "wish_kit_load_stub", "486a281847eb5d20", "the kit LOAD: the link past its terminator read (wish_kit_load)"),
    (0x400DE0CE, "wish_kit_save_stub", "700425400004", "the kit SAVE: the kit's link written past its terminator (wish_kit_save)"),
    (0x400DE85E, "wish_pat_load_stub", "203c0001de6a", "the pattern LOAD: the link in an unused lock record read (wish_pattern_load)"),
    (0x400DE9B2, "wish_pat_save_stub", "204272042081", "the pattern SAVE: the link written into the last unused lock record (wish_pattern_save)"),
    (0x400DEC52, "wish_song_load_stub", "222a0e5f4280", "the song LOAD: the link in its zeroed tail read (wish_song_load)"),
    (0x400DEDB8, "wish_song_save_stub", "42924fef000c", "the song SAVE: the link written after stock zeroes its tail (wish_song_save)"),
    (0x400DF58C, "wish_ps_load_stub", "322b00ec7141", "the project settings LOAD: the link in their zeroed tail read (wish_settings_load)"),
    (0x400DF89E, "wish_ps_save_stub", "700224807001", "the project settings SAVE: the link written after stock zeroes their tail (wish_settings_save)"))
# what each item site's routine looks like around it (Wishes' checks, the same on RIFT's stock 1.12)
ITEM_NEED = (
    (0x400DDDB6, "4fefffe048d77c1c", "the kit loader's entry: lea -32(%sp),%sp ; movem.l (8 registers): a3 live, a2 stored"),
    (0x400DDF5A, "2f0b4eba", "the kit loader goes on: move.l %a3,-(%sp) ; jsr"),
    (0x400DDFA8, "4fefffe448d73c1c246f0020266f0024", "the kit saver's entry: a2 stored, a3 live"),
    (0x400DE0D4, "223cbacef00c254128ab", "the kit saver goes on: the terminator at stored 10411 (the link lies past it)"),
    (0x400DE77A, "4fefffe048d73c3c246f0024242f0028", "the pattern loader's entry: a2 live, d2 stored"),
    (0x400DE84A, "4eba", "... its lock loader call (d2 = stored + 68148)"),
    (0x400DE864, "41ef002c25900800", "the pattern loader goes on"),
    (0x400DE90C, "4fefffe848d7047c242f001c262f0020", "the pattern saver's entry: d2 stored, d3 live"),
    (0x400DE9AE, "4fef0018", "... past its lock saver call (d3 = live + 97872)"),
    (0x400DE9B8, "6002", "the pattern saver goes on: bra.s to its return"),
    (0x400DEBCE, "4feffff048d71c04246f0014266f0018", "the song loader's entry: a2 live, a3 stored"),
    (0x400DEC58, "41eb0014", "the song loader goes on: its rows"),
    (0x400DECC6, "4fefffec48d73c04246f0018266f001c", "the song saver's entry: stored 24(%sp), live 28(%sp)"),
    (0x400DEDA8, "487800ac42a7486a0b54", "... its tail 2,900..3,071 zeroed (memset 172 B), 12 B pushed"),
    (0x400DEDBE, "7001", "the song saver goes on: moveq #1,%d0"),
    (0x400DF050, "4fefffec48d70c1c246f0018266f001c", "the settings loader's entry: a2 live, a3 stored"),
    (0x400DF592, "0681fffff060", "the settings loader goes on"),
    (0x400DF6DE, "4feffff448d70c04246f0010266f0014", "the settings saver's entry: a2 stored, a3 live"),
    (0x400DF892, "1141021e0c80000001e2", "... its tail 542..1,023 zeroed just before the site"),
    (0x400DF8A4, "6002", "the settings saver goes on: bra.s to its return"),
    (0x400DD3EC, "20300c00", "the loader goes on: move.l (%a0,%d0.l*4),%d0"),
    (0x400DD890, "e1883540", "the saver goes on: lsl.l #8,%d0 ; move.w %d0,..."))
# what the emulator checks read (dn2-wishes' scripts/emu_wishes.py, emu_wishes_items.py)
EXPORTS = ("wish_memcpy_stub", "wish_memset_stub", "wish_load_stub", "wish_save_stub", "wish_load_displaced",
           "wish_save_displaced", "wish_poll", "wish_n", "wish_ready", "wish_busy",
           "wish_loads", "wish_links_in", "wish_saves", "wish_links_out", "wish_reentered", "wish_full",
           "wish_copies", "wish_carries", "wish_clears", "wish_get", "wish_put", "wish_find",
           "wish_pend_head", "wish_pend_tail", "wish_cells_written", "wish_cells_found", "wish_cells_read",
           "wish_resolved", "wish_missing", "wish_pend_lost", "wish_wants", "wish_io_fails", "wish_edits",
           "wish_put_wait", "wish_puts", "wish_rx", "wish_item", "wish_item_loads", "wish_item_saves",
           "wish_item_nolane", "wish_item_dropped", "wish_stamps", "wish_stamp_skips", "wish_voice_copy",
           "wish_post_copy")


def _long(v: int) -> bytes:
    return struct.pack(">I", v)


def compose(content: bytearray, stock: bytes, edit, need, csyms: dict, layout: dict, top: int,
            cimage: bytes, c_load: int) -> None:
    """the carrier's edits into CONTENT (EDIT and NEED: coldfire.compose's), the exports into LAYOUT. The memcpy /
    memset references are rerouted last: one another hook already rewrote fails its stock check here. CIMAGE (linked
    at C_LOAD) holds the stubs: the LOAD stub's replayed bytes are checked against RIFT's bound."""
    at = csyms["wish_load_displaced"] - c_load
    if cimage[at:at + 6] != WISH_LOAD_STOCK[:5] + bytes([top + 2]):
        raise ValueError(f"wish_load_displaced replays {cimage[at:at + 6].hex()}, not mvs.b 28(%a2),%d0 ; "
                         f"moveq #{top + 2},%d2 (WR_LOAD_BOUND)")
    edit(WISH_SAVE_SITE, bytes.fromhex("4ef9") + _long(csyms["wish_save_stub"]) + bytes.fromhex("4e71"),
         "the stored-sound SAVE, past its value loop: a sound with a record gets its link in the lane (wish_save)",
         WISH_SAVE_STOCK)
    edit(WISH_LOAD_SITE, bytes.fromhex("4ef9") + _long(csyms["wish_load_stub"]),
         f"the stored-sound LOAD, past its value loop: the link read into the record carrier (wish_load); the stub "
         f"replays `moveq #{top + 2},%d2`: machine types -1..{top} are kept (stock keeps -1..4)", WISH_LOAD_STOCK)
    for va, want, why in ITEM_NEED:
        need(content, va, bytes.fromhex(want), why)
    for site, stub, old, what in ITEM_SITES:
        old_b = bytes.fromhex(old)
        edit(site, bytes.fromhex("4ef9") + _long(csyms[stub]) + bytes.fromhex("4e71") * ((len(old_b) - 6) // 2),
             what, old_b)
    edit(VOICE_COPY_SITE, bytes.fromhex("4eb9") + _long(csyms["wish_voice_copy"]) + bytes.fromhex("6046"),
         "the audio interrupt's voice loop: its four memcpy calls as one copy (wish_voice_copy)", VOICE_COPY_STOCK)
    edit(POST_COPY_SITE, bytes.fromhex("4fef000c4eb9") + _long(csyms["wish_post_copy"]) + bytes.fromhex("6050"),
         "the audio interrupt past its voice loop: four memcpy calls as one copy (wish_post_copy)", POST_COPY_STOCK)
    for target, stub, word in ((WISH_MEMCPY, "wish_memcpy_stub", "memcpy"), (WISH_MEMSET, "wish_memset_stub", "memset")):
        refs = [BASE + at for at in range(2, len(stock) - 3, 2)
                if stock[at:at + 4] == _long(target) and struct.unpack_from(">H", stock, at - 2)[0] in WISH_OPS]
        if len(refs) != WISH_REFS[target] or (target == WISH_MEMCPY and not set(WISH_KEEP) <= set(refs)):
            raise ValueError(f"{len(refs)} references to {word}, not the {WISH_REFS[target]} measured on 1.12")
        for va in refs:
            if va not in WISH_KEEP and va not in WISH_HOOKED:
                edit(va, _long(csyms[stub]), f"carrier: a {word} reference names {stub}", _long(target))
    for name in EXPORTS:
        layout[name] = csyms[name]
