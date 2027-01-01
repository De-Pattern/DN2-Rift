"""Waverider's DSP half: every edit Milestone 5 makes to section 7 (the SHARC boot
stream), applied from committed artefacts. `docs/waverider-m5-dsp.md` has the
evidence for each.

    section7(stock) -> the modified boot stream
    section7_idle_only(stock) -> stock plus the idle-time stub alone (patch 4), for
                       measuring the stock engine with nothing of Waverider in it
    placements()    -> what goes where, for a report or a mod's extents

**What it does to DN2 1.11's section 7:**

1. **Adds boot blocks** in L1 block 1's free tail, byte `0x2dd600..0x2e7000`
   (Milestone 5c; M5 used L1 block 2, which silenced the instrument --
   `docs/waverider-dsp-silence.md`): `reader_m5.asm` (sw `0x16eb00`),
   `machine5_live.asm` (sw `0x16ed00`), a zeroed state block (save area, counters,
   16 reader blocks), the 129-entry increment table, the wavetable directory, and
   two original 16 x 512 int16 tables. Every payload is zero-padded to the next
   span, so the region is written end to end: each code span has >= 64 bytes of
   zeros (NOPs) after it and no byte of the region is left unwritten.
2. **Enters the type-5 loop**: the two instructions at sw `0x1c9448` (after the
   Swarmer render loop in `sw 0x1c8ef1`) become `JUMP 0x16f600` and a 16-bit NOP.
   `block_count.asm` there counts the block into reply word 2 and jumps to the loop
   at `0x16ed00`, which re-executes the two instructions before it jumps back to
   `0x1c944c`. (Until the block counter, the JUMP went straight to `0x16ed00`.)
3. **Lets a type-5 frame through**: the frame-nibble -> machine-type lookup
   `0x25d748[5]` becomes 5 (stock 0, FM Tone).
4. **Times the idle task** (`idle_load.asm`, sw `0x16f500`): the back edge of
   FreeRTOS's idle loop, `jump (pc,-0x10)` at sw `0xb88abb` in L2, becomes
   `JUMP 0x16f500`; the stub adds the idle task's own cycles to a running total in
   reply word 1 and jumps back to `0xb88aab`. The SHARC's load is then
   1 - idle / elapsed (`docs/sharc-load.md`).

**What it does not do, on purpose:**

- It does **not** raise `min(R2, 4)` at `0x1c294c` (Milestones 3-4 did). Measured:
  that clamp's input is the frame's per-track field at offset `84 + 2t`, not the
  machine type, which reaches the record through the lookup alone.
- It does **not** touch the per-type setup table `0x8052db90`: the dispatch indexes
  it only after `compu(type, 5)`, so type 5 already takes the no-setup arm that
  MIDI's entry `[4]` also points to (`0x1c90d4`).

Every stock byte it replaces is checked first, and every added span is checked to
lie outside every block of the stock stream (loaded or filled). This module is pure:
bytes in, bytes out.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import struct

from ..image import bootstream, sharc_object
from . import live

STOCK_SHA256 = "336e340aa0cdcd34e314cfa44849f709a3134f6bd4cd57dfc7e15702c83115e2"
LOAD_ALIAS = 0x28000000          # boot-stream load address = LOAD_ALIAS + DM byte address
CODE = pathlib.Path(__file__).with_name("sharc_code.json")

# L1 block 1's free tail (DM byte addresses). Block 1 is 0x2c0000..0x2f0000; the
# stock stream's last byte in it is 0x2dd52c, and the startup enables the DM cache,
# which is carved from the top of block 1 (16 KB at size code 0, the size the
# startup writes; see docs/waverider-dsp-silence.md). REGION ends 36 KB below the
# block's top, so it stays clear of a 16 KB or a 32 KB DM cache.
REGION = (0x2DD600, 0x2E7000)                # W5: tables to DDR; W2: + the scanner; PING: + its code, state, tables; SHFT: + state, tables; RESONATOR: + code, scratch, tables
STOCK_BLOCK1_END = 0x2DD52C
DM_CACHE_32K = 0x2E8000                      # the lowest byte a 32 KB DM cache would own
CODE_SPAN = 0x400                            # each code object is padded to this
STATE_DM, STATE_BYTES = 0x2DDE00, 0x380      # save area, PERC's scratch, idle_load's state
# PERC (v0.11, docs/perc.md): machine type 5, in Waverider's former place. Its code is
# too big for L1 (about 26 KB), so it runs from L2, above everything the stock stream
# loads (scripts/sharc_l2_ceiling.py: neither the engine's init nor any stock machine
# touches L2 above the image's end) and well below the startup's non-cacheable window
# 0x200fa000..0x200fdfff; the I-cache (enabled by the startup, docs/waverider-dsp-silence.md)
# serves it. Its voices' state and scratch stay in L1, its tables in DDR.
PERC_L2_LOAD = 0x200B4800                    # RIFT v0.41 (STRATA): into mverb's room after its code (0x200b3000..0x200b4080), below its save area; 0x200bc000 v0.15..v0.40
_PERC_L2_LOAD_V040 = 0x200BC000                    # RIFT v0.15: 16 KB lower (0x200c0000 until v0.14), so fascia.asm
                                             # (LIGATURE's new blocks) has 16 KB more; smp.asm stays at 0x200e3000
PERC_L2_SPAN = 0x2E800                       # RIFT v0.41: to smp.asm still (0x200e3000)
_PERC_L2_SPAN_V040 = 0x27000                       # RIFT v0.15: to smp.asm (0x23000 until v0.14: 140 KB, v0.24: with P-I)
PERC_SW = 0xB80000 + (PERC_L2_LOAD - 0x20000000) // 2       # 0xbda400 (RIFT v0.41; 0xbde000 v0.15..v0.40, 0xbe0000 until v0.14)
L2_IMAGE_END = 0x2008823C                    # the stock stream's last L2 byte
L2_NOCACHE = 0x200FA000                      # the startup's non-cacheable L2 window starts here
PERC_SCRATCH_DM = 0x2DDE80                   # 55 words (dnfw.perc.machines.SC_WORDS)
PERC_STATE_DM, PERC_STATE_STRIDE = 0x2DE180, 128             # 16 voices x 32 words
PERC_TABLES_DDR = 0x81216000                 # dnfw.perc.machines.tables_bytes
# the Machinedrum machines (v0.17, docs/md.md): their tables (the sine, which the DSP fills
# itself, then the host's and DSP2's tables, read from the owner's MD firmware at build
# time), and 16 slots x 1 KB of words
MD_TABLES_DDR = 0x82000000
# v0.32: the voices' working state out of DDR into L2 (docs/others-dn2-research.md: on the
# unit a DDR access costs several times its instruction; L2 0x20088400..0x200B0000 is proven
# on units, by complex-ping's mods, and nothing of the stock's touches L2 above its image,
# scripts/sharc_l2_ceiling.py). The Machinedrum's 16 slots x 1 KB (the Monomachine voices
# keep theirs in the same slots), then the Monomachine's shared scratch (and the voice order
# in its tail). The P-I delay lines (128 KB, too big for the room) stay in DDR, at the
# address they always had, now loaded with zeros at power-on too.
MD_STATE_L2 = 0x200A0000
MNM_SCRATCH_L2 = 0x200A4000
MNM_SCRATCH_BYTES = 0x4000
# v0.36: the DPRO tables (DDRW's and DENS's busiest DDR reads, dnfw.mnm.core DP_TABLES: 976
# words), copied here from the Monomachine tables by the Digibank build, once
MNM_DT_L2 = MNM_SCRATCH_L2 + MNM_SCRATCH_BYTES        # 0x200A8000
MNM_DT_BYTES = 0x1000
# v0.37: the main mix, as the master mix call takes it, for the recorder's MAIN (sampler.machines.MAIN_TAP)
MAIN_TAP_L2 = MNM_DT_L2 + MNM_DT_BYTES                 # 0x200A9000
MAIN_TAP_BYTES = 0x200
MD_DELAY_DDR = 0x82200000                    # 16 slots x core.PI_DELAY_STRIDE
# the sample machines (v0.13, docs/sampler.md): code in L2 after PERC's span, voices and
# scratch in L1 (Waverider's former loop room), the sample pool in DDR from 64 MB in
SMP_L2_LOAD = PERC_L2_LOAD + PERC_L2_SPAN    # 0x200e3000 (v0.24; 0x200d4000 v0.17..v0.23, 0x200d0000 until v0.16)
PVMIX_ROOM_ = 0xB80                          # RIFT v0.56: 2,944 bytes (MSTR DRIVE TAPE: 2,784 used; smp.asm keeps 572); v0.53: 1,408 bytes (the knob's glide, REVIEW-v0.53 M-B2); 1,280 (MSTR DRIVE: the clip and Longhand; smp.asm keeps over 2 KB spare); v0.51: 1,104 bytes (MASTER CLIP); v0.29: 744 bytes, 124 instructions (656 used + 88 of NOPs: hwrules BRANCH-12 wants 72 after its last jump; 768 v0.22..v0.28): SMEAR's STRT/SIZE clamp
SMP_L2_SPAN = 0x7000                         # RIFT v0.31: 28 KB, to 0x200ea000 (the ceiling: 64 KB clear of the non-cacheable window), for SLICE and GRID one voice a track (24 KB v0.28..v0.30: the re-latch took the code past 19 KB; 20 KB v0.18..v0.27, 32 KB until v0.16)
SMP_SW = 0xB80000 + (SMP_L2_LOAD - 0x20000000) // 2          # 0xbf1800 (v0.24; 0xbea000 v0.17..v0.23)
PVMIX_L2_LOAD = SMP_L2_LOAD + SMP_L2_SPAN - PVMIX_ROOM_      # v0.25: pvmix.asm (wr_pvmix); RIFT v0.22: its last 768 bytes (656 used; 1 KB until v0.21: SMEAR's FRZ took smp.asm past its room)
PVMIX_SW = 0xB80000 + (PVMIX_L2_LOAD - 0x20000000) // 2
SMP_STATE_DM, SMP_STATE_STRIDE = 0x2DEF00, 128  # 16 voices x 128 bytes (v0.15)
SMP_SCRATCH_DM = 0x2DF700                    # after 16 x 128 bytes of state (v0.15)
SMP_STAGE_DM = SMP_SCRATCH_DM + 0x100        # the recorder's block (dnfw.sampler.machines.REC_STAGE)
SMP_LINK_DM = SMP_STAGE_DM + 0x80            # the fast link's scratch, then its packet buffer (v0.16)
SMP_POOL_DDR = 0x84000000                    # the pool's directory, then its frames
# v0.18: the DT2 reader's coefficients (dnfw.sampler.program.tables_bytes, from the owner's
# DT2 image) in DDR; each voice's decimator (12 words) in L1, where Waverider's loop was
SMP_TABLES_DDR = 0x81218000
SMP_DEC_DM = SMP_LINK_DM + 0x500                        # 16 x 48 bytes, to 0x2e0080 (W2_RND_DM is 0x2e0100)
# W2's random table (dnfw.waverider.live.rnd_table): Waverider is gone (v0.11), but
# RESONATOR, CZ and GRAN read it here
W2_RND_DM = 0x2E0100                                         # 256 float32 in [0, 1)
# v0.50: the recorder's GAIN (dnfw.sampler.machines.REC_GAIN): a buffer take's dB index (0: none,
# the RECORDER's v0.49 scaling) and its factor, in the gap the decimators leave before W2_RND_DM
REC_GAIN_DM = SMP_DEC_DM + 16 * 48                         # 0x2e0080, 2 words
# PING (docs/ping.md): its code (entered from machine5_live's tail), 16 x 128 bytes
# of state, a few words of scratch, then its tables (dnfw.ping.live.tables_bytes).
# v0.45: PING removed. Only its code address stays in use (ping.asm, now the shared tail);
# PING_STATE_DM, PING_T_DM and PING_TABLES_DDR are no longer loaded or read by anything
# shipped, and are kept only for the retired generators (gen_ping/gran_asm's helpers).
PING_CODE_DM, PING_CODE_SPAN = 0x2E0500, 0x1800
PING_SW = PING_CODE_DM // 2                                  # 0x170280
# RIFT v0.45: ANALOG 2's filters (filter types 6..10, dnfw.a2filters.program, a2f.asm): the code in L1 after
# the shared tail, where PING's state and GRAN's code were (nothing of RIFT's reads 0x2e0600..0x2e5400), CALLed
# from FASCIA's walk's tail; its slots' state, words and mix tables in L1 after GRAN's former code
A2F_CODE_DM = 0x2E1000
A2F_SW = A2F_CODE_DM // 2                                    # 0x170800
A2F_STATE_DM = 0x2E4000                                      # 0x800 B, to 0x2e4800
# 0.62-t20 (the owner, 2026-12-29: a rounder low-pass on Lowpass 4's page, dnfw.felt): FELT, the ColdFire's filter type 6, the DSP's filter number 7.
# Its loop is in ANALOG 2's former room (that code is not loaded), then stock's two jump tables of the filters (the setup, the loop) with an eighth
# entry each, then its words. Stock's chain takes the tables' places from two instructions and their length from two others; its map from the
# ColdFire's type to the DSP's number holds 0 for type 6. False: stock's words, and the type is not offered
FELT = True
FELT_CODE_DM, FELT_ROOM = A2F_CODE_DM, 0xC00
FELT_SW = FELT_CODE_DM // 2
FELT_TABLES_DM = FELT_CODE_DM + FELT_ROOM                    # 0x2e1c00: 8 + 8 words
FELT_WORDS_DM = FELT_TABLES_DM + 64                          # 0x2e1c40: dnfw.felt.program.Layout's words
FELT_END_DM = FELT_TABLES_DM + 0x100
FELT_TYPE, FELT_N = 6, 7
FILTER_SETUP_DM, FILTER_LOOP_DM = 0x8052DBA4, 0x8052DBC0     # stock's tables, 7 words each
FILTER_SETUP = (0x1C927E, 0x1C9253, 0x1C9722, 0x1C9753, 0x1C977B, 0x1C97D9, 0x1C984E)
FILTER_LOOP = (0x1C98B9, 0x1C98AB, 0x1C9BA9, 0x1C9BC4, 0x1C9BDF, 0x1C9BF7, 0x1C9C45)
FILTER_LP4 = 3
FILTER_MAP_DM = 0x25D728                                     # the ColdFire's type -> the DSP's number: 1 3 2 4 5 6 0 0
PING_STATE_DM = PING_CODE_DM + PING_CODE_SPAN                # 0x2e1d00
PING_T_DM = PING_STATE_DM + 16 * 128                         # 0x2e2500: t, then scratch
# GRAN (v0.10): PING's and SHFT's tables moved to DDR, so GRAN's code takes theirs
# in L1 (0x2e2540, where PING's tables were) and its state SHFT's (0x2e4b00)
PING_TABLES_DDR = 0x81210000
GRAN_CODE_DM = PING_T_DM + 0x40                              # 0x2e2540
GRAN_SW = GRAN_CODE_DM // 2                                  # 0x1712a0
GRAN_SCRATCH_DM = 0x2E3A00                                   # 32 words, after GRAN's code
# SHFT (docs/shft.md): its code is in ping.asm; 16 x 256 bytes of state (zeros, so a
# fill block in the stream); its sine and pow2 tables (dnfw.shft.live) in DDR
SHFT_STATE_DM, SHFT_STATE_STRIDE = 0x2E3B00, 256             # after GRAN's code
# stabilization (2026-12-10, room for the voice budget): the sine FASCIA's walk reads (PERC's AMD's, SHFT's table) comes
# over the link with the other walk tables (link_tables, after CONTACT's), not in the image: 1,288 bytes of the 1 MiB
# upload. The walk reads it only once the link's tables are in (fascia.program.tables_in). 0x81212000 until v0.56
SHFT_TABLES_DDR = 0x84000000 + 0x7F60000 + 0x15200          # (sampler.machines.TABLE_AREA: asserted below)
SHFT_TABLES_DDR_V056 = 0x81212000
# GRAN (docs/gran.md, filter type 8): 16 x 128 bytes of state in L1, its tables and
# 16 ring buffers of 32768 float32 (128 KB a track, zeros: a fill block) in DDR
GRAN_STATE_DM, GRAN_STATE_STRIDE = SHFT_STATE_DM + 16 * SHFT_STATE_STRIDE, 128   # 0x2e4b00
# v0.43: the Monomachine machines' render scratch (dnfw.mnm.core.Layout: the decimator's input,
# SID's phases, the coefficients, the words, DPRO's buffers) out of L2 into L1 after GRAN's state:
# every Monomachine voice reads and writes it all through its block (SID about 7,000 accesses,
# DDRW 6,800, docs/dsp-cost.md), and an L1 access costs no more than its instruction. The
# bookkeeping (keys, costs, the voice order, rests, strikes) stays at MNM_SCRATCH_L2.
MNM_RENDER_DM = 0x2E5400
MNM_RENDER_BYTES = 0x1000                                    # to 0x2e6400 (core.RENDER_BYTES used)
GRAN_TABLES_DDR = 0x81214000
GRAN_BUF_DDR, GRAN_BUF_STRIDE = 0x81400000, 0x20000
# v0.26: RESONATOR and CZ are gone (their types are the Monomachine machines', in PERC's
# voice: docs/mnm.md); their L1 code and scratch are zeros, their DDR the Monomachine's:
# its scratch (the decimator's buffers), then 16 slots' own state, 2 KB each

# its tables (from the owner's Monomachine OS) are decoded with the Machinedrum's, after
# the sine (dnfw.md.core.TABLE_LAYOUT["mnm"]), from what the ColdFire sends at power-on

DDR_FLOOR = 0x80600000                       # nothing of ours below this in DDR
IDLE_DM = 0x2DEA00                           # idle_load.asm
IDLE_SW = IDLE_DM // 2                       # 0x16f500
IDLE_STATE_DM = 0x2DE100                     # its save area and counters (state block tail)
COUNT_DM = 0x2DEC00                          # block_count.asm, after idle_load.asm
BLOCKS_DM = IDLE_STATE_DM + 0x18             # block_count.asm's blocks, cumulative (CHORUS, CONTACT, the sampler read it)
COUNT_SW = COUNT_DM // 2                     # 0x16f600: the entry JUMP's target, which goes on to PERC
EMARK_DM = 0x2DED00                          # entry_mark.asm: EMUCLK as the handler calls 0x1c2712
EMARK_SW = EMARK_DM // 2                     # 0x16f680
SLIP_DM = 0x2DED80                           # page_slip.asm (DN2 mk2 v1.06's F28, ported in RIFT 0.62-t3): a skipped block flips the page too
SLIP_SW = SLIP_DM // 2                       # 0x16f6c0
L2_LOAD, L2_SW = 0x20000000, 0xB80000        # L2 code: load address 0x20000000 is sw 0xb80000

# stock sites
ENTRY_SW = 0x1C9448                          # i5=dm(-0x18,i6); r10=dm(-0x22,i6)
ENTRY_STOCK = bytes.fromhex("089ce80a089c5e05")
NOP16 = bytes.fromhex("0100")                # the firmware's own 16-bit NOP (sw 0x1c9447)
LOOKUP_DM = 0x25D748                         # frame nibble -> machine type, 8 words
LOOKUP_STOCK = (0, 1, 2, 3, 4, 0, 0, 0)
MACHINE6 = 6                                 # RESONATOR: lookup[6] = 6 (stock 0, FM Tone)
MACHINE7 = 7                                 # CZ: lookup[7] = 7 (stock 0, FM Tone)
# v0.13: the lookup moves to a 16-entry copy in our region (the frame field indexes it
# unmasked, sw 0x1c295d `R2 = DM(I5, M0)` after `I5 = 0x25d748` at sw 0x1c2958), so the
# machine types can grow past 8. The word before it is 0, as stock's is (0x25d744), so a
# frame value of -1 reads FM Tone as before. Types with no engine read 0 (FM Tone).
LOOKUP_SITE_SW = 0x1C2958                    # I5 = 0x25d748
LOOKUP_SITE_STOCK = bytes.fromhex("0f150025d748")   # parcels, MSW first
LOOKUP16_DM = 0x2DEE04                       # 16 words; 0x2dee00 is the [-1] guard (0)
from ..mnm import machines as _mnm_types    # noqa: E402
from ..sampler import machines as _smp_types
from ..fascia import machines as _fsc_types  # noqa: E402
assert SHFT_TABLES_DDR == 0x84000000 + _smp_types.TABLE_AREA + 0x15200
MACHINE_TYPES = max(16, max(_mnm_types.TYPES) + 1, max(_smp_types.TYPES) + 1, _fsc_types.TYPE + 12)   # RIFT v0.41: 30, STRATA at 29   # RIFT v0.33: 29, CHORUS at 28   # RIFT: 28, CONTACT at 27 (room to 0x2def00: 63 types)   # RIFT v0.25: 27, SPALL at 26   # RIFT v0.20: 26, CONTOUR at 25   # RIFT v0.17: 25, PLATEAU at 24 (23, THOLET's, gone: FM Tone's engine)   # RIFT v0.17: 23 again (THOLET, 23, removed)   # RIFT: 23, DIGIDRUM at 22   # RIFT: 22, LIGATURE at 21   # RIFT: 21, SILT at 20   # RIFT: 20, ORGAN at 19   # v0.26: 17 with a Monomachine machine at 16; v0.44: 18, BOUNCE at 17; v0.45: 19, FASCIA at 18
SMP_ENGINE_SLOT = 5                          # the engine slot the sample machines borrow
SMP_TYPES = _smp_types.TYPES                 # ONESHOT WERP STRETCH REPITCH GRID SLICE (v0.19); v0.44 BOUNCE (17)
ENGINES = {5: "PERC", 8: "ONESHOT", 12: "GRID"}   # types with an engine of ours
MNM_TYPES = _mnm_types.TYPES                 # v0.26: the Monomachine machines (PERC's voice, so PERC's slot)
# v0.45: FASCIA (type 18) borrows PERC's engine slot too, so the stock code takes the one proven
# path; until its own program is chained in (fascia.asm), smp.asm writes its voices silence
# (dnfw.sampler.program FASCIA_MUTE). Before this its lookup word was the span's zero padding:
# FM Tone's engine, on FASCIA's records
from ..organ import machines as _org_types  # noqa: E402
from ..silt import machines as _slt_types  # noqa: E402
from ..ligature import machines as _lig_types  # noqa: E402
from ..junction import machines as _dgd_types  # noqa: E402  (RIFT v0.43: JUNCTION in DIGIDRUM's slot, type 22)
from ..plateau import machines as _plt_types  # noqa: E402  (RIFT v0.17: PLATEAU, type 24)
from ..contour import machines as _ctr_types  # noqa: E402  (RIFT v0.20: CONTOUR, type 25)
from ..spall import machines as _spl_types  # noqa: E402  (RIFT v0.25: SPALL, type 26)
from ..contact import machines as _cnt_types  # noqa: E402  (RIFT: CONTACT, type 27, the FX machine)
from ..chorus import machines as _chr_types   # noqa: E402  (RIFT v0.33: CHORUS, type 28, an FX machine)
from ..strata import machines as _str_types   # noqa: E402  (RIFT v0.41: STRATA, type 29)
FASCIA_TYPES = (_fsc_types.TYPE, _org_types.TYPE, _slt_types.TYPE, *((_lig_types.TYPE,) if _lig_types.ON_DSP else ()), _dgd_types.TYPE, *((_plt_types.TYPE,) if _plt_types.ON_DSP else ()), _ctr_types.TYPE, _spl_types.TYPE, *((_cnt_types.TYPE,) if _cnt_types.ON_DSP else ()), _chr_types.TYPE, _str_types.TYPE)   # RIFT v0.21: PLATEAU only while on the DSP   # RIFT: ORGAN (19) and SILT (20, dnfw.silt.program.TYPE) borrow the engine slot too
# v0.45: FASCIA's own program (dnfw.fascia.program, fascia.asm): smp.asm's tail jumps to it, and it
# jumps on to the shared tail at PING_SW. Its code and its 16 voices' state (STRIDE 3,968 bytes each)
# in L2, in the room _check_l2 allows (64 KB clear of the stock image and of the non-cacheable
# window at 0x200fa000, so 0x2009823c..0x200ea000, less what is ours): voices 0..7 below the
# Machinedrum's state (0x20098400..0x200a0000, exactly 8 strides), voices 8..15 after the main mix's
# tap, then the code to PERC's (0x200c0000). Its block's scratch in L1 after the Monomachine's
# render scratch (to REGION's end, zeros as ping.asm's padding); its tables in DDR.
FSC_STATE_L2 = 0x20098400                    # voices 0..7
FSC_STATE2_L2 = 0x200A9400                   # voices 8..15
FSC_STATE_SPAN = 8 * 0xF80                   # dnfw.fascia.program.STRIDE
# RIFT (SILT, 2026-11-17): the code moved into PERC's former room (RIFT's perc.asm, its chain head and
# the sample machines' shared code, is 7.7 KB there): FASCIA, ORGAN and SILT need about 84 KB;
# 0x200b1000..0x200bc000 was free again (44 KB; to 0x200c0000 until v0.14); SMEAR, route and mverb's L2 lines took it, and
# from v0.58 fascia.asm starts at 0x200bb800, right after mverb's lines (lane 0 ends there)
FSC_L2_LOAD = 0x200BB400                     # 2026-12-16 (FASCIA lean, docs/stability/fascia-lean.md): 1 KB lower again, lane 0 with it (perc.asm's end + 128 B stays under mverb's save area); v0.58: 2 KB lower (the deadline checks); v0.41..v0.57 0x200BC000, perc.asm's old place (STRATA); until v0.40 PERC_L2_LOAD + 0x2800 =
# 0x200be800          # 0x200be800, 10 KB after perc.asm's start (RIFT v0.18, GLASS: perc.asm is 9 KB; 16 KB, 0x200c0000, v0.15..v0.17; 0x200c4000 until v0.14)
assert FSC_L2_LOAD % CODE_SPAN == 0
FSC_L2_SPAN = SMP_L2_LOAD - FSC_L2_LOAD        # to smp.asm's 0x200e3000: 140 KB (124 KB until v0.14)
FSC_SW = 0xB80000 + (FSC_L2_LOAD - 0x20000000) // 2
# Fresh Eyes 2 (2026-12-23): DN2 mk2's park.asm (its stability audit's F48, trial AB; shipped there since v1.12 PARK).
# entry_mark.asm jumps to it instead of back to the call; it writes 4 (MIDI, no engine) into the frame's machine word of
# each STOCK voice (frame machine 0..3) that has been silent with its gate off for PARK_BLOCKS blocks, until its next
# trigger, then does the displaced load and jumps back to the call. A parked voice gives back stock's standing render
# (about 12,400 cycles a block on a unit), which is ENTRY: the room RIFT's machines are admitted against.
# Its code and state: the top 5 KB of fascia.asm's span, right under smp.asm (l2_spans checks fascia.asm ends below it).
# PARK = False builds the tree as it was (entry_mark.asm returns to the call itself; no park object in the image).
PARK = True
PARK_ROOM = 0x1000                                       # its code (about 3 KB), then its state
PARK_L2_LOAD = SMP_L2_LOAD - PARK_ROOM - 0x400           # 0x200e1c00
assert PARK_L2_LOAD % CODE_SPAN == 0
PARK_SW = 0xB80000 + (PARK_L2_LOAD - 0x20000000) // 2      # 0xbf0e00
# 2026-12-31 (organ.program.PIPES_L2, off by default): ORGAN's tables copied from their link copy (ORGAN_TABLES_DDR) into the
# free L2 between fascia.asm's end and park.asm (l2_spans checks fascia.asm ends below it). NOT zero-loaded: garbage at a power-on,
# the last session's words after a warm restart. Its three control words are in the zero-loaded room instead (ORGAN_L2_CTL)
ORGAN_TABLES_L2_BYTES = 0x3D00
ORGAN_TABLES_L2 = PARK_L2_LOAD - ORGAN_TABLES_L2_BYTES      # 0x200ddf00
PARK_STATE_L2 = PARK_L2_LOAD + PARK_ROOM                 # 0x200e2c00: 0x100 bytes, zeros
PARK_BLOCKS = 1500                                       # quiet blocks before a voice is parked (1 s; gen_park_asm). 8 (5.3 ms) until REVIEW-v0.62-t14
#                                                          B2: a released note whose tail passes through silence (a tremolo, a filter shut) was parked in the hole
PARK_STILL = 192                                         # DN2 mk2's audit F70 (2026-12-24): blocks a voice's page (frame slots 25..65)
#                                                          must have stood still before it is parked (128 ms, stock's smoothing); a parked
#                                                          one is woken on the block its page moves. Its words lie in two gaps of the state:
PARK_STILL_L2, PARK_PSUM_L2 = PARK_STATE_L2 + 0xC0, PARK_STATE_L2 + 0x2C0      # blocks yet to be still; the page's sum (16 words each)
PARK_TYPES = 0                                           # frame machines 0..PARK_TYPES are parked: FM TONE alone (2026-12-23: the only one
#                                                          proved on real notes, park_proof.py; it was 2, WAVETONE and FM DRUM too). Before:
#                                                          frame machines 0..PARK_TYPES are parked: FM TONE, WAVETONE, FM DRUM. Not SWARMER (3):
#   audit_park_trial.py on this image, 2026-12-23: its next note after a park differs by 1.2e-2 of a 0.0087 peak (the
#   others: 0 to 3.8e-42). DN2 mk2 parks it (3) and lists it as not checked
PARK_PHASE = True                                        # 2026-12-23 (owner: "build the parking fix"): a parked FM TONE voice's four
#                                                          oscillator phases step on as they did in its last block, so with PHASE RESET off
#                                                          the next note starts where it would have (gen_park_asm; False: they stand still)
PARK_STATE_SPAN = 0x280 if PARK_PHASE else 0x100         # its state: the phases' steps at +0x100
# 2026-12-23 (the owner: the metronome in no take, never starting THRES, heard as now): stock's click player (sw 0x1ca84e:
# R4 the main mix, R8 the event, R12 the volume) is called at sw 0x1c3093, before the master stage, so MAIN_TAP held the
# click. That call goes to metro.asm, which gives the player METRO_BUF in the mix's place and notes whether it plays;
# pvmix adds the buffer to the mix after the tap. False: stock's call as it was.
METRO = True
METRO_L2_LOAD = PARK_L2_LOAD + 0xF00                      # 0x200e2b00: the last 256 bytes of park.asm's room
METRO_SW = 0xB80000 + (METRO_L2_LOAD - 0x20000000) // 2
METRO_FLAG = PARK_STATE_L2 + 0x280                        # nonzero: the player wrote METRO_BUF this block
METRO_BUF = PARK_STATE_L2 + 0x300                         # 64 floats, L then R, zeros between clicks
METRO_SITE_SW, METRO_PLAYER_SW = 0x1C3093, 0x1CA84E
# 0.62-t15 (from DN2 mk2 v1.17, docs/fx-rest.md): stock's chorus, delay and reverb rest while they are silent: about 168,000 of a frame's 666,667 cycles
# when nothing is sent to them. fxrest.asm stands at the engine's three calls (CJUMP; its two pushes stay) and at mverb.asm's end; its code and state are in
# park.asm's room, between it and metro.asm. False: stock's calls, the guard's tail as it was
FXREST = True
FXR_L2_LOAD = PARK_L2_LOAD + 0x880                       # 0x200e2480 (0.62-t23, F174: 128 bytes down for the inputs' guard; 0x200e2500 before)
FXR_SW = 0xB80000 + (FXR_L2_LOAD - 0x20000000) // 2
# 2026-12-26 (docs/stability/idle-chain.md): stock's track chain, two stages left out while they do nothing, bit for bit: a track's overdrive with OVER at 0
# (its two calls), and its sends with the three at 0 (a jump in the mixer). Its code is between fxrest.asm's state and metro.asm. False: stock's code
CHREST = True
CHREST_L2_LOAD, CHREST_ROOM = PARK_L2_LOAD + 0xD00, 0x200   # 0x200e2900
CHREST_SW = 0xB80000 + (CHREST_L2_LOAD - 0x20000000) // 2
OD_SW, OD_SITES = 0x1CDB56, (0x1C95C9, 0x1C9935)
OD_STATE, OD_STRIDE = 0x24FA20, 96               # the 16 tracks' overdrives' states: + 8 this block's OVER, + 48 the last one's (dnfw.perc.guard.chain_expect)
OP_SW, OP_STOCK = 0xB80C39, "1587fffffffc"        # stock's one-pole over a block: its first instruction, `MODIFY(I7, -4) (NW)`
SENDS_SITE_SW, SENDS_AFTER_SW, SENDS_STOCK = 0x1C187E, 0x1C18AC, "0f130025b568"        # `I3 = 0x25b568;` before the loop at 0x1c1881; the first instruction after it
METRO_SITE_STOCK = sharc_object.load_bytes(bytes.fromhex("1804001ca84e"))      # CJUMP 0x1ca84e (DB)
METRO_SITE_NEW = sharc_object.load_bytes((0x1804 << 32 | METRO_SW).to_bytes(6, "big"))
if METRO:
    assert PARK and PARK_STATE_SPAN <= 0x280
    PARK_STATE_SPAN = 0x400                               # to smp.asm
PARK_SWITCH = True                                       # a run-time off word (PARK_STATE_L2 + 0x14: nonzero = park nothing)
FSC_SCRATCH_DM = MNM_RENDER_DM + MNM_RENDER_BYTES          # 0x2e6400 .. REGION's end 0x2e7000
FSC_TABLES_DDR = 0x84000000 + _smp_types.TABLE_AREA + 0x14940   # RIFT v0.49 (HAT's pages took the DSP image past the 1 MiB upload buffer): over the link (link_tables); 0x81220000 until v0.48
# ORGAN (type 19, dnfw.organ.program): its pipes (5 stops x 3 tables x 256 floats), gains and ramp
ORGAN_TABLES_DDR = 0x84000000 + _smp_types.TABLE_AREA + 0x0000   # RIFT v0.16: over the sample link (LINK_TABLES); 0x81222000 until v0.15
# SILT (type 20, dnfw.silt.program): the players' constants (DDR, after ORGAN's 15.5 KB), and each slot's
# lines, 48 KB a slot (docs/silt-dsp.md: above the old P-I delay lines, below the sample pool; cleared
# by the DSP itself, 512 words a block, when a slot becomes SILT)
# (RIFT v0.42: SILT's constants go over the link: SILT_TABLES_DDR after LINK_TABLES_DDR below; 0x81226000 v0.?..v0.41)
SILT_DELAY_DDR = 0x82400000
SILT_DELAY_SPAN = 16 * 0xC080                 # (SILT 2's two sets of lines a slot: silt2.slot.LINES_STRIDE; SILT 1's 0xC000)
# FASCIA 2 (dnfw.fascia2, in progress; nothing on the DSP uses it yet): each slot's string or tube, its sympathetic
# string and its pick comb, 2 x 2,048 + 512 words of 20 KB a slot, in the free room after SILT's lines. Never cleared:
# a line reads as 0 until it has been written once round (fascia2.live.Guide)
FSC2_LINES_DDR = 0x82500000
FSC2_LINES_STRIDE = 0x5000
assert SILT_DELAY_DDR + SILT_DELAY_SPAN <= FSC2_LINES_DDR and FSC2_LINES_DDR + 16 * FSC2_LINES_STRIDE <= 0x82600000
# LIGATURE (type 21, dnfw.ligature.program): its patch table, knobs' records and ratios (after SILT's)
# (RIFT v0.41: over the link, LINK_TABLES_DDR + 0x7000; 0x81227000 until v0.40)
# DIGIDRUM (type 22, dnfw.digidrum.program): its knobs' records and the modes' anchors (after LIGATURE's)
DIGIDRUM_TABLES_DDR = 0x81229000
# PLATEAU (type 24, dnfw.plateau.program; RIFT v0.17, the first FX machine): its knobs' and mask's
# records (after DIGIDRUM's, where v0.15's THOLET tables were); its one instance's owner word and lines
# in THOLET's former ring (1 MB at 0x82600000: 0x100 + 83,968 words, cleared by the DSP itself)
PLATEAU_TABLES_DDR = 0x8122A000
PLATEAU_DDR = 0x82600000
# CONTOUR (type 25, dnfw.contour.program; RIFT v0.20, owner 2026-11-22): its knobs' records and RATIO's
# ratios (after PLATEAU's)
CONTOUR_TABLES_DDR = 0x84000000 + _smp_types.TABLE_AREA + 0x14E00   # RIFT v0.49: over the link; 0x8122b000 until v0.48
# SPALL (RIFT v0.25, type 26, dnfw.spall.program): its knobs' records and the oscillators' log2 ratios, after CONTOUR's
SPALL_TABLES_DDR = 0x84000000 + _smp_types.TABLE_AREA + 0x14F80   # RIFT v0.49: over the link; 0x8122c000 until v0.48
# CONTACT (RIFT, type 27, dnfw.contact.program; the FX machine's phase 0): its knobs' records, after SPALL's;
# its sixteen OWN words (each track's claiming slot) in PLATEAU's former lines' room (PLATEAU off the DSP)
CONTACT_TABLES_DDR = 0x84000000 + _smp_types.TABLE_AREA + 0x15100   # RIFT v0.49: over the link; 0x8122d000 until v0.48
CONTACT_DDR = 0x82600000
assert not _plt_types.ON_DSP, "CONTACT's OWN words are in PLATEAU's lines' room"
# CHORUS (RIFT v0.33, type 28, dnfw.chorus.program; the Monomachine's chorus, kittito's port): its knobs' records and
# LP's coefficients after CONTACT's; its OWN words after CONTACT's; each track's chorus state and line (0x4400 B a
# track) in the Machinedrum's former P-I delay room (RIFT ships no Machinedrum: dsp's stream leaves it out)
# (RIFT v0.42: CHORUS's tables over the link: CHORUS_TABLES_DDR below; 0x8122e000 v0.33..v0.41)
CHORUS_OWN_DDR = CONTACT_DDR + 0x40
CONTACT_RB_DDR = CONTACT_DDR + 0x80          # RIFT v0.35: CONTACT's per-track last rendered block (16 words)
CHORUS_DDR = 0x82200000
assert CHORUS_DDR + 16 * 0x4400 <= SILT_DELAY_DDR
# GLASS (RIFT v0.18, the FLTR type 6, dnfw.glass.program): each slot's filter, envelope and vactrol
# state, 64 bytes a slot (after PLATEAU's lines, in THOLET's former ring)
GLASS_STATE_DDR = 0x82680000
assert CONTACT_RB_DDR + 16 * 4 <= GLASS_STATE_DDR and CHORUS_OWN_DDR + 16 * 4 <= CONTACT_RB_DDR   # (the v0.35 review's C3)
# RIFT v0.17 (owner, 2026-11-21): THOLET (v0.15, type 23) removed; its ring's DDR (0x82600000, 1 MB)
# and its link tables' room (+0x5000) are free; SMEAR's places are kept where v0.16 put them.
# RIFT v0.16: SMEAR (type 9, dnfw.smear, docs/smear.md): smear.asm between smp.asm and fascia.asm.
# Its code in the L2 room perc.asm's move left (0x200b1000..0x200bc000), lane 0's working frames
# after it; its voice's scratch, the stage's words and the mailboxes in the Machinedrum's former
# L2 (RIFT loads none of it); its tables, states and lane 1 in DDR.
SMEAR_L2_LOAD = 0x200B1000
SMEAR_SW = 0xB80000 + (SMEAR_L2_LOAD - 0x20000000) // 2
SMEAR_LANE0_L2 = 0x200B7400                  # WF, WB (16 KB) to 0x200bb400 (2026-12-16 FASCIA lean: 1 KB lower, with fascia.asm; 0x200b7800 until then)
SMEAR_L2_SPAN = SMEAR_LANE0_L2 - SMEAR_L2_LOAD   # the code's room: 26 KB
# (v0.58, the Stability Auditor's 15th report: lane 0 (mverb's L2 lines, at most 16 KB: mverb.program.layout) now ends
# exactly where fascia.asm starts)
assert SMEAR_LANE0_L2 + 0x4000 <= FSC_L2_LOAD
# RIFT v0.21 (owner, 2026-11-23: "replace the stock master reverb with Plateau"): mverb.asm (wr_mv,
# dnfw.mverb.program) in SMEAR's L2 room, SMEAR_CODE_ROOM (8 KB) after smear.asm's start; its register save area at the
# room's end; its state and lines in DDR after GLASS's states (THOLET's former ring). The stock reverb's
# core call (`CALL 0xb82d1a (DB)` and its two delay-slot pushes, 18 bytes at sw 0xb8370c, in the FX
# function) becomes `JUMP MVERB_SW`; wr_mv jumps back to sw 0xb83715, past the call.
SMEAR_CODE_ROOM = 0x2000                       # 8 KB (RIFT v0.26: the stretch's helpers are leaf subroutines, so smear.asm fits it)
MVERB_L2_LOAD = SMEAR_L2_LOAD + SMEAR_CODE_ROOM
MVERB_SW = 0xB80000 + (MVERB_L2_LOAD - 0x20000000) // 2
MVERB_SAVE_DM = SMEAR_LANE0_L2 - 0x80           # 29 words (2026-12-27: 0x80 higher, room for perc.asm; 0x100 below until then)
assert MVERB_SAVE_DM + 4 * 29 <= SMEAR_LANE0_L2   # (REVIEW-v0.62-t18 C2; perc.asm's end under it: l2_spans, where the objects are read)
MVERB_DDR = 0x82690000                          # 0x100 + 67,584 words, to 0x826d2100 (SMEAR's DDR at 0x82700000)
MVERB_SITE_SW = 0xB8370C
# RIFT v0.44, track routing (dnfw.route.program, docs/routing.md; after kittito's fork): route.asm (wr_rz) in
# mverb's room after its code and its 256 bytes of NOPs (mverb.asm's end is checked below), its words
# after it, below perc.asm; entered by a JUMP at the first instruction of stock's per-track routing
ROUTE_L2_LOAD = 0x200B4000
ROUTE_SW = 0xB80000 + (ROUTE_L2_LOAD - 0x20000000) // 2
ROUTE_DATA_L2 = 0x200B46C0                        # dnfw.route.program.D_NAMES (79 words; 0x200b4700 until v0.48: 47), to perc.asm's 0x200b4800; route.asm and its 128 B below it
ROUTE_SITE_SW = 0x1C1F1E
MVERB_SITE_STOCK = bytes.fromhex("0418b8001a2dfe5f0281d014c09fb8001437")
SMEAR_VB_L2 = 0x200A0000                     # program.VLayout (9.2 KB)
SMEAR_SCR_L2 = 0x200A2800                    # the stage's words (64 B)
SMEAR_MBOX = 0x200A3000                      # 16 mailboxes x 128 B
SMEAR_DDR = 0x82700000                       # (after v0.16's THOLET ring)
SMEAR_TABLES_DDR = SMEAR_DDR                 # WIN (computed), then the transform's: pairs (loaded), twiddles (computed)
SMEAR_VTABLES_DDR = 0x84000000 + _smp_types.TABLE_AREA + 0x5000   # the voice's tables and grain windows (over the link)
SMEAR_QSIN_DDR = 0x84000000 + _smp_types.TABLE_AREA + 0x7000      # the quarter sine (over the link)
SMEAR_PAIRS_DDR = 0x84000000 + _smp_types.TABLE_AREA + 0x8000     # the transform's swap pairs (over the link)
# RIFT v0.16 (the DSP's 1 MiB upload: SMEAR left it 30 KB over): ORGAN's and SMEAR's (v0.16: THOLET's too)
# tables are no longer in the DSP image. The ColdFire sends them at power-on over the sample link
# into the pool's table area (csrc/sampler/link.c K_TABLES, v0.26's route for the Machinedrum's),
# then READY's magic; ORGAN and SMEAR stay silent until it is there
LINK_TABLES_DDR = 0x84000000 + _smp_types.TABLE_AREA
LINK_READY_DDR = 0x84000000 + _smp_types.TABLE_READY
# RIFT v0.41 (STRATA took the DSP image past the 1 MiB upload buffer): LIGATURE's patches (6.8 KB) and STRATA's
# tables go over the link too, where SMEAR's vocoder tables would go (never sent while VOC is off); LIGATURE
# and STRATA stay silent until READY's magic, as ORGAN does
LIG_TABLES_DDR = LINK_TABLES_DDR + 0x7000
STRATA_TABLES_DDR = LINK_TABLES_DDR + 0x8C00
# RIFT v0.42 (QA A3's packet took the DSP image past the 1 MiB upload buffer again): SILT's constants (0x2b8 B) and
# CHORUS's records and LP's coefficients (0x300 B) over the link too, after STRATA's; SILT and CHORUS stay silent
# until READY's magic, as ORGAN, LIGATURE and STRATA do (once the +Drive is up and the RAM check has answered, then the tables sent: not measured yet, v0.42 review B3)
SILT_TABLES_DDR = LINK_TABLES_DDR + 0x9280
CHORUS_TABLES_DDR = LINK_TABLES_DDR + 0x9540
SILT2_TABLES_DDR = LINK_TABLES_DDR + 0x15740     # 2026-12-22: SILT 2's records and tables (dnfw.silt2.slot: 1,000 B), after the walk's sine
JUNCTION_TABLES_DDR = LINK_TABLES_DDR + 0x9840   # RIFT v0.43: JUNCTION's knobs and its six networks (DIGIDRUM's slot)
# RIFT v0.44 (JUNCTION's HAT METAL took the DSP image past the 1 MiB upload buffer): the sample machines' tables over the
# link too: PERC's exp2 (their pitch; PERC's tan after it is never shipped nor read, its room kept) and the DT2
# reader's coefficients. The sample voices stay silent until READY's magic (dnfw.sampler.program: the voice is
# not rendered, its block zeroed); 0x81216000 and 0x81218000 in DDR until v0.43
# (past +0x11b84: the Machinedrum's host tables, which the PERC and Monomachine models' tests still place over the
# link's start, never reach them)
PERC_TABLES_DDR = LINK_TABLES_DDR + 0x12000      # 4,108 B of room (exp2's 2,052 sent), to +0x1300c
SMP_TABLES_DDR = LINK_TABLES_DDR + 0x13100       # 6,164 B, to +0x14914
# RIFT v0.49: the same table read from L2 by the voices: the Monomachine scratch's head (no RIFT code uses
# 0x200A4000..0x200A7000; RIFT's walk words start at MNM_KEYS_OFF 0x3000), copied there once
# (sampler.program.tables_l2), its flag word after it
SMP_TABLES_L2 = MNM_SCRATCH_L2
SMP_TABLES_L2_END = MNM_SCRATCH_L2 + 0x3000
# 2026-12-16 (FASCIA lean, docs/stability/fascia-lean.md): FASCIA's tables and the walk's sine (fascia.program.L2_TABLES)
# copied once from their link copies into the same free, zero-loaded room, after the DT2 reader's (which ends at +0x1818)
FSC_TABLES_L2 = MNM_SCRATCH_L2 + 0x2000
ORGAN_L2_CTL = SMP_TABLES_L2_END - 16                       # ORGAN_TABLES_L2's words (organ.program.pipes_l2): zero-loaded
# RIFT v0.44: JUNCTION's HAT METAL words (dnfw.junction.program.MET) for the voice being rendered, in L1 where
# nothing of RIFT's reads: inside GRAN's former state (GRAN retired, not built; 0x2e4b00..0x2e5300), below the
# Monomachine's render scratch (0x2e5400) and past v0.45's a2f state (to 0x2e4800). (The v0.44 review's M-C2.)
JUNCTION_METAL_L1 = 0x2E5000
# 2026-12-29: the sample reader's block (sampler.program.read_block, READ_WORDS words, then FAST_L's two), in L1 in the Monomachine's former render scratch, which no
# object of RIFT's touches (docs/memmap-footprint.json: nothing in 0x2e513c..0x2e6400). Written before it is read, every voice
SMP_FAST_DM = 0x2E5400
GUARD_LASTS_DM = JUNCTION_METAL_L1 - 0x100                      # RIFT v0.48: perc.guard.LASTS, then AT, RUN (v0.48) and STRIKE (v0.54): 4 x 16 words, in the filters' former room
SMEAR_STATE_DDR = SMEAR_DDR + 0x14000        # 16 x 512 B
SMEAR_LANE0_DDR = SMEAR_DDR + 0x18000        # P, RING (16,392 B each lane)
SMEAR_LANE1_DDR = SMEAR_DDR + 0x1C800
SMEAR_LANE1_W = SMEAR_DDR + 0x21000          # lane 1's WF, WB (16 KB)

IDLE_SITE_SW = 0xB88ABB                      # prvIdleTask's back edge: jump (pc,-0x10)
IDLE_SITE_STOCK = bytes.fromhex("3e07ff00f0ff")
IDLE_RETURN_SW = 0xB88AAB                    # the loop's top: call prvCheckTasksWaitingTermination
CALL_SITE_SW = 0x1C9FB9                      # the handler's `r4 = 0x268438` before `cjump 0x1c2712`
CALL_SITE_STOCK = bytes.fromhex("040f26003884")
# DN2 mk2's F28 (RIFT 0.62-t3): the audio task's skip, `IF NOT SZ JUMP (PC, 0xa)` to the JUMP back to its loop,
# becomes `IF NOT SZ JUMP SLIP_SW` (page_slip.asm), which flips the page word and goes back to the loop
SLIP_SITE_SW = 0x1C9FF1
SLIP_SITE_STOCK = bytes.fromhex("300700000a00")
# v0.25: the recorder's preview (dnfw.sampler.program.pvmix). The per-block driver's call of
# 0x1c9d3f (the main mix into the SPORT page): `CJUMP 0x1c9d3f (DB)` and its two delay-slot
# pushes, 18 bytes from sw 0x1c9fd2. The site becomes `JUMP PVMIX_SW`; wr_pvmix ends with
# these same three instructions (absolute: the call, its pushes and its return are stock's).
PVMIX_SITE_SW = 0x1C9FD2
PVMIX_SITE_STOCK = bytes.fromhex("04181c003f9dfe5f00814d18c09f1c00da9f")
PVMIX_ROOM = PVMIX_ROOM_                           # its place: the last 768 bytes of the sample machines' L2 span (RIFT v0.22; 1 KB until v0.21)


class DspError(ValueError):
    pass


def lookup16() -> bytes:
    """the relocated machine lookup: [-1] = 0, then type -> engine slot: the stock five
    and ours as themselves, the sample machines (8..12) to 5 -- PERC's slot, so the stock
    code takes the one path for them the runner and the instrument have proven (the
    record's +0x1b4 copy indexes 8-entry tables at sw 0x1c299f and in the render code; 8
    and above would read past them). PERC and the sample machines tell themselves apart by
    the frame's own type word; one whose machine has no renderer yet stays silent on that
    slot. Any other type reads 0 (FM Tone), as stock answers 5-7."""
    from ..perc import program as _pp
    gone = {5, *MNM_TYPES} if _pp.RIFT else set()     # RIFT: no Machinedrum or Monomachine engine
    table = [0 if t in gone else
             t if t < 5 or t in ENGINES and t < 8 else
             SMP_ENGINE_SLOT if t in SMP_TYPES or t in MNM_TYPES or t in FASCIA_TYPES
             or (_pp.RIFT and t >= _fsc_types.TYPE) else 0   # (the auditor's F102, report 49, trial V: a walk type out of
             # the build, LIGATURE's 21 now, keeps the silent slot: a saved LIGATURE track no longer runs FM Tone's engine)
             for t in range(MACHINE_TYPES)]
    return struct.pack(f"<{1 + MACHINE_TYPES}I", 0, *table)


def sw_to_load(sw: int) -> int:
    return LOAD_ALIAS + 2 * sw


def dm_to_load(dm: int) -> int:
    return LOAD_ALIAS + dm


def l2_sw_to_load(sw: int) -> int:
    return L2_LOAD + 2 * (sw - L2_SW)


def code_load(sw: int) -> int:
    """the load address of code at SW, in L1 or in L2"""
    return l2_sw_to_load(sw) if sw >= L2_SW else sw_to_load(sw)


def _code() -> dict:
    if not CODE.exists():
        raise DspError(f"{CODE.name} is missing: run scripts/gen_waverider_sharc.py")
    return json.loads(CODE.read_text(encoding="utf-8"))


def objects() -> dict[str, bytes]:
    """The committed SHARC objects: PERC, the entry JUMP, the stubs, the filters, the machines."""
    spec = _code()
    return {name: sharc_object.load_bytes(bytes.fromhex(spec[name]["object_parcels_be"]))
            for name in ("perc", "smp", "entry_jump", "idle_load", "idle_jump", "block_count",
                         "entry_mark", "emark_jump", "page_slip", "slip_jump", "lookup_ptr", "ping",
                         "pvmix", "pvmix_jump", "fascia", "smear", "mverb", "mverb_jump",
                         "route", "route_jump", "route_site_stock", "a2f") + (("park",) if PARK else ()) + (("metro",) if METRO else ())
            + (("fxrest",) if FXREST else ()) + (("chrest",) if CHREST else ()) + (("felt",) if FELT else ())}


def chrest_jumps() -> list[tuple[int, bytes, bytes]]:
    """(site sw, stock's instruction there, ours): the overdrive's two calls, the sends' loop, the one-pole's entry"""
    if not CHREST:
        return []
    od, sends, op = _code()["chrest_jumps"]
    b = lambda h: sharc_object.load_bytes(bytes.fromhex(h))                   # noqa: E731
    return [(s, b(f"180400{OD_SW:06x}"), b(od["object_parcels_be"])) for s in OD_SITES] + \
        [(SENDS_SITE_SW, b(SENDS_STOCK), b(sends["object_parcels_be"])), (OP_SW, b(OP_STOCK), b(op["object_parcels_be"]))]


def felt_patches() -> list[tuple[str, int, bytes, bytes]]:
    """(what, load address, stock's bytes there, ours): the filters' two tables, their two lengths, the type's number"""
    if not FELT:
        return []
    b = lambda h: sharc_object.load_bytes(bytes.fromhex(h))                   # noqa: E731
    w = lambda v: struct.pack("<I", v)                                        # noqa: E731
    return [
        ("the filters' setup table", sw_to_load(0x1C9188), b(f"0f14{FILTER_SETUP_DM:08x}"), b(f"0f14{FELT_TABLES_DM:08x}")),
        ("the filters' loop table", sw_to_load(0x1C9587), b(f"0f14{FILTER_LOOP_DM:08x}"), b(f"0f14{FELT_TABLES_DM + 32:08x}")),
        ("the setup table's length, 7 -> 8", sw_to_load(0x1C917F), b("0f8d0007"), b("0f8d0008")),
        ("the loop table's length, 7 -> 8", sw_to_load(0x1C957E), b("0f810007"), b("0f810008")),
        (f"filter type {FELT_TYPE}'s number, 0 -> {FELT_N}", dm_to_load(FILTER_MAP_DM + 4 * FELT_TYPE), w(0), w(FELT_N))]


def _felt_tables() -> bytes:
    from ..felt import program as _FP
    assert FELT_WORDS_DM >= FELT_TABLES_DM + 64 and _FP.Layout(FELT_WORDS_DM).end <= FELT_END_DM
    return struct.pack("<16I", *FILTER_SETUP, FILTER_SETUP[FILTER_LP4], *FILTER_LOOP, FELT_SW)


def fxrest_jumps() -> list[tuple[int, bytes, bytes]]:
    """(site sw, the stock CJUMP there, ours) for each send effect"""
    if not FXREST:
        return []
    from . import fxrest as FX
    out = []
    for e, j in zip(FX.EFFECTS, _code()["fxrest_jumps"], strict=True):
        stock = sharc_object.load_bytes(bytes.fromhex(f"180400{e.stock:06x}"))
        ours = sharc_object.load_bytes(bytes.fromhex(j["object_parcels_be"]))
        if int(j["at_sw"], 16) != e.site or len(ours) != len(stock):
            raise DspError(f"the {e.name}'s jump is not one CJUMP at sw {e.site:#x}")
        out.append((e.site, stock, ours))
    return out


def pvmix_object() -> bytes:
    """wr_pvmix with its last three instructions (48-bit placeholders) replaced by the
    stock's own call of 0x1c9d3f and its delay-slot pushes (section7 checks the stock has
    exactly these at PVMIX_SITE_SW)"""
    code = objects()["pvmix"]
    site = PVMIX_SITE_STOCK
    from ..sampler.program import PVMIX_TAIL
    code, after = code[:-6], code[-6:]          # the JUMP back to the driver stays
    tail = code[-len(PVMIX_SITE_STOCK):]
    for k, w in enumerate(PVMIX_TAIL):
        c = tail[6 * k:6 * k + 6]               # `R0 = imm32` (17a): its low parcels the immediate
        if c[2:4] != (w >> 16).to_bytes(2, "little") or c[4:6] != (w & 0xFFFF).to_bytes(2, "little"):
            raise DspError(f"pvmix.asm's last instructions are not its placeholders ({tail.hex()})")
    return code[:-len(PVMIX_SITE_STOCK)] + site + after


def spans() -> list[tuple[str, int, bytes]]:
    """(what, load address, payload) of every block this adds, in stream order.

    Each payload is zero-padded up to the next span's start (the last to REGION's
    end), so the region is written end to end and every code object is followed by
    at least 64 bytes of zeros (a zero word is a NOP)."""
    obj = objects()
    raw = [
        ("free since v0.11 (Waverider's reader and osc 2; zeros)", REGION[0], b""),
        ("state: save area, PERC scratch, idle_load's counters (zeros; RIFT v0.58: FASCIA's post costs at their first)", STATE_DM, _state_block()),
        ("PERC state: 16 voices x 128 bytes (zeros)", PERC_STATE_DM, bytes(16 * PERC_STATE_STRIDE)),
        ("idle_load.asm (wr_idle)", IDLE_DM, obj["idle_load"]),
        ("block_count.asm (wr_count)", COUNT_DM, obj["block_count"]),
        ("entry_mark.asm (wr_emark)", EMARK_DM, obj["entry_mark"]),
        ("page_slip.asm (wr_slip; DN2 mk2's F28)", SLIP_DM, obj["page_slip"]),
        ("machine lookup, 16 types ([-1] guard, then the table; v0.13)", LOOKUP16_DM - 4, lookup16()),
        ("sample machines' state: 16 voices x 128 bytes (zeros)", SMP_STATE_DM, bytes(16 * SMP_STATE_STRIDE)),
        ("sample machines' scratch (zeros)", SMP_SCRATCH_DM, bytes(0x100)),
        ("the recorder's staging block: 32 floats (zeros)", SMP_STAGE_DM, bytes(0x80)),
        ("the fast link's scratch and packet buffer (zeros; v0.16)", SMP_LINK_DM, bytes(0x500)),
        ("sample machines' decimators: 16 voices x 48 bytes (zeros; v0.18)", SMP_DEC_DM, bytes(16 * 48)),
        ("the recorder's GAIN: index, factor (zeros; v0.50)", REC_GAIN_DM, bytes(8)),
        # v0.45: PING removed: ping.asm is the shared tail alone (still at PING_SW; every
        # machine of ours returns through it). PING's state span went with it; the stub pads
        # with zeros to REGION's end, so those bytes still load as zeros.
        ("ping.asm (wr_ping: the shared tail)", PING_CODE_DM, obj["ping"]),
    ]
    from ..glass import coldfire as _glc
    if _glc.ON:
        raw += [("a2f.asm (wr_a2f: ANALOG 2's filters; RIFT v0.45)", A2F_CODE_DM, obj["a2f"]),
                ("ANALOG 2's filters: the slots' state and words (zeros), the mix tables (RIFT v0.45)", A2F_STATE_DM, _a2f_state())]
    else:
        # RIFT v0.46: ANALOG 2's filters out (glass.coldfire.ON False): nothing reads past the shared tail's NOPs up to
        # JUNCTION's METAL place (PING's state and GRAN's code before v0.45, a2f's in v0.45), so it is not loaded (the
        # DSP image's 1 MiB: about 18 KB back); JUNCTION's METAL place, the Monomachine render scratch and FASCIA's
        # scratch after it load as zeros as before
        tail = PING_CODE_DM + (len(obj["ping"]) + 64 + 0xFF) // 0x100 * 0x100
        raw += [("not loaded (RIFT v0.46: the filters' room)", tail, None)]
        if FELT:
            raw += [("felt.asm (wr_felt: FELT, the filter type on Lowpass 4's page)", FELT_CODE_DM, obj["felt"]),
                    ("the filters' two jump tables with FELT's entries, and FELT's words (zeros)", FELT_TABLES_DM, _felt_tables()),
                    ("not loaded (the rest of the filters' room)", FELT_END_DM, None)]
        raw += [
                # RIFT v0.48: the guard's last sample of each slot (perc.guard.LASTS), zeros at load
                ("the guard's last samples (zeros; RIFT v0.48)", GUARD_LASTS_DM, b""),
                ("JUNCTION's METAL place, the Monomachine render scratch, FASCIA's scratch (zeros)", JUNCTION_METAL_L1, b"")]
    out = []
    for k, (what, at, payload) in enumerate(raw):
        if payload is None:
            continue
        end = raw[k + 1][1] if k + 1 < len(raw) else REGION[1]
        if len(payload) > end - at:
            raise DspError(f"{what} ({len(payload)} bytes) does not fit before {end:#x}")
        if "asm" in what and end - at - len(payload) < 64:
            raise DspError(f"{what} leaves fewer than 64 bytes of NOP padding")
        out.append((what, dm_to_load(at), payload + bytes(end - at - len(payload))))
    return out


def _a2f_state() -> bytes:
    from ..a2filters import program as _AP
    assert _AP.STATE == A2F_STATE_DM
    return _AP.state_bytes()


def _shft_tables() -> bytes:
    from ..shft import live as shft_live
    return shft_live.tables_bytes()[0]


def _md_core():
    from ..md import core
    return core


def _perc_tables() -> bytes:
    from ..perc import machines as perc_machines
    from ..perc import program as _pp
    data, at = perc_machines.tables_bytes()
    if _pp.RIFT:
        # RIFT v0.41 (the DSP's 1 MiB upload buffer): no PERC voice, so only the sample machines' exp2 table is
        # read (smp.asm: PM.exp2 through PERC_TABLES_DDR + at["exp2"]); PERC's tan table is not shipped
        assert at["exp2"] == 0
        return data[:at["tan"]]
    return data


def ddr_spans() -> list[tuple[str, int, bytes]]:
    """(what, load address, payload) of each DDR span (load address = address): the
    machines' and filters' state (zeros, so fill blocks) and tables."""
    from ..perc import program as _pp
    out = [
        # (v0.45: "PING tables" at PING_TABLES_DDR dropped with PING)
        # v0.31: PERC's amp modulation (AMD) reads SHFT's sine here (dnfw.perc.live.layout).
        # v0.28 dropped this span with SHFT, so AMD read whatever the DDR held: on the
        # instrument any AMD above 0 silenced everything until a reboot (users' reports on
        # v0.29 and v0.30). The sine only; test_waverider_dsp checks every table PERC reads
        # is loaded by a span.
        # (stabilization: PERC's amp-modulation sine, SHFT's table, over the link since v0.57: link_tables)
        # (RIFT v0.44: "PERC tables" and the DT2 sample reader's coefficients over the link: link_tables)
        *((("PLATEAU's records (dnfw.plateau.program.tables_bytes; RIFT v0.17)", PLATEAU_TABLES_DDR, _plt_tables()),)
          if _plt_types.ON_DSP else ()),
        ("Machinedrum sine and tables (zeros: the DSP decodes them; v0.24)", MD_TABLES_DDR,
         bytes(_md_core().TABLE_LAYOUT[_md_core().SHIPPED][0])),
        # v0.26: what ships (the host's pitch table and zpack) comes over the fast link from
        # the ColdFire at power-on (dnfw.mods.waverider's table chunk): not in this stream
        ("Machinedrum P-I delay lines: 16 slots x 8 KB (zeros; v0.32)", MD_DELAY_DDR,
         bytes(16 * _md_core().PI_DELAY_STRIDE)),
        ("sample pool: its empty directory's magic and count (v0.17: no test sounds; the +Drive's load in)",
         SMP_POOL_DDR, _smp_pool()[:8]),
        ("sample pool: the rest of its directory and names (zeros)", SMP_POOL_DDR + 8,
         bytes(len(_smp_pool()) - 8))]
    if _pp.RIFT:   # RIFT: no Machinedrum engine (PERC's tables stay: the sample machines read them)
        out = [x for x in out if not x[0].startswith("Machinedrum")]
    if DSP_ID:                                  # (into the directory page's zeros: the words between LIBID's and CMD's)
        ids = b"".join(w.to_bytes(4, "little") for w in dsp_id_words(out))
        k = next(i for i, x in enumerate(out) if x[1] <= DSP_ID_DDR and DSP_ID_DDR + 32 <= x[1] + len(x[2]))
        w_, at_, pl_ = out[k]
        o_ = DSP_ID_DDR - at_
        assert pl_[o_:o_ + 32] == bytes(32)
        out[k] = (w_ + f"; this build's identity at +{DSP_ID_OFF:#x} (dsp.DSP_ID, 2026-12-20)", at_, pl_[:o_] + ids + pl_[o_ + 32:])
    return out


# 2026-12-20 (the owner's unit, 0.62-t4; "almost every build since the beginning"): FASCIA silent right after a firmware
# update, fine after a power cycle. Is the DSP running this firmware's code after the update's restart? Eight words this
# image loads into the pool's directory page (its zeros between LIBID's words and the command area; the link sends that
# page only from its first load, after the question): link.c asks the DSP for their sums (CMD_VERIFY, which every RIFT
# DSP answers) once the RAM check has its verdict, and puts up "POWER OFF AND ON" on RIFT's pages when they are not this
# build's. False: nothing loaded, nothing asked.
DSP_ID = True
# (the Stability Auditor's F103, report 50, its trial W: 0xec0 lay on BOUNCE's buffer directory (BUF_DIR 0xe10, 16 halves
# of 12 bytes, to 0xed0): a take into buffer 8 wrote over four of the words. 0xed0..0xef0: the 48 free bytes before CMD's)
DSP_ID_OFF = _smp_types.CMD_OFFSET - 0x30       # 0xed0: the directory page, after the buffer directory, before CMD's
DSP_ID_DDR = 0x84000000 + DSP_ID_OFF
assert _smp_types.BUF_DIR + _smp_types.BUF_HALVES * _smp_types.BUF_ENTRY <= DSP_ID_OFF and DSP_ID_OFF + 32 <= _smp_types.CMD_OFFSET


def dsp_id_words(ddr=None) -> list[int]:
    """the build's identity: sha256 over every other payload the image loads (spans, l2_spans, ddr_spans), 8 words"""
    import hashlib
    h = hashlib.sha256()
    for fn in (spans, l2_spans):
        for w, at, pl in fn():
            h.update(at.to_bytes(4, "little") + pl)
    if ddr is None:                             # the image's spans with the identity's own 32 bytes as zeros
        ddr = []
        for w, at, pl in ddr_spans():
            if at <= DSP_ID_DDR < at + len(pl):
                o_ = DSP_ID_DDR - at
                pl = pl[:o_] + bytes(32) + pl[o_ + 32:]
            ddr.append((w, at, pl))
    for w, at, pl in ddr:
        h.update(at.to_bytes(4, "little") + pl)
    d = h.digest()
    return [int.from_bytes(d[4 * k:4 * k + 4], "little") or 1 for k in range(8)]


def dsp_id_sums() -> tuple[int, int]:
    """link.c's sums (x += word; y += x, mod 2**32) over the identity's 8 words"""
    x = y = 0
    for w in dsp_id_words():
        x = (x + w) & 0xFFFFFFFF
        y = (y + x) & 0xFFFFFFFF
    return x, y


def _perc_sine() -> bytes:
    from ..shft import live as SL
    data, at = SL.tables_bytes()
    return data[at["sin"]:at["pow2"]]


def link_tables() -> bytes:
    """RIFT v0.16: the bytes the ColdFire sends to LINK_TABLES_DDR at power-on (dnfw.mods.waverider
    _tables): ORGAN's at +0, SMEAR's voice tables at +0x5000, its quarter sine at +0x7000, its swap
    pairs at +0x8000 (dnfw.waverider.dsp's *_DDR; RIFT v0.17: THOLET's +0x5000 gone, SMEAR's moved down).
    RIFT v0.41: with the vocoder off, LIGATURE's at +0x7000 and STRATA's at +0x8c00 in their place"""
    from ..smear import ddr as SD               # (the committed words: the build needs no numpy)
    tabs = [(ORGAN_TABLES_DDR, _organ_tables()), (SMEAR_VTABLES_DDR, SD.table_bytes("vtables"))]
    if SD.VOC_ON:                               # (ddr's, not live's: no numpy in the build)
        raise DspError("SMEAR's vocoder tables and LIGATURE's and STRATA's share the link's room (RIFT v0.41): move them first")
    # RIFT v0.26: the FFT vocoder off: its quarter sine and swap pairs are never read, so they are not sent
    if _lig_types.ON_DSP:                       # 2026-12-20: LIGATURE out of the build (ligature.machines.ON_DSP)
        tabs += [(LIG_TABLES_DDR, _lig_tables())]
    tabs += [(STRATA_TABLES_DDR, _str_tables()),
             (SILT_TABLES_DDR, _silt_tables()) if _slt_types.SILT_V1 else (SILT2_TABLES_DDR, _silt2_tables()), (CHORUS_TABLES_DDR, _chr_tables()),   # RIFT v0.42
             (JUNCTION_TABLES_DDR, _jnc_tables()),   # RIFT v0.43: JUNCTION
             (PERC_TABLES_DDR, _perc_tables()), (SMP_TABLES_DDR, _smp_tables()),   # RIFT v0.44: the sample machines'
             # RIFT v0.49 (HAT's pages 2 and 3): FASCIA's, CONTOUR's, SPALL's and CONTACT's too
             (FSC_TABLES_DDR, _fsc_tables()), (CONTOUR_TABLES_DDR, _ctr_tables()),
             (SPALL_TABLES_DDR, _spl_tables()), *(((CONTACT_TABLES_DDR, _cnt_tables()),) if _cnt_types.ON_DSP else ()),   # (2026-12-22: contact.machines.ON_DSP)
             (SHFT_TABLES_DDR, _perc_sine())]   # stabilization (v0.57): the walk's sine, out of the image
    tabs.sort()
    size = (max(at + len(d) for at, d in tabs) - LINK_TABLES_DDR + 63) & ~63
    if LINK_TABLES_DDR + size > 0x84000000 + _smp_types.WIRE_AREA:   # RIFT v0.44 (its review's T-C3): the WIRE area starts 256 KB in
        raise DspError(f"the link's tables ({size:#x} B) run into the WIRE area")
    if size > _smp_types.TABLE_ROOM - 512:     # RIFT v0.42: the pool's table area (READY's word at its end)
        raise DspError(f"the link's tables ({size:#x} B) do not fit the table area ({_smp_types.TABLE_ROOM:#x})")
    out = bytearray(size)
    end = LINK_TABLES_DDR
    for at, data in tabs:
        if at < end:
            raise DspError(f"the link's tables: {at:#x} overlaps the table before it (to {end:#x})")
        off = at - LINK_TABLES_DDR
        out[off:off + len(data)] = data
        end = at + len(data)
    return bytes(out)


def smear_layout():
    from ..smear import stage as SG
    from ..perc import program as PP
    return SG.SLayout(SMEAR_SCR_L2, SMEAR_MBOX, SMEAR_STATE_DDR, SMEAR_VB_L2, SMEAR_TABLES_DDR,
                      SMEAR_VTABLES_DDR, SMEAR_QSIN_DDR,
                      ((SMEAR_LANE0_L2, SMEAR_LANE0_DDR), (SMEAR_LANE1_W, SMEAR_LANE1_DDR)), PP.BUFFERS,
                      pairs=SMEAR_PAIRS_DDR, ready=LINK_READY_DDR, cost=SMEAR_MBOX + 16 * 128,
                      smp_pos=SMP_STATE_DM)   # (the guard's cost words after the mailboxes)


def _chr_tables() -> bytes:
    from ..chorus import ddr                   # (no numpy: the committed ddr.json)
    return ddr.tables_bytes()


def _cnt_tables() -> bytes:
    from ..contact import ddr                  # (no numpy: the committed ddr.json)
    return ddr.tables_bytes()


def _str_tables() -> bytes:
    from ..strata import ddr                   # (no numpy: the committed ddr.json)
    return ddr.tables_bytes()


def _spl_tables() -> bytes:
    from ..spall import ddr
    return ddr.tables_bytes()


def _ctr_tables() -> bytes:
    from ..contour import ddr
    return ddr.tables_bytes()


def _plt_tables() -> bytes:
    from ..plateau import ddr
    return ddr.tables_bytes()


def _jnc_tables() -> bytes:
    from ..junction import ddr                 # RIFT v0.43 (no numpy: the committed ddr.json)
    return ddr.tables_bytes()


def _dgd_tables() -> bytes:
    from ..digidrum import ddr
    return ddr.tables_bytes()


def _lig_tables() -> bytes:
    from ..ligature import ddr
    return ddr.tables_bytes()


def _silt2_tables() -> bytes:
    import json
    import pathlib
    ws = json.loads((pathlib.Path(__file__).parent.parent / "silt2" / "tables.json").read_text())["words"]
    return b"".join(int(w, 16).to_bytes(4, "little") for w in ws)


def _silt_tables() -> bytes:
    from ..silt import ddr
    return ddr.tables_bytes()


def _organ_tables() -> bytes:
    from ..organ import ddr
    return ddr.tables_bytes()


def _fsc_tables() -> bytes:
    from ..fascia import machines as fsc_machines
    if not fsc_machines.FASCIA_V1:              # 2026-12-21: FASCIA 2's, in the same room
        import json
        import pathlib
        ws = json.loads((pathlib.Path(__file__).parent.parent / "fascia2" / "tables.json").read_text())["words"]
        return b"".join(int(w, 16).to_bytes(4, "little") for w in ws)
    from ..fascia import program as fsc_program
    return fsc_program.tables_bytes()


def _smp_tables() -> bytes:
    from ..sampler import program as smp_program
    return smp_program.tables_bytes()


def _smp_pool() -> bytes:
    from ..sampler import live as smp_live
    # v0.17: the Machinedrum's tables needed the DSP image's room, and since v0.16 the
    # +Drive holds the owner's own samples: the build ships an empty pool (the runner puts
    # the test sounds in itself, as the ColdFire's loader would)
    return smp_live.pool_bytes([], SMP_POOL_DDR)


def l2_spans() -> list[tuple[str, int, bytes]]:
    """(what, load address, payload) of what goes in L2: PERC's code, then the sample
    machines', each zero-padded to its span (so at least 64 bytes of NOPs after it)."""
    obj = objects()
    out = []
    for what, name, at, span in (("perc.asm (wr_perc), in L2", "perc", PERC_L2_LOAD, PERC_L2_SPAN),
                                 ("smp.asm (wr_smp), in L2", "smp", SMP_L2_LOAD, SMP_L2_SPAN)):
        code = obj[name]
        if name == "smp":                       # v0.25: wr_pvmix in the span's last 1 KB
            room = PVMIX_L2_LOAD - at
            pv = pvmix_object()
            if room - len(code) < 64 or PVMIX_ROOM - len(pv) < 64:
                raise DspError(f"smp.asm ({len(code)} bytes) or pvmix.asm ({len(pv)}) leaves fewer than "
                               "64 bytes of its room")
            out.append((what, at, code + bytes(room - len(code)) + pv + bytes(PVMIX_ROOM - len(pv))))
            continue
        if span - len(code) < 64:
            raise DspError(f"{name}.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
        from ..perc import program as _pp
        if name == "perc" and _pp.RIFT:          # RIFT: the head only, then 128 bytes of NOPs
            if PERC_L2_LOAD + len(code) + 128 > MVERB_SAVE_DM:     # RIFT v0.41: inside mverb's room, below its save area
                raise DspError(f"perc.asm ({len(code)} bytes) runs into mverb's save area at {MVERB_SAVE_DM:#x}")
            out.append(("perc.asm (wr_perc: RIFT's chain head), in L2", at, code + bytes(128)))   # BRANCH-12: 12 instructions (72 B) after its last JUMP
            continue
        out.append((what, at, code + bytes(span - len(code))))
    # v0.32: the voices' working state (zeros)
    from ..perc import program as _pp
    if not _pp.RIFT:                            # RIFT: no Machinedrum voices, no DPRO tables
        out.append(("Machinedrum voices: 16 slots x 1 KB, in L2 (zeros; v0.32)", MD_STATE_L2,
                    bytes(16 * _md_core().MD_STRIDE)))
    out.append(("Monomachine scratch and the voice order, in L2 (zeros; v0.32)", MNM_SCRATCH_L2,
                bytes(MNM_SCRATCH_BYTES)))
    if not _pp.RIFT:
        out.append(("the DPRO tables' room in L2 (zeros, filled by the build; v0.36)", MNM_DT_L2,
                    bytes(MNM_DT_BYTES)))
    out.append(("the main mix's tap for the recorder's MAIN, in L2 (zeros; v0.37)", MAIN_TAP_L2,
                bytes(MAIN_TAP_BYTES)))
    # v0.45: FASCIA: its voices' state (zeros: every voice off) and its code
    out.append(("FASCIA voices 0..7, in L2 (zeros; v0.45)", FSC_STATE_L2, bytes(FSC_STATE_SPAN)))
    out.append(("FASCIA voices 8..15, in L2 (zeros; v0.45)", FSC_STATE2_L2, bytes(FSC_STATE_SPAN)))
    code = obj["fascia"]
    if FSC_L2_SPAN - len(code) < 256:
        raise DspError(f"fascia.asm ({len(code)} bytes) leaves fewer than 256 bytes of its L2 span")
    if _org_types.PIPES_L2 and FSC_L2_LOAD + len(code) + 256 > ORGAN_TABLES_L2:
        raise DspError(f"fascia.asm ({len(code)} bytes) runs into ORGAN's tables in L2 at {ORGAN_TABLES_L2:#x}")
    # RIFT: the code and 256 bytes of NOPs (zeros), not the whole span (the DSP image's room)
    out.append(("fascia.asm (wr_fsc), in L2 (v0.45; RIFT: in PERC's former room)", FSC_L2_LOAD, code + bytes(256)))
    if PARK:                                     # Fresh Eyes 2: park.asm's code, NOPs to its state, its state (zeros)
        if FSC_L2_LOAD + len(code) + 256 > PARK_L2_LOAD:
            raise DspError(f"fascia.asm ({len(code)} bytes) runs into park.asm at {PARK_L2_LOAD:#x}")
        pk = obj["park"]
        if FXREST:
            from . import fxrest as FX
            fxr = obj["fxrest"]
            if FX.LOAD != FXR_L2_LOAD or FX.LOAD + len(fxr) + 64 > FX.CHANGE_SMP or FX.CHANGE_SMP + 64 != FX.STATE or FXR_L2_LOAD - PARK_L2_LOAD - len(pk) < 64 \
                    or FX.STATE + FX.STATE_BYTES > METRO_L2_LOAD:
                raise DspError(f"fxrest.asm ({len(fxr)} bytes) or park.asm ({len(pk)}) outgrows its L2 room, or fxrest.py has it elsewhere")
            pk = pk + bytes(FXR_L2_LOAD - PARK_L2_LOAD - len(pk)) + fxr + bytes(FX.ROOM - len(fxr)) + FX.state_bytes()
        if METRO:
            if METRO_L2_LOAD - PARK_L2_LOAD - len(pk) < 0 or len(obj["metro"]) > 192:
                raise DspError(f"park.asm ({len(pk)} bytes) or metro.asm ({len(obj['metro'])}) outgrows its L2 room")
            if CHREST:
                if CHREST_ROOM - len(obj["chrest"]) < 32 or len(pk) > CHREST_L2_LOAD - PARK_L2_LOAD:
                    raise DspError(f"chrest.asm ({len(obj['chrest'])} bytes) outgrows its L2 room")
                pk = pk + bytes(CHREST_L2_LOAD - PARK_L2_LOAD - len(pk)) + obj["chrest"]
            pk = pk + bytes(METRO_L2_LOAD - PARK_L2_LOAD - len(pk)) + obj["metro"]
        if PARK_ROOM - len(pk) < 64:
            raise DspError(f"park.asm ({len(pk)} bytes) leaves fewer than 64 bytes of its L2 room")
        out.append(("park.asm (wr_park) and its state, in L2 (Fresh Eyes 2; DN2 mk2's F48)", PARK_L2_LOAD,
                    pk + bytes(PARK_ROOM - len(pk)) + bytes(PARK_STATE_SPAN)))
    code = obj["smear"]                          # RIFT v0.16: SMEAR's stage
    if SMEAR_L2_SPAN - len(code) < 256:
        raise DspError(f"smear.asm ({len(code)} bytes) leaves fewer than 256 bytes of its L2 room")
    if SMEAR_CODE_ROOM - len(code) < 256:
        raise DspError(f"smear.asm ({len(code)} bytes) runs into mverb.asm's room")
    out.append(("smear.asm (wr_smr), in L2 (RIFT v0.16)", SMEAR_L2_LOAD, code + bytes(256)))
    code = obj["mverb"]                          # RIFT v0.21: the master reverb
    if MVERB_SAVE_DM - MVERB_L2_LOAD - len(code) < 256:
        raise DspError(f"mverb.asm ({len(code)} bytes) leaves fewer than 256 bytes of its L2 room")
    if PERC_L2_LOAD - MVERB_L2_LOAD - len(code) < 256:   # RIFT v0.41: perc.asm after it in its room
        raise DspError(f"mverb.asm ({len(code)} bytes) runs into perc.asm at {PERC_L2_LOAD:#x}")
    out.append(("mverb.asm (wr_mv), in L2 (RIFT v0.21)", MVERB_L2_LOAD, code + bytes(256)))
    if MVERB_L2_LOAD + len(code) + 256 > ROUTE_L2_LOAD:
        raise DspError(f"mverb.asm ({len(code)} bytes) runs into route.asm at {ROUTE_L2_LOAD:#x}")
    code = obj["route"]                          # RIFT v0.44: track routing's zero routine
    from ..route import program as _RP
    if ROUTE_L2_LOAD + len(code) + 128 > ROUTE_DATA_L2 or _RP.layout().data_end > PERC_L2_LOAD:
        raise DspError(f"route.asm ({len(code)} bytes) or its words run into what follows")
    out.append(("route.asm (wr_rz), in L2 (RIFT v0.44)", ROUTE_L2_LOAD, code + bytes(128)))
    out.append(("route.asm's words, in L2 (zeros; RIFT v0.44)", ROUTE_DATA_L2, bytes(_RP.layout().data_end - ROUTE_DATA_L2)))
    out.append(("SMEAR's stage words, in L2 (zeros: the power-on flag; RIFT v0.16)", SMEAR_SCR_L2, bytes(64)))
    return out


def _check_l2(stock: bytes, span_list) -> None:
    blocks = [b for b in bootstream.walk(stock).blocks if b.count]
    for what, at, payload in span_list:
        lo, hi = at, at + len(payload)
        if lo < L2_IMAGE_END + 0x10000 or hi > L2_NOCACHE - 0x10000:
            raise DspError(f"{what} at {lo:#x}..{hi:#x} is outside {L2_IMAGE_END + 0x10000:#x}.."
                           f"{L2_NOCACHE - 0x10000:#x} (64 KB clear of the stock image and the "
                           "non-cacheable window)")
        for b in blocks:
            if b.target < hi and lo < b.target + b.count:
                raise DspError(f"{what} overlaps the stock block at {b.target:#x}")
    for b in blocks:
        if 0x20000000 <= b.target < 0x20100000 and b.target + b.count > L2_IMAGE_END:
            raise DspError(f"the stock block at {b.target:#x} ends past L2_IMAGE_END")


def _gran_tables() -> bytes:
    from ..grain import live as gran_live
    return gran_live.tables_bytes()[0]


def _check_ddr(stock: bytes, span_list) -> None:
    blocks = [b for b in bootstream.walk(stock).blocks if b.count]
    for what, at, payload in span_list:
        lo, hi = at, at + len(payload)
        if lo < DDR_FLOOR or hi > 0x88000000:
            raise DspError(f"{what} at {lo:#x} is outside {DDR_FLOOR:#x}..0x88000000")
        for b in blocks:
            if b.target < hi and lo < b.target + b.count:
                raise DspError(f"{what} overlaps the stock block at {b.target:#x}")
    ordered = sorted((at, at + len(p), w) for w, at, p in span_list)
    for (a0, a1, w0), (b0, b1, w1) in zip(ordered, ordered[1:]):
        if b0 < a1:
            raise DspError(f"{w0} and {w1} overlap")


def placements() -> list[dict]:
    out = [{"what": what, "load_address": f"{at:#010x}", "dm_byte": f"{at - LOAD_ALIAS:#08x}",
            "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
           for what, at, payload in spans() + ddr_spans() + l2_spans()]
    obj = objects()
    out += [{"what": f"patch: entry JUMP {COUNT_SW:#x} (the block counter, then PERC) + NOP at sw 0x1c9448",
             "load_address": f"{sw_to_load(ENTRY_SW):#010x}",
             "bytes": len(obj["entry_jump"]) + len(NOP16),
             "stock": ENTRY_STOCK.hex(), "new": (obj["entry_jump"] + NOP16).hex()},
            {"what": f"patch: the machine lookup's base at sw {LOOKUP_SITE_SW:#x}, I5 = 0x25d748 -> "
                     f"{LOOKUP16_DM:#x} (16 types)",
             "load_address": f"{sw_to_load(LOOKUP_SITE_SW):#010x}", "bytes": 6,
             "stock": sharc_object.load_bytes(LOOKUP_SITE_STOCK).hex(), "new": obj["lookup_ptr"].hex()},
            {"what": f"patch: the idle loop's back edge at sw {IDLE_SITE_SW:#x} -> JUMP {IDLE_SW:#x}",
             "load_address": f"{l2_sw_to_load(IDLE_SITE_SW):#010x}", "bytes": len(obj["idle_jump"]),
             "stock": IDLE_SITE_STOCK.hex(), "new": obj["idle_jump"].hex()},
            {"what": f"patch: the driver's call of 0x1c9d3f at sw {PVMIX_SITE_SW:#x} -> JUMP {PVMIX_SW:#x} "
                     "(the recorder's preview, then the same call)",
             "load_address": f"{sw_to_load(PVMIX_SITE_SW):#010x}", "bytes": len(PVMIX_SITE_STOCK),
             "stock": PVMIX_SITE_STOCK.hex(), "new": (obj["pvmix_jump"] + PVMIX_SITE_STOCK[6:]).hex()},
            {"what": f"patch: the stock reverb core's call at sw {MVERB_SITE_SW:#x} -> JUMP {MVERB_SW:#x} "
                     "(RIFT v0.21: the master reverb, then on past the call)",
             "load_address": f"{l2_sw_to_load(MVERB_SITE_SW):#010x}", "bytes": len(MVERB_SITE_STOCK),
             "stock": MVERB_SITE_STOCK.hex(), "new": (obj["mverb_jump"] + MVERB_SITE_STOCK[6:]).hex()},
            {"what": f"patch: stock's per-track routing's first instruction at sw {ROUTE_SITE_SW:#x} -> JUMP {ROUTE_SW:#x} "
                     "(RIFT v0.44: routed tracks' lanes zeroed, then that instruction)",
             "load_address": f"{sw_to_load(ROUTE_SITE_SW):#010x}", "bytes": 6,
             "stock": obj["route_site_stock"].hex(), "new": obj["route_jump"].hex()}]
    if METRO:
        out.append({"what": f"patch: the metronome player's call at sw {METRO_SITE_SW:#x}, CJUMP 0x1ca84e -> {METRO_SW:#x} "
                            "(metro.asm: the click into its own buffer, for after the recorder's tap)",
                    "load_address": f"{sw_to_load(METRO_SITE_SW):#010x}", "bytes": 6,
                    "stock": METRO_SITE_STOCK.hex(), "new": METRO_SITE_NEW.hex()})
    for what, at, stock_b, ours in felt_patches():
        out.append({"what": f"patch: {what} (FELT, the eighth filter)", "load_address": f"{at:#010x}", "bytes": len(stock_b),
                    "stock": stock_b.hex(), "new": ours.hex()})
    for site, stock_j, ours in fxrest_jumps():
        out.append({"what": f"patch: the engine's call of a send effect at sw {site:#x} -> fxrest.asm (silent, it rests)",
                    "load_address": f"{sw_to_load(site):#010x}", "bytes": len(stock_j), "stock": stock_j.hex(), "new": ours.hex()})
    for site, stock_j, ours in chrest_jumps():
        out.append({"what": f"patch: stock's track chain at sw {site:#x} -> chrest.asm (a stage that does nothing is left out)",
                    "load_address": f"{code_load(site):#010x}", "bytes": len(stock_j), "stock": stock_j.hex(), "new": ours.hex()})
    return out


def _check_free(stock: bytes, span_list) -> None:
    blocks = [b for b in bootstream.walk(stock).blocks if b.count]
    for what, at, payload in span_list:
        lo, hi = at, at + len(payload)
        if not (dm_to_load(REGION[0]) <= lo and hi <= dm_to_load(REGION[1])):
            raise DspError(f"{what} at {lo:#x} leaves the block-1 region {REGION}")
        for b in blocks:
            if b.target < hi and lo < b.target + b.count:
                raise DspError(f"{what} at {lo:#x}+{len(payload):#x} overlaps the stock "
                               f"block at {b.target:#x}+{b.count:#x}")
    if not (STOCK_BLOCK1_END <= REGION[0] and REGION[1] <= DM_CACHE_32K):
        raise DspError(f"the region {REGION} is not between block 1's last stock byte and a 32 KB DM cache")
    ordered = sorted((at, at + len(p), w) for w, at, p in span_list)
    for (a0, a1, w0), (b0, b1, w1) in zip(ordered, ordered[1:]):
        if b0 < a1:
            raise DspError(f"{w0} and {w1} overlap")


IDLE_STATE_BYTES = 0x40                      # idle: saves, LAST, total, passes, BEFORE, AFTER; count: blocks, saves, MARK; MARK0


def idle_spans() -> list[tuple[str, int, bytes]]:
    """The idle stub's own blocks: its zeroed state, and its code padded to table 0."""
    code = objects()["idle_load"]
    end = COUNT_DM                           # block_count.asm follows (W5: tables are in DDR)
    if end - IDLE_DM - len(code) < 64:
        raise DspError("idle_load.asm leaves fewer than 64 bytes of NOP padding")
    return [("idle_load state (zeros)", dm_to_load(IDLE_STATE_DM), bytes(IDLE_STATE_BYTES)),
            ("idle_load.asm (wr_idle)", dm_to_load(IDLE_DM), code + bytes(end - IDLE_DM - len(code)))]


def _check_stock(stock: bytes) -> None:
    digest = hashlib.sha256(stock).hexdigest()
    if digest != STOCK_SHA256:
        raise DspError(f"section 7 sha256 {digest[:12]}... is not stock DN2 1.11's "
                       f"({STOCK_SHA256[:12]}...)")


def _check_idle_site(stock: bytes, obj: dict) -> None:
    if len(obj["idle_jump"]) != len(IDLE_SITE_STOCK):
        raise DspError(f"the idle JUMP is {len(obj['idle_jump'])} bytes, not {len(IDLE_SITE_STOCK)}")
    if bootstream.read_span(stock, l2_sw_to_load(IDLE_SITE_SW), len(IDLE_SITE_STOCK)) != IDLE_SITE_STOCK:
        raise DspError("sw 0xb88abb is not the stock idle loop's `jump (pc,-0x10)`")


# A run of zeros this long or longer inside a payload goes into the stream as a fill
# block (16 bytes, no payload) instead of as bytes. The stock stream does exactly this
# into the same L1 block (e.g. 36 bytes at 0x2dd328): the memory after boot is the
# same, byte for byte, and the stream is shorter -- the DSP upload budget is the
# stream's length (2026-10-14).
FILL_MIN = 64


def _blocks(at: int, payload: bytes) -> bytes:
    """`payload` at load address `at`, as payload blocks with every 4-aligned run of
    at least FILL_MIN zero bytes as a fill block."""
    out, i, n, start = [], 0, len(payload), 0
    while i < n:
        if i % 4 == 0 and payload[i] == 0:
            j = i
            while j < n and payload[j] == 0:
                j += 1
            k = i + ((j - i) // 4) * 4           # whole words only
            if k - i >= FILL_MIN:
                if start < i:
                    out.append(bootstream.block(at + start, payload[start:i]))
                out.append(bootstream.block(at + i, flags=bootstream.FLAG_FILL, count=k - i))
                start = i = k
                continue
            i = max(j, i + 1)
        else:
            i += 1
    if start < n:
        out.append(bootstream.block(at + start, payload[start:]))
    return b"".join(out)


def _finish(out: bytearray) -> bytes:
    result = bytes(out)
    walked = bootstream.walk(result)
    if not walked.complete or walked.stopped_at != len(result):
        raise DspError(f"the result does not walk as a boot stream ({walked.reason})")
    return result


def section7_idle_only(stock: bytes) -> bytes:
    """Stock DN2 1.11's section 7 plus the idle-time stub and nothing else: the stock
    engine, measured. Refuses anything but stock."""
    _check_stock(stock)
    obj = objects()
    _check_idle_site(stock, obj)
    added = idle_spans()
    _check_free(stock, added)
    out = bytearray(bootstream.insert_before_final(
        stock, b"".join(bootstream.block(at, payload) for _, at, payload in added)))
    bootstream.write_span(out, l2_sw_to_load(IDLE_SITE_SW), obj["idle_jump"])
    return _finish(out)


def _state_block() -> bytes:
    """the state block (zeros; v0.58's POSTC words, for the post stage's test ahead, went with POST_AHEAD in v0.59)"""
    return bytes(STATE_BYTES)

# v0.59 (the Stability Auditor's seventeenth report, section 1): stock's reverb core (sw 0xb82d1a) and the three helpers
# only it calls are dead in RIFT: their one reference from outside themselves is the call v0.21 made `JUMP MVERB_SW`
# (MVERB_SITE_SW). Their bytes leave the image (3,888 bytes of the 1 MiB stream: budget stage 2's room). Each function's
# first instruction and each zone's last become `JUMP (PC, 0)` (a trap: a wrong entry stops the DSP silently, never runs
# on into garbage) and the rest is zero (fill blocks, free). The gate's SHARC parts assert no instruction inside them ever runs
# (scripts/sharc_memmap.py, DEAD_CODE). Load addresses; the stock bytes are pinned by their sha256.
DEAD_REVERB = True                               # (not a switch to turn off: without the drop this tree's image is
                                                 # 1,048,854 bytes, 279 over the 1 MiB limit; REVIEW-v0.59 D-C1)
DEAD_REVERB_FUNCS = ((0x200053E0, 0x2000542E), (0x2000542E, 0x200054B6), (0x20005872, 0x20005A34), (0x20005A34, 0x20006776))
DEAD_REVERB_SHA256 = "5f7d488648d0a13ae0ff64d65dac607f9ec93d9786798e49dd46b4812fd39496"
DEAD_TRAP = bytes.fromhex("3e0700000000")        # JUMP (PC, 0)


def dead_code_sw() -> list[tuple[int, int]]:
    """the dead functions as short-word ranges [lo, hi) (what the SHARC runner's pc reads)"""
    return [((lo - 0x20000000) // 2 + 0xB80000, (hi - 0x20000000) // 2 + 0xB80000) for lo, hi in DEAD_REVERB_FUNCS]


def _drop_dead(stream: bytes, stock: bytes) -> bytes:
    h = hashlib.sha256()
    for lo, hi in DEAD_REVERB_FUNCS:
        h.update(bootstream.read_span(stock, lo, hi - lo))
    if h.hexdigest() != DEAD_REVERB_SHA256:
        raise DspError("the stock reverb core's bytes are not the ones audited as dead")
    zones = []
    for lo, hi in DEAD_REVERB_FUNCS:                  # contiguous functions are one zone
        if zones and zones[-1][1] == lo:
            zones[-1][1] = hi
        else:
            zones.append([lo, hi])
    out, off, touched = bytearray(), 0, 0
    while off < len(stream):
        code, target, count, _arg = struct.unpack_from("<4I", stream, off)
        flags = (code >> 8) & 0xFF
        has = not (flags & bootstream.FLAG_FILL) and not (flags & bootstream.FLAG_FINAL and count == 0)
        n = 16 + (count if has else 0)
        hit = has and flags == 0 and any(lo < target + count and target < hi for lo, hi in zones)
        if hit:
            pay = bytearray(stream[off + 16:off + n])
            for lo, hi in zones:
                a, b = max(lo, target), min(hi, target + count)
                if a < b:
                    pay[a - target:b - target] = bytes(b - a)
            for lo, _hi in DEAD_REVERB_FUNCS:
                if target <= lo and lo + 6 <= target + count:
                    pay[lo - target:lo - target + 6] = DEAD_TRAP
                    touched += 1
            for _lo, hi in zones:                     # (REVIEW-v0.59 D-C1: and a trap at each zone's end, so an entry
                if target <= hi - 6 and hi <= target + count:   # anywhere inside runs through the zeros into it, never
                    pay[hi - 6 - target:hi - target] = DEAD_TRAP   # out into live stock code)
            out += _blocks(target, bytes(pay))
        else:
            out += stream[off:off + n]
        off += n
        if flags & bootstream.FLAG_FINAL:
            break
    if touched != len(DEAD_REVERB_FUNCS):
        raise DspError(f"the dead reverb core: {touched} of {len(DEAD_REVERB_FUNCS)} entries found in one payload block")
    return bytes(out) + stream[off:]


def code_at(image: bytes, sw: int) -> bytes:
    """the six bytes the boot stream IMAGE loads at short-word address SW (b"" if it loads none there)"""
    try:
        return bootstream.read_span(image, code_load(sw), 6)
    except Exception:                           # noqa: BLE001  (nothing loaded there)
        return b""


def _check_calls_land(image: bytes) -> None:
    """2027-01-01 (DN2 mk2's rel/mono): each jump we patch into stock's code reaches code the image loads. A build of theirs with a
    feature off left out an object and kept its call: the DSP stopped in its first block, and no quick check saw it. The target is the
    jump's low 24 bits"""
    obj = objects()
    sites = [(n, obj[n]) for n in sorted(obj) if n.endswith("_jump")]
    sites += [(f"sw {at:#x}", ours) for at, _s, ours in (*fxrest_jumps(), *chrest_jumps())]
    for what, b in sites:
        sw = b[2] << 16 | b[5] << 8 | b[4]
        if not any(code_at(image, sw)):
            raise DspError(f"{what} jumps to sw {sw:#x}, where the image loads no code")


def section7(stock: bytes) -> bytes:
    """DN2 1.11's section 7 -> the mod's. Refuses anything else."""
    digest = hashlib.sha256(stock).hexdigest()
    if digest != STOCK_SHA256:
        raise DspError(f"section 7 sha256 {digest[:12]}... is not stock DN2 1.11's "
                       f"({STOCK_SHA256[:12]}...)")
    obj = objects()
    entry = obj["entry_jump"] + NOP16
    if len(entry) != len(ENTRY_STOCK):
        raise DspError(f"the entry patch is {len(entry)} bytes, not {len(ENTRY_STOCK)}")
    if bootstream.read_span(stock, sw_to_load(ENTRY_SW), len(ENTRY_STOCK)) != ENTRY_STOCK:
        raise DspError("sw 0x1c9448 is not the stock `i5=dm(-0x18,i6); r10=dm(-0x22,i6)`")
    if len(obj["idle_jump"]) != len(IDLE_SITE_STOCK):
        raise DspError(f"the idle JUMP is {len(obj['idle_jump'])} bytes, not {len(IDLE_SITE_STOCK)}")
    if bootstream.read_span(stock, l2_sw_to_load(IDLE_SITE_SW), len(IDLE_SITE_STOCK)) != IDLE_SITE_STOCK:
        raise DspError("sw 0xb88abb is not the stock idle loop's `jump (pc,-0x10)`")
    if bootstream.read_span(stock, sw_to_load(CALL_SITE_SW), len(CALL_SITE_STOCK)) != CALL_SITE_STOCK:
        raise DspError("sw 0x1c9fb9 is not the stock `r4 = 0x268438`")
    if bootstream.read_span(stock, sw_to_load(PVMIX_SITE_SW), len(PVMIX_SITE_STOCK)) != PVMIX_SITE_STOCK:
        raise DspError("sw 0x1c9fd2 is not the stock `CJUMP 0x1c9d3f (DB)` and its two pushes")
    if len(obj["pvmix_jump"]) != 6:
        raise DspError("the preview's JUMP is not one 48-bit instruction")
    if bootstream.read_span(stock, l2_sw_to_load(MVERB_SITE_SW), len(MVERB_SITE_STOCK)) != MVERB_SITE_STOCK:
        raise DspError("sw 0xb8370c is not the stock reverb core's `CALL 0xb82d1a (DB)` and its two pushes")
    if len(obj["mverb_jump"]) != 6:
        raise DspError("the master reverb's JUMP is not one 48-bit instruction")
    if bootstream.read_span(stock, sw_to_load(ROUTE_SITE_SW), 6) != obj["route_site_stock"]:
        raise DspError(f"sw {ROUTE_SITE_SW:#x} is not the stock `MODIFY(I7, -16) (NW);` (the per-track routing's first)")
    if len(obj["route_jump"]) != 6:
        raise DspError("the routing's JUMP is not one 48-bit instruction")
    if len(obj["emark_jump"]) != len(CALL_SITE_STOCK):
        raise DspError(f"the entry-mark JUMP is {len(obj['emark_jump'])} bytes, not {len(CALL_SITE_STOCK)}")
    if bootstream.read_span(stock, sw_to_load(SLIP_SITE_SW), len(SLIP_SITE_STOCK)) != SLIP_SITE_STOCK:
        raise DspError("sw 0x1c9ff1 is not the stock audio task's `IF NOT SZ JUMP (PC, 0xa)`")
    if len(obj["slip_jump"]) != len(SLIP_SITE_STOCK):
        raise DspError(f"the page-slip JUMP is {len(obj['slip_jump'])} bytes, not {len(SLIP_SITE_STOCK)}")
    lookup = struct.unpack("<8I", bootstream.read_span(stock, dm_to_load(LOOKUP_DM), 32))
    if lookup != LOOKUP_STOCK:
        raise DspError(f"the machine lookup is {lookup}, not stock {LOOKUP_STOCK}")
    if bootstream.read_span(stock, sw_to_load(LOOKUP_SITE_SW), 6) != sharc_object.load_bytes(LOOKUP_SITE_STOCK):
        raise DspError("sw 0x1c2958 is not the stock `I5 = 0x25d748`")
    if len(obj["lookup_ptr"]) != 6:
        raise DspError("the lookup pointer patch is not one 48-bit instruction")
    added = spans()
    _check_free(stock, added)
    ddr = ddr_spans()
    _check_ddr(stock, ddr)
    l2 = l2_spans()
    _check_l2(stock, l2)

    out = bytearray(bootstream.insert_before_final(
        stock, b"".join(_blocks(at, payload) for _, at, payload in added + ddr + l2)))
    bootstream.write_span(out, sw_to_load(ENTRY_SW), entry)
    bootstream.write_span(out, sw_to_load(LOOKUP_SITE_SW), obj["lookup_ptr"])
    bootstream.write_span(out, l2_sw_to_load(IDLE_SITE_SW), obj["idle_jump"])
    bootstream.write_span(out, sw_to_load(CALL_SITE_SW), obj["emark_jump"])
    bootstream.write_span(out, sw_to_load(SLIP_SITE_SW), obj["slip_jump"])      # DN2 mk2's F28 (RIFT 0.62-t3)
    bootstream.write_span(out, sw_to_load(PVMIX_SITE_SW), obj["pvmix_jump"])
    bootstream.write_span(out, l2_sw_to_load(MVERB_SITE_SW), obj["mverb_jump"])
    bootstream.write_span(out, sw_to_load(ROUTE_SITE_SW), obj["route_jump"])   # RIFT v0.44
    if METRO:
        if bootstream.read_span(stock, sw_to_load(METRO_SITE_SW), 6) != METRO_SITE_STOCK:
            raise DspError(f"sw {METRO_SITE_SW:#x} is not the stock `CJUMP 0x1ca84e (DB)` (the metronome's player)")
        bootstream.write_span(out, sw_to_load(METRO_SITE_SW), METRO_SITE_NEW)
    if FELT:
        if struct.unpack("<8I", bootstream.read_span(stock, dm_to_load(FILTER_MAP_DM), 32)) != (1, 3, 2, 4, 5, 6, 0, 0):
            raise DspError(f"the map of the filter types at {FILTER_MAP_DM:#x} is not stock's")
        for at, want in ((FILTER_SETUP_DM, FILTER_SETUP), (FILTER_LOOP_DM, FILTER_LOOP)):
            if struct.unpack("<7I", bootstream.read_span(stock, at, 28)) != want:
                raise DspError(f"the filters' jump table at {at:#x} is not stock's")
        for what, at, stock_b, ours in felt_patches():
            if len(ours) != len(stock_b) or bootstream.read_span(stock, at, len(stock_b)) != stock_b:
                raise DspError(f"{what}: not stock's bytes at {at:#010x}")
            bootstream.write_span(out, at, ours)
    for site, stock_j, ours in fxrest_jumps():
        if bootstream.read_span(stock, sw_to_load(site), len(stock_j)) != stock_j:
            raise DspError(f"sw {site:#x} is not stock's call of a send effect")
        bootstream.write_span(out, sw_to_load(site), ours)
    for site, stock_j, ours in chrest_jumps():
        if len(ours) != len(stock_j) or bootstream.read_span(stock, code_load(site), len(stock_j)) != stock_j:
            raise DspError(f"sw {site:#x} is not stock's track chain")
        bootstream.write_span(out, code_load(site), ours)
    result = bytes(out)
    if DEAD_REVERB:
        result = _drop_dead(result, stock)
    walked = bootstream.walk(result)
    if not walked.complete or walked.stopped_at != len(result):
        raise DspError(f"the result does not walk as a boot stream ({walked.reason})")
    _check_calls_land(result)
    return result
