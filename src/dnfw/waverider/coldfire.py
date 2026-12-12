"""Waverider on the ColdFire: machine type 5, offered by MACHINE SEL, a WaveTone clone
everywhere else (`docs/waverider-feasibility.md`, "Milestone 5").

The DSP renders type 5 with our own code (section 7, `dnfw.waverider.dsp`). The
ColdFire's job is smaller and is only this:

1. **offer it** -- MACHINE SEL lists the machine types from a static list
   (`{0, 2, 1, 3, 4}` at `0x401de168`, copied into a `std::vector` by
   `0x4004d8b6`) and draws a divider wherever the group `0x40059274(type)`
   changes. The list gains a 5 before MIDI, and 5 (with 6, reserved for
   a second sample machine) is a group of its own, so it reads synths | WAVERIDER | MIDI;
2. **name it** -- the three name accessors (`0x400dc496` long, `0x400dc4bc`
   short, `0x400dc4e2` the third column) are bounded at 4 and read 12-byte rows
   at `0x401f7c04`. The 192 zero bytes after that table are a live 16-long
   array (`0x400dc362`, `docs/machine-list.md`), so the table moves to a cave
   with a sixth row, `Waverider` / `WVR`;
3. **permit it** -- the per-type attribute rows at `0x401f7d40` (a byte, then a
   16-bit track mask) are read by the permission test `0x400dc2fe(type, track)`
   that the machine setter `0x4004cc08` asks before it writes `sound+0xDE`, and
   by two neighbours. Row 5 would be the 16-long table at `0x401f7d54`, so these
   move too, with WaveTone's row as the sixth;
4. **behave as WaveTone** -- the one place the sound's machine parameters are
   resolved, `param_set_slot_to_id(slot, type, filter)` (`0x400dc18e`), sends
   type 5 to WaveTone's forty machine slots. So the SYN pages are WaveTone's
   pages, WaveTone's defaults load when the machine is chosen, and the frame
   carries WaveTone's machine parameters -- `WAV1` (index 26) is Waverider's
   POS and `TBL1` (27) its SLOT on the DSP side.

What is **not** changed: the sound's machine type byte stays 5 (so it is saved
and loaded by the stock mechanism, and the frame builder `0x400274ba` sends 5
at frame offset `148 + 2t` from the per-track mirror it already keeps), and no
new storage is added anywhere.

Pure: `compose(stock, assemble)` takes the stock MAIN OS and an assembler
(`dnfw.patch.assemble.assemble`), and returns the edits. Every edit carries the
stock bytes it replaces, and every cave must be zero, with a 4-byte margin.
"""

from __future__ import annotations

import struct

from . import pages
from dataclasses import dataclass

BASE = 0x40000400
NEW_TYPE = 5
from ..mnm import machines as _mnm           # noqa: E402
# PERC; the Monomachine's machines (docs/mnm.md: 6, 7, then 14.. after the sample machines);
# the Digitakt II's sample machines (docs/sampler.md, 8..13): all WaveTone clones
from ..sampler import machines as _smpm         # noqa: E402
from ..fascia import machines as _fsc           # noqa: E402  (v0.45: FASCIA, type 18)
from ..organ import machines as _org            # noqa: E402  (RIFT: ORGAN, type 19)
from ..silt import machines as _slt             # noqa: E402  (RIFT: SILT, type 20)
from ..ligature import machines as _lig         # noqa: E402  (RIFT: LIGATURE, type 21)
from ..junction import machines as _dgd            # noqa: E402  (RIFT v0.43: JUNCTION, type 22, DIGIDRUM's slot)
from ..plateau import machines as _plt             # noqa: E402  (RIFT v0.17: PLATEAU, type 24; 23 is THOLET's, gone)
from ..contour import machines as _ctr             # noqa: E402  (RIFT v0.20: CONTOUR, type 25)
from ..spall import machines as _spl               # noqa: E402  (RIFT v0.25: SPALL, type 26)
from ..contact import machines as _cnt             # noqa: E402  (RIFT: CONTACT, type 27, the FX machine)
from ..chorus import machines as _chr              # noqa: E402  (RIFT v0.33: CHORUS, type 28, an FX machine)
from ..strata import machines as _str              # noqa: E402  (RIFT v0.41: STRATA, type 29)
NEW_TYPES = tuple(range(5, max(13, *_mnm.TYPES, _smpm.BOUNCE_TYPE, _fsc.TYPE, _org.TYPE, _slt.TYPE, _lig.TYPE, _dgd.TYPE, _plt.TYPE, _ctr.TYPE, _spl.TYPE, _cnt.TYPE, _chr.TYPE, _str.TYPE, *_smpm.TYPES) + 1))   # Multitone: to 47, STRATA (SMEAR 35); v0.44: to 17, BOUNCE; v0.45: 18, FASCIA
CLONE = 1                               # WaveTone
LONG_NAME, SHORT_NAME = "Perc", "PRC"           # v0.11: PERC in Waverider's place
MACHINE_NAMES = {5: ("Perc", "PRC"),
                 8: ("Oneshot", "ONE"), _smpm.SMEAR_TYPE: ("Smear", "SMR"), 10: ("Stretch", "STR"),
                 11: ("Repitch", "RPT"), 12: ("Grid", "GRD"), 13: ("Slice", "SLC"),
                 _smpm.BOUNCE_TYPE: ("Flex", "FLX"),       # v0.44: a section of its own, after the sample machines
                 _fsc.TYPE: (_fsc.LONG, _fsc.SHORT),          # v0.45: FASCIA, in the synth section
                 _org.TYPE: (_org.LONG, _org.SHORT),          # RIFT: ORGAN, after FASCIA
                 _slt.TYPE: (_slt.LONG, _slt.SHORT),          # RIFT: SILT, after ORGAN
                 _lig.TYPE: (_lig.LONG, _lig.SHORT),          # RIFT: LIGATURE, after SILT
                 _dgd.TYPE: (_dgd.LONG, _dgd.SHORT),          # RIFT: DIGIDRUM, after LIGATURE
                 _plt.TYPE: (_plt.LONG, _plt.SHORT),          # RIFT v0.17: PLATEAU, the first FX machine, after DIGIDRUM
                 _ctr.TYPE: (_ctr.LONG, _ctr.SHORT),
                 _spl.TYPE: (_spl.LONG, _spl.SHORT),
                 _str.TYPE: (_str.LONG, _str.SHORT),          # RIFT v0.41: STRATA, a synth: after SPALL
                 _chr.TYPE: (_chr.LONG, _chr.SHORT),          # RIFT v0.33: CHORUS, after CONTACT in the FX section
                 _cnt.TYPE: (_cnt.LONG, _cnt.SHORT),          # RIFT: CONTACT, the FX machine (MACHINE SEL's FX section)          # RIFT v0.25: SPALL, a synth: after CONTOUR          # RIFT v0.20: CONTOUR, a synth: after DIGIDRUM, before PLATEAU's section
                 **{t: _mnm.LIST_NAMES[n] for t, n in zip(_mnm.TYPES, _mnm.NAMES)}}   # v0.26
# Multitone (2026-12-10): every other type up to TYPES_LAST is one RIFT does not run (9, dn2mk2's WERP; 14..34,
# dn2mk2's block; THOLET's old 23; 45, 48, 49 spare): a gone type, loaded as FM Tone, never listed
MACHINE_NAMES.update({t: ("Gone", "---") for t in NEW_TYPES if t not in MACHINE_NAMES})
if set(MACHINE_NAMES) != set(NEW_TYPES):
    raise ImportError(f"machine types {sorted(set(NEW_TYPES) - set(MACHINE_NAMES))} have no machine")
# RESONATOR (2026-10-18): the shims, the name table, the attribute rows and the list
# outgrew the three caves W5 used, so all of it is a platform CODE chunk in RAM, after
# what was PING's (0x4670F000..; v0.45: PING removed) and below the platform runtime; the caves are
# left as stock had them.
MCHUNK = 0x4670F800
PAGES_END = 0x4670F000                  # the pages assembly's room ends here (PING's chunk until v0.44)
MCHUNK_END = 0x46710000

# -- 1. the MACHINE SEL list -------------------------------------------------------------
LIST_STOCK_VA = 0x401DE168             # {0, 2, 1, 3, 4}, five longs
LIST_STOCK = (0, 2, 1, 3, 4)
# PERC, RESONATOR, CZ after Swarmer; then the Digitakt II's sample machines in its own
# order (v0.15: all five; v0.13 offered ONESHOT and GRID); then MIDI
# RIFT (owner, 2026-11-12: "no Machinedrum machines and no Monomachine machines"): MACHINE SEL
# offers the stock machines and FASCIA only. The mod's list, kept for the removals that follow
# (docs/rift.md): one constant, so it comes out (or back) cleanly.
LIST_DN2MK2 = (0, 2, 1, 3, 5, *_mnm.TYPES, *((_fsc.TYPE,) if _fsc.LISTED else ()), 8, _smpm.SMEAR_TYPE, 10, 11, 13, 12, *((_smpm.BOUNCE_TYPE,) if _smpm.BOUNCE_LISTED else ()), 4)   # v0.19: SLICE before GRID, the DT2's order; v0.44 BOUNCE after them (group 3: its own divider); v0.45 FASCIA after the Monomachine's (group 3, no divider)
# RIFT (owner, 2026-11-13: "remove md and mm. maybe not a good idea to remove sample machines yet"):
# the mod's list less PERC and the Monomachine machines; FASCIA after the stock four.
from ..perc import program as _pp           # noqa: E402
GONE_TYPES = tuple(t for t in NEW_TYPES if MACHINE_NAMES[t] == ("Gone", "---") or t == 5 or t in _mnm.TYPES
                   or (t == _plt.TYPE and not _plt.ON_DSP)) if _pp.RIFT else ()   # Multitone: every type RIFT does not run   # RIFT v0.17: and THOLET's 23; v0.21: PLATEAU's 24 while off the DSP
LIST_NEW = tuple(t for t in LIST_DN2MK2 if t not in GONE_TYPES) if not _pp.RIFT else \
    (0, 2, 1, 3, _fsc.TYPE, *((_org.TYPE,) if _org.LISTED else ()), *((_slt.TYPE,) if _slt.LISTED else ()), *((_lig.TYPE,) if _lig.LISTED else ()), *((_ctr.TYPE,) if _ctr.LISTED else ()), *((_spl.TYPE,) if _spl.LISTED else ()), *((_str.TYPE,) if _str.LISTED else ()), *((_dgd.TYPE,) if _dgd.LISTED else ()), *((_plt.TYPE,) if _plt.LISTED else ()), *((_cnt.TYPE,) if _cnt.LISTED else ()), *((_chr.TYPE,) if _chr.LISTED else ()),
     *(_smpm.SMEAR_TYPE,), *(t for t in LIST_DN2MK2 if t not in GONE_TYPES and t not in (0, 1, 2, 3, 4, _smpm.SMEAR_TYPE, _fsc.TYPE)), 4)   # v0.18: SMEAR (9) first of the sample machines (owner)
LIST_ALLOC = 0x4004D8E0                 # pea 0x14 -- the vector's storage, 5 longs
LIST_END = 0x4004D900                   # pea 0x401de17c -- the copy's end
LIST_CAP = 0x4004D906                   # lea %a0@(20),%a0 -- the vector's capacity
LIST_BEGIN = 0x4004D90A                 # pea 0x401de168 -- the copy's start

GROUP_FN = 0x40059274                   # group(type): <0 or >4 -> 0, 0..3 -> 1, 4 -> 2
GROUP_STOCK = bytes.fromhex("202f00046d147203b2806c0a123c0004b280670a600470014e7542004e7570024e75")

# -- 2. the name table -------------------------------------------------------------------
NAMES_STOCK_VA = 0x401F7C04             # 5 rows of {long, short, third}
NAME_ROW = 12
NAME_SITES = (                          # (bound site, base site, stock base, column)
    (0x400DC496, 0x400DC4A6, "41f9", 0),     # long:  moveq #4 / lea table,%a0
    (0x400DC4BC, 0x400DC4CE, "0680", 4),     # short: moveq #4 / addil table+4,%d0
    (0x400DC4E2, 0x400DC4F4, "0680", 8),     # third: moveq #4 / addil table+8,%d0
)

# -- 3. the per-type attribute rows ------------------------------------------------------
ATTR_STOCK_VA = 0x401F7D40              # 5 rows of {byte, 0, u16 track mask}
ATTR_ROW = 4
ATTR_BOUNDS = (0x400DC2C0, 0x400DC300)  # moveq #4 (byte getter), moveq #4 (permission)
ATTR_BASES = ((0x400DC2CA, 0), (0x400DC2E4, 2), (0x400DC316, 2))   # lea site, column

# -- 4. param_set_slot_to_id: type 5 resolves as WaveTone ---------------------------------
SLOT_TO_ID = 0x400DC18E
SLOT_HOOK = 0x400DC196                  # movel %sp@(12),%d0 ; moveal %sp@(16),%a1
SLOT_HOOK_STOCK = bytes.fromhex("202f000c226f0010")
SLOT_RESUME = 0x400DC19E

# -- 5. the stored-sound LOAD (0x400dd34e) --------------------------------------------------
# `d1 = (stored[244] + 1) & 0xff; keep the type if 6 > d1, else 0`. The bound is
# a `moveq #6,%d2` reused for nothing else before the compare (the filter type
# loads its own `moveq #7`). SAVE copies `sound+0xDE` to `stored+244` as it is.
LOAD_BOUND = 0x400DD3EA

# the caves: clean runs from `dnfw cave scan` that no other mod writes, entered
# 4 bytes in and left 4 bytes short, as arpmodes does (docs/memory-map.md).
# (W5 to v0.5: DATA_CAVE 0x4028ee98, CODE_CAVE 0x402908bc, NAME_CAVE 0x4028e064; now unused)

# RIFT v0.44: ROUTE AUDIO TO's hooks (csrc/waverider/route.c, route_hooks.S; kittito's fork, its v0.640..v0.642,
# renamed ro_*): the SETUP builder before its first TRACK item (PLAY MODE): `movea.l (a4),a0 ; movea.l 8(a0),a6`,
# the append's look-up, becomes a jsr (ro_menu_first); TRACK LAYERING's view, made by our item, is ours (ro_ctor)
ROUTE_SITES = (
    (0x400B8E8C, "20542c680008", "ro_menu_first", "SETUP's menu builder, before its first TRACK item: ROUTE AUDIO TO... added first (ro_menu_first)"),
    (0x400B9D9A, "4eb94010fc7e", "ro_ctor", "TRACK LAYERING's view made: ours when ROUTE AUDIO TO made it (ro_ctor)"),
)
ROUTE_SLOTS = (
    (0x40206278, 0x401104DC, "ro_key", "TRACK LAYERING's view's keys (vtable +8): route mode's (ro_key)"),
    (0x40206280, 0x4010FDEA, "ro_draw", "TRACK LAYERING's view's draw (vtable +16): route mode's (ro_draw)"),
    (0x402062B8, 0x4011031A, "ro_leds", "TRACK LAYERING's view's [TRIG] lights (vtable +72): route mode's (ro_leds)"),
    (0x4020632C, 0x401104D2, "ro_leds_thunk", "... and through its LED interface (+104's vtable +8, ro_leds_thunk)"),
)
ROUTE_GUARDS = (
    (0x4011D666, "206800104e90", "the screen's draw loop calls a view's draw (vtable +16) and reads no d0 after"),
    (0x400B8E7C, "2f054e922f044e922f034e922f024e92", "the SETUP builder's last PATTERN item done (its four dtors) where ro_menu_first goes"),
    (0x400B8E92, "42af008848780001", "... then the first TRACK item begins (clr, pea 1): d0, d1, a0, a1 not live"),
    (0x400B8F00, "4878000848780002", "... that item is the TRACK section's (2): ours goes in before it"),
    (0x401104D2, "7098d1af0004", "the LED interface's thunk takes 104 off this (ro_leds_thunk does)"),
)

# Read, never written: what the edits rely on.
GUARDS = (
    (0x400DC18E, "2f027264206f0008", "slot_to_id: saves d2, d1 = 100, a0 = slot"),
    (0x400DC19E, "b288", "slot_to_id resumes with cmpl %a0,%d1"),
    (0x400DC1A4, "7402", "... and overwrites d2 before it reads it"),
    (0x4004CC42, "4eb9400dc2fe", "the machine setter asks the permission test"),
    (0x4004CC94, "114200de", "... and writes the type byte at sound+0xDE"),
    (0x4002757C, "10280d8c", "the frame builder takes each track's type from its mirror"),
    (0x40027582, "37400092", "... and writes it at frame offset 148 + 2t"),
    (0x4005B35C, "2a1b", "MACHINE SEL walks the list..."),
    (0x4005B364, "4eb940059274", "... and asks the group of each type"),
    (0x4005B6C2, "4eb94003134e", "MACHINE SEL's current machine (view +412) is 0x4003134e"),
    # v0.35, colsw: the column switch, the row vectors and the follow it relies on
    (0x4005BA9C, "254001a8", "MACHINE SEL LEFT / RIGHT writes the column (+424)"),
    (0x4005BAB6, "256a01a001a4", "... and the cursor (+420) from the filter type (+416)"),
    (0x4005B162, "2f0a2f02206f000c202801a8", "the type under the cursor(view) saves a2, d2; reads +424"),
    (0x4005A92C, "206f0004202801a8", "rows in the column(view)"),
    (0x4005A956, "2f0a2f02246f000c", "the scroll-follow(view) saves a2 and d2"),
)


@dataclass(frozen=True)
class Edit:
    va: int
    stock: bytes
    new: bytes
    what: str

    def to_json(self) -> dict:
        return {"va": self.va, "stock": self.stock.hex(), "new": self.new.hex(), "what": self.what}


class ComposeError(ValueError):
    """The image is not the one these edits were read from."""


def _read(content: bytes, va: int, n: int) -> bytes:
    return bytes(content[va - BASE:va - BASE + n])


def _need(content: bytes, va: int, want: bytes, why: str) -> None:
    have = _read(content, va, len(want))
    if have != want:
        raise ComposeError(f"{va:#010x}: expected {want.hex()}, found {have.hex()} ({why})")


def _long(v: int) -> bytes:
    return struct.pack(">I", v & 0xFFFFFFFF)


SAMPLE_GROUP = 3                        # our synth machines: PERC (5), the Monomachine's (6, 7, 14..)
SAMPLER_GROUP = 4                       # the sample machines (8..13), a section of their own
SAMPLER_FIRST, SAMPLER_LAST = 8, 13
TYPES_LAST = NEW_TYPES[-1]              # every type 5..TYPES_LAST is a WaveTone clone

# MACHINE SEL (and the second list at 0x40059cdc) inserts a divider row -- an
# unlabelled row of value -1, drawn as dots -- wherever this group changes. The
# groups are only compared for equality, so a third one is just another section.
GROUP_SOURCE = f"""
| group(type), rewritten in place at {GROUP_FN:#010x}: the synths 0..3 -> 1, MIDI (4)
| -> 2, the sample machines {SAMPLER_FIRST}..{SAMPLER_LAST} -> {SAMPLER_GROUP}, every other type from
| {NEW_TYPE} on (PERC, the Monomachine's: 5..7, 14..) -> {SAMPLE_GROUP}, a negative one 0 (stock: 0..3 ->
| 1, 4 -> 2, else 0). d0 holds the answer to each test before it is made, and every
| branch follows the instruction that set its flags: `moveq` clears C, so it never sits
| between a `subq` and its `bcs` (the first version of this did, and put the synths in
| group 0 -- the emulator caught it). Borrows are unsigned, after the sign test. Callers
| read the low byte. 34 bytes, the stock function's own size (v0.26: 5..7 and 14.. one
| group, so the Monomachine's machines after the sample machines in type order still sit
| together in the list).
    moveq   #0,%d0
    move.l  %sp@(4),%d1
    blt.s   9f
    moveq   #1,%d0
    subq.l  #4,%d1
    bcs.s   9f
    moveq   #2,%d0
    tst.l   %d1
    beq.s   9f
    moveq   #{SAMPLER_GROUP},%d0
    subq.l  #{SAMPLER_FIRST - 4},%d1
    bcs.s   8f
    subq.l  #{SAMPLER_LAST - SAMPLER_FIRST + 1},%d1
    bcs.s   9f
8:  moveq   #{SAMPLE_GROUP},%d0
9:  rts
"""


def group_function(assemble) -> bytes:
    code = assemble(GROUP_SOURCE, base=GROUP_FN)
    if len(code) > len(GROUP_STOCK):
        raise ComposeError(f"the group function grew: {len(code)} > {len(GROUP_STOCK)}")
    return code + bytes(len(GROUP_STOCK) - len(code))


TRACK_TYPE_EXIT = 0x4004B81E            # getMachineType(track): its common exit

SHIMS = f"""
| param_set_slot_to_id, entered from {SLOT_HOOK:#010x}: the two loads it displaced,
| then types {NEW_TYPE}..{TYPES_LAST} -> {CLONE} (WaveTone), then back. d2 is saved at entry and
| overwritten before it is read ({SLOT_TO_ID + 0x16:#010x}).
| v0.45: a FASCIA sound ({_fsc.TYPE}) has FM Tone's records (type 0) on slots {_fsc.FM_SLOT_FIRST}..{_fsc.FM_SLOT_LAST}, where
| WaveTone has none: seven of its controls ride them (dnfw.fascia.machines). a0 is the slot.
slot_shim:
    move.l  %sp@(12),%d0
    movea.l %sp@(16),%a1
    cmpi.l  #{NEW_TYPE},%d0
    blt.s   1f
    cmpi.l  #{TYPES_LAST},%d0
    bgt.s   1f
    cmpi.l  #{_fsc.TYPE},%d0
    beq.s   3f
    cmpi.l  #{_org.TYPE},%d0                    | RIFT: ORGAN rides FASCIA's records
    beq.s   3f
    cmpi.l  #{_slt.TYPE},%d0                    | RIFT: and SILT
    beq.s   3f
    cmpi.l  #{_lig.TYPE},%d0                    | RIFT: and LIGATURE
    beq.s   3f
    cmpi.l  #{_dgd.TYPE},%d0                    | RIFT: and DIGIDRUM
    beq.s   3f
    cmpi.l  #{_plt.TYPE},%d0                    | RIFT v0.17: and PLATEAU
    beq.s   3f
    cmpi.l  #{_ctr.TYPE},%d0                    | RIFT v0.20: and CONTOUR
    beq.s   3f
    cmpi.l  #{_spl.TYPE},%d0                    | RIFT v0.25: and SPALL
    beq.s   3f
    cmpi.l  #{_str.TYPE},%d0                    | RIFT v0.41: and STRATA
    beq.s   3f
    cmpi.l  #{_cnt.TYPE},%d0                    | RIFT: and CONTACT
    beq.s   3f
    cmpi.l  #{_chr.TYPE},%d0                    | RIFT v0.33: and CHORUS
    bne.s   2f
3:  moveq   #{_fsc.FM_SLOT_FIRST},%d0
    cmp.l   %a0,%d0
    bgt.s   2f
    moveq   #{_fsc.FM_SLOT_LAST},%d0
    cmp.l   %a0,%d0
    blt.s   2f
    moveq   #0,%d0
    bra.s   1f
2:  moveq   #{CLONE},%d0
1:  jmp     {SLOT_RESUME:#010x}

| A one-argument per-machine UI accessor whose first two instructions were
| `moveq #4,%d1 ; move.l %sp@(4),%d0`, now `jsr` here: the same two loads, with
| types {NEW_TYPE}..{TYPES_LAST} read as {CLONE}. The jsr's return address sits on top, so the
| caller's argument is at 8. The accessor goes on to `cmp.l %d0,%d1`.
canon_arg:
    move.l  %sp@(8),%d0
    cmpi.l  #{NEW_TYPE},%d0
    blt.s   1f
    cmpi.l  #{TYPES_LAST},%d0
    bgt.s   1f
    moveq   #{CLONE},%d0
1:  moveq   #4,%d1
    rts

| The page accessor 0x400c2652(type, page): its `move.l %sp@(8),%d1 ; move.l
| %sp@(12),%d0` (after its own push of d2), now `jsr` here, with types {NEW_TYPE}..{TYPES_LAST}
| read as {CLONE}. d2 holds its bound 4 and is left alone; it compares next.
canon_page:
    move.l  %sp@(12),%d1
    move.l  %sp@(16),%d0
    cmpi.l  #{NEW_TYPE},%d1
    blt.s   1f
    cmpi.l  #{TYPES_LAST},%d1
    bgt.s   1f
    moveq   #{CLONE},%d1
1:  rts

| getMachineType(track) 0x4004b7f2, from its read of sound+0xDE: the UI's view of
| a track's machine. Types {NEW_TYPE}..{TYPES_LAST} are reported as {CLONE}, so the ~60 places the UI
| asks behave as they do for WaveTone. Back to its common exit.
canon_track:
    mvs.b   %a0@(222),%d0
    cmpi.l  #{NEW_TYPE},%d0
    blt.s   1f
    cmpi.l  #{TYPES_LAST},%d0
    bgt.s   1f
    moveq   #{CLONE},%d0
1:  jmp     {TRACK_TYPE_EXIT:#010x}

| The same question, answered with the machine the track really has: for the
| few callers that show or keep the identity (see IDENTITY_SITES). The body of
| 0x4004b7f2 as it stands in stock: the sound through vtable +40, or -1.
raw_track:
    move.l  %a2,%sp@-
    movea.l %sp@(8),%a2
    movea.l %a2@,%a0
    move.l  %a2,%sp@-
    movea.l %a0@(40),%a0
    jsr     %a0@
    addq.l  #4,%sp
    tst.l   %d0
    beq.s   1f
    movea.l %d0,%a0
    mvs.b   %a0@(222),%d0
    bra.s   2f
1:  moveq   #-1,%d0
2:  movea.l %sp@+,%a2
    rts

| v0.35: MACHINE SEL's LEFT / RIGHT (0x4005ba9c..0x4005babc) switches the column (+424),
| sets the cursor (+420) from the current type (+412 / +416, as if types were rows) and
| redraws (jsr 0x4011ca9a) without the scroll-follow 0x4005a956 that UP / DOWN run. Stock's
| lists fit the screen, so the top row (+428) was always 0; ours scrolls, so RIGHT from a
| machine low in the SRC list kept a top row past the FLTR list's end: an empty FLTR
| column (flupperich6l, v0.33). Here, from the redraw's jsr: the cursor on the first row
| whose type (0x4005b162(view): the row under the cursor, through the row object) is the
| column's current one, over the column's rows (0x4005a92c(view)); stock's cursor kept if
| none is; the follow; then the redraw. The YES paths share the site: a no-op there.
colsw:
    lea     %sp@(-20),%sp
    movem.l %d2-%d5/%a2,%sp@
    movea.l %sp@(24),%a2
    move.l  %a2@(420),%d5
    move.l  %a2@(424),%d0
    beq.s   3f
    moveq   #1,%d1
    cmp.l   %d0,%d1
    bne.s   5f
    move.l  %a2@(416),%d2
    bra.s   4f
3:  move.l  %a2@(412),%d2
4:  move.l  %a2,%sp@-
    jsr     0x4005a92c
    addq.l  #4,%sp
    move.l  %d0,%d4
    moveq   #0,%d3
1:  cmp.l   %d4,%d3
    bge.s   7f
    move.l  %d3,%a2@(420)
    move.l  %a2,%sp@-
    jsr     0x4005b162
    addq.l  #4,%sp
    cmp.l   %d0,%d2
    beq.s   5f
    addq.l  #1,%d3
    bra.s   1b
7:  move.l  %d5,%a2@(420)
5:  move.l  %a2,%sp@-
    jsr     0x4005a956
    addq.l  #4,%sp
    movem.l %sp@,%d2-%d5/%a2
    lea     %sp@(20),%sp
    jmp     0x4011ca9a
"""
SHIM_LABELS = ("slot_shim", "canon_arg", "canon_page", "canon_track", "raw_track", "colsw")

# -- 8. the sound's "is this parameter mine?" (vtable +0x50, 0x40036bfa) --------------------
# For a machine parameter it answers `sound+0xDE == record[param].page`. WaveTone's
# records are page 1, so a Waverider sound would disown its own machine parameters
# (the p-lock, LFO-destination and CC paths ask this). The read becomes a jsr to a
# shim that reads the type as WaveTone's and replays the push it displaced.
VALID_SITE = 0x40036C24                 # mvs.b %a0@(222),%d3 ; move.l %d2,-(%sp)
VALID_STOCK = bytes.fromhex("772800de2f02")
VALID_NEXT = bytes.fromhex("4eb9400dbe4c")   # jsr record page(param)
SHIMS2 = f"""
| from {VALID_SITE:#010x} by jsr: the type byte into d3, {NEW_TYPE}..{TYPES_LAST} read as {CLONE}, then
| the displaced `move.l %d2,-(%sp)` under the return address. a1 is free: the jsr
| that follows (0x400dbe4c) is a scratch-register call.
| v0.45: a FASCIA sound also owns FM Tone's records on slots {_fsc.FM_SLOT_FIRST}..{_fsc.FM_SLOT_LAST} (ids
| {_fsc.FM_OWNED[0][0]}..{_fsc.FM_OWNED[0][1]}, {_fsc.FM_OWNED[1][0]}..{_fsc.FM_OWNED[1][1]}: record page 0), as slot_shim gives them; d2 is the parameter id.
canon_valid:
    mvs.b   %a0@(222),%d3
    cmpi.l  #{NEW_TYPE},%d3
    blt.w   1f                                  | RIFT v0.41: .w (STRATA's test took the chain past a short branch)
    cmpi.l  #{TYPES_LAST},%d3
    bgt.w   1f
    cmpi.l  #{_fsc.TYPE},%d3
    beq.s   5f
    cmpi.l  #{_org.TYPE},%d3                    | RIFT: ORGAN owns FASCIA's records
    beq.s   5f
    cmpi.l  #{_slt.TYPE},%d3                    | RIFT: and SILT
    beq.s   5f
    cmpi.l  #{_lig.TYPE},%d3                    | RIFT: and LIGATURE
    beq.s   5f
    cmpi.l  #{_dgd.TYPE},%d3                    | RIFT: and DIGIDRUM
    beq.s   5f
    cmpi.l  #{_plt.TYPE},%d3                    | RIFT v0.17: and PLATEAU
    beq.s   5f
    cmpi.l  #{_ctr.TYPE},%d3                    | RIFT v0.20: and CONTOUR
    beq.s   5f
    cmpi.l  #{_spl.TYPE},%d3                    | RIFT v0.25: and SPALL
    beq.s   5f
    cmpi.l  #{_str.TYPE},%d3                    | RIFT v0.41: and STRATA
    beq.s   5f
    cmpi.l  #{_cnt.TYPE},%d3                    | RIFT: and CONTACT
    beq.s   5f
    cmpi.l  #{_chr.TYPE},%d3                    | RIFT v0.33: and CHORUS
    bne.s   3f
5:  moveq   #0,%d3
    cmpi.l  #{_fsc.FM_OWNED[1][0]},%d2
    blt.s   4f
    cmpi.l  #{_fsc.FM_OWNED[1][1]},%d2
    ble.s   1f
4:  cmpi.l  #{_fsc.FM_OWNED[0][0]},%d2
    blt.s   3f
    cmpi.l  #{_fsc.FM_OWNED[0][1]},%d2
    ble.s   1f
3:  moveq   #{CLONE},%d3
1:  movea.l %sp@+,%a1
    move.l  %d2,%sp@-
    jmp     %a1@
"""
# RIFT: the stored-sound LOAD's keep test (0x400dd416, `move.l %d0,%d1; addq.l #1,%d1;
# mvz.b %d1,%d1; cmp.l %d1,%d2; shi %d1`, 10 bytes) becomes a jsr to load_keep, which
# answers d1 = 0xff for a type RIFT has (-1..4, the sample machines, FASCIA) and 0 for any
# other, so a DN2 mk2 sound with a PERC or Monomachine machine loads as FM Tone, as stock
# loads any type it lacks. d2 is kept: the next instruction (`moveb #7,%d2`, the filter
# type's bound) sets only its low byte, so a d2 left holding the mask widened the filter
# bound (the gate's engine step: filter types 6..8 kept).
LOAD_KEEP_SITE = 0x400DD416
LOAD_KEEP_STOCK = bytes.fromhex("220052817381b48152c1")
LOAD_KEEP_LAST = TYPES_LAST
LOAD_KEEP_MASK = sum(1 << (t + 1) for t in range(-1, TYPES_LAST + 1) if t not in GONE_TYPES)
# Multitone (2026-12-10): RIFT's own types run to 47, so the mask is two longs: bits 0..31 (types -1..30) and
# 32..63 (types 31..62); btst on a data register takes the bit number modulo 32, so d1 picks the bit in either
LOAD_KEEP_LO, LOAD_KEEP_HI = LOAD_KEEP_MASK & 0xFFFFFFFF, LOAD_KEEP_MASK >> 32
assert TYPES_LAST + 1 < 64
SHIMS2 += f"""
| RIFT: the stored-sound LOAD's keep test, from {LOAD_KEEP_SITE:#010x} by jsr: d0 the stored type
| byte; d1 = 0xff if the type is kept, else 0; d2 as it came (the caller's filter bound
| is a moveb into it).
load_keep:
    move.l  %d2,%sp@-
    move.l  %d0,%d1
    addq.l  #1,%d1
    mvz.b   %d1,%d1
    cmpi.l  #{LOAD_KEEP_LAST + 2},%d1
    bcc.s   1f
    move.l  #{LOAD_KEEP_LO:#x},%d2
    cmpi.l  #32,%d1
    bcs.s   2f
    move.l  #{LOAD_KEEP_HI:#x},%d2
2:  btst    %d1,%d2
    sne     %d1
    move.l  %sp@+,%d2
    rts
1:  moveq   #0,%d1
    move.l  %sp@+,%d2
    rts
"""
FX_GROUP = 5                            # RIFT v0.18: the FX machines (PLATEAU, 24, on), a section of their own
JUNC_GROUP = 6                          # RIFT v0.46 (owner, 2026-12-04): JUNCTION, a section of its own between
                                        # the synths and the FX machines
FX_FIRST = _plt.TYPE
SHIMS2 += f"""
| RIFT v0.18 (owner: "Plateau should be in its own category separated by the horizontal dividing
| lines"): group(type), MACHINE SEL's sections, as {GROUP_FN:#010x} was (its 34 bytes now jump here):
| a negative type 0; the synths 0..3 -> 1; MIDI (4) -> 2; JUNCTION -> {JUNC_GROUP}; the FX machines ({FX_FIRST}..) -> {FX_GROUP}; the
| sample machines {SAMPLER_FIRST}..{SAMPLER_LAST} -> {SAMPLER_GROUP}; every other type -> {SAMPLE_GROUP}. Only d0 and d1.
group_fn:
    moveq   #0,%d0
    move.l  %sp@(4),%d1
    blt.s   9f
    moveq   #1,%d0
    subq.l  #4,%d1
    bcs.s   9f
    moveq   #2,%d0
    tst.l   %d1
    beq.s   9f
    moveq   #{JUNC_GROUP},%d0
    cmpi.l  #{_dgd.TYPE - 4},%d1
    beq.s   9f                                  | (RIFT v0.46: JUNCTION, 22, its own section)
    moveq   #{FX_GROUP},%d0
    cmpi.l  #{FX_FIRST - 4},%d1
    beq.s   9f                                  | (v0.20: PLATEAU alone; CONTOUR, 25, is a synth)
    cmpi.l  #{_cnt.TYPE - 4},%d1
    beq.s   9f                                  | (RIFT: and CONTACT, 27)
    cmpi.l  #{_chr.TYPE - 4},%d1
    beq.s   9f                                  | (RIFT v0.33: and CHORUS, 28)
    moveq   #{SAMPLER_GROUP},%d0
    cmpi.l  #{_smpm.SMEAR_TYPE - 4},%d1
    beq.s   9f                                  | (Multitone: SMEAR, 35, with the sample machines)
    subq.l  #{SAMPLER_FIRST - 4},%d1
    bcs.s   8f
    subq.l  #{SAMPLER_LAST - SAMPLER_FIRST + 1},%d1
    bcs.s   9f
8:  moveq   #{SAMPLE_GROUP},%d0
9:  rts
"""
SHIM2_LABELS = ("canon_valid",) + (("load_keep",) if GONE_TYPES else ()) + ("group_fn",)

# -- 7. getMachineType(track): WaveTone for the UI, the real type for identity ----------
TRACK_TYPE_READ = 0x4004B816            # mvs.b %a0@(222),%d0 ; bra.s exit
TRACK_TYPE_READ_STOCK = bytes.fromhex("712800de6002")
TRACK_TYPE_FN = 0x4004B7F2
TRACK_TYPE_FN_STOCK = bytes.fromhex("2f0a246f00082052" "2f0a20680028" "4e90588f4a806714"
                                    "20522f0a20680028" "4e90588f2040712800de600270ff245f4e75")
# The callers that must see the real type, each an absolute reference to 0x4004b7f2
# (the pc-relative ones in 0x4004b822..0x4004dde0 cannot reach a cave, and are all
# behavioural: the permission test, the parameter reset, the list position).
IDENTITY_SITES = (
    (0x4005A4AC, "47f9", "MACHINE SEL: the current machine's marker (lea into a3)"),
    (0x40071912, "4eb9", "the track's machine name, drawn from the long-name table"),
    (0x4002DB2C, "4eb9", "re-commit of the track's own machine type (0x40031880)"),
    (0x400D5BD6, "4eb9", "the track state message: machine type byte"),
    (0x400D68C2, "4eb9", "an incoming machine type, compared with the track's before commit"),
    # v0.22: TRK + CLEAR (0x40071e80, "CLEAR TRK %d PRESET") re-initialises the sound as
    # the machine it reads here (0x4004d5f0 -> 0x400e7eb0: the type into +0xde, every slot's
    # record through param_set_slot_to_id, which reads ours as WaveTone's); canonical, a
    # cleared PERC, sample or RESONATOR track became WaveTone (the owner's v0.21 report)
    (0x40071EB6, "4eb9", "TRK + CLEAR: the machine the cleared preset is made for"),
)

# -- 7b. getMachineType(model, track) 0x4003134e: the real type -------------------------
# The model-level question -- "what machine does track t have?" -- is 0x4003134e,
# which finds the track and ends in a tail `jmp 0x4004b7f2`. A `jmp`, not a `jsr`,
# so the identity search above never saw it, and the answer came back canonical:
# a Waverider track read as WaveTone to every one of its twelve callers. Four of
# them are MACHINE SEL: the machine it marks and puts the cursor on (view +412,
# set at open, after every commit and on every model change). So YES on WAVERIDER
# wrote 5, and the view at once re-read 1 and marked WAVETONE; a second YES found
# 1 != 5 and committed 5 again; reopening marked WAVETONE (hardware, 2026-09-27;
# `out/fix-select/`, emulator). Three more re-commit the type they read: the track
# swap `0x40041bca`, and the two "restore the old machine" paths `0x400a80f6` /
# `0x400b174c` -- each would turn a Waverider track into a WaveTone one for real.
# The rest ask "is it MIDI?" (compare 4), or hand the type to the SYN overview and
# page accessors (0x400c25f2, 0x400c2652), which read 5 as WaveTone's rows already.
# So the tail jump goes to raw_track, and all twelve see 5.
MODEL_TRACK_TYPE_JMP = 0x40031394      # jmp 0x4004b7f2, the tail of 0x4003134e

# -- 6. the per-machine UI tables (0x42433ad4, 0x42433b24): the SYN pages ---------------
# `pages(type)`, `page(type, n)` and `overview(type)` read five-row tables built
# at boot and fall back to an empty page above 4 -- which is what a type-5 track's
# SYN page showed in the emulator before this. Type 5 reads WaveTone's rows.
CANON_ARG_SITES = (
    (0x400C25F2, "overview descriptor(type): 0x42433b24 + 44 type"),
)
# Milestone 7 (dnfw.waverider.pages): the page count and the page reader answer a
# Waverider track with its own two pages, and the SYN page's label fetch gives it
# its own labels. Everything else behaves as the M5 shims did.
COUNT_SITE = 0x400C2636                 # SYN page count(type): 0x42433ad4[type].count
LABEL_SITE = 0x40064622                 # the SYN page's jsr getShortName(this, id)
LABEL_STOCK = bytes.fromhex("4eb9400372da")
CANON_ARG_STOCK = bytes.fromhex("7204202f0004")
PAGE_SITE = 0x400C2656                  # 0x400c2652: after `move.l %d2,-(%sp) ; moveq #4,%d2`
PAGE_STOCK = bytes.fromhex("222f0008202f000c")
# the SYN page draw (0x40018118), after the grid of a type-1 page: page id 7 (WaveTone's
# OSC page) goes on to draw WaveTone's two oscillator icons at B and F from WAV1/TBL1
# and WAV2/TBL2. A Waverider track is type 1 to it: wr_icons takes the page id test.
ICON_SITE = 0x4001821E                  # moveq #7,%d0 ; cmp.l %d3,%d0 ; bne.w 0x400182c6
ICON_STOCK = bytes.fromhex("7007b083660000a2")
# the same draw, a type-1 page other than page id 9: push the canvas and the view, call
# the grid 0x40017428 (a pc-relative jsr), pop them. wr_grid draws Waverider's own page.
GRID_SITE = 0x40018214
GRID_STOCK = bytes.fromhex("2f022f0a4ebaf20e508f")
# the UI task's loop asks its screen `isDirty()` (0x4011d5d4, the byte at screen +32) once
# a pass, and redraws every view on it when set (0x4011d60a). The stock UI sets it on a
# change: at rest a shown page redraws once a second, and a modulation never redraws it
# (instrument, modview1). wr_poll asks the same question, first setting the byte through
# the stock 0x4011d5de while a modulation marker on Waverider's page would move.
# v0.14, the sample link (csrc/sampler, docs/sampler.md): the SysEx router's hook (the USB
# probe's site, docs/usbprobe.md). v0.14..v0.19 also hooked the frame builder (0x400276a2)
# to put packets in the frame's words 2650..2681; those are the DSP's per-track routing,
# so v0.20 leaves the frame builder stock (LINK_FEED_SITE is kept for the test that says so)
LINK_RX_SITE = 0x4012197A               # lea 0x40207f9e,%a3: F0 00 20 3C, before the compare
# Multitone (2026-12-10): Wishes' test channel (csrc/devtest; dn2-wishes coldfire.py's, measured there in OS 1.12): the
# glass inverted while armed: the panel controller's 8-byte group sender and panel_diff, each entered by a jmp to C that
# replays stock's (glass.S); the fault record: stock 1.12's exception reporter, its first three instructions replaced by
# a jmp to dt_fault_hook (fault.S), which keeps what the reporter was handed in RAM and replays them
GLASS_SEND_SITE = 0x40131F04            # lea -16(%sp),%sp ; movem.l %d2-%d4/%a2,(%sp)
GLASS_SEND_STOCK = bytes.fromhex("4feffff048d7041c")
PANEL_DIFF_SITE = 0x40131FD2            # lea -40(%sp),%sp ; movem.l %d2-%d6/%a2-%a4,(%sp)
PANEL_DIFF_STOCK = bytes.fromhex("4fefffd848d71c7c")
GLASS_WHOLE_SITE = 0x40131F54           # the whole-frame send dt_present calls (lea -28(%sp),%sp ; movem.l ...)
FAULT_SITE = 0x4011ED4A                 # lea -56(%sp),%sp ; movem.l %d2-%d3/%a2-%a5,(%sp) ; movea.l 60(%sp),%a2
FAULT_STOCK = bytes.fromhex("4fefffc848d73c0c246f003c")
LINK_RX_STOCK = bytes.fromhex("47f940207f9e")
LINK_FEED_SITE = 0x400276A2             # lea 0x40006c4a,%a2: the frame is built
LINK_FEED_STOCK = bytes.fromhex("45f940006c4a")
KEY_SLOT = 0x401D4DB8                    # the parameter page view's key handler, in its vtable (v0.15)
KEY_STOCK = 0x40016480                   # stock's: code 2 cycles the pages, the rest to its base
QUANT_SITE = 0x40037BE6                  # the setter's write: movea.l %d0,%a0 ; move.w %d3,14(%a0,%d2.l*2)
QUANT_STOCK = bytes.fromhex("204031832a14")
CLEAR_SITE, CLEAR_STOCK = 0x40071F1E, "4fef001c4a00"   # RIFT v0.4: TRK + CLEAR, after 0x4004d5f0 re-inits the sound
MUTE_SITE, MUTE_STOCK = 0x400275B0, "4eb940134770"   # v0.52: the frame ISR, after its voice loop: jsr 0x40134770 (a copy)
TDM_SITE = 0x40026098                    # the SSI ISR, its transmit fill done: move.l %fp,%d2 ; addi.l #-72,%d2 (v0.16)
TDM_STOCK = bytes.fromhex("240e0682ffffffb8")
# DIRECT JUMP (csrc/jump, docs/jump.md): the PTN view's single cue, the sequencer tick ISR's
# queue test, arming, switch and per-track positions, and the PTN view's key handler
JUMP_CUE_SITE = 0x400FA3A6               # jsr 0x400d9554: the PTN view's one-pattern cue (0x400fa2ea)
JUMP_CUE_STOCK = bytes.fromhex("4eb9400d9554")
JUMP_ISR_SITES = (                       # (site, stock bytes, its symbol, the instruction)
    (0x400DA56A, "123942c5b91e", "jmp_tick", "move.b 0x42c5b91e,%d1: the tick's queue test (tick 2)"),
    (0x400DA5BE, "737942c5bab4", "jmp_arm", "mvs.w 0x42c5bab4,%d1: the change-length test before arming"),
    (0x400DA84A, "43f942c5b9c4", "jmp_switch", "lea 0x42c5b9c4,%a1: the switch's start step"),
    (0x400DAA30, "4879401f6f35", "jmp_tracks", "pea 0x401f6f35: the per-track positions' end"),
)
JUMP_KEY_SLOT = 0x40200CDC               # the PTN view's key handler, in its vtable
JUMP_KEY_STOCK = 0x400FA88A
JUMP_GUARDS = (                          # what the shims jump back to and rely on
    (0x400DA570, "7c027b01bc85", "jmp_tick resumes: moveq #2,%d6 ; mvs.b %d1,%d5 ; cmp.l %d5,%d6"),
    (0x400DA57A, "227942c5bac0", "the queue's path: movea.l 0x42c5bac0,%a1"),
    (0x400DA5C4, "7e01", "jmp_arm's stock way resumes: moveq #1,%d7"),
    (0x400DA636, "23c042c5b9a4", "stock's arming: move.l %d0,0x42c5b9a4 (the next pattern)"),
    (0x400DA850, "4df942c5b9c8", "jmp_switch resumes: lea 0x42c5b9c8,%fp"),
    (0x400DA85C, "23d142c5b9bc", "... then 0x42c5b9bc = (a1): the start step"),
    (0x400DA92E, "1e350800", "the per-track positions read the mode from a5"),
    (0x400DA980, "264d", "... and the tracks from a5 (movea.l %a5,%a3)"),
    (0x400DAA68, "4bf942c5b9ea", "... until a5 is set again (lea 0x42c5b9ea,%a5)"),
    (0x400DAA36, "2f394028c73c", "jmp_tracks resumes: move.l 0x4028c73c,-(%sp)"),
    (0x400FA3AC, "4fef001c", "the cue's caller pops its arguments"),
    (0x400DAA66, "42024bf942c5b9ea", "v0.40: jmp_arm's forced tick ends as stock's ticks past 2 (clr.b %d2 ; lea 0x42c5b9ea,%a5)"),
    (0x400DA580, "42b942c5baac", "v0.40: stock's tick 2 clears the arming (why jmp_tick never takes tick 1)"),
    (0x400DA68E, "4a01660003d4", "v0.40: ... and its ticks past 2 go to 0x400daa66 (tst.b %d1 ; bne.w)"),
)
# v0.40, parameter slides' SLD/SLEN drawn as stock draws RTRG and LEN (csrc/slides/slide.c,
# sl_draw_sld / sl_draw_slen): the stock routines called, and the cell routine's and LEN
# widget's own calls whose arguments they copy
SLIDE_DRAW_GUARDS = (
    (0x40036560, "4fefffec48d7007c", "slides: the widget routine (id, value, ..., canvas, x, y)"),
    (0x400BC578, "4feffff4202f0014", "slides: RTRG's toggle widget (its sheet's frame value >> 8)"),
    (0x40115948, "4e56ff44", "slides: the cell's label text routine"),
    (0x40114b22, "4fefffd4", "slides: the fill / invert routine (the p-lock look)"),
    (0x4011614C, "206f0004", "slides: the box font's set-up"),
    (0x40115FC8, "206f0004", "slides: ... and its release"),
    (0x40114906, "4fefffd4", "slides: the box's rectangle"),
    (0x400CC432, "41f9402a14884879402941a4", "slides: LEN's box: its table and font 0x402941a4"),
    (0x400CC452, "2f0448794021a0e548780002486b0006486a00092f022f034eb94011573c",
     "slides: LEN's box text: centred (2) at (x + 9, y + 6)"),
    (0x40064630, "48794021a0e548794021757142a7487800012f0a486b0009487940291ca02f03",
     "slides: the cell's label: font 0x40291ca0 at (x + 9, y), 'XXXX' wide"),
)
# v0.22, the RECORDER as a screen of its own (csrc/sampler/rec.c): the UI loop's queue
# receive (every key and knob item passes it first), its draw of the screen (the recorder
# over it), and the main key handler's FUNC + VOICE (stock: unison on/off) opening it
UI_POP_SITE = 0x4002F17E                # jsr 0x40001928: the UI queue's receive, in the UI loop
UI_POP_STOCK = bytes.fromhex("4eb940001928")
SCREEN_SITE = 0x4002E4CA                # jsr 0x4011d60a(screen, canvas): the views drawn
SCREEN_STOCK = bytes.fromhex("4eb94011d60a")
# v0.45: the trig LEDs show recorder trigs while the BOUNCE REC panel is up (csrc/sampler/rec.c
# bn_led_walk): the LED compose's walk of the views (0x4002c854's jsr 0x4011d692(screen))
LED_SITE = 0x4002C880
LED_STOCK = bytes.fromhex("4eb94011d692")
REC_COMBO_SITE = 0x4005F008             # the VOICE case's FUNC branch: push, jsr 0x40046bfe (unison)
REC_COMBO_STOCK = bytes.fromhex("2f2a00a44eb940046bfe")
REC_COMBO_EXIT = 0x4005FC50             # the handler's common exit (the key offered to the base)
LFO_MASK_LEA = 0x40039570               # the LFO destination list's lea 0x400dc472,%a2 (v0.22)
LFO_MASK_STOCK = 0x400DC472
KB_REC_SITES = (0x40072D74, 0x40072DCA)    # v0.48: the RECORD key's jsr 0x40055cca (grid recording on?), both toggles
KB_REC_STOCK = bytes.fromhex("4eb940055cca")
KEYNOTES_SITE = 0x40058BE8              # v0.23: KeyboardView's jsr 0x40034460(kbd, &notes, key)
KEYNOTES_STOCK = bytes.fromhex("4eb940034460")
MACHSEL_COLSW_SITE = 0x4005BABE         # v0.35: MACHINE SEL's redraw after LEFT / RIGHT (jsr 0x4011ca9a)
MACHSEL_COLSW_STOCK = bytes.fromhex("4eb94011ca9a")
MACHSEL_COMMIT_SITE = 0x4005BBA0        # v0.30: MACHINE SEL's jsr 0x40031880 (commit(model, track, type, 1, 1))
MACHSEL_COMMIT_STOCK = bytes.fromhex("4eb940031880")
MODAPPLY_SITE = 0x40027196              # v0.25: the per-frame driver's jsr 0x400db390 (apply modulation)
MODAPPLY_STOCK = bytes.fromhex("4eb9400db390")
POLL_SITE = 0x4002E464                  # jsr 0x4011d5d4 (isDirty), its argument the screen
# Multitone (2026-12-10): the data rule 5.2 / 5.3 and the +Drive stamps on stock 1.12 (csrc/mtdata, Wishes' files
# unchanged; Wishes' dnfw.waverider.coldfire has the same sites, measured on 1.12)
MT_LATE_SITE = 0x400CF0F2               # move.l %d0,0x4243989c (the eMMC-ready point, before the working project is read)
MT_LATE_STOCK = bytes.fromhex("23c04243989c")
MT_MRAM_SITE = 0x400BB4A0               # move.l %d0,0x405ce858 (the empty project's "Write project MRAM" request)
MT_MRAM_STOCK = bytes.fromhex("23c0405ce858")
MT_NEXT_SITE = 0x4002F170               # jsr 0x400f2008 (the bank the power-off write fills)
MT_NEXT_STOCK = bytes.fromhex("4eb9400f2008")
MT_SLOT_SITE = 0x40040282               # lea 52(%sp),%sp ; rts (the slot write's one exit)
MT_SLOT_STOCK = bytes.fromhex("4fef00344e75")
MT_LOAD_SITE = 0x4009DD8C               # link.w %fp,#-164 ; movem.l %d2-%d7/%a2-%a5,(%sp) (ProjectManager's load)
MT_LOAD_STOCK = bytes.fromhex("4e56ff5c48d73cfc")
MT_WP_SITE = 0x4012D888                 # lea -24(%sp),%sp ; movem.l %d2-%d5,(%sp) (MmcFs's isWriteProtected)
MT_WP_STOCK = bytes.fromhex("4fefffe848d7003c")
# v0.38: per-project pools (csrc/sampler/pools.c, hooks.S, docs/project-pools.md): the OS's
# project LOAD 0x40042E6E (its entry, its success where it sets the slot, its exit) and NEW
# 0x400428C0 (where it sets the slot), each a jmp to a cave that replays what it replaced
PJ_BEGIN_SITE = 0x40042E6E              # lea -36(%sp),%sp ; movem.l %d2-%d5/%a2,(%sp)
PJ_BEGIN_STOCK = bytes.fromhex("4fefffdc48d7043c")
PJ_LOADED_SITE = 0x40042ED2             # move.l %d5,-(%sp) ; move.l %d3,-(%sp) ; jsr 0x4003eb62
PJ_LOADED_STOCK = bytes.fromhex("2f052f034ebabc8a")
PJ_END_SITE = 0x40042EE6                # move.b %d4,%d0 ; movem.l (%sp),%d2-%d5/%a2 ; lea 36(%sp),%sp
PJ_END_STOCK = bytes.fromhex("10044cd7043c4fef0024")
PJ_NEW_SITE = 0x40042AF0                # move.l 12(%fp),(%sp) ; move.l %a2,-(%sp) ; jsr 0x4003eb62
PJ_NEW_STOCK = bytes.fromhex("2eae000c2f0a4ebac06a")
POLL_STOCK = bytes.fromhex("4eb94011d5d4")


def _cave_free(content: bytes, cave: tuple[int, int]) -> None:
    at, cap = cave
    if any(_read(content, at - 4, cap + 8)):
        raise ComposeError(f"the cave at {at:#010x} (+{cap}) is not free")


_ONE_LINE_TABLE = __import__("re").compile(r"^static (const [\w ]+?(?: \*const)? ?\**)(\w+)((?:\[[^=\]]*\])+) = (.*;)(\s*(?://.*|/\*.*\*/))?$")


def one_copy(header: str) -> str:
    """RIFT v0.36: the generated header's one-line `static const` tables, defined once (page.c defines
    WR_GEN_TABLES) and declared `extern` everywhere else. Each was compiled into every file that used it:
    four copies of a machine's names, labels and choices (about 20 KB of the C chunk)."""
    out, depth = [], 0
    for line in header.split("\n"):
        t = line.lstrip()
        if t.startswith("#if"):
            depth += 1
        elif t.startswith("#endif"):
            depth -= 1
        m = _ONE_LINE_TABLE.match(line) if depth == 0 else None    # (inside an #if: a file's own, as it was)
        if not m:
            out.append(line)
            continue
        ty, name, dims, init, _c = m.groups()
        out += ["#ifdef WR_GEN_TABLES", f"{ty.rstrip()} {name}{dims} = {init}", "#else",
                f"extern {ty.rstrip()} {name}{dims};", "#endif"]
    return "\n".join(out)



def compose(stock: bytes, assemble, compile_c) -> dict:
    """-> {"content", "edits", "layout", "chunk"}. ASSEMBLE(source, base=...) -> bytes;
    COMPILE_C(header, base=...) -> (image, symbols, bss): csrc/waverider/page.c linked at
    BASE with `header` as its generated `wr_gen.h`."""
    content = bytearray(stock)
    for va, want, why in GUARDS:
        _need(content, va, bytes.fromhex(want), why)
    edits: list[Edit] = []

    # Milestone 7: Waverider's pages, as one platform CODE chunk in RAM (pages.LOAD)
    # the C page renderer first (the assembly calls it), at C_LOAD
    from .. import slides as SL
    from .. import modversion                   # v0.39: the mod's version (VERSION), shown at the browser's top
    from . import tunings as TU                 # v0.61: the factory tunings
    from ..glass import pages as glass_pages
    cimage, csyms, cbss = compile_c(one_copy(pages.c_header() + glass_pages.c_header() + SL.c_header(stock) + TU.c_header()
                                             + modversion.c_define()),
                                     base=pages.C_LOAD)
    import os as _os
    if _os.environ.get("WR_ALL_SYMS"):          # RIFT v0.31: every C symbol, statics too (emu_cf_profile's map)
        import json as _json, pathlib as _pl
        _pl.Path(_os.environ["WR_ALL_SYMS"]).write_text(_json.dumps(csyms, indent=0))
    if cbss:
        raise ComposeError(f"the page renderer has {cbss} bytes of BSS; nothing zeroes it")
    if pages.C_LOAD + len(cimage) > pages.MT_DMA_SECS:   # (2026-12-12: the span's top 6 KB are the DMA sectors)
        raise ComposeError(f"the page renderer ({len(cimage)} B) runs into the DMA sectors at {pages.MT_DMA_SECS:#010x}")
    ptable = "\n    .align 2\n" + "\n".join(f"    .long {n}" for n in pages.LABELS_OUT) + "\n"
    pblob = assemble(pages.source(csyms["wr_page_draw"], csyms["wr_cell"]) + ptable, base=pages.LOAD)
    asm = pblob[:-4 * len(pages.LABELS_OUT)]
    if pages.LOAD + len(asm) > PAGES_END:
        raise ComposeError(f"the pages assembly ({len(asm)} B) runs past {PAGES_END:#010x}")
    chunk = asm
    playout = dict(zip(pages.LABELS_OUT, struct.unpack(f">{len(pages.LABELS_OUT)}I",
                                                       pblob[-4 * len(pages.LABELS_OUT):])))

    def edit(va: int, new: bytes, what: str, stock_bytes: bytes | None = None) -> None:
        old = _read(content, va, len(new)) if stock_bytes is None else stock_bytes
        _need(content, va, old, what)
        content[va - BASE:va - BASE + len(new)] = new
        edits.append(Edit(va, old, new, what))

    # the machines chunk (RAM, MCHUNK): the shims, the names, the name table, the
    # attribute rows, the list -- what W5 kept in three caves, for two machines now
    _need(content, LIST_STOCK_VA, b"".join(_long(t) for t in LIST_STOCK), "the MACHINE SEL list")
    names_rows = _read(content, NAMES_STOCK_VA, NAME_ROW * 5)
    attr_rows = _read(content, ATTR_STOCK_VA, ATTR_ROW * 5)
    strings = "\n".join(f'name_long_{t}:\n    .asciz "{MACHINE_NAMES[t][0]}"\n'
                        f'name_short_{t}:\n    .asciz "{MACHINE_NAMES[t][1]}"' for t in NEW_TYPES)
    labels = SHIM_LABELS + SHIM2_LABELS + tuple(f"name_{c}_{t}" for t in NEW_TYPES
                                                for c in ("long", "short")) + ("mdata",)
    table = "\n    .align 2\n" + "\n".join(f"    .long {n}" for n in labels) + "\n"
    src = SHIMS + SHIMS2 + "\n" + strings + "\n    .align 2\nmdata:\n" + table
    blob = assemble(src, base=MCHUNK)
    head = blob[:-4 * len(labels)]
    layout = dict(zip(labels, struct.unpack(f">{len(labels)}I", blob[-4 * len(labels):])))
    if layout["mdata"] != MCHUNK + len(head):
        raise ComposeError("the machines chunk's data does not follow its code")
    layout["long_name"], layout["short_name"] = layout["name_long_5"], layout["name_short_5"]
    rows = bytearray(names_rows)
    for t in NEW_TYPES:
        rows += _long(layout[f"name_long_{t}"]) + _long(layout[f"name_short_{t}"]) + _long(0)
    n_rows = 5 + len(NEW_TYPES)
    layout["names"] = layout["mdata"]
    layout["attributes"] = layout["names"] + NAME_ROW * n_rows
    layout["list"] = layout["attributes"] + ATTR_ROW * n_rows
    clone_attr = attr_rows[ATTR_ROW * CLONE:ATTR_ROW * (CLONE + 1)]
    mchunk = (head + bytes(rows) + attr_rows + clone_attr * len(NEW_TYPES)
              + b"".join(_long(t) for t in LIST_NEW))
    if MCHUNK + len(mchunk) > MCHUNK_END:
        raise ComposeError(f"the machines chunk ends past {MCHUNK_END:#010x}")
    layout["mchunk_code_end"] = layout["mdata"]
    top = TYPES_LAST                            # the highest type with a row
    if NEW_TYPES != tuple(range(NEW_TYPE, top + 1)):
        raise ComposeError("the new types must be one run from 5: each has a row")

    # 1. the list: its length is LIST_NEW's, so a seventh machine is one entry there
    n = len(LIST_NEW)
    edit(LIST_ALLOC, bytes.fromhex("4878") + struct.pack(">H", 4 * n),
         f"MACHINE SEL list: storage for {n} longs", bytes.fromhex("48780014"))
    edit(LIST_END, bytes.fromhex("4879") + _long(layout["list"] + 4 * n),
         "MACHINE SEL list: the copy's end", bytes.fromhex("4879") + _long(LIST_STOCK_VA + 20))
    edit(LIST_CAP, bytes.fromhex("41e8") + struct.pack(">H", 4 * n),
         f"MACHINE SEL list: the vector's capacity, {n} longs", bytes.fromhex("41e80014"))
    edit(LIST_BEGIN, bytes.fromhex("4879") + _long(layout["list"]),
         "MACHINE SEL list: the copy's start", bytes.fromhex("4879") + _long(LIST_STOCK_VA))
    edit(GROUP_FN, bytes.fromhex("4ef9") + _long(layout["group_fn"]) + bytes.fromhex("4e71") * 14,
         f"the MACHINE SEL group: our synth machines ({SAMPLE_GROUP}), the sample machines ({SAMPLER_GROUP}) "
         f"and (RIFT v0.18) the FX machines ({FX_GROUP}) are sections of their own, divided off like MIDI "
         "(group_fn, in the machines chunk)", GROUP_STOCK)

    # 2. the names
    for bound, base, op, col in NAME_SITES:
        edit(bound, bytes([0x72, top]), f"name column {col // 4}: bound 4 -> {top}",
             bytes.fromhex("7204"))
        edit(base + 2, _long(layout["names"] + col),
             f"name column {col // 4}: the {n_rows}-row table", _long(NAMES_STOCK_VA + col))
        _need(content, base, bytes.fromhex(op), "the name accessor's base instruction")

    # 3. the attribute rows
    for bound in ATTR_BOUNDS:
        edit(bound, bytes([0x74 if bound == 0x400DC300 else 0x72, top]),
             f"attribute rows: bound 4 -> {top}",
             bytes.fromhex("7404" if bound == 0x400DC300 else "7204"))
    for site, col in ATTR_BASES:
        _need(content, site, bytes.fromhex("41f9"), "the attribute accessor's lea")
        edit(site + 2, _long(layout["attributes"] + col), f"attribute rows: the {n_rows}-row copy",
             _long(ATTR_STOCK_VA + col))

    # 5. the stored-sound LOAD keeps type 5 (stock turns it into FM Tone). Multitone (2026-12-10): the record
    # carrier's LOAD stub owns these bytes and replays `moveq #top + 2,%d2` (carrier.py, csrc/wishes/hooks.S
    # WR_LOAD_BOUND), so no edit of its own here
    _need(content, LOAD_BOUND, bytes.fromhex("7406"), "stored-sound LOAD: stock's bound (the carrier replays ours)")

    # 5b. RIFT: the keep test reads a set, not a bound (the gone engines load as FM Tone)
    if GONE_TYPES:
        edit(LOAD_KEEP_SITE, bytes.fromhex("4eb9") + _long(layout["load_keep"]) + bytes.fromhex("4e714e71"),
             "stored-sound LOAD: the keep test is load_keep's set (RIFT: PERC and the Monomachine "
             "machines load as FM Tone)", LOAD_KEEP_STOCK)

    # 4. slot_to_id
    edit(SLOT_HOOK, bytes.fromhex("4ef9") + _long(layout["slot_shim"]) + bytes.fromhex("4e71"),
         "param_set_slot_to_id: detour to the shim", SLOT_HOOK_STOCK)

    # 6. the SYN page tables
    for site, what in CANON_ARG_SITES:
        edit(site, bytes.fromhex("4eb9") + _long(layout["canon_arg"]),
             f"{what}: type 5 reads WaveTone's row", CANON_ARG_STOCK)
    edit(COUNT_SITE, bytes.fromhex("4eb9") + _long(playout["wr_count"]),
         "SYN page count(type): 2 for a Waverider track (M7); otherwise type 5 reads WaveTone's",
         CANON_ARG_STOCK)
    edit(PAGE_SITE, bytes.fromhex("4eb9") + _long(playout["wr_page"]) + bytes.fromhex("4e71"),
         "SYN page(type, n): Waverider's own pages for a Waverider track (M7); otherwise "
         "type 5 reads WaveTone's", PAGE_STOCK)
    edit(LABEL_SITE, bytes.fromhex("4eb9") + _long(playout["wr_label"]),
         "the SYN page's label fetch: Waverider's labels for a Waverider track (M7)", LABEL_STOCK)
    edit(GRID_SITE, bytes.fromhex("4eb9") + _long(playout["wr_grid"]) + bytes.fromhex("4e714e71"),
         "the SYN page draw: Waverider's own page for a Waverider track (M8.1)", GRID_STOCK)
    edit(pages.CELL_EXIT, bytes.fromhex("4ef9") + _long(playout["wr_cell_tail"]) + bytes.fromhex("4e714e71"),
         "a stock page cell's widget (0x4006448a): its exit through wr_cell_tail, which draws "
         "parameter slides' marks (v0.45: no longer PING's TYPE)", bytes.fromhex(pages.CELL_EXIT_STOCK))
    edit(pages.ID9_SITE, bytes.fromhex("4eb9") + _long(playout["wr_id9"]),
         "the SYN page draw: a CZ track's third page (id 9 to the draw) to wr_grid, not "
         "WaveTone's page-3 grid", bytes.fromhex(pages.ID9_STOCK))
    edit(ICON_SITE, bytes.fromhex("4eb9") + _long(playout["wr_icons"]) + bytes.fromhex("4e71"),
         "the SYN page draw: no WaveTone oscillator icons on a Waverider track (M7)", ICON_STOCK)
    _need(content, PAGE_SITE - 4, bytes.fromhex("2f027404"), "0x400c2652's push of d2 and its bound")
    _need(content, POLL_SITE - 2, bytes.fromhex("2f0a"), "the UI loop pushes the screen")
    _need(content, POLL_SITE + 6, bytes.fromhex("588f4a00"), "... and tests the answer's low byte")
    edit(POLL_SITE, bytes.fromhex("4eb9") + _long(csyms["wr_poll"]),
         "the UI loop's redraw test: wr_poll asks for a redraw while a modulation marker on "
         "Waverider's page would move, then answers as stock", POLL_STOCK)

    # Multitone (2026-12-10, spec/data-rule.md 5.2 / 5.3, spec/envelope.md 6; csrc/mtdata, csrc/sampler/mtrift.c,
    # mtlate.S): the working project checked at power-on and held while its firmware is not compatible, a slot's
    # project checked before a LOAD (read-only when opened anyway), and the +Drive stamps after stock's writes
    _need(content, MT_LATE_SITE + 6, bytes.fromhex("7040"), "the boot goes on: moveq #64,%d0")
    edit(MT_LATE_SITE, bytes.fromhex("4eb9") + _long(csyms["rift_late"]),
         "the eMMC-ready point: replayed, then Multitone's check of the working project (mt112_boot)", MT_LATE_STOCK)
    _need(content, MT_MRAM_SITE + 6, bytes.fromhex("242effe84e5e4e75"),
          "the empty project's end goes on: move.l -24(%fp),%d2 ; unlk ; rts")
    edit(MT_MRAM_SITE, bytes.fromhex("4eb9") + _long(csyms["mt112_mram_store"]),
         "the empty project's MRAM request: stock's, held back while Multitone holds the working project",
         MT_MRAM_STOCK)
    _need(content, MT_NEXT_SITE + 6, bytes.fromhex("588f48794059e214"),
          "the application task goes on: addq.l #4,%sp ; pea 0x4059e214")
    edit(MT_NEXT_SITE, bytes.fromhex("4eb9") + _long(csyms["mt112_next"]),
         "the power-off write's bank picked: stock's, deferred while Multitone holds the working project",
         MT_NEXT_STOCK)
    _need(content, MT_SLOT_SITE - 4, bytes.fromhex("4cd77c1c"), "the slot write's exit: movem.l (%sp),... before")
    edit(MT_SLOT_SITE, bytes.fromhex("4ef9") + _long(csyms["mt112_slot_tail"]),
         "the slot write's exit: replayed, then the slot's Multitone stamp (a write that succeeded)", MT_SLOT_STOCK)
    _need(content, MT_LOAD_SITE + 8, bytes.fromhex("242e0010"), "the load goes on: move.l 16(%fp),%d2")
    _need(content, MT_WP_SITE + 8, bytes.fromhex("282f001c"), "isWriteProtected goes on: move.l 28(%sp),%d4 (fs)")
    edit(MT_LOAD_SITE, bytes.fromhex("4ef9") + _long(csyms["mt_slotchk_load_hook"]) + bytes.fromhex("4e71"),
         "the project LOAD's entry: a slot project made by a firmware not compatible is asked about first "
         "(MADE WITH ... / OPEN READ-ONLY?), the load kept until YES", MT_LOAD_STOCK)
    edit(MT_WP_SITE, bytes.fromhex("4ef9") + _long(csyms["mt_ro_wp_hook"]) + bytes.fromhex("4e71"),
         "isWriteProtected: a slot opened read-only this session answers 1 (stock's own refusals)", MT_WP_STOCK)
    for name in ("mt112_armed", "mt112_state", "mt112_asked", "mt112_verdict", "mt112_bank", "mt112_unsaved",
                 "mt112_mram_held", "mt112_next_held", "mt112_loads", "mt112_ws_writes", "mt112_slot_writes",
                 "mt112_fails", "mt112_ws_last", "mt112_boot", "wr_q_idle", "wr_q_dirty", "wr_q_late",
                 "mt_ro_bits", "mt_sc_state", "mt_sc_slot", "mt_sc_why", "mt_sc_checks", "mt_sc_asks", "mt_sc_yes",
                 "mt_sc_no", "mt_sc_loads", "mt_sc_skips", "mt_ro_refusals", "mt112_poll", "mt112_next",
                 "mt112_mram_d0", "mt112_mram_store", "mt112_slot_tail", "mt112_slot_written", "mt_slotchk_load_hook",
                 "mt_ro_wp_hook", "mt_slotchk_poll", "wr_quest_poll", "rift_late", "mt_sc_line"):
        layout[name] = csyms[name]              # Multitone: what an emulator check reads (Wishes' emu_wsguard.py, emu_slotchk.py)

    # v0.22: the RECORDER's screen -- its keys and knobs, its draw, FUNC + VOICE
    _need(content, UI_POP_SITE - 6, bytes.fromhex("48794059e214"), "the UI loop pushes its queue")
    _need(content, UI_POP_SITE + 6, bytes.fromhex("588f72292440"), "... then takes the item: moveq #41 ; movea d0,a2")
    edit(UI_POP_SITE, bytes.fromhex("4eb9") + _long(csyms["smp_ui_pop"]),
         "the UI loop's queue receive: smp_ui_pop takes the recorder's keys and knobs while "
         "it is up, and the sample list's UP/DOWN; everything else as stock", UI_POP_STOCK)
    _need(content, SCREEN_SITE - 4, bytes.fromhex("2f0b2f0a"), "the UI loop pushes canvas, screen")
    edit(SCREEN_SITE, bytes.fromhex("4eb9") + _long(csyms["wr_screen"]),
         "the UI loop's draw of its screen: stock's, then the RECORDER over it while it is up",
         SCREEN_STOCK)
    edit(LED_SITE, bytes.fromhex("4eb9") + _long(csyms["bn_led_walk"]),
         "the LED compose's walk of the views: bn_led_walk claims the 16 trig LEDs for the "
         "page's recorder trigs while the BOUNCE REC panel is up, then stock's walk", LED_STOCK)
    _need(content, REC_COMBO_SITE - 4, bytes.fromhex("60000ff4"), "the VOICE case without FUNC ends just before")
    _need(content, REC_COMBO_EXIT, bytes.fromhex("2f022f0a4eb94011c954"), "the key handler's common exit")
    disp = REC_COMBO_EXIT - (REC_COMBO_SITE + 8)
    edit(REC_COMBO_SITE, bytes.fromhex("4eb9") + _long(csyms["rec_combo"]) + bytes.fromhex("6000")
         + disp.to_bytes(2, "big"),
         "FUNC + VOICE: the RECORDER opens or closes (stock: unison on/off; VOICE alone "
         "still opens its menu)", REC_COMBO_STOCK)

    # v0.23: SLICES: in KEYBOARD mode a SLICE track (SLCE NOTE) plays slice k on trig k
    _need(content, KEYNOTES_SITE - 8, bytes.fromhex("2f04486effd42f00"), "the KeyboardView pushes key, &notes, view")
    edit(KEYNOTES_SITE, bytes.fromhex("4eb9") + _long(csyms["slc_keynotes"]),
         "a trig key's notes in KEYBOARD mode: on a SLICE track (SLCE NOTE) slice k, else stock's",
         KEYNOTES_STOCK)

    # v0.48 (owner): KEYBOARD mode survives grid recording. Stock keeps KEYBOARD's state when
    # RECORD turns grid recording on and gives it back only when a held RECORD is let go; a
    # second press turned grid recording off and left KEYBOARD off (seen in the emulator).
    # kb_rec_hook (sampler/hooks.S) asks the same question and gives KEYBOARD back as stock's
    # release path does.
    for site in KB_REC_SITES:
        _need(content, site - 4, bytes.fromhex("2f2a006c"), "the RECORD key's handler pushes its recorder")
        _need(content, site + 6, bytes.fromhex("4fef00104a00"), "the handler pops three arguments and tests the answer")
        edit(site, bytes.fromhex("4eb9") + _long(csyms["kb_rec_hook"]),
             "RECORD's toggle: grid recording off gives KEYBOARD back (v0.48)", KB_REC_STOCK)

    # v0.30: MACHINE SEL from one sample machine to another keeps SAMP (owner's request: the
    # commit resets the sound to the machine's defaults, SAMP to OFF; measured in the emulator)
    edit(MACHSEL_COLSW_SITE, bytes.fromhex("4eb9") + _long(layout["colsw"]),
         "MACHINE SEL LEFT / RIGHT: the cursor on the column's current machine, the scroll "
         "following it (v0.35: an empty FLTR column after RIGHT from a machine low in the list)",
         MACHSEL_COLSW_STOCK)
    edit(MACHSEL_COMMIT_SITE, bytes.fromhex("4eb9") + _long(csyms["smp_machine_commit"]),
         "MACHINE SEL's commit: between two sample machines SAMP is kept (rec.c)", MACHSEL_COMMIT_STOCK)

    # RIFT v0.44: ROUTE AUDIO TO (kittito's): SETUP's TRACK section gets the item first, and TRACK LAYERING's
    # view, made by it, is drawn, keyed and lit by route.c (its vtable's draw, key and LED slots, the thunk)
    for va, want, why in ROUTE_GUARDS:
        _need(content, va, bytes.fromhex(want), why)
    for va, stock_hex, sym, what in ROUTE_SITES:
        edit(va, bytes.fromhex("4eb9") + _long(csyms[sym]), what, bytes.fromhex(stock_hex))
    for va, stock_ptr, sym, what in ROUTE_SLOTS:
        edit(va, _long(csyms[sym]), what, _long(stock_ptr))
    for name in ("ro_mask", "ro_words", "ro_cur", "ro_gen", "ro_view", "ro_held", "ro_refused", "ro_toggles",
                 "ro_solves", "ro_said", "smp_ro_sends", "ro_open", "ro_load", "ro_draw", "ro_noted"):   # (ro_draw: emu_route_screen counts the draws)
        layout[name] = csyms[name]

    # v0.25: modulation on SAMP steps through the loaded samples (link.c, smp_mod_apply)
    _need(content, MODAPPLY_SITE - 4, bytes.fromhex("2f002440"), "the driver pushes the mirror (move.l %d0,-(sp); movea.l %d0,%a2)")
    edit(MODAPPLY_SITE, bytes.fromhex("4eb9") + _long(csyms["smp_mod_apply"]),
         "the per-frame modulation apply: stock's 0x400db390, then a sample machine's modulated SAMP "
         "moved through the loaded slots", MODAPPLY_STOCK)

    # v0.22: the LFOs' destination list leaves out the WaveTone records our machines do not use
    _need(content, LFO_MASK_LEA, bytes.fromhex("45f9400dc472"), "the destination list: lea 0x400dc472,%a2")
    _need(content, LFO_MASK_LEA + 0x30, bytes.fromhex("4e92"), "... called once a slot (jsr %a2@)")
    edit(LFO_MASK_LEA + 2, _long(csyms["wr_lfo_mask"]),
         "the LFO destination list's mask lookup: wr_lfo_mask answers 0 for a record our "
         "machine leaves unused (named -), stock's 0x400dc472 for everything else",
         _long(LFO_MASK_STOCK))

    # v0.38: per-project pools: the four detours, entered by jmp (the stack as stock left it)
    _need(content, PJ_BEGIN_SITE + 8, bytes.fromhex("262f0028"), "the load goes on: move.l 40(%sp),%d3")
    _need(content, PJ_LOADED_SITE - 2, bytes.fromhex("67de"), "the load's success test just before")
    _need(content, PJ_LOADED_SITE + 8, bytes.fromhex("42a72f03"), "the load goes on: clr.l -(%sp) ; move.l %d3,-(%sp)")
    _need(content, PJ_END_SITE + 10, bytes.fromhex("4e75"), "the load's rts")
    _need(content, PJ_NEW_SITE + 10, bytes.fromhex("42a72f0a"), "NEW goes on: clr.l -(%sp) ; move.l %a2,-(%sp)")
    _need(content, 0x400428C0, bytes.fromhex("4e56ffa848d71c3c"), "NEW's entry: link.w %fp,#-88 (12(%fp) its slot)")
    edit(PJ_BEGIN_SITE, bytes.fromhex("4ef9") + _long(csyms["smp_pj_begin_hook"]) + bytes.fromhex("4e71"),
         "the project LOAD's entry: counted, and the DSP's directory emptied at once (per-project pools)",
         PJ_BEGIN_STOCK)
    edit(PJ_LOADED_SITE, bytes.fromhex("4ef9") + _long(csyms["smp_pj_loaded_hook"]) + bytes.fromhex("4e71"),
         "the project LOAD's success: the slot set as stock, then noted for the pools' switch",
         PJ_LOADED_STOCK)
    edit(PJ_END_SITE, bytes.fromhex("4ef9") + _long(csyms["smp_pj_end_hook"]) + bytes.fromhex("4e714e71"),
         "the project LOAD's exit: counted (a LOAD that failed gives the pool back)", PJ_END_STOCK)
    edit(PJ_NEW_SITE, bytes.fromhex("4ef9") + _long(csyms["smp_pj_new_hook"]) + bytes.fromhex("4e714e71"),
         "NEW project: the slot set as stock, then noted (an empty pool, the owner's decision 1)",
         PJ_NEW_STOCK)

    # the sample link: SysEx in (v0.14); out over the TDM link alone (v0.20)
    edit(LINK_RX_SITE, bytes.fromhex("4eb9") + _long(csyms["smp_rx_hook"]),
         "the SysEx router: the sample link's requests (F0 00 20 3C 7D 01) to smp_rx", LINK_RX_STOCK)

    # the fast link (v0.16): the SSI ISR, its transmit fill done, through smp_tdm_hook
    _need(content, TDM_SITE + 8, bytes.fromhex("2f024eb94012a7c6"), "the ISR goes on: push d2 ; jsr 0x4012a7c6")
    edit(TDM_SITE, bytes.fromhex("4eb9") + _long(csyms["smp_tdm_hook"]) + bytes.fromhex("4e71"),
         "the SSI audio ISR after its transmit fill: smp_tdm writes the sample link's packet "
         "into TDM slots 8..15 and reads the DSP's from slots 14..15", TDM_STOCK)

    for va, want, why in SLIDE_DRAW_GUARDS:
        _need(content, va, bytes.fromhex(want), why)

    # DIRECT JUMP (csrc/jump, docs/jump.md): off unless PTN + YES turns it on
    for va, want, why in JUMP_GUARDS:
        _need(content, va, bytes.fromhex(want), why)
    edit(JUMP_CUE_SITE, bytes.fromhex("4eb9") + _long(csyms["jmp_cue"]),
         "DIRECT JUMP: the PTN view's one-pattern cue: stock's, then armed if the setting is on "
         "and the sequencer plays", JUMP_CUE_STOCK)
    for va, stock_hex, sym, what in JUMP_ISR_SITES:
        edit(va, bytes.fromhex("4ef9") + _long(csyms[sym]),
             f"DIRECT JUMP, the sequencer tick: {what} -> {sym}, which replays it", bytes.fromhex(stock_hex))
    edit(JUMP_KEY_SLOT, _long(csyms["jmp_key"]),
         "DIRECT JUMP: the PTN view's key handler (vtable): PTN held + YES / NO sets it on / off; "
         "everything else to stock's 0x400fa88a", _long(JUMP_KEY_STOCK))

    # the RECORDER page's YES (v0.15): the parameter page's key handler through smp_key,
    # which takes YES on that page and hands everything else to stock's
    edit(KEY_SLOT, _long(csyms["smp_key"]),
         "the parameter page's key handler (vtable): smp_key, YES on the sample machines' "
         "RECORDER page records; every other key and page goes on to stock's 0x40016480",
         _long(KEY_STOCK))

    # one detent a choice (v0.15): the setter's write through smp_quant_hook
    _need(content, QUANT_SITE - 4, bytes.fromhex("4e90588f"), "the setter's jsr %a0@ ; addq #4 before its write")
    _need(content, QUANT_SITE + 6, bytes.fromhex("4a07"), "... and its tst.b %d7 after")
    edit(QUANT_SITE, bytes.fromhex("4eb9") + _long(csyms["smp_quant_hook"]),
         "the parameter setter's write: smp_quant moves a sample machine's few-choice "
         "control one choice a detent, then writes as stock", QUANT_STOCK)

    # 7. getMachineType(track): WaveTone for the UI, the real type where it is identity
    _need(content, TRACK_TYPE_FN, TRACK_TYPE_FN_STOCK, "getMachineType(track), as raw_track copies it")
    edit(TRACK_TYPE_READ, bytes.fromhex("4ef9") + _long(layout["canon_track"]),
         "getMachineType(track): type 5 is reported as WaveTone", TRACK_TYPE_READ_STOCK)
    for op_va, op, what in IDENTITY_SITES:
        _need(content, op_va, bytes.fromhex(op), f"{what}: the instruction")
        edit(op_va + 2, _long(layout["raw_track"]), f"{what}: asks for the real type",
             _long(TRACK_TYPE_FN))

    # 7b. getMachineType(model, track): the real type, for MACHINE SEL and the re-commits
    _need(content, MODEL_TRACK_TYPE_JMP, bytes.fromhex("4ef9"), "0x4003134e's tail jump")
    edit(MODEL_TRACK_TYPE_JMP + 2, _long(layout["raw_track"]),
         "getMachineType(model, track) 0x4003134e: the real type (MACHINE SEL's marker and "
         "cursor, the track swap, the machine restores)", _long(TRACK_TYPE_FN))

    # 8. the sound's "is this parameter mine?"
    _need(content, VALID_SITE + len(VALID_STOCK), VALID_NEXT, "the ownership test's record-page call")
    edit(VALID_SITE, bytes.fromhex("4eb9") + _long(layout["canon_valid"]),
         "the sound's parameter-ownership test: type 5 owns WaveTone's machine parameters",
         VALID_STOCK)
    # parameter slides (csrc/slides, dnfw.slides, docs/slides.md): the per-voice note block
    # and the lock applier (the trig's slide starts), the frame's smoother (every slide one
    # frame on), the lock-list builder (the step's SLD/SLEN), the step clear, the lock table's
    # LOAD and SAVE (our records' stored ids)
    edit(SL.PRE_SITE, bytes.fromhex("4eb9") + _long(csyms["sl_pre_hook"]),
         "slides: a note's voice in the frame ISR: sl_pre keeps the track's values before the trig",
         bytes.fromhex(SL.PRE_STOCK))
    _need(content, SL.PRE_SITE + 6, bytes.fromhex("49ec05ee670e"), "... then lea 1518(%a4),%a4 ; beq.s")
    edit(SL.APPLY_SITE, bytes.fromhex("4ef9") + _long(csyms["sl_apply"]) + bytes.fromhex("4e71"),
         "slides: the lock applier 0x400db1f6 through sl_apply (stock's, then the trig's slide)",
         bytes.fromhex(SL.APPLY_STOCK))
    # v0.52 MUTE SRC (rectrig.c ms_frame): the frame ISR's first copy after its voice loop (the
    # loop that writes each voice's LEVEL, slots and routing into the frame, 0x400274fa..0x4002759e)
    # through ms_frame: stock's copy, then the muted tracks' voices' LEVEL and FX sends faded to 0
    # RIFT v0.4: TRK + CLEAR (0x40071e80): after 0x4004d5f0 has re-initialised the sound from stock's
    # record defaults, a FASCIA or ORGAN track gets its own (hooks.S fsc_clear_hook, rec.c fsc_cleared)
    _need(content, CLEAR_SITE - 6, bytes.fromhex("4eb94004d5f0"), "TRK + CLEAR's jsr 0x4004d5f0 (the sound re-initialised)")
    edit(CLEAR_SITE, bytes.fromhex("4eb9") + _long(csyms["fsc_clear_hook"]),
         "TRK + CLEAR: a cleared FASCIA or ORGAN track gets its machine's defaults, not stock's (fsc_clear_hook)",
         bytes.fromhex(CLEAR_STOCK))
    _need(content, MUTE_SITE - 18, bytes.fromhex("6600ff5a4878000e486a0cf448798000685a"),
          "the voice loop's end, then the copy's three arguments")
    edit(MUTE_SITE, bytes.fromhex("4eb9") + _long(csyms["ms_frame"]),
         "FLEX MUTE SRC: the frame ISR's copy after the voice loop through ms_frame (stock's copy, then "
         "the muted tracks' LEVEL and sends)", bytes.fromhex(MUTE_STOCK))
    _need(content, SL.SMOOTH_SITE - 10, bytes.fromhex("487980003af02d42ff64"), "the ISR pushes the smoother's source")
    edit(SL.SMOOTH_SITE, bytes.fromhex("4eb9") + _long(csyms["sl_smooth"]),
         "slides: the frame's smoother through sl_smooth (stock's, then every slide one frame on)",
         bytes.fromhex(SL.SMOOTH_STOCK))
    edit(SL.BUILD_SITE, bytes.fromhex("4ef9") + _long(csyms["sl_build"]),
         "slides: the lock-list builder through sl_build (stock's, then the step's SLD/SLEN)",
         bytes.fromhex(SL.BUILD_STOCK))
    edit(SL.CLEAR_SITE, bytes.fromhex("4ef9") + _long(csyms["sl_clear"]) + bytes.fromhex("4e71"),
         "slides: clearing a step's locks clears its SLD/SLEN too", bytes.fromhex(SL.CLEAR_STOCK))
    edit(SL.LOAD_SITE, bytes.fromhex("4ef9") + _long(csyms["sl_load"]) + bytes.fromhex("4e71"),
         "slides: a pattern's lock table LOAD keeps SLD/SLEN records (ids 200/201)",
         bytes.fromhex(SL.LOAD_STOCK))
    edit(SL.SAVE_SITE, bytes.fromhex("4ef9") + _long(csyms["sl_save"]) + bytes.fromhex("4e71"),
         "slides: a pattern's lock table SAVE stores SLD/SLEN records as ids 200/201",
         bytes.fromhex(SL.SAVE_STOCK))
    for va, stock_hex, label in SL.PASTE_SITES:    # v0.40: copy and paste carry SLD/SLEN
        n = len(stock_hex) // 2
        edit(va, bytes.fromhex("4eb9") + _long(csyms[label]) + bytes.fromhex("4e71") * ((n - 6) // 2),
             f"slides: copy/paste carries SLD/SLEN ({label})", bytes.fromhex(stock_hex))
    for name in ("sl_ui_table", "sl_page_up", "sl_page_seen", "sl_knob", "sl_pre_hook", "sl_pre", "sl_apply", "sl_smooth", "sl_build", "sl_clear", "sl_load", "sl_save",
                 "sl_lock_get", "sl_lock_set", "sl_v", "sl_cap", "sl_started", "sl_nxt_last", "sl_ticks", "sl_pasted", "sl_tclip", "sl_paste",
                 "sl_draw_sld", "sl_draw_slen"):
        layout[name] = csyms[name]
    layout.update(playout)
    # W2: where the C renderer's code ends (its rodata and data follow): the ship gate
    # checks [C_LOAD, c_text_end) as code
    layout["c_load"] = pages.C_LOAD
    layout["c_text_end"] = csyms["__text_end"]
    # Multitone (2026-12-10, as Wishes' remoteui-6): the end of its rodata; [C_LOAD, c_rodata_end) is never written at
    # run time (Wishes' emulator code guard, emulib/codeguard.py; the test channel's BUILDINFO identity is its CRC)
    layout["c_rodata_end"] = csyms["__rodata_end"]
    for name in ("smp_hi", "smp_walk", "smp_booted", "smp_cmds", "smp_tdm_sent", "smp_tdm_heard",
                 "smp_retries", "smp_saved", "smp_boot", "smp_save_recording", "smp_save_mark", "smp_load", "smp_lstate",
                 "rec_overlay", "rec_src", "rec_dest", "smp_ram", "rec_phase", "trim_slot",
                 "trim_n", "trim_s", "trim_e", "nm_cur", "nm_text", "slc_state", "slc_page_seen", "slc_seen_draw", "slc_letgo", "slc_open_track",
                 "smp_analyse", "smp_analysis", "smp_onsets", "smp_slices_set", "smp_slices_get",
                 "slc_keynotes", "slc_fold_c", "slc_fold_keys", "smp_slice_n", "slc_nfr", "slc_sl", "slc_ns", "slc_cur", "slc_grid_n", "smp_pos", "smp_pos_at", "smp_periods", "smp_dir_ok", "smp_meta_ok", "smp_lst_open", "smp_fb_open", "smp_fb_folder", "smp_fb_cur", "smp_fb_count", "smp_fb_mark_count", "smp_fb_mark_unused", "smp_fb_marked", "smp_fb_menu", "smp_mod_apply", "smp_quant", "smp_samp_turned", "smp_overlay_dirty", "rec_pv_on", "smp_func_held", "smp_question_up", "sn_opens", "sn_results", "sn_up", "smp_machine_commit", "smp_rx", "smp_fb_store", "smp_lib_refresh", "smp_lib_pending", "smp_lp_queued", "smp_lib_state", "smp_lib_writes", "smp_lib_load", "smp_lib_slot_of", "smp_lib_preview", "smp_lib_preview_stop", "smp_fb_rowtext", "smp_mq_off", "smp_fb_mcur", "smp_combo_opens", "smp_lp_done", "smp_lp_full", "smp_rec_store_named", "smp_name_set", "smp_formats", "smp_rs_done", "smp_rl_done", "smp_rl_kept", "smp_rl_dropped", "smp_rec_held", "smp_place_skip", "smp_pl_reload", "smp_ar_samples_q", "smp_ar_samples", "smp_pl_soft_used", "smp_pool_room", "smp_pl_res_soft", "smp_area_leave", "smp_ar_queued", "smp_ar_back", "smp_ar_lost", "smp_pl_res_count", "smp_rec_fate", "smp_rs_last", "smp_rs_for", "smp_trim", "smp_l_order", "smp_walk_total", "smp_held_lo", "smp_held_hi", "smp_tempo_held", "smp_knob_d", "smp_knob_at", "smp_knob_code", "smp_dsp_load", "smp_load_peak", "smp_load_seen", "smp_load_at", "wr_screen_obj", "lg_force", "bus_mask", "bus_toggle", "bus_stored", "px_on", "px_track", "px_pop", "px_poll", "px_draw", "px_visible", "rt_is_plt", "plt_set_mask", "plt_default_mask", "bus_page_draw", "rec_state", "rec_heard", "slc_kb_c", "slc_alloc_n", "smp_tables", "smp_pv_state", "trim_zoom", "trim_head_x", "sl_ui_table_now", "smp_push_slot", "sl_rec_knob", "sl_rec_held", "sl_rec_table", "rec_view", "rec_rlen", "rec_link", "rec_room", "as_done", "as_confirm", "rec_saved_slot", "rec_rstrt", "rec_thres", "rec_src", "rec_chan", "sl_rec_page", "smp_rec_place", "smp_slot_empty", "smp_pl_dirp", "rec_combo", "rec_overlay", "rt_on", "rt_play", "rt_rplace", "rt_rbytes", "rt_pend", "rt_cur", "rt_cur_end", "rt_manual", "rt_qrec", "rt_qplay", "rt_pos", "rt_steps", "rt_nx_place", "rt_nx_room", "rt_nx_need", "rt_w", "rt_gen", "q_gen", "q_fire", "q_cancel", "rt_fired", "rt_refused", "rt_swaps", "rt_qfired", "rt_why", "rt_why_at", "rt_trig", "rt_bounce_samp", "rt_is_bounce", "rt_buf_of", "rt_trig_get", "rt_trig_toggle", "rt_rearm", "rt_count", "rt_take_handover", "rt_regions", "rt_rsteps", "rt_last_step", "rt_used", "rt_fired_at", "rt_fired_trk", "rt_why_trk", "rt_last_key", "bn_page", "bn_yes_at", "bn_active", "bn_led_walk", "bn_led_poll", "bn_led_claims", "bn_open", "bn_save", "bn_pages", "bn_said_at", "bn_said_n", "bn_nothing_at", "rt_frame", "rt_poll", "rt_cut", "smp_rt_sent", "rec_rt_take", "rt_q_set", "rt_q_waiting", "rt_knob", "rt_state", "rt_arm", "rt_req", "bn_sub", "rt_flex_req", "rt_req_waiting", "rt_buf_value", "rt_buf_code", "rt_samp_buf", "smp_samp_direct", "smp_set_samp", "smp_buf_overview", "rec_poll", "rt_late", "rt_cur_ix", "rec_gain", "sl_knob_push", "rt_clear", "bn_clear_ask", "bn_cleared", "bn_cleared_at", "fx_get", "fx_set", "fx_valid", "ms_frame", "rt_lvl_bits", "fsc_clear_hook", "fsc_cleared", "ms_mask", "ms_frames", "ms_playing_mask", "ms_play_force", "rt_mute_knob", "bn_mute", "rec_peak", "rec_mon", "rec_sent_chan", "tn_retune", "tn_poll", "tn_pop", "tn_draw", "tn_kb_draw", "tn_kb_up", "tn_visible", "tn_set", "tn_offset", "tn_publish", "tn_cur", "tn_root", "tn_mask", "tn_ui", "tn_user", "tn_snap", "tn_sel", "tn_frames", "tn_writes", "tn_reads", "tn_bad", "tn_owner", "tn_opens", "tn_note", "tn_from", "slc_view0", "slc_fv_n", "slc_fv_lo", "slc_fv_hi", "slc_fine_views", "slc_live_sends", "slc_grid_jumps", "smp_save_keep", "kh_on", "kh_close", "kh_set", "slc_follows", "slc_focus", "slc_snaps", "smp_fine_reads", "smp_frames_read",
                 "jmp_on", "jmp_armed", "jmp_pending", "jmp_count", "jmp_last", "jmp_loaded", "jmp_dirty",
                 "ms_movd", "ms_movd_sends", "jmp_reads", "jmp_writes", "jmp_to", "jmp_from", "jmp_key", "jmp_poll", "jmp_forced", "jmp_guard", "jmp_clip", "jmp_clip_unit", "tn_drive_own", "tn_touch", "smp_set_row", "smp_clip_sets", "smp_sets_asked", "smp_sets_due", "smp_sets_sent", "smp_guard_sets",  # RIFT v0.31: RIFT SETTINGS
                 # v0.38: per-project pools
                 "smp_pj_begins", "smp_pj_ends", "smp_pj_loads", "smp_pj_news", "smp_pj_slot", "smp_pj_newslot", "smp_pj_last", "smp_blank_req", "smp_blank_sent", "smp_pl_on", "smp_pl_owner", "smp_pl_state", "smp_pl_writes", "smp_pl_switches", "smp_pl_lists_written", "smp_pl_events", "smp_pl_src", "smp_pl_boot_case", "smp_pl_gen", "smp_pl_skipped", "smp_pl_mismatch", "smp_pl_is_bad", "smp_load_retries", "smp_pl_changed", "smp_pl_again", "smp_pl_wr_fails", "smp_pl_refused", "smp_pl_word", "smp_discard", "smp_rename",
                 # v0.38: the count to the DSP after a live add (link.c K_HEAD)
                 "smp_heads", "smp_head_due", "smp_head_min", "smp_count_cover",
                 # v0.39: ERASE MOD DATA (erase.c; scripts/emu_erase.py)
                 "smp_er_lock", "smp_er_req", "smp_er_state", "smp_er_err", "smp_er_sector", "smp_er_value",
                 "smp_er_done", "smp_er_total", "smp_er_trims", "smp_er_reads", "smp_er_checks",
                 "smp_er_nchecks", "smp_er_job", "smp_er_start", "smp_er_poll",
                 "smp_er_retries", "smp_er_waits", "smp_er_resume",   # v0.41
                 "smp_er_mode", "smp_er_slot", "smp_er_all_n", "smp_er_forget", "smp_er_booted", "smp_er_req_slot",
                 "smp_er_pick", "smp_er_fw", "smp_er_start_mode",   # Multitone: ERASE ALL MOD DATA (eraseall.c)
                 "set_remote", "rset_writes", "rset_reads",   # Multitone: REMOTE CONTROL (jump.c, RSET)
                 # v0.40: the slice menus' wait, LINKED points, the playhead's redraw (gate: slice, samplist)
                 "slc_pop", "slc_poll", "slc_stock_asked", "slc_fails", "slc_linked", "smp_norm_state",
                 "smp_pl_quiesce", "smp_analysis_slot", "smp_slot_frames", "wr_draws", "smp_pos_in", "smp_playhead",
                 # v0.40: folders inside folders
                 "smp_lib_fpar", "smp_fb_titletext", "smp_fb_delete",
                 # v0.45: FASCIA (the gate's "fascia" step asks the LFO list's mask lookup)
                 # RIFT v0.12: LIGATURE's PATCH screen (lig.c; the gate's "ligedit" step)
                 "lig_state", "lig_blk", "lig_cur", "lig_edits", "lig_saves", "lig_loads", "lig_seeds", "lig_seen_draw", "lig_word", "lig_pop", "lig_poll", "lig_draw", "lig_visible", "lig_wbytes", "lig_track_slot", "smp_wire_sent", "smp_wire_push", "smp_pl_wire_changed", "smp_lig_draw",
                 "wr_lfo_mask", "fsc_q_off"):   # the sample link's state (v0.15)
        layout[name] = csyms[name]
    if "glass_names" in csyms:                         # RIFT v0.29: only while RUBBER is in the build (GLASS_ON)
        layout["glass_names"] = csyms["glass_names"]
    # v0.45: PING removed (owner, 2026-11-08). RIFT v0.18: GLASS, filter type 6, in its place
    # (dnfw.glass.coldfire: the FLTR list's 'Glass', the filter names, the LOAD bound, slot_to_id,
    # the descriptor, the curve, in PING's former chunk at 0x4670f000)
    # Multitone (2026-12-10, the User: "add to our rift fork the stuff you need to be able to debug it"): Wishes' test
    # channel (csrc/devtest), its three stock edits as Wishes makes them (dn2-wishes coldfire.py, the same sites in 1.12):
    # the glass inverted while armed (the group sender, panel_diff) and the fault record (the exception reporter)
    _need(content, GLASS_SEND_SITE + 8, bytes.fromhex("282f0018262f0014"),
          "the sender goes on: move.l 24(%sp),%d4 (page) ; move.l 20(%sp),%d3 (column)")
    _need(content, PANEL_DIFF_SITE + 8, bytes.fromhex("2479402a10c8"), "panel_diff goes on: movea.l FRONT,%a2")
    _need(content, GLASS_WHOLE_SITE, bytes.fromhex("4fefffe448d7043c2a39402a10c8"),
          "the whole-frame send: its frame, then FRONT")
    edit(GLASS_SEND_SITE, bytes.fromhex("4ef9") + _long(csyms["dt_glass"]) + bytes.fromhex("4e71"),
         "the glass's 8-byte group sender: the bytes flipped while the test channel is armed (dt_glass)",
         GLASS_SEND_STOCK)
    edit(PANEL_DIFF_SITE, bytes.fromhex("4ef9") + _long(csyms["dt_present"]) + bytes.fromhex("4e71"),
         "panel_diff: the whole frame once when the armed state turns, else stock's diff (dt_present)",
         PANEL_DIFF_STOCK)
    _need(content, FAULT_SITE + 12, bytes.fromhex("4283"), "the reporter goes on: clr.l %d3")
    _need(content, 0x4011EE12, bytes.fromhex("487aff36"), "the reporter is registered by pea 0x4011ed4a(%pc)")
    edit(FAULT_SITE, bytes.fromhex("4ef9") + _long(csyms["dt_fault_hook"]) + bytes.fromhex("4e714e714e71"),
         "the exception reporter: what it was handed kept in RAM (dt_fault_hook), then its first three instructions and on",
         FAULT_STOCK)
    for name in ("dt_rx", "dt_poll", "dt_sw", "dt_fault_hook", "dt_glass", "dt_present", "dt_inv", "prof_isr",
                 "prof_audio", "prof_mine", "mtg_state", "mtg_calls"):
        layout[name] = csyms[name]              # what Wishes' emulator checks read (emu_line_redraw.py, emu_fault_record.py)

    # Multitone (2026-12-10): the record carrier (carrier.py, csrc/wishes), last of RIFT's own edits: every
    # memcpy / memset reference but Overbridge's and ms_frame's names the carrier's stubs
    from . import carrier
    carrier.compose(content, stock, edit, _need, csyms, layout, top, cimage, pages.C_LOAD)
    from ..glass import coldfire as glass_cf
    if not glass_cf.ON:                               # RIFT v0.28: RUBBER pulled: the stock FLTR list and LOAD
        return {"content": bytes(content), "edits": edits, "layout": layout,
                "chunk": {"load": pages.LOAD, "code": chunk},
                "c_chunk": {"load": pages.C_LOAD, "code": cimage},
                "machines_chunk": {"load": MCHUNK, "code": bytes(mchunk)}}
    gbuilt = glass_cf.compose(content, edit, assemble)
    clash = sorted(set(gbuilt["layout"]) & set(layout))
    if clash:                                          # v0.18: a chunk label may not hide a C symbol
        raise ValueError(f"GLASS's labels clash with the layout: {clash}")
    layout.update(gbuilt["layout"])
    return {"content": bytes(content), "edits": edits, "layout": layout,
            "chunk": {"load": pages.LOAD, "code": chunk},
            "c_chunk": {"load": pages.C_LOAD, "code": cimage},
            "machines_chunk": {"load": MCHUNK, "code": bytes(mchunk)},
            "glass_chunk": gbuilt["chunk"]}
