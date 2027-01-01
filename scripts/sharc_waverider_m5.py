"""The section 7 a flashable build ships, run in the SHARC runner (offline; Waverider M5 began it).

    python scripts/sharc_waverider_m5.py \\
        --image 00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip \\
        --digikit D:/01_Code/Z_Personal/digikit-wt-sharcemu \\
        [--blocks 8] [--frame FILE | --frame-be FILE | --frames PATTERN]

The image is `dnfw.waverider.dsp.section7(stock)` -- byte for byte what the mod
applies -- and nothing is poked or redirected: the type-5 loop is entered by the JUMP
in the image, and every voice parameter arrives through a 2,688-byte frame image run
through the firmware's own per-block routine `sw 0x1c2712` (frame unpack, slot
dispatch, per-track chain), as Milestone 4 does. Steps, each PASS/FAIL
(`docs/waverider-m5-dsp.md`):

1. **decode** -- the section 7 is the builder's; every instruction of our code (PERC in
   L2 included) reads the same to digikit's decoder and to selache's `selmap` as its
   source line says, on the assembler's boundaries; the entry decodes as a 48-bit jump.
2. **map** -- frame words land where the machines read them, the trig note in the note
   cell; a type-5 frame reaches record +0x1b4 as 5 (control: without the lookup patch it
   is squashed to 0); every span we add (L1 and L2) reads back as the image put it.
3. **PERC** (docs/perc.md) -- at PERC's entry every block, `dnfw.perc.program` is run on
   the DSP's own memory; every type-5 track's buffer and voice state when PERC hands on
   must be bit-exact to it. All 24 machines (eight tracks at a time), pitch, retrigger,
   TYPE turned mid-note, every parameter at its top and bottom, silence without a note.
4. **stock** -- types 0-4 are bit-identical: the same frames with no type-5 track on
   the modded and the stock image give identical buffers on all 16 tracks, and in a
   type-5 run tracks 1-15 match a stock run; the stock filter types likewise.
5. **frame** (with --frame/--frame-be/--frames) -- a caller's frame(s), used verbatim
   every block; every type-5 track bit-exact to the model.
6-7. **PING, SHFT, GRAN** -- removed (SHFT, GRAN v0.27; PING v0.45); their step functions are kept only where shared.
8. **The Monomachine machines** (v0.26) -- bit-exact to PERC's program, as PERC's voice.

Every step writes WAVs under out/waverider/m5_*.wav (48 kHz, 16-bit mono, >= 2 s).
Runner blocks are short, so a WAV made of them is LOOPED and says so.
`m5_report.json` has the numbers. Exit 0 when
every step passes.
"""

from __future__ import annotations

import argparse
import dataclasses
import gc
import glob
import hashlib
import json
import math
import os
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import sharc_dn2_fixups as fx                                  # noqa: E402
import sharc_waverider_m3 as m3                                # noqa: E402
import sharc_waverider_m4 as m4
from dnfw import voices as VOICES                                # noqa: E402
import sharc_waverider_render as m1                            # noqa: E402
import sharc_waverider_voice as m2                             # noqa: E402
from dnfw.image import bootstream, sharc_object                # noqa: E402
from dnfw.waverider import dsp, testtable                       # noqa: E402
from dnfw.perc import live as PL                                # noqa: E402
from dnfw.perc import machines as PM                            # noqa: E402
from dnfw.perc import program as PP                             # noqa: E402
from dnfw.sampler import live as SL                             # noqa: E402
from dnfw.sampler import machines as SM                         # noqa: E402
from dnfw.sampler import program as SP                          # noqa: E402
from dnfw.md import core as MDK                                 # noqa: E402
from dnfw.waverider import frame as FR                         # noqa: E402
from dnfw.waverider import voice as V                          # noqa: E402
from dnfw.fascia import program as FSP                          # noqa: E402  (v0.45: FASCIA's DSP program)
from dnfw.organ import program as OGP                           # noqa: E402  (RIFT: ORGAN's, in FASCIA's walk)
from dnfw.silt import machines as SLM                          # noqa: E402
from dnfw.silt import program as SLP                            # noqa: E402  (RIFT: SILT's, in FASCIA's walk)
from dnfw.ligature import program as LGP                        # noqa: E402  (RIFT: LIGATURE's, in FASCIA's walk)
from dnfw.junction import program as DDP                           # noqa: E402  (RIFT v0.43: JUNCTION's, type 22, in FASCIA's walk)
from dnfw.contour import program as CTP                            # noqa: E402  (RIFT v0.20: CONTOUR's, in FASCIA's walk)
from dnfw.spall import program as SPLP                            # noqa: E402  (RIFT v0.25: SPALL's, in FASCIA's walk)
from dnfw.strata import program as STRP                          # noqa: E402  (RIFT v0.41: STRATA's, in FASCIA's walk)
from dnfw.contact import program as CNP                           # noqa: E402  (RIFT: CONTACT's, the FX machine, in FASCIA's walk)
from dnfw.chorus import program as CHP                            # noqa: E402  (RIFT v0.33: CHORUS's, an FX machine, in FASCIA's walk)
from dnfw.plateau import program as PLP                            # noqa: E402  (RIFT v0.17: PLATEAU's, in FASCIA's walk)
from dnfw.glass import program as GLP                              # noqa: E402  (RIFT v0.18: GLASS, at the walk's end)
from dnfw.perc.program import RIFT as PP_RIFT                    # noqa: E402
from dnfw.fascia import machines as FSM                         # noqa: E402

OUT = ROOT / "out" / "waverider"
SHARC = ROOT / "csrc" / "waverider" / "sharc"
RATE, BLOCK = 48000, 32
LOOP_RESUME = 0x1C944C          # where the chain after PERC (RESONATOR, CZ, PING) rejoins the per-track chain
AMP_RETURN = 0x1C99D3
SETUP_GUARD, SETUP_TABLE_READ, SETUP_NONE = 0x1C905D, 0x1C90A9, 0x1C90D4
CLAMP_MIN = 0x1C294C
NOTE_CELL = V.ENGINE + 0x1387C
WAV1, TBL1 = 26, 27             # WaveTone's Osc1 Waveform, Osc1 Wave Table
DRIF = 38                       # W5: WaveTone's Osc Drift, TBL on Waverider's page
TRIG_WORD = 0x25C4AC            # W5: the frame copy's word holding TRIG_NOTE (offset 34), high half
TUN1 = 25                       # WaveTone's Osc1 Tune (Milestone 6)
TUN1_ZERO = 0x4000              # the frame word for 0 semitones: the sound's own (probe, 2026-09-30)
FRAME_COPY = 0x25C48C           # where sw 0x1c2712 copies the frame image
PERC_L = PL.layout()            # where the build puts PERC (dnfw.waverider.dsp)
SMP_L = SL.layout()             # and the sample machines (v0.13)
SMP_RENDERED = tuple(SM.TYPE_OF[n] for n in SM.ENGINED)
FSC_L = FSP.layout()            # v0.45: and FASCIA
OG_L = OGP.layout()             # RIFT: ORGAN (type 19), in FASCIA's walk
SL_L = SLP.layout()             # RIFT: SILT (type 20), in FASCIA's walk
LG_L = LGP.layout()             # RIFT: LIGATURE (type 21), in FASCIA's walk
DD_L = DDP.Layout(FSP.layout(), dsp.JUNCTION_TABLES_DDR)   # RIFT v0.43: JUNCTION (type 22), in FASCIA's walk
PL_L = PLP.layout()             # RIFT v0.17: PLATEAU (type 24), in FASCIA's walk
CT_L = CTP.layout()             # RIFT v0.20: CONTOUR (type 25), in FASCIA's walk
SP_L = SPLP.layout()            # RIFT v0.25: SPALL (type 26), in FASCIA's walk
STR_L = STRP.layout()           # RIFT v0.41: STRATA (type 29), in FASCIA's walk
CN_L = CNP.layout()             # RIFT: CONTACT (type 27), the FX machine, in FASCIA's walk
CH_L = CHP.layout()             # RIFT v0.33: CHORUS (type 28), an FX machine, in FASCIA's walk
GL_L = GLP.layout()             # RIFT v0.18: GLASS (filter 6), at FASCIA's walk's end


def fsc_base(t: int) -> int:
    """a FASCIA voice's state (dnfw.fascia.program.vbase)"""
    return (FSC_L.state if t < 8 else FSC_L.state2) + FSP.STRIDE * (t & 7)


# -- the machine ------------------------------------------------------------------------------

class Image:
    def __init__(self, dk, stream: bytes):
        self.stream = stream
        self.memory = dk.ldr.LoadedMemory.from_stream(stream)
        self.sha = hashlib.sha256(stream).hexdigest()


def snapshot_path(dk, stock: bytes, work: pathlib.Path) -> pathlib.Path:
    reader, _, _ = m1.reader_code(False, work)
    m2mach = m2.Machine(dk, stock, reader, testtable.table())
    snap = OUT / f"m2_init_{m2mach.sha[:12]}.snap"
    if not snap.exists():
        raise SystemExit(f"{snap.name} missing: run scripts/sharc_waverider_voice.py once "
                         "(it builds and caches the engine-init snapshot, ~18 min)")
    return snap, m2mach


# the voice chain's stages 1..3 (the DC blockers): voice 0's state, the stride (DN2 mk2, dnfw.sampler.stereo.STAGES)
CHAIN_BLOCKERS = ((1, 0x24FA20, 0x60), (2, 0x24F320, 0x70), (3, 0x250160, 0x14))


def chain_init_repair(state) -> dict:
    """DN2 mk2, 2026-12-23 (RIFT 0.62-t15; our auditor's F123): the snapshot's engine init left three of the voice chain's
    per-voice states whole for voice 1 only (stock's loops over the sixteen voices step their pointers with instructions the
    runner stepped four times too far), so past sw 0x1c94fd every voice but 1, 5, 9 and 13 was silent in every run, and a
    check on such a voice compared silence. An init of sixteen equal voices leaves them equal: made so. DNFW_CHAIN_INIT=0: as
    before. -> {stage: voices changed}"""
    out = {}
    if os.environ.get("DNFW_CHAIN_INIT") == "0":
        return out
    for k, base, stride in CHAIN_BLOCKERS:
        first = [m2.word(state, base + 4 * i) or 0 for i in range(stride // 4)]
        n = 0
        for v in range(1, 16):
            if [m2.word(state, base + v * stride + 4 * i) or 0 for i in range(stride // 4)] != first:
                n += 1
                for i, w in enumerate(first):
                    m2.poke(state, base + v * stride + 4 * i, w)
        out[k] = n
    return out


def init_on(snap, m2mach, image: Image, warm: bool = False):
    """The Milestone 2 post-init snapshot, re-pointed at IMAGE (engine init never
    touches the spans we add or the two words we patch; step 2 checks the spans)."""
    runner = fx.sr.load_snapshot(str(snap), m2mach.memory)
    runner.data = image.memory
    runner.state = dataclasses.replace(runner.state, concrete=image.memory)
    chain_init_repair(runner.state)
    # v0.17: the build ships an empty pool; the test sounds go in as the ColdFire's loader
    # would put samples there
    # (v0.19: BEAT with sixteen slices of its own, for SLICE)
    beat = len(SL.test_samples()[3])
    pool = SL.pool_bytes(SL.test_samples(), dsp.SMP_POOL_DDR, SL.test_rates(), SL.test_fmts(),
                         SL.TEST_NAMES, [(), (), (), [(beat * k // 16, beat * (k + 1) // 16, beat * k // 16)
                                                      for k in range(16)]])
    for k in range(0, len(pool), 4):
        m2.poke(runner.state, dsp.SMP_POOL_DDR + k, struct.unpack_from("<I", pool, k)[0])
    # 2026-12-21 (0.62-t7's gate: the coupled R.STRT PLAY scene failed; the auditor's F104.1): the test pool above wrote over
    # the directory page the image loads, the build's identity in it (dsp.DSP_ID_DDR), so a ColdFire beside this DSP asked
    # CMD_VERIFY, got another firmware's sums and put up POWER OFF AND ON. A unit's pool page is the image's until the
    # link's first directory load, after the question: the test pool keeps the identity's eight words, as the image has them
    if getattr(dsp, "DSP_ID", False):
        for k, w in enumerate(dsp.dsp_id_words()):
            m2.poke(runner.state, dsp.DSP_ID_DDR + 4 * k, w)
    # v0.26: the tables the ColdFire sends over the link at power-on (the host's pitch table
    # and zpack, at the pool's table area), then the word that says they are whole
    Lm = PL.layout().md
    if PP_RIFT:      # RIFT v0.16: ORGAN's and SMEAR's (dsp.link_tables), as link.c sends them
        shipped = dsp.link_tables()
        for k in range(0, len(shipped), 4):
            m2.poke(runner.state, dsp.LINK_TABLES_DDR + k, struct.unpack_from("<I", shipped, k)[0])
        m2.poke(runner.state, dsp.LINK_READY_DDR, SM.TABLE_MAGIC)
    else:
        shipped = MDK.tables_bytes()
        for k in range(0, len(shipped), 4):
            m2.poke(runner.state, Lm.T[MDK.SHIPPED] + k, struct.unpack_from("<I", shipped, k)[0])
        m2.poke(runner.state, Lm.ready, SM.TABLE_MAGIC)
    if warm:
        # v0.17: the Machinedrum's sine and tables as the DSP has them 0.7 s after power-on
        # (it fills them itself, 32 blocks; the "sine" run checks that fill word for word),
        # so the machines' runs hear them from their first note
        from dnfw.md import bench as MDB
        L = PL.layout().md
        for a, w in MDB.table_mem(L).items():
            if L.tables <= a < L.T[MDK.SHIPPED]:
                m2.poke(runner.state, a, w)
        m2.poke(runner.state, L.C["fill"], MDK.Z_N)
        # v0.26: and the Digibank stand-in DENS and DDRW read, built (8 s after the tables)
        from dnfw.mnm import dpro as MNP
        for a, w in MNP.bench_words(L.mnm).items():
            m2.poke(runner.state, a, w)
    return runner


def fixups(hooks=None) -> fx.Fixups:
    return m4.fixups(hooks)


# -- frames --------------------------------------------------------------------------------------

def own_slot(typ: int, ride: str) -> int:
    """the frame slot of machine TYP's control that rides FASCIA's RIDE (2026-12-21: CONTOUR's, SPALL's, STRATA's and
    JUNCTION's TUNE is on stock's record, not its ride's)"""
    from dnfw.contour import machines as a_     # noqa: PLC0415
    from dnfw.junction import machines as b_    # noqa: PLC0415
    from dnfw.spall import machines as c_       # noqa: PLC0415
    from dnfw.strata import machines as d_      # noqa: PLC0415
    for M in (a_, b_, c_, d_):
        if M.TYPE == typ:
            for c, r in M.RIDES.items():
                if r == ride:
                    return M.SLOTS[c][1]
    return FSM.SLOTS[ride][1]


def base_frame(sound, machines, *, t0=5, others=None, overrides=None, note=0x3C00,
               trigger=False, trigger_others=False) -> FR.Frame:
    """Track 0 on machine T0 with WaveTone's machine page (group 1) plus OVERRIDES;
    OTHERS = {track: machine type} for tracks 1-15 (default MIDI)."""
    # machines' defaults are the sound's scale, which is what the instrument's frame
    # carries (read through the USB probe, 2026-09-30)
    track0 = {**machines.get(1, {}), TUN1: TUN1_ZERO, **(overrides or {})}
    f = FR.init_frame(sound, t0, trigger=trigger, track0=track0)
    f.put(0xA58, 4400)                       # the master tuning, 440.0 Hz (REVIEW-v0.62-t14 B5): at 0 every FM TONE note was 0 Hz, silent
    f.header(FR.NOTE, 0, note)
    for t, m in (others or {}).items():
        f.header(FR.MACHINE, t, m)
        f.sound(t, machines.get(m, {}) if m in machines else {})
        if trigger and trigger_others:
            f.trigger(t)
    return f


def swap16(data: bytes) -> bytes:
    out = bytearray(data)
    out[0::2], out[1::2] = data[1::2], data[0::2]
    return bytes(out)


def load_frames(a) -> list[bytes] | None:
    if a.frame:
        return [pathlib.Path(a.frame).read_bytes()]
    if a.frame_be:
        return [swap16(pathlib.Path(a.frame_be).read_bytes())]
    if a.frames_be:
        return [swap16(pathlib.Path(p).read_bytes()) for p in a.frames_be.split(",")]
    if a.frames:
        return [pathlib.Path(p).read_bytes() for p in sorted(glob.glob(a.frames))]
    return None


# -- running blocks ------------------------------------------------------------------------------

def run_blocks(init, frames, blocks: int, extra_hooks=None, i7=None, models=False):
    """BLOCKS calls of sw 0x1c2712, FRAMES(b) -> frame bytes. Records, per block: every
    track buffer after the type-5 loop (at 0x1c944c) and at the end of the dispatch;
    track 0 at the amp's input and output; each type-5 track's inputs as the DSP holds
    them at PERC's entry, PERC's output and state against the model's (dnfw.perc.program
    run on the DSP's memory at that entry); loop entries."""
    state, line_at = init, _change_line_site()
    out = {"machine": [], "amp_in": [], "amp_out": [], "buffers": [], "buffer_bits": [], "t5_inputs": [],
           "perc": [], "smp": [], "fsc": [], "smr": [], "glass": [], "loop_entries": 0, "smp_entries": 0, "fsc_entries": 0,
           "setup": []}
    instr = wall = 0
    # 2026-12-29 (the 8x8 count): RUN_NOMODEL=1 leaves the host models of every voice out (a count reads the guard's words, not
    # the comparison, and the models are most of the time of a full block). Then nothing here is compared with its model:
    # only for lsoak's counts, never a gate step
    # (MODELS=True: with them all the same: lsoak's coda hears the notes through them)
    nomodel = os.environ.get("RUN_NOMODEL") == "1" and not models
    if nomodel and not ("--steps" in sys.argv and sys.argv[sys.argv.index("--steps") + 1:][:1] == ["lsoak"]):
        raise SystemExit("RUN_NOMODEL is for --steps lsoak alone: any other step would compare nothing and pass")
    for b in range(blocks):
        tap = {}

        def at_dispatch(r):
            tap["bufs"] = [m2.word(r.state, V.TRACK_BUFFERS + 4 * t) for t in range(16)]

        def at_loop(r):
            # PERC's entry: each type-5 track's inputs, and the model (dnfw.perc.program,
            # the same program as the assembled code) run on the DSP's memory as it is here
            out["loop_entries"] += 1
            ins, model = {}, {}
            # wr_perc first fills more of the Machinedrum's sine and tables (until whole):
            # the model does the same on the memory here before its voices run
            from dnfw.perc.dsl import Mem as _Mem, Prog as _Prog
            st0 = r.state
            filled = _Mem(lambda a, st0=st0: m2.word(st0, a) or 0)
            fp = _Prog("run", mem=filled)
            fp.spill = PERC_L.md.C["ash"]
            MDK.table_fill(fp, PERC_L.md)
            from dnfw.mnm import dpro as MNP           # v0.26: and the Digibank stand-in's build
            MNP.build(fp, PERC_L.md.mnm)
            filled.put(PERC_L.C["mcost"], 0)           # and the Monomachine voices' cost, carried slot to slot
            PP.mnm_ages(fp, PERC_L)                    # v0.29: and their ages (the newest first)
            for t in range(16):
                rec = V.track_record(t)
                if (m2.word(r.state, rec + V.TRACK_MACHINE) == 5
                        and frame_word(r.state, FR.header_offset(FR.MACHINE, t))
                        in (PP.MACHINE_TYPE, *PP.MNM_TYPES)):         # v0.26: and the Monomachine's
                    ins[t] = {"note": V.bits_f32(m2.word(r.state, NOTE_CELL + 4 * t) or 0),
                              "trig": bool(((m2.word(r.state, TRIG_WORD) or 0) >> 16) & (1 << t)),
                              "type": frame_word(r.state, FR.slot_offset(t, PM.TYPE_REC[1])),
                              "params": [frame_word(r.state, FR.slot_offset(t, slot))
                                         for _rid, slot, _lo, _top in PM.PARAMS]}
                    st = r.state
                    if filled.get(PERC_L.md.C["fill"]) < MDK.Z_N:
                        # v0.26: wr_perc runs no voice until the tables are whole (perc.program):
                        # the slot's buffer and state stay as they are
                        buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                        model[t] = {"out": [filled.get(buf + 4 * k) for k in range(BLOCK)],
                                    "state": [filled.get(PERC_L.state + 128 * t + 4 * k)
                                              for k in range(PM.STATE_WORDS)],
                                    "steps": 0}
                        continue
                    p, mem = PP.run_voice(PERC_L, filled.get, t)
                    filled.put(PERC_L.C["mcost"], mem.get(PERC_L.C["mcost"]))
                    buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                    model[t] = {"out": [mem.get(buf + 4 * k) for k in range(BLOCK)],
                                "state": [mem.get(PERC_L.state + 128 * t + 4 * k)
                                          for k in range(PM.STATE_WORDS)],
                                "steps": p.steps}
            tap["t5_inputs"] = ins
            tap["perc_model"] = model

        def at_after_perc(r):
            # the sample machines' entry, PERC's tail: what PERC left in each type-5
            # track's buffer and state; then the sample machines' model (dnfw.sampler.program
            # run on the DSP's memory here) for every track on a rendered sample machine
            if "perc_dsp" in tap:
                return
            tap["perc_dsp"] = {t: {"out": [m2.word(r.state, tap["bufs"][t] + 4 * k) or 0 for k in range(BLOCK)],
                                   "state": [m2.word(r.state, PERC_L.state + 128 * t + 4 * k) or 0
                                             for k in range(PM.STATE_WORDS)]}
                               for t in tap.get("perc_model", {})}
            out["smp_entries"] += 1
            model = {}
            for t in range(16):
                ty = frame_word(r.state, FR.header_offset(FR.MACHINE, t))
                if ty in SMP_RENDERED:
                    st = r.state
                    p, mem = SP.run_voice(SMP_L, lambda a, st=st: m2.word(st, a) or 0, t, ty)
                    buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                    model[t] = {"type": ty, "out": [mem.get(buf + 4 * k) for k in range(BLOCK)],
                                "state": [mem.get(SMP_L.state + SP.STATE_STRIDE * t + 4 * k)
                                          for k in range(SP.STATE_STRIDE // 4)],
                                "steps": p.steps}
            tap["smp_model"] = model

        def at_after_smp(r):
            # RESONATOR's entry, the sample machines' tail
            if "smp_dsp" in tap:
                return
            tap["smp_dsp"] = {t: {"out": [m2.word(r.state, tap["bufs"][t] + 4 * k) or 0 for k in range(BLOCK)],
                                  "state": [m2.word(r.state, SMP_L.state + SP.STATE_STRIDE * t + 4 * k) or 0
                                            for k in range(SP.STATE_STRIDE // 4)]}
                              for t in tap.get("smp_model", {})}

        def at_smear(r):
            # RIFT v0.16: smear.asm's entry, smp.asm's tail: the sample machines' outputs, then
            # SMEAR's model (dnfw.smear.stage run on the DSP's memory here): every track whose
            # mailbox is on, its buffer; the stage's words; each such track's state in DDR
            at_after_smp(r)
            if "smr_model" in tap:
                return
            from dnfw.perc.dsl import Mem as _Mem, Prog as _Prog
            from dnfw.smear import stage as _SG
            st = r.state
            S_ = dsp.smear_layout()
            on = [t for t in range(16) if m2.word(st, S_.mb(t, _SG.MB_ON)) == _SG.MB_MAGIC]
            mem = _Mem(lambda a, st=st: m2.word(st, a) or 0)
            pr = _Prog("run", mem=mem)
            _SG.stage(pr, S_)
            words = [S_.INIT, S_.CLOCK, S_.LOWN0, S_.LOWN1, S_.LAGE0, S_.LAGE1]
            tap["smr_words"] = words
            tap["smr_model"] = {"tracks": {t: [mem.get(tap["bufs"][t] + 4 * k) for k in range(BLOCK)] for t in on},
                                "words": [mem.get(w) for w in words],
                                "state": {t: [mem.get(S_.STATE + 512 * t + 4 * k) for k in range(S_.V.STATE_WORDS)]
                                          for t in on},
                                "steps": pr.steps}

        def at_fsc(r):
            # v0.45: FASCIA's entry (RIFT v0.16: smear.asm's tail): SMEAR's outputs, then FASCIA's model (dnfw.fascia.program run on the DSP's memory here) for
            # every type-18 slot, in the order the DSP walks them (PERC's ORDER: the newest first)
            at_after_smp(r)
            if "smr_model" in tap and "smr_dsp" not in tap:
                st = r.state
                S_ = dsp.smear_layout()
                m_ = tap["smr_model"]
                tap["smr_dsp"] = {"tracks": {t: [m2.word(st, tap["bufs"][t] + 4 * k) or 0 for k in range(BLOCK)]
                                             for t in m_["tracks"]},
                                  "words": [m2.word(st, w) or 0 for w in tap["smr_words"]],
                                  "state": {t: [m2.word(st, S_.STATE + 512 * t + 4 * k) or 0
                                                for k in range(S_.V.STATE_WORDS)] for t in m_["state"]}}
            if "fsc_model" in tap:
                return
            out["fsc_entries"] += 1
            from dnfw.perc.dsl import Mem as _Mem
            st = r.state
            mem = _Mem(lambda a, st=st: m2.word(st, a) or 0)
            order = [(m2.word(st, PP.ORDER + 4 * k) or 0) & 15 for k in range(16)]
            model = {}
            seen = set()
            for t in order:
                if t in seen:
                    continue
                seen.add(t)
                ty = frame_word(st, FR.header_offset(FR.MACHINE, t))
                # RIFT: the walk's type-change reset (fascia.program LASTTYPE), as the DSP does it
                lt = FSC_L.lasttype + 4 * t
                if mem.get(lt) != ty:
                    mem.put(lt, ty)
                    for k_ in (0, 1, 2, OGP.VOICE["magic"], SLP.VOICE["magic"], LGP.VOICE["magic"], DDP.VOICE["magic"], PLP.VOICE["magic"], CTP.VOICE["magic"], SPLP.VOICE["magic"], STRP.VOICE["magic"], CNP.VOICE["magic"]):
                        mem.put(fsc_base(t) + 4 * k_, 0)
                if ty == FSM.TYPE and not FSM.FASCIA_V1:     # 2026-12-21: FASCIA 2 (dnfw.fascia2.slot)
                    from dnfw.fascia2 import slot as V2S      # noqa: PLC0415
                    p_ = V2S.run_voice(V2S.layout(), t, mem)
                    nw = V2S.HOME + len(V2S.P.STATE) + 2 * V2S.P.NCOUP * V2S.P.MODE_WORDS
                elif ty == FSM.TYPE:
                    p_, mem = FSP.run_voice(FSC_L, None, t, mem)
                    nw = FSP.VOICE_WORDS
                elif ty == OGP.TYPE:                 # RIFT: ORGAN (dnfw.organ.program), in the same walk
                    p_, mem = OGP.run_voice(OG_L, None, t, mem)
                    nw = OGP.VOICE_WORDS
                elif ty == SLP.TYPE and not SLM.SILT_V1:     # 2026-12-22: SILT 2 (dnfw.silt2.slot)
                    from dnfw.silt2 import slot as S2S        # noqa: PLC0415
                    p_ = S2S.run_voice(S2S.layout(), t, mem)
                    nw = S2S.SLOT_WORDS
                elif ty == SLP.TYPE:                 # RIFT: SILT (dnfw.silt.program), in the same walk
                    p_, mem = SLP.run_voice(SL_L, None, t, mem)
                    nw = SLP.VOICE_WORDS
                elif ty == LGP.TYPE:                 # RIFT: LIGATURE (dnfw.ligature.program), in the same walk
                    p_, mem = LGP.run_voice(LG_L, None, t, mem)
                    nw = LGP.VOICE_WORDS
                elif ty == DDP.TYPE:                 # RIFT v0.43: JUNCTION (dnfw.junction.program), in the same walk
                    p_, mem = DDP.run_voice(DD_L, None, t, mem)
                    nw = DDP.VOICE_WORDS
                elif ty == CTP.TYPE:                 # RIFT v0.20: CONTOUR (dnfw.contour.program), in the same walk
                    p_, mem = CTP.run_voice(CT_L, None, t, mem)
                    nw = CTP.VOICE_WORDS
                elif ty == SPLP.TYPE:                # RIFT v0.25: SPALL (dnfw.spall.program), in the same walk
                    p_, mem = SPLP.run_voice(SP_L, None, t, mem)
                    nw = SPLP.VOICE_WORDS
                elif ty == STRP.TYPE:                # RIFT v0.41: STRATA (dnfw.strata.program), in the same walk
                    p_, mem = STRP.run_voice(STR_L, None, t, mem)
                    nw = STRP.VOICE_WORDS
                elif ty == CNP.TYPE:                 # RIFT: CONTACT (dnfw.contact.program), in the same walk;
                    # its sources as it reads them (TRK_BUF, IN_BUF), kept for live
                    tap["trk"] = [[m2.word(st, SM.TRK_BUF + SM.TRK_STRIDE * k + 4 * i) or 0 for i in range(64)]
                                  for k in range(16)]
                    tap["inb"] = [m2.word(st, SM.IN_BUF + 4 * i) or 0 for i in range(64)]
                    p_, mem = CNP.run_voice(CN_L, None, t, mem)
                    nw = CNP.VOICE_WORDS
                elif ty == CHP.TYPE:                 # RIFT v0.33: CHORUS (dnfw.chorus.program), in the same walk;
                    # its sources as it reads them, kept for live (as CONTACT's)
                    tap["trk"] = [[m2.word(st, SM.TRK_BUF + SM.TRK_STRIDE * k + 4 * i) or 0 for i in range(64)]
                                  for k in range(16)]
                    tap["inb"] = [m2.word(st, SM.IN_BUF + 4 * i) or 0 for i in range(64)]
                    p_, mem = CHP.run_voice(CH_L, None, t, mem)
                    nw = CHP.VOICE_WORDS
                elif ty == PLP.TYPE:                 # RIFT v0.17: PLATEAU (dnfw.plateau.program), in the same walk;
                    # its input, the tracks' blocks as it reads them (TRK_BUF), kept for live
                    tap["trk"] = [[m2.word(st, SM.TRK_BUF + SM.TRK_STRIDE * k + 4 * i) or 0 for i in range(64)]
                                  for k in range(16)]
                    p_, mem = PLP.run_voice(PL_L, None, t, mem)
                    nw = PLP.VOICE_WORDS
                else:
                    continue
                buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                model[t] = {"out": [mem.get(buf + 4 * k) for k in range(BLOCK)],
                            "state": [mem.get(fsc_base(t) + 4 * k) for k in range(nw)],
                            "steps": p_.steps, "nw": nw, "type": ty}
            # RIFT v0.18: GLASS on every slot whose filter is 6, after the walk (its own pass): each such
            # slot's buffer, record and frame as GLASS reads them, kept for live; the walk's models re-read
            from dnfw.glass import coldfire as _GLC       # noqa: PLC0415  (RIFT v0.28: RUBBER pulled: no pass)
            gl = [t for t in range(16) if frame_word(st, FR.header_offset(FR.FILTER, t)) == 6] if GLP.RUBBER else []   # RIFT v0.45: _GLC.ON offers ANALOG 2's filters
            if gl:
                tap["glass_in"] = {t: {"x": [mem.get((m2.word(st, PP.BUFFERS + 4 * t) or 0) + 4 * k) for k in range(BLOCK)],
                                       "rec": {o: mem.get(V.track_record(t) + o) for o in GLP.LV.FIELDS},
                                       "note": frame_word(st, FR.header_offset(FR.NOTE, t)),
                                       "trig": bool(((m2.word(st, TRIG_WORD) or 0) >> 16) & (1 << t))} for t in gl}
                _p, mem = GLP.run_walk(GL_L, None, mem)
                for t in model:
                    buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                    model[t]["out"] = [mem.get(buf + 4 * k) for k in range(BLOCK)]
                tap["glass_model"] = {t: [mem.get((m2.word(st, PP.BUFFERS + 4 * t) or 0) + 4 * k) for k in range(BLOCK)]
                                      for t in gl}
            # RIFT v0.45: ANALOG 2's filters (filter types 6..10, a2f.asm, CALLed at the walk's end) on every slot
            # whose filter is one: the pass's run-mode model on the same memory, after the walk's models
            from dnfw.a2filters import design as _A2D, program as _A2P    # noqa: PLC0415
            from dnfw.glass import coldfire as _GLCm                       # noqa: PLC0415
            # (RIFT v0.46: only while they are in the build: with glass.coldfire.ON False no slot's filter calls them,
            # and the model must not either; the v0.46 laptop gate's glass step caught the model running them)
            if _GLCm.ON and any(frame_word(st, FR.header_offset(FR.FILTER, t)) in _A2D.TYPES for t in range(16)):
                _A2P.run(mem)
                for t in model:
                    buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                    model[t]["out"] = [mem.get(buf + 4 * k) for k in range(BLOCK)]
            tap["fsc_model"] = model

        def at_after_fsc(r):
            # the shared tail's entry, FASCIA's tail: what FASCIA left in each of its slots
            if "fsc_dsp" in tap:
                return
            if "glass_in" in tap:                    # RIFT v0.18: what GLASS left in its slots
                tap["glass_dsp"] = {t: [m2.word(r.state, tap["bufs"][t] + 4 * k) or 0 for k in range(BLOCK)]
                                    for t in tap["glass_in"]}
            # (F11: a slot whose machine changed on this block: its new machine's own output, before the old one's line went on top; scene mswitch has the line)
            tap["fsc_dsp"] = {t: {"out": tap.get("before_line", {}).get(t) or [m2.word(r.state, tap["bufs"][t] + 4 * k) or 0 for k in range(BLOCK)],
                                  "state": [m2.word(r.state, fsc_base(t) + 4 * k) or 0
                                            for k in range(m_["nw"])]}
                              for t, m_ in tap.get("fsc_model", {}).items()}

        def before_line(r):
            t = m2.word(r.state, line_at[1])
            tap.setdefault("before_line", {})[t] = [m2.word(r.state, tap["bufs"][t] + 4 * k) or 0 for k in range(BLOCK)]

        def at_resume(r):
            tap["machine"] = [m2.floats(r.state, tap["bufs"][t], BLOCK) for t in range(16)]

        def amp(r):
            if m2.word_reg(r, "R12") == tap["bufs"][0] and "amp_in" not in tap:
                tap["amp_in"] = m2.floats(r.state, tap["bufs"][0], BLOCK)

        def amp_ret(r):
            if "amp_in" in tap and "amp_out" not in tap:
                tap["amp_out"] = m2.floats(r.state, tap["bufs"][0], BLOCK)

        def guard(r):
            out["setup"].append(("guard", b, m2.word_reg(r, "R2")))

        def table_read(r):
            out["setup"].append(("table", b, m2.word_reg(r, "M4")))

        def none_arm(r):
            out["setup"].append(("none-arm", b, None))

        hooks = {m3.DISPATCH: at_dispatch, dsp.PERC_SW: at_loop, dsp.SMP_SW: at_after_perc,
                 dsp.SMEAR_SW: at_smear, dsp.FSC_SW: at_fsc, dsp.PING_SW: at_after_fsc,
                 LOOP_RESUME: at_resume,
                 m3.AMP_STAGE: amp, AMP_RETURN: amp_ret, SETUP_GUARD: guard,
                 SETUP_TABLE_READ: table_read, SETUP_NONE: none_arm}
        if line_at:
            hooks[line_at[0]] = before_line
        if nomodel:
            for k in (dsp.PERC_SW, dsp.SMP_SW, dsp.SMEAR_SW, dsp.FSC_SW, dsp.PING_SW, *(line_at[:1] if line_at else ())):
                hooks.pop(k, None)
        for k, fn in (extra_hooks or {}).items():
            if k in hooks:                      # both: ours first, then the step's
                hooks[k] = (lambda f0, f1: lambda r: (f0(r), f1(r)))(hooks[k], fn)
            else:
                hooks[k] = fn
        f = fixups(hooks)
        # RIFT v0.55 (QA's reply of 2026-12-09: the stack walked down 288 bytes a block, so near block 350 the C stack
        # reached the audio's buffers and a return was overwritten): every block called on the first block's stack top,
        # as the coupled harness does (a unit's caller pops its frame each block)
        if b == 0:                                 # (I7: a chunked run passes its first chunk's, step_lsoak)
            i7_0 = i7 if i7 is not None else m2.word_reg(state, "I7")
        r = m4.unpack_call(state, frames(b), i7=i7_0)
        t0 = time.perf_counter()
        res = fx.run(r, 8_000_000, f)
        wall += time.perf_counter() - t0
        if not (res[0] == "halt" and res[1].pc_sw == m4.UNPACK_RETURN):
            halt = f"{res[1].reason} at {res[1].pc_sw:#x}" if res[0] == "halt" else f"{res[0]} at {res[1]:#x}"
            return {**out, "ok": False, "blocks": b, "halt": halt}
        out["machine"].append(tap.get("machine"))
        out["amp_in"] += tap.get("amp_in", [0.0] * BLOCK)
        out["amp_out"] += tap.get("amp_out", [0.0] * BLOCK)
        out["buffers"].append([m2.floats(r.state, tap["bufs"][t], BLOCK) for t in range(16)])
        out["buffer_bits"].append([[m2.word(r.state, tap["bufs"][t] + 4 * k) for k in range(BLOCK)]
                                   for t in range(16)])
        out["t5_inputs"].append(tap.get("t5_inputs", {}))
        model, got = tap.get("perc_model", {}), tap.get("perc_dsp", {})
        out["perc"].append({t: {"out_mismatches": sum(1 for x, y in zip(model[t]["out"], got.get(t, {}).get("out", [])) if x != y)
                                + (0 if t in got else BLOCK),
                                "state_mismatches": sum(1 for x, y in zip(model[t]["state"], got.get(t, {}).get("state", [])) if x != y)
                                + (0 if t in got else PM.STATE_WORDS),
                                "out": [V.bits_f32(x) for x in got.get(t, {}).get("out", [])],
                                "model_steps": model[t]["steps"]} for t in model})
        model, got = tap.get("smp_model", {}), tap.get("smp_dsp", {})
        out["smp"].append({t: {"type": model[t]["type"],
                               "out_mismatches": sum(1 for x, y in zip(model[t]["out"], got.get(t, {}).get("out", [])) if x != y)
                               + (0 if t in got else BLOCK),
                               "state_mismatches": sum(1 for x, y in zip(model[t]["state"], got.get(t, {}).get("state", [])) if x != y)
                               + (0 if t in got else SP.STATE_STRIDE // 4),
                               "out": [V.bits_f32(x) for x in got.get(t, {}).get("out", [])],
                               "model_steps": model[t]["steps"]} for t in model})
        sm, sg = tap.get("smr_model"), tap.get("smr_dsp")
        out["smr"].append(None if sm is None else {
            "tracks": {t: {"mismatches": sum(1 for x, y in zip(sm["tracks"][t], (sg or {}).get("tracks", {}).get(t, [])) if x != y)
                           + (0 if sg and t in sg["tracks"] else BLOCK),
                           "bits": list((sg or {}).get("tracks", {}).get(t, []))} for t in sm["tracks"]},
            "words_ok": bool(sg) and sm["words"] == sg["words"],
            "state_mismatches": sum(sum(1 for x, y in zip(sm["state"][t], (sg or {}).get("state", {}).get(t, [])) if x != y)
                                    for t in sm["state"]),
            "steps": sm["steps"]})
        model, got = tap.get("fsc_model", {}), tap.get("fsc_dsp", {})
        out["fsc"].append({t: {"out_mismatches": sum(1 for x, y in zip(model[t]["out"], got.get(t, {}).get("out", [])) if x != y)
                               + (0 if t in got else BLOCK),
                               "state_mismatches": sum(1 for x, y in zip(model[t]["state"], got.get(t, {}).get("state", [])) if x != y)
                               + (0 if t in got else model[t]["nw"]),
                               "state_diff": [(k, x, y) for k, (x, y) in enumerate(zip(model[t]["state"], got.get(t, {}).get("state", [])))
                                              if x != y][:6],
                               "type": model[t]["type"],
                               # 2026-12-19: SILT's gate word as the DSP left it (a note-off delivered: 0; qr12)
                               **({"gate": got[t]["state"][SLP.VOICE["gate"]] if SLM.SILT_V1 else 1 - got[t]["state"][4]}     # (4: silt2.slot.SLOT["off"])
                                  if model[t]["type"] == SLP.TYPE and t in got
                                  and len(got[t].get("state", [])) > SLP.VOICE["gate"] else {}),
                               "out": [V.bits_f32(x) for x in got.get(t, {}).get("out", [])],
                               "bits": list(got.get(t, {}).get("out", [])),
                               "on": (got.get(t, {}).get("state") or [0])[0],
                               # 0.62-t15: SILT's latched QUAL (3, silt.program.QUAL_LIGHT: struck LIGHT)
                               **({"silt_light": int(got[t]["state"][SLP.VOICE["L4"] + 7] == SLP.QUAL_LIGHT)}
                                  if SLM.SILT_V1 and model[t]["type"] == SLP.TYPE and t in got
                                  and len(got[t].get("state", [])) > SLP.VOICE["L4"] + 7 else {}),
                               **({"light": got[t]["state"][F2_LIGHT_AT]} if not FSM.FASCIA_V1 and model[t]["type"] == FSM.TYPE and t in got
                                  and len(got[t].get("state", [])) > F2_LIGHT_AT else {}),
                               "model_steps": model[t]["steps"],
                               **({"trk": tap["trk"]} if model[t]["type"] in (PLP.TYPE, CNP.TYPE, CHP.TYPE) and "trk" in tap else {}),
                               **({"inb": tap["inb"]} if model[t]["type"] in (CNP.TYPE, CHP.TYPE) and "inb" in tap else {})}
                           for t in model})
        out["glass"].append({t: {**g_, "model": tap.get("glass_model", {}).get(t), "dsp": tap.get("glass_dsp", {}).get(t)}
                             for t, g_ in tap.get("glass_in", {}).items()})
        instr += res[2]
        state = r
    return {**out, "ok": True, "blocks": blocks, "instructions": instr, "wall_s": round(wall, 1),
            "state": state}


def frame_word(state, offset: int) -> int:
    """The 16-bit word at OFFSET of the frame copy the unpack made."""
    a = FRAME_COPY + offset
    w = m2.word(state, a & ~3) or 0
    return (w >> 16) & 0xFFFF if a & 2 else w & 0xFFFF


def track_series(run, t) -> list[float]:
    return [x for blk in run["machine"] if blk for x in blk[t]]


def mismatches(a, b) -> int:
    if len(a) != len(b):
        return -1
    return sum(1 for x, y in zip(a, b) if x != y)


def zero_crossings(s) -> int:
    return sum(1 for a, b in zip(s, s[1:]) if (a < 0) != (b < 0))


# -- step 1: decode --------------------------------------------------------------------------------

def norm(text: str) -> str:
    t = text.split("//", 1)[0].strip().rstrip(";").lower()
    t = re.sub(r"\bf(\d+)\b", r"r\1", t)
    t = re.sub(r"(?<![\w.])(-?)(\d+)\b(?!x)", lambda m: f"{m.group(1)}0x{int(m.group(2)):x}", t)
    t = re.sub(r"0x0*([0-9a-f]+)", r"0x\1", t)
    # an absolute DDR address the assembler takes signed (DM(-0x7c000000)) and selmap prints
    # unsigned (dm (0x84000000)): one 32-bit address either way
    t = re.sub(r"dm\((\s*)-0x([0-9a-f]{7,8})\)",
               lambda m: f"dm({(-int(m.group(2), 16)) & 0xFFFFFFFF:#x})", t)
    t = re.sub(r"\s+", "", t)
    # v0.40: selmap writes a float multifunction's multiply (PRM type 1: Fm = F3-0 * F7-4, Fa = F11-8
    # +- F15-12) as `fm=mrf+fx*fy`: stock 1.11's own such instructions read so too (`F15 = F0 * F5,
    # F3 = F10 - F15` -> `f15=mrf+f0*f5 , f3=f10-f15`; the same opcode bits as ours). There is no float
    # MRF: it is the plain product. Only that spelling, only before an ALU op's comma
    return re.sub(r"^(r\d+)=mrf\+(r\d+\*r\d+),(r\d+=r\d+[-+]r\d+)(,|$)", r"\1=\2,\3\4", t)


def selmap_text(code: bytes, work: pathlib.Path) -> dict[int, tuple[int, str]]:
    blob = work / "walk.bin"
    blob.write_bytes(code)
    r = m1._wsl(f"{m1.SELMAP} < {m1._wsl_path(blob)}\n", work)
    out = {}
    for line in r.stdout.splitlines():
        p = line.split("\t", 2)
        if len(p) == 3:
            out[int(p[0])] = (int(p[1]), p[2])
    return out


def perc_links_ok() -> bool:
    """PERC: the block counter's jump into wr_perc (L2), wr_perc's tail into smp.asm's
    wr_smp, its tail into fascia.asm's wr_fsc (v0.45), and FASCIA's into ping.asm's shared tail
    (v0.26: RESONATOR and CZ gone): addresses, not labels."""
    count = (SHARC / "block_count.asm").read_text(encoding="utf-8")
    perc = (SHARC / "perc.asm").read_text(encoding="utf-8")
    return (f"JUMP {dsp.PERC_SW:#x};" in count
            and re.findall(r"JUMP (0x[0-9a-f]+);\s*// smp.asm's wr_smp", perc) == [f"{dsp.SMP_SW:#x}"]
            # v0.45: smp.asm's tail into fascia.asm's wr_fsc, and FASCIA's into the shared tail
            # RIFT v0.16: smp.asm's tail into smear.asm's wr_smr, and SMEAR's into fascia.asm's wr_fsc
            and (re.findall(r"JUMP (0x[0-9a-f]+);\s*// fascia.asm's wr_fsc",
                            (SHARC / "smp.asm").read_text(encoding="utf-8")) == [f"{dsp.FSC_SW:#x}"]
                 if not hasattr(dsp, "SMEAR_SW") else
                 re.findall(r"JUMP (0x[0-9a-f]+);\s*// smear.asm's wr_smr",
                            (SHARC / "smp.asm").read_text(encoding="utf-8")) == [f"{dsp.SMEAR_SW:#x}"]
                 and re.findall(r"JUMP (0x[0-9a-f]+);\s*// fascia.asm's wr_fsc",
                                (SHARC / "smear.asm").read_text(encoding="utf-8")) == [f"{dsp.FSC_SW:#x}"])
            and re.findall(r"JUMP (0x[0-9a-f]+);\s*// the shared tail",
                           (SHARC / "fascia.asm").read_text(encoding="utf-8")) == [f"{dsp.PING_SW:#x}"])


def no_gran_link() -> bool:
    """v0.28: GRAN and SHFT removed: nothing in ping.asm jumps to their former code."""
    ping = (SHARC / "ping.asm").read_text(encoding="utf-8")
    return f"JUMP {dsp.GRAN_SW:#x};" not in ping and "wr_gran" not in ping and "wr_s_track" not in ping


def gran_links_ok() -> bool:
    """GRAN: ping.asm's jump into wr_gran, and wr_gran's back to ping's wr_p_next."""
    import sharc_resolve_jumps as R                      # noqa: PLC0415
    ping = (SHARC / "ping.asm").read_text(encoding="utf-8")
    spec = json.loads((SHARC / "ping.json").read_text(encoding="utf-8"))
    nxt = dsp.PING_SW + spec["instruction_offsets"][R.labels(ping)["wr_p_next"]] // 2
    g = (SHARC / "gran.asm").read_text(encoding="utf-8")
    back = re.compile(r"JUMP (0x[0-9a-f]+);\s*// ping.asm's wr_p_next")
    return (f"IF EQ JUMP {dsp.GRAN_SW:#x};" in ping
            and [int(x, 16) for x in back.findall(g)] == [nxt])


def decode_check(dk, image: Image, work: pathlib.Path, use_selmap: bool) -> dict:
    res = {}
    for name, load_sw in (("perc", dsp.PERC_SW), ("smp", dsp.SMP_SW), ("block_count", dsp.COUNT_SW),
                          ("ping", dsp.PING_SW), ("fascia", dsp.FSC_SW)):  # v0.28: GRAN removed; v0.45: FASCIA
        spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
        code = sharc_object.load_bytes(bytes.fromhex(spec["object_parcels_be"]))
        lines = [ln for ln in (SHARC / f"{name}.asm").read_text(encoding="utf-8").splitlines()
                 if (t := ln.split("//", 1)[0].strip()) and not t.startswith(".") and not t.endswith(":")]
        offsets = spec["instruction_offsets"]
        # 2026-12-23: a 64-bit move (sharc_waverider_m3.lw_code): selmap reads its load as a 48-bit form (stock's own nine too, sw 0x1c11cb),
        # so the bytes are held to the encoder's, digikit's fields say 3b (LW), and selmap reads a 32-bit stand-in at its place
        from sharc_waverider_m3 import lw_code               # noqa: PLC0415
        lws = {k: sharc_object.load_bytes(lw_code(ln.split("//", 1)[0].strip())) for k, ln in enumerate(lines) if "(LW)" in ln.split("//", 1)[0]}
        sel_code = bytearray(code)
        for k in lws:
            sel_code[offsets[k]:offsets[k] + 4] = sharc_object.load_bytes(bytes.fromhex("0fa40002"))      # M4 = 0x2
        # Fresh Eyes 3: selmap's width rule takes any `compute, DM(k, I5)` with k >= 0 for the 32-bit type 4b (visa.rs: sub5 01010, bit 0
        # clear); the PRM tells 4b by bits 22-19 = 0111, which no compute has, and stock's own (sw 0x1c94ad, 0x1cbbea, ...) are 48 bits: read
        # as 32, what follows them is no code. So such a one is shown to selmap on I1 (one bit), and digikit's fields must say I5
        i5s = set()
        for k, ln in enumerate(lines):
            m_ = re.match(r".+, .*DM\((\d+), I5\)", ln.split("//", 1)[0].strip())
            b_ = code[offsets[k]:offsets[k] + 6]
            p1_, p2_ = int.from_bytes(b_[0:2], "little"), int.from_bytes(b_[2:4], "little")
            if m_ and p1_ >> 8 & 0xFF == 0x6A and not p1_ & 1 and p2_ >> 3 & 0xF not in (0b0111, 0b0110):
                i5s.add(k)
                sel_code[offsets[k]:offsets[k] + 2] = (p1_ & ~0x0800).to_bytes(2, "little")
        sel = selmap_text(bytes(sel_code), work) if use_selmap else {}
        bad = []
        for k, off in enumerate(offsets):
            end = offsets[k + 1] if k + 1 < len(offsets) else len(code)
            insn = dk.st.decode_at(image.memory, None, load_sw + off // 2)
            if insn.kind in ("unknown", "uncertain") or (insn.length_bytes or 0) != end - off:
                bad.append(f"+{off} digikit {insn.type_name}/{insn.length_bytes} vs {end - off}")
            if k in lws:
                f_ = insn.fields or {}
                if code[off:end] != lws[k] or insn.type_name != "3b" or (f_.get("l"), f_.get("x"), f_.get("w")) != (1, 1, 1):
                    bad.append(f"+{off} not the 64-bit move of '{lines[k].strip()}': {code[off:end].hex()} {insn.type_name}")
            elif use_selmap:
                n, text = sel.get(off, (0, "?"))
                want = norm(lines[k])
                # (Fresh Eyes 3: type 6a's shift code 0x00 is LSHIFT by an immediate; selmap prints the code)
                got = norm(text)
                # (and with it bit 23, the low bit of the register loaded or, 2026-12-26, stored beside it: 0x80 where that is odd, and only there)
                m6_ = re.match(r"^(r\d+)=shift\(0x(0|80)\)(r\d+)by(0x[0-9a-f]+):0x0,(r(\d+)=.*|dm\(i\d+,m\d+\)=r(\d+))$", got)
                if m6_ and (m6_[2] == "80") == (int(m6_[6] or m6_[7]) % 2 == 1):
                    by_ = int(m6_[4], 16)                     # (its count: 8 bits, signed)
                    got = f"{m6_[1]}=lshift{m6_[3]}by{f'-{256 - by_:#x}' if by_ >= 128 else f'{by_:#x}'},{m6_[5]}"
                # (2026-12-27: `MODIFY(I4, 24) (NW)`, first in guard.chain_expect: selmap names the register it goes back to; only the same one)
                got = re.sub(r"^(i\d+)=modify\(\1,", r"modify(\1,", got)
                if k in i5s:
                    want = want.replace(",i5)", ",i1)")
                    if insn.type_name != "4a" or (insn.fields or {}).get("i[2:0]") != 5:
                        bad.append(f"+{off} not a type 4a on I5: {insn.type_name} {insn.fields}")
                if "do" in want and "until" in want:
                    same = got.startswith(want.split("do")[0] + "do")
                else:
                    same = got == want
                if n != end - off or not same:
                    bad.append(f"+{off} selmap {n}B '{text}' vs source '{lines[k].strip()}'")
        # (a source committed with its branch targets unresolved decodes fine and jumps
        # to 0 -- PING's first block did, mid-way through a change: every target must be
        # filled, scripts/sharc_resolve_jumps.py)
        src = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
        bad += [f"unresolved: {m.group(0)}" for m in re.finditer(r"JUMP\s+0x0;|=\s*0x0;\s*// return address", src)]
        res[name] = {"instructions": len(offsets), "bytes": len(code), "disagreements": bad,
                     "source_sha256_matches": spec["source_sha256"] == hashlib.sha256(
                         (SHARC / f"{name}.asm").read_bytes().replace(b"\r\n", b"\n")).hexdigest()}
    entry = dk.st.decode_at(image.memory, None, dsp.ENTRY_SW)
    nop = dk.st.decode_at(image.memory, None, dsp.ENTRY_SW + 3)
    nxt = dk.st.decode_at(image.memory, None, LOOP_RESUME)
    fields = entry.fields or {}
    res["entry"] = {"type": entry.type_name, "fields": {k: v for k, v in fields.items()},
                    "len": entry.length_bytes, "nop": nop.type_name, "after": nxt.type_name}
    ok = all(not res[n]["disagreements"] and res[n]["source_sha256_matches"]
             for n in ("perc", "smp", "block_count", "ping", "fascia")) \
        and perc_links_ok() and no_gran_link() and entry.type_name.startswith("8a") \
        and entry.length_bytes == 6 and nop.length_bytes == 2
    return {"ok": ok, "detail": res}


# -- WAVs ------------------------------------------------------------------------------------------

def wav(name, samples, seconds, wavs, what, normalise=False):
    n = int(seconds * RATE)
    pk = V.peak(samples)
    scale = 0.9 / pk if normalise and pk else 1.0
    looped = 0 < len(samples) < n
    data = V.loop_to([x * scale for x in samples], n) if looped else [x * scale for x in samples]
    path = OUT / name
    m1.write_wav(path, data, RATE)
    wavs.append({"file": str(path), "seconds": round(len(data) / RATE, 3),
                 "rendered_samples": len(samples), "looped": looped, "gain": round(scale, 4),
                 "peak": pk, "rms": V.rms(samples),
                 "what": what + (" -- LOOPED from %d rendered samples" % len(samples) if looped else "")})


# -- main ------------------------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--image", type=pathlib.Path,
                   default=ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip")
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC",
                                                       ROOT.parent / "digikit-wt-sharcemu")))
    p.add_argument("--blocks", type=int, default=8)
    p.add_argument("--seconds", type=float, default=2.5)
    p.add_argument("--frame", help="a 2,688-byte frame in DSP memory order (dnfw.waverider.frame)")
    p.add_argument("--frames-be", default="", help="frames as the ColdFire holds them, comma-separated, a block each, the last held")
    p.add_argument("--frame-be", help="a frame as the ColdFire holds it at 0x80005e60 (16-bit BE)")
    p.add_argument("--frames", help="a glob of per-block frames (DSP order), sorted")
    p.add_argument("--no-selmap", action="store_true", help="skip selmap (no WSL)")
    p.add_argument("--steps", default="decode,map,voice,guard,stress,chords,garbage,wipe,smp,link,rec,flexlevel,mainmark,mainrec,recwhole,pvmix,tdm,stock,mnm,frame,fascia,fchords,fgarbage,fsilence,fstress,fkeep,gstress,organ,silt,sstress,ligature,lstress,ligoff,cntoff,junction,dstress,dcrush,dhold,smpfull,smpcost,a2f,gmode,gfloor,gchord,functime,contour,spall,strata,stfield,route,contact,mverb,glass,sanitize,rcost,smear,smrdl,smrnan,flock,mstress,mixcut,qr12,fdead,mswitch,soak,koff,qwrap,dtail,dlall,dkept,dstrike,grest,chorus,guardmark,f23,jorgan,fsingle,fretrig,fwhole,fsteal,deadinit,silt4,drel,jbusy,jhatk,pageslip,lateguard,latevoice,l2stale,fcut,l2unready,orgl2,warmflash,dspid,fformkill,park,fxrest,felt,chrest,metro,lights,jstrike,gcut")   # v0.27: shft, gran removed; v0.45: ping removed   # voice: PERC
    p.add_argument("--tag", default="", help="names this run's frame WAVs and report: m5_frame_TAG_*.wav, m5_report_TAG.json")
    a = p.parse_args(argv)
    if a.seconds < 2:
        raise SystemExit("--seconds must be at least 2")
    steps = set(a.steps.split(","))
    from dnfw.perc import program as _PP
    # RIFT (2026-11-13): the parts that test only the Machinedrum and Monomachine engines (gone
    # from the image) do not run; their load and garbage coverage is rstress's and fgarbage's,
    # the sample machines' chords chords', FASCIA's chords fchords'. Named on the command line,
    # they are refused, not skipped silently.
    RIFT_GONE = {"voice", "guard", "wipe", "mnm", "garbage", "cost"}
    from dnfw.ligature import machines as _LGM   # 2026-12-20: LIGATURE's own parts while it is out of the build; ligoff while in
    RIFT_GONE |= {"ligoff"} if _LGM.ON_DSP else {"ligature", "lstress"}
    from dnfw.contact import machines as _CNTM   # 2026-12-22: CONTACT's own part while it is out of the build; cntoff while in
    RIFT_GONE |= {"cntoff"} if _CNTM.ON_DSP else {"contact"}
    if _PP.RIFT:
        asked = steps & RIFT_GONE
        if asked and a.steps != p.get_default("steps"):
            raise SystemExit(f"RIFT has no Machinedrum or Monomachine engine: {sorted(asked)} test only those")
        steps -= RIFT_GONE
    OUT.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()
    dk = m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    m4.IMAGE = a.image
    stock = m1.dn2_section7(a.image)
    sound, machines = m4.init_sound(a.image)
    m5 = Image(dk, dsp.section7(stock))
    stock_img = Image(dk, stock)
    s7 = OUT / "m5_section7_waverider.bin"
    s7.write_bytes(m5.stream)
    report = {"digikit": {"path": str(a.digikit), "head": dk.head}, "section7_sha256": m5.sha,
              "section7_bytes": len(m5.stream), "section7_file": str(s7),
              "placements": dsp.placements(), "blocks": a.blocks}
    results, wavs = {}, []
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = pathlib.Path(tmp)
        snap, m2mach = snapshot_path(dk, stock, work)

        if "decode" in steps:
            print("step 1: decode")
            s1 = decode_check(dk, m5, work, not a.no_selmap)
            s1["checks"] = {
                "section 7 is dnfw.waverider.dsp.section7(stock)": m5.sha == hashlib.sha256(dsp.section7(stock)).hexdigest(),
                "every instruction reads as its source to digikit and selmap, on selas's boundaries,"
                " sources match their objects; the entry decodes as a 48-bit jump + 16-bit nop": s1["ok"],
            }
            s1["ok"] = all(s1["checks"].values())
            results["1_decode"] = s1
            show(s1)
            for n in ("perc", "smp", "block_count", "ping", "fascia"):
                for d in s1["detail"][n]["disagreements"][:20]:
                    print("     ", n, d)

        if "deadinit" in steps:
            # v0.59 (the Stability Auditor's F49, report 18): every other part starts from an engine-init snapshot made on
            # the STOCK stream, so no part ran the DSP's init on this image with stock's dead reverb core dropped
            # (dsp.DEAD_REVERB). Here init runs fresh on the build's stream, every instruction address of the dropped
            # functions hooked: it returns, as stock's does, and never enters them (their entries are traps)
            print("step 3deadinit: the DSP's engine init on this image, fresh: it returns and never enters the dropped reverb core (v0.59, F49)")
            t0_ = time.perf_counter()
            dead_hits = {}
            fix0 = m2.Machine.fixups

            def fix_dead(accelerate):
                f_ = fix0(accelerate)
                for lo_, hi_ in dsp.dead_code_sw():
                    for sw_ in range(lo_, hi_):
                        f_.hooks[sw_] = (lambda r, sw_=sw_: dead_hits.__setitem__(sw_, dead_hits.get(sw_, 0) + 1))
                return f_
            m2.Machine.fixups = staticmethod(fix_dead)
            try:
                with tempfile.TemporaryDirectory(dir=OUT) as tmp_:
                    code_, _, _ = m1.reader_code(False, pathlib.Path(tmp_))
                mach_ = m2.Machine(dk, m5.stream, code_, testtable.table())
                with tempfile.TemporaryDirectory(dir=OUT) as tmp_:
                    ri = m2.run_init(mach_, pathlib.Path(tmp_) / "init.snap", True, 0)
            finally:
                m2.Machine.fixups = fix0
            sd = {"checks": {"engine init returns on this image": bool(ri["ok"]),
                             f"no instruction inside the dropped reverb core runs ({sum(dead_hits.values())} hits)": not dead_hits,
                             "the dropped functions are hooked": bool(dsp.dead_code_sw()) or not dsp.DEAD_REVERB},
                  "numbers": {"instructions": ri.get("instructions"), "halt": ri.get("halt"),
                              "hit_addresses": [hex(k) for k in sorted(dead_hits)][:16],
                              "seconds": round(time.perf_counter() - t0_, 1)}}
            sd["ok"] = all(sd["checks"].values())
            results["3deadinit"] = sd
            show(sd)

        init = init_on(snap, m2mach, m5)
        # v0.17: the same with the Machinedrum's sine and tables already filled, as 0.7 s after
        # power-on, for runs whose track 0 is a PERC voice heard from its first blocks (a
        # second image: the warm tables must not reach the cold runs' memory)
        warm_init = []

        def warm():
            if not warm_init:
                w0 = init_on(snap, m2mach, Image(dk, m5.stream), warm=True)
                if PP_RIFT and hasattr(dsp, "SMEAR_SW"):
                    # RIFT v0.16: and SMEAR's power-on tables computed (a part a block, four blocks
                    # once READY holds; on the unit, about a second after power-on, long before a
                    # note): four silent blocks, so the runs that start warm do not carry that work
                    # in their first blocks (fkeep, whose held notes are struck in block 0)
                    from dnfw.smear import fft as SMF
                    rr0 = run_blocks(w0, lambda b: fsc_frame(sound, machines, {}, trig=()), SMF.INIT_PARTS)
                    assert rr0["ok"], ("SMEAR's power-on blocks", rr0.get("halt"), rr0.get("blocks"))
                    w0 = rr0["state"]
                warm_init.append(w0)
            return warm_init[0]
        if "map" in steps:
            print("\nstep 2: map")
            results["2_map"] = step_map(dk, snap, m2mach, m5, stock, init, sound, machines)
            show(results["2_map"])

        if "voice" in steps:
            print("\nstep 3: PERC")
            s3 = step_perc(warm(), sound, machines,
                           a.blocks, cold=init)
            results["3_perc"] = {k: v for k, v in s3.items() if k != "runs"}
            show(s3)
            runs = s3["runs"]
            for k, name in enumerate(PM.NAMES):
                r = runs[f"g{k // 8}"]
                if r["ok"]:
                    wav(f"perc_{k:02d}_{name}.wav", perc_series(r, k % 8), a.seconds, wavs,
                        f"PERC {name} (the owner's defaults, note 60, trigger on block 1): track 0's "
                        "buffer as PERC left it, bit-exact to dnfw.perc.program")
            if runs["g0"]["ok"]:
                wav("perc_amp_out.wav", runs["g0"]["amp_out"], a.seconds, wavs,
                    "TRX-BD at the amp's output, the end of the per-track chain")
            del s3, runs                        # each run holds a whole DSP memory: free them
            gc.collect()

        if "guard" in steps:
            print("\nstep 3g: the frame-time guard")
            results["3g_guard"] = step_guard(warm(), sound, machines, a.blocks)
            show(results["3g_guard"])
            gc.collect()

        if "cost" in steps:
            print("\nstep 3c: each machine's cost, one voice (v0.33)")
            results["3c_cost"] = step_cost(warm(), sound, machines)
            show(results["3c_cost"])
            gc.collect()
        if "garbage" in steps:
            print("\nstep 3g: voice state and scratch full of garbage (v0.33)")
            results["3g_garbage"] = step_garbage(warm(), sound, machines)
            show(results["3g_garbage"])
            gc.collect()
        if "wipe" in steps:
            print("\nstep 3w: the output guard's wipe, a poisoned P-I voice (v0.34)")
            results["3w_wipe"] = step_wipe(warm(), sound, machines)
            show(results["3w_wipe"])
            gc.collect()
        if "chords" in steps:
            print("\nstep 3k: four-note chords on each Monomachine machine, the memory clock (v0.36); "
                  "and on the sample machines ONESHOT, SLICE (v0.38; RIFT v0.16: no WERP)")
            results["3k_chords"] = step_chords(warm(), sound, machines, cold=init)
            show(results["3k_chords"])
            gc.collect()
        if "mainsrc" in steps:
            print("\nstep (probe): the main mix as the recorder sees it")
            results["probe_mainsrc"] = step_mainsrc(warm(), sound, machines, a.blocks)
            show(results["probe_mainsrc"])
        for key, title, fn in (("fascia", "FASCIA bit-exact to live.py: the audition, idle, a steal, p-locks (v0.45)",
                                lambda: step_fascia(warm(), sound, machines)),
                               ("fascia2", "FASCIA 2 bit-exact to its model, in the walk (2026-12-21; only with fascia.machines.FASCIA_V1 False)",
                                lambda: step_fascia2(warm(), sound, machines)),
                               ("fchords", "FASCIA chords, and beside PERC, ONESHOT, a Monomachine voice (v0.45)",
                                lambda: step_fchords(warm(), sound, machines)),
                               ("fgarbage", "FASCIA on garbage state (v0.45)", lambda: step_fgarbage(warm(), sound, machines)),
                               ("fsilence", "FASCIA untriggered: silence, little cost (v0.45)",
                                lambda: step_fsilence(warm(), sound, machines)),
                               ("fstress", "sixteen FASCIA voices, the clock made to move (v0.45)",
                                lambda: step_fstress(warm(), sound, machines)),
                               ("gstress", "sixteen sample voices retriggered together over ringing notes, the clock made to move (RIFT v0.29)",
                                lambda: step_gstress(warm(), sound, machines)),
                               ("fkeep", "a held chord kept under a melody, the clock made to move (v0.11)",
                                lambda: step_fkeep(warm(), sound, machines)),
                               ("fcost", "a FASCIA voice's cost, each audition patch (v0.45)",
                                lambda: step_fcost(warm(), sound, machines)),
                               ("organ", "ORGAN bit-exact to live.Voice, in FASCIA's walk (RIFT)",
                                lambda: step_organ(warm(), sound, machines)),
                               ("silt", "SILT bit-exact to live.SlotVoice, in FASCIA's walk (RIFT)",
                                lambda: step_silt(warm(), sound, machines)),
                               ("sstress", "sixteen SILT voices under the guard (RIFT)",
                                lambda: step_sstress(warm(), sound, machines)),
                               ("ligature", "LIGATURE bit-exact to live.SlotVoice, in FASCIA's walk (RIFT)",
                                lambda: step_ligature(warm(), sound, machines)),
                               ("lstress", "sixteen LIGATURE voices under the guard (RIFT)",
                                lambda: step_lstress(warm(), sound, machines)),
                               ("ligoff", "a project's LIGATURE tracks while LIGATURE is out of the build: silent, harmless (2026-12-20)",
                                lambda: step_ligoff(warm(), sound, machines)),
                               ("cntoff", "a project's CONTACT tracks while CONTACT is out of the build: silent, harmless (2026-12-22)",
                                lambda: step_cntoff(warm(), sound, machines)),
                               ("junction", "JUNCTION bit-exact to live.Voice, in FASCIA's walk (RIFT v0.43)",
                                lambda: step_junction(warm(), sound, machines)),
                               ("dstress", "sixteen JUNCTION voices under the guard (RIFT)",
                                lambda: step_dstress(warm(), sound, machines)),
                               ("dcrush", "seven JUNCTION tracks struck together under the guard: whole hits, no flicker (RIFT v0.48)",
                                lambda: step_dcrush(warm(), sound, machines)),
                               ("f30", "the Stability Auditor's F30: every FASCIA audition patch at entries up to 250,000 and K 1.3 and 2 against a 344,000 tail: our part ends by P - TAIL (stabilization; a probe, not in the default steps)",
                                lambda: step_f30(warm(), sound, machines)),
                               ("f23", "the Stability Auditor's F23: a held SPALL or CONTOUR voice whose cost jumps mid-note (light knobs, then the heaviest): our part of every frame ends before P - TAIL at a tight entry (stabilization)",
                                lambda: step_f23(warm(), sound, machines)),
                               ("fsingle", "a tester's unit (2026-12-11): one FASCIA track, VOICES 1, a note every 8 blocks at a unit-like entry and tail: every note starts where the frame has room for it under HARD; our part ends by P - TAIL (v0.58)",
                                lambda: step_fsingle(warm(), sound, machines)),
                               ("fcut", "the Stability Auditor's F93 (report 42, 2026-12-19): a FASCIA strike the deadline meets on its own strike block (SAFE, K 1.28, TAIL 348,000; a vibraphone and snare wires struck together at ENTRY 60,000): with fascia.program.STRIKE_AGAIN the snare is struck again whole on the next block (its first heard peak its solo strike's), never silent; one snare at ENTRY 120,000 with the load gone at block 14: no piece of it heard later than 6 blocks after its trig (no ghost)",
                                lambda: step_fcut(warm(), sound, machines)),
                               ("orgl2", "ORGAN's tables in L2 (0.62-t24): a warm restart over a whole stale copy, another firmware's tables, READY going away under a note: the cold start's notes, sample for sample; a garbage copy as control",
                                lambda: step_orgl2(warm(), sound, machines)),
                               ("l2unready", "the Stability Auditor's F91 (report 41, 2026-12-19): the sample reader's L2 copy taken from another firmware's words (READY's magic already in DDR, the reader's table zero) on a warm restart; link.c's LINK_UNREADY zeros READY before the tables and the walk (fascia.program.READY_CLEARS) clears the copy's flag: a kick after the tables are in is the control's, bit for bit, and the L2 copy is the table",
                                lambda: step_l2unready(warm(), sound, machines)),
                               ("dspid", "the DSP's build identity (2026-12-20): CMD_VERIFY over dsp.DSP_ID_DDR answers this build's sums (link.c's POWER OFF AND ON check)",
                                lambda: step_dspid(warm(), sound, machines)),
                               ("warmflash", "after a firmware update's warm restart (the owner's unit, 2026-12-20): every word of ours the image does not load left stale, READY's magic stale, the link's tables late: FASCIA heard and equal to a clean start once they are in",
                                lambda: step_warmflash(init, sound, machines)),
                               ("l2stale", "0.62-t1 LEAN on a tester's unit (2026-12-18): FASCIA silent, every other machine fine. FASCIA's L2 table copy taken from stale DDR on a warm restart (READY still set by the firmware before; the sine zero until block 4), then overwritten at block 40: with fascia.program.L2_REFRESH every note after is heard (0.62-t1's copy once: none). Control: nothing stale",
                                lambda: step_l2stale(init, sound, machines)),
                               ("fretrig", "the auditor's F79/F83 (2026-12-17): a vibraphone line, VOICES 1, a note every 16 blocks at the owner's unit's K 1.28 and tail 348,000, ENTRY 166,000 then 180,000 from block 30: every note starts, our part ends by P - TAIL",
                                lambda: step_fretrig(warm(), sound, machines)),
                               ("fwhole", "the auditor's F45 (v0.59): a held FASCIA note whose WHOLE is once too high for the frame (poked to 250,000) sounds again within 64 blocks; our part ends by P - TAIL",
                                lambda: step_fwhole(warm(), sound, machines)),
                               ("jkept", "the auditor's F46 (v0.59): JUNCTION's CYMBAL and HAT hits start within two blocks at entries where their measured strike fits (K 1.3, TAIL 328,000, SAFE); our part ends by P - TAIL",
                                lambda: step_jkept(warm(), sound, machines)),
                               ("fsteal", "budget stage 2 (v0.59): a new FASCIA note beside a ringing one starts; where both do not fit, a released voice is stolen and a held one never; our part ends by P - TAIL",
                                lambda: step_fsteal(warm(), sound, machines)),
                               ("silt4", "the auditor's F48 (Q-R-20) and F47 (v0.59): four SILT tracks struck together start every note where they fit; where the fourth does not, the deadline cuts it at most twice, not every block; our part ends by P - TAIL",
                                lambda: step_silt4(warm(), sound, machines)),
                               ("drel", "the auditor's F51 (v0.59): seven JUNCTION tracks, every note released 16 blocks after its strike: every hit that starts is heard whole; our part ends by P - TAIL",
                                lambda: step_drel(warm(), sound, machines)),
                               ("stages", "a probe: instructions from our entry to each stage's entry (PERC, SMP, SMEAR, FSC, ping, mverb...) on an idle frame and with one voice (not gated)",
                                lambda: step_stages(warm(), sound, machines)),
                               ("csingle", "the owner (2026-12-12): one CONTOUR note, FDBK past 2, starts late or not at all: one note held at a unit-like entry and tail, per FDBK, the blocks before it is heard (diagnosis, not gated)",
                                lambda: step_csingle(warm(), sound, machines)),
                               ("jorgan", "the owner's 2026-12-11 pattern: six JUNCTION tracks on a beat and a 4-note ORGAN chord: the chord never thinned while the frame has room (stabilization, the budget's stage 1)",
                                lambda: step_jorgan(warm(), sound, machines)),
                               ("dhold", "a held SILT note left out three times far apart plays on; in a row, stopped (RIFT v0.48)",
                                lambda: step_dhold(warm(), sound, machines)),
                               ("smpfull", "a sample struck in a full frame plays on its block; its dearest strike under what the guard asks (SMP_FIT)",
                                lambda: step_smpfull(warm(), sound, machines)),
                               ("smpcost", "a ringing sample voice's DDR accesses and cost a block, the DT2 reader's table from L2 (RIFT v0.49)",
                                lambda: step_smpcost(warm(), sound, machines)),
                               ("gmode", "the GUARD setting (SAFE, LOOSE, OFF) and the walk's cost stamps (RIFT v0.31)",
                                lambda: step_gmode(warm(), sound, machines)),
                               ("gfloor", "the strike floor through LOOSE and OFF, a FASCIA note (RIFT v0.41)",
                                lambda: step_gfloor(warm(), sound, machines)),
                               ("gchord", "how many FASCIA notes on one step play, SAFE and LOOSE (RIFT v0.42, 2-G2)",
                                lambda: step_gchord(warm(), sound, machines)),
                               ("functime", "the FUNC line's units in the idle packet: TRK, LIMIT, WORST (RIFT v0.42, its review's C2)",
                                lambda: step_functime(warm(), sound, machines)),
                               ("mixcut", "SILT, FASCIA and CONTOUR with FDBK up together: who is heard (RIFT v0.32 diagnosis)",
                                lambda: step_mixcut(warm(), sound, machines)),
                               ("contour", "CONTOUR bit-exact to live.Voice, in FASCIA's walk (RIFT v0.20)",
                                lambda: step_contour(warm(), sound, machines)),
                               ("spall", "SPALL bit-exact to live.Voice, in FASCIA's walk (RIFT v0.25)",
                                lambda: step_spall(warm(), sound, machines)),
                               ("strata", "STRATA bit-exact to live.Voice, in FASCIA's walk (RIFT v0.41)",
                                lambda: step_strata(warm(), sound, machines)),
                               ("stfield", "STRATA FIELD bit-exact to live.Voice with field.Field, in FASCIA's walk (0.62-t21)",
                                lambda: step_stfield(warm(), sound, machines)),
                              ("qr12", "Q-R-12: FASCIA and STRATA held under another track's notes, then a fresh note: heard (RIFT v0.52)",
                               lambda: step_qr12(warm(), sound, machines)),
                              ("qwrap", "Q-R-12's 64 steps: held FASCIA and STRATA across three pattern wraps with a burst past the deadline (RIFT v0.53)",
                               lambda: step_qwrap(warm(), sound, machines)),
                              ("dtail", "YT-1: a JUNCTION voice the deadline meets fades over the next blocks, no click; a control (RIFT v0.53)",
                               lambda: step_dtail(warm(), sound, machines)),
                              ("gcut", "a voice the deadline cuts is not cut on every block after (F120); GUARD OFF plays what SAFE plays (F119)",
                               lambda: step_gcut(warm(), sound, machines)),
                              ("dlall", "every engine cut at its own deadline checks, the walk ending within the reserve (guard.DL_ALL)",
                               lambda: step_dlall(warm(), sound, machines)),
                              ("dkept", "3G-C1: a JUNCTION strike the deadline meets keeps its cost word, not eased; a control (RIFT v0.54)",
                               lambda: step_dkept(warm(), sound, machines)),
                              ("dstrike", "3E-B1: a JUNCTION strike expected at its last measured strike of the TYPE, not the table; controls (RIFT v0.54)",
                               lambda: step_dstrike(warm(), sound, machines)),
                              ("grest", "the guard's rest: an overloaded walk voice out 32 blocks and back 64, not one in three; K 1.5 untouched (RIFT v0.55)",
                               lambda: step_grest(warm(), sound, machines)),
                              ("koff", "a kept note-off is not delivered to a slot with a note that block (K-B1; RIFT v0.52)",
                               lambda: step_koff(warm(), sound, machines)),
                              ("fdead", "QA's Finding A: a held FASCIA note the deadline met once plays on from the next block, a control (RIFT v0.52)",
                               lambda: step_fdead(warm(), sound, machines)),
                              ("soak", "a randomized session at K 1: machines switched, notes, sounds; every voice its model, finite, nothing wiped or ended, a held pad whole (stabilization)",
                               lambda: step_soak(warm(), sound, machines)),
                              ("lsoak", "the long soak (stabilization plan; not a gate step): every walk machine and a stock one at random, LSOAK_BLOCKS blocks at K LSOAK_K, chunked: returns, finite, nothing wiped, every block inside the frame; at K 1 every voice its model",
                               lambda: step_lsoak(warm(), sound, machines)),
                              ("mswitch", "a one-note pattern while the track's machine switches FASCIA / stock: every FASCIA turn heard, loaded late too (a tester's v0.48 video; stabilization)",
                               lambda: step_mswitch(warm(), sound, machines)),
                               ("plateau", "PLATEAU bit-exact to live.Voice on the bus, in FASCIA's walk (RIFT v0.17)",
                                lambda: step_plateau(warm(), sound, machines)),
                               ("pstress", "a PLATEAU track beside fifteen FASCIA voices under the guard (RIFT v0.17)",
                                lambda: step_pstress(warm(), sound, machines)),
                               ("glass", "GLASS (filter 6) bit-exact to live.Voice on FM Tone and FASCIA tracks (RIFT v0.18)",
                                lambda: step_glass(warm(), sound, machines)),
                               ("route", "track routing: an FX track's routed source added bit-exact, its lanes zeroed (RIFT v0.44)",
                                lambda: step_route(warm(), sound, machines)),
                               ("a2f", "ANALOG 2's filters (filter types 6..10) bit-exact at FASCIA's walk's end, stock filters untouched, a negative control (RIFT v0.45)",
                                lambda: step_a2f(warm(), sound, machines)),
                               ("contact", "CONTACT (the FX machine's phase 0) bit-exact, its sources, one voice a track, garbage, beside FASCIA (RIFT)",
                                lambda: step_contact(warm(), sound, machines)),
                               ("guardmark", "the guard's CPU mark on a struck note, its steal in a row and a left-out note kept, each with a control (RIFT v0.34, v0.36)",
                                lambda: step_guardmark(warm(), sound, machines)),
                               ("chorus", "CHORUS (kittito's Monomachine chorus, an FX machine) bit-exact to its model and live, its sources, moving knobs, TRIG, garbage, beside FASCIA (RIFT v0.33)",
                                lambda: step_chorus(warm(), sound, machines)),
                               ("mverb", "the master reverb in the stock core's place, bit-exact to live.Verb (RIFT v0.21)",
                                lambda: step_mverb(warm, sound, machines)),
                               ("rcost", "each RIFT machine's worst block on the unit's cost model; SMEAR's VOC within its guard's peak (RIFT v0.18)",
                                lambda: step_rcost(warm(), sound, machines)),
                               ("rprof", "RIFT v0.27 (a probe, not a gate step): every RIFT machine's cost a block, idle, struck and ringing",
                                lambda: step_rprof(warm(), sound, machines)),
                               ("jbusy", "v0.61 (a tester's report; REVIEW-v0.61 T-B1): KICK and SNARE at his unit's entry and tail, a busy moment between: the SNARE's table is lowered by refused hits and every hit starts; control: seeds cleared, the SNARE never starts",
                                lambda: step_jbusy(warm(), sound, machines)),
                               ("jhatk", "v0.62 (the auditor's F86): a JUNCTION HAT at ENTRY 150,000 and a CYMBAL at 130,000, K 1.28, TAIL 348,000, SAFE: every hit starts, the third and fourth on time; control: v0.61's record, the first hit only",
                                lambda: step_jhatk(warm(), sound, machines)),
                               ("fformkill", "the auditor's F105 (the owner's t4 unit report: FASCIA silent after FORM): a heavy two-body patch whose strike fits at FORM 0 and not at 78: every note after FORM is back starts, SAFE and OFF; our part ends by P - TAIL",
                                lambda: step_fformkill(warm(), sound, machines)),
                               ("fprof", "2026-12-15 (a probe, not a gate step): where a FASCIA voice's cycles go, by routine (instructions, L2, DDR)",
                                lambda: step_fprof(warm(), sound, machines)),
                               ("sanitize", "no block leaves our code not finite or past 64: zeroed, the voice afresh (RIFT v0.18)",
                                lambda: step_sanitize(warm(), sound, machines)),
                               ("flock", "when a block is full: a locked track's released note first, then the oldest unlocked voice, the oldest locked last (2026-12-25)",
                                lambda: step_flock(warm(), sound, machines)),
                               ("smrdl", "SMEAR's deadline in its sample loops, a cut or left-out block a line to 0, its next faded in (2026-12-25)",
                                lambda: step_smrdl(warm(), sound, machines)),
                               ("smrnan", "SMEAR: a NaN in a voice's kept state, and its states over a warm restart (0.62-t22)",
                                lambda: step_smrnan(warm(), sound, machines)),
                               ("smear", "SMEAR (smear.asm) bit-exact to its program, lanes, notes, an empty slot (RIFT v0.16)",
                                lambda: step_smear(warm(), sound, machines)),
                               ("fixedcost", "a probe: our part's stages with no voice sounding (not gated)",
                                lambda: step_fixedcost(warm(), sound, machines)),
                               ("ownprj", "a probe: a project's own tracks played together (OWN_JSON; not gated)",
                                lambda: step_ownprj(warm(), sound, machines)),
                               ("smridle", "SMEAR struck once and left: our part inside the frame on every block, each GUARD mode (2026-12-23)",
                                lambda: step_smridle(warm(), sound, machines)),
                               ("mstress", "sixteen SMEAR tracks: every block returns, finite (RIFT v0.16)",
                                lambda: step_mstress(warm(), sound, machines))):
            if key in steps:
                print(f"\nstep 3{key}: {title}")
                results[f"3_{key}"] = fn()
                show(results[f"3_{key}"])
                gc.collect()
        if "stress" in steps:
            print("\nstep 3s: the stress test (the clock made to move)")
            results["3s_stress"] = (step_rstress(init, sound, machines) if _PP.RIFT
                                    else step_stress(warm(), sound, machines))
            show(results["3s_stress"])
            gc.collect()

        if "slicestatic" in steps:
            print("\nstep 3ss: SAMP onto an empty slot at a note (a tester's report, v0.42)")
            sss = step_slicestatic(warm(), sound, machines, a.blocks)
            results["3ss_slicestatic"] = {k: v for k, v in sss.items() if k != "runs"}
            show(sss)
            print("     peaks:", sss["numbers"]["peaks"])
            del sss
            gc.collect()

        if "smp" in steps:
            print("\nstep 3b: the sample machines")
            s3b = step_smp(warm(), sound, machines, a.blocks)   # v0.26: PERC beside them needs its tables whole (as 0.7 s after power-on)
            results["3b_smp"] = {k: v for k, v in s3b.items() if k != "runs"}
            show(s3b)
            mr = s3b["runs"]["mixed"]
            if mr["ok"]:
                for t, what in ((0, "SNARE reversed"), (1, "GRID on BEAT"), (4, "HAT looping")):
                    wav(f"smp_{t}.wav", smp_series(mr, t), a.seconds, wavs,
                        f"the sample machines, mixed run, track {t}: {what}")
            del s3b, mr
            gc.collect()

        if "link" in steps:
            print("\nstep 3c: the sample link")
            results["3c_link"] = {k: v for k, v in step_link(snap, m2mach, m5, stock_img, sound, machines,
                                                             a.blocks).items() if k != "runs"}
            gc.collect()
            show(results["3c_link"])

        if "rec" in steps:
            print("\nstep 3d: the recorder")
            results["3d_rec"] = step_rec(init, sound, machines, a.blocks)
            gc.collect()
            show(results["3d_rec"])

        if "flexlevel" in steps:
            print("\nstep 3f: a FLEX take's level (v0.50)")
            results["3f_flexlevel"] = step_flexlevel(init, sound, machines)
            gc.collect()
            show(results["3f_flexlevel"])

        if "mainmark" in steps:
            print("\nstep 3f2: a FLEX take of MAIN, played MAIN_PLAY_DB louder (RIFT v0.14)")
            results["3f2_mainmark"] = step_mainmark(init, sound, machines)
            gc.collect()
            show(results["3f2_mainmark"])

        if "mainrec" in steps:
            print("\nstep 3m: MAIN recorded, previewed and played, in the instrument's order (v0.38)")
            results["3m_mainrec"] = step_mainrec(init, sound, machines, a.blocks)
            gc.collect()
            show(results["3m_mainrec"])

        if "park" in steps:
            print("\nstep 3o: a silent FM TONE voice parked: its next note as unparked (2026-12-23)")
            results["3o_park"] = step_park(init, sound, machines)
            gc.collect()
            show(results["3o_park"])

        if "lights" in steps:
            print("step 3q: LIGHT only when the frame is crowded, and a line all one way (0.62-t15)", flush=True)
            results["3q_lights"] = step_lights(init, sound, machines)
            gc.collect()
            show(results["3q_lights"])
            gc.collect()

        if "jstrike" in steps:
            print("step 3r: the guard's table of a JUNCTION strike's cost against the strikes themselves (0.62-t15)", flush=True)
            results["3r_jstrike"] = step_jstrike(init, sound, machines)
            gc.collect()
            show(results["3r_jstrike"])

        if "fxrest" in steps:
            print("\nstep 3x: silent send effects rest, and wake in the same block (0.62-t15)")
            results["3x_fxrest"] = step_fxrest(warm(), sound, machines, snap, m2mach, dk)
            gc.collect()
            show(results["3x_fxrest"])

        if "felt" in steps:
            print("\nstep 3fe: FELT, the filter (0.62-t20)")
            results["3fe_felt"] = step_felt(sound, machines, snap, m2mach, dk)
            gc.collect()
            show(results["3fe_felt"])

        if "chrest" in steps:
            print("\nstep 3xc: stock's track chain: a stage that does nothing is left out, bit for bit (2026-12-26)")
            results["3xc_chrest"] = step_chrest(sound, machines, snap, m2mach, dk)
            gc.collect()
            show(results["3xc_chrest"])

        if "metro" in steps:
            print("\nstep 3n: the metronome's click heard, in no MAIN take (2026-12-23)")
            results["3n_metro"] = step_metro(init, sound, machines)
            gc.collect()
            show(results["3n_metro"])

        if "recwhole" in steps:
            print("\nstep 3r: whole takes, the ColdFire's link at work while they record (v0.39)")
            results["3r_recwhole"] = step_recwhole(init, sound, machines, a.blocks)
            gc.collect()
            show(results["3r_recwhole"])

        if "pvmix" in steps:
            print("\nstep 3f: the recorder's preview (after the engine's mix)")
            results["3f_pvmix"] = step_pvmix(snap, m2mach, m5, stock_img)
            gc.collect()
            show(results["3f_pvmix"])

        if "tdm" in steps:
            print("\nstep 3e: the fast link (TDM)")
            results["3e_tdm"] = step_tdm(init, sound, machines, a.blocks)
            gc.collect()
            show(results["3e_tdm"])

        if "lateguard" in steps:
            print("\nstep 4q: a late block is not a longer frame (DN2 mk2's F30)")
            results["4q_lateguard"] = step_lateguard(dk, snap, m2mach, stock, sound, machines)
            print(json.dumps(results["4q_lateguard"]["numbers"]))
            show(results["4q_lateguard"])
            gc.collect()

        if "latevoice" in steps:
            print("\nstep 4r: a block that starts late gives way itself, not the notes after it (the auditor's F138)")
            results["4r_latevoice"] = step_latevoice(dk, snap, m2mach, stock, sound, machines)
            show(results["4r_latevoice"])
            gc.collect()

        if "pageslip" in steps:
            print("\nstep 4p: a skipped block flips the output page too (DN2 mk2's F28)")
            results["4p_pageslip"] = step_pageslip(snap, m2mach, m5, stock_img)
            show(results["4p_pageslip"])

        if "stock" in steps:
            print("\nstep 4: types 0-4 unchanged")
            results["4_stock"] = step_stock(snap, m2mach, m5, stock_img, sound, machines,
                                            max(3, a.blocks // 2))
            show(results["4_stock"])
            print("\nstep 4b: stock filter types 0-5 unchanged")
            results["4b_filters"] = step_filters_stock(snap, m2mach, m5, stock_img, sound, machines,
                                                       max(3, a.blocks // 2))
            show(results["4b_filters"])

        if "shft" in steps:
            print("\nstep 7: SHFT")
            results["7_shft"] = step_shft(warm(), sound, machines, a.blocks)     # (track 0 is PERC)
            show(results["7_shft"])

        if "gran" in steps:
            print("\nstep 7b: GRAN")
            results["7b_gran"] = step_gran(warm(), sound, machines)             # (track 0 is PERC)
            show(results["7b_gran"])

        if "mnm" in steps:
            print("\nstep 8: the Monomachine machines (v0.26)")
            results["8_mnm"] = step_mnm(warm(), sound, machines, a.blocks)
            show(results["8_mnm"])

        frames = load_frames(a)
        if frames and "frame" in steps:
            print("\nstep 5: the caller's frame(s)")
            sep = f"_{a.tag}_" if a.tag else "_"
            s5 = step_frame(init, frames, a.blocks)
            results["5_frame"] = {k: v for k, v in s5.items() if k != "run"}
            show(s5)
            run = s5["run"]
            if run["ok"] and s5["numbers"].get("type5_tracks"):
                t = s5["numbers"]["type5_tracks"][0]
                wav(f"m5_frame{sep}perc.wav", perc_series(run, t), a.seconds, wavs,
                    f"the caller's frame: track {t}'s buffer as PERC left it")
                wav(f"m5_frame{sep}amp_out.wav", run["amp_out"], a.seconds, wavs,
                    "the caller's frame: track 0 at the amp's output")

    ok = bool(results) and all(r.get("ok") for r in results.values())
    report["steps"] = results
    report["exact_notes"] = EXACT_NOTES
    for k_, (calls, n_, loud) in EXACT_NOTES.items():
        if not loud:
            print(f"    exact-note: {k_}: {calls} comparison(s) of {n_} voice blocks, none audible")
    report["wavs"] = wavs
    report["wall_s"] = round(time.perf_counter() - t_start)
    report["result"] = "PASS" if ok else "FAIL"
    (OUT / (f"m5_report_{a.tag}.json" if a.tag else "m5_report.json")).write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    print("\nWAVs:")
    for w in wavs:
        print(f"  {w['file']}  {w['seconds']} s, peak {w['peak']:.4g} -- {w['what']}")
    print(f"\n  {report['result']}  ({report['wall_s']} s; report: out/waverider/m5_report.json)")
    return 0 if ok else 1


def show(step):
    """a step's checks printed. 2026-12-22: a case a step lists as failing fails the step: seven scenes (ORGAN, SILT, LIGATURE, CONTACT,
    CONTOUR, JUNCTION, the plateau) printed such a case's FAIL and returned by their named checks alone"""
    numbers = step.get("numbers")
    failing = numbers.get("failing") if isinstance(numbers, dict) else None
    if failing:
        step["ok"] = False
        step.setdefault("checks", {})[f"every case the step ran: {failing}"] = False
    for k, v in step.get("checks", {}).items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}")


# -- step 2 -------------------------------------------------------------------------------------------

def step_map(dk, snap, m2mach, m5: Image, stock: bytes, init, sound, machines) -> dict:
    rec0 = V.track_record(0)

    def unpack(runner, frame, hooks=None):
        r = m4.unpack_call(runner, frame)
        fx.run(r, 2_000_000, fixups(hooks), stop_at=[0x1C3044])
        return r

    from dnfw.perc import program as _PP         # noqa: PLC0415
    # RIFT: type 5 reads FM Tone now (no PERC); FASCIA's type takes the same engine slot (5)
    MT = FSM.TYPE if _PP.RIFT else 5
    got = {}
    window = None
    for t, idx, val in ((0, WAV1, 0x7812), (0, TBL1, 0x0100), (1, WAV1, 0x1234), (3, TBL1, 0x0100),
                        (15, WAV1, 0x4321)):
        f = base_frame(sound, machines, t0=MT, others={t: MT} if t else None,
                       overrides=None if t else {idx: val})
        if t:
            f.param(t, idx, val)
        r = unpack(init, f.to_bytes())
        got[f"track {t} param {idx} = {val:#06x} -> frame copy +{FR.slot_offset(t, idx)}"] = (
            frame_word(r.state, FR.slot_offset(t, idx)), val)
        if t == 0:
            w = [m2.word(r.state, rec0 + 4 * k) for k in range(0x9C // 4 + 1)]
            window = w if window is None else window
            got[f"track 0 param {idx} = {val:#06x}: record machine window unchanged"] = (w == window, True)
    notes = {}
    for note in (0x3C00, 0x4800, 0x3C80):
        r = unpack(init, base_frame(sound, machines, t0=MT, note=note).to_bytes())
        notes[hex(note)] = V.bits_f32(m2.word(r.state, NOTE_CELL) or 0)
    clamp = []
    r = unpack(init, base_frame(sound, machines, t0=MT).to_bytes(),
               {CLAMP_MIN: lambda rr: clamp.append((m2.word_reg(rr, "R2"), m2.word_reg(rr, "R0")))})
    type_m5 = m2.word(r.state, rec0 + V.TRACK_MACHINE)
    # field 84 + 2t is what the clamp sees: set it to 3 for track 0, and read R2 there
    f = base_frame(sound, machines, t0=MT)
    f.header(84, 0, 3)
    seen = []
    unpack(init, f.to_bytes(), {CLAMP_MIN: lambda rr: seen.append(m2.word_reg(rr, "R2"))})
    # control: the same frame on an image without the lookup patch
    nolook = bytearray(m5.stream)
    bootstream.write_span(nolook, dsp.dm_to_load(dsp.LOOKUP16_DM + 4 * MT), struct.pack("<I", 0))   # MT's entry (5's: +20)
    ctl = init_on(snap, m2mach, Image(dk, bytes(nolook)))
    type_ctl = m2.word(unpack(ctl, base_frame(sound, machines, t0=MT).to_bytes()).state, rec0 + V.TRACK_MACHINE)
    # our spans, as the runner's memory holds them after init
    spans = {}
    for what, at, payload in dsp.spans() + dsp.l2_spans():
        dm = at - dsp.LOAD_ALIAS if at >= dsp.LOAD_ALIAS else at
        words = [m2.word(init.state, dm + 4 * k) for k in range(len(payload) // 4)]
        want = [struct.unpack_from("<I", payload, 4 * k)[0] for k in range(len(payload) // 4)]
        spans[what] = sum(1 for x, y in zip(words, want) if x != y)
    clamp_imm = bootstream.read_span(m5.stream, dsp.sw_to_load(0x1C294A), 4).hex()
    # RIFT: PERC's type and the Monomachine's reach the engine as FM Tone (0), as stock reads a type it lacks
    gone_types = (5, *dsp.MNM_TYPES) if _PP.RIFT else ()
    gone_seen = {t: m2.word(unpack(init, base_frame(sound, machines, t0=t).to_bytes()).state, rec0 + V.TRACK_MACHINE)
                 for t in gone_types}
    checks = {
        "WAV1 and TBL1 are in the unpack's frame copy at 0x25c48c + 220/222 + 146t, verbatim; "
        f"a type-{MT} record's machine window does not carry them": all(v == w for v, w in got.values()),
        "the trig note lands in the note cell as float semitones (60, 72, 60.5)":
            notes == {"0x3c00": 60.0, "0x4800": 72.0, "0x3c80": 60.5},
        f"a type-{MT} frame reaches record +0x1b4 as 5 (our engine slot), with the stock clamp": type_m5 == 5,
        "the stock clamp min(R2, 4) reads frame field 84 + 2t, not the machine type (3 in -> R2 = 3)":
            bool(seen) and seen[0] == 3 and bool(clamp) and clamp[0] == (0, 4),
        f"control: without the lookup patch, type {MT} is squashed to 0 (FM Tone)": type_ctl == 0,
        **({"RIFT: PERC's and the Monomachine's types reach the record as 0 (FM Tone)":
            all(v == 0 for v in gone_seen.values())} if _PP.RIFT else {}),
        "every span we add reads back, after init, as the image put it": all(v == 0 for v in spans.values()),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"fields": {k: {"got": v, "want": w} for k, (v, w) in got.items()},
                        "note_cell": notes, "clamp_R2_R0_track0_init_frame": clamp[:1],
                        "clamp_R2_with_field84_3": seen[:1], "type_with_lookup": type_m5,
                        "type_without_lookup": type_ctl, "span_word_mismatches": spans,
                        "clamp_parcel_at_0x1c294a": clamp_imm}}


# -- step 3: PERC (docs/perc.md) -------------------------------------------------------------------

PERC_TYPE_SLOT = PM.TYPE_REC[1]         # DRIF: TYPE
RETRIG = 4                              # the retrigger run's second note
FX_ON = (0.8, 0.6, 0.5, 0.9, 0.3, 0.4, 0.7)   # AMD AMF EQF EQG FLTF FLTW FLTQ, every effect on
LEAVE = (3, 5)                          # the leave run: FM Tone in the frames of blocks 3-4 (the
                                        # record follows a block later: PERC again from block 6)
TYPE_SWITCH = 3                         # the type-switch run turns TYPE at this block, no new note


def perc_type_word(k: int) -> int:
    """the frame word that selects machine K (as dnfw.perc.live.Harness sets it)"""
    knob = (k * 128 + 127) // PM.N
    while (knob * PM.N) >> 7 != k:
        knob -= 1
    return knob << 8


def perc_words(k: int, params=None, fx=None) -> dict:
    """frame slot -> word for machine K with PARAMS (eight 0..1, default the owner's) and
    the track effects FX (seven 0..1, default all off)"""
    params = PL.defaults(PM.NAMES[k]) if params is None else params
    out = {PERC_TYPE_SLOT: perc_type_word(k)}
    for (_rid, slot, lo, top), x in zip(PM.PARAMS + PM.FX_PARAMS, list(params) + list(fx or PL.FX_OFF)):
        out[slot] = PL.word_of(x, top, lo)
    return out


def perc_series(run, t) -> list[float]:
    return [x for blk in run["perc"] if t in blk for x in blk[t]["out"]]


def perc_exact(run) -> tuple[int, int, int]:
    """(type-5 voice-blocks checked, output words differing, state words differing)"""
    n = o = st = 0
    for blk in run["perc"]:
        for v in blk.values():
            n += 1
            o += v["out_mismatches"]
            st += v["state_mismatches"]
    return n, o, st


def step_perc(init, sound, machines, blocks, cold=None) -> dict:
    def frames(k, note=0x3C00, trig=(1,), params=None, others=None, other_words=None):
        def fb(b):
            f = base_frame(sound, machines, overrides=perc_words(k, params), note=note, trigger=b in trig,
                           others=others, trigger_others=True)
            for t, words in (other_words or {}).items():
                for slot, w in words.items():
                    f.param(t, slot, w)
            return f.to_bytes()
        return fb

    # the 25 Machinedrum machines (v0.17), eight tracks at a time (track t of group g plays
    # machine 8 g + t, all triggered on block 1): four runs, up to eight PERC slots busy
    runs = {}
    groups_n = (PM.N + 7) // 8
    for g in range(groups_n):
        t0 = time.perf_counter()
        n_g = min(8, PM.N - 8 * g)
        runs[f"g{g}"] = run_blocks(init, frames(8 * g, others={t: 5 for t in range(1, n_g)},
                                               other_words={t: perc_words(8 * g + t) for t in range(1, n_g)}),
                                   blocks)
        print(f"    machines {8 * g}-{8 * g + n_g - 1}: {round(time.perf_counter() - t0)} s", flush=True)
    rs = PM.NAMES.index("TRX-RS")
    sd = PM.NAMES.index("TRX-SD")
    hh = PM.NAMES.index("EFM-HH")
    runs["note60"] = run_blocks(init, frames(rs), blocks)
    runs["single_sd"] = run_blocks(init, frames(sd), blocks)
    runs["note72"] = run_blocks(init, frames(rs, note=0x4800), blocks)
    # v0.17: the Machinedrum's sine, which the DSP fills itself 1,024 words a block
    runs["sine"] = run_blocks(cold or init, frames(0, trig=()), MDK.Z_N // MDK.Z_PER_BLOCK + 1)
    runs["retrig"] = run_blocks(init, frames(sd, trig=(1, RETRIG)), blocks)
    runs["silent"] = run_blocks(init, frames(0, trig=()), blocks)
    # TYPE turned mid-note: the voice keeps the machine its note latched
    # (only TYPE moves: the parameters stay TRX-BD's, which the voice goes on reading)
    runs["type_switch"] = run_blocks(init, lambda b: base_frame(
        sound, machines, overrides={**perc_words(0), PERC_TYPE_SLOT: perc_type_word(0 if b < TYPE_SWITCH else hh)},
        trigger=b == 1).to_bytes(), blocks)
    # every parameter at its top, and at its bottom, on an FM machine and a TRX one
    # v0.12: the track effects, every one on (AM, EQ boost, high and low pass, resonance)
    runs["fx"] = run_blocks(init, lambda b: base_frame(
        sound, machines, overrides=perc_words(sd, fx=FX_ON), trigger=b == 1).to_bytes(), blocks)
    # v0.12: the track leaves PERC while it rings and comes back with no new note: silent
    runs["leave"] = run_blocks(init, lambda b: base_frame(
        sound, machines, t0=0 if LEAVE[0] <= b < LEAVE[1] else 5, overrides=perc_words(sd),
        trigger=b == 1).to_bytes(), blocks)
    runs["tops"] = run_blocks(init, frames(PM.NAMES.index("EFM-CB"), params=[1.0] * 8), blocks)
    runs["bottoms"] = run_blocks(init, frames(PM.NAMES.index("TRX-CY"), params=[0.0] * 8), blocks)
    # v0.31: a Machinedrum voice rests once the chain's block has stayed silent
    # PP.MNM_QUIET_BLOCKS blocks (as the Monomachine's, v0.29), and its next note wakes it.
    # GND-SN with every control at its top never decays; the chain's silence is made right
    # after track 0's amp, as in step_mnm's rest run. The control: the same without it.
    rest_at = PP.MNM_QUIET_BLOCKS + 4
    sn = PM.NAMES.index("GND-SN")
    hushed = {"on": True}

    def hush(r):
        if hushed["on"] and len(r_seen) < rest_at - 1:
            buf = m2.word(r.state, PP.BUFFERS) or 0
            for k in range(BLOCK):
                m2.poke(r.state, buf + 4 * k, 0)
    r_seen = []
    runs["rest"] = _slim(run_blocks(init, frames(sn, trig=(1, rest_at), params=[1.0] * 8), rest_at + 3,
                                    extra_hooks={dsp.SMP_SW: lambda r: r_seen.append(1), AMP_RETURN: hush}))
    hushed["on"] = False
    runs["rest_ctl"] = _slim(run_blocks(init, frames(sn, trig=(1,), params=[1.0] * 8), rest_at + 3))
    ok_runs = all(r["ok"] for r in runs.values())
    exact = {k: perc_exact(r) for k, r in runs.items() if r["ok"]}
    peaks = {PM.NAMES[k]: V.peak(perc_series(runs[f"g{k // 8}"], k % 8)) if runs[f"g{k // 8}"]["ok"] else None
             for k in range(PM.N)}
    m0 = runs["g0"]
    zc60 = zero_crossings(perc_series(runs["note60"], 0)) if runs["note60"]["ok"] else 0
    zc72 = zero_crossings(perc_series(runs["note72"], 0)) if runs["note72"]["ok"] else 0
    groups = [sorted({t for blk in runs[f"g{g}"]["perc"] for t in blk}) if runs[f"g{g}"]["ok"] else []
              for g in range(groups_n)]
    sine_ok = False
    if runs["sine"]["ok"]:
        st = runs["sine"]["state"].state
        L = PL.layout()
        got = [round(V.bits_f32(m2.word(st, L.md.T["sine"] + 4 * k) or 0) * 2 ** 23) for k in range(MDK.SINE_N)]
        sine_ok = got == MDK.md_sine_words()
        # and the packed tables, unpacked into their floats (unpack_fill), word for word
        from dnfw.md import bench as MDB
        want = MDB.table_mem(L.md)
        lo, hi = L.md.tables, L.md.tables + 4 * MDK.Z_N      # (v0.26: what ships is elsewhere)
        tables_ok = all((m2.word(st, a) or 0) == want.get(a, 0) for a in range(lo, hi, 4))
        sine_ok = sine_ok and tables_ok
    runs["sine"].pop("state", None)
    sw = runs["type_switch"]
    sw_state = [blk[0]["out"] for blk in sw["perc"] if 0 in blk] if sw["ok"] else []
    base = perc_series(runs["g0"], 0)
    sw_series = perc_series(sw, 0)
    rt = perc_series(runs["retrig"], 0)
    one = perc_series(runs["single_sd"], 0)
    silent = perc_series(runs["silent"], 0)
    trig_bits = [x[0]["trig"] for x in m0["t5_inputs"] if 0 in x] if m0["ok"] else []
    fxs = perc_series(runs["fx"], 0)
    def rest_pk(name, b):
        r = runs[name]
        return V.peak(r["perc"][b][0]["out"]) if r["ok"] and b < len(r["perc"]) and 0 in r["perc"][b] else None
    rest_quiet = rest_pk("rest", rest_at - 2)
    rest_ctl = rest_pk("rest_ctl", rest_at - 2)
    rest_wake = max((rest_pk("rest", b) or 0.0) for b in (rest_at, rest_at + 1))
    lv = runs["leave"]
    back = [x for b, blk in enumerate(lv["perc"]) if b >= LEAVE[1] and 0 in blk for x in blk[0]["out"]] if lv["ok"] else []
    before = [x for b, blk in enumerate(lv["perc"]) if b < LEAVE[0] and 0 in blk for x in blk[0]["out"]] if lv["ok"] else []
    n = {"perc_exact_voice_blocks_out_state_mismatches": exact,
         "peaks_by_machine": peaks,
         "loop_entries_m0": m0.get("loop_entries"),
         "trig_bits_m0": trig_bits,
         "zero_crossings_TRX-RS_note60_note72": (zc60, zc72),
         "tracks_rendered_per_group": groups,
         "model_steps_per_block": {k: max((v["model_steps"] for blk in r["perc"] for v in blk.values()), default=0)
                                   for k, r in runs.items() if r["ok"]},
         "amp_out_peak_m0": V.peak(m0["amp_out"]) if m0["ok"] else None,
         "silent_peak": V.peak(silent) if silent else 0.0,
         "rest_quiet_control_wake": (rest_quiet, rest_ctl, rest_wake),
         "instructions_per_block_m0": round(m0.get("instructions", 0) / max(blocks, 1)),
         "wall_s": {k: r.get("wall_s") for k, r in runs.items()},
         "halts": {k: r.get("halt") for k, r in runs.items() if not r["ok"]}}
    checks = {
        "every run returns every block": ok_runs,
        "PERC is entered by the image's own JUMP (the block counter's), once a block":
            m0.get("loop_entries") == blocks,
        "the trigger bit is seen on the trigger block only": trig_bits == [b == 1 for b in range(len(trig_bits))],
        "every type-5 track's buffer and state, every block of every run, are bit-exact to "
        "dnfw.perc.program run on the DSP's memory at PERC's entry":
            ok_runs and all(v[0] > 0 and v[1] == 0 and v[2] == 0 for k, v in exact.items() if k != "silent")
            and exact.get("silent", (0, 1, 1))[1:] == (0, 0),
        # (TRX-MA's shaker builds up over a second: 0.004 in its first 8 blocks, as the MD's)
        f"all {PM.N} Machinedrum machines sound at the Machinedrum's defaults (peak > 0.002 within {blocks} blocks)":
            all(v is not None and v > 0.002 for v in peaks.values()),
        "v0.17: the DSP's sine is the Machinedrum's own table, and its unpacked tables the firmware's, word for word, once filled": sine_ok,
        "nothing is non-finite or above 4.0 in any PERC buffer":
            ok_runs and all(math.isfinite(x) and abs(x) <= 4.0 for r in runs.values() for blk in r["perc"]
                            for v in blk.values() for x in v["out"]),
        "TRX-BD is heard at the amp's output (peak > 0.02)": bool(n["amp_out_peak_m0"]) and n["amp_out_peak_m0"] > 0.02,
        "v0.17: the note does not tune a Machinedrum machine (as on the Machinedrum): note 72 is note 60":
            zc72 == zc60 > 0,
        "up to eight PERC tracks at once are all rendered, in each group":
            groups == [list(range(min(8, PM.N - 8 * g))) for g in range(groups_n)],
        "TYPE turned mid-note leaves the note on its machine (track 0 identical to the untouched TRX-BD's)":
            bool(sw_series) and sw_series == base,
        "a second note restarts the voice (the retrigger run departs from the single note's at it)":
            bool(rt) and rt[:BLOCK * RETRIG] == one[:BLOCK * RETRIG] and rt[BLOCK * RETRIG:] != one[BLOCK * RETRIG:],
        "control: no trigger is silent (every PERC sample 0)": bool(silent) and all(x == 0.0 for x in silent),
        "v0.12: the track effects change the sound (every one on: the block differs from TRX-SD's own)":
            bool(fxs) and bool(one) and fxs != one and all(math.isfinite(x) for x in fxs),
        "v0.31: a Machinedrum voice whose sound has died away after the chain rests (renders nothing), "
        "its next note wakes it; the control, never hushed, still renders":
            rest_quiet == 0.0 and rest_ctl is not None and rest_ctl > 0.005 and rest_wake > 0.005,
        "v0.12: a track that leaves PERC while it rings is silent when it comes back with no note":
            bool(before) and V.peak(before) > 0.005 and len(back) >= BLOCK * 2
            and all(x == 0.0 for x in back),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": n, "runs": runs}


# -- step 3g: the frame-time guard (v0.27, dnfw.perc.guard) ---------------------------------------

def _change_line_site() -> tuple[int, int] | None:
    """2026-12-27 (F11): where guard.change_line is about to add an old machine's line to a slot's block (sw), and the word that holds the slot; None: no line"""
    from dnfw.waverider import fxrest as FX       # noqa: PLC0415
    spec = json.loads((SHARC / "fascia.json").read_text(encoding="utf-8"))
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / "fascia.asm").read_text().splitlines()]
    src = [c for c in src if c and not c.startswith(".") and not c.endswith(":")]
    at = [k for k, c in enumerate(src) if c == f"R8 = DM({FX.CHANGE_FROM:#x});"]
    if not at:
        return None
    assert len(at) == 1 and src[at[0] + 2].startswith("IF EQ JUMP"), src[at[0]:at[0] + 4]
    slot = next(int(c.split("DM(")[1].split(")")[0], 0) for c in src[at[0] + 3:at[0] + 8] if re.match(r"R\d+ = DM\(0x", c))
    base = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
    return base + spec["instruction_offsets"][at[0] + 3] // 2, slot


def _after_emuclk(name: str) -> list[int]:
    """sw addresses of the instructions after each `R8 = EMUCLK;` in NAME.asm (its object's offsets)."""
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / f"{name}.asm").read_text().splitlines()]
    src = [c for c in src if c and not c.startswith(".") and not c.endswith(":")]
    offs = spec["instruction_offsets"]
    assert len(offs) == len(src), f"{name}: {len(offs)} offsets, {len(src)} instructions"
    base = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
    return [base + offs[k + 1] // 2 for k, c in enumerate(src) if c == "R8 = EMUCLK;"]


def step_guard(init, sound, machines, blocks) -> dict:
    """Two PERC tracks (0: TRX-SD, 1: EFM-SD), both struck on block 1. The runner's EMUCLK does
    not move, so the guard plays every voice (control run: every block bit-exact, no skip). Then
    the clock is fed as if the frame were spent before track 1's voice from block FORCE on: its
    buffer is all zeros there, its voice state is what it was at PERC's entry (kept, not run),
    the skip counter counts those blocks, and track 0 is bit-exact throughout."""
    from dnfw.perc import guard as G
    FORCE = 3
    sd, efm = PM.NAMES.index("TRX-SD"), PM.NAMES.index("EFM-SD")
    at = _after_emuclk("perc")

    def fb(b):
        f = base_frame(sound, machines, overrides=perc_words(sd), trigger=b == 1, others={1: 5},
                       trigger_others=True)
        for slot, w in perc_words(efm).items():
            f.param(1, slot, w)
        return f.to_bytes()

    seen = {"entry": [], "exit": [], "block": [0]}

    def runs(force):
        seen["entry"].clear()
        seen["exit"].clear()
        blk = {"b": -1}

        def at_perc(r):
            blk["b"] += 1
            seen["entry"].append([m2.word(r.state, PERC_L.state + 128 + 4 * k) or 0 for k in range(PM.STATE_WORDS)])

        def at_smp(r):
            if len(seen["exit"]) < len(seen["entry"]):
                seen["exit"].append([m2.word(r.state, PERC_L.state + 128 + 4 * k) or 0 for k in range(PM.STATE_WORDS)])

        def feed(r):
            t = m2.word(r.state, PERC_L.C["t"]) or 0
            if force and t == 1 and blk["b"] >= FORCE:
                mark0 = m2.word(r.state, G.MARK0) or 0
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((mark0 + 0x10000000) & 0xFFFFFFFF)
        return run_blocks(init, fb, blocks, extra_hooks={dsp.PERC_SW: at_perc, dsp.SMP_SW: at_smp, at[0]: feed})

    ctl = runs(False)
    ctl_skips = m2.word(ctl["state"].state, G.SKIPS) if ctl["ok"] else None
    ctl_exact = perc_exact(ctl) if ctl["ok"] else None
    fr = runs(True)
    skips = m2.word(fr["state"].state, G.SKIPS) if fr["ok"] else None
    t1 = [blk.get(1, {}).get("out", []) for blk in fr["perc"]] if fr["ok"] else []
    t0_bad = sum(blk[0]["out_mismatches"] + blk[0]["state_mismatches"] for blk in fr["perc"] if 0 in blk) if fr["ok"] else -1
    t1_early_bad = sum(blk[1]["out_mismatches"] + blk[1]["state_mismatches"]
                       for b, blk in enumerate(fr["perc"]) if b < FORCE and 1 in blk) if fr["ok"] else -1
    kept = fr["ok"] and all(seen["entry"][b] == seen["exit"][b] for b in range(FORCE, len(seen["exit"])))
    n = {"emuclk_reads": [hex(x) for x in at], "control_skips": ctl_skips, "control_exact": ctl_exact,
         "forced_skips": skips, "track1_peaks": [V.peak(o) if o else None for o in t1]}
    checks = {
        "the guard reads the clock twice a voice (before, after)": len(at) == 2,
        "control: with the clock still, no voice is skipped and every voice is bit-exact":
            ctl["ok"] and ctl_skips == 0 and ctl_exact[0] > 0 and ctl_exact[1:] == (0, 0),
        "fed past the limit: track 1 is silent from that block (its buffer all zeros)":
            fr["ok"] and len(t1) == blocks and all(all(x == 0.0 for x in t1[b]) for b in range(FORCE, blocks))
            and max(V.peak(t1[b]) for b in range(FORCE)) > 0.0,   # (it sounded before)
        "... its voice state kept as it was (not run)": kept,
        "... the skips counted, one a block": skips == blocks - FORCE,
        "... and track 0, and track 1 before it, bit-exact to the model": t0_bad == 0 and t1_early_bad == 0,
    }
    # v0.29: the voices newest first. TRX-SD on slots 0, 1, 2, each struck in turn (blocks 1,
    # 3, 5: dynamic allocation), the clock fed so that only the first voice a block fits:
    # that one is always the newest note, the older ones skipped (before, slot 0 kept it)
    def ob(b):
        f = base_frame(sound, machines, overrides=perc_words(sd), trigger=b == 1, others={1: 5, 2: 5})
        for t in (1, 2):
            for slot, w in perc_words(sd).items():
                f.param(t, slot, w)
            if b == 1 + 2 * t:
                f.trigger(t)
        return f.to_bytes()
    ran = {"n": 0}

    def o_entry(r):
        ran["n"] = 0

    def o_feed(r):
        if ran["n"] >= 1:
            mark0 = m2.word(r.state, G.MARK0) or 0
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((mark0 + 0x10000000) & 0xFFFFFFFF)
        ran["n"] += 1
    orr = run_blocks(init, ob, 7, extra_hooks={dsp.PERC_SW: o_entry, at[0]: o_feed})

    def opk(b, t):
        return V.peak(orr["perc"][b][t]["out"]) if orr["ok"] and t in orr["perc"][b] else 0.0
    n["order_peaks"] = [[round(opk(b, t), 3) for t in range(3)] for b in range(7)]
    checks["v0.29: newest first: with time for one voice a block, the newest note plays and the older are skipped"] = (
        orr["ok"] and opk(2, 0) > 0.005 and opk(4, 1) > 0.005 and opk(4, 0) == 0.0   # (a hit is heard
        and opk(6, 2) > 0.005 and opk(6, 0) == 0.0 and opk(6, 1) == 0.0)            # from the next block)
    orr.pop("state", None)
    for r in (ctl, fr):
        r.pop("state", None)
    # v0.32: the limit from the stock's measured tail (guard.tail_limit). Each block, before
    # PERC's entry, the clock's words are set as a 666,667-cycle frame would leave them (the
    # last MARK0 a frame back) and idle_load's AFTER moved on by our time (100,000) plus a
    # tail TAIL; LIMIT is read at the sample machines' entry, after PERC's
    P = 666_667

    def limit_of(tail_d, ours=100_000):
        def at_perc(r):
            mark0 = m2.word(r.state, G.MARK0) or 0
            m2.poke(r.state, G.PREV, (mark0 - P) & 0xFFFFFFFF)
            if tail_d is not None:
                pm = m2.word(r.state, G.PREV_MARK) or 0
                m2.poke(r.state, G.OURS_END, (pm + ours) & 0xFFFFFFFF)
                pa = m2.word(r.state, G.PREV_AFTER) or 0
                m2.poke(r.state, G.AFTER, (pa + ours + tail_d) & 0xFFFFFFFF)
        got = []
        rr = run_blocks(init, fb, 3, extra_hooks={dsp.PERC_SW: at_perc,
                                                  dsp.SMP_SW: lambda r: got.append(m2.word(r.state, G.LIMIT) or 0)})
        rr.pop("state", None)
        return got

    def want(tail_pk):
        six = (P >> 1) + (P >> 4) + (P >> 5) + (P >> 7)
        lim = max(P - tail_pk - (P >> 3), P >> 2)
        return min(six, lim)
    tl = limit_of(300_000)
    tl_ctl = limit_of(None)
    tl_bad = limit_of(500_000)                 # past 0.7 P: not a reading
    pk = 300_000 - (300_000 >> 12)             # held, eased once
    n["tail_limits"] = {"tail_300k": tl, "none": tl_ctl, "tail_500k": tl_bad}
    checks["v0.32: a measured stock tail of 300,000 cycles sets LIMIT = P - tail - P/8 (below 0.6 P)"] = (
        len(tl) == 3 and tl[-1] in (want(pk), want(pk - (pk >> 12))) and tl[-1] < want(0))
    checks["v0.32: ... no reading (the idle task did not run) leaves 0.6 P, as before"] = (
        len(tl_ctl) == 3 and all(x == want(0) for x in tl_ctl))
    checks["v0.32: ... a reading past 0.7 P is not taken: 0.6 P"] = (
        len(tl_bad) == 3 and all(x == want(0) for x in tl_bad))
    return {"ok": all(checks.values()), "checks": checks, "numbers": n}


# -- step 3s: the stress test (v0.32) -----------------------------------------------------------

def step_stress(init, sound, machines) -> dict:
    """v0.32: the DSP's time under load, with the clock made to move. The runner's EMUCLK
    stands still; here every read of it in our code (the guard's, our end mark, the meter)
    gets the block's start plus K x the instructions run in the block so far, MARK0 the
    block's start and MARK our entry, a frame P apart: the guard then works as on the unit,
    K standing for what a DN2 cycle costs an instruction (memory stalls: the unit's load is
    several times its instruction count; K = 3 here, past what v0.27..v0.31 were measured
    at). Scenario A (a tester's): sixteen PERC voices, EFM-SD, a new note on the next voice
    each block (dynamic allocation). B: four Monomachine voices (VO-6, DDRW, DENS, SID) and
    four PERC. Each block must end, our voices done by 0.8 P (the guard checks before each
    voice; one voice may run past LIMIT by its own cost), the newest note heard, voices
    left out (and counted) when time is short, nothing non-finite."""
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    K, P = 3, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))   # v0.47: FASCIA runs last and writes OURS_END
    efm = PM.NAMES.index("EFM-SD")
    td = PM.NAMES.index("TRX-BD")
    res = {}
    # v0.34 (docs/timing-model.md): the clock charged by where each access lands, as the
    # unit does (cost is memory, not instructions: docs/others-dn2-research.md), instead of
    # K an instruction: cycles = instructions + MEM_SCALE x (4 x L2 + 10 x DDR), the weights
    # complex-ping's, MEM_SCALE from the silent frame (step 3c's calibration: the unit's
    # 416,000 cycles against the runner's counts). Scenario F runs C's worst case on it.
    counts, undo_counts = _count_memory()
    # (3c's calibration, 2026-10-31: the silent block is 170,461 instructions, 1,032 L2 and
    # 26,923 DDR accesses in the runner; the unit's 416,000 cycles give S = 0.898)
    MEM_SCALE = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))

    def scenario(name, blocks, frame_of, memory_clock=False):
        b_now = {"b": 0}
        ends = []

        def cycles(r):
            n = getattr(r, "steps_n", 0)
            if not memory_clock:
                return K * n
            return int(n + MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"]))

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + cycles(r)) & 0xFFFFFFFF)

        def at_dispatch(r):
            for k in ("L1", "L2", "DDR"):
                counts[k] = 0
            counts["on"] = memory_clock

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)

        def at_end(r):
            pass
        hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
        hooks.update({s: clock for s in sites})
        got = {"limit": [], "end": [], "skips": []}

        def fb(b):
            b_now["b"] = b
            return frame_of(b)
        rr = run_blocks(init, fb, blocks, extra_hooks=hooks)
        st = rr.get("state")
        skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
        end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
        mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
        limit = m2.word(st.state, G.LIMIT) if rr["ok"] else None
        rr.pop("state", None)
        return rr, skips, ((end - mark0) & 0xFFFFFFFF) if end is not None else None, limit

    def a_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(efm), trigger=False, others={t: 5 for t in range(1, 16)})
        for t in range(1, 16):
            for slot, w in perc_words(efm).items():
                f.param(t, slot, w)
        f.trigger(b % 16)
        return f.to_bytes()
    ra, sa, ea, la = scenario("A", 20, a_frame)
    names = ("VO-6", "DPRO-DDRW", "DPRO-DENS", "SID 6581")

    def b_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(td), trigger=False,
                       others={**{t: MMx.TYPES[MMx.NAMES.index(n)] for t, n in zip(range(4), names)},
                               **{t: 5 for t in range(4, 8)}})
        for t, n in zip(range(4), names):
            for slot, w in mnm_words(MMx.NAMES.index(n)).items():
                f.param(t, slot, w)
        for t in range(4, 8):
            for slot, w in perc_words(td).items():
                f.param(t, slot, w)
        if b % 2 == 0:
            f.trigger((b // 2) % 8)
        return f.to_bytes()
    rb, sb, eb, lb = scenario("B", 16, b_frame)

    # v0.33, the worst cases (the owner's list): C, sixteen P-I voices (the heaviest
    # Machinedrum family), a new note on the next voice every block with every control
    # moving (p-locks on every step); D, sixteen Monomachine voices (VO-6 and DENS in
    # turn), the same; E, one track retriggered every block (zuzsw's RTRG at 1/80 and
    # faster) beside fifteen sounding EFM voices
    import random as _rr
    rnd = _rr.Random(80)
    pi = [k for k, n in enumerate(PM.NAMES) if n.startswith("PI-")]

    def c_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(pi[0]), trigger=False, others={t: 5 for t in range(1, 16)})
        for t in range(16):
            k = pi[(t + b) % len(pi)]
            # (v0.33, Moog: a PERC track burst into noise, then all silent: the track effects
            # too, at random, the resonant filters included)
            for slot, w in perc_words(k, params=[rnd.random() for _ in range(8)],
                                      fx=[rnd.random() for _ in range(7)]).items():
                f.param(t, slot, w)
        f.trigger(b % 16)
        return f.to_bytes()
    rc, sc, ec, lc = scenario("C", 20, c_frame)
    mn = [MMx.NAMES.index("VO-6"), MMx.NAMES.index("DPRO-DENS")]

    def d_frame(b):
        f = base_frame(sound, machines, t0=MMx.TYPES[mn[0]], trigger=False,
                       others={t: MMx.TYPES[mn[t % 2]] for t in range(1, 16)})
        for t in range(16):
            for slot, w in mnm_words(mn[t % 2], [rnd.randrange(128) for _ in range(8)]).items():
                f.param(t, slot, w)
        f.trigger(b % 16)
        return f.to_bytes()
    rd, sd, ed, ld = scenario("D", 20, d_frame)

    def e_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(td), trigger=False, others={t: 5 for t in range(1, 16)})
        for t in range(1, 16):
            for slot, w in perc_words(efm).items():
                f.param(t, slot, w)
        if b == 1:
            for t in range(1, 16):
                f.trigger(t)
        f.trigger(0)                            # track 0 again, every block
        return f.to_bytes()
    re_, se, ee, le = scenario("E", 16, e_frame)
    rf, sf, ef, lf = scenario("F", 20, c_frame, memory_clock=True)   # v0.34: C's worst case on the memory clock
    # v0.49 (a tester, v0.47: an ONESHOT kick crunchy beside SID and PERC at ~85 %): G, twelve P-I
    # voices (all controls moving) and a SID on tracks 0..12, an ONESHOT (SAMP 4) on track 15,
    # the last our loop renders, on the memory clock; G0 the ONESHOT alone. The guard holds
    # the sample's time back from PERC's: its output equals G0's in every block
    sid = MMx.TYPES[MMx.NAMES.index("SID 6581")]
    one = SM.TYPE_OF["ONESHOT"]

    def g_frame(b, alone=False):
        others = {15: one} if alone else {**{t: 5 for t in range(1, 12)}, 12: sid, 15: one}
        f = base_frame(sound, machines, t0=0 if alone else 5, overrides=None if alone else perc_words(pi[0]),
                       trigger=False, others=others)
        if not alone:
            for t in range(12):
                for slot, w in perc_words(pi[(t + b) % len(pi)], params=[rnd.random() for _ in range(8)]).items():
                    f.param(t, slot, w)
            for slot, w in mnm_words(MMx.NAMES.index("SID 6581")).items():
                f.param(12, slot, w)
            f.trigger(b % 13)
        for slot, w in smp_words({SM.SAMP_REC: 4}).items():
            f.param(15, slot, w)
        if b == 1:
            f.trigger(15)
        return f.to_bytes()
    rg, sg, eg, lg = scenario("G", 16, g_frame, memory_clock=True)
    rg0, _, _, _ = scenario("G0", 16, lambda b: g_frame(b, alone=True), memory_clock=True)
    undo_counts()

    def smp_out(rr, t):
        return [blk.get(t, {}).get("out") for blk in rr.get("smp", [])] if rr["ok"] else []
    g_one, g0_one = smp_out(rg, 15), smp_out(rg0, 15)
    g_same = bool(g_one) and len(g_one) == len(g0_one) and all(a == b for a, b in zip(g_one, g0_one))
    g_heard = sum(1 for o in g0_one[2:] if o and V.peak(o) > 1e-5)

    def newest_heard(rr, every):
        if not rr["ok"]:
            return 0.0
        hits = tot = 0
        for b in range(2, len(rr["perc"])):
            t = (b - 1) % every if every == 16 else None
            if t is None:
                continue
            tot += 1
            blk = rr["perc"][b]
            if t in blk and V.peak(blk[t]["out"]) > 0.001:
                hits += 1
        return hits / max(tot, 1)
    fin = all(math.isfinite(x) for rr in (ra, rb, rc, rd, re_) if rr["ok"] for blk in rr["perc"]
              for v in blk.values() for x in v["out"])
    fin_bufs = all(math.isfinite(x) for rr in (rc, rd, re_) if rr["ok"] for blk in rr["buffers"]
                   for t in range(16) for x in blk[t])
    n = {"K": K, "skips": {"A": sa, "B": sb}, "our_end_over_P": {"A": ea and round(ea / P, 3), "B": eb and round(eb / P, 3)},
         "limit": {"A": la, "B": lb}, "newest_heard_A": newest_heard(ra, 16),
         "instructions_per_block": {"A": ra.get("instructions", 0) // 20, "B": rb.get("instructions", 0) // 16}}
    n.update({"skips_worst": {"C": sc, "D": sd, "E": se, "F": sf},
              "our_end_over_P_worst": {k: v and round(v / P, 3) for k, v in (("C", ec), ("D", ed), ("E", ee), ("F", ef))},
              "memory_clock_scale": MEM_SCALE})
    n.update({"G": {"skips": sg, "our_end_over_P": eg and round(eg / P, 3), "oneshot_same_as_alone": g_same,
                    "oneshot_blocks_heard": g_heard}})
    fin_f = rf["ok"] and all(math.isfinite(x) for blk in rf["buffers"] for t in range(16) for x in blk[t])
    checks = {
        "every block of both returns": ra["ok"] and rb["ok"],
        "our voices done by 0.8 of the frame in both (the guard's limit holds under load)":
            ea is not None and eb is not None and ea <= 0.8 * P and eb <= 0.8 * P,
        "v0.33, the worst cases: every block of C (16 P-I, all controls and track effects moving), D (16 VO-6/DENS, "
        "all controls moving) and E (a retrigger every block beside 15 voices) returns":
            rc["ok"] and rd["ok"] and re_["ok"],
        "v0.33: in each, our voices done by 0.8 of the frame (the guard leaves voices out instead)":
            all(x is not None and x <= 0.8 * P for x in (ec, ed, ee)),
        "v0.33: in C and D, with time short, voices are left out and counted": bool(sc) and bool(sd),
        "v0.33: every track buffer finite, no NaN, in C, D and E": fin_bufs,
        "v0.34: F (C's case on the memory-cost clock): every block returns, our voices done by 0.8 of the "
        "frame, voices left out and counted, every buffer finite":
            rf["ok"] and ef is not None and ef <= 0.8 * P and bool(sf) and fin_f,
        "v0.49: G (12 P-I voices and a SID beside an ONESHOT on track 15, the memory clock): every block "
        "returns, voices are left out (PERC's), and the ONESHOT's output is, block for block, its output alone "
        "(G0): never left out": rg["ok"] and rg0["ok"] and bool(sg) and g_same and g_heard >= 10,
        "with time short, voices are left out and counted (A)": bool(sa),
        "A: the newest note is heard in most blocks (newest first)": n["newest_heard_A"] >= 0.8,
        "nothing non-finite": fin,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": n}


def _rift_on() -> bool:
    from dnfw.perc import program as _pp          # noqa: PLC0415
    return _pp.RIFT


def step_rstress(init, sound, machines) -> dict:
    """RIFT (2026-11-13): step 3s's load scenarios with FASCIA in place of PERC and the
    Monomachine (gone), on the memory-cost clock (as F and G: cycles = instructions + S x
    (4 L2 + 10 DDR), EMUCLK moved by it, so the frame guard decides as on the unit).
    C: sixteen FASCIA voices, every control random every block (choices included), a new note
    on the next track each block. E: fifteen FASCIA voices struck on block 1, track 0
    retriggered every block. G (v0.49's, a tester's): heavy FASCIA voices on tracks 0..12, a new
    note each block, an ONESHOT (SAMP 4) on track 15; G0 the ONESHOT alone: the guard gives the
    sample its time first, so its output is G0's, block for block. Each block must end, our
    voices done by 0.8 of the frame, voices left out and counted when time is short, every
    buffer finite. (Sixteen FASCIA voices on one patch, newest heard: fstress.)"""
    import random as _rr
    from dnfw.perc import guard as G             # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    counts, undo_counts = _count_memory()
    MEM_SCALE = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))
    # 2026-12-23: with FASCIA 2 sixteen voices fitted and the guard left nothing out (C and G: 0 skips). The unit's clock (x 1.28) and
    # the owner's 14-FM-track project's ENTRY (222,000) make the time short again
    K_UNIT, ENTRY_ = float(os.environ.get("RSTRESS_K", "1.28")), int(os.environ.get("RSTRESS_E", "222000"))
    # 0.62-t16: G's own. At 222,000 its thirteen voices fit (one was left out until the guard read the frame exactly, F139), up to 270,000; at 300,000
    # the ONESHOT's own strike no longer fits beside them (0.62-t15 alike)
    ENTRY_G = ENTRY_ + 63_000
    pats = fsc_audition()
    heavy = pats["29_water_droplet_vibe"][0]
    rnd = _rr.Random(1813)
    ctrls = list(FSM.SLOTS)

    def scenario(blocks, frame_of, entry_=ENTRY_):
        b_now = {"b": 0}

        def cycles(r):
            return int(K_UNIT * (getattr(r, "steps_n", 0) + MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"])))

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + cycles(r)) & 0xFFFFFFFF)

        def at_dispatch(r):
            for k in ("L1", "L2", "DDR"):
                counts[k] = 0
            counts["on"] = True

        worst = {"over": 0}

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            if b_now["b"] > 0:                  # RIFT v0.61 (the Stability Auditor's F66): every block's end, not the last only
                e_, m_ = m2.word(r.state, G.OURS_END), m2.word(r.state, G.MARK0)
                worst["over"] = max(worst["over"], ((e_ - m_) & 0xFFFFFFFF) / P)
            m2.poke(r.state, G.MARK0, (base - entry_) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)
        hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
        hooks.update({x: clock for x in sites})

        def fb(b):
            b_now["b"] = b
            return frame_of(b)
        rr = run_blocks(init, fb, blocks, extra_hooks=hooks)
        st = rr.get("state")
        skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
        end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
        mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
        rr.pop("state", None)
        over = ((end - mark0) & 0xFFFFFFFF) / P if end is not None else None
        if over is not None:
            over = max(over, worst["over"])     # (F66) the worst block's end
        fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        return rr, skips, over, fin

    def rand_panel():
        return {c: rnd.randrange(128) for c in ctrls}

    def c_frame(b):
        tracks = {t: (rand_panel(), 36 + rnd.randrange(48), 0.3 + 0.7 * rnd.random()) for t in range(16)}
        return fsc_frame(sound, machines, tracks, trig=(b % 16,))

    def e_frame(b):
        tracks = {t: (heavy, 48 + (t * 7) % 24, 0.9) for t in range(16)}
        return fsc_frame(sound, machines, tracks, trig=tuple(range(16)) if b == 1 else (0,))
    one = SM.TYPE_OF["ONESHOT"]

    def g_frame(b, alone=False):
        tracks = {} if alone else {t: (heavy, 40 + (t * 5) % 30, 1.0) for t in range(13)}
        others = {15: (one, smp_words({SM.SAMP_REC: 4}))}
        trig = ((15,) if b == 1 else ()) + (() if alone else (b % 13,))
        return fsc_frame(sound, machines, tracks, trig=trig, others=others)
    try:
        rc, sc, oc, fc = scenario(20, c_frame)
        re_, se, oe, fe = scenario(16, e_frame)
        rg, sg, og, fg = scenario(16, g_frame, ENTRY_G)
        rg0, _, _, _ = scenario(16, lambda b: g_frame(b, alone=True), ENTRY_G)
    finally:
        undo_counts()

    def smp_out(rr, t):
        return [blk.get(t, {}).get("out") for blk in rr.get("smp", [])] if rr["ok"] else []
    g_one, g0_one = smp_out(rg, 15), smp_out(rg0, 15)
    g_same = bool(g_one) and len(g_one) == len(g0_one) and all(a == b for a, b in zip(g_one, g0_one))
    g_heard = sum(1 for o in g0_one[2:] if o and V.peak(o) > 1e-5)
    n = {"skips": {"C": sc, "E": se, "G": sg}, "our_end_over_P": {k: v and round(v, 3) for k, v in
         (("C", oc), ("E", oe), ("G", og))}, "oneshot_same_as_alone": g_same, "oneshot_blocks_heard": g_heard,
         "memory_clock_scale": MEM_SCALE}
    print(f"    rstress: {n}", flush=True)
    checks = {
        "C (16 FASCIA voices, every control random every block), E (a retrigger every block beside 15 voices), "
        "G and G0: every block returns": rc["ok"] and re_["ok"] and rg["ok"] and rg0["ok"],
        "in C, E and G, our voices done by 0.8 of the frame on every block (the guard leaves voices out instead; v0.61: the worst block, the clean clock)":
            all(x is not None and x <= 0.8 for x in (oc, oe, og)),
        "with time short, voices are left out and counted (C and G)": bool(sc) and bool(sg),
        "every track buffer finite, no NaN, in C, E and G": fc and fe and fg,
        "G: the ONESHOT's output is, block for block, its output alone (G0): never left out": g_same and g_heard >= 10,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": n}


def step_chords(init, sound, machines, need=4, cold=None) -> dict:
    """v0.36 (the owner and a tester: two voices at most on a Monomachine track, the
    oldest silenced). A chord: four notes of one Monomachine machine at once (four tracks,
    one note each, as dynamic allocation spreads a chord), held 24 blocks, for each machine,
    on the memory-cost clock (step 3s scenario F's: cycles = instructions + S x (4 L2 + 10
    DDR), EMUCLK moved by it, so the frame guard decides as on the unit). Counts the voices
    sounding in each block after the attack; NEED of them for every machine but DDRW
    (reported: its cost is the tables in DDR). Our voices done by 0.8 of the frame,
    everything finite.

    v0.38: then the sample machines in chords (step_smp_chords, on COLD: the cold init, as
    the standalone check that passed on v0.37 ran)."""
    from dnfw.perc import program as PP          # noqa: PLC0415
    if PP.RIFT:   # RIFT: no Monomachine machine; the sample machines' chords (v0.38) as before
        only = [x for x in os.environ.get("DNFW_CHORDS_ONLY", "").split(",") if x]
        sres, snums = step_smp_chords(cold if cold is not None else init, sound, machines, only=only)
        return {"ok": all(sres.values()), "checks": sres, "numbers": snums}
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))   # v0.47: FASCIA runs last and writes OURS_END
    counts, undo_counts = _count_memory()
    S = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))
    notes = (0x3C00, 0x4000, 0x4300, 0x4800)      # C, E, G, C
    res, nums = {}, {}
    only = [x for x in os.environ.get("DNFW_CHORDS_ONLY", "").split(",") if x]   # (a quicker look at some)
    try:
        for name in [n for n in MMx.NAMES if not only or n in only]:
            k = MMx.NAMES.index(name)
            typ = MMx.TYPES[k]
            b_now = {"b": 0}
            hist_of, last_hist = [None], [None]

            def cycles(r):
                return int(getattr(r, "steps_n", 0) + S * (4 * counts["L2"] + 10 * counts["DDR"]))

            def clock(r):
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + cycles(r)) & 0xFFFFFFFF)

            def at_dispatch(r):
                for x in ("L1", "L2", "DDR"):
                    counts[x] = 0
                counts["on"] = True
                counts["hist"] = {} if b_now["b"] == 12 else None    # one sustained block's DDR pages
                if b_now["b"] == 13:
                    hist_of[0] = dict(last_hist[0] or {})
                last_hist[0] = counts["hist"] if b_now["b"] == 12 else last_hist[0]

            trace = []

            def at_perc(r):
                base = (b_now["b"] + 1) * P
                if b_now["b"] <= 8:                 # the guard's view of the attack, for the numbers
                    trace.append({"b": b_now["b"], "limit": m2.word(r.state, G.LIMIT),
                                  "cost": [m2.word(r.state, G.COST_PERC + 4 * t) for t in range(4)],
                                  "skips": m2.word(r.state, G.SKIPS)})
                m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
                m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)
            hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
            hooks.update({x: clock for x in sites})

            def fb(b, typ=typ, k=k):
                b_now["b"] = b
                f = base_frame(sound, machines, t0=typ, overrides=mnm_words(k), trigger=False,
                               others={t: typ for t in range(1, 4)})
                for t in range(4):
                    for slot, w in mnm_words(k).items():
                        f.param(t, slot, w)
                    f.header(FR.NOTE, t, notes[t])
                    if b == 1:
                        f.trigger(t)
                return f.to_bytes()
            rr = run_blocks(init, fb, 24, extra_hooks=hooks)
            st = rr.get("state")
            end = mark0 = None
            if rr["ok"]:
                end, mark0 = m2.word(st.state, G.OURS_END), m2.word(st.state, G.MARK0)
            rr.pop("state", None)
            sounding = []
            for b in range(4, len(rr.get("perc", []))):
                blk = rr["perc"][b]
                sounding.append(sum(1 for t in range(4) if t in blk and V.peak(blk[t]["out"]) > 1e-4))
            fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
            over = ((end - mark0) & 0xFFFFFFFF) / P if end is not None else None
            top = sorted((hist_of[0] or {}).items(), key=lambda kv: -kv[1])[:6]
            nums[name] = {"ddr_pages_top": [(f"{pg << 12:#010x}", n) for pg, n in top],
                          "sounding_min": min(sounding) if sounding else 0,
                          "sounding_mean": round(sum(sounding) / max(len(sounding), 1), 2),
                          "our_end_over_P": over and round(over, 3)}
            print(f"    {name}: {nums[name]}", flush=True)
            want = need if name != "DPRO-DDRW" else 3      # (v0.37: DDRW skips its zero-weight level: three fit)
            flicker = any(b2 > a2 for a2, b2 in zip(sounding, sounding[1:]))    # a dropped voice back with no note
            nums[name]["flicker"] = flicker
            nums[name]["guard_attack"] = trace
            res[f"{name}: at least {want} of the chord's 4 voices sound in every block, a voice left out stays "
                f"out until its next note (no flicker), done by 0.8 of the frame, finite"] = (
                rr["ok"] and fin and over is not None and over <= 0.8 and not flicker
                and nums[name]["sounding_min"] >= want)
    finally:
        counts["hist"] = None
        undo_counts()
    # v0.38: the sample machines in chords (after the memory counters are undone: they run as
    # the standalone check did, without the cost clock)
    sres, snums = step_smp_chords(cold if cold is not None else init, sound, machines, only=only)
    res.update(sres)
    nums.update(snums)
    return {"ok": all(res.values()), "checks": res, "numbers": nums}


# v0.38: SLICE at NOTE plays slice (note - 24) mod slices (from C1). The test BEAT's 16 slices
# are its 16 steps, "K.H.SHH.K.HKS.HH" (src/dnfw/sampler/live.py): slices 0, 2, 4, 8 are kick,
# hat, snare, kick, none of them a rest
SMP_CHORD_SLICES = (0, 2, 4, 8)


def step_smp_chords(init, sound, machines, blocks=12, only=()) -> tuple[dict, dict]:
    """v0.38: sample machines in chords. Four voice slots of one sample machine at once (four
    tracks, one note each, as the DN2's allocation spreads a chord), triggered together, BLOCKS
    blocks. ONESHOT and WERP on SAMP 4 at notes C E G C; SLICE (SLCE NOTE) on BEAT, slices 0,
    2, 4, 8 by notes (24 + k) << 8. For each: every voice sounds in every block after the
    attack, the DSP equals its model (smp_exact: no output or state mismatch), everything
    finite; ONESHOT's and WERP's voices pairwise distinct (their own notes); SLICE's each equal
    to its slice played alone. -> (checks, numbers)"""
    notes = (0x3C00, 0x4000, 0x4300, 0x4800)      # C, E, G, C
    slice_notes = tuple((24 + k) << 8 for k in SMP_CHORD_SLICES)
    cases = {
        "ONESHOT": (SM.TYPE_OF["ONESHOT"], smp_words({SM.SAMP_REC: 4}), notes),
        # (RIFT v0.16: type 9 is SMEAR: its chords are the smear part's)
        "SLICE": (SM.TYPE_OF["SLICE"], smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 0}), slice_notes),
    }
    res, nums = {}, {}
    for name, (typ, words, nts) in cases.items():
        if only and name not in only:
            continue
        t0 = time.perf_counter()

        def fb(b, typ=typ, words=words, nts=nts):
            f = base_frame(sound, machines, t0=typ, overrides=words, trigger=b == 1,
                           others={t: typ for t in range(1, 4)}, trigger_others=True)
            for t in range(4):
                for slot, w in words.items():
                    f.param(t, slot, w)
                f.header(FR.NOTE, t, nts[t])
            return f.to_bytes()
        rr = run_blocks(init, fb, blocks)
        rr.pop("state", None)
        sounding = [sum(1 for t in range(4) if t in blk and V.peak(blk[t]["out"]) > 1e-4)
                    for blk in rr.get("smp", [])[3:]]
        n, om, sm = smp_exact(rr) if rr["ok"] else (0, -1, -1)
        series = [smp_series(rr, t) for t in range(4)]
        fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        all_sound = bool(sounding) and min(sounding) == 4
        nums[f"smp {name}"] = {"sounding": sounding, "model_blocks": n, "out_mismatches": om,
                               "state_mismatches": sm}
        if name == "SLICE":                 # each voice is its slice as it plays alone (two are kicks)
            alone = []
            for t in range(4):
                def fs(b, typ=typ, words=words, t=t):
                    f = base_frame(sound, machines, t0=typ, overrides=words, trigger=b == 1)
                    f.header(FR.NOTE, 0, slice_notes[t])
                    return f.to_bytes()
                r1 = run_blocks(init, fs, blocks)
                r1.pop("state", None)
                alone.append(series[t] == smp_series(r1, 0))
            nums[f"smp {name}"]["each_as_alone"] = alone
            res[f"{name} (sample, SLCE NOTE): a chord of BEAT's slices {', '.join(map(str, SMP_CHORD_SLICES))} on "
                f"four voices: all four sound in every block after the attack, each is its slice played alone, "
                f"the DSP equals its model, finite"] = bool(rr["ok"] and fin and all_sound and om == 0 and sm == 0
                                                             and all(alone))
        else:
            same = [(i, j) for i in range(4) for j in range(i + 1, 4) if series[i] == series[j]]
            nums[f"smp {name}"]["same_pairs"] = same
            res[f"{name} (sample): a four-note chord (SAMP 4, C E G C) on four voices: all four sound in every "
                f"block after the attack, the voices differ, the DSP equals its model, finite"] = bool(
                    rr["ok"] and fin and all_sound and om == 0 and sm == 0 and not same)
        nums[f"smp {name}"]["seconds"] = round(time.perf_counter() - t0)
        print(f"    smp {name}: {nums[f'smp {name}']}", flush=True)
    if not only or "SLICE" in only:
        _slice_one_voice(init, sound, machines, res, nums)
    return res, nums


def _slice_one_voice(init, sound, machines, res, nums):
    """RIFT v0.31 (the owner: SLICE "as if it lags a step behind"): SLICE, one voice a track, as the
    DT2's. Two voices of one track (TRK_ROUTE), a note on voice 0 at block 1 (slice 0) and on voice 1 at
    block 8 (slice 4): voice 0 sounds before, fades over the block after voice 1's note and is silent
    from then on; voice 1 sounds. Control: the same on two tracks, both sounding. The DSP equals its
    model throughout."""
    typ = SM.TYPE_OF["SLICE"]
    words = smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 0})
    sn = ((24 + 0) << 8, (24 + 4) << 8)
    for same in (True, False):
        def hook(r, same=same):
            m2.poke(r.state, SM.TRK_ROUTE, 0 if same else 1 << 16)

        def fb(b):
            f = base_frame(sound, machines, t0=typ, overrides=words, trigger=b == 1, others={1: typ})
            if b == 8:
                f.trigger(1)
            for t in range(2):
                for slot, w in words.items():
                    f.param(t, slot, w)
                f.header(FR.NOTE, t, sn[t])
            return f.to_bytes()
        rr = run_blocks(init, fb, 24, extra_hooks={m3.DISPATCH: hook})
        rr.pop("state", None)
        blks = rr.get("smp", [])

        def pk(t, lo, hi):
            return max((V.peak(b[t]["out"]) for b in blks[lo:hi] if t in b), default=0.0)
        n, om, sm = smp_exact(rr) if rr["ok"] else (0, -1, -1)
        c = {"mismatch_blocks": [(i, t, b[t]["out_mismatches"], b[t]["state_mismatches"]) for i, b in enumerate(blks)
                                 for t in b if b[t]["out_mismatches"] or b[t]["state_mismatches"]][:8],
             "v0_before": pk(0, 3, 8), "v0_after": pk(0, 10, 24), "v1_after": pk(1, 10, 24),
             "model_blocks": n, "out_mismatches": om, "state_mismatches": sm}
        exact = bool(rr["ok"]) and om == 0 and sm == 0
        if same:
            key = "SLICE one voice a track (v0.31): a second note on the track ends the first (faded), the second sounds; the DSP equals its model"
            ok = exact and c["v0_before"] > 1e-4 and c["v0_after"] == 0.0 and c["v1_after"] > 1e-4
        else:
            key = "SLICE one voice a track (v0.31, control): the same two notes on two tracks both sound; the DSP equals its model"
            ok = exact and c["v0_after"] > 1e-4 and c["v1_after"] > 1e-4
        nums[key[:40] + (" same" if same else " two")] = c
        print(f"    slice one voice ({'one track' if same else 'two tracks'}): {c}", flush=True)
        res[key] = ok


def _count_memory():
    """wrap every module's DM read and write: -> (counts dict, undo). Counts by region:
    L1 (the core's own), L2 (0x20000000..), DDR (0x80000000..)"""
    # RIFT v0.61 (the Stability Auditor's F72): the runner's model-compare hooks' own reads (fx.HOOKING) are not the
    # DSP's: off the clock by default in every memory-clock step (they were 13 to 46 % of a frame in `stress`). The
    # old clock, hooks counted, with MEMCLK_HOOKED=1. The hooks' accesses are counted apart in "hook" either way.
    counts = {"L1": 0, "L2": 0, "DDR": 0, "on": False, "hook": 0,
              "nohook": not os.environ.get("MEMCLK_HOOKED")}

    import sys as _s0
    conc = _s0.modules["sharc_core.memory"]._concrete_address

    def region(a):
        a = conc(a)
        if a is None:
            return None
        cs_ = counts.get("csim")                # F160 (the Stability Auditor's model of the data cache): line fills, not accesses
        if cs_ is not None and (a >= 0x80000000 or 0x20000000 <= a < 0x20200000):
            cs_(a)
        mh = counts.get("mhist")                # v0.40: L2 / DDR accesses by the PC making them (rprof RPROF_HIST)
        if mh is not None and (a >= 0x80000000 or 0x20000000 <= a < 0x20200000):
            key = (fx.LASTPC, "DDR" if a >= 0x80000000 else "L2")
            mh[key] = mh.get(key, 0) + 1
        if a >= 0x80000000:
            h = counts.get("hist")              # v0.36: where in DDR, by 4 KB page, when asked
            if h is not None:
                h[a >> 12] = h.get(a >> 12, 0) + 1
            return "DDR"
        if 0x20000000 <= a < 0x20200000:
            h = counts.get("hist2")
            if h is not None:
                h[a >> 8] = h.get(a >> 8, 0) + 1
            return "L2"
        return "L1"
    import sys as _s
    orig_r, orig_w = fx._dm_read, fx._dm_write

    def rd(state, address, width, *a, **k):
        if counts["on"] and fx.HOOKING:
            counts["hook"] += 1
        if counts["on"] and not (counts.get("nohook") and fx.HOOKING):
            g = region(address)
            if g:
                counts[g] += 1
        return orig_r(state, address, width, *a, **k)

    def wr(state, address, width, value):
        if counts["on"] and fx.HOOKING:
            counts["hook"] += 1
        if counts["on"] and not (counts.get("nohook") and fx.HOOKING):
            g = region(address)
            if g:
                counts[g] += 1
        return orig_w(state, address, width, value)
    patched = []
    for m in list(_s.modules.values()):
        for name, new in (("_dm_read", rd), ("_dm_write", wr)):
            if getattr(m, name, None) in (orig_r, orig_w) and getattr(m, name) is (orig_r if name == "_dm_read" else orig_w):
                patched.append((m, name, getattr(m, name)))
                setattr(m, name, new)

    def undo():
        for m, name, f in patched:
            setattr(m, name, f)
    return counts, undo


def step_cost(init, sound, machines) -> dict:
    """v0.33: what each machine costs the DSP, one voice sounding: instructions of our code a
    block, and its memory accesses by region (on the unit an L2 access costs several times an
    instruction, a DDR one about ten: complex-ping's measurements). Six blocks after the note,
    less a run with nothing sounding. Written to the report; docs/dsp-cost.md reads it."""
    from dnfw.mnm import machines as MMx
    counts, undo = _count_memory()
    rows = {}

    def measure(name, fb):
        ins = {}

        def at_perc(r):
            ins["a"] = r.steps_n
            counts["on"] = True

        def at_ping(r):
            ins.setdefault("sum", 0)
            ins["sum"] += r.steps_n - ins.get("a", r.steps_n)
            counts["on"] = False
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        rr = run_blocks(init, fb, 8, extra_hooks={dsp.PERC_SW: at_perc, dsp.PING_SW: at_ping})
        n = 8
        rows[name] = {"ok": rr["ok"], "instructions": ins.get("sum", 0) // n,
                      **{k: counts[k] // n for k in ("L1", "L2", "DDR")}}

    # v0.34 (docs/timing-model.md): the whole block too, nothing sounding -- the stock's
    # unpack, its machines' standing work, the mix -- to calibrate the cost clock against
    # the unit: its silent frame takes about 416,000 cycles (reply word 0, docs/sharc-load.md),
    # 62 % of the 666,667. cycles = instructions + S x (4 L2 + 10 DDR) solved for S
    whole = {}

    def whole_block(name, fb):
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        counts["on"] = True
        rr = run_blocks(init, fb, 4)
        counts["on"] = False
        whole[name] = {"instructions": rr.get("instructions", 0) // 4, **{k: counts[k] // 4 for k in ("L1", "L2", "DDR")}}
    try:
        whole_block("silent", lambda b: base_frame(sound, machines, trigger=False).to_bytes())
        whole_block("fm_tone_note", lambda b: base_frame(sound, machines, t0=0, trigger=b == 1).to_bytes())
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        measure("(nothing)", lambda b: base_frame(sound, machines, trigger=False).to_bytes())
        # v0.43: DNFW_COST_ONLY=mnm measures the Monomachine machines alone (the whole run is 2 h)
        only = os.environ.get("DNFW_COST_ONLY", "")
        for k, name in enumerate(PM.NAMES if only != "mnm" else ()):
            measure(name, (lambda k: lambda b: base_frame(sound, machines, overrides=perc_words(k), trigger=b == 1).to_bytes())(k))
        for k, name in enumerate(MMx.NAMES):
            def fb(b, k=k):
                f = base_frame(sound, machines, t0=MMx.TYPES[k], trigger=b == 1)
                for slot, w in mnm_words(k).items():
                    f.param(0, slot, w)
                return f.to_bytes()
            measure(name, fb)
        for name in (("ONESHOT", "STRETCH", "REPITCH", "GRID", "SLICE") if only != "mnm" else ()):   # (RIFT v0.16: no WERP)
            measure(name, (lambda ty: lambda b: base_frame(sound, machines, t0=ty, trigger=b == 1,
                                                          overrides=smp_words({SM.SAMP_REC: 4})).to_bytes())(SM.TYPE_OF[name]))
    finally:
        undo()
    base = rows["(nothing)"]
    table = {k: {"instructions": v["instructions"] - base["instructions"], "L1": v["L1"] - base["L1"],
                 "L2": v["L2"] - base["L2"], "DDR": v["DDR"] - base["DDR"],
                 "estimate": (v["instructions"] - base["instructions"]) + 4 * (v["L2"] - base["L2"])
                 + 10 * (v["DDR"] - base["DDR"]), "ok": v["ok"]} for k, v in rows.items() if k != "(nothing)"}
    ok = all(v["ok"] for v in rows.values())
    sil = whole.get("silent", {})
    mem = 4 * sil.get("L2", 0) + 10 * sil.get("DDR", 0)
    scale = round((416_000 - sil.get("instructions", 0)) / mem, 3) if mem else None
    return {"ok": ok, "checks": {"every machine measured (every block returned)": ok},
            "numbers": {"per_voice_block": table, "nothing": base, "whole_block": whole,
                        "unit_silent_cycles": 416_000, "memory_weight_scale": scale}}


def step_garbage(init, sound, machines) -> dict:
    """v0.33 (the freeze and silence reports; complex-ping: power-on memory holds garbage, NaN
    common, and one NaN in a feedback state silences the unit): every Machinedrum and
    Monomachine machine started on voice state that is not what a previous note left -- the
    sixteen 1 KB voice slots in L2 and the Monomachine's shared scratch (keys, costs, the
    voice order) filled with 0xFFFFFFFF (NaN) or random words before the first block. Each
    run must return every block (no halt, no stray jump), the machine's track must be
    finite from the note's block on, and PERC's bit-exact to its model (which reads the same
    memory at entry)."""
    import random as _r
    from dnfw.mnm import machines as MMx
    fills = {"nan": lambda k: 0xFFFFFFFF, "random": (lambda g: lambda k: g.getrandbits(32))(_r.Random(33))}
    spans = [(dsp.MD_STATE_L2, 16 * 1024), (dsp.MNM_SCRATCH_L2, dsp.MNM_SCRATCH_BYTES),
             (dsp.MNM_RENDER_DM, dsp.MNM_RENDER_BYTES)]          # v0.43: the render scratch in L1
    res, bad = {}, []

    def filled(fill):
        done = {"n": 0}

        def poke(r):
            if done["n"]:
                return
            done["n"] = 1
            for a, n in spans:
                for k in range(0, n, 4):
                    m2.poke(r.state, a + k, fill(k))
        return {dsp.PERC_SW: poke}

    def finite_from(rr, t, b0=1):
        return rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"][b0:] for x in blk[t])
    for fname, fill in fills.items():
        for g in range((PM.N + 7) // 8):         # the Machinedrum machines, eight tracks a run
            n_g = min(8, PM.N - 8 * g)

            def fb(b, g=g, n_g=n_g):
                f = base_frame(sound, machines, overrides=perc_words(8 * g), trigger=b == 1,
                               others={t: 5 for t in range(1, n_g)}, trigger_others=True)
                for t in range(1, n_g):
                    for slot, w in perc_words(8 * g + t).items():
                        f.param(t, slot, w)
                return f.to_bytes()
            rr = run_blocks(init, fb, 6, extra_hooks=filled(fill))
            ok = rr["ok"] and all(finite_from(rr, t) for t in range(n_g)) and perc_exact(rr)[1:] == (0, 0)
            res[f"{fname}_md{g}"] = {"ok": ok, "halt": rr.get("halt")}
            if not ok:
                bad.append(f"{fname}_md{g}")
        for k, name in enumerate(MMx.NAMES):    # each Monomachine machine, beside a PERC voice
            def fb(b, k=k):
                f = base_frame(sound, machines, t0=MMx.TYPES[k], trigger=b == 1, others={1: 5}, trigger_others=True)
                for slot, w in mnm_words(k).items():
                    f.param(0, slot, w)
                for slot, w in perc_words(0).items():
                    f.param(1, slot, w)
                return f.to_bytes()
            rr = run_blocks(init, fb, 6, extra_hooks=filled(fill))
            ok = rr["ok"] and finite_from(rr, 0) and finite_from(rr, 1)
            res[f"{fname}_{name}"] = {"ok": ok, "halt": rr.get("halt")}
            if not ok:
                bad.append(f"{fname}_{name}")
        print(f"    garbage {fname}: {len([k for k in res if k.startswith(fname)])} runs", flush=True)
    checks = {"every Machinedrum and Monomachine machine, started on NaN or random voice state and "
              "scratch: every block returns, its track finite, PERC bit-exact": not bad}
    return {"ok": not bad, "checks": checks, "numbers": {"failing": bad, "runs": res}}


def step_wipe(init, sound, machines) -> dict:
    """v0.34 (the owner's O13: P-I machines silent on the same voices every time; the cause:
    v0.33's output guard stored its loop counter instead of zeros when it wiped a voice, so
    a voice that once went non-finite never reset). For PI-BD and PI-RS on track 0: a note on
    block 1; from block 4 the voice's P-I delay lines are all NaN (as poisoned memory on the
    unit); the guard must wipe the voice once (BLOWN_COUNT 1, its slot and type recorded,
    WHERE naming the delay lines), the tainted block must be silent, the voice's state must
    be all zeros after that block, and a new note on block 8 must sound, finite, with no
    second wipe. PERC bit-exact to its model throughout (the model, like the core, carries a
    NaN input through every float operation)."""
    from dnfw.perc import guard as G
    from dnfw.md import core as MDK
    res, bad = {}, []
    for name in ("PI-BD", "PI-RS"):
        k = PM.NAMES.index(name)
        done = {"poked": 0, "state_after": None}

        def at_dispatch(r, done=done):
            # block 4's dispatch, before PERC's entry (where run_blocks runs the model on the
            # DSP's memory, so the model sees the poison too): the delay lines all NaN
            done["blocks"] = done.get("blocks", 0) + 1
            if done["blocks"] == 5 and not done["poked"]:
                done["poked"] = 1
                base = dsp.MD_DELAY_DDR
                for j in range(MDK.PI_DELAY_WORDS):
                    m2.poke(r.state, base + 4 * j, 0xFFC00000)

        def at_perc(r, done=done):
            # block 5's entry: the state the wipe left, and the record
            if done.get("blocks") == 6:
                done["state_after"] = [m2.word(r.state, dsp.PERC_STATE_DM + 4 * j) for j in range(32)]
                done["count_after"] = m2.word(r.state, G.BLOWN_COUNT)
                done["info"] = m2.word(r.state, G.BLOWN_INFO)
                done["where"] = m2.word(r.state, G.BLOWN_WHERE)
                done["word"] = m2.word(r.state, G.BLOWN_WORD)

        def fb(b, k=k):
            return base_frame(sound, machines, overrides=perc_words(k), trigger=b in (1, 8)).to_bytes()
        rr = run_blocks(init, fb, 12, extra_hooks={m3.DISPATCH: at_dispatch, dsp.PERC_SW: at_perc})
        st = rr.get("state")
        count_end = m2.word(st.state, G.BLOWN_COUNT) if rr["ok"] else None
        mask = m2.word(st.state, G.BLOWN_MASK) if rr["ok"] else None
        rr.pop("state", None)
        # PERC's own output for track 0 (what the guard left), not the buffer after the stock chain
        outs = [blk[0]["out"] if 0 in blk else [] for blk in rr["perc"]] if rr["ok"] else []
        peak = lambda b0, b1: max((abs(x) for blk in outs[b0:b1] for x in blk), default=0.0)   # noqa: E731
        tainted_silent = rr["ok"] and len(outs[4]) == 32 and all(x == 0.0 for x in outs[4])
        after = rr["ok"] and all(math.isfinite(x) for blk in outs[5:] for x in blk)
        checks = {
            "the note sounds before the poison (blocks 1..3)": rr["ok"] and peak(1, 4) > 0.01,
            "the poisoned block is silent (block 4)": tainted_silent,
            "the guard wiped the voice once, at that block": done.get("count_after") == 1 and count_end == 1,
            # (BLOWN_MASK is sent and cleared by the link's idle packet every block: the
            # ColdFire's copy is checked in test_perc_live and the link's unit test)
            "the record: slot 0, this machine, the delay lines, the NaN": done.get("info") == k << 8
                and done.get("where") == G.WHERE_DELAY and done.get("word") == 0xFFC00000,
            "the voice's state is all zeros after the wipe": done.get("state_after") is not None
                and all(w == 0 for w in done["state_after"]),
            "the new note sounds (blocks 8..11), finite": rr["ok"] and peak(8, 12) > 0.01 and after,
            "PERC bit-exact to its model": rr["ok"] and perc_exact(rr)[1:] == (0, 0),
        }
        res[name] = {"ok": all(checks.values()), "checks": checks, "halt": rr.get("halt"),
                     "debug": {"done": {k: v for k, v in done.items() if k != "state_after"}, "state_after": done.get("state_after"),
                               "count_end": count_end, "mask": mask, "peaks": [peak(b, b + 1) for b in range(12)],
                               "perc": perc_exact(rr) if rr["ok"] else None,
                               "mism": [(b, {t: (v["out_mismatches"], v["state_mismatches"]) for t, v in blk.items()}) for b, blk in enumerate(rr.get("perc", []))]}}
        if not res[name]["ok"]:
            bad.append(name)
        print(f"    wipe {name}: {'ok' if res[name]['ok'] else 'FAIL'}", flush=True)
    checks = {f"{name}: {c}": v for name, r in res.items() for c, v in r["checks"].items()}
    return {"ok": not bad, "checks": checks, "numbers": {"failing": bad, "runs": res}}


# -- step 3b: the sample machines (v0.13, docs/sampler.md) ----------------------------------------

def smp_words(values: dict | None = None) -> dict:
    """frame slot -> word for a sample machine: SL.Harness.defaults() plus VALUES
    {record: knob value 0..top}"""
    v = {SM.TUNE_REC: 60, SM.PLAY_REC: 127, SM.SAMP_REC: 1, SM.LEV_REC: SM.LEV_UNITY,
         SM.STRT_REC: 0, SM.LEN_REC: 127, SM.LOOP_REC: 0, SM.SLEN_REC: 0, **(values or {})}
    out = {}
    for rec, x in v.items():
        slot, lo, top = SM.RECORDS[rec]
        out[slot] = (min(top, max(0, x)) + lo) << 8
    return out


def smp_series(run, t) -> list[float]:
    return [x for blk in run["smp"] if t in blk for x in blk[t]["out"]]


def smp_exact(run) -> tuple[int, int, int]:
    n = o = st = 0
    for blk in run["smp"]:
        for v in blk.values():
            n += 1
            o += v["out_mismatches"]
            st += v["state_mismatches"]
    exact_note("smp", run["smp"], n)
    return n, o, st


def step_slicestatic(init, sound, machines, blocks) -> dict:
    """A tester's report (v0.42): a SLICE track playing; SAMP scrolled onto an EMPTY slot at the
    moment a trig plays -> a blast of static. Track 0 SLICE on SAMP 4 (BEAT, loaded), a note on
    block 1; at block K another note, with SAMP an empty slot (90) from block K - 1, K or K + 1.
    Also the same on ONESHOT. Every block's output must stay finite and no louder than the
    sample itself; the blocks after the empty slot's note silent."""
    SLC, ONE = SM.TYPE_OF["SLICE"], SM.TYPE_OF["ONESHOT"]
    K = 5

    def frames(t0, at, slot=90, extra=None):
        def fb(b):
            w = smp_words({SM.SAMP_REC: slot if b >= at else 4, SM.SLICE_REC: 6, **(extra or {})})
            return base_frame(sound, machines, t0=t0, overrides=w, trigger=b in (1, K)).to_bytes()
        return fb
    runs = {}
    for t0, nm in ((SLC, "slice"), (ONE, "one")):
        for at in (K - 1, K, K + 1):
            runs[f"{nm}_at{at - K:+d}"] = run_blocks(init, frames(t0, at), blocks)
        runs[f"{nm}_ref"] = run_blocks(init, frames(t0, 10 ** 6), blocks)   # never empty
    peaks = {k: [round(max((abs(x) for x in blk[0]["out"]), default=0.0), 3) if 0 in blk else None
                 for blk in r["smp"]] for k, r in runs.items() if r["ok"]}
    ref = {nm: max(peaks[f"{nm}_ref"][:K]) for nm in ("slice", "one")}
    checks = {
        "every run ran": all(r["ok"] for r in runs.values()),
        "nothing non-finite anywhere": all(math.isfinite(x) for r in runs.values() for blk in r["smp"]
                                           for v in blk.values() for x in v["out"]),
        "with SAMP on an empty slot a block before or at the note: the old note fades over the note's "
        "block, no louder than the sample itself, then silence; a block after it: the note keeps the "
        "sample it latched (as the reference run)":
            all(max(peaks[k][K - 1:K + 1]) <= ref[nm] * 1.001 and max(peaks[k][K + 1:]) == 0.0
                for nm in ("slice", "one") for k in (f"{nm}_at-1", f"{nm}_at+0"))
            and all(peaks[f"{nm}_at+1"] == peaks[f"{nm}_ref"] for nm in ("slice", "one")),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"peaks": peaks, "ref": ref}, "runs": runs}


def step_smp(init, sound, machines, blocks) -> dict:
    def rb(*args, **kw):                # a run without its final DSP memory: 12 runs, held at once
        r = run_blocks(*args, **kw)
        r.pop("state", None)
        return r

    ONE, GRID, WERP = SM.TYPE_OF["ONESHOT"], SM.TYPE_OF["GRID"], SM.TYPE_OF["WERP"]

    def frames(t0, words, others=None, other_words=None, trig=(1,), note=0x3C00):
        def fb(b):
            f = base_frame(sound, machines, t0=t0, overrides=words, note=note, trigger=b in trig,
                           others=others, trigger_others=True)
            for t, ws in (other_words or {}).items():
                for slot, w in ws.items():
                    f.param(t, slot, w)
            return f.to_bytes()
        return fb

    runs = {}
    t0 = time.perf_counter()
    runs["kick"] = rb(init, frames(ONE, smp_words()), blocks)
    runs["kick_up"] = rb(init, frames(ONE, smp_words({SM.TUNE_REC: 72})), blocks)
    # v0.51 (a tester: TUNE played whole semitones, -0.01 a semitone down, 0.5 as 0): TUNE's word with
    # a fraction, +0.50 (0x4080) and -0.01 (0x3ffd): the rate is 2^(word's semitones / 12)
    tslot = SM.RECORDS[SM.TUNE_REC][0]
    runs["kick_half"] = rb(init, frames(ONE, {**smp_words(), tslot: 0x4080}), blocks)
    runs["kick_hair"] = rb(init, frames(ONE, {**smp_words(), tslot: 0x3FFD}), blocks)
    # four sample voices, PERC and a machine with no renderer side by side: track 0 the
    # snare reversed, 1 GRID slicing BEAT, 2 PERC TRX-SD, 3 WERP (silent), 4 the hat
    # looping forward, 5 FM Tone
    sd = PM.NAMES.index("TRX-SD")
    runs["mixed"] = rb(init, frames(
        ONE, smp_words({SM.SAMP_REC: 2, SM.PLAY_REC: 0}),
        others={1: GRID, 2: 5, 3: WERP, 4: ONE, 5: 0},      # (3: WERP, on its defaults)
        other_words={1: smp_words({SM.SAMP_REC: 4, SM.GRID_REC: 48, SM.SLICE_REC: 40}),
                     2: perc_words(sd), 3: smp_words(),
                     4: smp_words({SM.SAMP_REC: 3, SM.PLAY_REC: 80, SM.LOOP_REC: 20})}), blocks)
    # v0.15, the time machines at 140 BPM: track 0 WERP on BEAT (1/8 bar, 64 segments,
    # FWD LOOP segments), 1 STRETCH on KICK (1/8 bar), 2 REPITCH on SNARE (1/4 bar)
    STR, REP = SM.TYPE_OF["STRETCH"], SM.TYPE_OF["REPITCH"]

    def timed(b):
        f = base_frame(sound, machines, t0=STR, trigger=b == 1, others={1: STR, 2: REP},   # RIFT v0.16: STRETCH in WERP's place
                       trigger_others=True,
                       overrides=smp_words({SM.SAMP_REC: 4, SM.BARS_REC: 0}))
        for t, ws in ((1, smp_words({SM.SAMP_REC: 1, SM.BARS_REC: 0})),
                      (2, smp_words({SM.SAMP_REC: 2, SM.BARS_REC: 13}))):
            for slot, w in ws.items():
                f.param(t, slot, w)
        f.put(SP.TEMPO_OFFSET, 140 * 120)
        return f.to_bytes()
    runs["timed"] = rb(init, timed, blocks)
    # v0.14: CFAD, a short forward loop on the hat, with and without the crossfade
    loopw = {SM.SAMP_REC: 3, SM.PLAY_REC: 80, SM.LOOP_REC: 5, SM.LEN_REC: 10}
    runs["cfad"] = rb(init, frames(ONE, smp_words(loopw | {SM.CFAD_REC: 100})), blocks)
    runs["nocfad"] = rb(init, frames(ONE, smp_words(loopw)), blocks)
    runs["off"] = rb(init, frames(ONE, smp_words({SM.SAMP_REC: 0})), blocks)
    runs["empty_slot"] = rb(init, frames(ONE, smp_words({SM.SAMP_REC: 90})), blocks)
    runs["silent"] = rb(init, frames(ONE, smp_words(), trig=()), blocks)
    # v0.45: FASCIA (type 18) on track 1 beside ONESHOT on track 0, both triggered, its 24
    # controls at its defaults (and the zero ones at mid): smp.asm leaves it alone (a type-18 slot
    # is not a sample machine), and FASCIA's own program renders it (dnfw.fascia.program)
    from dnfw.fascia import machines as FSx    # noqa: PLC0415
    fsw = {FSx.OWN_SLOTS[c][1]: FSx.default_words()[c] or 0x4000 for c in FSx.CONTROLS}
    runs["fascia"] = rb(init, frames(ONE, smp_words(), others={1: FSx.TYPE}, other_words={1: fsw}), blocks)
    # RIFT v0.45 (the v0.44 review's T-C1): the sample voices wait for the link's tables (READY's magic): READY cleared
    # at PERC's entry for the first 8 blocks, ONESHOT triggered at block 1 and again at 9. Not in `runs` (its model is
    # the voice alone, not the wait): the DSP's buffers are read directly. Its control: the same frames with READY left
    # as the runner sets it (the kick run, which sounds from its first trig)
    nr_b = {"b": 0}

    def nr_fb(b):
        nr_b["b"] = b
        return frames(ONE, smp_words(), trig=(1, 9))(b)

    def nr_hook(r):
        if nr_b["b"] < 8:
            m2.poke(r.state, dsp.LINK_READY_DDR, 0)
        else:
            m2.poke(r.state, dsp.LINK_READY_DDR, SM.TABLE_MAGIC)
    notready = rb(init, nr_fb, 14, extra_hooks={dsp.PERC_SW: nr_hook})

    # v0.33: an entry that does not lie in the pool (half-written, stale, garbage) plays as
    # an empty slot: the hat's (SAMP 3) entry overwritten each block at PERC's entry, before
    # the sample machines (and their model) read it
    def bad_entry(base, frames_, fmt):
        def poke(r):
            ent = dsp.SMP_POOL_DDR + 8 + 16 * 2
            for k, w in enumerate((base, frames_, 48000, fmt)):
                m2.poke(r.state, ent + 4 * k, w & 0xFFFFFFFF)
        return {dsp.PERC_SW: poke}              # (before the machines' model reads it at SMP_SW)
    hat = smp_words({SM.SAMP_REC: 3})
    for name, args in (("bad_below", (0x80000000, 48000, 1)), ("bad_above", (dsp.SMP_POOL_DDR + SM.POOL_BYTES, 4800, 1)),
                       ("bad_long", (dsp.SMP_POOL_DDR + 0x1000, 0x7FFFFFFF, 1)),
                       ("bad_end", (dsp.SMP_POOL_DDR + SM.POOL_BYTES - 0x100, 4800, 1)),
                       ("bad_fmt", (dsp.SMP_POOL_DDR + 0x1000, 4800, 7)), ("bad_zero", (dsp.SMP_POOL_DDR + 0x1000, 0, 1))):
        runs[name] = rb(init, frames(ONE, hat), blocks, extra_hooks=bad_entry(*args))
    # (and on a SLICE track, with the bad entry claiming slices: none is read; the review's case)
    runs["bad_slices"] = rb(init, frames(SM.TYPE_OF["SLICE"], smp_words({SM.SAMP_REC: 3, SM.SLICE_REC: 6})), blocks,
                            extra_hooks=bad_entry(0x80000000, 48000, 1 | 8 << 8))
    runs["retrig"] = rb(init, frames(ONE, smp_words(), trig=(1, RETRIG)), blocks)
    runs["tops"] = rb(init, frames(GRID, smp_words({r: 127 for r in SM.RECORDS})), blocks)
    # v0.19, SLICE on BEAT's own sixteen slices: slice 3 and the next; NOTE, C1 + 5 (the sixth)
    SLC = SM.TYPE_OF["SLICE"]
    runs["slice"] = rb(init, frames(SLC, smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 6, SM.SLEN_REC: 2})), blocks)
    runs["slice_note"] = rb(init, frames(SLC, smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 0}),
                                         note=(24 + 5) << 8), blocks)
    runs["bottoms"] = rb(init, frames(ONE, smp_words({r: 0 for r in SM.RECORDS} | {SM.SAMP_REC: 1,
                                                                                       SM.LEV_REC: 100})), blocks)
    print(f"    sample machines: {round(time.perf_counter() - t0)} s", flush=True)
    ok_runs = all(r["ok"] for r in runs.values())
    exact = {k: smp_exact(r) for k, r in runs.items() if r["ok"]}
    mx = runs["mixed"]
    kick = smp_series(runs["kick"], 0)
    up = smp_series(runs["kick_up"], 0)
    # v0.18: the kick as the DSP played it against the DT2's own reader (the bit-exact model
    # of its code, outside the repository: ../dt2s117/research/tools/models_reader.py), times
    # LEV's make-up gain; 0.25 frames a 96 kHz sample
    kick_err = 1.0
    dt2_models = ROOT.parent / "dt2s117" / "research" / "tools"
    if (dt2_models / "models_reader.py").is_file():
        sys.path.insert(0, str(dt2_models))
        import models_reader as MR
        pcm = [max(-32768, min(32767, round(x * 32768))) for x in SL.test_samples()[0]]
        mv = MR.Voice(pcm, 0, 0, len(pcm) << 31, 1 << 29, 0)
        g = struct.unpack("<f", SP.tables_bytes()[-4:])[0]
        exp = []
        for _ in range(len(kick) // BLOCK - 1):
            exp += [g * float(x) for x in MR.read_block(mv, MR.load_polyphase())]
        kick_err = max((abs(a - b) for a, b in zip(kick[BLOCK:], exp)), default=1.0)
    werp_buf = [x for blk in mx["buffers"][1:] for x in blk[3]] if mx["ok"] else []
    rev = smp_series(mx, 0) if mx["ok"] else []
    rev_grows = len(rev) >= 4 * BLOCK and V.rms(rev[-2 * BLOCK:]) > V.rms(rev[BLOCK:3 * BLOCK])
    off = smp_series(runs["off"], 0)
    empty = smp_series(runs["empty_slot"], 0)
    silent = smp_series(runs["silent"], 0)
    rt, one = smp_series(runs["retrig"], 0), kick
    n = {"smp_exact_voice_blocks_out_state_mismatches": exact,
         "peaks_mixed": {t: V.peak(smp_series(mx, t)) for t in (0, 1, 4)} if mx["ok"] else None,
         "kick_vs_sample_max_err": kick_err,
         "zero_crossings_kick_kick_up": (zero_crossings(kick), zero_crossings(up)),
         "smp_entries_kick": runs["kick"].get("smp_entries"),
         "perc_in_mixed": perc_exact(mx) if mx["ok"] else None,
         "werp_peak": V.peak(werp_buf) if werp_buf else None,
         "timed_peaks": [V.peak(smp_series(runs["timed"], t)) for t in (0, 1, 2)] if runs["timed"]["ok"] else None,
         "model_steps_per_block": {k: max((v["model_steps"] for blk in r["smp"] for v in blk.values()), default=0)
                                   for k, r in runs.items() if r["ok"]},
         "instructions_per_block_mixed": round(mx.get("instructions", 0) / max(blocks, 1)),
         "halts": {k: r.get("halt") for k, r in runs.items() if not r["ok"]}}
    def rate_of(run, ref):
        """the rate a render plays its sample at, against the same sample at rate 1 (ref): the r
        whose resampling of ref best matches it, 0.9..1.1 in steps of 1/20000"""
        a, b = smp_series(run, 0), smp_series(ref, 0)
        sa = next((i for i, v in enumerate(a) if v != 0.0), None)     # each from its note's start
        sb = next((i for i, v in enumerate(b) if v != 0.0), None)
        if sa is None or sb is None:
            return None
        n = min(len(a) - sa, len(b) - sb) * 9 // 10
        if n < 128:                             # (8 blocks: about 200 samples from the note)
            return None
        best = (None, float("inf"))
        for k in range(-2000, 2001):
            r = 1.0 + k / 20000.0
            e = 0.0
            for i in range(4, n, 3):
                x = sb + i * r
                m = int(x)
                if m + 1 >= len(b):
                    e = float("inf")
                    break
                d = a[sa + i] - (b[m] + (b[m + 1] - b[m]) * (x - m))
                e += d * d
            if e < best[1]:
                best = (r, e)
        return best[0]
    fine_rates = [(rate_of(runs["kick_half"], runs["kick"]), 2 ** (0.5 / 12)),
                  (rate_of(runs["kick_hair"], runs["kick"]), 2 ** (-3 / 256 / 12))] \
        if runs["kick"]["ok"] and runs["kick_half"]["ok"] and runs["kick_hair"]["ok"] else [(None, 1.0)]
    n["fine_rates"] = [[r, w] for r, w in fine_rates]
    checks = {
        "every run returns every block": ok_runs,
        "the sample machines are entered from PERC's tail, once a block": runs["kick"].get("smp_entries") == blocks,
        "every rendered sample track's buffer and state, every block of every run, are bit-exact to "
        "dnfw.sampler.program run on the DSP's memory at its entry":
            ok_runs and all(v[0] > 0 and v[1] == 0 and v[2] == 0 for v in exact.values()),
        "v0.18: ONESHOT plays KICK from the pool as the DT2's reader does (max error < 2^-13)": kick_err < 2.0 ** -13,
        "TUNE +12 is higher (more zero crossings)": zero_crossings(up) > zero_crossings(kick) > 0,
        "v0.51: TUNE's fraction reaches the rate: +0.50 plays at 2^(0.5/12), -0.01 at 2^(-3/256/12) "
        "(each within 0.1 %; v0.50 played 1 and 2^(-1/12))":
            all(r is not None and abs(r - w) < 0.001 * w for r, w in fine_rates),
        "in the mixed run, GRID's slice and the looping hat sound (peak > 0.05); the reversed "
        "snare, which starts at its quiet end, sounds (> 0.01) and grows":
            bool(n["peaks_mixed"]) and n["peaks_mixed"][1] > 0.05 and n["peaks_mixed"][4] > 0.05
            and n["peaks_mixed"][0] > 0.01 and rev_grows,
        **({"RIFT: PERC's type beside them (read as FM Tone: no PERC engine) leaves the mixed run whole "
            "(its sample tracks bit-exact, above)": mx["ok"]}
           if _rift_on() else
           {"PERC beside them is bit-exact to its model and sounds":
            mx["ok"] and perc_exact(mx)[0] > 0 and perc_exact(mx)[1:] == (0, 0)
            and V.peak(perc_series(mx, 2)) > 0.05}),
        "v0.15: STRETCH (twice) and REPITCH at 140 BPM sound (peak > 0.05), bit-exact (above) (RIFT v0.16: no WERP)":
            runs["timed"]["ok"] and all(V.peak(smp_series(runs["timed"], t)) > 0.05 for t in (0, 1, 2)),
        "v0.18: CFAD is gone (the DT2's ONESHOT has no such control): its record changes nothing; the loop sounds":
            runs["cfad"]["ok"] and runs["nocfad"]["ok"]
            and V.peak(smp_series(runs["cfad"], 0)) > 0.01
            and smp_series(runs["cfad"], 0) == smp_series(runs["nocfad"], 0),
        "v0.19: SLICE plays BEAT's own slices, by SLCE and by the note (peak > 0.05; bit-exact above)":
            all(runs[k]["ok"] and V.peak(smp_series(runs[k], 0)) > 0.05 for k in ("slice", "slice_note")),
        "v0.33: an entry outside the pool (below, above, too long, past its end, an unknown format, no "
        "frames) plays as an empty slot: silent, finite, bit-exact (above)":
            all(runs[k]["ok"] and all(x == 0.0 for x in smp_series(runs[k], 0))
                for k in ("bad_below", "bad_above", "bad_long", "bad_end", "bad_fmt", "bad_zero", "bad_slices")),
        "SAMP 0 (OFF), an empty slot and no trigger are silent":
            all(s and all(x == 0.0 for x in s) for s in (off, empty, silent)),
        "v0.45: a FASCIA voice (type 18, triggered, its controls set) beside ONESHOT: FASCIA's buffer is "
        "FASCIA's program's (bit-exact to its model every block), ONESHOT sounds and is bit-exact":
            runs["fascia"]["ok"] and len(runs["fascia"]["fsc"]) > 0
            and fsc_exact(runs["fascia"])[0] == len(runs["fascia"]["fsc"])
            and fsc_exact(runs["fascia"])[1:] == (0, 0)
            and smp_exact(runs["fascia"])[1:] == (0, 0)
            and V.peak(smp_series(runs["fascia"], 0)) > 0.05,
        "v0.45 (the v0.44 review's T-C1): until READY's magic a sample track is silent and its voice off, even "
        "triggered; with READY the next trig plays (the control: the same trig with READY set sounds at once)":
            notready["ok"] and all(abs(x) < 1e-12 for blk in notready["buffers"][:9] for x in blk[0])
            and max(abs(x) for blk in notready["buffers"][10:] for x in blk[0]) > 0.005   # (the track's buffer after its amp:
            and max(abs(x) for blk in runs["kick"]["buffers"][2:9] for x in blk[0]) > 0.005,   # the kick peaks near 0.04 there)
        "a second note restarts the sample": bool(rt) and rt[:BLOCK * RETRIG] == one[:BLOCK * RETRIG]
            and rt[BLOCK * RETRIG:] != one[BLOCK * RETRIG:],
        "nothing non-finite or above 4.0 in any sample buffer":
            ok_runs and all(math.isfinite(x) and abs(x) <= 4.0 for r in runs.values() for blk in r["smp"]
                            for v in blk.values() for x in v["out"]),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": n, "runs": runs}


# -- step 3c: the sample link and the stock voices (v0.20, docs/sampler.md) ---------------------

def step_link(snap, m2mach, m5, stock, sound, machines, blocks) -> dict:
    """v0.20: the sample link's traffic leaves the stock voices alone. v0.14..v0.19 put
    packets in the frame's words 2650..2681, the DSP's per-track routing: WaveTone and FM
    buzzed after a sample track was used (the owner's report on v0.19). Now everything,
    commands too, comes over the TDM link (slots 8..15). Two runs on our image, track 0 a
    ONESHOT and WaveTone, FM Tone, FM Drum, Swarmer on tracks 1..4, all triggered: one with
    a packet every block (pool words, then MONITOR, VERIFY, ARM, STOP commands, each sent
    as the ColdFire sends them, several blocks running), one with stock's zeros in those
    slots; and the same tracks on the stock image. Tracks 1..15 must be bit-identical in
    all three; the frame's routing words are stock's in every frame (the runner's frame
    builder writes them as stock's does: nothing of ours touches them)."""
    import random
    rnd = random.Random(20)
    n = max(blocks, 16)
    ONE = SM.TYPE_OF["ONESHOT"]
    others = {1: 1, 2: 0, 3: 2, 4: 3}
    base_w = (SM.DATA_OFFSET + 0x30000) // 4
    cmds = {4: (1, SM.CMD_MONITOR, 0, 0, 1000, 0), 8: (2, SM.CMD_VERIFY, base_w, 124 * 3, 0, 0),
            11: (3, SM.CMD_ARM, 1, 0, 32000, (2 << 24) | 2000), 14: (4, SM.CMD_STOP, 1, 0, 0, 0)}

    def traffic(r, b):
        pg = (m2.word(r.state, SM.TDM_PAGE) or 0) & 1
        rx = SM.TDM_RX + (pg << 11) + 32
        live = [c for k, c in cmds.items() if k <= b < k + 3]
        if live:
            u = SL.rx_units(SM.CMD_OFFSET // 4, list(live[0]), b)
        else:
            u = SL.rx_units(base_w + 124 * (b % 3), [rnd.randrange(1 << 32) for _ in range(124)], b)
        for o, w in SL.rx_page(u, high=b % 2 == 0).items():
            m2.poke(r.state, rx + o, w)

    def frames(t0):
        return lambda b: base_frame(sound, machines, t0=t0, others=others, trigger=(b == 1),
                                    trigger_others=True,
                                    overrides=smp_words({SM.SAMP_REC: 1}) if t0 == ONE else None).to_bytes()
    state = {"b": 0}

    def at_dispatch(r):
        traffic(r, state["b"])
        state["b"] += 1
    runs = {"traffic": run_blocks(init_on(snap, m2mach, m5), frames(ONE), n,
                                  extra_hooks={m3.DISPATCH: at_dispatch}),
            "quiet": run_blocks(init_on(snap, m2mach, m5), frames(ONE), n),
            "stock": run_blocks(init_on(snap, m2mach, stock), frames(4), n)}
    ok_runs = all(r["ok"] for r in runs.values())

    def tail(r):
        return [blk[1:] for blk in r["buffer_bits"]]
    sounding = [t for t in (1, 2, 3, 4) if ok_runs and any(any(blk[t]) for blk in runs["stock"]["buffer_bits"])]
    stat = []
    if ok_runs:
        st = runs["traffic"]["state"].state
        for k in range(8):
            w = m2.word(st, SM.REPLY_PAGES[0] + SM.REPLY_TAIL + 4 * k) or 0
            stat += [w & 0xFFFF, w >> 16]
    for r in runs.values():
        r.pop("state", None)
    checks = {
        "the three runs return every block": ok_runs,
        "WaveTone, FM Tone, FM Drum and Swarmer sound in the stock run (tracks 1..4)":
            sorted(sounding) == [1, 2, 3, 4],
        f"with a link packet every block ({n} blocks: pool words and four commands), tracks "
        "1..15 bit-identical to the run without, and to the stock image's":
            ok_runs and tail(runs["traffic"]) == tail(runs["quiet"]) == tail(runs["stock"]),
        "the commands arrived by the TDM link: the status echoes the last (STOP, sequence 4)":
            ok_runs and stat[1] == 4 and stat[15] == (SM.LINK_SEED + sum(stat[:15])) & 0xFFFF,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"status": stat, "sounding": sounding,
                        "halts": {k: r.get("halt") for k, r in runs.items() if not r["ok"]}}}


# -- step 3d: the recorder (docs/sampler.md) ------------------------------------------------------

def step_rec(init, sound, machines, blocks) -> dict:
    """The recorder (v0.15), driven as the ColdFire drives it: commands written into the
    pool's command block (dnfw.sampler.machines.CMD_OFFSET). Run 1: RECORD NOW from IN
    (the engine's input block, poked in at the dispatch, as the per-block driver would
    have converted it) into SAMP 124, STOP, then SAMP 124 plays it back. Run 2: RECORD NOW
    from TRK6, MONO L, into SAMP 125: track 6's panned block (poked into its slot of the
    buffer 0x1c244d fills, its routing half set to 5). Both: the recorded int16 frames
    are the model's, the status in both reply pages checks out, every sample track is
    bit-exact."""
    import math as _m
    n = max(blocks, 12)
    sig = [0.6 * _m.sin(2 * _m.pi * 330 * k / 48000) for k in range(32 * n)]
    ONE = SM.TYPE_OF["ONESHOT"]
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET

    def bits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]

    def command(r, seq, cmd, src=0, chan=0, dest=0, frames=SM.REC_FRAMES, place=0, thres=0):
        # v0.22: DEST the slot, PLACE where in the recordings' area (512-byte units)
        for k, w in enumerate((seq, cmd, src, chan | place << 8, thres, (SM.REC_FIRST + dest) << 24 | frames)):
            m2.poke(r.state, cmd_at + 4 * k, w)

    def status(st):
        out = []
        for page in SM.REPLY_PAGES:
            h = []
            for k in range(8):
                w = m2.word(st, page + SM.REPLY_TAIL + 4 * k) or 0
                h += [w & 0xFFFF, w >> 16]
            out.append(h)
        return out

    def ok_status(h):
        return h[15] == (SM.LINK_SEED + sum(h[:15])) & 0xFFFF and h[0] & 0xFF00 == SM.STATUS_MAGIC

    def recorded(st, slot):
        ent = dsp.SMP_POOL_DDR + 8 + 16 * (SM.REC_FIRST + slot)
        words = [m2.word(st, ent + 4 * k) or 0 for k in range(4)]
        got = []
        for k in range(words[1] // 2):
            w = m2.word(st, words[0] + 4 * k) or 0
            for h in (w & 0xFFFF, w >> 16):
                got.append((h - 65536 if h >= 32768 else h) / 32768.0)
        return words, got

    play = 4

    # run 1: IN
    def frames_1(b):
        w = smp_words({SM.SAMP_REC: 1}) if b < n else smp_words({SM.SAMP_REC: SM.REC_FIRST + 1})
        return base_frame(sound, machines, t0=ONE, trigger=(b == n), overrides=w).to_bytes()
    state = {"b": 0}

    def at_dispatch_1(r):
        b = state["b"]
        if b == 0:
            command(r, 1, SM.CMD_NOW, src=0, dest=0)
        if b == n:
            command(r, 2, SM.CMD_STOP)
        if b == n + 2:                       # v0.25: PREVIEW frames [11, 101) of it: [10, 101)
            command(r, 3, SM.CMD_PREVIEW, src=SM.REC_FIRST, chan=11, thres=101)
        for k in range(32):
            x = bits(sig[32 * b + k] if b < n else 0.0)
            m2.poke(r.state, SM.IN_BUF + 4 * k, x)
            m2.poke(r.state, SM.IN_BUF + 0x80 + 4 * k, x)
        state["b"] += 1
    rec = run_blocks(init, frames_1, n + play, extra_hooks={m3.DISPATCH: at_dispatch_1})
    ok1 = rec["ok"]
    st = rec["state"].state if ok1 else None
    words, got = recorded(st, 0) if ok1 else ([0] * 4, [])
    want = [max(-32768, min(32767, int(x * 32768.0))) / 32768.0 for x in sig[:words[1]]]
    stat1 = status(st) if ok1 else []
    back = smp_series(rec, 0)[-play * BLOCK:] if ok1 else []
    exact1 = smp_exact(rec) if ok1 else (0, 1, 1)
    C = SL.layout().C
    pv1 = (m2.word(st, C["pva"]), m2.word(st, C["pvn"])) if ok1 else None
    rec.pop("state", None)

    # v0.33: +DRIVE's preview, at an offset into the pool (PREVIEW_AT): 4,800 frames at 64 KB
    # in; then one past the pool's end and too long, held to its last ten seconds' room
    pv_at = {}
    for name, (off, fr) in (("at", (0x10000, 4800)), ("clamped", (0x7FFFFFF0, 0x7FFFFFFF))):
        def at_dispatch_p(r, off=off, fr=fr, seen={"b": 0}):
            if seen["b"] == 1:
                command(r, 9, SM.CMD_PREVIEW, src=SP.PREVIEW_AT, chan=off, thres=fr)
            seen["b"] += 1

        def frames_p(b):
            return base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()
        rp = run_blocks(init, frames_p, 3, extra_hooks={m3.DISPATCH: at_dispatch_p})
        sp = rp["state"].state if rp["ok"] else None
        pv_at[name] = (m2.word(sp, C["pva"]), m2.word(sp, C["pvn"]), m2.word(sp, C["pvl0"])) if rp["ok"] else None
        rp.pop("state", None)

    # run 2: TRK6, MONO L
    g = SM.TRK_GAIN
    left = [0.3 * _m.sin(2 * _m.pi * 500 * k / 48000) for k in range(32 * n)]
    right = [-0.7] * (32 * n)
    state2 = {"b": 0}

    def at_dispatch_2(r):
        b = state2["b"]
        if b == 0:
            command(r, 7, SM.CMD_NOW, src=2 + 5, chan=1, dest=1, place=0x4000)
        # v0.22: track 6 is bucket 5 whatever the voices' routing says (here every voice
        # in reach plays track 10): the recorder reads the track's bucket, not route[t]'s
        route = SM.TRK_ROUTE + 2 * 4                     # voices 4, 5: halves of one word
        m2.poke(r.state, route, 9 | 9 << 16)
        for k in range(32):
            m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * 5 + 4 * k, bits(left[32 * b + k] * g))
            m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * 5 + 0x80 + 4 * k, bits(right[32 * b + k] * g))
        state2["b"] += 1

    def frames_2(b):
        return base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()
    rec2 = run_blocks(init, frames_2, n, extra_hooks={m3.DISPATCH: at_dispatch_2})
    ok2 = rec2["ok"]
    st2 = rec2["state"].state if ok2 else None
    words2, got2 = recorded(st2, 1) if ok2 else ([0] * 4, [])
    want2 = []
    for k in range(words2[1]):
        x = min(0.999969, max(-1.0, (left[k] * g + left[k] * g) * 0.5 * (1.0 / g)))
        want2.append(max(-32768, min(32767, int(x * 32768.0))) / 32768.0)
    stat2 = status(st2) if ok2 else []
    exact2 = smp_exact(rec2) if ok2 else (0, 1, 1)
    rec2.pop("state", None)
    close2 = bool(got2) and max(abs(a - b) for a, b in zip(got2, want2)) <= 2 / 32768

    # run 3, v0.37: MAIN, L+R (the owner: resampling MAIN recorded an empty sample; MIX_BUF is
    # empty while our code runs, so MAIN reads the tap pvmix fills at the master mix call,
    # SM.MAIN_TAP: poked here as pvmix would leave it, and MIX_BUF itself left empty)
    mainL = [0.4 * _m.sin(2 * _m.pi * 220 * k / 48000) for k in range(32 * n)]
    mainR = [0.2] * (32 * n)
    state3 = {"b": 0}

    def at_dispatch_3(r):
        b = state3["b"]
        if b == 0:
            command(r, 11, SM.CMD_NOW, src=1, chan=0, dest=2, place=0x8000)
        for k in range(32):
            m2.poke(r.state, SM.MAIN_TAP + 4 * k, bits(mainL[32 * b + k]))
            m2.poke(r.state, SM.MAIN_TAP + 0x80 + 4 * k, bits(mainR[32 * b + k]))
            m2.poke(r.state, SM.MIX_BUF + 4 * k, 0)
            m2.poke(r.state, SM.MIX_BUF + 0x80 + 4 * k, 0)
        state3["b"] += 1
    rec3 = run_blocks(init, frames_2, n, extra_hooks={m3.DISPATCH: at_dispatch_3})
    ok3 = rec3["ok"]
    st3 = rec3["state"].state if ok3 else None
    words3, got3 = recorded(st3, 2) if ok3 else ([0] * 4, [])
    want3 = [max(-32768, min(32767, int(min(0.999969, max(-1.0, (a + b) * 0.5)) * 32768.0))) / 32768.0
             for a, b in zip(mainL, mainR)][:words3[1]]
    rec3.pop("state", None)
    close3 = bool(got3) and max(abs(a - b) for a, b in zip(got3, want3)) <= 2 / 32768

    # run 3b, RIFT v0.17: BUS, tracks 6 and 9 (buckets 5 and 8), L+R: the two blocks summed, each
    # back to its level as a track's take is; track 7 (bucket 6) carries a loud tone the bus leaves out
    busA = [0.3 * _m.sin(2 * _m.pi * 330 * k / 48000) for k in range(32 * n)]
    busB = [0.2 * _m.sin(2 * _m.pi * 770 * k / 48000) for k in range(32 * n)]
    st3b = {"b": 0}
    mask3b = 1 << 5 | 1 << 8

    def at_dispatch_3b(r):
        b = st3b["b"]
        if b == 0:
            command(r, 12, SM.CMD_NOW, src=SM.SRC_BUS | mask3b << 16, chan=0, dest=2, place=0x8000)
        for k in range(32):
            for t, x in ((5, busA[32 * b + k]), (8, busB[32 * b + k]), (6, 0.9)):
                m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * t + 4 * k, bits(x * g))
                m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * t + 0x80 + 4 * k, bits(x * g))
        st3b["b"] += 1
    rec3b = run_blocks(init, frames_2, n, extra_hooks={m3.DISPATCH: at_dispatch_3b})
    ok3b = rec3b["ok"]
    st3bs = rec3b["state"].state if ok3b else None
    words3b, got3b = recorded(st3bs, 2) if ok3b else ([0] * 4, [])
    want3b = ([0.0] * 32 + [max(-32768, min(32767, int(min(0.999969, max(-1.0, (a + b))) * 32768.0))) / 32768.0
                            for a, b in zip(busA, busB)])[:words3b[1]]   # (the sum: made in fascia.asm, read the next block)
    rec3b.pop("state", None)
    close3b = bool(got3b) and max(abs(a - b) for a, b in zip(got3b, want3b)) <= 3 / 32768

    # run 4, v0.38: ARM (a tester on v0.37: THRES 0 "catches everything"). IN carries a noise
    # floor at about -50 dB (a hiss with a DC offset: over v0.30's fixed -60 dB floor, as an
    # input with something plugged in can be) for the first `quiet` blocks, then a tone at
    # -14 dB. THRES 0 (the ColdFire's word, 33): armed through the noise, it starts on the
    # tone's first block. A set threshold (THRES 60, the word 16383, the DT2's plain
    # threshold): the same input, a -14 dB tone stays under it, so it waits; then a -4 dB
    # one starts it, on its first block
    quiet = n // 2

    def noise(k):
        return 0.0015 + 0.0012 * (((k * 2654435761) >> 7 & 0xFFFF) / 32768.0 - 1.0)

    def arm_run(thres, tone_at, tone, seq, dest, place, n=n):
        st4 = {"b": 0}
        sig4 = [noise(k) + (tone * _m.sin(2 * _m.pi * 440 * k / 48000) if k >= 32 * tone_at else 0.0)
                for k in range(32 * n)]

        def at_dispatch_4(r):
            b = st4["b"]
            if b == 0:
                command(r, seq, SM.CMD_ARM, src=0, chan=0, dest=dest, place=place, thres=thres)
            for k in range(32):
                x = bits(sig4[32 * b + k])
                m2.poke(r.state, SM.IN_BUF + 4 * k, x)
                m2.poke(r.state, SM.IN_BUF + 0x80 + 4 * k, x)
            st4["b"] += 1
        r4 = run_blocks(init, frames_2, n, extra_hooks={m3.DISPATCH: at_dispatch_4})
        if not r4["ok"]:
            return None
        w4, g4 = recorded(r4["state"].state, dest)
        r4.pop("state", None)
        want4 = [max(-32768, min(32767, int(min(0.999969, max(-1.0, x)) * 32768.0))) / 32768.0
                 for x in sig4[32 * tone_at:]][:w4[1]]
        return w4[1], bool(g4) and g4 == want4
    # (v0.39: THRES 0 learns the floor over its first REC_AUTO_LEARN blocks; the tone after them)
    quiet_a = getattr(SP, "REC_AUTO_LEARN", 0) + 2
    auto = arm_run(33, quiet_a, 0.2, 13, 3, 0xC000, n=quiet_a + 6)
    plain_low = arm_run(16383, quiet, 0.2, 14, 3, 0xC000)
    plain = arm_run(16383, quiet, 0.63, 15, 3, 0xC000)

    # run 5, v0.44 BOUNCE: RECORD NOW from IN into a buffer half (dest BUF_SLOT0: the buffer
    # directory's entry 0, SAMP 129), 4 steps, STOP after n blocks; then track 0 BOUNCE on
    # SAMP 129 at 120 BPM plays it back (STRETCH, fitted to its steps). The directory entry
    # is address, frames, steps (no rate, no format: int16 at 1.0), the playback bit-exact
    BNC = SM.TYPE_OF["BOUNCE"]
    steps5 = 4
    state5 = {"b": 0}

    def at_dispatch_5(r):
        b = state5["b"]
        if b == 0:
            command(r, 17, SM.CMD_NOW, src=0, dest=SM.BUF_SLOT0 - SM.REC_FIRST, place=0x5000, thres=steps5 << 16)
        if b == n:
            command(r, 18, SM.CMD_STOP)
        for k in range(32):
            x = bits(sig[32 * b + k] if b < n else 0.0)
            m2.poke(r.state, SM.IN_BUF + 4 * k, x)
            m2.poke(r.state, SM.IN_BUF + 0x80 + 4 * k, x)
        state5["b"] += 1

    def frames_5(b):
        if b < n:
            f = base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1}))
        else:
            f = base_frame(sound, machines, t0=BNC, trigger=(b == n), overrides=smp_words({SM.SAMP_REC: SM.BUF_SAMP0}))
        f.put(SP.TEMPO_OFFSET, 120 * 120)
        return f.to_bytes()
    rec5 = run_blocks(init, frames_5, n + play, extra_hooks={m3.DISPATCH: at_dispatch_5})
    ok5 = rec5["ok"]
    st5 = rec5["state"].state if ok5 else None
    bent = dsp.SMP_POOL_DDR + SM.BUF_DIR
    words5 = [m2.word(st5, bent + 4 * k) or 0 for k in range(3)] if ok5 else [0, 0, 0]
    got5 = []
    if ok5:
        for k in range(words5[1] // 2):
            w = m2.word(st5, words5[0] + 4 * k) or 0
            for h in (w & 0xFFFF, w >> 16):
                got5.append((h - 65536 if h >= 32768 else h) / 32768.0)
    back5 = smp_series(rec5, 0)[-play * BLOCK:] if ok5 else []
    exact5 = smp_exact(rec5) if ok5 else (0, 1, 1)
    rec5.pop("state", None)

    # v0.22: the RAM check (CMD_PROBE) on the image's own code. Block 0 takes the command
    # and fills the low area's first 256 words; then the last chunk of phase 3 and of
    # phase 4 are set up (both areas' last 256 words as the fills would leave them; the
    # phases between are the same loop) and each runs in a block: the verdict is 1, and
    # 2 when one word of the high area is wrong
    pn = SM.PROBE_BYTES // 4
    lo, hi = dsp.SMP_POOL_DDR + SM.PROBE_LO, dsp.SMP_POOL_DDR + SM.PROBE_HI
    C = SMP_L.C

    def probe_run(bad):
        seen = {}

        def at_dispatch_p(r):
            b = seen.setdefault("b", 0)
            seen["b"] = b + 1
            if b == 0:
                command(r, 9, SM.CMD_PROBE)
            elif b == 1:
                seen["first"] = [m2.word(r.state, lo + 4 * k) for k in range(258)]
                seen["after0"] = (m2.word(r.state, C["pph"]), m2.word(r.state, C["pix"]))
                m2.poke(r.state, C["pph"], 3)
                m2.poke(r.state, C["pix"], pn - SM.PROBE_STEP)
                for k in range(pn - SM.PROBE_STEP, pn):
                    m2.poke(r.state, lo + 4 * k, SM.PROBE_PAT[0] + k)
            elif b == 2:
                seen["after1"] = (m2.word(r.state, C["pph"]), m2.word(r.state, C["pix"]))
                m2.poke(r.state, C["pix"], pn - SM.PROBE_STEP)
                for k in range(pn - SM.PROBE_STEP, pn):
                    m2.poke(r.state, hi + 4 * k, SM.PROBE_PAT[1] + k + (1 if bad and k == pn - 7 else 0))

        def frames_p(b):
            return base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()
        rp = run_blocks(init, frames_p, 4, extra_hooks={m3.DISPATCH: at_dispatch_p})
        stp = status(rp["state"].state) if rp["ok"] else []
        pph = m2.word(rp["state"].state, C["pph"]) if rp["ok"] else None
        rp.pop("state", None)
        return rp["ok"], seen, stp, pph
    okp, seenp, statp, pphp = probe_run(False)
    okq, _seenq, statq, _ = probe_run(True)
    first_ok = okp and seenp.get("first", [None])[:256] == [SM.PROBE_PAT[0] + k for k in range(256)] \
        and all(not x for x in seenp["first"][256:]) and seenp.get("after0") == (1, SM.PROBE_STEP)
    checks = {
        "both runs return every block": ok1 and ok2,
        f"RECORD NOW records every block from the command ({n * 32} frames into slot 124's "
        "entry, int16 at 8 MB into the pool)": ok1 and words[1] == 32 * n
            and words[0] == dsp.SMP_POOL_DDR + SM.REC_OFFSET and words[3] == SM.FMT_I16,
        "the recorded frames are the input's, as the model converts them": ok1 and got == want,
        "STOP keeps the slot; the status says done (3), and (v0.25) a preview playing (+16), in both reply "
        "pages, checked":
            ok1 and all(ok_status(h) and h[0] == SM.STATUS_MAGIC | 3 | 16 and h[2] == (32 * n) >> 6 for h in stat1),
        "v0.25: PREVIEW of frames [11, 101): from frame 10 (on a word), 45 words, for pvmix":
            ok1 and pv1 == (words[0] + 20, 45),
        "v0.33: PREVIEW at an offset (+DRIVE's): 4,800 frames at 64 KB in, 2,400 words; past the "
        "pool's end and too long: held to the last ten seconds' room, ten seconds":
            pv_at.get("at") == (dsp.SMP_POOL_DDR + 0x10000, 2400, dsp.SMP_POOL_DDR + 0x10000)
            and pv_at.get("clamped") == (dsp.SMP_POOL_DDR + SM.POOL_BYTES - SP.PREVIEW_BYTES,
                                         SP.PREVIEW_BYTES // 4, dsp.SMP_POOL_DDR + SM.POOL_BYTES - SP.PREVIEW_BYTES),
        "SAMP 124 plays the recording back": ok1 and len(back) == play * BLOCK and V.peak(back) > 0.3,
        "TRK6, MONO L: track 6's bucket's left (the voices' routing elsewhere), back to its level, "
        "into SAMP 125 at 8 MB into the recordings' area (within 2 LSB)":
            ok2 and words2[1] == 32 * n and close2 and words2[0] == dsp.SMP_POOL_DDR + SM.REC_OFFSET + 0x4000 * 512,
        "v0.37: MAIN, L+R: the main mix as the master mix call takes it (the tap), into SAMP 126, "
        "not silence (within 2 LSB)":
            ok3 and words3[1] == 32 * n and close3 and max(abs(x) for x in got3) > 0.2,
        "RIFT v0.17: BUS of tracks 6 and 9, L+R: their two blocks summed, track 7's left out, "
        "into SAMP 126 (within 3 LSB)":
            ok3b and words3b[1] == 32 * n and close3b and max(abs(x) for x in got3b) > 0.3,
        "the status while recording: state 2, the command's sequence, frames / 64, the peak":
            ok2 and all(ok_status(h) and h[0] == SM.STATUS_MAGIC | 2 and h[1] == 7 and h[2] == (32 * n) >> 6
                        and abs(h[3] / 32767 - max(abs(x) for x in left[-32:])) < 0.01 for h in stat2),
        "v0.38: ARM at THRES 0 waits through a -50 dB noise floor (over v0.30's -60 dB) and "
        "starts on the tone's first block, its frames the input's":
            auto is not None and auto[0] == 32 * 6 and auto[1],
        "v0.38: ARM at a set threshold (THRES 60) stays armed under it (a -14 dB tone), and "
        "starts on the first block that exceeds it (-4 dB)":
            plain_low is not None and plain_low[0] == 0
            and plain is not None and plain[0] == 32 * (n - quiet) and plain[1],
        "every sample track bit-exact to the model, every block of both runs":
            ok1 and ok2 and exact1[1] == exact1[2] == exact2[1] == exact2[2] == 0,
        "v0.44: RECORD NOW into a buffer half (dest 128): the buffer directory's entry 0 holds its "
        "address (PLACE), the input's frames and its 4 steps, the frames the model's":
            ok5 and words5 == [dsp.SMP_POOL_DDR + SM.REC_OFFSET + 0x5000 * 512, 32 * n, steps5] and got5 == want[:len(got5)]
            and len(got5) == 32 * n,
        "v0.44: a BOUNCE track on SAMP 129 plays the half back (STRETCH on its steps), bit-exact":
            ok5 and len(back5) == play * BLOCK and V.peak(back5) > 0.1 and exact5[1] == exact5[2] == 0,
        "v0.22: the RAM check takes its command and fills 256 words a block of the low area, "
        "no more": first_ok,
        "v0.22: the RAM check's last chunks: phase 3 on to 4, then the verdict 1 (status half 4, "
        "both pages), the check idle again; one wrong word: 2":
            okp and okq and seenp.get("after1") == (4, 0) and pphp == 0
            and all(ok_status(h) and h[4] == 1 for h in statp) and all(ok_status(h) and h[4] == 2 for h in statq),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"entry": [hex(w) for w in words], "entry2": [hex(w) for w in words2],
                        "status1": stat1, "status2": stat2, "exact": (exact1, exact2, exact5),
                        "entry5": [hex(w) for w in words5], "back5": V.peak(back5) if back5 else None,
                        "probe": (seenp.get("after0"), seenp.get("after1"), [h[4] for h in statp],
                                  [h[4] for h in statq], pphp),
                        "halt": (rec.get("halt"), rec2.get("halt"))}}


# -- step 3f: a FLEX take's level (v0.50) ----------------------------------------------------------

def step_flexlevel(init, sound, machines) -> dict:
    """v0.50 (testers on v0.49: a FLEX take of a track "very quiet .. max
    everything to hear it"). Track 0 ONESHOT on SAMP 3 looping (PLAY 80, LOOP 20) at its
    defaults; RECORD NOW from TRK1 (the engine's own bucket, 0x1c244d's: the runner's all-zero
    routing sums every track there, and only track 0 sounds) into a slot, with the channel word's
    GAIN index as FLEX sends it (25: 0 dB); STOP; then track 0 plays the take, same defaults. The
    take's playback at the amp's output against the source's there, RMS over the same stretch (the
    take a block late: the bucket is the last block's): within 0.5 dB. Negative control: the same
    with index 0 (the RECORDER's command, v0.49's scaling): 6 dB under, and
    must fail the 0.5 dB test. v0.63: that unity is GAIN -24 now (index 1); GAIN 0 is 24 dB over
    it (TRK_HW_DB, the owner's number from his unit), frame for frame where it does not clip.
    Measured 2026-11-12 (v0.50's first take on it): v0.49's scaling 0.4991 of the source; a
    x 12.44 first guess clipped (+9.4 dB); x 2.0 (the output's ratio) came out -1.8 dB (the
    chain compresses a little); TRK_UNITY is the render's ratio, 2.339."""
    import math as _m
    ONE = SM.TYPE_OF["ONESHOT"]
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    n, gap, w = 24, 3, 12                           # recording blocks; then STOP, the playback's trigger; the window
    # the windows sit past the amp envelope's attack (about 5 blocks) in both: the source's blocks
    # n - w .. n, and the same stretch of the take as it plays (its frame k is the source's block
    # k / 32 - 1: the bucket is the last block's), n + gap + (n - w) + 1 on
    loop = {SM.SAMP_REC: 3, SM.PLAY_REC: 80, SM.LOOP_REC: 20}

    def command(r, seq, cmd, src=0, chan=0, dest=0, frames=SM.REC_FRAMES, place=0, thres=0):
        for k, word in enumerate((seq, cmd, src, chan | place << 8, thres, (SM.REC_FIRST + dest) << 24 | frames)):
            m2.poke(r.state, cmd_at + 4 * k, word)

    def rms(x):
        return _m.sqrt(sum(v * v for v in x) / max(1, len(x)))

    def run(gidx, src=2):
        state = {"b": 0}

        def at_dispatch(r):
            b = state["b"]
            if b == 0:
                command(r, 1, SM.CMD_NOW, src=src, chan=gidx << 24, dest=0)
            if b == n:
                command(r, 2, SM.CMD_STOP)
            state["b"] += 1

        def fb(b):
            if b < n + gap:
                f = base_frame(sound, machines, t0=ONE, trigger=b == 1, overrides=smp_words(loop))
            else:
                take = {**loop, SM.SAMP_REC: SM.REC_FIRST + 1}
                f = base_frame(sound, machines, t0=ONE, trigger=b == n + gap, overrides=smp_words(take))
            for t in range(16):                         # each track to its own slot of 0x1c244d's buffer
                f.put(0xA5A + 2 * t, t)                 # (docs/link-research.md; all zero sums every
            return f.to_bytes()                         # track, unset buffers too, into TRK1: NaN)
        r = run_blocks(init, fb, n + gap + n + 2, extra_hooks={m3.DISPATCH: at_dispatch})
        if not r["ok"]:
            return None
        flat, per = r["amp_out"], BLOCK                   # track 0 at the amp's output, BLOCK a block
        ren = smp_series(r, 0)                            # track 0's voice, before the stock chain
        p0 = n + gap + (n - w) + 1
        st = r["state"].state
        ent = [m2.word(st, dsp.SMP_POOL_DDR + 8 + 16 * SM.REC_FIRST + 4 * k) or 0 for k in range(4)]
        take = []
        for k in range(ent[1] // 2):
            word = m2.word(st, ent[0] + 4 * k) or 0
            take += [((h ^ 0x8000) - 0x8000) / 32768.0 for h in (word & 0xFFFF, word >> 16)]
        r.pop("state", None)

        def db(x, y):
            return 20 * _m.log10((rms(y) or 1e-30) / (rms(x) or 1e-30))
        return {"out_db": db(flat[per * (n - w): per * n], flat[per * p0: per * (p0 + w)]),
                "render_db": db(ren[per * (n - w): per * n], ren[per * p0: per * (p0 + w)]),
                "take_rms": rms(take[per * (n - w): per * n]), "take_frames": ent[1],
                "take_peak": max((abs(v) for v in take), default=0.0), "take": take[: per * n]}
    # v0.63: GAIN 0 is TRK_HW_DB (24 dB) over v0.50's unity, the owner's number from his unit, where
    # the stages the runner lacks take those 24 dB. On the runner v0.50's unity is GAIN -TRK_HW_DB
    # (index GAIN_ZERO - 24 = 1); GAIN 0's take is the same recording 24 dB up, clipping this loud a
    # source, so it is compared sample by sample where it does not clip
    low = SM.GAIN_ZERO - SM.TRK_HW_DB
    unity, recorder, zero = run(low), run(0), run(SM.GAIN_ZERO)
    want = 10.0 ** (SM.TRK_HW_DB / 20.0)
    # v0.75: the source track's LEVEL in the source word (bits 8..14, bit 15 set), as rectrig.c
    # sends it: x (LEVEL / 100)^2, stock's law after the track buffer; 100 as before
    def lv(level):
        return 2 | 0x8000 | level << 8
    l100, l20, l127, rec20 = run(low, lv(100)), run(low, lv(20)), run(low, lv(127)), run(0, lv(20))

    def ratio_ok(a, b, k):
        """b's unclipped frames are a's x k within 1 % (at least 200 of them, a's at 0.01 or more:
        an int16 frame's step, 1 / 32768, is 0.3 % of that). DN2 mk2 v0.75 (dac720c), RIFT v0.28 (QA's review of
        v0.27, C1: v0.27 asked 40 pairs here): plus two int16 steps, for a k well under 1 (b's frames then sit a
        few steps from zero, where one step is many %), and 200 pairs again"""
        if a is None or b is None:
            return False
        pairs = [(x, y) for x, y in zip(a["take"], b["take"]) if abs(y) < 0.99 and abs(x) >= 0.01]
        return len(pairs) >= 200 and all(abs(y - k * x) <= 0.01 * k * abs(x) + 2.0 / 32768
                                         for x, y in pairs)
    # RIFT v0.42 (QA's deep read of v0.39, A1: the runner's Type 4b corrected): stock's pan stage now reads each
    # voice's right gain from its own word, so the per-track bucket the recorder takes from is 4.0 dB under what the
    # v0.41 runner gave (that runner fetched the right gain at offset x8). The recorder is unchanged (every relative
    # fact below holds as before, frame for frame), and its levels were set on the unit (TRK_HW_DB, the owner's), so
    # the firmware keeps them; the two absolute figures are the corrected runner's, measured 2026-12-01:
    # GAIN -TRK_HW_DB renders the take RUNNER_UNITY_DB under its source, GAIN 0 TRK_HW_DB + RUNNER_UNITY_DB over it
    RUNNER_UNITY_DB = -4.0
    checks = {
        "v0.50: a FLEX take of a track at v0.50's unity (GAIN -24 since v0.63) reaches its track's chain "
        f"at its source's level less the corrected runner's {-RUNNER_UNITY_DB:g} dB (v0.42): the take's render "
        "against the source's, within 0.5 dB (RMS)":
            unity is not None and abs(unity["render_db"] - RUNNER_UNITY_DB) <= 0.5,
        "v0.50: .. and comes out of the amp within 1 dB of that (the chain compresses a little)":
            unity is not None and abs(unity["out_db"] - RUNNER_UNITY_DB) <= 1.0,
        "v0.50 negative control: the RECORDER's command (no GAIN: v0.49's scaling) renders the same take "
        "over 4 dB under its source":
            recorder is not None and recorder["render_db"] < -4.0,
        f"v0.63: GAIN 0 records the same take {SM.TRK_HW_DB} dB over GAIN -{SM.TRK_HW_DB}, frame for frame where unclipped "
        "(within 1 %), and clipped at full scale, never past it":
            ratio_ok(unity, zero, want) and zero["take_peak"] <= 1.0,
        "v0.63 (TRK_HW_DB, the owner's number): GAIN 0's take plays TRK_HW_DB over GAIN -TRK_HW_DB's on the runner "
        f"({SM.TRK_HW_DB} dB less the corrected runner's {-RUNNER_UNITY_DB:g}, within 0.5 dB, v0.42) -- the check "
        f"above at GAIN -{SM.TRK_HW_DB} holds only because TRK_HW_DB is applied":
            zero is not None and abs(zero["render_db"] - (SM.TRK_HW_DB + RUNNER_UNITY_DB)) <= 0.5,
        "v0.63 negative control: the frame-for-frame comparison at 0 dB is refused":
            not ratio_ok(unity, zero, 1.0),
        "v0.75: the source track at LEVEL 100 records the take as before, frame for frame (within 1 %)":
            ratio_ok(unity, l100, 1.0),
        "v0.75: at LEVEL 20, x (20/100)^2 = 0.04 frame for frame; at 127, x (127/100)^2 = 1.613":
            ratio_ok(l100, l20, 0.04) and ratio_ok(l100, l127, (127 / 100) ** 2),
        "v0.75: the RECORDER's command (no GAIN) ignores the LEVEL bits: the same take as without them":
            rec20 is not None and recorder is not None and rec20["take"] == recorder["take"],
        "v0.75 negative control: LEVEL 20's take is not LEVEL 100's":
            not ratio_ok(l100, l20, 1.0),
    }
    for r in (unity, recorder, zero, l100, l20, l127, rec20):
        if r:
            r.pop("take", None)
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"unity": unity, "recorder": recorder, "zero": zero, "level100": l100,
                        "level20": l20, "level127": l127}}


def step_mainmark(init, sound, machines) -> dict:
    """RIFT v0.14 (the owner and a tester, 2026-11-20: a FLEX take of MAIN too quiet; GAIN +12 to
    make it up clipped it): a FLEX take of MAIN is recorded as it is and played MAIN_PLAY_DB louder.
    Track 0 ONESHOT looping into the mix; RECORD NOW into buffer half 0 (as FLEX sends it: the
    GAIN index set) from MAIN, then from TRK1 (the negative control); the directory's steps word
    carries MAIN_MARK for MAIN only. Then the MAIN take played by track 0 (SAMP on the half) twice,
    with the mark and with it cleared: the voice's render is MAIN_PLAY_DB louder with it, sample
    for sample (within 0.1 %), and the take itself is the same recording either way."""
    import math as _m
    ONE = SM.TYPE_OF["ONESHOT"]
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    dir0 = dsp.SMP_POOL_DDR + SM.BUF_DIR
    n, gap, w = 16, 3, 10
    loop = {SM.SAMP_REC: 3, SM.PLAY_REC: 80, SM.LOOP_REC: 20}

    def command(r, seq, cmd, src=0, chan=0, dest=0, frames=SM.REC_FRAMES, steps=16):
        for kk, word in enumerate((seq, cmd, src, chan, 33 | steps << 16, dest << 24 | frames)):
            m2.poke(r.state, cmd_at + 4 * kk, word)

    def run(src, clear_mark=False, as_slot=False, level=0):
        state = {"b": 0}

        def at_dispatch(r):
            b = state["b"]
            # MAIN's tap (and IN's buffer): a known sine each block, where the recorder reads it
            for kk in range(32):
                x = struct.unpack("<I", struct.pack("<f", 0.25 * _m.sin(2 * _m.pi * 220 * (32 * b + kk) / 48000)))[0]
                for at in (SM.MAIN_TAP, SM.MAIN_TAP + 0x80):
                    m2.poke(r.state, at + 4 * kk, x)
            if b == 0:
                command(r, 1, SM.CMD_NOW, src=src, chan=SM.GAIN_ZERO << 24, dest=SM.BUF_SLOT0)
            if b == n:
                command(r, 2, SM.CMD_STOP)
            if b == n + 1 and clear_mark:
                m2.poke(r.state, dir0 + 8, (m2.word(r.state, dir0 + 8) or 0) & ~SM.MAIN_MARK)
            if b == n + 1 and as_slot:           # 0.62-t22: the same frames as a RECORDER slot's, no take: what a saved copy plays
                ent_ = dsp.SMP_POOL_DDR + 8 + 16 * SM.REC_FIRST
                for kk, x in enumerate((m2.word(r.state, dir0) or 0, m2.word(r.state, dir0 + 4) or 0, 0x3F800000, SM.FMT_I16 | level << 16)):
                    m2.poke(r.state, ent_ + 4 * kk, x)
            state["b"] += 1

        def fb(b):
            if b < n + gap:
                f = base_frame(sound, machines, t0=ONE, trigger=b == 1, overrides=smp_words(loop))
            else:
                take = {**loop, SM.SAMP_REC: SM.REC_FIRST + 1 if as_slot else SM.BUF_SAMP0}
                f = base_frame(sound, machines, t0=ONE, trigger=b == n + gap, overrides=smp_words(take))
            for t in range(16):
                f.put(0xA5A + 2 * t, t)
            return f.to_bytes()
        r = run_blocks(init, fb, n + gap + w + 2, extra_hooks={m3.DISPATCH: at_dispatch})
        if not r["ok"]:
            return None
        st = r["state"].state
        steps_word = m2.word(st, dir0 + 8) or 0
        ent = [m2.word(st, dir0 + 4 * kk) or 0 for kk in range(2)]
        take = []
        for kk in range(min(ent[1], 4096) // 2):
            word = m2.word(st, ent[0] + 4 * kk) or 0
            take += [((h ^ 0x8000) - 0x8000) / 32768.0 for h in (word & 0xFFFF, word >> 16)]
        ren = smp_series(r, 0)
        p0 = (n + gap) * BLOCK
        r.pop("state", None)
        return {"steps_word": steps_word, "frames": ent[1], "take": take,
                "play": list(ren[p0 + BLOCK: p0 + w * BLOCK])}
    main, trk, cleared, inp, slot = run(1), run(2), run(1, clear_mark=True), run(0), run(1, as_slot=True)
    saved, saved_main = run(1, as_slot=True, level=2), run(1, as_slot=True, level=6)      # 0.62-t23: the copy FUNC + YES saves (link.c KEEP_LEVEL)
    k = 10.0 ** (SM.MAIN_PLAY_DB / 20.0)

    def louder(a, b, k=k):
        pairs = [(x, y) for x, y in zip(b["play"], a["play"]) if abs(x) >= 1e-4]
        return len(pairs) >= 100 and all(abs(y / x - k) <= 0.001 * k for x, y in pairs)
    ok_runs = all(r is not None for r in (main, trk, cleared, inp, slot, saved, saved_main))
    k12 = 10.0 ** (SM.FLEX_PLAY_DB / 20.0)
    checks = {
        "a FLEX take of MAIN marks its buffer half (MAIN_MARK in the steps word), its steps kept":
            ok_runs and bool(main["steps_word"] & SM.MAIN_MARK) and (main["steps_word"] & 0x7FFF) == 16,
        "a FLEX take of IN marks its buffer half too (the owner: IN as quiet as MAIN)":
            ok_runs and bool(inp["steps_word"] & SM.MAIN_MARK) and (inp["steps_word"] & 0x7FFF) == 16,
        "negative control: a FLEX take of a track leaves no mark":
            ok_runs and not (trk["steps_word"] & SM.MAIN_MARK) and (trk["steps_word"] & 0x7FFF) == 16,
        "the MAIN take is recorded as it is: the same frames with the mark or without (and something there)":
            ok_runs and main["take"] == cleared["take"] and max((abs(v) for v in main["take"]), default=0) > 0.01,
        f"the marked take plays MAIN_PLAY_DB ({SM.MAIN_PLAY_DB} dB) louder, sample for sample (within 0.1 %)":
            ok_runs and louder(main, cleared),
        f"0.62-t22: an unmarked take plays FLEX_PLAY_DB ({SM.FLEX_PLAY_DB} dB) over the same frames as a slot's (a saved copy, the RECORDER), a marked one both, and the frames are the same":
            ok_runs and louder(cleared, slot, k12) and louder(main, slot, k12 * k) and slot["take"] == main["take"],
        "0.62-t23: a slot saved from the buffer plays as the buffer does, sample for sample: a track's take, and MAIN's":
            ok_runs and saved["play"] == cleared["play"] and saved_main["play"] == main["play"] and saved["take"] == main["take"],
        "negative control: the same comparison at 0 dB is refused":
            ok_runs and not (lambda kk: all(abs(y - x) <= 0.001 * abs(x) for x, y in zip(cleared["play"], main["play"])
                                            if abs(x) >= 1e-4))(None),
    }
    for r in (main, trk, cleared, inp, slot, saved, saved_main):
        if r:
            r["take_peak"] = max((abs(v) for v in r["take"]), default=0.0)
            r["play_peak"] = max((abs(v) for v in r["play"]), default=0.0)
            r["play_head"] = [round(v, 6) for v in r["play"][:6]]
            r.pop("take", None)
            r.pop("play", None)
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"main": main, "trk": trk, "cleared": cleared, "in": inp}}


# -- step 3e: the fast link (v0.16, docs/sampler.md) -------------------------------------------------

def step_pvmix(snap, m2mach, m5: Image, stock: Image) -> dict:
    """v0.25: the driver's call of 0x1c9d3f, run from its site (sw 0x1c9fd2) until it is
    back in the driver after the call (sw 0x1c9fdb), on the stock image and on the build: with no preview the two are identical in
    every register and every word written; with one, the build is exactly stock run on the
    block the model mixes (dnfw.sampler.program.pvmix: each of the 32 frames added on L
    and R), every register and every word, but the preview's own words; it ends after the
    words it has."""
    L = SL.layout()
    C = L.C
    REC_AT = dsp.SMP_POOL_DDR + SM.REC_OFFSET + 0x4000
    pairs = [((k * 1237) & 0xFFFF) | (((k * 7919 + 3) & 0xFFFF) << 16) for k in range(40)]
    regs = {f"R{k}": 0x01010101 * (k + 1) for k in range(16)}
    regs.update({"I1": 0x2DF000, "R2": 0x00C0FFEE})

    mix_in = [struct.unpack("<I", struct.pack("<f", 0.01 * k - 0.3))[0] for k in range(64)]

    # v0.59 MON: the input block, and (mon, rsrc, rst) as the recorder leaves them
    in_blk = [struct.unpack("<I", struct.pack("<f", 0.003 * k - 0.07))[0] for k in range(64)]

    def poke_mon(put, mon):
        if mon is None:
            return
        on, src, st = mon
        put(SM.REC_MON, on)
        put(C["rsrc"], src)
        put(C["rst"], st)
        for k in range(64):
            put(SM.IN_BUF + 4 * k, in_blk[k])

    # RIFT v0.51: MASTER CLIP's words (the ColdFire's SETS words: magic, GUARD, CLIP), when a case gives them
    SETS_AT = dsp.SMP_POOL_DDR + SM.SETS_AREA

    def poke_sets(put, sets):
        if sets is not None:
            for k, w in enumerate(sets):
                put(SETS_AT + 4 * k, w)

    def run(image, words_left, mix0=mix_in, loop=False, mon=None, sets=None):
        r = init_on(snap, m2mach, image).fresh_call(dsp.PVMIX_SITE_SW, regs=regs)
        poke_mon(lambda a, v: m2.poke(r.state, a, v), mon)
        poke_sets(lambda a, v: m2.poke(r.state, a, v), sets)
        for k in range(64):
            m2.poke(r.state, SM.MIX_BUF + 4 * k, mix0[k])
        for k, w in enumerate(pairs):
            m2.poke(r.state, REC_AT + 4 * k, w)
        m2.poke(r.state, C["pva"], REC_AT)
        m2.poke(r.state, C["pvn"], words_left)
        if loop:                                # v0.30: a looping preview (the slice editor's D)
            m2.poke(r.state, C["pvl0"], REC_AT)
            m2.poke(r.state, C["pvln"], words_left | SP.PV_LOOP)
        before = dict(r.state.overlay)
        # the call made, back in the driver. The emulator notes a CJUMP's return as the
        # instruction after its delay slots and checks the callee's return against it; the
        # callee returns through the C stack's word (the second push: 0x1c9fda, + 1), which
        # is stock's in both. From wr_pvmix the note is our tail's address, so at the call's
        # target it is set to the one stock's call notes, and the return itself is checked.
        how = fx.run(r, 200000, fx.Fixups(), stop_at=[0x1C9D3F])
        if how[0] == "stop":
            if r.state.call_stack and r.state.call_stack[-1] == dsp.PVMIX_SW + (len(dsp.pvmix_object()) - 6) // 2:
                r.state.call_stack[-1] = 0x1C9FDB
            how = fx.run(r, 200000, fx.Fixups(), stop_at=[0x1C9FDB])
        return r, how, before

    def mix(r):
        return [m2.word(r.state, SM.MIX_BUF + 4 * k) or 0 for k in range(64)]

    def model(words_left, mix0, loop=False, mon=None, sets=None):
        from dnfw.perc.dsl import Mem
        mem = Mem(lambda a: 0)
        poke_mon(mem.put, mon)
        poke_sets(mem.put, sets)
        for k in range(64):
            mem.put(SM.MIX_BUF + 4 * k, mix0[k])
        for k, w in enumerate(pairs):
            mem.put(REC_AT + 4 * k, w)
        mem.put(C["pva"], REC_AT)
        mem.put(C["pvn"], words_left)
        if loop:
            mem.put(C["pvl0"], REC_AT)
            mem.put(C["pvln"], words_left | SP.PV_LOOP)
        SP.pvmix_run(L, mem)
        return [mem.get(SM.MIX_BUF + 4 * k) for k in range(64)], mem.get(C["pva"]), mem.get(C["pvn"])

    own = {C[w] for w in ("pva", "pvn", "pvk", "pvs0", "pvs1", "pvs2", "pvs3", "pvs12", "pvs13", "pvsi", "pvsa",
                          "pvl0", "pvln")}
    own |= {SM.MAIN_TAP + 4 * k for k in range(64)}     # v0.37: the MAIN tap is the preview's too
    own |= set(range(SM.MDRV, SM.MDRV + 0x100, 4))     # RIFT v0.56: MSTR DRIVE's words (the glide, the saves, TAPE's)
    out, checks = {}, {}
    # v0.59 MON: on, IN, armed (1) / recording (2): the input added; off, MAIN (1), a track (2),
    # idle (0) or done (3): nothing (each its own case, so a MON that ignored any of them fails)
    MON_CASES = (("mon armed", 0, False, (1, 0, 1)), ("mon recording", 5, False, (1, 0, 2)),
                 ("mon off", 0, False, (0, 0, 2)), ("mon MAIN", 0, False, (1, 1, 2)),
                 ("mon TRK1", 0, False, (1, 2, 2)), ("mon idle", 0, False, (1, 0, 0)),
                 ("mon done", 0, False, (1, 0, 3)))
    from dnfw.perc.dsl import f32
    added = [struct.unpack("<I", struct.pack("<f", f32(struct.unpack("<f", struct.pack("<I", a))[0]
                                                            + struct.unpack("<f", struct.pack("<I", b))[0])))[0]
             for a, b in zip(mix_in, in_blk)]
    for name, left, loop, *mon in (("none", 0, False), ("full", 40, False), ("tail", 5, False), ("loop", 5, True),
                                   *MON_CASES):
        mon = mon[0] if mon else None
        want, pva, pvn = model(left, mix_in, loop, mon)
        if mon is not None and left == 0:
            hears = mon[0] == 1 and mon[1] == 0 and mon[2] in (1, 2)
            checks[f"{name}: the model's mix {'is the mix + the input' if hears else 'untouched'}"] = (
                want == (added if hears else mix_in))
        rs, hs, _ = run(stock, 0, want, mon=mon)   # stock, given the mix the preview makes (v0.59: MON's words too)
        rm, hm, _ = run(m5, left, loop=loop, mon=mon)
        ok = hs[0] == "stop" and hm[0] == "stop"
        same_regs = ok and rm.state.uregs == rs.state.uregs
        diff = sorted(a for a in set(rm.state.overlay) | set(rs.state.overlay)
                      if rm.state.overlay.get(a) != rs.state.overlay.get(a))
        mixr = range(SM.MIX_BUF, SM.MIX_BUF + 256)
        # the overlay holds load (byte) addresses: DM + 0x28000000
        stray = [a for a in diff if not any(o <= a - dsp.LOAD_ALIAS < o + 4 or o <= a < o + 4 for o in own)]
        got = mix(rm)
        checks[f"{name}: both make the call and come back after it"] = ok
        checks[f"{name}: every register as stock's"] = same_regs
        checks[f"{name}: every word written as stock's (given the mixed block), but the preview's own"] = ok and not stray
        checks[f"{name}: the mix as the model's ({min(left, 16)} words added)"] = ok and got == want
        tap = [m2.word(rm.state, SM.MAIN_TAP + 4 * k) or 0 for k in range(64)]
        checks[f"{name}: v0.37: the MAIN tap holds the mix as it came, before the preview"] = ok and tap == mix_in
        if left == 0 and mon is None:
            checks["none: the mix untouched"] = ok and got == mix_in
        if loop:                                # v0.30: at its end it starts again
            checks["loop: at its end the preview starts again (pva back at its start, pvn its length)"] = (
                (pva, pvn) == (REC_AT, left))
        checks[f"{name}: pva, pvn moved on as the model's"] = ok and (
            m2.word(rm.state, C["pva"]), m2.word(rm.state, C["pvn"])) == (pva, pvn)
        rd = {k: (rs.state.uregs.get(k), rm.state.uregs.get(k)) for k in set(rs.state.uregs) | set(rm.state.uregs)
              if rs.state.uregs.get(k) != rm.state.uregs.get(k)}
        out[name] = {"how": [str(x) for x in hm], "stray": [hex(a) for a in stray[:8]],
                     "regs_differing": {str(k): [str(a), str(b)] for k, (a, b) in list(rd.items())[:12]}}
        if os.environ.get("PVMIX_DEBUG"):
            print(name, out[name])
    # RIFT v0.51 MASTER CLIP: a mix from -2 to +2 (6 dB past full scale): ON, the model's soft clip, never past full
    # scale, under the knee untouched, and the MAIN tap holds the clipped mix; OFF (its word 0), or no SETS magic: the
    # mix untouched (the stock path bit for bit)
    def fbits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]

    def fval(w):
        return struct.unpack("<f", struct.pack("<I", w))[0]
    loud = [fbits(-2.0 + 4.0 * k / 63) for k in range(64)]
    # (v0.53: MSTR DRIVE LONGHAND, the SETS word 1 | the overdrive knob << 8: knob 0 (v0.51's clip), 8 (fading in),
    # 64, 127, and 300 (read as 127); STOCK (0) and no magic: the stock path)
    for name, sets in (("knob 0", (SM.SETS_MAGIC, 1, 1)), ("knob 8", (SM.SETS_MAGIC, 1, 1 | 8 << 8)),
                       ("knob 64", (SM.SETS_MAGIC, 1, 1 | 64 << 8)), ("knob 127", (SM.SETS_MAGIC, 1, 1 | 127 << 8)),
                       ("knob 300 (as 127)", (SM.SETS_MAGIC, 1, 1 | 300 << 8)),
                       ("stock", (SM.SETS_MAGIC, 1, 0)), ("stock: knob bits without bit 0", (SM.SETS_MAGIC, 1, 64 << 8)),
                       ("clip, no magic", (0, 1, 1))):
        want, _, _ = model(0, loud, sets=sets)
        rm, hm, _ = run(m5, 0, mix0=loud, sets=sets)
        rs, hs, _ = run(stock, 0, want)
        ok = hs[0] == "stop" and hm[0] == "stop"
        got = mix(rm)
        on = sets[0] == SM.SETS_MAGIC and bool(sets[2] & 1) and SP.LONGHAND   # (RIFT v0.56: LONGHAND's code out: its
        checks[f"{name}: the mix as the model's"] = ok and got == want       # word, bit 0, leaves the mix as stock)
        diffk = {k for k in set(rs.state.uregs) | set(rm.state.uregs) if rs.state.uregs.get(k) != rm.state.uregs.get(k)}
        # (the clip's loop runs the emulator's multiplier on data it merges at the loop's head: it may leave ASTATX's
        # MN/MV/MU/MI (bits 6..9) not known after pvmix restores ASTAT, which the hardware restores whole. Allowed
        # there only, and only where every bit both runs know is the same)
        ax = 118
        a_s, a_m = rs.state.uregs.get(ax), rm.state.uregs.get(ax)
        astat_ok = (diffk <= {ax} and hasattr(a_s, "mask") and hasattr(a_m, "mask")
                    and (a_s.bits & a_s.mask & a_m.mask) == (a_m.bits & a_s.mask & a_m.mask)
                    and (a_s.mask & ~a_m.mask & 0xFFFFFFFF) & ~0x3C0 == 0) if on else not diffk
        checks[f"{name}: every register as stock's" + (" (ASTATX's multiplier flags: see above)" if on else "")] = ok and astat_ok
        out[name] = {"regs_differing": {str(k): [str(rs.state.uregs.get(k)), str(rm.state.uregs.get(k))]
                                        for k in set(rs.state.uregs) | set(rm.state.uregs)
                                        if rs.state.uregs.get(k) != rm.state.uregs.get(k)}}
        if on:
            ys = [fval(w) for w in got]
            xs = [fval(w) for w in loud]
            kn = min(sets[2] >> 8, 127)
            checks[f"{name}: nothing past full scale; the curve within 1e-4 of the reference (g {SP.drive_gain(kn):.3f})"] = ok and (
                max(abs(y) for y in ys) <= 1.0
                and all(abs(y - SP.clip_value(x, kn)) < 1e-4 for x, y in zip(xs, ys)))
            if kn == 0:
                checks[f"{name}: v0.51's clip: under -6 dBFS untouched"] = ok and all(y == x for x, y in zip(xs, ys) if abs(x) <= SP.CLIP_T)
            tap = [m2.word(rm.state, SM.MAIN_TAP + 4 * k) or 0 for k in range(64)]
            checks[f"{name}: the MAIN tap holds the driven mix (what is heard)"] = ok and tap == want
        else:
            checks[f"{name}: the mix untouched"] = ok and got == loud and want == loud

    # RIFT v0.56 MSTR DRIVE TAPE (the SETS word 2 | the knob << 8): block after block, the state carried (TAPE's
    # rollers, head bumps, biquads and clips, and the glide, in SM.MDRV) from each emulated block to the next as the
    # model carries it: every block's mix as the model's bit for bit, never past ClipSoftly's 0.955, the MAIN tap
    # the driven mix, every register as stock's (ASTATX's multiplier flags as above). The blocks: a sine at -1 dBFS,
    # then -2..+2 (6 dB past full scale), then silence (the state's tail), the knob moving between them
    import math as _m
    MD0, MD1 = SM.MDRV, SM.MDRV + 0x100
    blocks = [[fbits(0.89 * _m.sin(2 * _m.pi * (k % 32) / 32 * (1 + k // 32))) for k in range(64)], loud,
              [fbits(0.89 * _m.sin(2 * _m.pi * 3 * (k % 32) / 32 + 1.0)) for k in range(64)], [0] * 64]
    nanb = list(blocks[0])
    nanb[5] = 0x7FC00000                         # (REVIEW-v0.56 T-B1: one NaN in the left channel)
    for kn_seq, blks in (((0, 0, 0, 0), blocks), ((127, 127, 127, 127), blocks), ((64, 127, 30, 300), blocks),
                         ((64, 64, 64, 64), [blocks[0], nanb, blocks[2], blocks[2]])):
        from dnfw.perc.dsl import Mem
        mem = Mem(lambda a: 0)
        carry = {}
        tname = f"TAPE knobs {'/'.join(map(str, kn_seq))}" + (" (a NaN in block 1)" if blks is not blocks else "")
        good = True
        for b, (blk, kn) in enumerate(zip(blks, kn_seq)):
            sets = (SM.SETS_MAGIC, 1, 2 | kn << 8)
            poke_sets(mem.put, sets)
            for k in range(64):
                mem.put(SM.MIX_BUF + 4 * k, blk[k])
            mem.put(C["pvn"], 0)
            SP.pvmix_run(L, mem)
            want = [mem.get(SM.MIX_BUF + 4 * k) for k in range(64)]
            r = init_on(snap, m2mach, m5).fresh_call(dsp.PVMIX_SITE_SW, regs=regs)
            for a_, v_ in carry.items():
                m2.poke(r.state, a_, v_)
            poke_sets(lambda a, v: m2.poke(r.state, a, v), sets)
            for k in range(64):
                m2.poke(r.state, SM.MIX_BUF + 4 * k, blk[k])
            m2.poke(r.state, C["pvn"], 0)
            hm = fx.run(r, 400000, fx.Fixups(), stop_at=[0x1C9D3F])
            if hm[0] == "stop":
                if r.state.call_stack and r.state.call_stack[-1] == dsp.PVMIX_SW + (len(dsp.pvmix_object()) - 6) // 2:
                    r.state.call_stack[-1] = 0x1C9FDB
                hm = fx.run(r, 200000, fx.Fixups(), stop_at=[0x1C9FDB])
            rs, hs, _ = run(stock, 0, want)
            ok = hs[0] == "stop" and hm[0] == "stop"
            got = mix(r)
            saves = {SM.MDRV_AT[w] for w in SM.MDRV_WORDS if w.startswith("pvs")}   # (the registers' saves: the
            st_at = [a_ for a_ in range(MD0, MD1, 4) if a_ not in saves]            # model runs no save)
            st_m = [m2.word(r.state, a_) or 0 for a_ in st_at]
            st_w = [mem.get(a_) for a_ in st_at]
            carry = dict(zip(st_at, st_m))
            diffk = {k for k in set(rs.state.uregs) | set(r.state.uregs) if rs.state.uregs.get(k) != r.state.uregs.get(k)}
            ax = 118
            a_s, a_m = rs.state.uregs.get(ax), r.state.uregs.get(ax)
            # (the NaN case: STKYX's sticky invalid bit, 120, set by the NaN itself, as any float op on it sets it;
            # TAPE reads no sticky flag and nothing here enables a float exception)
            stky = {fx.UREG_CODES["STKYX"]} if blks is not blocks and b == 1 else set()
            astat_ok = (diffk <= {ax} | stky and (ax not in diffk or (hasattr(a_s, "mask") and hasattr(a_m, "mask")
                        and (a_s.bits & a_s.mask & a_m.mask) == (a_m.bits & a_s.mask & a_m.mask)
                        and (a_s.mask & ~a_m.mask & 0xFFFFFFFF) & ~0x3C0 == 0)))
            ys = [fval(w) for w in got]
            tap = [m2.word(r.state, SM.MAIN_TAP + 4 * k) or 0 for k in range(64)]
            this = {"the mix as the model's": ok and got == want,
                    "TAPE's state and the glide as the model's": ok and st_m == st_w,
                    "never past ClipSoftly's 0.955": ok and max((abs(y) for y in ys if math.isfinite(y)), default=0) <= 0.9549926,
                    "the MAIN tap the driven mix": ok and tap == want,
                    "every register as stock's (ASTATX's multiplier flags: see above)": ok and astat_ok}
            if blks is not blocks and b >= 2:      # (the NaN's channel wiped at the end of block 1, TAPE from zero)
                this["finite again from the block after the NaN's"] = ok and all(math.isfinite(y) for y in ys)
            if b == 3 and blks is blocks:
                # (Tape's head bump rings down over a second or so, as airwindows' own: under -20 dBFS here)
                this["silence in: only the head bump's ring-down (under -20 dBFS)"] = ok and max(abs(y) for y in ys) < 0.1
            for k_, v_ in this.items():
                if not v_:
                    good = False
                    checks[f"{tname}: block {b}: {k_}"] = False
            out[f"{tname} block {b}"] = {"peak": max(abs(y) for y in ys) if ys else None,
                                        "regs_differing": sorted(str(k) for k in diffk)}
        checks[f"{tname}: four blocks, state carried: each block's mix and state as the model's, never past 0.955, "
               "the tap the driven mix, every register as stock's"] = good
    # RIFT v0.56: MSTR DRIVE's glide no longer sits on REC_STAGE (v0.53..v0.55 had it there: the recorder's staged block
    # overwrote its start every block): the second of two TAPE blocks (the knob moving) is the same with audio in the stage
    def two_blocks(junk):
        carry = {}
        for b in range(2):
            r = init_on(snap, m2mach, m5).fresh_call(dsp.PVMIX_SITE_SW, regs=regs)
            for a_, v_ in carry.items():
                m2.poke(r.state, a_, v_)
            poke_sets(lambda a, v: m2.poke(r.state, a, v), (SM.SETS_MAGIC, 1, 2 | (40 if b == 0 else 120) << 8))
            for k in range(64):
                m2.poke(r.state, SM.MIX_BUF + 4 * k, loud[k])
            if b == 1 and junk:
                for k in range(32):
                    m2.poke(r.state, SM.REC_STAGE + 4 * k, fbits(0.3 - 0.02 * k))
            m2.poke(r.state, C["pvn"], 0)
            fx.run(r, 200000, fx.Fixups(), stop_at=[0x1C9D3F])
            carry = {a_: (m2.word(r.state, a_) or 0) for a_ in range(MD0, MD1, 4)}
        return mix(r)
    clean, junked = two_blocks(False), two_blocks(True)
    checks["TAPE, a second block with the recorder's stage full of audio: the same mix as with it empty "
           "(the glide's words off REC_STAGE)"] = clean == junked and any(w != x for w, x in zip(clean, loud))
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_mainrec(init, sound, machines, blocks) -> dict:
    """v0.38 (the testers: "the recorder with SRC MAIN gets no signal", "FUNC + YES in TRIM
    never plays", "what I record does not play"): the recorder, MAIN, its TRIM preview and
    its playback in the order the instrument runs them, block after block: the per-block
    routine (sw 0x1c2712: the voices, our code with the recorder, the stock's master mix),
    then the driver's master-mix call from its site (sw 0x1c9fd2: wr_pvmix, then the stock's
    0x1c9d3f into the SPORT page), the state carried from each to the next. The runner does
    not model the stock's FX and master path (docs/waverider-dsp-silence.md: its master goes
    NaN), so the master mix is poked into MIX_BUF where the stock leaves it whole (after sw
    0x1c1f1e returns, sw 0x1c3064): a known stereo signal, as a pattern's mix. RECORD NOW,
    MAIN L+R, into a regular slot (SAMP 6, as rec.c's first empty slot), STOP; then the
    TRIM preview (CMD_PREVIEW slot, first, end, as rec.c's preview(1)); then the slot on a
    ONESHOT track once the count covers it (link.c's K_HEAD). Checks: the recording is the
    mix (one block late: the tap is the last block's) within 2 LSB and not silence; the
    SPORT page carries the mix plus the preview at a quarter level (v0.47: 6 dB under v0.40..v0.46's half) while it plays; the slot
    plays back."""
    import math as _m
    n = 10
    ONE = SM.TYPE_OF["ONESHOT"]
    slot = 5
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    mixL = [0.4 * _m.sin(2 * _m.pi * 220 * k / 48000) for k in range(32 * (n + 8))]
    mixR = [0.3 * _m.cos(2 * _m.pi * 330 * k / 48000) for k in range(32 * (n + 8))]

    def bits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]

    def command(r, seq, cmd, src=0, chan=0, thres=0, last=0):
        for k, w in enumerate((seq, cmd, src, chan, thres, last)):
            m2.poke(r.state, cmd_at + 4 * k, w)
    cur = {"b": 0}

    def at_dispatch(r):
        b = cur["b"]
        if b == 0:                               # NOW, MAIN (1), L+R, into SAMP 6 at 0x8000 x 512
            command(r, 21, SM.CMD_NOW, src=1, chan=0 | 0x8000 << 8, last=slot << 24 | SM.REC_FRAMES)
        if b == n:
            command(r, 22, SM.CMD_STOP)
        if b == n + 1:                           # TRIM's FUNC + YES: the slot, START 0, END its frames
            command(r, 23, SM.CMD_PREVIEW, src=slot, chan=0, thres=32 * n)
        if b == n + 4:                           # the ColdFire's K_HEAD: the count covers the slot
            m2.poke(r.state, dsp.SMP_POOL_DDR + 4, max(slot + 1, m2.word(r.state, dsp.SMP_POOL_DDR + 4) or 0))

    def at_master(r):                            # the stock's master mix, whole: our known one
        b = cur["b"]
        for k in range(32):
            m2.poke(r.state, SM.MIX_BUF + 4 * k, bits(mixL[32 * b + k]))
            m2.poke(r.state, SM.MIX_BUF + 0x80 + 4 * k, bits(mixR[32 * b + k]))

    def frame(b):
        if b < n + 4:
            return base_frame(sound, machines, t0=0, trigger=b == 1).to_bytes()
        return base_frame(sound, machines, t0=ONE, trigger=b == n + 5,
                          overrides=smp_words({SM.SAMP_REC: slot + 1})).to_bytes()
    state, taps, dac, played, halt = init, [], [], [], None
    page_l = m4.RX_BASE
    for b in range(n + 8):
        cur["b"] = b
        rr = run_blocks(state, lambda _b, b=b: frame(b), 1,
                        extra_hooks={m3.DISPATCH: at_dispatch, 0x1C3064: at_master})
        if not rr["ok"]:
            halt = rr.get("halt")
            break
        if b >= n + 5:
            played += smp_series(rr, 0)
        st0 = rr["state"]
        idx = m2.word(st0.state, 0x268A38) or 0
        r = st0.fresh_call(dsp.PVMIX_SITE_SW, regs={"R4": page_l + (idx << 8), "R13": 4})
        how = fx.run(r, 400000, fx.Fixups(), stop_at=[0x1C9D3F])
        if how[0] == "stop":
            if r.state.call_stack and r.state.call_stack[-1] == dsp.PVMIX_SW + (len(dsp.pvmix_object()) - 6) // 2:
                r.state.call_stack[-1] = 0x1C9FDB
            how = fx.run(r, 400000, fx.Fixups(), stop_at=[0x1C9FDB])
        if how[0] != "stop":
            halt = f"the master-mix call: {how[0]} at block {b}"
            break
        taps.append([V.bits_f32(m2.word(r.state, SM.MAIN_TAP + 4 * k) or 0) for k in range(64)])
        base = page_l + (idx << 8)
        dac.append([((m2.word(r.state, base + 8 * k + 4 * c) or 0) ^ 0x80000000) - 0x80000000
                    for k in range(32) for c in (0, 1)])
        state = r
    ok = halt is None
    words, got = [0] * 4, []
    if ok:
        ent = dsp.SMP_POOL_DDR + 8 + 16 * slot
        words = [m2.word(state.state, ent + 4 * k) or 0 for k in range(4)]
        for k in range(words[1] // 2):
            w = m2.word(state.state, words[0] + 4 * k) or 0
            for h in (w & 0xFFFF, w >> 16):
                got.append((h - 65536 if h >= 32768 else h) / 32768.0)
    q = lambda x: max(-32768, min(32767, int(min(0.999969, max(-1.0, x)) * 32768.0))) / 32768.0   # noqa: E731
    # the tap the recorder reads in block b is block b - 1's mix: block 0 records the tap as
    # the snapshot left it, then the mix of blocks 0 .. n - 2
    want = [q((mixL[k] + mixR[k]) * 0.5) for k in range(32 * (n - 1))]
    close = ok and len(got) >= 32 * n and max(abs(a - b) for a, b in zip(got[32:32 * n], want)) <= 2 / 32768
    # the preview: frames [0, 32 n) at a quarter level (v0.47), 32 a block from block n + 1's master mix
    pv_ok = False
    if ok and len(dac) > n + 2:
        diffs = []
        for j, b in enumerate((n + 1, n + 2)):
            for k in range(32):
                f = 32 * j + k
                for c, mx in ((0, mixL), (1, mixR)):
                    heard = dac[b][2 * k + c] / 2147483648.0
                    diffs.append(abs(heard - mx[32 * b + k] - got[f] * 0.25))
        pv_ok = max(diffs) < 1e-4 and max(abs(x) for x in got[:64]) > 0.05
    f32 = lambda x: V.bits_f32(bits(x))         # noqa: E731  (as the DSP holds it)
    # v0.43 (the runner's G3 and G12): stock's pan stage now writes the voices' stereo buffers (they stayed zero
    # under the pinned runner, so the tap equalled the poked mix bit for bit), and the master-mix call adds them:
    # the tap is the poked mix plus what the stock voices sound. Held to the poked mix within 1e-6 (measured:
    # 3e-8, a float's rounding of the near-silent voices) on the blocks before the recording plays back on its
    # ONESHOT track (from block n + 5 the slot's own playback is in the mix, as it is on the unit)
    tap_ok = ok and len(taps) >= n + 4 and all(
        all(abs(t[k] - f32(mixL[32 * b + k])) <= 1e-6 and abs(t[32 + k] - f32(mixR[32 * b + k])) <= 1e-6
            for k in range(32)) for b, t in enumerate(taps[:n + 4]))
    back = max((abs(x) for x in played), default=0.0)
    checks = {
        "every block ran, through the per-block routine and the driver's master-mix call": ok,
        "the MAIN tap is each block's whole master mix, as the master-mix call takes it (within 1e-6 of the mix "
        "poked, before its own playback)": tap_ok,
        "MAIN, L+R, into SAMP 6 (a regular slot): its entry, 32 n frames, int16 in the recordings' area":
            ok and words[0] == dsp.SMP_POOL_DDR + SM.REC_OFFSET + 0x8000 * 512 and words[1] == 32 * n
            and words[3] & 0xFF == SM.FMT_I16,
        "the recording is the mix, one block late, within 2 LSB, and not silence":
            bool(close) and max(abs(x) for x in got[32:32 * n]) > 0.2,
        "TRIM's preview (FUNC + YES): the SPORT page carries the mix plus the recording at a quarter level (v0.47)": pv_ok,
        "the slot plays on a ONESHOT track once the count covers it": back > 0.05,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"halt": halt, "entry": [hex(w) for w in words], "back_peak": round(back, 4),
                        "blocks": len(taps)}}


def park_through_handler(init) -> dict:
    """2026-12-23 (from DN2 mk2): the per-frame handler (sw 0x1c9d6b) run whole, as the audio task calls it, up to the engine's entry (sw 0x1c2712),
    a frame with a note on voice 1 in the page it is about to read -> {page: (R12 at the engine, the blocks park.asm got past its bounds, its GATE)}.
    The other checks give the call its address themselves: until this day one no unit has, which park.asm's bounds had been written for"""
    out = {}
    for page in (0, 1):
        i7 = m2.word_reg(init, "I7")
        r = init.fresh_call(0x1C9D6B, regs={"I6": i7, "I7": i7 - 16, "MODE1": 0}, return_address=0x123456)
        s = r.state
        at = 0x2C29D0 + (page << 12)
        m2.poke(s, 0x2C0450, page)                     # the page the link has just filled (sw 0x1ca020)
        for k in range(0, 0xABC, 4):
            m2.poke(s, at + k, 0)
        m2.poke(s, at, 3)                              # the command: a block
        m2.poke(s, at + 32, 1 << 16)                   # mask 34: a note on voice 1
        m2.poke(s, dsp.PARK_STATE_L2, 0)               # its MAGIC: a clean start
        got = []
        fx.run(r, 60_000, m4.fixups({0x1C2712: lambda q: got.append(m2.word_reg(q, "R12"))}), stop_at={0x1C2715})
        out[page] = (got[0] if got else None, m2.word(r.state, dsp.PARK_STATE_L2 + 16), m2.word(r.state, dsp.PARK_STATE_L2 + 4))
    return out


def step_jstrike(init, sound, machines) -> dict:
    """0.62-t15 (REVIEW-v0.62-t15 B9): the guard's table of what a JUNCTION strike costs (junction.program.EXPECT, LAYER_EXPECT), held against the
    strikes themselves: every type on its heavy panel and on JSTRIKE_N random ones (every knob but TYPE and TUNE), one struck every other block over
    the last, each strike's whole block timed on the unit's clock (x 1.28, L2 4 and DDR 10 by 0.95), from its admission to its cost read. The table
    must cover the dearest one, and must not be more than TOO_MUCH over it: CLAP's stood at 91,000 from before the drums were made lighter, and the
    guard refused claps that would have fitted (0.62-t13 and before; t14's dlall)"""
    import random
    from dnfw.junction import bench as DB, program as DPg     # noqa: PLC0415
    from dnfw.perc import guard as G                          # noqa: PLC0415
    N, TOO_MUCH, SLACK, P = int(os.environ.get("JSTRIKE_N", 40)), 1.25, 6_000, 666_667
    sites = set(_after_emuclk("fascia"))
    counts, undo = _count_memory()
    counts["on"] = True
    rnd, checks, out = random.Random(9), {}, {}

    def unit(r):
        return 1.28 * (getattr(r, "steps_n", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"]))

    def costs(panels):
        now, tm = {"b": 0}, {}

        def clock(r):
            tm.setdefault(now["b"], []).append(unit(r))
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((now["b"] + 1) * P + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def frame(b):
            now["b"] = b
            i = max(0, min(len(panels) - 1, b // 2 - 1))
            return dd_frame(sound, machines, {0: (panels[i], 40.0 + (7 * i) % 40)}, trig=(0,) if b >= 2 and not b % 2 else ())
        rr = run_blocks(init, frame, 2 + 2 * len(panels), extra_hooks={dsp.PERC_SW: at_perc, **{a_: clock for a_ in sites}})
        rr.pop("state", None)
        return [tm[2 + 2 * i][-2] - tm[2 + 2 * i][0] for i in range(len(panels))] if rr["ok"] else None
    for ty in DB.LV.TYPES:
        layer = DPg.LAYER_EXPECT.get(ty)
        groups = {"": [], " with its layer": []}
        for k in range(N + 1):
            kn = DB.panel_knobs(ty, **JN_PANEL) if not k else DB.panel_knobs(ty, **{c: rnd.choice((0, 127, rnd.randrange(128))) for c in DB.DM.CONTROLS[2:]
                                                                              if c in DB.LV.KNOBS or c in DB.LV.STRUCT})
            if layer:
                at = DB.DM.CONTROLS.index(layer[0])
                for nm, v in (("", rnd.randrange(layer[1] + 1)), (" with its layer", rnd.randrange(layer[1] + 1, 128))):
                    groups[nm].append([v if i == at else x for i, x in enumerate(kn)])
            else:
                groups[""].append(kn)
        for nm, panels in groups.items():
            if not panels:
                continue
            table = layer[2] if nm else max(DPg.EXPECT[ty], DPg.EXPECT_CAP.get(ty, 0))
            c = costs(panels)
            checks[f"{ty}{nm}: every block returns"] = c is not None
            if c is None:
                continue
            c = [round(x) for x in c]
            out[ty + nm] = {"table": table, "heavy": c[0], "most": max(c), "median": sorted(c)[len(c) // 2]}
            print(f"    jstrike {ty}{nm}: the table {table}; the heavy panel {c[0]}, the dearest of {len(c)} {max(c)}, the middle one {sorted(c)[len(c) // 2]}", flush=True)
            checks[f"{ty}{nm}: the table covers the dearest strike"] = max(c) <= table
            checks[f"{ty}{nm}: and is at most {TOO_MUCH} of it, or {SLACK} over"] = table <= max(TOO_MUCH * max(c), max(c) + SLACK)
    undo()
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_lights(init, sound, machines) -> dict:
    """0.62-t15 (the auditor's F130, F131; REVIEW-v0.62-t15 B1): a note is struck LIGHT when the frame is crowded, in full when it is not, and a
    line on one track is all one or all the other. One SILT (default panel) and one FASCIA 2 (COUPLED) track, six notes, each replacing the last,
    struck in the walk; only the clock (K 1.28), TAIL (348,000) and ENTRY are set, never the guard's own words for the last frame (that is how F130
    passed: every note was LIGHT from v0.62-t13 on). ENTRY 20,000: six full. The voices' room gone: six LIGHT. Four ENTRYs across the edge: from
    the second note on all the same, full below it and LIGHT above."""
    from dnfw.fascia2 import bench as B2                     # noqa: PLC0415
    from dnfw.perc import guard as G                         # noqa: PLC0415
    from dnfw.silt import bench as SLB                       # noqa: PLC0415
    from dnfw.fascia import bench as FB                      # noqa: PLC0415
    from dnfw.fascia2 import machines as F2M, slot as F2S    # noqa: PLC0415
    P, K, TAILP, STEP, N = 666_667, 1.28, 348_000, 6, 6
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    notes = (55, 57, 59, 60, 62, 64)

    def fascia(note, trig):
        f = base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
        f.header(FR.MACHINE, 0, FSM.TYPE)
        for c, w in B2.words(B2.panel(BODY="COUPLED", SPRD=90, DEC=90)).items():
            f.param(0, F2M.SLOTS[c][1], w)
        f.header(FR.NOTE, 0, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, 0, 100 << 8)
        if trig:
            f.trigger(0)
        return f.to_bytes()
    kn = SLB.panel_knobs()
    engines = {"SILT": (30, SLP.FULL_NOTE, "silt_light", lambda n, tr: sl_frame(sound, machines, {0: (kn, n, 110)}, trig=(0,) if tr else ())),
               "FASCIA 2": (2, F2S.FULL_NOTE, "light", fascia)}

    def line(name, entry, late=(None, 0)):
        warm, _full, word, frame = engines[name]
        hits = [warm + STEP * i for i in range(N)]
        now, seen = {"b": 0}, {}

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((now["b"] + 1) * P + (late[1] if now["b"] == late[0] else 0) + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            b = now["b"]
            x = late[1] if b == late[0] else 0
            seen[b] = (((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF, m2.word(r.state, G.LIMIT) or 0,
                       (m2.word(r.state, FSC_L.cost) or 0) & G.COST_MASK)
            m2.poke(r.state, G.TAIL, TAILP)
            m2.poke(r.state, G.MARK0, ((b + 1) * P + x - entry) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int((b + 1) * P + x + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def frames(b):
            now["b"] = b
            return frame(notes[max(0, sum(1 for h in hits if h <= b) - 1)], b in hits)
        rr = run_blocks(init, frames, warm + STEP * N, extra_hooks={dsp.PERC_SW: at_perc, **{x: clock for x in sites}})
        got = []
        for h in hits:                                       # (the block after the strike: a slot struck again strikes one later)
            x = rr["fsc"][h + 2].get(0, {}) if h + 2 < len(rr["fsc"]) else {}
            got.append(x.get(word))
        heard = bool(rr["ok"]) and V.peak(rr["fsc"][hits[-1] + 2][0]["out"]) > 1e-5
        end, limit, own = seen[hits[1]]
        return got, heard, limit - (end - own - entry)       # LIMIT less everything in the frame but ENTRY and this slot's note
    def chord(entry, n=8):
        """N SILT tracks struck on one block, nothing before them: -> which are LIGHT, by track, and the room the frame had"""
        now, seen = {"b": 0}, {}
        warm = 30

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((now["b"] + 1) * P + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            b = now["b"]
            seen[b] = (((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF, m2.word(r.state, G.LIMIT) or 0)
            m2.poke(r.state, G.TAIL, TAILP)
            m2.poke(r.state, G.MARK0, ((b + 1) * P - entry) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int((b + 1) * P + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def frames(b):
            now["b"] = b
            return sl_frame(sound, machines, {t: (kn, 45.0 + 3 * t, 110) for t in range(n)}, trig=tuple(range(n)) if b == warm else ())
        rr = run_blocks(init, frames, warm + 4, extra_hooks={dsp.PERC_SW: at_perc, **{x: clock for x in sites}})
        end, limit = seen[warm]
        return [rr["fsc"][warm + 2].get(t, {}).get("silt_light") for t in range(n)], limit - (end - entry)
    checks, numbers = {}, {}
    # (REVIEW-v0.62-t15 B8) eight SILT notes on one block: room for three full ones and no more: the first three full, the rest LIGHT; with room for all: none
    room0 = chord(0)[1]
    for want in (3, 1):
        entry = room0 - G.LIGHT_SPARE - SLP.FULL_NOTE * want - SLP.FULL_NOTE // 2
        got, _r = chord(entry)
        numbers[f"chord, room for {want}"] = (entry, got)
        print(f"    eight SILT notes at once, room for {want}: ENTRY {entry}: LIGHT {got}", flush=True)
        checks[f"eight SILT notes at once, room for {want} full: the first {want} full, the rest LIGHT"] = got == [0] * want + [1] * (8 - want)
    for name, (_w, full, _word, _f) in engines.items():
        got, heard, room = line(name, 20_000)
        edge = room - full - G.LIGHT_SPARE                   # the ENTRY where a full note leaves LIGHT_SPARE
        rows = {"20000": got}
        checks[f"{name}: with room, six notes in full, heard"] = heard and got == [0] * N
        top, _h, _r = line(name, edge + 30_000)
        rows[str(edge + 30_000)] = top
        checks[f"{name}: crowded, six notes LIGHT"] = top == [1] * N
        # (0.62-t16, the auditor's F139, report 74) one block 60,000 late, the frame 30,000 under the edge: the note tested on it has 30,000 too little
        # and is LIGHT; tested on the block after, a whole frame is there again: full. Until trial BL both were the other way round
        h3 = _w + STEP * 3 + (name == "FASCIA 2")            # (the block note 3 is tested on: SILT's own strike block, FASCIA 2's the one after)
        for where, at, want in (("the late block", h3, [0, 0, 0, 1, 0, 0]), ("the block after a late one", h3 - 1, [0] * N)):
            got, _h, _r = line(name, edge - 30_000, (at, 60_000))
            rows[where] = got
            checks[f"{name}: tested on {where}: {want}"] = got == want
        side = {}
        for d in (-6_000, -2_500, 2_500, 6_000):
            side[d] = line(name, edge + d)[0]
            rows[str(edge + d)] = side[d]
        checks[f"{name}: across the edge a line is one or the other from its second note on"] = all(len(set(x[1:])) == 1 for x in side.values())
        checks[f"{name}: in full 6,000 before the edge, LIGHT 6,000 past it"] = side[-6_000][1:] == [0] * (N - 1) and side[6_000][1:] == [1] * (N - 1)
        numbers[name] = {"edge": edge, "light by ENTRY": rows}
        print(f"    {name}: the edge at ENTRY {edge}; LIGHT by ENTRY: {rows}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}


def park_sum(raw: bytes, t: int) -> int:
    """park.asm's sum of what a voice of track T hears: MASTER TUNE, its NOTE word, slots 25..65 (scripts/park_pairs.py)"""
    from park_pairs import sums                  # noqa: PLC0415
    h = lambda at: struct.unpack_from("<H", raw, at)[0]                                  # noqa: E731
    return int(sums(t, [h(218 + 146 * t + 2 * i) for i in range(41)] + [h(0xA58), h(2 + 2 * t)]))


def step_park(init, sound, machines) -> dict:
    """2026-12-23 (the owner's conditions for parking silent stock voices): FM TONE, PHASE RESET off (its hardest case: the
    oscillators run free), played, let go, silent until park.asm parks it, then struck again: the next note must be the one an
    unparked voice plays (within 1e-7 of a 0.046 peak at the voice's end, -110 dB or less; park_proof.py has the long runs).
    In tune, so it is FM TONE that sounds (the master tuning, frame +0xa58, left at 0 made every note 0 Hz until then). The
    words park.asm may change are the memory map step's to hold (docs/memmap-footprint.json). PARK VOICES OFF (link.c's fourth SETS word), or no SETS yet (power-on), parks nothing;
    a silence shorter than PARK_BLOCKS (a tremolo's hole in a released note's tail) parks nothing: here twelve blocks of it, then its count moved on;
    a machine not proved (WAVETONE and up, over PARK_TYPES) is never parked. Control: the parked phases left standing
    (park.asm's own state words cleared before each block) must fail the note's test.
    2026-12-24 (DN2 mk2's audit F70): a setting (slot 26, Syn Ratio C) moved and kept while the voice is parked wakes it on that very
    block; moved in the quiet blocks before, it keeps it from parking; either way the next note is the unparked voice's. Until then
    the parked voice never saw the move, and its next note glided from the old value."""
    if not dsp.PARK:
        return {"ok": True, "checks": {"park.asm is not in this build": True}, "numbers": {}}
    first, let_go, second, end = 1, 8, 40, 47
    S = dsp.PARK_STATE_L2
    flt = V.bits_f32
    page = {**machines.get(0, {}), 33: 0}
    i7 = m2.word_reg(init, "I7")
    AGE0, sets = S + 0x40, dsp.SMP_POOL_DDR + SM.SETS_AREA

    def setting(state, *words):                  # the SETS words' first and fourth, as the ColdFire sends them
        s = state.fresh_call(m4.UNPACK, regs={}, return_address=m4.UNPACK_CALLER)
        m2.poke(s.state, sets, words[0])
        m2.poke(s.state, sets + 12, words[1])
        return s
    init = setting(init, SM.SETS_MAGIC, 1)

    STILL0 = getattr(dsp, "PARK_STILL_L2", None)

    def frame(b, typ=0, play=True, turn=None, swap=False):   # TURN: from this block on slot 26 stands elsewhere (SWAP: slots 26 and 28 exchanged)
        f = base_frame(sound, machines, t0=typ, trigger=False)
        f.sound(0, page if typ == 0 else machines.get(typ, {}))
        f.param(0, 85, 2 << 8)
        if turn is not None and b >= turn:
            if swap in ("tune", "note"):
                pass                             # (DN2 mk2's audit F72: what a voice hears beside its page; put below)
            elif swap:
                f.param(0, 26, page[28])
                f.param(0, 28, page[26])
            else:
                f.param(0, 26, 0x6000)
        moved_ = turn is not None and b >= turn
        f.put(0xA58, 4320 if moved_ and swap == "tune" else 4400)
        f.header(FR.NOTE, 0, (91 if b >= second else 86 if moved_ and swap == "note" else 84) << 8)
        if play and b in (first, second):
            f.trigger(0, masks=(34, 38))
        elif play and b == let_go:
            f.trigger(0, masks=(36, 40))
        return f.to_bytes()

    def block(r):
        buf = m2.word(r.state, V.TRACK_BUFFERS) or 0
        return [flt(m2.word(r.state, buf + 4 * k) or 0) for k in range(32)]

    def step(state, b, park, typ=0, play=True, hooks=None, turn=None, swap=False):
        was = m4.PARK
        m4.PARK = park
        try:
            r = m4.unpack_call(state, frame(b, typ, play, turn, swap), i7=i7)
        finally:
            m4.PARK = was
        res = fx.run(r, 8_000_000, m4.fixups(hooks or {}))
        if not (res[0] == "halt" and res[1].pc_sw == m4.UNPACK_RETURN):
            raise RuntimeError(f"block {b}: the run stopped: {res[0]}")
        return r
    parked = lambda r: (m2.word(r.state, S + 8) or 0) & 1                               # noqa: E731
    off = on = ctl = None
    hole = 12                                    # quiet blocks let pass before the count is moved on
    moved = None
    state, b, rows = init, 0, {"off": {}, "on": {}, "ctl": {}}
    try:
        while True:                              # the shared blocks, to the one that parks it
            new = step(state, b, True)
            rows["off"][b] = rows["on"][b] = rows["ctl"][b] = block(new)
            if parked(new):
                break
            if b == 2 and STILL0:                # its page has stood still since block 0: the 192 blocks it must are not played
                new = new.fresh_call(m4.UNPACK, regs={}, return_address=m4.UNPACK_CALLER)
                m2.poke(new.state, STILL0, 0)
            age = m2.word(new.state, AGE0) or 0
            if moved is None and age == hole:
                moved = b
                new = new.fresh_call(m4.UNPACK, regs={}, return_address=m4.UNPACK_CALLER)
                m2.poke(new.state, AGE0, dsp.PARK_BLOCKS - 4)
            state, b = new, b + 1
            if b >= second:
                raise RuntimeError("never parked")
        at = b
        off, on, ctl = state, new, new
        # the switch: the same block with PARK VOICES OFF in the pool's settings words
        switched = {}
        for nm, words in (("OFF", (SM.SETS_MAGIC, 0)), ("no SETS", (0, 1)), ("on", (SM.SETS_MAGIC, 1))):
            sw, got = setting(state, *words), 0
            for q in range(at, at + 3):
                sw = step(sw, q, True)
                got |= parked(sw)
            switched[nm] = got
        for q in range(at, end):
            off = step(off, q, False)
            rows["off"][q] = block(off)
            if q > at:
                on = step(on, q, True)
                rows["on"][q] = block(on)
                ctl = ctl.fresh_call(m4.UNPACK, regs={}, return_address=m4.UNPACK_CALLER)
                m2.poke(ctl.state, S + 0x100, 0)
                ctl = step(ctl, q, True)
                rows["ctl"][q] = block(ctl)
        turned = {}
        for nm, start, first_b, turn in (("while parked", new, at + 1, at + 2), ("just before", state, at, at), ("exchanged", new, at + 1, at + 2),
                                         ("MASTER TUNE", new, at + 1, at + 2), ("NOTE word", new, at + 1, at + 2)):
            xch = {"exchanged": True, "MASTER TUNE": "tune", "NOTE word": "note"}.get(nm, False)              # (the auditor's F128: a plain sum stands when two settings change places)
            u, w, seen, d, d0 = state, start, [], 0.0, 0.0
            if first_b > at:
                u = step(u, at, False)
            for q in range(first_b, end):
                u, w = step(u, q, False, turn=turn, swap=xch), step(w, q, True, turn=turn, swap=xch)
                seen.append((q, parked(w)))
                if q >= second:
                    d = max(d, max(abs(x - y) for x, y in zip(block(u), block(w))))
                    d0 = max(d0, max(abs(x - y) for x, y in zip(block(u), rows["off"][q])))
            turned[nm] = {"parked": [q for q, k in seen if k], "far": d, "the move itself": d0}
        wt, other = init, 0
        for q in range(12):
            wt = step(wt, q, True, typ=1, play=False)
            other |= parked(wt)
    except RuntimeError as e:
        return {"ok": False, "checks": {"every block ran and the voice parked": False}, "numbers": {"halt": str(e)}}
    through = park_through_handler(init)
    # the sum itself, on all sixteen tracks (0.62-t15): the scene above plays track 0, and an odd track's page lies half a word off
    # (until then slots 64 and 65 exchanged stood there). park_sum is what scripts/park_pairs.py tries every pair of settings on
    import random                                # noqa: PLC0415
    rnd, sums_ok = random.Random(62), []
    for _ in range(2):
        f = base_frame(sound, machines, t0=0, others={t: 0 for t in range(1, 16)})
        for t in range(16):
            for sl in range(25, 66):
                f.param(t, sl, rnd.randrange(65536))
            f.header(FR.NOTE, t, rnd.randrange(65536))
        f.put(0xA58, rnd.randrange(4000, 4800))
        raw = f.to_bytes()
        was = m4.PARK
        m4.PARK = True
        try:
            rs = m4.unpack_call(init, raw, i7=i7)
        finally:
            m4.PARK = was
        fx.run(rs, 8_000_000, m4.fixups({}))
        sums_ok.append([(m2.word(rs.state, dsp.PARK_PSUM_L2 + 4 * t) or 0) == park_sum(raw, t) for t in range(16)])
    peak = lambda x: max(map(abs, x))                                                    # noqa: E731
    far = lambda k: max(abs(x - y) for q in range(second, end) for x, y in zip(rows["off"][q], rows[k][q]))   # noqa: E731
    note = [x for q in range(second + 3, end) for x in rows["off"][q]]
    ups = [k for k in range(1, len(note)) if note[k - 1] < 0 <= note[k]]
    hz = 48000 * (len(ups) - 1) / (ups[-1] - ups[0]) if len(ups) > 2 else 0.0
    want = 440 * 2 ** ((91 - 69) / 12)
    checks = {
        "it sounds, and in tune (the note sent, or an octave of it)": peak(note) > 0.01 and min(abs(hz / (want * k) - 1) for k in (0.5, 1, 2)) < 0.03,
        "it is parked in the silence, three blocks or more, and unparked by the note": at <= second - 3 and not parked(on),
        "the next note is the unparked voice's, within 1e-7": far("on") <= 1e-7,
        "control: the phases left standing, the same note differs": far("ctl") > 1e-3,
        "PARK VOICES OFF parks nothing, nor does a DSP the settings have not reached; on, the same blocks park it": switched == {"OFF": 0, "no SETS": 0, "on": 1},
        f"twelve silent blocks park nothing; it takes {dsp.PARK_BLOCKS} (a second)": moved is not None and dsp.PARK_BLOCKS * 32 >= 48000,
        f"stock's own handler hands park.asm each receive page, and it acts on it: {through}": all(
            v == (0x2C29D0 + (k << 12), 1, 1) for k, v in through.items()),
        "two settings exchanged on one block wake it too, and the next note is the unparked voice's (F128)":
            turned["exchanged"]["parked"] == [at + 1] and turned["exchanged"]["far"] <= 1e-7 and turned["exchanged"]["the move itself"] > 1e-3,
        "MASTER TUNE turned, or the NOTE word moved with no trigger, while it is parked wakes it on that block (DN2 mk2's F72)": all(
            turned[n_]["parked"] == [at + 1] for n_ in ("MASTER TUNE", "NOTE word")),
        "the page's sum is the reference's on all sixteen tracks": all(all(x) for x in sums_ok),
        "a machine over PARK_TYPES (WAVETONE) is never parked": dsp.PARK_TYPES >= 1 or not other,
        "a setting moved while it is parked wakes it on that block; one moved just before keeps it from parking (F70)":
            turned["while parked"]["parked"] == [at + 1] and turned["just before"]["parked"] == [],
        "and the next note is the unparked voice's, within 1e-7 (the move itself is heard: over 1e-3)": all(
            v["far"] <= 1e-7 and (v["the move itself"] > 1e-3 or n_ == "NOTE word") for n_, v in turned.items()),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"parked_at": at, "turned": turned, "far": far("on"), "control": far("ctl"), "sums": [sum(x) for x in sums_ok], "peak": round(peak(note), 4), "hz": round(hz, 1)}}


def step_chrest(sound, machines, snap, m2mach, dk) -> dict:
    """2026-12-26 (docs/stability/idle-chain.md): chrest.asm against stock's own code: the same frames on the build and on the build with stock's three
    instructions back. Six FASCIA tracks and ten silent; OVER (slot 98) and the sends (85 to 88) up, down and on every other block, both routings (99), a
    retrigger. After every block every word of the fast memory outside the stack is the same (a 0 of either sign is one), and at least 15,000 instructions
    are saved. Control: the sends' gains made 0 under the skip's nose on one block, and it is seen."""
    from dnfw.image import bootstream          # noqa: PLC0415
    vib = fsc_audition()["03_vibraphone"][0]
    plain = bytearray(dsp.section7(m1.dn2_section7(m4.IMAGE)))
    for site, stock_i, _ours in dsp.chrest_jumps():
        bootstream.write_span(plain, dsp.code_load(site), stock_i)
    N, NB, OVER, ROUTE, SENDS = 6, 30, 98, 99, (85, 86, 87, 88)

    def words(b):
        w = [(t, OVER, 0x5000 if 4 <= b < 8 else (0x2000 if b % 2 else 0) if 16 <= b < 22 else 0x3000 if 25 <= b < 27 else 0) for t in (0, 3, 7, 12)]
        w += [(t, ROUTE, 0x7F00 if 11 <= b < 15 or b >= 23 else 0) for t in (0, 3, 7, 12)]
        return w + [(t, s, 0x4000 + 0x700 * k if 5 + k <= b < 12 or (17 <= b < 22 and b % 2) else 0) for t in (1, 3, 9) for k, s in enumerate(SENDS)]

    def one(state, b, i7, blind=False):
        f = FR.Frame(bytearray(fsc_frame(sound, machines, {t: (vib, 50.0 + 3 * t, 1.0) for t in range(N)}, trig=tuple(range(N)) if b in (1, 14) else ())))
        for t, s, w in words(b):
            f.param(t, s, w)
        r = m4.unpack_call(state, f.to_bytes(), i7=i7)

        def zero(q):
            for n in ("R0", "R1", "R2", "R4", "R7", "R15"):
                q.state.uregs[fx.UREG_CODES[n]] = fx.Const(0)
        res = fx.run(r, 3_000_000, fixups({dsp.SENDS_SITE_SW: zero} if blind else None))
        if res[0] not in ("stop", "return", "ret") and res[2] >= 3_000_000:
            raise RuntimeError(f"chrest, block {b}: {res[0]}")
        return r, res[2]
    a, c = (init_on(snap, m2mach, Image(dk, x), warm=True) for x in (dsp.section7(m1.dn2_section7(m4.IMAGE)), bytes(plain)))
    i7 = m2.word_reg(a, "I7")
    bad, saved, heard, seen = [], [], 0.0, None
    for b in range(NB):
        a2, na = one(a, b, i7)
        if b == 8:                                # (the control, on a copy of the same block)
            ctl, _n = one(a, b, i7, blind=True)
        c, nc = one(c, b, i7)
        saved.append(nc - na)

        def differ(x):
            out = 0
            for at in (*range(0x240000, 0x2FF000, 4), *range(0x8045A000, 0x8045B000, 4), *range(0x804ACF00, 0x804AD800, 4)):   # (and the one-poles' and the tracks' blocks)
                u, v = m2.word(x.state, at) or 0, m2.word(c.state, at) or 0
                out += u != v and (u | v) & 0x7FFFFFFF != 0
            return out
        a = a2
        if differ(a):
            bad.append(b)
        if b == 8:
            seen = differ(ctl)
        heard = max(heard, V.peak([V.bits_f32(m2.word(c.state, at) or 0) for at in range(0x257EE8, 0x258EE8, 4)]))
    print(f"    chrest: {NB} blocks, {len(bad)} differ {bad[:6]}; saved {min(saved)} to {max(saved)} instructions a block; the control differs at {seen} words; peak {heard:.4f}", flush=True)
    # the guard's side (the Stability Auditor's report 79, section 3; guard.chain_expect): sixteen overdrives, then sixteen tracks' sends, up in one frame: that
    # frame's TAIL is their price more, the frames after it not (TAIL held at 300,000 here: on the unit it has measured them by then); going down costs nothing
    from dnfw.perc import guard as G          # noqa: PLC0415
    from dnfw.waverider import fxrest as FX   # noqa: PLC0415
    P, now, w, tailx = 666_667, {"b": 0}, init_on(snap, m2mach, Image(dk, dsp.section7(m1.dn2_section7(m4.IMAGE))), warm=True), []

    def clock(r):
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((now["b"] + 1) * P + 1.28 * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        m2.poke(r.state, G.MARK0, (now["b"] + 1) * P)
        m2.poke(r.state, G.MARK, (now["b"] + 1) * P + 200_000)
        m2.poke(r.state, G.TAIL, 300_000)
    hooks = {dsp.PERC_SW: at_perc, **{x: clock for n in ("perc", "smp", "fascia") for x in _after_emuclk(n)}}
    for b in range(14):
        now["b"] = b
        f = FR.Frame(bytearray(fsc_frame(sound, machines, {0: (vib, 50.0, 1.0)}, trig=(0,) if b == 1 else ())))
        for t in range(16):
            f.param(t, OVER, 0x5000 if 4 <= b < 9 or (b >= 11 and t < 3) else 0)
            f.param(t, 86, 0x4000 if 6 <= b < 9 else 0)
        w = m4.unpack_call(w, f.to_bytes(), i7=i7)
        fx.run(w, 3_000_000, fixups(hooks))
        tailx.append(m2.word(w.state, FX.TAILX) or 0)
    base, W = tailx[3], G.CHAIN_WAKE
    more = [x - base for x in tailx[2:]]
    print(f"    chrest: the tail asked for, blocks 2 to 13, over {base}: {more}", flush=True)
    checks = {"sixteen overdrives waking: their price set aside in that very frame, once (blocks 5, 7), three at 12, nothing on the way down":
              base > 299_000 and more == [0, 0, 0, 16 * W, 0, 16 * W, 0, 0, 0, 0, 3 * W, 0],
              "every word of the fast memory as with stock's own code, every block": not bad, "at least 15,000 instructions fewer a block": min(saved) >= 15_000,
              "the scene sounds": heard > 1e-4, "control: sends cut wrongly are seen": bool(seen)}
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"saved": saved, "control": seen}}


def step_felt(sound, machines, snap, m2mach, dk) -> dict:
    """0.62-t20 (the owner's, 2026-12-29): FELT (dnfw.felt), the DSP's filter number 7. On a stock machine with filter type 6, FREQ moving and RESO
    high, a second strike: felt.asm runs once a FELT track a block, its output and states are the model's (dnfw.felt.program.run on the DSP's
    memory at its entry) word for word, and the chain gets back every register it must keep. A track changed Lowpass 4 -> FELT -> Lowpass 4 while it
    sounds stays finite and bounded (a change lands a block late, as between stock's own types). All six stock types: the same buffers and the same
    instructions with FELT's five patches as with stock's words there, and no more L2 or DDR accesses (32 fewer a block: the two tables are in L1).
    FELT against Lowpass 4, one track and sixteen: at most FELT_ROOM instructions a voice a block more and one read of each of its buffer's 32 words:
    the walk's own check of a slot on filter type 6 (fascia.program's sanitize), before the filter"""
    from dnfw.felt import program as FP             # noqa: PLC0415
    from dnfw.image import bootstream               # noqa: PLC0415
    from dnfw.perc.dsl import Mem as Mem_           # noqa: PLC0415
    FELT_ROOM, FELT_MOST, N = 80, 2_300, 8          # (measured 65.5 and 2,130; the owner's limit a voice a block is 3,500)
    keep = [f"R{r}" for r in FP.KEPT] + [f"I{i}" for i in (0, 1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15)] + \
        ["M0", "M1", "M2", "M3", "M5", "M6", "M7", "L4"]
    built = dsp.section7(m1.dn2_section7(m4.IMAGE))
    plain = bytearray(built)
    for _what, at, stock_b, ours in dsp.felt_patches():
        assert bootstream.read_span(built, at, len(ours)) == ours
        bootstream.write_span(plain, at, stock_b)
    inits = {w: init_on(snap, m2mach, Image(dk, x)) for w, x in (("built", built), ("plain", bytes(plain)))}
    seen, bad, peak, checks, numbers = [], [], [0.0], {}, {}
    saw = [0.0, 0, [], []]                              # (a saw's level or 0, its next sample, what went in, what came out)

    def frame(ftype, b, tracks=1, reso=100):
        f = FR.init_frame(sound, 1, cf_filter=ftype, trigger=b in (0, 5),
                          track0={**machines.get(1, {}), 67: (90 + 3 * (b % 12)) * 256, 68: reso * 256, 69: 0x5000, 79: 0})
        for t in range(1, tracks):
            f.header(FR.MACHINE, t, 1)
            f.header(FR.FILTER, t, ftype)
            f.sound(t, {**machines.get(1, {}), 67: 100 * 256, 68: reso * 256, 69: 0x5000, 79: 0})
            if b in (0, 5):
                f.trigger(t)
        return f.to_bytes()

    def enter(r):
        st = r.state
        s = (m2.word(st, m2.word_reg(r, "I6") - 20) + m2.word_reg(r, "I11")) & 0xFFFFFFFF
        buf = m2.word_reg(r, "I5")
        if saw[0]:                                      # a note of ours in the track's 32 floats (report 93, F169: the frame's own is +-0.1 at 24 kHz)
            for i in range(32):
                v = saw[0] * (2 * ((saw[1] * 220 / 48000) % 1) - 1)
                saw[1] += 1
                saw[2].append(v)
                m2.poke(st, buf + 4 * i, struct.unpack("<I", struct.pack("<f", v))[0])
        mem = Mem_(lambda x: m2.word(st, x) or 0)
        steps = FP.run(mem, s, buf, dsp.FELT_WORDS_DM).steps + 2 * len(FP.KEPT) + 5
        seen.append({"steps": steps, "want": dict(mem.w), "regs": {n: m2.word_reg(r, n) for n in keep}, "buf": buf})

    def leave(r):
        if not seen or "done" in seen[-1]:
            return
        e, st = seen[-1], r.state
        e["done"] = True
        diff = {hex(x): (hex(v), hex(m2.word(st, x) or 0)) for x, v in e["want"].items() if (m2.word(st, x) or 0) != v}
        moved = {n: (v, m2.word_reg(r, n)) for n, v in e["regs"].items() if m2.word_reg(r, n) != v}
        if diff or moved:
            bad.append((len(seen), list(diff.items())[:4], moved))
        peak[0] = max(peak[0], max(map(abs, m2.floats(st, e["buf"], 32))))
        if saw[0]:
            saw[3].extend(m2.floats(st, e["buf"], 32))
    hooks = {dsp.FELT_SW: enter, dsp.FILTER_LOOP[0]: leave}
    r = run_blocks(inits["built"], lambda b: frame(dsp.FELT_TYPE, b), N, extra_hooks=hooks)
    checks[f"one FELT track, {N} blocks: felt.asm once a block"] = r["ok"] and len(seen) == N
    checks["... its words are the model's and the chain's registers come back"] = bool(seen) and not bad and all("done" in e for e in seen)
    checks["... and it sounds"] = peak[0] > 1e-3
    numbers["felt.asm, instructions a voice a block"] = max((e["steps"] for e in seen), default=0)
    checks[f"... at most {FELT_MOST:,} instructions a voice a block"] = 0 < numbers["felt.asm, instructions a voice a block"] <= FELT_MOST
    print(f"    felt: {len(seen)} blocks, peak {peak[0]:.3f}, not the model's: {bad[:2] or 'none'}", flush=True)
    seen.clear()
    r = run_blocks(inits["built"], lambda b: frame(1 if b % 4 < 2 else dsp.FELT_TYPE, b, reso=127), 12, extra_hooks=hooks)
    top = max((abs(x) for b in r["buffers"] for x in b[0]), default=9e9) if r["ok"] else 9e9
    checks["Lowpass 4 and FELT by turns at full RESO: the model's words, finite, peak under 0.5"] = r["ok"] and len(seen) == 5 and not bad and top < 0.5
    print(f"    felt: changed by turns, {len(seen)} blocks of FELT, peak {top:.3f}", flush=True)
    # a note where notes are: a 220 Hz saw at a full voice (0.099, past the knee at its edges) and at a tenth (under it)
    for level in (0.099, 0.0099):
        seen.clear()
        saw[:] = [level, 0, [], []]
        r = run_blocks(inits["built"], lambda b: frame(dsp.FELT_TYPE, b, reso=64), 16, extra_hooks=hooks)
        a, b_ = ([v - sum(x[-436:]) / 436 for v in x[-436:]] if len(x) >= 436 else [0.0] for x in (saw[2], saw[3]))     # (two cycles of it)
        lost = 10 * math.log10(max(sum(v * v for v in b_), 1e-20) / max(sum(v * v for v in a), 1e-20))
        print(f"    felt: a 220 Hz saw at {level}: {len(seen)} blocks, not the model's: {bad[:2] or 'none'}, its level {lost:+.2f} dB, mean "
              f"{sum(saw[3][-436:]) / 436:+.5f}", flush=True)
        checks[f"a 220 Hz saw at {level}: the model's words, and it comes through within 3 dB"] = r["ok"] and len(seen) == 16 and not bad and abs(lost) < 3
    saw[0] = 0.0

    # REVIEW-v0.62-t20 B2, B3: S, the record the two share. The turns again where a stale state rings longest (FREQ 30, RESO 127, a change on the
    # block after a strike too), against the louder of the two alone; a control: FELT's last states left in the words Lowpass 4 starts from
    where = []

    def low_frame(ftype, b):
        f = FR.init_frame(sound, 1, cf_filter=ftype, trigger=b in (0, 5, 13),
                          track0={**machines.get(1, {}), 67: (30 + (b % 5)) * 256, 68: 127 * 256, 69: 0x5000, 79: 0})
        return f.to_bytes()

    came = []                                           # (S[5..8], S[17], S[18] as each block of FELT finds them)

    def at_loop(r):
        where.append((m2.word(r.state, m2.word_reg(r, "I6") - 20) + m2.word_reg(r, "I11")) & 0xFFFFFFFF)
        came.append([m2.word(r.state, where[-1] + 4 * w_) or 0 for w_ in (5, 6, 7, 8, 17, 18, 1)])

    def turns(types, spoil=None):
        """24 blocks, a block's filter type TYPES(b), one at a time: (the peak, the outputs' words, S's 59 words after each); SPOIL(state, S, b)
        before a block"""
        st, pk, out, recs = inits["built"], 0.0, [], []
        for b in range(24):
            if spoil and b:
                spoil(st.state, where[0], b)
            rr = run_blocks(st, lambda _b, b=b: low_frame(types(b), b), 1, extra_hooks={dsp.FELT_SW: at_loop})
            if not rr["ok"]:
                return 9e9, out, recs
            st = rr["state"]
            pk = max(pk, max(map(abs, rr["buffers"][0][0])))
            out.append(list(rr["buffers"][0][0]))
            recs.append([m2.word(st.state, where[0] + 4 * w_) for w_ in range(59)])
        return pk, out, recs
    OURS = {*range(5, 13), 17, 18}                      # the words FELT writes
    twos = lambda b: 1 if b % 4 < 2 else dsp.FELT_TYPE           # noqa: E731  (a change lands a block late: at b % 4 = 3 and 1)
    run_blocks(inits["built"], lambda b: low_frame(dsp.FELT_TYPE, b), 2, extra_hooks={dsp.FELT_SW: at_loop})      # (where S is)
    came.clear()
    fe_, _, rec_f = turns(lambda b: dsp.FELT_TYPE)
    fresh_ = [c_ for c_ in came if c_[4] == c_[5] == c_[6]]              # (stock's setup has just written G in both: a strike, or a change's block)
    going = [c_ for c_ in came if not c_[4] == c_[5] == c_[6]]
    lp_, out_l, rec_l = turns(lambda b: 1)
    by2, out_2, rec_2 = turns(twos)
    by3, _, _ = turns(lambda b: 1 if b % 6 < 3 else dsp.FELT_TYPE)

    def fill(when):
        def f(st, s_, b):
            for i_ in sorted(OURS) if b % 2 == when else ():
                m2.poke(st, s_ + 4 * i_, 0x3F000000 + 4099 * b + i_)
        return f
    _, out_c, rec_c = turns(twos, fill(1))              # the blocks a change lands on: stock's setup clears the record first
    _, out_n, _ = turns(twos, fill(0))                  # the control: the blocks between, where nothing clears it
    moved = sorted({w_ for x, y in zip(rec_f, rec_l) for w_ in range(59) if x[w_] != y[w_]})
    print(f"    felt: FREQ 30, RESO 127: peak on Lowpass 4 {lp_:.4f}, FELT {fe_:.4f}, by twos {by2:.4f}, by threes {by3:.4f}; the record's words that differ "
          f"between a note on FELT and the same on Lowpass 4: {moved}; FELT's words filled with 0.5 before a change's block: the output "
          f"{'the same' if out_c == out_2 else 'NOT the same'}, before the block after: {'the same' if out_n == out_2 else 'not the same'}", flush=True)
    checks["Lowpass 4 and FELT by turns at FREQ 30: never over 1.5 times the louder of the two alone"] = 0 < max(by2, by3) <= 1.5 * max(lp_, fe_)
    checks["the words FELT writes are cleared by stock's setup when the type changes, both ways (what was in them is not heard)"] = \
        len(out_2) == 24 and out_c == out_2 and rec_c == rec_2
    checks["... and filled a block later they are (the control)"] = out_n != out_2
    # what else differs is stock's loop's own: six coefficients' last and next values and their steps (17..19, 24..26 and on by 7). Its setup writes them at
    # a strike and a change, over FELT's two; it clears S[5..8] with them, which is what tells FELT to start afresh and not to glide from them
    loop = {17 + 7 * n_ + i_ for n_ in range(6) for i_ in range(3)}
    checks["a note on FELT leaves every other word of the record (FREQ, RESO, the envelope and their smoothing) as Lowpass 4 does"] = \
        len(rec_f) == 24 and OURS <= set(moved) <= OURS | loop
    checks["... and where stock's setup has written over FELT's kept kx and kz it has cleared the last corners too: FELT starts afresh there, and only there"] = \
        len(fresh_) >= 3 and len(going) >= 12 and not any(any(c_[:4]) for c_ in fresh_) and all(all(c_[:4]) for c_ in going)
    counts, undo = _count_memory()
    counts["nohook"] = True

    def cost(which, ftype, tracks, blocks):
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        counts["on"] = True
        rr = run_blocks(inits[which], lambda b: frame(ftype, b, tracks), blocks)
        counts["on"] = False
        return rr["ok"], rr.get("instructions", 0), counts["L2"], counts["DDR"], rr.get("buffer_bits")
    try:
        for t in range(6):
            a_, b_ = cost("plain", t, 1, 2), cost("built", t, 1, 2)
            checks[f"stock's {FR.FILTER_NAMES[t]}: the same output and instructions as without FELT, no more memory accesses"] = \
                bool(a_[0] and b_[0]) and a_[4] == b_[4] and a_[1] == b_[1] > 0 and b_[2] <= a_[2] and b_[3] <= a_[3]
            numbers[FR.FILTER_NAMES[t]] = a_[1:4]
            if a_[1:4] != b_[1:4]:
                print(f"    felt: {FR.FILTER_NAMES[t]}: without {a_[1:4]}, with {b_[1:4]}", flush=True)
        for n in (1, 16):
            lp, fe = cost("built", 1, n, 4), cost("built", dsp.FELT_TYPE, n, 4)
            d = [round((y - x) / 4 / n, 1) for x, y in zip(lp[1:4], fe[1:4])]
            numbers[f"{n} FELT less {n} Lowpass 4, a voice a block (instructions, L2, DDR)"] = d
            print(f"    felt: {n} on FELT less {n} on Lowpass 4, a voice a block (instructions, L2, DDR): {d}", flush=True)
            checks[f"{n} on FELT: at most {FELT_ROOM} instructions a voice more than {n} on Lowpass 4, no memory but the track's buffer"] = \
                lp[0] and fe[0] and d[0] <= FELT_ROOM and d[1] <= 1 and d[2] <= 32
    finally:
        undo()
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}


def step_fxrest(init, sound, machines, snap, m2mach, dk) -> dict:
    """0.62-t15 (from DN2 mk2 v1.17; docs/fx-rest.md): stock's send effects rest while silent (fxrest.asm). Their inputs are poked where the engine
    calls the first of them; the frame carries their settings. Three programs: PLAIN, the build with stock's own three calls
    back; NEVER, the build with a rest it never reaches; REST, resting from block 1 (their silent-block counts set there: the
    real figures are 1.4 and 11 s) after SETTLE blocks in which stock's smoothing of the settings ends. A burst comes in at
    block HIT; the delay's own echo is far longer than a run, so a burst is also put in its line, where it reads next, and
    its whole state (its place and its smoothed time, which glides for seconds: a unit's rest is 11 s, after
    it has ended) taken from NEVER at the burst. Checks: NEVER is PLAIN bit for bit (nothing an effect sees
    or leaves has changed); REST runs none of the three up to the burst, on zeros; the burst wakes each in its own
    block, and what it then plays is NEVER's (the chorus and the delay within 1e-6, -80 dB; the reverb, whose slow
    movement stood still, within 1 dB of level); a burst into one wakes that one alone; a setting that moves makes a resting effect run;
    after NEED silent blocks each rests again; what the guard holds back (TAILX less TAIL) is what may run."""
    import numpy as np                           # noqa: PLC0415
    from dnfw.image import bootstream          # noqa: PLC0415
    from dnfw.perc import guard as G           # noqa: PLC0415
    from dnfw.waverider import fxrest as FX    # noqa: PLC0415
    from dnfw.sampler.program import TEMPO_OFFSET     # noqa: PLC0415
    PLATE_FRAME_PRE = 2586                     # the frame's FX slot: the reverb's PRE, DEC, FREQ, GAIN words
    HIT, N, SETTLE, FAR = 8, 70, 300, 100_000               # (the reverb clears its lines for its first 17 blocks)
    LINE, LINE_N, DIST, READ_AT, TIME = (0x80059230, 0x80259230), 524_288, 0x80459230, 0x80459238, 0x8045936C   # the delay's
    DELAY_WORDS = (0x80459230, 0x80459230 + 0x400)
    SET = {25: 0, 26: 0x2000, 27: 0, 28: 0x4000, 29: 0, 30: 0, 31: 0x7F00,                  # chorus, depth 0
           32: 0x0100, 33: 0, 34: 0x4000, 35: 0x4000, 36: 0, 37: 0x7F00, 38: 0, 39: 0x7F00,  # delay, a short time
           41: 0, 42: 0x6000, 43: 0x4000, 44: 0x4000, 45: 0, 46: 0x7F00, 47: 0x7F00}         # reverb
    E3 = FX.EFFECTS
    noise = [struct.unpack("<I", struct.pack("<f", float(x) * 0.01))[0] for x in np.random.RandomState(7).randn(192)]
    plain = bytearray(dsp.section7(m1.dn2_section7(m4.IMAGE)))
    for site, stock_j, _ours in dsp.fxrest_jumps():
        bootstream.write_span(plain, dsp.sw_to_load(site), stock_j)
    plain_img = Image(dk, bytes(plain))

    bpm120 = 120 * 120                         # (base_frame carries none: every block of this step says 120, the settling too, so none is a change)

    def play(state, n=N, hit=(0, 1, 2), rest_at=None, less=0, move=None, at_block=None, echo=None, keep=None, graft=None, tempo=None, t0=0, bad=None, bad_in=(0, 1, 2)):
        """ECHO: the delay's smoothed time from block HIT on, with a burst in its line where it reads next. TEMPO: (from this block on, the frame's
        tempo word a block, BPM x 120). BAD: {block: {word: bits}}, put into the inputs BAD_IN over whatever is there"""
        rows, i7 = [], m2.word_reg(state, "I7")
        for b in range(n):
            f = bytearray(base_frame(sound, machines, t0=t0).to_bytes())
            for i, v in SET.items():
                struct.pack_into("<H", f, PLATE_FRAME_PRE + 2 * (i - 41), v)
            if move and b >= move[0]:
                struct.pack_into("<H", f, PLATE_FRAME_PRE + 2 * (move[1] - 41), move[2])
            struct.pack_into("<H", f, TEMPO_OFFSET, tempo[1](b) if tempo and b >= tempo[0] else bpm120)
            row = {"ran": set(), "out": {}}

            def at_first(r, b=b):
                for k, e in enumerate(E3):
                    on = HIT <= b < HIT + 3 and k in hit
                    for j in range(64):
                        m2.poke(r.state, e.inp + 4 * j, (bad if bad and k in bad_in else {}).get(b, {}).get(j, noise[64 * (b - HIT) + j] if on else 0))
                    if b == 0:
                        m2.poke(r.state, FX.rec(k) + 4 * FX.R_NEED, FAR)
                    if b == rest_at:
                        m2.poke(r.state, FX.rec(k) + 4 * FX.R_AGE, FAR - less)
                if b == HIT and keep is not None:          # (the delay's words, its lines left out)
                    keep.update({a_: m2.word(r.state, a_) or 0 for a_ in range(DELAY_WORDS[0], DELAY_WORDS[1], 4)})
                if b == HIT and graft:
                    for a_, v_ in graft.items():
                        m2.poke(r.state, a_, v_)
                if echo is not None and b == HIT:
                    # (round where it reads once TIME is put back: its write place, READ_AT + DIST, less twice the time; scripts/fx_delay.py
                    # shows it. READ_AT alone is off by what the time had moved since, so the two runs' bursts were not at one distance)
                    at = (m2.word(r.state, READ_AT) or 0) + (m2.word(r.state, DIST) or 0) - int(2 * V.bits_f32(echo)) - 256
                    m2.poke(r.state, TIME, echo)
                    for j in range(512):
                        for line in LINE:
                            m2.poke(r.state, line + 4 * ((at + j) % LINE_N), noise[j % 192])
            hooks = {E3[0].site: at_first}
            for k, e in enumerate(E3):
                hooks[e.stock] = lambda r, k=k, row=row: row["ran"].add(k)
                for q in range(7, 12):                       # (where stock's caller goes on, past the call's two pushes)
                    hooks[e.site + q] = lambda r, k=k, e=e, row=row: row["out"].setdefault(
                        k, [m2.word(r.state, e.out + 4 * j) or 0 for j in range(64)])
            if at_block:
                at_block(hooks, b, row)
            r = m4.unpack_call(state, bytes(f), i7=i7)
            res = fx.run(r, 8_000_000, fixups(hooks))
            if not (res[0] == "halt" and res[1].pc_sw == m4.UNPACK_RETURN):
                raise RuntimeError(f"fxrest, block {b}: {res[0]} {getattr(res[1], 'pc_sw', None)}")
            state = r
            rows.append(row)
        return rows, state

    def outs(rows, k):
        return np.array([w for r in rows for w in r["out"][k]], np.uint32).view(np.float32).astype(float)

    def rms(x):
        return float(np.sqrt(np.mean(x * x)))
    from dnfw.smear import fft as SMF             # noqa: PLC0415
    pr = run_blocks(init_on(snap, m2mach, plain_img, warm=True), lambda b: fsc_frame(sound, machines, {}, trig=()), SMF.INIT_PARTS)
    assert pr["ok"]                                # (as main's warm(): INIT's own blocks, so both start on the same one)
    a, _ = play(pr["state"], n=HIT + 24)          # (cold: the settings move)
    cold, _ = play(init, n=HIT + 24)
    _, settled = play(init, n=SETTLE, hit=())
    echo = m2.word(settled.state, TIME) or 0
    delay_words = {}
    n_, _ = play(settled, echo=echo, keep=delay_words)
    r_, _ = play(settled, rest_at=1, echo=echo, graft=delay_words)
    one = {k: play(settled, n=HIT + 2, hit=(k,), rest_at=1)[0] for k in range(3)}
    mv, _ = play(settled, n=9, rest_at=1, move=(5, 34, 0x5000), hit=())
    ag, _ = play(settled, n=8, rest_at=1, less=3, hit=())
    # the tempo, at rest (the auditor's F134 read further, 2026-12-29: the word fxrest.asm calls TEMPO, 0x26C3B8, is the first entry of a table of stock's
    # that nothing writes, so it woke nobody. The delay's time follows the frame's tempo, 0x2414DC): one that stands, a clock's wander (0.05 BPM), a jump to three quarters
    still, _ = play(settled, n=16, rest_at=1, hit=(), tempo=(99, None))
    wander, _ = play(settled, n=16, rest_at=1, hit=(), tempo=(5, lambda b: bpm120 + (b % 3 - 1) * 6))
    jump, _ = play(settled, n=16, rest_at=1, hit=(), tempo=(5, lambda b: bpm120 * 3 // 4))
    # (F165, the auditor's report 92: 0x2414DC held the tempo only while track 1 was on stock type 0: the same two with FASCIA on track 1)
    still18, _ = play(settled, n=16, rest_at=1, hit=(), tempo=(99, None), t0=18)
    jump18, _ = play(settled, n=16, rest_at=1, hit=(), tempo=(5, lambda b: bpm120 * 3 // 4), t0=18)
    woke = {n_a: [sorted(x["ran"]) for x in q_] for n_a, q_ in (("still", still), ("wander", wander), ("jump", jump), ("still18", still18), ("jump18", jump18))}
    print("    fxrest tempo, what ran a block:", woke, flush=True)
    level = {E3[k].name: [round(rms(outs(x[HIT:], k)), 8) for x in (n_, r_)] for k in range(3)}
    apart = {E3[k].name: float(np.max(np.abs(outs(n_[HIT:], k) - outs(r_[HIT:], k)))) for k in range(3)}

    # 0.62-t23 (F174; DN2 mk2's test): words that are no numbers, and finite ones no voice can send, in all three inputs for one block
    BAD = {0: 0x7FC00000, 5: 0x7F800000, 31: 0xFF800000, 32: 0xFFC00001, 47: 0x7F800001, 63: 0x7FFFFFFF}
    HUGE = dict.fromkeys(range(64), 0x7F61B1E6)                                 # 3e38
    nb = HIT + 24
    bad_, _ = play(settled, n=nb, bad={HIT + 1: BAD})
    zer_, _ = play(settled, n=nb, bad={HIT + 1: dict.fromkeys(BAD, 0)})
    big_, _ = play(settled, n=nb, bad={HIT + 1: HUGE})
    _, ps = play(init_on(snap, m2mach, plain_img, warm=True), n=40, hit=())     # (stock's own three calls: the control)
    pbad, _ = play(ps, n=nb, bad={HIT + 1: BAD})
    pbig, _ = play(ps, n=nb, bad={HIT + 1: HUGE})

    def broken(rows, k):
        return [b for b, x in enumerate(rows) if any(w & 0x7F800000 == 0x7F800000 for w in x["out"][k])]
    # 0.62-t24 (the review of 0.62-t23, C2): bad words in one input only; in every block from the burst on; and while all three rest
    zero_ = dict.fromkeys(BAD, 0)
    alone = {}
    for k in range(3):
        x1, _ = play(settled, n=HIT + 8, bad={HIT + 1: BAD}, bad_in=(k,))
        x0, _ = play(settled, n=HIT + 8, bad={HIT + 1: zero_}, bad_in=(k,))
        alone[E3[k].name] = all(x["out"] == y["out"] for x, y in zip(x1, x0)) and not any(broken(x1, q) for q in range(3))
    e1, _ = play(settled, n=nb, bad={b: BAD for b in range(HIT, nb)})
    e0, _ = play(settled, n=nb, bad={b: zero_ for b in range(HIT, nb)})
    every = all(x["out"] == y["out"] for x, y in zip(e1, e0)) and not any(broken(e1, q) for q in range(3)) and rms(outs(e1[HIT:], 0)) > 1e-5
    w1, _ = play(settled, n=nb, rest_at=1, hit=(), bad={HIT: BAD})
    asleep = [sorted(x["ran"]) for x in w1[HIT - 1:HIT + 2]], not any(broken(w1, q) for q in range(3)), max(float(np.max(np.abs(outs(w1[HIT:], q)))) for q in range(3))
    print("    fxrest, bad words: one input alone", alone, "every block", every, "at rest (ran before, in, after the block; whole; loudest)", asleep, flush=True)
    brk = {n_a: [len(broken(q_, k)) for k in range(3)] for n_a, q_ in (("bad", bad_), ("huge", big_), ("stock bad", pbad), ("stock huge", pbig))}
    print("    fxrest, blocks with a broken output (chorus, delay, reverb):", brk, flush=True)

    # the guard's side, on a moving clock: a frame every EC-sized period, the effects' costs known, the sends as poked
    P_, cost = 666_667, (50_000, 30_000, 70_000)

    def held(sends):
        got = {}

        def at_block(hooks, b, row):
            def at_perc(r):
                m2.poke(r.state, G.MARK0, (b + 1) * P_)
                for k in range(3):
                    m2.poke(r.state, FX.rec(k) + 4 * FX.R_COST, cost[k])
                for addr in [e.sends + 4 * t for e in E3 for t in range(16)] + [FX.INPUT_SENDS[0] + 4 * j for j in range(6)] \
                        + [FX.CHORUS_TO_DELAY, FX.CHORUS_TO_REVERB, FX.DELAY_TO_REVERB]:
                    m2.poke(r.state, addr, 0x3F000000 if addr in sends else 0)

            def after(r):
                got["held"] = (m2.word(r.state, FX.TAILX) or 0) - (m2.word(r.state, G.TAIL) or 0)
            hooks[dsp.PERC_SW], hooks[dsp.PING_SW] = at_perc, after
        play(settled, n=4, hit=(), rest_at=1, at_block=at_block)
        return got["held"]
    c, d, r3 = cost
    ch, de, re_ = (e.sends for e in E3)
    want = {"no send": ((), 0), "a chorus send": ((ch + 8,), c), "a delay send": ((de + 60,), d), "a reverb send": ((re_,), r3),
            "a chorus send, the chorus into the delay, the delay into the reverb": ((ch, FX.CHORUS_TO_DELAY, FX.DELAY_TO_REVERB), c + d + r3),
            "the chain's sends alone": ((FX.CHORUS_TO_DELAY, FX.CHORUS_TO_REVERB, FX.DELAY_TO_REVERB), 0),
            "an external input's send": ((FX.INPUT_SENDS[0] + 20,), c + d + r3)}
    held_got = {k: held(set(v[0])) for k, v in want.items()}

    def moved_held():
        """audit F68 (pass 28): the move scene, no sends, on the guard's moving clock: per block, what ran and what was held"""
        def at_block(hooks, b, row):
            def at_perc(r):
                m2.poke(r.state, G.MARK0, (b + 1) * P_)
                for k in range(3):
                    m2.poke(r.state, FX.rec(k) + 4 * FX.R_COST, cost[k])
                for addr in [e.sends + 4 * t for e in E3 for t in range(16)] + [FX.INPUT_SENDS[0] + 4 * j for j in range(6)] \
                        + [FX.CHORUS_TO_DELAY, FX.CHORUS_TO_REVERB, FX.DELAY_TO_REVERB]:
                    m2.poke(r.state, addr, 0)

            def after(r):
                row["held"] = (m2.word(r.state, FX.TAILX) or 0) - (m2.word(r.state, G.TAIL) or 0)
            hooks[dsp.PERC_SW], hooks[dsp.PING_SW] = at_perc, after
        rows, _ = play(settled, n=10, rest_at=1, move=(5, 34, 0x5000), hit=(), at_block=at_block)
        return rows
    mvh = moved_held()
    checks = {
        "control: every effect sounds after the burst": all(v[0] > 1e-5 for v in level.values()),
        "never at rest: the three outputs are stock's calls' bit for bit, every block, the settings moving":
            all(x["out"] == y["out"] and x["ran"] == y["ran"] == {0, 1, 2} for x, y in zip(a, cold))
            and rms(outs(a[HIT:], 0)) > 1e-5 and rms(outs(a[HIT:], 2)) > 1e-6,
        "at rest: none of the three runs, their outputs are zeros":
            all(not x["ran"] and not any(any(o) for o in x["out"].values()) for x in r_[1:HIT]),
        "a burst wakes each in its own block": r_[HIT]["ran"] == {0, 1, 2},
        "and into one, that one alone": all(one[k][HIT]["ran"] == {k} for k in range(3)),
        "after the rest the chorus and the delay play what they would have, within 1e-6":
            apart["chorus"] < 1e-6 and apart["delay"] < 1e-6,
        "and the reverb the same level within 1 dB": 0.89 < level["reverb"][1] / max(level["reverb"][0], 1e-12) < 1.12,
        "a setting that moves makes the resting effect run, the others rest": all(x["ran"] == {1} for x in mv[7:])
            and not mv[4]["ran"] and not mv[5]["ran"] and not mv[6]["ran"],   # (stock reads a frame's settings a block later;
                                                                              # audit trial AL: it rests one block more)
        "at rest a tempo that stands wakes nothing": not any(woke["still"][1:]),
        "nor does a followed clock's wander (0.05 BPM)": not any(woke["wander"][1:]),
        "and a new tempo wakes the delay, whose time follows it": not any(woke["jump"][1:5]) and all(1 in x for x in woke["jump"][8:]),
        "both with FASCIA on track 1 too": not any(woke["still18"][1:]) and not any(woke["jump18"][1:5]) and all(1 in x for x in woke["jump18"][8:]),
        "silent blocks are counted: three short of its rest, three blocks more":
            [len(x["ran"]) for x in ag] == [3] * 4 + [0] * 4,
        "bad words in the inputs (no numbers): no output is broken, and all is what zeros there would give, bit for bit":
            brk["bad"] == [0, 0, 0] and all(x["out"] == y["out"] for x, y in zip(bad_, zer_)),
        "nor do finite words of 3e38 break one": brk["huge"] == [0, 0, 0],
        "bad words in one input alone: as zeros in that one, each of the three": all(alone.values()),
        "bad words in every block: as zeros there, and the rest is heard": every,
        "bad words while all three rest: nothing is broken, nothing is heard": not asleep[0][0] and asleep[1] and asleep[2] < 1e-3,
        "control: stock's calls break on both, to the end of the run": all(v > 0 for v in brk["stock bad"]) and brk["stock huge"][0] > 0
            and broken(pbad, 0)[-1] == nb - 1 and broken(pbig, 0)[-1] == nb - 1,
        "the guard holds back what may run, no more": all(held_got[k] == v[1] for k, v in want.items()),
        "and a setting that moves: the guard holds the effect's time in every block it runs (audit F68)":
            any(1 in x["ran"] for x in mvh) and all(x.get("held", 0) >= d for x in mvh if 1 in x["ran"]),
    }
    return {"ok": all(checks.values()), "checks": checks, "levels (never at rest, rested)": level, "apart": apart, "held": held_got,
            "moved (audit F68)": [{"b": b, "ran": sorted(x["ran"]), "held": x.get("held")} for b, x in enumerate(mvh)]}


def step_metro(init, sound, machines) -> dict:
    """2026-12-23 (the owner: the metronome must be in no take and never start a THRES recording; it is heard as now). In the
    instrument's order, as step_mainrec: the per-block routine (stock's click player at sw 0x1c3093 in it), then the driver's
    master-mix call (wr_pvmix: the recorder's MAIN tap, the click, stock's 0x1c9d3f into the SPORT page). The frame carries
    the click's event (+0xa54, 1 on block 2) and volume (+0xa56); the runner's TX page lies over the received frame, so those
    two halves are put back just before stock reads them (sw 0x1c3084). Over silence and over a known tone, the metronome off
    and on: the tap bit for bit the same, the output the same plus the click; armed on MAIN at a low THRES over silence, the
    recorder still armed. Control: the click sent to the mix as stock's own call does, which must fail the first two."""
    import math as _m
    n, ev, vol = 5, 2, 0x7F00
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    bits = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]                      # noqa: E731

    def session(on: bool, tone: float, stock_call: bool = False, mute: bool = False):
        cur = {"b": 0}
        fr = {}

        def at_dispatch(r):
            if cur["b"] == 0:                    # armed on MAIN, L+R, THRES about -40 dB
                for k, w in enumerate((31, SM.CMD_ARM, 1, 0 | 0x8000 << 8, 327, 5 << 24 | SM.REC_FRAMES)):
                    m2.poke(r.state, cmd_at + 4 * k, w)

        def at_master(r):
            b = cur["b"]
            for k in range(32):
                x = tone * _m.sin(2 * _m.pi * 220 * (32 * b + k) / 48000)
                m2.poke(r.state, SM.MIX_BUF + 4 * k, bits(x))
                m2.poke(r.state, SM.MIX_BUF + 0x80 + 4 * k, bits(-0.7 * x))

        def at_read(r):
            idx = m2.word(r.state, 0x268A38) or 0
            m2.poke(r.state, m4.RX_BASE + (idx << 8) + 0xA54, struct.unpack_from("<I", fr["f"], 0xA54)[0])
            m2.poke(r.state, m4.RX_BASE + (idx << 8) + 0xA7C, struct.unpack_from("<I", fr["f"], 0xA7C)[0])

        def at_player(r):                        # the control: stock's own call, R4 the main mix
            if stock_call:
                m2.poke(r.state, dsp.METRO_FLAG, 0)
                r.state.uregs[4] = type(r.state.uregs[4])(SM.MIX_BUF)
        state, taps, out, stat, page, flags = init, [], [], [], [], []
        for b in range(n):
            cur["b"] = b
            f = base_frame(sound, machines, t0=4, trigger=False)
            f.put(0xA56, vol)
            f.put(0xA7E, int(mute))
            if on and b == ev:
                f.put(0xA54, 1)
            fr["f"] = f.to_bytes()
            rr = run_blocks(state, lambda _b: fr["f"], 1, extra_hooks={m3.DISPATCH: at_dispatch, 0x1C3064: at_master,
                                                                      0x1C3084: at_read, dsp.METRO_PLAYER_SW: at_player})
            if not rr["ok"]:
                return {"halt": rr.get("halt")}
            st0 = rr["state"]
            idx = m2.word(st0.state, 0x268A38) or 0
            base = m4.RX_BASE + (idx << 8)
            h = []                               # the recorder's status in the SPI reply: h[0] its state, h[3] the meter's peak
            for k in range(8):
                w = m2.word(st0.state, SM.REPLY_PAGES[0] + SM.REPLY_TAIL + 4 * k) or 0
                h += [w & 0xFFFF, w >> 16]
            stat.append((h[0] & 0xFF0F, h[3]))
            r = st0.fresh_call(dsp.PVMIX_SITE_SW, regs={"R4": base, "R13": 4})
            how = fx.run(r, 400000, fx.Fixups(), stop_at=[0x1C9D3F])
            if how[0] == "stop":
                out.append([V.bits_f32(m2.word(r.state, SM.MIX_BUF + 4 * k) or 0) for k in range(64)])
                if r.state.call_stack and r.state.call_stack[-1] == dsp.PVMIX_SW + (len(dsp.pvmix_object()) - 6) // 2:
                    r.state.call_stack[-1] = 0x1C9FDB
                how = fx.run(r, 400000, fx.Fixups(), stop_at=[0x1C9FDB])
            if how[0] != "stop":
                return {"halt": f"the master-mix call: {how[0]} at block {b}"}
            page.append([((m2.word(r.state, base + 8 * k + 4 * c) or 0) ^ 0x80000000) - 0x80000000 for k in range(32) for c in (0, 1)])
            flags.append(m2.word(st0.state, dsp.METRO_FLAG) or 0)
            taps.append([m2.word(r.state, SM.MAIN_TAP + 4 * k) or 0 for k in range(64)])
            state = r
        return {"halt": None, "taps": taps, "out": out, "buf": [m2.word(state.state, dsp.METRO_BUF + 4 * k) or 0 for k in range(64)],
                "stat": stat, "page": page, "flags": flags}
    runs = {"off": session(False, 0.0), "on": session(True, 0.0), "tone_off": session(False, 0.4),
            "tone_on": session(True, 0.4), "loud_off": session(False, 0.98), "loud": session(True, 0.98),
            "mute": session(True, 0.0, mute=True), "control_mute": session(True, 0.0, stock_call=True, mute=True),
            "control": session(True, 0.0, stock_call=True)}
    halts = {k: v["halt"] for k, v in runs.items() if v["halt"]}
    if halts:
        return {"ok": False, "checks": {"every block ran": False}, "numbers": halts}
    peak = lambda rows: max(abs(x) for row in rows for x in row)                        # noqa: E731
    tapf = lambda r: [[V.bits_f32(w) for w in row] for row in r["taps"]]                # noqa: E731
    click = [[a - b for a, b in zip(x, y)] for x, y in zip(runs["on"]["out"], runs["off"]["out"])]
    over = [[a - b for a, b in zip(x, y)] for x, y in zip(runs["tone_on"]["out"], runs["tone_off"]["out"])]
    ctl = runs["control"]
    apart = max(abs(a - b) for x, y in zip(click, over) for a, b in zip(x, y))
    as_stock = max(abs(a - b) for x, y in zip(runs["on"]["out"], ctl["out"]) for a, b in zip(x, y))
    checks = {
        "every block ran, through the per-block routine and the master-mix call": True,
        "the metronome on over silence: MAIN's tap is silent, bit for bit the metronome-off tap":
            runs["on"]["taps"] == runs["off"]["taps"] and peak(tapf(runs["on"])) < 1e-6,
        "over a tone: MAIN's tap bit for bit the metronome-off tap, and not silence":
            runs["tone_on"]["taps"] == runs["tone_off"]["taps"] and peak(tapf(runs["tone_off"])) > 0.3,
        "the click is heard: two blocks from its event, on L and R alike":
            [i for i, row in enumerate(click) if max(map(abs, row)) > 1e-3] == [ev, ev + 1] and peak(click) > 0.3
            and all(abs(row[k] - row[32 + k]) < 1e-7 for row in click for k in range(32)),
        "the output over silence is what stock's own call gives, within 1e-6": as_stock <= 1e-6,
        "the same click over the tone, within 1e-6": apart <= 1e-6,
        "armed on MAIN at THRES -40 dB over silence: the click starts no recording and the meter does not move":
            all(x == (SM.STATUS_MAGIC | 1, runs["off"]["stat"][-1][1]) for x in runs["on"]["stat"][1:]) and runs["on"]["stat"] == runs["off"]["stat"],
        "control: with stock's own call the click starts it": any(x[0] in (SM.STATUS_MAGIC | 2, SM.STATUS_MAGIC | 3) for x in ctl["stat"]),
        "it costs nothing while no click plays: its flag 0 but for the click's two blocks":
            [bool(x) for x in runs["on"]["flags"]] == [i in (ev, ev + 1) for i in range(n)] and not any(runs["off"]["flags"]),
        "over a mix near full scale: the click held under it, no sample of the output turned over":
            peak(runs["loud"]["out"]) < 1.0 and all(a == b or (a < 0) == (b < 0) for x, y in zip(runs["loud"]["page"], runs["loud"]["out"])
                for a, b in zip(x, [y[k + 32 * c] for k in range(32) for c in (0, 1)]) if abs(b) > 0.01),
        "the mix muted by the frame (+0xa7e): the click muted with it, as stock's":
            runs["mute"]["out"] == runs["control_mute"]["out"],
        "its buffer is left at zeros": not any(runs["on"]["buf"]),
        "control: with stock's own call the click is in the tap": peak(tapf(ctl)) > 0.3,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"stat_on": runs["on"]["stat"], "stat_control": ctl["stat"], "click_peak": round(peak(click), 4), "mute_peak": peak(runs["mute"]["out"]), "loud_peak": peak(runs["loud"]["out"]), "control_tap": round(peak(tapf(ctl)), 4), "as_stock": as_stock,
                        "over_tone": apart}}


def step_recwhole(init, sound, machines, blocks, n=None) -> dict:
    """v0.39 (a tester and the owner on v0.38: "it only records one step and leaves the rest
    blank", MAIN or a track, the stored take the length asked for, its sound only in its
    first fraction; and "THRES 0 still triggers"). Every recording the runner made before
    ran 10..12 blocks with nothing else on the link and checked that it played: none ran
    while the ColdFire's loader worked. v0.38's count fix makes the loader work at every
    take's start (smp_count_cover: K_HEAD, 8 bytes, then checked by CMD_VERIFY), and the
    DSP took ANY new command's words 2..4 as the recorder's source, channel and threshold:
    VERIFY's (offset 0, 2 words, 0) made it IN, R, threshold 0 for the rest of the take, and
    an armed take started on the input's own hiss.

    Here each take runs as the instrument makes it, with the ColdFire's traffic as v0.38
    sends it (RECWHOLE_TRAFFIC=0: none, as before v0.38): the record command, K_HEAD's count
    and its VERIFY, a 64 KB chunk's VERIFY (LOAD TO PROJECT), a +DRIVE preview held and let
    go, a SCAN, then STOP and the save's SEND. The inputs are a real unit's: IN carries an
    input's hiss, DC offset and 50 Hz hum throughout (-45 dB, nothing played into it); MAIN idles on a
    reverb/delay tail with dither before the take's sound; every source has its own signal,
    so a take that changes source is caught wherever it does. Checks, per take, over its
    whole length: the entry's frame count is the take's, every frame its source's within
    2 LSB; an ARM starts on the sound's first block, not on the hiss or the tail. Takes of
    64 blocks here (the emulated SHARC's cost: about 10 s a block, the step an hour); the same takes 2 s long,
    and a second of hum or of a tail at THRES 0, run on the model (test_sampler.py, v039_*),
    which the runner holds this code to. On v0.38's code every take here keeps 96 frames of
    its source, then IN's right channel."""
    import math as _m
    n = n or int(os.environ.get("RECWHOLE_BLOCKS", "64"))
    traffic = os.environ.get("RECWHOLE_TRAFFIC", "1") != "0"
    quiet = 52                                       # ARM: blocks of idle input before the sound (v0.39's
                                                     # THRES 0 learns its floor over the first 48)
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    ONE = SM.TYPE_OF["ONESHOT"]
    g = SM.TRK_GAIN
    main_tap = getattr(SM, "MAIN_TAP", SM.MIX_BUF)

    def bits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]

    def q(x):
        return max(-32768, min(32767, int(min(0.999969, max(-1.0, x)) * 32768.0))) / 32768.0

    def hiss(k, ch):                                 # an input's noise, DC and 50 Hz hum: about -45 dB
        return (0.0015 + 0.0012 * ((((k + 977 * ch) * 2654435761) >> 7 & 0xFFFF) / 32768.0 - 1.0)
                + 0.004 * _m.sin(2 * _m.pi * 50 * k / 48000))

    def tail(k, ch):                                 # MAIN idle: a reverb tail, dither (-50 dB)
        return (0.002 * _m.exp(-k / 20000.0) * _m.sin(2 * _m.pi * (90 + 7 * ch) * k / 48000)
                + 0.0004 * ((((k + 31 * ch) * 40503) >> 3 & 0xFF) / 128.0 - 1.0))

    def source(sid, k, ch, armed_take):
        """source SID's input, frame K, channel CH (as the DSP holds it, a track x TRK_GAIN
        undone). An armed take's sources are idle until block QUIET"""
        on = 1.0 if not armed_take or k >= 32 * quiet else 0.0
        z = 2 * _m.pi * (k - 32 * quiet) / 48000       # (the sound at its crest on its first frame)
        if sid == 0:
            return hiss(k, ch) + on * 0.45 * _m.cos((700 if ch == 0 else 1100) * z)
        if sid == 1:
            return tail(k, ch) + on * 0.6 * _m.cos((220 if ch == 0 else 330) * z)
        t = sid - 2
        return on * (0.62 + 0.01 * t) * _m.cos((150 + 40 * t) * z + (-0.5 if ch == 0 else 0.5))

    def frames_b(b):
        return base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()

    def take(cmd, src, chan, thres, slot, place, armed_take):
        cur = {"b": 0, "seq": 40}

        def command(r, c, w2=0, w3=0, w4=0, w5=0):
            cur["seq"] += 1
            for k, w in enumerate((cur["seq"], c, w2, w3, w4, w5)):
                m2.poke(r.state, cmd_at + 4 * k, w)

        def at_dispatch(r):
            b = cur["b"]
            if b == 0:
                command(r, cmd, src, chan | place << 8, thres, slot << 24 | SM.REC_FRAMES)
            if traffic:
                if b == 2:                           # K_HEAD: the magic and the count, then its VERIFY
                    m2.poke(r.state, dsp.SMP_POOL_DDR + 4,
                            max(slot + 1, m2.word(r.state, dsp.SMP_POOL_DDR + 4) or 0))
                if b == 3:
                    command(r, SM.CMD_VERIFY, 0, 2)
                if b == n // 3:                      # LOAD TO PROJECT's chunk, checked
                    command(r, SM.CMD_VERIFY, SM.DATA_OFFSET // 4, 0x4000)
                if b == n // 2:                      # a +DRIVE preview held, and let go
                    command(r, SM.CMD_PREVIEW, SP.PREVIEW_AT, 0x10000, 4800)
                if b == n // 2 + 2:
                    command(r, SM.CMD_PREVIEW, SP.PREVIEW_AT, 0, 0)
                if b == 2 * n // 3:                  # a SCAN (tools/dn2diag.py)
                    command(r, SM.CMD_SCAN, dsp.SMP_POOL_DDR, 64)
            if b == n:
                command(r, SM.CMD_STOP, src, chan, thres)
            if traffic and b == n + 1:               # the save reads it back
                command(r, SM.CMD_SEND, (SM.REC_OFFSET + place * 512) // 4, 0x100)
            for k in range(32):
                x = 32 * b + k
                for ch in (0, 1):
                    m2.poke(r.state, SM.IN_BUF + 0x80 * ch + 4 * k, bits(source(0, x, ch, armed_take)))
                    m2.poke(r.state, main_tap + 0x80 * ch + 4 * k, bits(source(1, x, ch, armed_take)))
                    for t in range(16):
                        m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * t + 0x80 * ch + 4 * k,
                                bits(source(2 + t, x, ch, armed_take) * g))
            cur["b"] += 1
        rr = run_blocks(init, frames_b, n + 3, extra_hooks={m3.DISPATCH: at_dispatch})
        if not rr["ok"]:
            return None, [], [], rr.get("halt")
        st = rr["state"].state
        ent = dsp.SMP_POOL_DDR + 8 + 16 * slot
        words = [m2.word(st, ent + 4 * k) or 0 for k in range(4)]
        got = []
        for k in range(words[1] // 2):
            w = m2.word(st, words[0] + 4 * k) or 0
            for h in (w & 0xFFFF, w >> 16):
                got.append((h - 65536 if h >= 32768 else h) / 32768.0)
        rr.pop("state", None)

        def want_frame(x):
            lft, rgt = source(src, x, 0, armed_take), source(src, x, 1, armed_take)
            if src >= 2:
                lft, rgt = lft * g * (1.0 / g), rgt * g * (1.0 / g)
            if chan == 1:
                rgt = lft
            elif chan == 2:
                lft = rgt
            return q((lft + rgt) * 0.5)
        start = 32 * quiet if armed_take else 0
        return words, got, [want_frame(x) for x in range(start, 32 * n)], None

    runs = (                                         # name, command, source, channel, THRES word, slot, place, armed
        ("MAIN L+R, RECORD NOW", SM.CMD_NOW, 1, 0, 33, 5, 0x0000, False),
        ("TRK3 MONO L, RECORD NOW", SM.CMD_NOW, 2 + 2, 1, 33, 6, 0x2000, False),
        ("IN L+R, RECORD NOW", SM.CMD_NOW, 0, 0, 33, 9, 0x8000, False),
        ("MAIN L+R, ARM at THRES 0", SM.CMD_ARM, 1, 0, 33, 7, 0x4000, True),
        ("IN L+R, ARM at THRES 0 (the input's hiss and DC)", SM.CMD_ARM, 0, 0, 33, 10, 0xA000, True),
        ("TRK3 L+R, ARM at THRES 60", SM.CMD_ARM, 2 + 2, 0, 16383, 8, 0x6000, True),
    )
    checks, numbers = {}, {}
    for name, cmd, src, chan, thres, slot, place, armed_take in runs:
        words, got, want, halt = take(cmd, src, chan, thres, slot, place, armed_take)
        if words is None:
            checks[f"{name}: ran"] = False
            numbers[name] = {"halt": halt}
            continue
        nw = len(want)
        bad = [k for k, (x, y) in enumerate(zip(got, want)) if abs(x - y) > 2 / 32768]
        late = got[-32 * 4:]
        what = (f"{name}: {nw} frames ({nw / 48000:.2f} s, the link at work throughout), every one its "
                "source's within 2 LSB, start to end")
        if armed_take:
            what += "; armed through the idle input, started on the sound's first block"
        checks[what] = words[1] == nw and len(got) == nw and not bad and max((abs(x) for x in late), default=0) > 0.1
        numbers[name] = {"entry": [hex(w) for w in words], "frames": words[1], "want": nw,
                         "wrong": len(bad), "first_wrong": bad[0] if bad else None,
                         "first_wrong_s": round(bad[0] / 48000, 4) if bad else None,
                         "late_peak": round(max((abs(x) for x in late), default=0), 4)}
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"blocks": n, "traffic": traffic, **numbers}}


def step_mainsrc(init, sound, machines, blocks) -> dict:
    """v0.37 (the owner: resampling MAIN L+R records an empty sample): the main mix buffer
    (MIX_BUF) as our recorder sees it (at our sampler's entry) and as the master mix call
    sees it (at the preview mixer's site), with a stock FM Tone track sounding"""
    seen = {"smp": [], "pvmix": []}

    def peak(r):
        return max(abs(V.bits_f32(m2.word(r.state, SM.MIX_BUF + 4 * k) or 0)) for k in range(64))

    def at_smp(r):
        seen["smp"].append(peak(r))

    def at_pv(r):
        seen["pvmix"].append(peak(r))

    def fb(b):
        return base_frame(sound, machines, t0=0, trigger=b == 1).to_bytes()
    rr = run_blocks(init, fb, 8, extra_hooks={dsp.SMP_SW: at_smp, dsp.PVMIX_SW: at_pv})
    nums = {k: [round(x, 5) for x in v] for k, v in seen.items()}
    print(f"    MIX_BUF peak at our sampler's entry: {nums['smp']}", flush=True)
    print(f"    MIX_BUF peak at the master mix call:  {nums['pvmix']}", flush=True)
    return {"ok": rr["ok"], "checks": {"ran": rr["ok"]}, "numbers": nums}


def step_tdm(init, sound, machines, blocks) -> dict:
    """The fast link's DSP end on the SHARC: the ColdFire's packets poked into slots 8..15
    of the TDM receive page the engine reads (DM 0x268a38 picks it), in both
    justifications, land in the pool, one a block; a packet with a wrong check, or one over
    the command block, writes nothing (the recorder's parts are written: v0.16); VERIFY's
    sums are the pool's; SEND streams the pool back through slots 14..15 of the transmit
    page, every word, decoded as the ColdFire decodes it; every sample track stays
    bit-exact.

    The transmit page is read right after the sample machines' program (at PING_SW, v0.26): the
    runner puts each block's frame where the codec's DAC page is (m4.unpack_call), which
    reaches over the transmit page's first 24 frames, before the next block's dispatch. On
    the instrument the frame arrives in its own SPI page (docs/link-research.md)."""
    import random
    rnd = random.Random(16)
    n = max(blocks, 12)
    base_w = (SM.DATA_OFFSET + 0x20000) // 4          # an unused stretch of the pool, words
    words = [rnd.randrange(1 << 32) for _ in range(SM.RX_WORDS * n)]
    ONE = SM.TYPE_OF["ONESHOT"]
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    bad_at = 3                                        # the block whose packet's check is wrong
    cmd_blk = 5                                       # the block whose packet spans the command block
    verify_from, send_from = n + 2, n + 30
    total = send_from + (SM.RX_WORDS * n) // SM.TX_WORDS + 6
    state = {"b": 0, "pg": [], "tx": []}

    def command(r, rx, seq, cmd, a0, a1):         # v0.20: as the ColdFire sends it, by TDM
        for o, w in SL.rx_page(SL.rx_units(SM.CMD_OFFSET // 4, [seq, cmd, a0, a1, 0, 0], seq)).items():
            m2.poke(r.state, rx + o, w)

    def at_dispatch(r):
        b = state["b"]
        pg = (m2.word(r.state, SM.TDM_PAGE) or 0) & 1
        state["pg"].append(pg)
        rx = SM.TDM_RX + (pg << 11) + 32
        if b < n:
            off = base_w + SM.RX_WORDS * b
            u = SL.rx_units(off, words[SM.RX_WORDS * b:SM.RX_WORDS * (b + 1)], b)
            if b == bad_at:
                u[255] = (u[255] + 1) & 0xFFFF
            if b == cmd_blk:
                u = SL.rx_units(SM.CMD_OFFSET // 4 - 60, [0x5A5A5A5A] * SM.RX_WORDS, b)
            for o, w in SL.rx_page(u, high=b % 2 == 0).items():
                m2.poke(r.state, rx + o, w)
        else:
            for o in range(0, 32 * 64, 64):           # stock's zeros in slots 8..15
                for k in range(8):
                    m2.poke(r.state, rx + o + 4 * k, 0)
        if b == verify_from:
            command(r, rx, 21, SM.CMD_VERIFY, base_w, SM.RX_WORDS * n)
        if b == send_from:
            command(r, rx, 22, SM.CMD_SEND, base_w, SM.RX_WORDS * n)
        state["b"] += 1

    def after_smp(r):
        at = SM.TDM_TX + (state["pg"][-1] << 11) + 56
        state["tx"].append(SL.tx_decode(lambda o: m2.word(r.state, at + o) or 0))

    def frames(b):
        return base_frame(sound, machines, t0=ONE, trigger=(b == 1),
                          overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()
    run = run_blocks(init, frames, total, extra_hooks={m3.DISPATCH: at_dispatch,
                                                       dsp.PING_SW: after_smp})
    ok = run["ok"]
    st = run["state"].state if ok else None

    def pool_word(w):
        return (m2.word(st, dsp.SMP_POOL_DDR + 4 * w) or 0) & 0xFFFFFFFF
    want = list(words)
    for blk in (bad_at, cmd_blk):                     # never written: the pool's zeros
        for k in range(SM.RX_WORDS * blk, SM.RX_WORDS * (blk + 1)):
            want[k] = 0
    got = [pool_word(base_w + k) for k in range(len(words))] if ok else []
    cmd_clean = ok and all(pool_word(SM.CMD_OFFSET // 4 - 60 + k) != 0x5A5A5A5A for k in range(SM.RX_WORDS))
    x = y = 0
    for w in want:
        x = (x + w) & 0xFFFFFFFF
        y = (y + x) & 0xFFFFFFFF
    stat = []
    if ok:
        for page in SM.REPLY_PAGES:
            h = []
            for k in range(8):
                w = m2.word(st, page + SM.REPLY_TAIL + 4 * k) or 0
                h += [w & 0xFFFF, w >> 16]
            stat.append(h)
    sent = {}
    for p in state["tx"]:
        if p:
            for k, w in enumerate(p[2:]):
                sent[p[0] + k] = w
    back = [sent.get(base_w + k) for k in range(len(words))]
    exact = smp_exact(run) if ok else (0, 1, 1)
    run.pop("state", None)
    checks = {
        "the run returns every block": ok,
        f"{n - 2} good packets (both justifications) put their words in the pool, one a block; "
        "the bad check's and the one over the command block wrote nothing": ok and got == want and cmd_clean,
        "VERIFY: the sums of the range, and its sequence, in both reply pages, checked": ok and all(
            h[15] == (SM.LINK_SEED + sum(h[:15])) & 0xFFFF and h[14] == 21
            and (h[10] | h[11] << 16) == x and (h[12] | h[13] << 16) == y for h in stat),
        "SEND: every word of the range back through slots 14..15, as the ColdFire decodes them":
            ok and back == want,
        "every sample track bit-exact to the model, every block": ok and exact[1] == exact[2] == 0,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"status": stat, "packets_back": sum(1 for p in state["tx"] if p),
                        "pages": sorted(set(state["pg"])), "exact": exact, "halt": run.get("halt")}}


# -- step 4 -------------------------------------------------------------------------------------------

# -- v0.45: FASCIA (type 18, docs/fascia.md) ---------------------------------------------------

FSC_OUT = ROOT / "out" / "fascia-dsp"


def fsc_audition():
    import fascia_audition as FA                 # noqa: PLC0415  (scripts/)
    return FA.PATCHES


def fsc2_panel(panel: dict) -> dict:
    """2026-12-21: a FASCIA 1 panel (an audition patch) as FASCIA 2's: fascia2.model.from_fascia1, the knobs a player would set.
    A panel of FASCIA 2's own comes back as it is"""
    if "EXCT" in panel:
        return panel
    from dnfw.fascia2 import bench as B2, model as M2D      # noqa: PLC0415
    kw = M2D.from_fascia1(panel)
    word = kw.pop("TUNE_W", None)                # stock's own word for TUNE goes before the knob, as in the models
    names = {"EXCT": M2D.EXCITERS, "BODY": M2D.BODIES, "MATL": M2D.MATERIALS}
    for c in kw:
        if c in names:
            kw[c] = names[c][int(kw[c])]
        elif c == "TUNE":
            kw[c] = 0x4000 + 256 * (int(kw[c]) - 64)
        else:
            kw[c] = min(max(int(round(kw[c])), 0), 127)
    if word is not None:
        kw["TUNE"] = int(word)
    return B2.panel(**kw)


def fsc_params(f, t: int, panel: dict) -> None:
    """a FASCIA track's 32 words for PANEL, this build's FASCIA"""
    if not FSM.FASCIA_V1:
        from dnfw.fascia2 import bench as B2, machines as F2M      # noqa: PLC0415
        for c, w in B2.words(fsc2_panel(panel)).items():
            f.param(t, F2M.SLOTS[c][1], w)
        return
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    for c, word in FB.panel_words(panel).items():
        f.param(t, FSM.OWN_SLOTS[c][1], word)


def fsc_frame(sound, machines, tracks: dict, trig=(), others=None, offs=()) -> bytes:
    """a frame: TRACKS = {t: (panel, note, vel)} on FASCIA, OTHERS = {t: (type, words)}; TRIG the
    tracks triggered this block"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    t0 = min(tracks) if tracks else 0
    f = base_frame(sound, machines, t0=FSM.TYPE if 0 in tracks else (others or {}).get(0, (4, {}))[0],
                   trigger=False, others={t: ty for t, (ty, _w) in (others or {}).items() if t != 0})
    for t, (ty, words) in (others or {}).items():
        f.header(FR.MACHINE, t, ty)
        f.header(FR.NOTE, t, 0x3C00)             # C4, as base_frame gives track 0
        if ty == SLP.TYPE and 25 not in words:   # 2026-12-19: SILT's TUNE at 0, as a unit's (sl_frame)
            f.param(t, 25, 0x4000)
        for slot, w in words.items():
            f.param(t, slot, w)
    for t, (panel, note, vel) in tracks.items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t)
    for t in offs:                               # v0.11: a note-off (mask 36 alone)
        f.trigger(t, masks=(36,))
    return f.to_bytes()


def fsc_live(panel, notes: dict, blocks: int, slot: int, controls=None, offs=()):
    """live.py's voice for SLOT (seed slot + 1) on PANEL (or CONTROLS(b)), NOTES = {block: (note,
    vel)} as the frame carries them -> 32 float32 a block"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB, live as LV   # noqa: PLC0415
    if not FSM.FASCIA_V1:                        # 2026-12-21: FASCIA 2's reference, the slot as fascia2.slot plays it
        from dnfw.fascia2 import bench as B2     # noqa: PLC0415
        ref, out, last = B2.SlotRef(slot), [], (60.0, 0)
        for b in range(blocks):
            if b in notes:
                last = (FB.note_seen(notes[b][0]), FB.vel_word(notes[b][1]) >> 8)
            out.append(ref.block(B2.words(fsc2_panel(controls(b) if controls else panel)), b in notes, b in offs, *last))
        return [np.asarray(x, np.float32) for x in out]
    v = LV.Voice(seed=slot + 1)
    out = []
    for b in range(blocks):
        if b in offs:                            # RIFT v0.39: the note-off (before a trig's strike, as the frame)
            v.note_off()
        if b in notes:
            n, vel = notes[b]
            v.note_on(FB.note_seen(n), FB.vel_seen(vel))
        out.append(v.block(FB.panel_seen(controls(b) if controls else panel)))
    return [np.asarray(x, np.float32) for x in out]


EXACT_NOTES: dict = {}


def exact_note(kind: str, blocks, n: int) -> None:
    """2026-12-22 (DN2 mk2's warning: a voice that never ran counted as bit-exact): each comparison with a model, by the line that asked for it: how many
    voices' blocks it compared and how many had a sample over 1e-5. main() lists those that compared nothing, or only silence"""
    loud = sum(1 for blk in blocks for v in blk.values() if V.peak(v["out"]) > 1e-5)
    f = sys._getframe(2)
    k = f"{f.f_code.co_name}:{f.f_lineno} {kind}"
    a = EXACT_NOTES.setdefault(k, [0, 0, 0])
    a[0] += 1
    a[1] += n
    a[2] += loud


def fsc_exact(rr) -> tuple[int, int, int]:
    """(blocks with FASCIA voices, output words differing from the model, state words differing)"""
    n = om = sm = 0
    for blk in rr.get("fsc", []):
        for v in blk.values():
            n += 1
            om += v["out_mismatches"]
            sm += v["state_mismatches"]
    exact_note("fsc", rr.get("fsc", []), n)
    return n, om, sm


def fsc_bits(rr, t) -> list[list[int]]:
    return [blk[t]["bits"] if t in blk else None for blk in rr.get("fsc", [])]


def fsc_vs_live(rr, t, want) -> tuple[int, float]:
    """(blocks whose 32 words differ from live.py's, the max abs difference)"""
    import numpy as np                           # noqa: PLC0415
    bad, dmax = 0, 0.0
    for b, w in enumerate(want):
        got = fsc_bits(rr, t)[b] if b < len(rr.get("fsc", [])) else None
        if got is None:
            bad += 1
            continue
        g = np.array(got, np.uint32).view(np.float32)
        if not np.array_equal(g.view(np.uint32), w.view(np.uint32)):
            bad += 1
        dmax = max(dmax, float(np.max(np.abs(g.astype(np.float64) - w.astype(np.float64)))))
    return bad, dmax


def fsc_wav(path: pathlib.Path, x) -> None:
    import numpy as np                           # noqa: PLC0415
    import wave as _w                            # noqa: PLC0415
    x = np.asarray(x, np.float64)
    pk = float(np.max(np.abs(x))) or 1.0
    y = x / max(pk, 1.0) * 0.98
    path.parent.mkdir(parents=True, exist_ok=True)
    with _w.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((y * 32767).astype("<i2").tobytes())


def step_fascia(init, sound, machines, blocks=8) -> dict:
    """v0.45: FASCIA's assembled code against live.py, bit for bit. Two audition patches
    (scripts/fascia_audition.py) on track 0: its first note struck on block 1, then BLOCKS of its
    ring; FASCIA's buffer at its tail must be dnfw.fascia.program's model (run on the DSP's memory
    at FASCIA's entry) and live.Voice's block (the panel the frame carries) word for word. Then
    the idle rule: a short hit run until the voice rests (its buffer zeros, the model's and
    live's alike), a steal (a second note while it sounds: the fade, then the strike), and p-locks
    moving mid-note (TUNE and GEOM retune, MORPH ramps, a post stage switched on and off)."""
    if not FSM.FASCIA_V1:
        return step_fascia2(init, sound, machines)
    import numpy as np                           # noqa: PLC0415
    res, bad = {}, []
    pats = fsc_audition()
    # (owner, 2026-11-08: the gate needs the bit-exact part, not the whole audition: two patches,
    # a struck bar and the costliest; test_fascia_program and fascia_dsp_compare hold the rest)
    for name in ("01_tubular_bell", "20_snare_wires"):
        panel, evs, secs, trem = pats[name]
        note, vel = evs[0][1], evs[0][2]
        n = blocks + 2
        rr = run_blocks(init, lambda b, panel=panel, note=note, vel=vel: fsc_frame(
            sound, machines, {0: (panel, note, vel)}, trig=(0,) if b == 1 else ()), n)
        want = fsc_live(panel, {1: (note, vel)}, n, 0)
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, 0, want)
        ok = rr["ok"] and ex[0] == n and ex[1:] == (0, 0) and lb == 0
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, 0) if b_ is not None]
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": float(max((np.max(np.abs(g)) for g in got), default=0.0)), "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    fascia {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g})", flush=True)
    # the idle rule: a short hit until the voice rests
    short = dict(BODA=0, DAMP=127, MATL=0, HARD=127, MIX=0, DEC=0, LPG=0)
    n_idle = 120
    rr = run_blocks(init, lambda b: fsc_frame(sound, machines, {0: (short, 60, 1.0)}, trig=(0,) if b == 1 else ()),
                    n_idle)
    want = fsc_live(short, {1: (60, 1.0)}, n_idle, 0)
    ex = fsc_exact(rr)
    lb, dmax = fsc_vs_live(rr, 0, want)
    zeros_from = next((b for b in range(n_idle - 1, 0, -1) if np.any(want[b] != 0)), 0) + 1
    rested = rr["ok"] and all(not any(fsc_bits(rr, 0)[b]) for b in range(zeros_from, n_idle))
    idle = {"ok": rr["ok"] and ex[1:] == (0, 0) and lb == 0 and rested and zeros_from < n_idle,
            "rests_after_block": zeros_from, "model_mismatch": ex[1:], "live_blocks_differing": lb}
    # a steal: a second note on the sounding voice (the old sound faded over a block, the
    # strike the block after), then p-locks moving every few blocks
    pan = pats["03_vibraphone"][0]

    def moving(b):
        p_ = dict(pan)
        if b >= 6:
            p_["TUNE"] = 64 + 3 * (b - 6)
        if b >= 9:
            p_["GEOM"], p_["MORPH"] = 40 + b, 20 * (b % 3)
        if 11 <= b < 15:
            p_["SKIN"], p_["SHIFT"], p_["DRIVE"] = 100, 90, 100
        return p_
    n_st = 18
    rr = run_blocks(init, lambda b: fsc_frame(sound, machines, {0: (moving(b), 60 if b < 4 else 67, 0.8)},
                                              trig=(0,) if b in (1, 4) else ()), n_st)
    want = fsc_live(None, {1: (60, 0.8), 4: (67, 0.8)}, n_st, 0, controls=moving)
    ex = fsc_exact(rr)
    lb, dmax2 = fsc_vs_live(rr, 0, want)
    steal = {"ok": rr["ok"] and ex[1:] == (0, 0) and lb == 0, "model_mismatch": ex[1:], "live_blocks_differing": lb,
             "max_abs_diff": dmax2}
    # RIFT v0.39 (the v0.37 review's F-B1): a runaway loop (BEND and COUP at their ends, POS 64, FDBK 32): its state
    # bounded at SAT (no fault), then its note-off's fade, bit-exact to the model and live.py
    from dnfw.fascia import bench as FB, live as LV, machines as FSMM      # noqa: PLC0415
    run_p = dict(FSMM.DEFAULTS)
    run_p.update(BEND=127, COUP=127, POS=64, FDBK=32)
    vv = LV.Voice(seed=1)
    vv.note_on(FB.note_seen(60), FB.vel_seen(1.0))
    sat_b = next((k for k in range(1000) if (vv.block(FB.panel_seen(run_p)) is not None and vv.sat)), 999) + 1
    n_rw = sat_b + 40
    rr = run_blocks(init, lambda b: fsc_frame(sound, machines, {0: (run_p, 60, 1.0)}, trig=(0,) if b == 1 else (),
                                              offs=(0,) if b == sat_b + 20 else ()), n_rw)
    want = fsc_live(run_p, {1: (60, 1.0)}, n_rw, 0, offs=(sat_b + 20,))
    ex = fsc_exact(rr)
    lb, dmax3 = fsc_vs_live(rr, 0, want)
    tail = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, 0)[sat_b + 25:] if b_ is not None]
    runaway = {"ok": rr["ok"] and sat_b < 1000 and ex[1:] == (0, 0) and lb == 0 and bool(tail)   # (the v0.39 review's
               and float(np.max(np.abs(tail[-1]))) > 0,                                                # H-C2: it was bounded)
               "sat_block": sat_b, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax3}
    checks = {
        "every audition patch: strike and ring bit-exact to the model and to live.py, every block": not bad,
        "v0.39: a runaway loop bounded (no fault), then faded at its note-off, bit-exact to the model and live.py":
            runaway["ok"],
        "the idle rule: a short hit rests (zeros from then on), bit-exact to the model and live.py": idle["ok"],
        "a steal (the fade, then the strike) and p-locks moving mid-note: bit-exact to the model and live.py":
            steal["ok"],
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"patches": res, "idle": idle, "steal": steal, "runaway": runaway, "failing": bad}}


def step_fascia2(init, sound, machines) -> dict:
    """FASCIA 2's assembled code in the walk against live.Voice (fascia2.bench.SlotRef) and the run-mode model, bit for bit:
    every body struck and driven, a note struck again over it, a note-off; knobs moving; two tracks at once; and a control
    (the reference one TUNE unit off must be told apart)"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.fascia2 import bench as B2, machines as F2M, model as M2D      # noqa: PLC0415
    if FSM.FASCIA_V1:
        return {"ok": False, "checks": {"this build has FASCIA 2": False}, "numbers": {}}
    res, n = {}, 16

    def frame(tracks, trig, offs):
        f = base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
        for t, (k, note, vel) in tracks.items():
            f.header(FR.MACHINE, t, FSM.TYPE)
            for c, w in B2.words(k).items():
                f.param(t, F2M.SLOTS[c][1], w)
            f.header(FR.NOTE, t, FB.note_word(note))
            f.header(FSP.VEL_OFFSET, t, vel << 8)
        for t in trig:
            f.trigger(t)
        for t in offs:
            f.trigger(t, masks=(36,))
        return f.to_bytes()

    def run(name, tracks_of, trigs, offs=(), skew=0, spare=None, light=None):
        """TRACKS_OF(b) = {t: (panel, note, vel)}; TRIGS, OFFS: {block: tracks}"""
        offs = dict(offs)
        from dnfw.perc import guard as G         # noqa: PLC0415

        def clock(r):                            # SPARE: what the frame before left our voices before LIMIT (slot.crowded); at
                                                 # SMEAR's entry: after PERC's, where the guard works LIMIT out from OURS_END, and
                                                 # before the walk's, where the runner's model takes its memory
            lim, per, m0 = (m2.word(r.state, a) or 0 for a in (G.LIMIT, G.PERIOD, G.MARK0))
            m2.poke(r.state, G.OURS_END, (m0 - per + lim - spare) & 0xFFFFFFFF)
        rr = run_blocks(init, lambda b: frame(tracks_of(b), trigs.get(b, ()), offs.get(b, ())), n,
                        **({} if spare is None else {"extra_hooks": {dsp.SMEAR_SW: clock}}))
        ts = sorted(tracks_of(0))

        def struck_light(b, t):                  # (as the DSP latched it: a slot struck again strikes the block after)
            x = [rr["fsc"][j][t].get("light", 0) for j in range(b, min(b + 1, len(rr["fsc"]))) if t in rr["fsc"][j]]
            return bool(x and x[0])
        refs, out = {t: B2.SlotRef(t) for t in ts}, {t: [] for t in ts}
        for b in range(n):
            for t, (k, note, vel) in tracks_of(b).items():
                w = B2.words(k)
                w["TUNE"] += skew
                out[t].append(refs[t].block(w, t in trigs.get(b, ()), t in offs.get(b, ()), note, vel, struck_light(b, t)))
        ex = fsc_exact(rr)
        diff = {t: fsc_vs_live(rr, t, out[t]) for t in ts}
        peak = max((float(np.abs(x).max()) for t in ts for x in out[t]), default=0.0)
        same = bool(rr["ok"] and ex[1:] == (0, 0) and all(d[0] == 0 for d in diff.values()) and peak > 1e-3)
        ok = same if not skew else any(d[0] for d in diff.values())
        if light is not None:
            ok = ok and all(struck_light(5, t) == light for t in ts)
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": diff, "peak": peak, "halt": rr.get("halt")}
        print(f"    fascia2 {name}: {'ok' if ok else 'FAIL'} (model {ex[1:]}, live {diff}, peak {peak:.3g}{', ' + str(rr.get('halt')) if rr.get('halt') else ''})", flush=True)
    only = [x for x in os.environ.get("F2_CASES", "").split(",") if x]          # (parts of the scene, run beside each other)
    for body in M2D.BODIES:
        for exct in ("MALLET", "BOW"):
            if only and body not in only:
                continue
            k = B2.panel(BODY=body, EXCT=exct, VARY=60, CHAR=40)
            run(f"{body} {exct}", lambda b, k=k: {0: (k, 69 if b < 8 else 76, 100 if b < 8 else 70)}, {1: (0,), 8: (0,)}, {13: (0,)})
    if not only or "rest" in only or "LIGHT" in only:
        for nm, sp, lt in (("LIGHT when the frame before left little", 20_000, True), ("in full when it left plenty", 300_000, False)):
            run(f"COUPLED struck {nm}", lambda b: {0: (B2.panel(BODY="COUPLED", SPRD=90), 60, 100)}, {1: (0,)}, spare=sp, light=lt)
    if not only or "rest" in only:
        ks = [B2.panel(BODY="MODAL", FDBK=f, LPG=g, FOLD=o, TREM=r) for f, g, o, r in
              ((0, 0, 0, 0), (60, 0, 0, 0), (60, 80, 0, 50), (0, 80, 60, 50), (0, 0, 60, 0))]
        run("knobs moving", lambda b: {0: (ks[min(b // 3, 4)], 52, 110)}, {1: (0,)})
        two = {0: (B2.panel(), 60, 100), 9: (B2.panel(BODY="TUBE", EXCT="BLOW"), 67, 90)}
        run("two tracks at once", lambda b: two, {1: (0, 9)})
        run("control: the reference's TUNE one unit off", lambda b: {0: (B2.panel(), 60, 100)}, {1: (0,)}, skew=1)
    return {"ok": bool(res) and all(r["ok"] for r in res.values()), "checks": {k: r["ok"] for k, r in res.items()}, "numbers": res}


# -- RIFT: ORGAN (type 19, docs/organ.md), in FASCIA's walk --------------------------------------

def og_frame(sound, machines, organs: dict, trig=(), fascias=None, offs=()) -> bytes:
    """a frame: ORGANS = {t: (panel, note)} on ORGAN, FASCIAS = {t: (panel, note, vel)} on FASCIA;
    TRIG the tracks triggered this block"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.organ import bench as OB, live as OL   # noqa: PLC0415
    t0 = OGP.TYPE if 0 in organs else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, spec in organs.items():
        panel, note = spec[0], spec[1]
        f.header(FR.MACHINE, t, OGP.TYPE)
        for w, ride in zip(OB.knobs_words(panel), OL.RIDES):
            f.param(t, FSM.SLOTS[ride][1], w)
        f.header(FR.NOTE, t, FB.note_word(note))
        if len(spec) > 2:                            # v0.5: the trig's velocity, 0..127
            f.header(FSP.VEL_OFFSET, t, (int(spec[2]) & 0xFF) << 8)
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t)
    for t in offs:                                # RIFT v0.41: the note-off (mask 36)
        f.trigger(t, masks=(36,))
    return f.to_bytes()


def og_live(panel_of, notes: dict, blocks: int, slot: int, vel: int = 127):
    """live.Voice for SLOT: PANEL_OF(b), NOTES = {block: note} -> 32 float32 a block"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.organ import bench as OB, live as OL   # noqa: PLC0415
    v = OL.Voice(OL.tables(), slot)
    out = []
    for b in range(blocks):
        out.append(np.asarray(v.block(OB.knobs_seen(OB.knobs_words(panel_of(b))), b in notes,
                                      FB.note_seen(notes.get(b, 60.0)), vel), np.float32))
    return out


def quiet_rest_case(init, frame_of, label: str) -> tuple[bool, dict]:
    """RIFT v0.41 (the owner: "cut the note off after it's silent"): a voice of ORGAN, CONTOUR or SPALL
    on track 0, struck on block 1, rests once its track's buffer has stayed silent after the AMP for
    perc.program.MNM_QUIET_BLOCKS blocks, and its next note (block REST_AT) wakes it. The silence is
    made right after track 0's amp (as step_perc's rest run); the control is the same run without
    it. FRAME_OF(b, trig, offs) -> the frame. Both runs: the DSP equal to the model.
    RIFT v0.41 (the release review's Q-B1): only a released voice rests: the note-off on block 2; a third run,
    hushed the same way with no note-off (held), must not rest."""
    import numpy as np                           # noqa: PLC0415
    # stabilization (F18): the count is RIFT_QUIET_BLOCKS (1 s). The runs skip ahead: on block 3 slot 0's silence
    # count is set to RIFT_QUIET_BLOCKS - MNM_QUIET_BLOCKS, so it rests where v0.56's did; a fourth run, hushed the
    # same with no skip, must still be ringing there (a 64-block dip no longer ends the tail)
    quiet_n = getattr(PP, "RIFT_QUIET_BLOCKS", PP.MNM_QUIET_BLOCKS)
    rest_at = PP.MNM_QUIET_BLOCKS + 4
    cur = {"b": 0, "hush": True, "skip": True}

    def frames(b, offs=True):
        cur["b"] = b
        return frame_of(b, (0,) if b in (1, rest_at) else (), (0,) if offs and b == 2 else ())

    def hush(r):
        if cur["hush"] and cur["b"] < rest_at - 1:
            buf = m2.word(r.state, PP.BUFFERS) or 0
            for k in range(BLOCK):
                m2.poke(r.state, buf + 4 * k, 0)
        if cur["skip"] and cur["b"] == 3 and quiet_n > PP.MNM_QUIET_BLOCKS:
            a = PP.MNM_SCRATCH + PP.RESTS_OFF       # slot 0's count
            m2.poke(r.state, a, (m2.word(r.state, a) or 0) + quiet_n - PP.MNM_QUIET_BLOCKS)
    rr = _slim(run_blocks(init, frames, rest_at + 3, extra_hooks={AMP_RETURN: hush}))
    rh = _slim(run_blocks(init, lambda b: frames(b, offs=False), rest_at + 3, extra_hooks={AMP_RETURN: hush}))
    cur["skip"] = False
    rl = _slim(run_blocks(init, frames, rest_at + 3, extra_hooks={AMP_RETURN: hush})) if quiet_n > PP.MNM_QUIET_BLOCKS else None
    cur["hush"] = False
    rc = _slim(run_blocks(init, lambda b: frame_of(b, (0,) if b == 1 else (), (0,) if b == 2 else ()), rest_at + 3))

    def pk(run, b):
        got = fsc_bits(run, 0)
        if b >= len(got) or got[b] is None:
            return None
        return float(np.max(np.abs(np.array(got[b], np.uint32).view(np.float32))))
    quiet, ctl, held = pk(rr, rest_at - 2), pk(rc, rest_at - 2), pk(rh, rest_at - 2)
    dip = pk(rl, rest_at - 2) if rl is not None else 1.0     # released, silent 64 blocks: still ringing (F18)
    exl = fsc_exact(rl) if rl is not None else (0, 0, 0)
    wake = max((pk(rr, b) or 0.0) for b in (rest_at, rest_at + 1))
    ex, exc, exh = fsc_exact(rr), fsc_exact(rc), fsc_exact(rh)
    ok = bool(rr["ok"] and rc["ok"] and rh["ok"] and ex[1:] == (0, 0) and exc[1:] == (0, 0) and exh[1:] == (0, 0)
              and quiet == 0.0 and ctl is not None and ctl > 1e-5 and wake > 1e-5 and held is not None and held > 1e-5
              and (rl is None or (rl["ok"] and exl[1:] == (0, 0))) and dip is not None and dip > 1e-5)
    print(f"    {label} quiet rest: {'ok' if ok else 'FAIL'} (released and silent: rested {quiet}; held and silent: "
          f"{held}; control {ctl}; woken {wake}; released, silent 64 blocks only: {dip})", flush=True)
    return ok, {"rested_peak": quiet, "held_peak": held, "control_peak": ctl, "woken_peak": wake, "dip_64_peak": dip,
                "model_mismatch": (ex[1:], exc[1:], exh[1:])}


def step_organ(init, sound, machines, blocks=8) -> dict:
    """RIFT: ORGAN's assembled code against live.Voice, bit for bit, in FASCIA's walk. Two of Ravel's
    presets struck on block 1 (their pipes speaking over the blocks after); a steal (a second note:
    the fade, then the strike) with knobs moving mid-note (a rank drawn, the stop changed, the
    celeste on); ORGAN on track 0 beside FASCIA on track 1, both exact; and track 0 switched from
    FASCIA to ORGAN mid-run (the walk's type-change reset: the organ starts clean at its trig)."""
    import importlib.util                        # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    spec = importlib.util.spec_from_file_location("organ_ref", ROOT / "scripts" / "organ_ref.py")
    OR = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(OR)
    from dnfw.organ import live as OL            # noqa: PLC0415
    res, bad = {}, []

    def judge(name, rr, want, t=0, extra=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and extra)
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    organ {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
        return pk
    n = blocks + 2
    for name in ("INFINITE", "TROMPETTE"):
        eff, note = OR.CASES[name]
        panel = {c: int(v) for c, v in zip(OL.CONTROLS, eff)}
        rr = run_blocks(init, lambda b, panel=panel, note=note: og_frame(
            sound, machines, {0: (panel, float(note))}, trig=(0,) if b == 1 else ()), n)
        want = og_live(lambda b, panel=panel: panel, {1: float(note)}, n, 0)
        pk = judge(name, rr, want)
        res[name]["ok"] = res[name]["ok"] and pk > 0.001
    # a steal and moving knobs
    def moving(b):
        q = {"STOP": 2, "R8": 100, "R4": 80}
        if b >= 6:
            q["R16"] = 90
        if b >= 8:
            q["STOP"], q["CELESTE"], q["TREM"] = 4, 80, 60
        return q
    n_st = 14
    rr = run_blocks(init, lambda b: og_frame(sound, machines, {0: (moving(b), 60.0 if b < 4 else 67.0)},
                                             trig=(0,) if b in (1, 4) else ()), n_st)
    judge("steal and moving knobs", rr, og_live(moving, {1: 60.0, 4: 67.0}, n_st, 0))
    # beside FASCIA
    fpanel = fsc_audition()["01_tubular_bell"][0]
    rr = run_blocks(init, lambda b: og_frame(sound, machines, {0: ({}, 55.0)}, trig=(0, 1) if b == 1 else (),
                                             fascias={1: (fpanel, 72, 1.0)}), n)
    judge("ORGAN beside FASCIA (ORGAN)", rr, og_live(lambda b: {}, {1: 55.0}, n, 0))
    judge("ORGAN beside FASCIA (FASCIA)", rr, fsc_live(fpanel, {1: (72, 1.0)}, n, 1), t=1)
    # v0.5: pages 3 and 4 and the velocity (the percussion, click, mixture, rotor, breath, break, edge)
    p34 = {"STOP": 2, "PERC": 110, "PDEC": 50, "KCLK": 100, "MIXT": 90, "MCHR": 80, "MTUN": 50, "ROTR": 90, "RSPD": 100,
           "BRTH": 100, "TURB": 110, "BREK": 120, "BDEP": 100, "PRES": 60, "BLOM": 40, "EDGE": 80, "PVEL": 70}
    n34 = 14
    rr = run_blocks(init, lambda b: og_frame(sound, machines, {0: (p34, 62.0, 90)}, trig=(0,) if b == 1 else ()), n34)
    pk34 = judge("pages 3 and 4", rr, og_live(lambda b: p34, {1: 62.0}, n34, 0, 90))
    res["pages 3 and 4"]["ok"] = res["pages 3 and 4"]["ok"] and pk34 > 0.001
    # FASCIA, then the same track on ORGAN: the walk's reset
    n_sw = 12

    def sw(b):
        if b < 5:
            return og_frame(sound, machines, {}, trig=(0,) if b == 1 else (), fascias={0: (fpanel, 60, 1.0)})
        return og_frame(sound, machines, {0: ({"STOP": 0}, 62.0)}, trig=(0,) if b == 7 else ())
    rr = run_blocks(init, sw, n_sw)
    want_o = og_live(lambda b: {"STOP": 0}, {7 - 5: 62.0}, n_sw - 5, 0)
    ex = fsc_exact(rr)
    got = fsc_bits(rr, 0)
    quiet = all(not any(got[b] or [0]) for b in range(5, 7)) if len(got) >= 7 else False
    exact_o = len(got) == n_sw and all(np.array_equal(np.array(got[b], np.uint32), want_o[b - 5].view(np.uint32))
                                         for b in range(5, n_sw))
    ok_sw = bool(rr["ok"] and ex[1:] == (0, 0) and quiet and exact_o and np.max(np.abs(want_o[-1])) > 0.001)
    res["FASCIA -> ORGAN on one track"] = {"ok": ok_sw, "model_mismatch": ex[1:], "quiet_until_trig": quiet,
                                          "organ_exact": exact_o}
    if not ok_sw:
        bad.append("switch")
    print(f"    organ FASCIA -> ORGAN: {'ok' if ok_sw else 'FAIL'}", flush=True)
    ok_q, res["v0.41 quiet rest"] = quiet_rest_case(
        init, lambda b, trig, offs: og_frame(sound, machines, {0: ({}, 60.0)}, trig=trig, offs=offs), "organ")
    checks = {
        "two of Ravel's presets: the strike and the pipes speaking, bit-exact to the model and live.Voice":
            all(res[k]["ok"] for k in ("INFINITE", "TROMPETTE")),
        "a steal (the fade, then the strike) and knobs moving mid-note: bit-exact": res["steal and moving knobs"]["ok"],
        "ORGAN beside FASCIA: both bit-exact": res["ORGAN beside FASCIA (ORGAN)"]["ok"] and res["ORGAN beside FASCIA (FASCIA)"]["ok"],
        "a track switched from FASCIA to ORGAN: quiet until its trig, then bit-exact": ok_sw,
        "v0.5: pages 3 and 4 with a velocity: bit-exact": res["pages 3 and 4"]["ok"],
        "v0.41: released and silent after the AMP for MNM_QUIET_BLOCKS blocks, the voice rests; held, it does not; its next note wakes it": ok_q,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"cases": res, "failing": bad}}


# -- RIFT: SILT (type 20, docs/silt-dsp.md), in FASCIA's walk ------------------------------------

def sl_frame(sound, machines, silts: dict, trig=(), offs=(), fascias=None, tunes=None) -> bytes:
    """a frame: SILTS = {t: (knobs, note, vel)} on SILT, FASCIAS = {t: (panel, note, vel)} on FASCIA;
    TRIG the tracks triggered (mask 34, as the ColdFire's note-on: mask 36's bit clear), OFFS the
    tracks whose note-off (mask 36) is in this frame"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.silt import bench as SB            # noqa: PLC0415
    from dnfw.organ import live as OL            # noqa: PLC0415
    t0 = SLP.TYPE if 0 in silts else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, (kn, note, vel) in silts.items():
        f.header(FR.MACHINE, t, SLP.TYPE)
        for w, ride in zip(SB.knobs_words(kn), OL.RIDES):
            f.param(t, FSM.SLOTS[ride][1], w)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, (int(vel) & 0xFF) << 8)
        # 2026-12-19: TUNE (WaveTone's record 238, frame slot 25: silt.live.TUNE_MOD), 0 unless asked: as a unit's
        # (MACHINE SEL's commit starts it at 0x4000); base_frame fills the machine's slots on track 0 only
        f.param(t, 25, (tunes or {}).get(t, 0x4000))
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in offs:
        f.trigger(t, masks=(36,))
    return f.to_bytes()


def sl_live(knobs_of, notes: dict, blocks: int, slot: int, offs=(), vel: int = 127, skew=0, tune_of=None):
    """live.SlotVoice for SLOT: KNOBS_OF(b), NOTES = {block: note}, OFFS the note-off blocks.
    SKEW (the negative control) moves knob 8 (PRESS) by that much in live only"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.silt import bench as SB, live as SLV   # noqa: PLC0415
    if not SLM.SILT_V1:                          # 2026-12-22: SILT 2's reference, the slot as silt2.slot plays it
        from dnfw.silt2 import bench as B2S, model as M2S    # noqa: PLC0415
        from dnfw.organ import live as OL        # noqa: PLC0415
        ref, out, nv = B2S.Ref(slot), [], 60.0
        for b in range(blocks):
            nv = notes.get(b, nv)
            k = B2S.back(dict(zip(M2S.CONTROLS, SB.knobs_words(knobs_of(b)))))
            k["PRESS"] = min(127, k["PRESS"] + skew)
            tw = min(max(tune_of(b) if tune_of else SLV.TUNE_ZERO, 4 << 8), 124 << 8)
            out.append(np.asarray(ref.block(k, (tw - (64 << 8)) * (100.0 / 256.0), b in notes, b in offs, FB.note_seen(nv), vel), np.float32))
        return out
    v = SLV.SlotVoice(slot)
    out = []
    for b in range(blocks):
        seen = list(SB.knobs_seen(SB.knobs_words(knobs_of(b))))
        seen[8] = min(127, seen[8] + skew)
        tw = tune_of(b) if tune_of else SLV.TUNE_ZERO
        out.append(np.asarray(v.dsp_block(seen, b in notes, FB.note_seen(notes.get(b, 60.0)), vel, b in offs, tw),
                              np.float32))
    return out


def step_silt(init, sound, machines) -> dict:
    """RIFT: SILT's assembled code against live.SlotVoice, bit for bit, in FASCIA's walk: the init
    sound (the slot's lines clearing over its first 24 blocks while the note waits, then the bow,
    the note-off and the release); FIBER MASS DEEP with knobs moving; SKIN on track 0 beside SILT's
    grains on track 1; a track switched from FASCIA to SILT (the walk's reset: the lines clear
    again); and a negative control (live with PRESS one step off must be told apart)."""
    import numpy as np                           # noqa: PLC0415
    from dnfw.silt import bench as SB            # noqa: PLC0415
    res, bad = {}, []

    def judge(name, rr, want, t=0, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 0.001 or not need_sound))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    silt {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
        return lb
    n = 34
    init_kn = SB.panel_knobs()
    rr = run_blocks(init, lambda b: sl_frame(sound, machines, {0: (init_kn, 55.0, 110)},
                                             trig=(0,) if b == 1 else (), offs=(0,) if b == 30 else ()), n)
    judge("the init sound: clear, bow, note-off", rr, sl_live(lambda b: init_kn, {1: 55.0}, n, 0, offs=(30,), vel=110))
    # the negative control on the same run: live one step of PRESS away must differ
    lb_neg = fsc_vs_live(rr, 0, sl_live(lambda b: init_kn, {1: 55.0}, n, 0, offs=(30,), vel=110, skew=1))[0]
    res["negative control: PRESS + 1 in live only"] = {"ok": lb_neg > 0, "live_blocks_differing": lb_neg}
    print(f"    silt negative control: {'ok' if lb_neg > 0 else 'FAIL'} ({lb_neg} blocks told apart)", flush=True)

    def mass(b):
        kn = SB.panel_knobs(MAT="FIBER", MODE="MASS", QUAL="DEEP", VOICES=127, SPREAD=70, DENS=60)
        kn[8] = 40 + (b * 3) % 80                # PRESS moving
        kn[21] = (b * 5) % 128                   # FORM moving
        return kn
    rr = run_blocks(init, lambda b: sl_frame(sound, machines, {0: (mass(b), 48.0, 120)},
                                             trig=(0,) if b in (1, 29) else ()), n)
    judge("FIBER MASS DEEP, knobs moving, a retrigger", rr, sl_live(mass, {1: 48.0, 29: 48.0}, n, 0, vel=120))
    # 2026-12-19 (the owner: TUNE as a modulation destination): slot 25 moving every block, as an LFO on TUNE moves
    # it (+-11.7 semitones), and past both ends of its range (0x0000, 0xFFFF: clamped to -60, +60); the model held
    # at 0 must differ (the pitch is heard)
    from dnfw.silt import live as SLV2          # noqa: PLC0415

    def tune_of(b):
        return {6: 0x0000, 7: 0xFFFF}.get(b, 0x4000 + (b * 347) % 6000 - 3000)
    if SLV2.TUNE_MOD:
        rr = run_blocks(init, lambda b: sl_frame(sound, machines, {0: (init_kn, 55.0, 110)}, trig=(0,) if b == 1 else (),
                                                 offs=(0,) if b == 30 else (), tunes={0: tune_of(b)}), n)
        judge("TUNE moving every block (an LFO on TUNE), its ends", rr,
              sl_live(lambda b: init_kn, {1: 55.0}, n, 0, offs=(30,), vel=110, tune_of=tune_of))
        lb_t = fsc_vs_live(rr, 0, sl_live(lambda b: init_kn, {1: 55.0}, n, 0, offs=(30,), vel=110))[0]
        res["negative control: TUNE held at 0 in live only"] = {"ok": lb_t > 0, "live_blocks_differing": lb_t}
        print(f"    silt TUNE negative control: {'ok' if lb_t > 0 else 'FAIL'} ({lb_t} blocks told apart)", flush=True)
        if not lb_t > 0:
            bad.append("tune control")
    # 2026-12-20 (the auditor's F98, report 44): a short note (16 blocks, 10.7 ms) on SILT's material, BOW, released
    # before its output passed -80 dBFS: with live.SEED_LVL the follower starts at 1.0, so it rings and is heard (the
    # model: from block 113); the control, the model with the seed off, rests it at the note-off unheard
    if SLV2.LONG_TAIL and SLV2.SEED_LVL:
        n_sh = 130
        bw = SB.panel_knobs(MAT="SILT", GEST="BOW")
        rr = run_blocks(init, lambda b: sl_frame(sound, machines, {0: (bw, 55.0, 110)}, trig=(0,) if b == 1 else (),
                                                 offs=(0,) if b == 40 else ()), n_sh)
        judge("a 10.7 ms note on SILT, BOW: heard after its note-off (F98)", rr,
              sl_live(lambda b: bw, {1: 55.0}, n_sh, 0, offs=(40,), vel=110))
        got_sh = fsc_bits(rr, 0)
        pk_sh = max((float(np.max(np.abs(np.array(g, np.uint32).view(np.float32)))) for g in got_sh[40:] if g is not None),
                    default=0.0)
        SLV2.SEED_LVL = False
        try:
            want0 = sl_live(lambda b: bw, {1: 55.0}, n_sh, 0, offs=(40,), vel=110)
        finally:
            SLV2.SEED_LVL = True
        pk0 = float(max(np.max(np.abs(w)) for w in want0[40:]))
        ok_sh = pk_sh > 1e-3 and (pk0 < 1e-4 or not SLM.SILT_V1)      # (SILT 2 has no such seed to switch off: heard, is the check)
        res["F98: the short note heard; seed off, silent"] = {"ok": ok_sh, "dsp_peak_after_off": pk_sh,
                                                             "model_seed_off_peak": pk0}
        print(f"    silt F98 short note: {'ok' if ok_sh else 'FAIL'} (DSP peak after the note-off {pk_sh:.4g}; "
              f"seed off {pk0:.3g})", flush=True)
        if not ok_sh:
            bad.append("F98 short note")
    skin = SB.panel_knobs(MAT="SKIN", GEST="STACC", SNAP=104, VISC=28)
    grains = SB.panel_knobs(MAT="SILT", MODE="SWARM", GEST="FRACT", DENS=64, COHE=100)
    rr = run_blocks(init, lambda b: sl_frame(sound, machines, {0: (skin, 60.0, 100), 1: (grains, 43.0, 100)},
                                             trig=(0, 1) if b == 1 else ()), n)
    judge("SKIN beside SILT's grains (SKIN)", rr, sl_live(lambda b: skin, {1: 60.0}, n, 0, vel=100))
    judge("SKIN beside SILT's grains (SILT)", rr, sl_live(lambda b: grains, {1: 43.0}, n, 1, vel=100), t=1)
    # FASCIA, then the same track on SILT: the walk's reset, the lines clear again
    fpanel = fsc_audition()["01_tubular_bell"][0]
    fl = SB.panel_knobs(MAT="FLUID", GEST="BOW", DENS=56, VISC=26)
    n_sw = 40

    def sw(b):
        if b < 5:
            return sl_frame(sound, machines, {}, trig=(0,) if b == 1 else (), fascias={0: (fpanel, 60, 1.0)})
        return sl_frame(sound, machines, {0: (fl, 50.0, 127)}, trig=(0,) if b == 6 else ())
    rr = run_blocks(init, sw, n_sw)
    want = sl_live(lambda b: fl, {1: 50.0}, n_sw - 5, 0)
    got = fsc_bits(rr, 0)
    ex = fsc_exact(rr)
    exact = len(got) == n_sw and all(got[b] is not None and np.array_equal(np.array(got[b], np.uint32),
                                                                             want[b - 5].view(np.uint32))
                                     for b in range(5, n_sw))
    ok_sw = bool(rr["ok"] and ex[1:] == (0, 0) and exact and np.max(np.abs(want[-1])) > 0.0005)
    res["FASCIA -> SILT on one track"] = {"ok": ok_sw, "model_mismatch": ex[1:], "silt_exact": exact}
    if not ok_sw:
        bad.append("switch")
    print(f"    silt FASCIA -> SILT: {'ok' if ok_sw else 'FAIL'}", flush=True)
    # RIFT v0.43 (v0.42's review, S-B1): SILT, then FASCIA on the same slot, then SILT again: the slot's lines
    # were cleared since power-on, so the walk's reset keeps them and the second note sounds in its own block
    # (16 ms late before); the case above is the control (a power-on slot still clears)
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.silt import live as SLV            # noqa: PLC0415
    n_ag, b_f, b_s = 52, 32, 38

    def again(b):
        if b < b_f:
            return sl_frame(sound, machines, {0: (fl, 50.0, 127)}, trig=(0,) if b == 1 else ())
        if b < b_s:
            return sl_frame(sound, machines, {}, trig=(0,) if b == b_f else (), fascias={0: (fpanel, 60, 1.0)})
        return sl_frame(sound, machines, {0: (fl, 50.0, 127)}, trig=(0,) if b == b_s else ())
    rr = run_blocks(init, again, n_ag)
    clean = [0] * 16
    seen = list(SB.knobs_seen(SB.knobs_words(fl)))
    v1 = SLV.SlotVoice(0, clean=clean)
    want = {b: np.asarray(v1.dsp_block(seen, b == 1, FB.note_seen(50.0), 127, False), np.float32) for b in range(b_f)}
    v2 = SLV.SlotVoice(0, clean=clean, prev=v1)
    want.update({b: np.asarray(v2.dsp_block(seen, b == b_s, FB.note_seen(50.0), 127, False), np.float32)
                 for b in range(b_s, n_ag)})
    if not SLM.SILT_V1:                          # SILT 2: a slot come back to begins anew, its lines cleared at the note
        two = sl_live(lambda b: fl, {1: 50.0}, b_f, 0), sl_live(lambda b: fl, {0: 50.0}, n_ag - b_s, 0)
        want, clean = {**dict(enumerate(two[0])), **{b_s + b: x for b, x in enumerate(two[1])}}, [1] * 16
    got = fsc_bits(rr, 0)
    ex = fsc_exact(rr)
    exact_ag = len(got) == n_ag and all(got[b] is not None and np.array_equal(np.array(got[b], np.uint32),
                                                                              want[b].view(np.uint32)) for b in want)
    at_once = bool(len(got) == n_ag and got[b_s] is not None and np.any(np.array(got[b_s], np.uint32) & 0x7FFFFFFF))
    if not SLM.SILT_V1:                          # (a bow's first sound is a block in; a strike's is in its own: test_silt2_model)
        at_once = any(got[b] is not None and np.any(np.array(got[b], np.uint32) & 0x7FFFFFFF) for b in range(b_s, b_s + 9))     # (its lines clear first, 4.7 ms at most)
    ok_ag = bool(rr["ok"] and ex[1:] == (0, 0) and exact_ag and at_once and clean[0] == 1)
    res["SILT -> FASCIA -> SILT on one slot"] = {"ok": ok_ag, "model_mismatch": ex[1:], "silt_exact": exact_ag,
                                                  "sounds_in_its_block": at_once}
    if not ok_ag:
        bad.append("again")
    print(f"    silt SILT -> FASCIA -> SILT: {'ok' if ok_ag else 'FAIL'} (exact {exact_ag}, at once {at_once})", flush=True)
    checks = {
        "the init sound (the lines' clear, the bow, the note-off, the release): bit-exact to the model and live":
            res["the init sound: clear, bow, note-off"]["ok"],
        "the comparison tells live with PRESS one step off apart (negative control)":
            res["negative control: PRESS + 1 in live only"]["ok"],
        "FIBER MASS DEEP with knobs moving and a retrigger: bit-exact": res["FIBER MASS DEEP, knobs moving, a retrigger"]["ok"],
        "SKIN beside SILT's grains: both bit-exact": res["SKIN beside SILT's grains (SKIN)"]["ok"]
            and res["SKIN beside SILT's grains (SILT)"]["ok"],
        "a track switched from FASCIA to SILT: its lines clear, then bit-exact": ok_sw,
        "SILT, FASCIA, SILT again on one slot: its lines kept, the note in its own block, bit-exact (S-B1)": ok_ag,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"cases": res, "failing": bad}}



def lg_frame(sound, machines, ligs: dict, trig=(), offs=(), fascias=None) -> bytes:
    """a frame: LIGS = {t: (knobs, note, vel)} on LIGATURE, FASCIAS = {t: (panel, note, vel)} on FASCIA;
    TRIG the tracks triggered (mask 34), OFFS the tracks whose note-off (mask 36) is in this frame"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.ligature import bench as LB        # noqa: PLC0415
    from dnfw.organ import live as OL            # noqa: PLC0415
    t0 = LGP.TYPE if 0 in ligs else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, (kn, note, vel) in ligs.items():
        f.header(FR.MACHINE, t, LGP.TYPE)
        for w, ride in zip(LB.knobs_words(kn), OL.RIDES):
            f.param(t, FSM.SLOTS[ride][1], w)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, (int(vel) & 0xFF) << 8)
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in offs:
        f.trigger(t, masks=(36,))
    return f.to_bytes()


def lg_live(knobs_of, notes: dict, blocks: int, slot: int, offs=(), vel: int = 127, skew=0, table=None):
    """live.SlotVoice for SLOT: KNOBS_OF(b), NOTES = {block: note}, OFFS the note-off blocks. SKEW (the
    negative control) moves knob 8 (block 1's setting A) by that much in live only"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.ligature import bench as LB, live as LGV   # noqa: PLC0415
    v = LGV.SlotVoice(slot)
    v.table = None if table is None else list(table)       # v0.12: the WIRE area's words
    out = []
    for b in range(blocks):
        seen = list(LB.knobs_seen(LB.knobs_words(knobs_of(b))))
        seen[8] = min(127, seen[8] + skew)
        out.append(np.asarray(v.dsp_block(seen, b in notes, FB.note_seen(notes.get(b, 60.0)), vel, b in offs),
                              np.float32))
    return out


def step_ligature(init, sound, machines) -> dict:
    """RIFT: LIGATURE's assembled code against live.SlotVoice, bit for bit, in FASCIA's walk: INIT (the
    note, the note-off, the rest); every patch with its settings moving; TOMSKIN on track 0 beside
    BENJOLIN on track 1; a track switched from FASCIA to LIGATURE (the walk's reset); and a negative
    control (live with block 1's setting A one step off must be told apart)."""
    import numpy as np                           # noqa: PLC0415
    from dnfw.ligature import bench as LB, live as LGV   # noqa: PLC0415
    res, bad = {}, []

    def judge(name, rr, want, t=0, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 0.001 or not need_sound))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    ligature {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
        return lb
    n = 30
    init_kn = LB.panel_knobs(PATCH="INIT")
    rr = run_blocks(init, lambda b: lg_frame(sound, machines, {0: (init_kn, 55.0, 110)},
                                             trig=(0,) if b == 1 else (), offs=(0,) if b == 12 else ()), n)
    judge("INIT: note, note-off, release", rr, lg_live(lambda b: init_kn, {1: 55.0}, n, 0, offs=(12,), vel=110))
    lb_neg = fsc_vs_live(rr, 0, lg_live(lambda b: init_kn, {1: 55.0}, n, 0, offs=(12,), vel=110, skew=1))[0]
    res["negative control: 1A + 1 in live only"] = {"ok": lb_neg > 0, "live_blocks_differing": lb_neg}
    print(f"    ligature negative control: {'ok' if lb_neg > 0 else 'FAIL'} ({lb_neg} blocks told apart)", flush=True)
    every = True
    for pk in range(LGV.NP):
        base = LB.panel_knobs(PATCH=pk)

        def kn(b, base=base):
            x = list(base)
            for j in range(8, 32):
                x[j] = (base[j] + b * (j + 3)) % 128
            return x
        m = 14
        rr = run_blocks(init, lambda b, kn=kn, pk=pk: lg_frame(sound, machines, {0: (kn(b), 40.0 + pk, 100)},
                                                              trig=(0,) if b in (1, 9) else ()), m)
        judge(f"{LGV.PATCHES[pk][0]}, settings moving", rr, lg_live(kn, {1: 40.0 + pk, 9: 40.0 + pk}, m, 0, vel=100))
        every = every and res[f"{LGV.PATCHES[pk][0]}, settings moving"]["ok"]
    tom = LB.panel_knobs(PATCH="TOMSKIN")
    ben = LB.panel_knobs(PATCH="BENJOLN")
    rr = run_blocks(init, lambda b: lg_frame(sound, machines, {0: (tom, 45.0, 100), 1: (ben, 57.0, 100)},
                                             trig=(0, 1) if b == 1 else ()), 16)
    judge("TOMSKIN beside BENJOLIN (TOMSKIN)", rr, lg_live(lambda b: tom, {1: 45.0}, 16, 0, vel=100))
    judge("TOMSKIN beside BENJOLIN (BENJOLIN)", rr, lg_live(lambda b: ben, {1: 57.0}, 16, 1, vel=100), t=1)
    fpanel = fsc_audition()["01_tubular_bell"][0]
    dr = LB.panel_knobs(PATCH="DRONE")
    n_sw = 24

    def sw(b):
        if b < 5:
            return lg_frame(sound, machines, {}, trig=(0,) if b == 1 else (), fascias={0: (fpanel, 60, 1.0)})
        return lg_frame(sound, machines, {0: (dr, 50.0, 127)}, trig=(0,) if b == 6 else ())
    rr = run_blocks(init, sw, n_sw)
    want = lg_live(lambda b: dr, {1: 50.0}, n_sw - 5, 0)
    got = fsc_bits(rr, 0)
    ex = fsc_exact(rr)
    exact = len(got) == n_sw and all(got[b] is not None and np.array_equal(np.array(got[b], np.uint32),
                                                                             want[b - 5].view(np.uint32))
                                     for b in range(5, n_sw))
    ok_sw = bool(rr["ok"] and ex[1:] == (0, 0) and exact and np.max(np.abs(want[-1])) > 0.0005)
    res["FASCIA -> LIGATURE on one track"] = {"ok": ok_sw, "model_mismatch": ex[1:], "lig_exact": exact}
    if not ok_sw:
        bad.append("switch")
    print(f"    ligature FASCIA -> LIGATURE: {'ok' if ok_sw else 'FAIL'}", flush=True)
    # RIFT v0.12: the wirings you make, in the pool's WIRE area (as the ColdFire's link puts them):
    # the seeded table plays each factory patch exactly as without one; wirings made at random, and
    # garbage words under the magic, bit-exact to live reading the same table; no fault
    import random                                # noqa: PLC0415
    from dnfw.sampler import machines as SMw     # noqa: PLC0415
    wire = dsp.SMP_POOL_DDR + SMw.WIRE_AREA

    def with_table(tb):
        def poke(r, tb=tb):
            for k_, w_ in enumerate(tb):
                m2.poke(r.state, wire + 4 * k_, int(w_) & 0xFFFFFFFF)
        return {dsp.PERC_SW: poke}
    seedt = LGV.seed_table()
    wired_ok = True
    for pk in (0, 5, 12):
        base = LB.panel_knobs(PATCH=pk)
        rr = run_blocks(init, lambda b, base=base, pk=pk: lg_frame(sound, machines, {0: (base, 44.0 + pk, 100)},
                                                                   trig=(0,) if b == 1 else ()), 10,
                        extra_hooks=with_table(seedt))
        nm = f"seeded table: {LGV.PATCHES[pk][0]} as the factory patch"
        judge(nm, rr, lg_live(lambda b, base=base: base, {1: 44.0 + pk}, 10, 0, vel=100))
        wired_ok = wired_ok and res[nm]["ok"]
    rnd = random.Random(12)
    made = list(seedt)
    for k_ in range(LGV.WSLOTS):
        rows = []
        nb_ = rnd.randrange(1, LGV.NB + 1)
        for _i in range(nb_):
            rows.append((rnd.choice(LGV.TYPES), rnd.randrange(LGV.NSRC), rnd.randrange(-100, 101),
                         rnd.randrange(LGV.NSRC), rnd.randrange(-100, 101), rnd.randrange(128), rnd.randrange(128)))
        made[LGV.WHDR + LGV.WWORDS * k_: LGV.WHDR + LGV.WWORDS * (k_ + 1)] = LGV.encode(rows, rnd.randrange(1, nb_ + 1),
                                                                                     rnd.randrange(1 << LGV.NB))
    garb = [LGV.WMAGIC, LGV.WVERSION] + [rnd.getrandbits(32) for _ in range(LGV.WTABLE_WORDS - 2)]
    for nm, tb, slot_k in (("wirings made at random (slot 37)", made, 37), ("wirings made at random (slot 100)", made, 100),
                           ("garbage under the magic (slot 9)", garb, 9)):
        kn_ = [slot_k] + LB.panel_knobs()[1:]
        rr = run_blocks(init, lambda b, kn_=kn_: lg_frame(sound, machines, {0: (kn_, 52.0, 120)},
                                                          trig=(0,) if b == 1 else ()), 12, extra_hooks=with_table(tb))
        judge(nm, rr, lg_live(lambda b, kn_=kn_: kn_, {1: 52.0}, 12, 0, vel=120, table=tb), need_sound=False)
        wired_ok = wired_ok and res[nm]["ok"]
    checks = {
        "v0.12: the WIRE table read as live reads it (the seeded table, wirings made, garbage): bit-exact":
            wired_ok,
        "INIT (the note, the note-off, the release): bit-exact to the model and live":
            res["INIT: note, note-off, release"]["ok"],
        "the comparison tells live with 1A one step off apart (negative control)":
            res["negative control: 1A + 1 in live only"]["ok"],
        "every patch, its settings moving, a retrigger: bit-exact": every,
        "TOMSKIN beside BENJOLIN: both bit-exact": res["TOMSKIN beside BENJOLIN (TOMSKIN)"]["ok"]
            and res["TOMSKIN beside BENJOLIN (BENJOLIN)"]["ok"],
        "a track switched from FASCIA to LIGATURE: a fresh voice, then bit-exact": ok_sw,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"cases": res, "failing": bad}}


def step_cntoff(init, sound, machines) -> dict:
    """2026-12-22 (the owner: CONTACT out; contact.machines.ON_DSP False): step_ligoff's, for a project saved with CONTACT
    tracks (type 27: SRC IN with noise on the input, and SRC T3, the FASCIA track beside them)"""
    from dnfw.contact import bench as CB, machines as CM   # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    if CM.ON_DSP:
        print("    cntoff: CONTACT is in the build (ON_DSP): nothing to check", flush=True)
        return {"ok": True, "checks": {"CONTACT in the build: not asked": True}}
    pad = fsc_audition()["03_vibraphone"][0]
    kin, ktr = CB.panel_knobs(SRC=CB.src_knob(0), GAIN=127, LEV=127), CB.panel_knobs(SRC=CB.src_knob(5), GAIN=127, LEV=127)
    noise = [int(x) for x in np.random.default_rng(27).uniform(-0.8, 0.8, 64).astype(np.float32).view(np.uint32)]

    def poke(r):
        for i, w in enumerate(noise):
            m2.poke(r.state, SM.IN_BUF + 4 * i, w)

    def fr(b, on=True):
        trig = ([0, 1] if on and b in (1, 9, 20) else []) + ([2] if b in (2, 22) else [])
        return cn_frame(sound, machines, {0: kin, 1: ktr} if on else {}, trig=trig, fascias={2: (pad, 55.0, 0.9)})
    rr = run_blocks(init, lambda b: fr(b), 40, extra_hooks={dsp.PERC_SW: poke})
    r0 = run_blocks(init, lambda b: fr(b, on=False), 40, extra_hooks={dsp.PERC_SW: poke})
    return _off_checks("cntoff", CM.TYPE, rr, r0)


def _off_checks(name: str, ty: int, rr, r0) -> dict:
    """step_ligoff's and step_cntoff's verdict: RR with two type-TY tracks (0 and 1, their engine out of the build) beside a
    FASCIA track (2), R0 the FASCIA track alone"""
    import math
    checks = {"every block returns (both runs)": bool(rr["ok"] and r0["ok"])}
    if rr["ok"]:
        peak21 = max((abs(x) for blk in rr["buffers"] for t in (0, 1) for x in blk[t]), default=0.0)
        fin = all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        # (the harness still models the track as its engine; the DSP rightly renders it nothing: the FASCIA track's own)
        f2 = [blk[2] for blk in rr.get("fsc", []) if 2 in blk]
        ex = (len(f2), sum(v["out_mismatches"] for v in f2), sum(v["state_mismatches"] for v in f2))
        heard = max((abs(x) for blk in rr["buffers"] for x in blk[2]), default=0.0)
        same = r0["ok"] and [blk[2] for blk in rr["buffer_bits"]] == [blk[2] for blk in r0["buffer_bits"]]
        checks[f"the type-{ty} tracks silent (peak 0)"] = peak21 == 0.0
        checks["every track buffer finite"] = fin
        checks[f"the FASCIA track equals its model on every block ({ex[0]} voice-blocks)"] = ex[0] > 0 and ex[1:] == (0, 0)
        checks["the FASCIA track heard"] = heard > 1e-3
        checks["the FASCIA track alone: the same output, bit for bit"] = bool(same)
        lk = struct.unpack_from("<I", dsp.lookup16(), 4 * (1 + ty))[0]   # (the auditor's F102) the engine the type reads
        print(f"    {name}: type-{ty} peak {peak21:.3g}, FASCIA peak {heard:.3g}, model {ex}, same alone {same}, engine slot {lk}", flush=True)
        checks[f"type {ty} reads the silent engine slot, not FM Tone's engine (the auditor's F102)"] = lk == dsp.SMP_ENGINE_SLOT
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks}


def step_ligoff(init, sound, machines) -> dict:
    """2026-12-20 (the owner: LIGATURE cut for its room, ligature.machines.ON_DSP False): a project saved with LIGATURE
    tracks (type 21, its knobs, notes struck and released) beside a FASCIA track. Asked: every block returns; the type-21
    tracks' buffers stay silent and finite (no garbage, no old voice); the FASCIA track equals its model on every block
    and is heard; the same FASCIA track alone gives the same output, bit for bit (the type-21 tracks change nothing)"""
    from dnfw.ligature import bench as LB, machines as LM   # noqa: PLC0415
    if LM.ON_DSP:
        print("    ligoff: LIGATURE is in the build (ON_DSP): nothing to check", flush=True)
        return {"ok": True, "checks": {"LIGATURE in the build: not asked": True}}
    pads = fsc_audition()
    pad = pads["03_vibraphone"][0]
    lk = LB.panel_knobs()
    nb = 40

    def fr(b, ligs=True):
        trig = ([0, 1] if ligs and b in (1, 9, 20) else []) + ([2] if b in (2, 22) else [])
        offs = [0, 1] if ligs and b in (6, 30) else []
        return lg_frame(sound, machines, {0: (lk, 48.0, 110), 1: (lk, 60.0, 90)} if ligs else {},
                        trig=trig, offs=offs, fascias={2: (pad, 55.0, 0.9)})
    rr = run_blocks(init, lambda b: fr(b), nb)
    r0 = run_blocks(init, lambda b: fr(b, ligs=False), nb)
    return _off_checks("ligoff", LM.TYPE, rr, r0)

def step_lstress(init, sound, machines) -> dict:
    """RIFT: sixteen LIGATURE voices under the guard, as sstress (the clock made to move, K = 2): a new
    note on the next track every block on a heavy patch that speaks at once (SYNC LD: seven blocks, a
    low-pass its cutoff moved by an envelope, so retuned every fourth sample). Every block must end, our voices done by 0.8
    of the frame, voices left out (and counted) when time is short, the newest note heard in most
    blocks, every buffer finite."""
    from dnfw.perc import guard as G
    from dnfw.ligature import bench as LB        # noqa: PLC0415
    K, P = 2, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    kn = LB.panel_knobs(PATCH="SYNC LD")
    b_now = {"b": 0}

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        base = (b_now["b"] + 1) * P
        m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})
    tracks = {t: (kn, 40 + (t * 5) % 24, 120) for t in range(16)}
    nb = 40

    def fb(b):
        b_now["b"] = b
        return lg_frame(sound, machines, tracks, trig=(b % 16,) if b >= 2 else ())
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    st = rr.get("state")
    skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
    end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
    mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
    rr.pop("state", None)
    heard = tot = 0
    for b in range(4, nb - 1):
        t = b % 16
        tot += 1
        blks = [rr["fsc"][x] if x < len(rr["fsc"]) else {} for x in (b, b + 1)]
        if any(t in blk and V.peak(blk[t]["out"]) > 1e-4 for blk in blks):
            heard += 1
    fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
    out = {"ok": rr["ok"], "skips": skips, "our_end_over_P": round(((end - mark0) & 0xFFFFFFFF) / P, 3)
           if end is not None else None, "newest_heard": heard / max(tot, 1), "finite": fin,
           "instructions_per_block": rr.get("instructions", 0) // nb}
    print(f"    lstress: {out}", flush=True)
    checks = {
        "every block returns": out["ok"],
        "our voices done by 0.8 of the frame (the guard's limit holds)":
            out["our_end_over_P"] is not None and out["our_end_over_P"] <= 0.8,
        "with time short, voices are left out and counted": bool(out["skips"]),
        "the newest note heard in most blocks (newest first)": out["newest_heard"] >= 0.8,
        "every buffer finite": out["finite"],
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}

def ct_frame(sound, machines, ctr: dict, trig=(), fascias=None, offs=()) -> bytes:
    """a frame: CTR = {t: (knobs, note)} on CONTOUR, FASCIAS = {t: (panel, note, vel)} on FASCIA; TRIG the
    tracks triggered (mask 34)"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.contour import bench as CB         # noqa: PLC0415
    t0 = CTP.TYPE if 0 in ctr else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, (kn, note) in ctr.items():
        f.header(FR.MACHINE, t, CTP.TYPE)
        for w, c_ in zip(CB.knobs_words(kn), CB.DM.CONTROLS):
            f.param(t, CB.DM.SLOTS[c_][1], w)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, 127 << 8)
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in offs:                                # RIFT v0.41: the note-off (mask 36)
        f.trigger(t, masks=(36,))
    return f.to_bytes()


def ct_live(knobs_of, notes: dict, blocks: int, skew=0):
    """live.Voice: KNOBS_OF(b), NOTES = {block: note}. SKEW (the negative control) moves SIZX in live only"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.contour import bench as CB, live as CTV   # noqa: PLC0415
    v = CTV.Voice()
    out, note = [], 60.0
    for b in range(blocks):
        seen = list(CB.knobs_seen(CB.knobs_words(knobs_of(b))))
        seen[2] = min(127, seen[2] + skew)               # SIZX
        if b in notes:
            note = notes[b]
        out.append(np.asarray(v.block(CB.live_knobs(seen), FB.note_seen(note), b in notes), np.float32))
    return out


def sp_frame(sound, machines, spl: dict, trig=(), fascias=None, offs=()) -> bytes:
    """RIFT v0.25: a frame: SPL = {t: (knobs, note)} on SPALL, FASCIAS = {t: (panel, note, vel)} on FASCIA"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.spall import bench as SB           # noqa: PLC0415
    t0 = SPLP.TYPE if 0 in spl else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, (kn, note) in spl.items():
        f.header(FR.MACHINE, t, SPLP.TYPE)
        for w, c_ in zip(SB.knobs_words(kn), SB.DM.CONTROLS):
            f.param(t, SB.DM.SLOTS[c_][1], w)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, 127 << 8)
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in offs:                                # RIFT v0.41: the note-off (mask 36)
        f.trigger(t, masks=(36,))
    return f.to_bytes()


def sp_live(knobs_of, notes: dict, blocks: int, skew=0, slot=0):
    """live.Voice(slot): KNOBS_OF(b), NOTES = {block: note}. SKEW (the negative control) moves TUNE in live only"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.spall import bench as SB, live as SPV   # noqa: PLC0415
    v = SPV.Voice(slot)
    out, note = [], 60.0
    for b in range(blocks):
        seen = list(SB.knobs_seen(SB.knobs_words(knobs_of(b))))
        seen[8] = seen[8] + 96 * skew if SB.DM.STOCK_TUNE else min(127, seen[8] + skew)   # TUNE (2026-12-21: stock's word, the old knob step)
        if b in notes:
            note = notes[b]
        out.append(np.asarray(v.block(SB.live_knobs(seen), FB.note_seen(note), b in notes), np.float32))
    return out


def step_spall(init, sound, machines) -> dict:
    """RIFT v0.25: SPALL's assembled code against live.Voice, bit for bit, in FASCIA's walk: the defaults (a note,
    a retrigger); every particle type with every oscillator algorithm, clumps on; every knob moving; extreme
    panels; two voices at once; a track switched from FASCIA to SPALL; a negative control (TUNE one step off in
    live must be told apart)."""
    import random                                # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    from dnfw.spall import bench as SB           # noqa: PLC0415
    res, bad = {}, []

    def judge(name, rr, want, t=0, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 0.001 or not need_sound))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    spall {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
        return lb
    n = 16
    dk = SB.panel_knobs(TYPE=70, DENS=100)
    rr = run_blocks(init, lambda b: sp_frame(sound, machines, {0: (dk, 55.0)}, trig=(0,) if b in (1, 10) else ()), n)
    judge("defaults (TONE): a note, a retrigger", rr, sp_live(lambda b: dk, {1: 55.0, 10: 55.0}, n))
    lb_neg = fsc_vs_live(rr, 0, sp_live(lambda b: dk, {1: 55.0, 10: 55.0}, n, skew=1))[0]
    res["negative control: TUNE + 1 in live only"] = {"ok": lb_neg > 0, "live_blocks_differing": lb_neg}
    print(f"    spall negative control: {'ok' if lb_neg > 0 else 'FAIL'} ({lb_neg} blocks told apart)", flush=True)
    for ty in range(4):
        for alg in range(3):
            ks = SB.panel_knobs(TYPE=32 * ty + 5, ALG=43 * alg + 5, DENS=110, SIZE=70, CLMP=60, GAP=30, MEM=20)
            rr = run_blocks(init, lambda b, ks=ks: sp_frame(sound, machines, {0: (ks, 50.0)}, trig=(0,) if b == 1 else ()), 8)
            judge(f"type {ty}, algorithm {alg}", rr, sp_live(lambda b, ks=ks: ks, {1: 50.0}, 8))

    def moving(b):
        return [(dk[j] + 7 * b * (j + 1)) % 128 for j in range(16)]
    m = 14
    rr = run_blocks(init, lambda b: sp_frame(sound, machines, {0: (moving(b), 48.0)}, trig=(0,) if b in (1, 8) else ()), m)
    judge("every knob moving", rr, sp_live(moving, {1: 48.0, 8: 48.0}, m), need_sound=False)
    # 0.62-t23 (live.FINE): both filters, RING and the rest under an LFO, with fractions
    if SB.LV.FINE:
        def lfo(b):
            w = math.sin(2 * math.pi * min(b, 12) / 45)
            return SB.panel_knobs(FRQA=60 + 30 * w, FRQB=96 - 20 * w, RING=60 + 20 * w, COUP=20 + 15 * w, MIX=80 + 20 * w, SIZE=70 + 9 * w, GAP=40 + 30 * w,
                                  EDGE=90 - 30 * w, SPRD=30 + 9 * w, LEV=100 - 20 * w)
        rr = run_blocks(init, lambda b: sp_frame(sound, machines, {0: (lfo(b), 48.0)}, trig=(0,) if b == 1 else ()), 15)
        judge("under an LFO, fractions and all", rr, sp_live(lfo, {1: 48.0}, 15))
        fine_, SB.LV.FINE = SB.LV.FINE, ()
        try:
            steps_ = sp_live(lfo, {1: 48.0}, 15)
        finally:
            SB.LV.FINE = fine_
        told = fsc_vs_live(rr, 0, steps_)[0]
        res["control: whole knobs only is another model"] = {"ok": told > 5, "blocks": told}
        if not told > 5:
            bad.append("the fractions' control")
    for seed in range(3):
        r0 = random.Random(seed)
        kx = [r0.choice([0, 127, r0.randrange(128)]) for _ in range(16)]
        note = (24.0, 72.0, 120.0)[seed]
        rr = run_blocks(init, lambda b, kx=kx, note=note: sp_frame(sound, machines, {0: (kx, note)}, trig=(0,) if b == 1 else ()), 8)
        judge(f"extreme panel {seed}", rr, sp_live(lambda b, kx=kx: kx, {1: note}, 8), need_sound=False)
    for fb_, co_ in ((60, 20), (60, 127), (63, 127), (0, 127), (127, 64)):       # 0.62: ring B on ring A's frequency, or near it (COUP_HOLD)
        kt = SB.panel_knobs(FRQA=fb_ if fb_ in (0, 127) else 60, FRQB=fb_, COUP=co_, RING=100, DENS=110)
        rr = run_blocks(init, lambda b, kt=kt: sp_frame(sound, machines, {0: (kt, 50.0)}, trig=(0,) if b == 1 else ()), 12)
        judge(f"ring B at {fb_} by A, COUP {co_}", rr, sp_live(lambda b, kt=kt: kt, {1: 50.0}, 12), need_sound=False)
    k2 = SB.panel_knobs(TYPE=40, DENS=120, RING=100, MIX=120)
    rr = run_blocks(init, lambda b: sp_frame(sound, machines, {0: (dk, 45.0), 1: (k2, 64.0)},
                                             trig=(0, 1) if b == 1 else ()), 10)
    judge("two at once (track 1)", rr, sp_live(lambda b: dk, {1: 45.0}, 10))
    judge("two at once (track 2)", rr, sp_live(lambda b: k2, {1: 64.0}, 10, slot=1), t=1)
    fpanel = fsc_audition()["01_tubular_bell"][0]
    n_sw = 16

    def sw(b):
        if b < 5:
            return sp_frame(sound, machines, {}, trig=(0,) if b == 1 else (), fascias={0: (fpanel, 60, 1.0)})
        return sp_frame(sound, machines, {0: (dk, 50.0)}, trig=(0,) if b == 6 else ())
    rr = run_blocks(init, sw, n_sw)
    want = sp_live(lambda b: dk, {1: 50.0}, n_sw - 5)
    got = fsc_bits(rr, 0)
    ex = fsc_exact(rr)
    exact = len(got) == n_sw and all(got[b] is not None and np.array_equal(np.array(got[b], np.uint32),
                                                                             want[b - 5].view(np.uint32))
                                     for b in range(5, n_sw))
    ok_sw = bool(rr["ok"] and ex[1:] == (0, 0) and exact)
    res["FASCIA -> SPALL on one track"] = {"ok": ok_sw, "model_mismatch": ex[1:], "spl_exact": exact}
    if not ok_sw:
        bad.append("switch")
    print(f"    spall FASCIA -> SPALL: {'ok' if ok_sw else 'FAIL'}", flush=True)
    ok_q, res["v0.41 quiet rest"] = quiet_rest_case(
        init, lambda b, trig, offs: sp_frame(sound, machines, {0: (SB.panel_knobs(), 55.0)}, trig=trig, offs=offs), "spall")
    # RIFT v0.41 (the release review's Q-B1): the init patch held 360 blocks, no note-off: its events go on past
    # the first silence (0.22 s, block 323 in the model) and the DSP plays them: equal to live on every block
    # (RIFT v0.41, the step run: the runner itself stops near block 360 -- a stock-only control, no machine of ours,
    # halts at block 362 on a return check in stock's code -- so the case runs 356 blocks. The init patch at note 55
    # falls under the quiet level (MNM_QUIET_LEVEL) by about block 280 and stays there past block 344, so a released
    # voice would have rested by then (MNM_QUIET_BLOCKS); held, it must play on, equal to the model on every block.
    # Its next events come at about blocks 400 and 625 in the model, past what the runner can reach)
    n_h = 356
    kh = SB.panel_knobs()
    rr = _slim(run_blocks(init, lambda b: sp_frame(sound, machines, {0: (kh, 55.0)}, trig=(0,) if b == 1 else ()), n_h))
    want_h = sp_live(lambda b: kh, {1: 55.0}, n_h)
    lb_h, dmax_h = fsc_vs_live(rr, 0, want_h)
    quiet_run = 0
    for w_ in reversed(want_h):
        if float(np.max(np.abs(w_))) >= PP.MNM_QUIET_LEVEL:
            break
        quiet_run += 1
    ok_h = bool(rr["ok"] and fsc_exact(rr)[1:] == (0, 0) and lb_h == 0 and quiet_run >= PP.MNM_QUIET_BLOCKS + 4)
    res["v0.41 held through its silences"] = {"ok": ok_h, "live_blocks_differing": lb_h, "quiet_blocks_at_end": quiet_run,
                                              "halt": rr.get("halt")}
    print(f"    spall held {n_h} blocks: {'ok' if ok_h else 'FAIL'} ({lb_h} blocks differ; the model under the quiet level "
          f"for its last {quiet_run} blocks; halt {rr.get('halt')})", flush=True)
    checks = {
        "v0.41: released and silent after the AMP for MNM_QUIET_BLOCKS blocks, the voice rests; held, it does not; its next note wakes it": ok_q,
        "v0.41: held, the init patch plays on through its own silence (356 blocks, quiet long enough that a released voice would have rested; equal to live)": ok_h,
        "every case bit-exact to the model and live": not [b_ for b_ in bad if b_ != "switch"],
        "the comparison tells live with TUNE one step off apart (negative control)":
            res["negative control: TUNE + 1 in live only"]["ok"],
        "a track switched from FASCIA to SPALL: a fresh voice, bit-exact": ok_sw,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": res}


def st_frame(sound, machines, spl: dict, trig=(), fascias=None, offs=(), silts=None, field=(), field_word=None) -> bytes:
    """RIFT v0.41: a frame: SPL = {t: (knobs, note)} on STRATA, FASCIAS = {t: (panel, note, vel)} on FASCIA;
    RIFT v0.52: SILTS = {t: (knobs, note)} on SILT; FIELD: the STRATA tracks with STRATA FIELD's mark (2026-12-30)"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.strata import bench as SB           # noqa: PLC0415
    from dnfw.strata import machines as STM       # noqa: PLC0415
    t0 = STRP.TYPE if 0 in spl else SLP.TYPE if silts and 0 in silts else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, (kn, note) in spl.items():
        f.header(FR.MACHINE, t, STRP.TYPE)
        for w, c_ in zip(SB.knobs_words(kn), SB.DM.CONTROLS):
            f.param(t, SB.DM.SLOTS[c_][1], w)
        if t in field:
            f.param(t, STM.FIELD_SLOT, STM.FIELD_MARK if field_word is None else field_word)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, 127 << 8)
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    if silts:                                     # (v0.52: this block had landed in ct_frame, where CONTOUR's step met it)
        from dnfw.silt import bench as SIB       # noqa: PLC0415
        from dnfw.organ import live as OL        # noqa: PLC0415
        for t, (kn, note) in silts.items():
            f.header(FR.MACHINE, t, SLP.TYPE)
            f.param(t, 25, 0x4000)               # 2026-12-19: SILT's TUNE at 0, as a unit's (sl_frame)
            for w, ride in zip(SIB.knobs_words(kn), OL.RIDES):
                f.param(t, FSM.SLOTS[ride][1], w)
            f.header(FR.NOTE, t, FB.note_word(note))
            f.header(FSP.VEL_OFFSET, t, 100 << 8)
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in offs:                                # RIFT v0.41: the note-off (mask 36)
        f.trigger(t, masks=(36,))
    return f.to_bytes()


def st_live(knobs_of, notes: dict, blocks: int, skew=0, slot=0, field=None):
    """live.Voice(slot): KNOBS_OF(b), NOTES = {block: note}. SKEW (the negative control) moves TUNE in live only. FIELD(b): STRATA FIELD in block b"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.strata import bench as SB, live as SPV   # noqa: PLC0415
    v = SPV.Voice(slot)
    if field:
        from dnfw.strata.field import Field      # noqa: PLC0415
        ev = Field()
    out, note = [], 60.0
    for b in range(blocks):
        if field:
            v.field = ev if field(b) else None
        seen = list(SB.knobs_seen(SB.knobs_words(knobs_of(b))))
        seen[10] = seen[10] + 96 * skew if SB.DM.STOCK_TUNE else min(127, seen[10] + skew)   # TUNE (2026-12-21: stock's word, the old knob step)
        if b in notes:
            note = notes[b]
        out.append(np.asarray(v.block(SB.live_knobs(seen), FB.note_seen(note), b in notes, 127), np.float32))
    return out


def step_strata(init, sound, machines) -> dict:
    """RIFT v0.41: STRATA's assembled code against live.Voice, bit for bit, in FASCIA's walk: the defaults (a note,
    a retrigger); each material and each mechanism; every knob moving; extreme panels; two voices at once; a track
    switched from FASCIA to STRATA; the quiet rest; a negative control (TUNE one step off in live must be told
    apart)."""
    import random                                # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    from dnfw.strata import bench as SB           # noqa: PLC0415
    res, bad = {}, []

    def judge(name, rr, want, t=0, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 0.001 or not need_sound))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    strata {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
        return lb
    n = 16
    dk = SB.panel_knobs(COHE=40, DENS=110)
    rr = run_blocks(init, lambda b: st_frame(sound, machines, {0: (dk, 55.0)}, trig=(0,) if b in (1, 10) else ()), n)
    judge("defaults with COHE: a note, a retrigger", rr, st_live(lambda b: dk, {1: 55.0, 10: 55.0}, n))
    lb_neg = fsc_vs_live(rr, 0, st_live(lambda b: dk, {1: 55.0, 10: 55.0}, n, skew=1))[0]
    res["negative control: TUNE + 1 in live only"] = {"ok": lb_neg > 0, "live_blocks_differing": lb_neg}
    print(f"    strata negative control: {'ok' if lb_neg > 0 else 'FAIL'} ({lb_neg} blocks told apart)", flush=True)
    # 2026-12-20 (F96, the owner's "Do the fade"): the retrigger above (block 10, the note ringing) is the faded one; the
    # model with the fade off must be told apart (so the scene runs the fade path), and the DSP's largest step at the
    # retrigger must be under the cut's
    from dnfw.strata import live as _RFL           # noqa: PLC0415
    if _RFL.RETRIG_FADE:
        _RFL.RETRIG_FADE = False
        try:
            cut = st_live(lambda b: dk, {1: 55.0, 10: 55.0}, n)
        finally:
            _RFL.RETRIG_FADE = True
        lb_f = fsc_vs_live(rr, 0, cut)[0]
        seq = np.concatenate([np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, 0)[:n]]).astype(np.float64)
        cseq = np.concatenate(cut).astype(np.float64)
        st_f = float(np.max(np.abs(np.diff(seq[9 * 32:12 * 32]))))
        st_c = float(np.max(np.abs(np.diff(cseq[9 * 32:12 * 32]))))
        ok_f = lb_f > 0 and st_f < st_c
        res["F96: the retrigger fades"] = {"ok": ok_f, "fade_off_blocks_differing": lb_f, "step_dsp": st_f, "step_cut": st_c}
        print(f"    strata F96 retrigger: {'ok' if ok_f else 'FAIL'} (fade off told apart on {lb_f} blocks; largest step "
              f"{st_f:.3g}, cut {st_c:.3g})", flush=True)
        if not ok_f:
            bad.append("F96")
    cases = [("material " + str(sc), dict(SCAN=sc, SIZE=90, DENS=127)) for sc in (0, 40, 80, 127)]
    cases += [(nm, kw) for nm, kw in (("RING", dict(RING=80)), ("BED", dict(BED=100)), ("BLUR", dict(BLUR=110)),
                                       ("DRV", dict(DRV=90)), ("EROD", dict(EROD=100, DENS=127)),
                                       ("MRPH and FLOW", dict(MRPH=60, FLOW=90)), ("WARP pulled", dict(WARP=10)),
                                       ("WARP pushed, SEED 7", dict(WARP=120, SEED=7)), ("SETL settling", dict(SETL=0, TURB=100)),
                                       ("FORM", dict(FORM=110, SHFT=20)), ("BRTH and SPRD", dict(BRTH=60, SPRD=90)))]
    for nm, kw in cases:
        ks = SB.panel_knobs(**kw)
        rr = run_blocks(init, lambda b, ks=ks: st_frame(sound, machines, {0: (ks, 50.0)}, trig=(0,) if b == 1 else ()), 8)
        judge(nm, rr, st_live(lambda b, ks=ks: ks, {1: 50.0}, 8))

    def moving(b):
        return [(dk[j] + 7 * b * (j + 1)) % 128 for j in range(24)]
    m = 14
    rr = run_blocks(init, lambda b: st_frame(sound, machines, {0: (moving(b), 48.0)}, trig=(0,) if b in (1, 8) else ()), m)
    judge("every knob moving", rr, st_live(moving, {1: 48.0, 8: 48.0}, m), need_sound=False)
    # 0.62-t23 (live.FINE; a tester: SCAN steps under a slow LFO): knobs with fractions
    if SB.LV.FINE:
        def lfo(b):
            w = math.sin(2 * math.pi * min(b, 12) / 45)
            return SB.panel_knobs(SCAN=60 + 50 * w, SIZE=64 + 20 * w, SHFT=64 + 9 * w, WARP=64 + 30 * w, MRPH=30 + 20 * w, FORM=64 - 30 * w,
                                  DENS=90 + 30 * w, COHE=20 + 20 * w, TURB=30 + 20 * w, EROD=max(0.0, 30 * w), LEV=100 - 20 * w)
        rr = run_blocks(init, lambda b: st_frame(sound, machines, {0: (lfo(b), 48.0)}, trig=(0,) if b == 1 else ()), 15)
        judge("under an LFO, fractions and all", rr, st_live(lfo, {1: 48.0}, 15))
        SB.LV.FINE = False
        try:
            steps_ = st_live(lfo, {1: 48.0}, 15)
        finally:
            SB.LV.FINE = True
        told = fsc_vs_live(rr, 0, steps_)[0]
        res["control: whole knobs only is another model"] = {"ok": told > 5, "blocks": told}
        if not told > 5:
            bad.append("the fractions' control")
    for seed in range(3):
        r0 = random.Random(seed)
        kx = [r0.choice([0, 127, r0.randrange(128)]) for _ in range(24)]
        note = (24.0, 72.0, 120.0)[seed]
        rr = run_blocks(init, lambda b, kx=kx, note=note: st_frame(sound, machines, {0: (kx, note)}, trig=(0,) if b == 1 else ()), 8)
        judge(f"extreme panel {seed}", rr, st_live(lambda b, kx=kx: kx, {1: note}, 8), need_sound=False)
    k2 = SB.panel_knobs(SCAN=90, DENS=120, RING=100, BLUR=80)
    rr = run_blocks(init, lambda b: st_frame(sound, machines, {0: (dk, 45.0), 1: (k2, 64.0)},
                                             trig=(0, 1) if b == 1 else ()), 10)
    judge("two at once (track 1)", rr, st_live(lambda b: dk, {1: 45.0}, 10))
    judge("two at once (track 2)", rr, st_live(lambda b: k2, {1: 64.0}, 10, slot=1), t=1)
    fpanel = fsc_audition()["01_tubular_bell"][0]
    n_sw = 16

    def sw(b):
        if b < 5:
            return st_frame(sound, machines, {}, trig=(0,) if b == 1 else (), fascias={0: (fpanel, 60, 1.0)})
        return st_frame(sound, machines, {0: (dk, 50.0)}, trig=(0,) if b == 6 else ())
    rr = run_blocks(init, sw, n_sw)
    want = st_live(lambda b: dk, {1: 50.0}, n_sw - 5)
    got = fsc_bits(rr, 0)
    ex = fsc_exact(rr)
    exact = len(got) == n_sw and all(got[b] is not None and np.array_equal(np.array(got[b], np.uint32),
                                                                             want[b - 5].view(np.uint32))
                                     for b in range(5, n_sw))
    ok_sw = bool(rr["ok"] and ex[1:] == (0, 0) and exact)
    res["FASCIA -> STRATA on one track"] = {"ok": ok_sw, "model_mismatch": ex[1:], "spl_exact": exact}
    if not ok_sw:
        bad.append("switch")
    print(f"    strata FASCIA -> STRATA: {'ok' if ok_sw else 'FAIL'}", flush=True)
    ok_q, res["v0.41 quiet rest"] = quiet_rest_case(
        init, lambda b, trig, offs: st_frame(sound, machines, {0: (SB.panel_knobs(DETH=127), 55.0)}, trig=trig, offs=offs), "strata")
    checks = {
        "v0.41: released and silent after the AMP for MNM_QUIET_BLOCKS blocks, the voice rests; held, it does not; its next note wakes it": ok_q,
        "every case bit-exact to the model and live": not [b_ for b_ in bad if b_ != "switch"],
        "the comparison tells live with TUNE one step off apart (negative control)":
            res["negative control: TUNE + 1 in live only"]["ok"],
        "a track switched from FASCIA to STRATA: a fresh voice, bit-exact": ok_sw,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": res}


def step_stfield(init, sound, machines) -> dict:
    """0.62-t21: STRATA FIELD (the mark in slot 64 of a STRATA track) against live.Voice with field.Field, bit for bit, in the walk: its panels, the
    choice turned on and off under a held note, beside a plain STRATA; one bit off the mark is plain STRATA. Controls: the model without FIELD, and
    FIELD's model against an unmarked track, must be told apart."""
    import numpy as np                           # noqa: PLC0415
    from dnfw.strata import bench as SB, machines as STM           # noqa: PLC0415
    res, bad = {}, []

    def judge(name, rr, want, t=0):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and pk > 0.001)
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax, "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    strata field {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
    n = 24
    always = lambda b: True                      # noqa: E731
    apart = 0
    for nm, kw in (("EROD 0", {}), ("EROD 100", dict(EROD=100)), ("EROD 110, COHE 94", dict(EROD=110, FLOW=80, TURB=70, COHE=94)),
                   ("everything up", dict(DENS=127, BLUR=127, DRV=127, EROD=127, FLOW=127, MRPH=40, FORM=100, SETL=20, TURB=127, DETH=127, COHE=127)),
                   ("with BED and RING", dict(EROD=90, BED=60, RING=40, FLOW=100, COHE=80))):
        ks = SB.panel_knobs(**kw)
        rr = run_blocks(init, lambda b, ks=ks: st_frame(sound, machines, {0: (ks, 50.0)}, trig=(0,) if b in (1, 16) else (), field=(0,)), n)
        judge(nm, rr, st_live(lambda b, ks=ks: ks, {1: 50.0, 16: 50.0}, n, field=always))
        if nm == "EROD 110, COHE 94":
            apart = fsc_vs_live(rr, 0, st_live(lambda b, ks=ks: ks, {1: 50.0, 16: 50.0}, n))[0]
    ke = SB.panel_knobs(EROD=100, COHE=60, FLOW=80)
    turns = lambda b: (b // 8) % 2 == 0          # noqa: E731
    rr = run_blocks(init, lambda b: st_frame(sound, machines, {0: (ke, 50.0)}, trig=(0,) if b == 1 else (), field=(0,) if turns(b) else ()), 32)
    judge("on, off, on and off under one note", rr, st_live(lambda b: ke, {1: 50.0}, 32, field=turns))
    # (REVIEW-v0.62-t21 B5: the panels above end before the first event: FLOW 127's comes at block 60. Here events, answers, waits and kicks run)
    from dnfw.strata import field as FDl         # noqa: PLC0415
    kv, events, hit0 = SB.panel_knobs(EROD=127, FLOW=127, COHE=127, TURB=90), [], FDl.Field.hit

    def hit(self, j, st, q, cpl, answer):
        events.append(bool(answer))
        return hit0(self, j, st, q, cpl, answer)
    rr = run_blocks(init, lambda b: st_frame(sound, machines, {0: (kv, 50.0)}, trig=(0,) if b == 1 else (), field=(0,)), 160)
    FDl.Field.hit = hit
    try:
        want = st_live(lambda b: kv, {1: 50.0}, 160, field=always)
    finally:
        FDl.Field.hit = hit0
    judge("160 blocks with events", rr, want)
    res["events"] = {"all": len(events), "answers": sum(events)}
    print(f"    strata field events: {len(events)}, {sum(events)} of them answers", flush=True)
    rr = run_blocks(init, lambda b: st_frame(sound, machines, {0: (ke, 45.0), 1: (ke, 57.0)}, trig=(0, 1) if b == 1 else (), field=(1,)), 16)
    judge("a plain STRATA beside it (track 1)", rr, st_live(lambda b: ke, {1: 45.0}, 16))
    judge("FIELD beside a plain STRATA (track 2)", rr, st_live(lambda b: ke, {1: 57.0}, 16, slot=1, field=always), t=1)
    apart2 = fsc_vs_live(rr, 0, st_live(lambda b: ke, {1: 45.0}, 16, field=always))[0]
    rr = run_blocks(init, lambda b: st_frame(sound, machines, {0: (ke, 50.0)}, trig=(0,) if b == 1 else (), field=(0,), field_word=STM.FIELD_MARK ^ 1), 16)
    judge("one bit off the mark: plain STRATA", rr, st_live(lambda b: ke, {1: 50.0}, 16))
    res["controls"] = {"field_told_from_plain": apart, "plain_told_from_field": apart2}
    print(f"    strata field controls: {apart} and {apart2} blocks told apart", flush=True)
    checks = {"FIELD bit-exact to its model, turned on and off under a note, and beside a plain STRATA; one bit off the mark is STRATA": not bad,
              "the long panel has events and answers": len(events) > sum(events) > 0,
              "the comparison tells FIELD from STRATA both ways (controls)": apart > 0 and apart2 > 0}
    return {"ok": all(checks.values()), "checks": checks, "numbers": res}


def cn_frame(sound, machines, cns: dict, trig=(), fascias=None) -> bytes:
    """RIFT: a frame: CNS = {t: knobs} on CONTACT, FASCIAS = {t: (panel, note, vel)} on FASCIA; every slot
    routed to its own track (0xa5a + 2 t, as PLATEAU's frames)"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.contact import bench as CB         # noqa: PLC0415
    t0 = CNP.TYPE if 0 in cns else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, kn in cns.items():
        f.header(FR.MACHINE, t, CNP.TYPE)
        for w, ride in zip(CB.knobs_words(kn), CB.RIDES):
            f.param(t, FSM.SLOTS[ride][1], w)
        f.header(FR.NOTE, t, FB.note_word(60.0))
        f.header(FSP.VEL_OFFSET, t, 127 << 8)
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in range(16):
        f.put(0xA5A + 2 * t, t)
    return f.to_bytes()


def cn_live(rr, t: int, knobs_of, on_from: int):
    """live.block for slot T from ON_FROM on (silence before), on the sources the DSP read at FASCIA's entry"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.contact import bench as CB, live as CNV   # noqa: PLC0415
    out = []
    for b, blk in enumerate(rr.get("fsc", [])):
        e = blk.get(t, {})
        if b < on_from or "trk" not in e:
            out.append(np.zeros(32, np.float32))
            continue
        k = CB.live_knobs(CB.knobs_seen(CB.knobs_words(knobs_of(b))))
        o = CNV.option(k["SRC"], CNV.NSRC)
        words = e["inb"] if o < 3 else e["trk"][o - 3]
        lr = np.array(words, np.uint32).view(np.float32)
        out.append(np.asarray(CNV.block(k, lr[:32], lr[32:], t), np.float32))
    return out


def step_contact(init, sound, machines) -> dict:
    """RIFT (the FX machine's phase 0, owner 2026-11-27: "prove that an fx machine can even work without
    cluttering the cpu/dsp"): CONTACT's assembled code against its model (every slot, every block) and
    live.block (on the sources the DSP read), bit for bit, in FASCIA's walk: SRC T2 with a FASCIA note on
    track 2, every input source (the input block noise, poked as the converter would fill it) at GAIN off,
    unity and top; its own track (silence); one voice a track (a second note on another slot of the same
    track takes over at once); the input's garbage (NaN, inf, 1e30) leaving no non-finite or runaway sample;
    and beside fifteen FASCIA voices under the guard, the clock made to move, no more voices left out than
    with the sixteenth track a silent FASCIA (the effect is cheap). Its cost a block, measured."""
    import math                                  # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    from dnfw.contact import bench as CB         # noqa: PLC0415
    from dnfw.perc import guard as G             # noqa: PLC0415
    res, bad = {}, []
    rng = np.random.default_rng(27)
    noise = [int(x) for x in rng.uniform(-0.8, 0.8, 64).astype(np.float32).view(np.uint32)]

    def poke_in(words):
        def at(r):
            for i, w in enumerate(words):
                m2.poke(r.state, SM.IN_BUF + 4 * i, w)
        return {dsp.PERC_SW: at}

    def judge(name, rr, want, t=0, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 0.001 if need_sound else pk == 0.0))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    contact {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
    fpanel = fsc_audition()["01_tubular_bell"][0]
    n = 10
    k2 = CB.panel_knobs(SRC=CB.src_knob(3 + 1))
    noise2 = [int(x) for x in rng.uniform(-0.6, 0.6, 64).astype(np.float32).view(np.uint32)]

    def trk2(r):                                 # track 2's block (0x1c244d fills it on the unit, the stock's per-track
        for i, w in enumerate(noise2):           # stream; the runner leaves it as it was: the recorder's parts poke it too)
            m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * 1 + 4 * i, w)
    rr = run_blocks(init, lambda b: cn_frame(sound, machines, {0: k2}, trig=(0,) if b == 1 else (),
                                            fascias={1: (fpanel, 60, 1.0)}), n, extra_hooks={dsp.PERC_SW: trk2})
    judge("SRC T2 (track 2's block, beside a FASCIA note on track 2)", rr, cn_live(rr, 0, lambda b: k2, 1))
    for o in range(3):
        for gain in (0, 96, 127):
            kn = CB.panel_knobs(SRC=CB.src_knob(o), GAIN=gain)
            rr = run_blocks(init, lambda b, kn=kn: cn_frame(sound, machines, {0: kn}, trig=(0,) if b == 1 else ()), 6,
                            extra_hooks=poke_in(noise))
            judge(f"SRC {CB.CM.SOURCES[o]}, GAIN {gain}", rr, cn_live(rr, 0, lambda b, kn=kn: kn, 1), need_sound=gain > 0)
    ko = CB.panel_knobs(SRC=CB.src_knob(3 + 0))
    rr = run_blocks(init, lambda b: cn_frame(sound, machines, {0: ko}, trig=(0,) if b == 1 else ()), 6,
                    extra_hooks=poke_in(noise))
    judge("its own track (T1 on track 1): silence", rr, cn_live(rr, 0, lambda b: ko, 1), need_sound=False)
    # one voice a track: slot 0 struck at block 1, slot 1 (routed to track 0 too) at block 4
    kin = CB.panel_knobs(SRC=CB.src_knob(0))

    from dnfw.fascia import bench as _FB     # noqa: PLC0415

    def one_frame(b):
        f = base_frame(sound, machines, t0=CNP.TYPE, trigger=False)
        for t in (0, 1):
            f.header(FR.MACHINE, t, CNP.TYPE)
            for w, ride in zip(CB.knobs_words(kin), CB.RIDES):
                f.param(t, FSM.SLOTS[ride][1], w)
            f.header(FR.NOTE, t, _FB.note_word(60.0))
            f.header(FSP.VEL_OFFSET, t, 127 << 8)
        for t in range(16):
            f.put(0xA5A + 2 * t, 0 if t < 2 else t)
        for t in ((0,) if b == 1 else (1,) if b == 4 else ()):
            f.trigger(t, masks=(34,))
        return f.to_bytes()
    rr = run_blocks(init, one_frame, 8, extra_hooks=poke_in(noise))
    ex = fsc_exact(rr)
    b0 = [np.array(x or [0] * 32, np.uint32).view(np.float32) for x in fsc_bits(rr, 0)]
    b1 = [np.array(x or [0] * 32, np.uint32).view(np.float32) for x in fsc_bits(rr, 1)]
    one_ok = bool(rr["ok"] and ex[1:] == (0, 0) and all(np.any(b0[b]) for b in (2, 3)) and all(not np.any(b0[b]) for b in range(4, 8))
                  and all(np.any(b1[b]) for b in range(4, 8)))
    res["one voice a track"] = {"ok": one_ok, "model_mismatch": ex[1:]}
    if not one_ok:
        bad.append("one voice a track")
    print(f"    contact one voice a track: {'ok' if one_ok else 'FAIL'}", flush=True)
    # garbage on the input: nothing non-finite or past 64 leaves our code
    junk = [0x7FC00000, 0x7F800000, 0xFF800000, 0x7149F2CA] * 16          # NaN, inf, -inf, 1e30
    kg = CB.panel_knobs(SRC=CB.src_knob(0), GAIN=127, LEV=127)
    rr = run_blocks(init, lambda b: cn_frame(sound, machines, {0: kg}, trig=(0,) if b == 1 else ()), 6,
                    extra_hooks=poke_in(junk))
    fin = rr["ok"] and all(math.isfinite(x) and abs(x) <= 64 for blk in rr["buffers"] for t in range(16) for x in blk[t])
    res["garbage input"] = {"ok": bool(fin), "halt": rr.get("halt")}
    if not fin:
        bad.append("garbage input")
    print(f"    contact garbage input: {'ok' if fin else 'FAIL'}", flush=True)
    # its cost: the walk's instructions a block with one CONTACT voice sounding, against none
    kc = CB.panel_knobs(SRC=CB.src_knob(0))
    r_on = run_blocks(init, lambda b: cn_frame(sound, machines, {0: kc}, trig=(0,) if b == 1 else ()), 6, extra_hooks=poke_in(noise))
    r_off = run_blocks(init, lambda b: cn_frame(sound, machines, {0: kc}, trig=()), 6, extra_hooks=poke_in(noise))
    cost = (r_on.get("instructions", 0) - r_off.get("instructions", 0)) // 4 if r_on["ok"] and r_off["ok"] else None
    res["cost"] = {"instructions_a_block": cost}
    print(f"    contact cost: {cost} instructions a block over an idle slot", flush=True)
    # beside fifteen FASCIA voices under the guard, the clock made to move (fstress's way)
    K, P = 2, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    pats = fsc_audition()
    names = sorted(pats)

    def stress(with_cn):
        b_now = {"b": 0}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            for i, w in enumerate(noise):
                m2.poke(r.state, SM.IN_BUF + 4 * i, w)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})
        fas = {t: (pats[names[t % len(names)]][0], 48 + t, 1.0) for t in range(1, 16)}

        def fb(b):
            b_now["b"] = b
            if with_cn:
                return cn_frame(sound, machines, {0: kc}, trig=tuple(range(16)) if b == 2 else (), fascias=fas)
            return cn_frame(sound, machines, {}, trig=tuple(range(1, 16)) if b == 2 else (),
                            fascias={**fas, 0: (fpanel, 40, 0.0)})
        rr = run_blocks(init, fb, 16, extra_hooks=hooks)
        sk = m2.word(rr["state"].state, G.SKIPS) if rr["ok"] else None
        fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        return rr["ok"], sk, fin
    ok_a, sk_a, fin_a = stress(True)
    ok_b, sk_b, fin_b = stress(False)
    st_ok = bool(ok_a and ok_b and fin_a and fin_b and sk_a is not None and sk_b is not None and sk_a <= sk_b + 1)
    res["beside fifteen FASCIA voices"] = {"ok": st_ok, "skips_with_contact": sk_a, "skips_without": sk_b}
    print(f"    contact beside fifteen FASCIA: {'ok' if st_ok else 'FAIL'} (skips {sk_a} with, {sk_b} without)", flush=True)
    checks = {
        "every case bit-exact to the model and live (sources, gains, its own track)":
            not [b_ for b_ in bad if b_ not in ("one voice a track", "garbage input")],
        "one voice a track: a second note on the track takes over, the first goes silent": one_ok,
        "the input's garbage: nothing non-finite or past 64 leaves our code": bool(fin),
        "beside fifteen FASCIA voices under the guard: no more than one more voice left out than without it": st_ok,
        "its cost measured": cost is not None,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {**res, "failing": bad}}


def ch_frame(sound, machines, chs: dict, trig=(), fascias=None) -> bytes:
    """RIFT v0.33: cn_frame's, CHS = {t: knobs} on CHORUS"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.chorus import bench as HB          # noqa: PLC0415
    f = base_frame(sound, machines, t0=CHP.TYPE if 0 in chs else FSM.TYPE, trigger=False)
    for t, kn in chs.items():
        f.header(FR.MACHINE, t, CHP.TYPE)
        for w, ride in zip(HB.knobs_words(kn), HB.RIDES):
            f.param(t, FSM.SLOTS[ride][1], w)
        f.header(FR.NOTE, t, FB.note_word(60.0))
        f.header(FSP.VEL_OFFSET, t, 127 << 8)
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in range(16):
        f.put(0xA5A + 2 * t, t)
    return f.to_bytes()


def ch_live(rr, t: int, knobs_of, on_from: int, trigs=(), skip_fade=True, deps_of=lambda b: None):
    """live.Voice for slot T from ON_FROM on (silence before; its chorus set up on its first block), on the
    sources the DSP read at FASCIA's entry; TRIGS the blocks a note came in"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.chorus import bench as HB, live as HV   # noqa: PLC0415
    v = HV.Voice()
    out = []
    for b, blk in enumerate(rr.get("fsc", [])):
        e = blk.get(t, {})
        if b < on_from or "trk" not in e:
            out.append(np.zeros(32, np.float32))
            continue
        k = HB.live_knobs(HB.knobs_seen(HB.knobs_words(knobs_of(b))))
        o = HV.option(k["SRC"], HV.NSRC)
        words = e["inb"] if o < 3 else e["trk"][o - 3]
        lr = np.array(words, np.uint32).view(np.float32)
        out.append(np.asarray(v.block(k, lr[:32], lr[32:], t, b in trigs, deps=deps_of(b)), np.float32))
        if skip_fade:                            # as ch_skip_fade's poke, after its first block
            v.mem.put(HV._STATE + 4 * HV.CH.S["count"], 128)
    return out


def ch_skip_fade(hooks: dict, tracks=(0,)) -> dict:
    """the start-up fade (kittito's, the MnM's: the wet muted for 128 MnM blocks) skipped once a track's chorus
    is set up, so a short run reaches the wet: its count poked to 128 at the block's start (the DSP and its
    model read the same word); one long case runs the fade as it is"""
    from dnfw.waverider import dsp as _d          # noqa: PLC0415
    prev = hooks.get(dsp.PERC_SW)

    def at(r):
        if prev:
            prev(r)
        for t in tracks:
            room = _d.CHORUS_DDR + CHP.STATE_STRIDE * t
            if (m2.word(r.state, room + 4 * CHP.CH.S["kind"]) or 0) == CHP.TRACK_MAGIC:
                m2.poke(r.state, room + 4 * CHP.CH.S["count"], 128)
    return {**hooks, dsp.PERC_SW: at}


def step_route(init, sound, machines) -> dict:
    """RIFT v0.44, track routing (dnfw.route.program; after kittito's fork): CONTACT on track 1 (SRC IN, GAIN 96)
    with track 2 (another CONTACT on the input: a voice whose lanes have sound in the runner) routed to it by the ColdFire's record (poked where the link puts it, the pool's
    +0xF40). CONTACT's output bit-exact to the model and to live.block with track 2's block added (on the blocks
    the DSP read); track 2's voice's lanes zeroed by wr_rz at stock's per-track routing (sw 0x1c1f1e: had sound
    before it, none after) once CONTACT has run; SRC made for the next block. Controls: the same with no record
    (the lanes keep their sound, CONTACT as before), and with a record whose sum is wrong (the same as none)."""
    import numpy as np                           # noqa: PLC0415
    from dnfw.contact import bench as CB, live as CNV, machines as _CM   # noqa: PLC0415
    from dnfw.chorus import bench as HB, live as HV   # noqa: PLC0415
    from dnfw.route import program as RP         # noqa: PLC0415
    chorus = not _CM.ON_DSP                      # 2026-12-22: CONTACT out of the build: CHORUS is the FX machine routed to
    rx = "CHORUS" if chorus else "CONTACT"
    if chorus:
        CB = HB
    L = RP.layout()
    res, checks = {}, {}
    rng = np.random.default_rng(44)
    noise = [int(x) for x in rng.uniform(-0.5, 0.5, 64).astype(np.float32).view(np.uint32)]
    noise2 = [int(x) for x in rng.uniform(-0.6, 0.6, 64).astype(np.float32).view(np.uint32)]
    kc = CB.panel_knobs(SRC=CB.src_knob(0), GAIN=96, LEV=100)
    good = RP.record([0, 1 << 0] + [0] * 14)     # track 2 (index 1) -> track 1 (index 0)
    bad_sum = list(good)
    bad_sum[-1] ^= 1

    def run(rec):
        lanes = {"before": [], "after": []}

        def at_perc(r):
            for i, w in enumerate(noise):
                m2.poke(r.state, SM.IN_BUF + 4 * i, w)
            for i, w in enumerate(noise2):       # track 2's block (0x1c244d's on the unit)
                m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * 1 + 4 * i, w)
            for k_, w in enumerate(rec or [0] * RP.WORDS):
                m2.poke(r.state, L.record + 4 * k_, w)

        def snap(key):
            def at(r):
                if key == "before":              # a sentinel in voices 1 (the source) and 2 (not routed): what the
                    for v in (1, 2):             # runner's frames leave in a lane need not be sound
                        for j in range(64):
                            m2.poke(r.state, RP.LANES + 256 * v + 4 * j, 0x3F000000 + v)
                lanes[key].append([m2.word(r.state, RP.LANES + 256 * v + 4 * j) for v in (1, 2) for j in range(64)])
                if os.environ.get("ROUTE_DEBUG"):
                    allv = [max(abs(x) for x in np.array([m2.word(r.state, RP.LANES + 256 * v + 4 * j) for j in range(64)],
                                                          np.uint32).view(np.float32)) for v in range(16)]
                    print(f"      [{key}] valid {m2.word(r.state, L.D['valid'])} src0 {m2.word(r.state, L.D['src0']):#x} "
                          f"sink {m2.word(r.state, L.D['sink']):#x} prev {m2.word(r.state, L.D['prev']):#x} "
                          f"rec0 {m2.word(r.state, L.record):#x} vt {m2.word(r.state, RP.VOICE_TRACK):#x} lanes {[round(float(x), 3) for x in allv]}",
                          flush=True)
            return at
        hooks = {dsp.PERC_SW: at_perc, RP.ZERO_SITE: snap("before"), RP.ZERO_RETURN: snap("after")}
        if chorus:
            hooks = ch_skip_fade(hooks, tracks=(0, 1))
        frame = ch_frame if chorus else cn_frame
        rr = run_blocks(init, lambda b: frame(sound, machines, {0: kc, 1: kc}, trig=(0, 1) if b == 1 else ()),
                        10, extra_hooks=hooks)
        return rr, lanes

    def live_of(rr, routed: bool):
        out = []
        v = HV.Voice() if chorus else None
        for b, blk in enumerate(rr.get("fsc", [])):
            e = blk.get(0, {})
            if b < 1 or "trk" not in e:
                out.append(np.zeros(32, np.float32))
                continue
            k = CB.live_knobs(CB.knobs_seen(CB.knobs_words(kc)))
            lr = np.array(e["inb"], np.uint32).view(np.float32)
            src = np.array(e["trk"][1], np.uint32).view(np.float32)
            # SRC for block b is the zero routine's of block b - 1 (the record is there from block 0)
            rt = [(src[:32], src[32:])] if routed and b >= 1 else []
            if chorus:
                out.append(np.asarray(v.block(k, lr[:32], lr[32:], 0, b == 1, routed=rt), np.float32))
                v.mem.put(HV._STATE + 4 * HV.CH.S["count"], 128)      # (ch_skip_fade's poke)
                continue
            out.append(np.asarray(CNV.block(k, lr[:32], lr[32:], 0, routed=rt), np.float32))
        return out

    def nonzero(words):                          # voice 1's lane words (voice 2's, the control, must keep its sentinel)
        return any(w & 0x7FFFFFFF for w in words[:64])

    def control_kept(lanes):
        return all(w[64 + j] == 0x3F000002 for w in lanes["after"] for j in range(64))
    for name, rec, routed in (("routed", good, True), ("no record", None, False), ("a bad sum", bad_sum, False)):
        rr, lanes = run(rec)
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, 0, live_of(rr, routed))
        before = [nonzero(w) for w in lanes["before"]]
        after = [nonzero(w) for w in lanes["after"]]
        sounding = [b for b in range(len(before)) if before[b]]
        late = [b for b in sounding if b >= 3]
        zeroed = bool(late) and all(not after[b] for b in late)
        kept = bool(late) and all(after[b] for b in late)
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (zeroed if routed else kept) and control_kept(lanes))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "lanes_sounding_before": before, "lanes_after": after}
        if routed:
            src = m2.word(rr["state"].state, L.D["src0"]) if rr["ok"] else None
            res[name]["src_track1"] = src
            ok = ok and src == 1 << 1
        print(f"    route {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}; lanes before {before}, after {after})",
              flush=True)
        checks[{"routed": f"track 2 routed to {rx} on track 1: {rx} bit-exact with track 2 added (model, live); "
                          f"track 2's lanes zeroed at stock's routing once {rx} runs; SRC set",
                "no record": f"control, no record: {rx} as before (bit-exact), track 2's lanes keep their sound",
                "a bad sum": "control, a record whose sum is wrong: the same as none"}[name]] = ok
    return {"ok": all(checks.values()), "checks": checks, "numbers": res}


def step_chorus(init, sound, machines) -> dict:
    """RIFT v0.33 (owner, 2026-11-28: kittito's Monomachine chorus as an FX machine): CHORUS's assembled code
    against its model (every slot, every block) and live.Voice (kittito's chorus in its own model, on the
    sources the DSP read), bit for bit, in FASCIA's walk: every input source at GAIN off, unity and top; SRC T2
    beside a FASCIA note on track 2; every knob moving block by block (DEL, DEP, SPD, MIX, FB, LP, LEV); TRIG ON
    restarting its sweep on a second note, TRIG OFF not; its own track (silence); the input's garbage (NaN,
    inf, 1e30) leaving no non-finite or runaway sample; and beside fifteen FASCIA voices under the guard, the
    clock made to move, no more voices left out than with the sixteenth a silent FASCIA. Its cost, measured."""
    import math                                  # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    from dnfw.chorus import bench as HB          # noqa: PLC0415
    from dnfw.perc import guard as G             # noqa: PLC0415
    res, bad = {}, []
    rng = np.random.default_rng(28)
    noise = [int(x) for x in rng.uniform(-0.8, 0.8, 64).astype(np.float32).view(np.uint32)]

    def poke_in(words):
        def at(r):
            for i, w in enumerate(words):
                m2.poke(r.state, SM.IN_BUF + 4 * i, w)
        return {dsp.PERC_SW: at}

    def judge(name, rr, want, t=0, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        # (the wet reached: well past MIX 127's 1/128 of the dry, 0.0063 for this input at unity)
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 0.05 if need_sound else pk == 0.0))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    chorus {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
    for o in range(3):
        for gain in (0, 96, 127):
            kn = HB.panel_knobs(SRC=HB.src_knob(o), GAIN=gain, DEL=6)   # (DEL 6: the line's wet within a short run)
            rr = run_blocks(init, lambda b, kn=kn: ch_frame(sound, machines, {0: kn}, trig=(0,) if b == 1 else ()), 8,
                            extra_hooks=ch_skip_fade(poke_in(noise)))
            judge(f"SRC {HB.CM.SOURCES[o]}, GAIN {gain}", rr, ch_live(rr, 0, lambda b, kn=kn: kn, 1, (1,)),
                  need_sound=gain > 0)
    fpanel = fsc_audition()["01_tubular_bell"][0]
    noise2 = [int(x) for x in rng.uniform(-0.6, 0.6, 64).astype(np.float32).view(np.uint32)]

    def trk2(r):
        for i, w in enumerate(noise2):
            m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * 1 + 4 * i, w)
    k2 = HB.panel_knobs(SRC=HB.src_knob(3 + 1), DEL=6)
    rr = run_blocks(init, lambda b: ch_frame(sound, machines, {0: k2}, trig=(0,) if b == 1 else (),
                                            fascias={1: (fpanel, 60, 1.0)}), 8, extra_hooks=ch_skip_fade({dsp.PERC_SW: trk2}))
    judge("SRC T2 (track 2's block, beside a FASCIA note on track 2)", rr, ch_live(rr, 0, lambda b: k2, 1, (1,)))
    # RIFT v0.49: SRC T2 while track 2 plays CHORUS on IN: a chain, read on every block (v0.47 refused it once
    # track 2's FX had run)
    k_in = HB.panel_knobs(SRC=HB.src_knob(0), DEL=6)
    both = {dsp.PERC_SW: lambda r: (poke_in(noise)[dsp.PERC_SW](r), trk2(r))}
    rr = run_blocks(init, lambda b: ch_frame(sound, machines, {0: k2, 1: k_in}, trig=(0, 1) if b == 1 else ()), 8,
                    extra_hooks=ch_skip_fade(both, tracks=(0, 1)))
    judge("v0.49: SRC T2 on a CHORUS track reading IN (a chain): read on every block", rr,
          ch_live(rr, 0, lambda b: k2, 1, (1,)))
    # and a loop: track 2's CHORUS takes T1 back. Both read on the first block (UP was made before either ran),
    # nothing from the next on (UP[1] holds track 1 and UP[0] track 2)
    from dnfw.route import program as RPr          # noqa: PLC0415
    k1b = HB.panel_knobs(SRC=HB.src_knob(3 + 0), DEL=6)
    loop_up = RPr.closure([0] * 16, [1 << 1, 1 << 0] + [0] * 14, 0b11)
    rr = run_blocks(init, lambda b: ch_frame(sound, machines, {0: k2, 1: k1b}, trig=(0, 1) if b == 1 else ()), 8,
                    extra_hooks=ch_skip_fade(both, tracks=(0, 1)))
    judge("v0.49: SRC T2 and T1 on each other (a loop): read on the first block, then nothing", rr,
          ch_live(rr, 0, lambda b: k2, 1, (1,), deps_of=lambda b: None if b <= 1 else loop_up))
    mv = np.random.default_rng(281)
    seq = [HB.panel_knobs(SRC=HB.src_knob(0), DEL=int(mv.integers(0, 12)), **{c: int(mv.integers(0, 128)) for c in ("DEP", "SPD", "MIX", "FB", "LP", "LEV")})
           for _ in range(14)]
    rr = run_blocks(init, lambda b: ch_frame(sound, machines, {0: seq[b]}, trig=(0,) if b == 1 else ()), 14,
                    extra_hooks=ch_skip_fade(poke_in(noise)))
    judge("every knob moving, block by block", rr, ch_live(rr, 0, lambda b: seq[b], 1, (1,)))
    for tv in (0, 1):
        kt = HB.panel_knobs(SRC=HB.src_knob(0), TRIG=(tv * 128 + 64) // 2, SPD=100, DEP=110, DEL=6)
        rr = run_blocks(init, lambda b, kt=kt: ch_frame(sound, machines, {0: kt}, trig=(0,) if b in (1, 6) else ()), 10,
                        extra_hooks=ch_skip_fade(poke_in(noise)))
        judge(f"TRIG {'ON' if tv else 'OFF'}, a second note at block 6", rr, ch_live(rr, 0, lambda b, kt=kt: kt, 1, (1, 6)))
    ko = HB.panel_knobs(SRC=HB.src_knob(3 + 0), DEL=6)
    rr = run_blocks(init, lambda b: ch_frame(sound, machines, {0: ko}, trig=(0,) if b == 1 else ()), 6,
                    extra_hooks=ch_skip_fade(poke_in(noise)))
    judge("its own track (T1 on track 1): silence", rr, ch_live(rr, 0, lambda b: ko, 1, (1,)), need_sound=False)
    # the start-up fade as it is: the wet muted for its first 128 MnM blocks (64 here), then the chorus
    kd = HB.panel_knobs(SRC=HB.src_knob(0))
    rr = run_blocks(init, lambda b: ch_frame(sound, machines, {0: kd}, trig=(0,) if b == 1 else ()), 70,
                    extra_hooks=poke_in(noise))
    want = ch_live(rr, 0, lambda b: kd, 1, (1,), skip_fade=False)
    judge("the start-up fade as it is (70 blocks: the wet from block 65)", rr, want)
    late = [float(np.max(np.abs(w_))) for w_ in want[66:]]
    early = [float(np.max(np.abs(w_))) for w_ in want[2:64]]
    fade_ok = bool(late and early and min(late) > 10 * max(early))
    res["the wet after the fade"] = {"ok": fade_ok, "early_peak": max(early, default=0), "late_peak": min(late, default=0)}
    if not fade_ok:
        bad.append("the wet after the fade")
    print(f"    chorus the wet after the fade: {'ok' if fade_ok else 'FAIL'}", flush=True)
    junk = [0x7FC00000, 0x7F800000, 0xFF800000, 0x7149F2CA] * 16          # NaN, inf, -inf, 1e30
    kg = HB.panel_knobs(SRC=HB.src_knob(0), GAIN=127, LEV=127, FB=127, DEL=6)
    rr = run_blocks(init, lambda b: ch_frame(sound, machines, {0: kg}, trig=(0,) if b == 1 else ()), 8,
                    extra_hooks=ch_skip_fade(poke_in(junk)))
    fin = rr["ok"] and all(math.isfinite(x) and abs(x) <= 64 for blk in rr["buffers"] for t in range(16) for x in blk[t])
    res["garbage input"] = {"ok": bool(fin), "halt": rr.get("halt")}
    print(f"    chorus garbage input: {'ok' if fin else 'FAIL'}", flush=True)
    kc = HB.panel_knobs(SRC=HB.src_knob(0))
    r_on = run_blocks(init, lambda b: ch_frame(sound, machines, {0: kc}, trig=(0,) if b == 1 else ()), 6, extra_hooks=poke_in(noise))
    r_off = run_blocks(init, lambda b: ch_frame(sound, machines, {0: kc}, trig=()), 6, extra_hooks=poke_in(noise))
    cost = (r_on.get("instructions", 0) - r_off.get("instructions", 0)) // 4 if r_on["ok"] and r_off["ok"] else None
    res["cost"] = {"instructions_a_block": cost}
    print(f"    chorus cost: {cost} instructions a block over an idle slot", flush=True)
    K, P = 2, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    pats = fsc_audition()
    names = sorted(pats)

    def stress(with_ch):
        b_now = {"b": 0}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            for i, w in enumerate(noise):
                m2.poke(r.state, SM.IN_BUF + 4 * i, w)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})
        fas = {t: (pats[names[t % len(names)]][0], 48 + t, 1.0) for t in range(1, 16)}

        def fb(b):
            b_now["b"] = b
            if with_ch:
                return ch_frame(sound, machines, {0: kc}, trig=tuple(range(16)) if b == 2 else (), fascias=fas)
            return ch_frame(sound, machines, {}, trig=tuple(range(1, 16)) if b == 2 else (),
                            fascias={**fas, 0: (fpanel, 40, 0.0)})
        rr = run_blocks(init, fb, 16, extra_hooks=hooks)
        sk = m2.word(rr["state"].state, G.SKIPS) if rr["ok"] else None
        fin_ = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        return rr["ok"], sk, fin_
    ok_a, sk_a, fin_a = stress(True)
    ok_b, sk_b, fin_b = stress(False)
    # (v0.57, BUDGET: SKIPS counts each block a sounding voice is left out, so an overloaded walk counts every block,
    # not each voice once: CHORUS's cost may leave out at most one more voice a block, 16 over the run's 16 blocks)
    st_ok = bool(ok_a and ok_b and fin_a and fin_b and sk_a is not None and sk_b is not None
                 and sk_a <= sk_b + (16 if G.BUDGET else 1))
    res["beside fifteen FASCIA voices"] = {"ok": st_ok, "skips_with_chorus": sk_a, "skips_without": sk_b}
    print(f"    chorus beside fifteen FASCIA: {'ok' if st_ok else 'FAIL'} (skips {sk_a} with, {sk_b} without)", flush=True)
    checks = {
        "every case bit-exact to the model and live (sources, gains, moving knobs, TRIG, its own track)": not bad,
        "the input's garbage: nothing non-finite or past 64 leaves our code": bool(fin),
        "beside fifteen FASCIA voices under the guard: no more than one more voice left out than without it": st_ok,
        "its cost measured": cost is not None,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": res}


def step_contour(init, sound, machines) -> dict:
    """RIFT v0.20: CONTOUR's assembled code against live.Voice, bit for bit, in FASCIA's walk: the defaults (a
    note, a retrigger); every surface with MORPH, FOLD, GRIT, FM, FDBK, WARP, DRFT and ROT on; every knob
    moving; extreme panels; two voices at once; a track switched from FASCIA to CONTOUR; and a negative
    control (live with SIZX one step off must be told apart)."""
    import random                                # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    from dnfw.contour import bench as CB         # noqa: PLC0415
    from dnfw.contour import live as LV_CT       # noqa: PLC0415
    res, bad = {}, []

    def judge(name, rr, want, t=0, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 0.001 or not need_sound))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    contour {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
        return lb
    n = 16
    dk = CB.panel_knobs()
    rr = run_blocks(init, lambda b: ct_frame(sound, machines, {0: (dk, 55.0)}, trig=(0,) if b in (1, 10) else ()), n)
    judge("defaults: a note, a retrigger", rr, ct_live(lambda b: dk, {1: 55.0, 10: 55.0}, n))
    lb_neg = fsc_vs_live(rr, 0, ct_live(lambda b: dk, {1: 55.0, 10: 55.0}, n, skew=1))[0]
    res["negative control: SIZX + 1 in live only"] = {"ok": lb_neg > 0, "live_blocks_differing": lb_neg}
    print(f"    contour negative control: {'ok' if lb_neg > 0 else 'FAIL'} ({lb_neg} blocks told apart)", flush=True)
    # 2026-12-20 (F96, the owner's "Do the fade"): the retrigger above (block 10, the note ringing) is the faded one; the
    # model with the fade off must be told apart (so the scene runs the fade path), and the DSP's largest step at the
    # retrigger must be under the cut's
    from dnfw.contour import live as _RFL           # noqa: PLC0415
    if _RFL.RETRIG_FADE:
        _RFL.RETRIG_FADE = False
        try:
            cut = ct_live(lambda b: dk, {1: 55.0, 10: 55.0}, n)
        finally:
            _RFL.RETRIG_FADE = True
        lb_f = fsc_vs_live(rr, 0, cut)[0]
        seq = np.concatenate([np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, 0)[:n]]).astype(np.float64)
        cseq = np.concatenate(cut).astype(np.float64)
        st_f = float(np.max(np.abs(np.diff(seq[9 * 32:12 * 32]))))
        st_c = float(np.max(np.abs(np.diff(cseq[9 * 32:12 * 32]))))
        ok_f = lb_f > 0 and st_f < st_c
        res["F96: the retrigger fades"] = {"ok": ok_f, "fade_off_blocks_differing": lb_f, "step_dsp": st_f, "step_cut": st_c}
        print(f"    contour F96 retrigger: {'ok' if ok_f else 'FAIL'} (fade off told apart on {lb_f} blocks; largest step "
              f"{st_f:.3g}, cut {st_c:.3g})", flush=True)
        if not ok_f:
            bad.append("F96")
    ok_s = True
    for sf in range(8):
        ks = CB.panel_knobs(SURF=16 * sf + 3, MORPH=70, FOLD=40, GRIT=20, FM=50, FDBK=40, WARP=60, DRFT=90, ROT=33)
        rr = run_blocks(init, lambda b, ks=ks: ct_frame(sound, machines, {0: (ks, 50.0)}, trig=(0,) if b == 1 else ()), 6)
        judge(f"surface {sf}, every land control on", rr, ct_live(lambda b, ks=ks: ks, {1: 50.0}, 6))
        ok_s = ok_s and res[f"surface {sf}, every land control on"]["ok"]

    def moving(b):
        return [(dk[j] + 7 * b * (j + 1)) % 128 for j in range(16)]
    m = 14
    rr = run_blocks(init, lambda b: ct_frame(sound, machines, {0: (moving(b), 48.0)}, trig=(0,) if b in (1, 8) else ()), m)
    judge("every knob moving", rr, ct_live(moving, {1: 48.0, 8: 48.0}, m), need_sound=False)
    # 0.62-t23 (live.GLIDE; a tester's clicks): SIZX, CNTX, ROT, WARP, FM, LEV and DRFT under a slow LFO, with fractions; still for the last blocks
    from dnfw.contour import live as _GL           # noqa: PLC0415
    if _GL.GLIDE:
        def lfo(b):
            w = math.sin(2 * math.pi * min(b, 16) / 40)
            return CB.panel_knobs(SIZX=70 + 30 * w, CNTX=64 + 40 * w, ROT=40 + 9 * w, WARP=30 + 20 * w, FM=30 + 20 * w, LEV=90 + 20 * w,
                                  DRFT=max(0.0, 40 * w), MORPH=30 * w, FOLD=20 + 10 * w)
        rr = run_blocks(init, lambda b: ct_frame(sound, machines, {0: (lfo(b), 48.0)}, trig=(0,) if b == 1 else ()), 20)
        judge("under an LFO, fractions and all", rr, ct_live(lfo, {1: 48.0}, 20))
        _GL.GLIDE = False
        try:
            jumps = ct_live(lfo, {1: 48.0}, 20)
        finally:
            _GL.GLIDE = True
        told = fsc_vs_live(rr, 0, jumps)[0]
        res["control: without the glide the model is another"] = {"ok": told > 5, "blocks": told}
        if not told > 5:
            bad.append("the glide's control")
    ok_x = True
    for seed in range(3):
        r0 = random.Random(seed)
        kx = [r0.choice([0, 127, r0.randrange(128)]) for _ in range(16)]
        note = (24.0, 72.0, 120.0)[seed]
        rr = run_blocks(init, lambda b, kx=kx, note=note: ct_frame(sound, machines, {0: (kx, note)}, trig=(0,) if b == 1 else ()), 8)
        judge(f"extreme panel {seed}", rr, ct_live(lambda b, kx=kx: kx, {1: note}, 8), need_sound=False)
        ok_x = ok_x and res[f"extreme panel {seed}"]["ok"]
    # RIFT v0.58 (the owner, 2026-12-12: EDGE, WARP 104, FOLD 22, FM 17, FDBK 5, GRIT 27, RATIO 1, C3: a burst, then
    # silence): the orbit settles into a tiny period-2 cycle and live.RESCUE_RANGE rescues it after 512 samples. 40 blocks,
    # so the rescue (about block 18) and the rescued sound after it are compared bit for bit
    ko = CB.panel_knobs(RATIO=40, SIZX=90, SIZY=90, SURF=80, WARP=104, FOLD=22, FM=17, FDBK=5, GRIT=27)
    rr = run_blocks(init, lambda b: ct_frame(sound, machines, {0: (ko, 48.0)}, trig=(0,) if b == 1 else ()), 40)
    judge("the owner's EDGE patch, FDBK 5, C3: the rescue and after", rr, ct_live(lambda b: ko, {1: 48.0}, 40))
    if LV_CT.RESCUE_RANGE:
        tail = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, 0)[30:] if b_ is not None]
        heard = bool(tail) and float(max(np.max(np.abs(g)) for g in tail)) > 0.01
        res["the owner's EDGE patch heard after the rescue (RESCUE_RANGE)"] = {"ok": heard}
        if not heard:
            bad.append("the owner's EDGE patch heard after the rescue")
    k2 = CB.panel_knobs(SURF=70, RATIO=90, SIZX=120, CNTX=20)
    rr = run_blocks(init, lambda b: ct_frame(sound, machines, {0: (dk, 45.0), 1: (k2, 64.0)},
                                             trig=(0, 1) if b == 1 else ()), 10)
    judge("two at once (track 1)", rr, ct_live(lambda b: dk, {1: 45.0}, 10))
    judge("two at once (track 2)", rr, ct_live(lambda b: k2, {1: 64.0}, 10), t=1)
    fpanel = fsc_audition()["01_tubular_bell"][0]
    n_sw = 16

    def sw(b):
        if b < 5:
            return ct_frame(sound, machines, {}, trig=(0,) if b == 1 else (), fascias={0: (fpanel, 60, 1.0)})
        return ct_frame(sound, machines, {0: (dk, 50.0)}, trig=(0,) if b == 6 else ())
    rr = run_blocks(init, sw, n_sw)
    want = ct_live(lambda b: dk, {1: 50.0}, n_sw - 5)
    got = fsc_bits(rr, 0)
    ex = fsc_exact(rr)
    exact = len(got) == n_sw and all(got[b] is not None and np.array_equal(np.array(got[b], np.uint32),
                                                                             want[b - 5].view(np.uint32))
                                     for b in range(5, n_sw))
    ok_sw = bool(rr["ok"] and ex[1:] == (0, 0) and exact and np.max(np.abs(want[-1])) > 0.0005)
    res["FASCIA -> CONTOUR on one track"] = {"ok": ok_sw, "model_mismatch": ex[1:], "ctr_exact": exact}
    if not ok_sw:
        bad.append("switch")
    print(f"    contour FASCIA -> CONTOUR: {'ok' if ok_sw else 'FAIL'}", flush=True)
    # v0.20 (owner: FDBK and FM out of key from about C4): above B3 a voice with feedback keytracks it and
    # takes 2 (to about B4) or 4 steps a sample; a note moving up mid-sound switches the step count
    kh = CB.panel_knobs(SURF=88, FDBK=40, FM=89, SIZX=53, SIZY=47, ROT=126, DRFT=18, MORPH=78, WARP=119,
                        FOLD=58, RATIO=95, LEV=90)
    ok_h = True
    for note, ns in ((64.0, 2), (76.0, 4)):
        nmh = f"feedback, a high note ({note:g}: {ns} steps)"
        rr = run_blocks(init, lambda b, note=note: ct_frame(sound, machines, {0: (kh, note)}, trig=(0,) if b == 1 else ()), 8)
        judge(nmh, rr, ct_live(lambda b: kh, {1: note}, 8))
        ok_h = ok_h and res[nmh]["ok"]
    nm = {1: 48.0, 6: 76.0, 11: 64.0}

    def note_at(b):
        return nm[max([k for k in nm if k <= b] or [1])]
    rr = run_blocks(init, lambda b: ct_frame(sound, machines, {0: (kh, note_at(b))}, trig=(0,) if b in nm else ()), 16)
    judge("feedback, notes 48 -> 76 -> 64 (1, 4, 2 steps)", rr, ct_live(lambda b: kh, nm, 16))
    ok_h = ok_h and res["feedback, notes 48 -> 76 -> 64 (1, 4, 2 steps)"]["ok"]
    from dnfw.contour import bench as CB_        # noqa: PLC0415
    ok_q, res["v0.41 quiet rest"] = quiet_rest_case(
        init, lambda b, trig, offs: ct_frame(sound, machines, {0: (CB_.panel_knobs(), 48.0)}, trig=trig, offs=offs), "contour")
    checks = {
        "the defaults (a note, a retrigger): bit-exact to the model and live": res["defaults: a note, a retrigger"]["ok"],
        "the comparison tells live with SIZX one step off apart (negative control)":
            res["negative control: SIZX + 1 in live only"]["ok"],
        "every surface with every land control on: bit-exact": ok_s,
        "every knob moving: bit-exact": res["every knob moving"]["ok"],
        "extreme panels (low, middle, top notes): bit-exact": ok_x,
        "two at once: both bit-exact": res["two at once (track 1)"]["ok"] and res["two at once (track 2)"]["ok"],
        "a track switched from FASCIA to CONTOUR: a fresh voice, then bit-exact": ok_sw,
        "v0.20: feedback on high notes (2 and 4 steps a sample, notes moving): bit-exact": ok_h,
        "v0.41: released and silent after the AMP for MNM_QUIET_BLOCKS blocks, the voice rests; held, it does not; its next note wakes it": ok_q,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"cases": res, "failing": bad}}


def dd_frame(sound, machines, res: dict, trig=(), fascias=None, offs=()) -> bytes:
    """a frame: RES = {t: (knobs, note)} on JUNCTION, FASCIAS = {t: (panel, note, vel)} on FASCIA; TRIG the
    tracks triggered (mask 34)"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.junction import bench as DB           # noqa: PLC0415
    t0 = DDP.TYPE if 0 in res else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, (kn, note) in res.items():
        f.header(FR.MACHINE, t, DDP.TYPE)
        for w, c_ in zip(DB.knobs_words(kn), DB.DM.CONTROLS):
            f.param(t, DB.DM.SLOTS[c_][1], w)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, 127 << 8)
    for t, (panel, note, vel) in (fascias or {}).items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in offs:                               # v0.59 (the auditor's F51): a note-off (mask 36 alone), as fsc_frame's
        f.trigger(t, masks=(36,))
    return f.to_bytes()


def dd_live(knobs_of, notes: dict, blocks: int, slot: int, skew=0):
    """live.Voice for SLOT: KNOBS_OF(b), NOTES = {block: note}. SKEW (the negative control) moves the note by
    that many semitones in live only"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.junction import bench as DB, live as DDV   # noqa: PLC0415
    v = DDV.Voice(slot)
    out, note = [], 60.0
    for b in range(blocks):
        seen = list(DB.knobs_seen(DB.knobs_words(knobs_of(b))))
        if b in notes:
            note = notes[b]
        out.append(np.asarray(v.block(seen, b in notes, FB.note_seen(note) + skew, DDV.F(DDV.F(127.0) * DDV.INV127)), np.float32))
    return out


from dnfw.junction import names as _JNM   # noqa: E402
# JUNCTION's heaviest type (the most nodes and junctions): RIFT v0.43's CYMBAL; with CYMBAL 2 (2026-12-22, a sixth of the cost: sixteen
# fit, so nothing was left out and dstress asked the guard nothing) it is CLAP, by junction.program.EXPECT
JN_HEAVY = "CYMBAL" if _JNM.CYMBAL_V1 else "CLAP"
# v0.43 review J-B3: the heavy panel off AUTO on page 4 (JUNC TRANS, INJ, PICK, RAIL), PULS and MORPH full: the
# guard's EXPECT, dstress and rprof on the same one
JN_PANEL = dict(DEC=127, LAYER=127, DIFF=127, QUAL=0, PULS=127, MORPH=127, JUNC=64, INJ=127, PICK=127, RAIL=127)


def step_junction(init, sound, machines) -> dict:
    """RIFT v0.43: JUNCTION's assembled code against live.Voice, bit for bit, in FASCIA's walk: every type's
    defaults (a note, a retrigger); every knob moving; random panels on every type; two voices at once; a
    track switched from FASCIA to JUNCTION (the walk's reset); and a negative control (live a semitone off
    must be told apart)."""
    import random                                # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    from dnfw.junction import bench as DB           # noqa: PLC0415
    res, bad = {}, []

    def judge(name, rr, want, t=0, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(g)) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 0.001 or not need_sound))
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    junction {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g})", flush=True)
        return lb
    n = 20
    ok_types = True
    for ty in DB.LV.TYPES:
        kt = DB.panel_knobs(ty)
        rr = run_blocks(init, lambda b, kt=kt: dd_frame(sound, machines, {0: (kt, 55.0)}, trig=(0,) if b in (1, 12) else ()), n)
        judge(f"{ty} defaults: a note, a retrigger", rr, dd_live(lambda b, kt=kt: kt, {1: 55.0, 12: 55.0}, n, 0))
        ok_types = ok_types and res[f"{ty} defaults: a note, a retrigger"]["ok"]
    # RIFT v0.46: SNARE's noise (WIRE's top, held at 127) and CLAP's hands (REBD's top, CLMP spread), on the DSP
    for nm, ty, kw in (("SNARE's noise, WIRE 127", "SNARE", dict(WIRE=127, DEC=110)),
                       ("SNARE's noise, WIRE 105", "SNARE", dict(WIRE=105)),
                       ("CLAP's hands, REBD 120, CLMP 90", "CLAP", dict(REBD=120, CLMP=90, TAIL=100)),
                       ("CLAP's hands, REBD 75 (the owner's panel)", "CLAP", dict(REBD=75, CLMP=56, TUNE=13, DEC=127, TAIL=26)),
                       # RIFT v0.47: CYMBAL's plunk (RING's top)
                       ("CYMBAL's plunk, RING 127", "CYMBAL", dict(RING=127, DEC=100)),
                       ("CYMBAL's plunk, RING 110, TUNE 40", "CYMBAL", dict(RING=110, TUNE=40)),
                       # RIFT v0.49: HAT's pages 2 and 3 (each word set only when its knob is moved)
                       ("HAT page 2 moved", "HAT", dict(AVAL=90, CAP=20, IND=110, BIAS=70, RES=100, CHAOS=80, LEAK=60, PROBE=127)),
                       ("HAT page 3 moved (QNTY 30, roll, MEM)", "HAT", dict(QNTY=30, POL=100, PULS=110, SLEW=60, MORPH=100, LAYER=80, MEM=127, DIFF=70)),
                       ("HAT page 3 moved (QNTY 120, echo, sweep down)", "HAT", dict(QNTY=120, PULS=20, MORPH=20, OPEN=100))):
        kt = DB.panel_knobs(ty, **kw)
        rr = run_blocks(init, lambda b, kt=kt: dd_frame(sound, machines, {0: (kt, 62.0)}, trig=(0,) if b in (1, 12) else ()), n)
        judge(nm, rr, dd_live(lambda b, kt=kt: kt, {1: 62.0, 12: 62.0}, n, 0))
        ok_types = ok_types and res[nm]["ok"]
    # RIFT v0.49 (its review's G-C1, H-B1): a HAT roll's three repeats rendered (PULS 127, one trig, 40 blocks), and a
    # HAT with its pages moved, then a CYMBAL plunk on the same slot (the words cleared at every trig)
    kr = DB.panel_knobs("HAT", PULS=127)
    rr = run_blocks(init, lambda b: dd_frame(sound, machines, {0: (kr, 62.0)}, trig=(0,) if b == 1 else ()), 40)
    judge("HAT PULS 127: its three repeats", rr, dd_live(lambda b: kr, {1: 62.0}, 40, 0))
    ok_types = ok_types and res["HAT PULS 127: its three repeats"]["ok"]
    kh = DB.panel_knobs("HAT", AVAL=127, SLEW=100, CHAOS=127, MORPH=0, LAYER=127, QNTY=0)
    kc = DB.panel_knobs("CYMBAL", RING=127)
    rr = run_blocks(init, lambda b: dd_frame(sound, machines, {0: (kh if b < 10 else kc, 62.0)}, trig=(0,) if b in (1, 10) else ()), 24)
    judge("a HAT with its pages moved, then a CYMBAL plunk on the slot", rr,
          dd_live(lambda b: kh if b < 10 else kc, {1: 62.0, 10: 62.0}, 24, 0))
    ok_types = ok_types and res["a HAT with its pages moved, then a CYMBAL plunk on the slot"]["ok"]
    dk = DB.panel_knobs()
    rr = run_blocks(init, lambda b: dd_frame(sound, machines, {0: (dk, 55.0)}, trig=(0,) if b in (1, 12) else ()), n)
    judge("defaults: a note, a retrigger", rr, dd_live(lambda b: dk, {1: 55.0, 12: 55.0}, n, 0))
    lb_neg = fsc_vs_live(rr, 0, dd_live(lambda b: dk, {1: 55.0, 12: 55.0}, n, 0, skew=1))[0]
    res["negative control: a semitone up in live only"] = {"ok": lb_neg > 0, "live_blocks_differing": lb_neg}
    print(f"    junction negative control: {'ok' if lb_neg > 0 else 'FAIL'} ({lb_neg} blocks told apart)", flush=True)

    def moving(b):
        return [(dk[j] + 7 * b * (j + 1)) % 128 for j in range(32)]
    m = 16
    rr = run_blocks(init, lambda b: dd_frame(sound, machines, {0: (moving(b), 48.0)}, trig=(0,) if b in (1, 8) else ()), m)
    judge("every knob moving", rr, dd_live(moving, {1: 48.0, 8: 48.0}, m, 0))
    ok_x = True
    for seed in range(6):
        r0 = random.Random(seed)
        kx = [r0.choice([0, 127, r0.randrange(128)]) for _ in range(32)]
        kx[0] = seed * 128 // 6 + 5                     # every type once
        note = (24.0, 72.0, 120.0)[seed % 3]
        rr = run_blocks(init, lambda b, kx=kx, note=note: dd_frame(sound, machines, {0: (kx, note)}, trig=(0,) if b == 1 else ()), 10)
        judge(f"extreme panel {seed}", rr, dd_live(lambda b, kx=kx: kx, {1: note}, 10, 0), need_sound=False)
        ok_x = ok_x and res[f"extreme panel {seed}"]["ok"]
    k2 = DB.panel_knobs("SNARE", DEC=90, LAYER=100, DIFF=80, PITCH=40)
    rr = run_blocks(init, lambda b: dd_frame(sound, machines, {0: (dk, 45.0), 1: (k2, 64.0)},
                                             trig=(0, 1) if b == 1 else ()), 14)
    judge("two at once (track 1)", rr, dd_live(lambda b: dk, {1: 45.0}, 14, 0))
    judge("two at once (track 2)", rr, dd_live(lambda b: k2, {1: 64.0}, 14, 1), t=1)
    fpanel = fsc_audition()["01_tubular_bell"][0]
    n_sw = 20

    def sw(b):
        if b < 5:
            return dd_frame(sound, machines, {}, trig=(0,) if b == 1 else (), fascias={0: (fpanel, 60, 1.0)})
        return dd_frame(sound, machines, {0: (dk, 50.0)}, trig=(0,) if b == 6 else ())
    rr = run_blocks(init, sw, n_sw)
    want = dd_live(lambda b: dk, {1: 50.0}, n_sw - 5, 0)
    got = fsc_bits(rr, 0)
    ex = fsc_exact(rr)
    exact = len(got) == n_sw and all(got[b] is not None and np.array_equal(np.array(got[b], np.uint32),
                                                                             want[b - 5].view(np.uint32))
                                     for b in range(5, n_sw))
    ok_sw = bool(rr["ok"] and ex[1:] == (0, 0) and exact and np.max(np.abs(want[-1])) > 0.0005)
    res["FASCIA -> JUNCTION on one track"] = {"ok": ok_sw, "model_mismatch": ex[1:], "dgd_exact": exact}
    if not ok_sw:
        bad.append("switch")
    print(f"    junction FASCIA -> JUNCTION: {'ok' if ok_sw else 'FAIL'}", flush=True)
    checks = {
        "the defaults (a note, a retrigger): bit-exact to the model and live": res["defaults: a note, a retrigger"]["ok"],
        "every type's defaults: bit-exact": ok_types,
        "the comparison tells live a semitone off apart (negative control)":
            res["negative control: a semitone up in live only"]["ok"],
        "every knob moving: bit-exact": res["every knob moving"]["ok"],
        "random panels, every type (low, middle, top notes): bit-exact": ok_x,
        "two at once: both bit-exact": res["two at once (track 1)"]["ok"] and res["two at once (track 2)"]["ok"],
        "a track switched from FASCIA to JUNCTION: a fresh voice, then bit-exact": ok_sw,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"cases": res, "failing": bad}}


def step_dstress(init, sound, machines) -> dict:
    """RIFT: sixteen JUNCTION voices under the guard, as lstress (the clock made to move, K = 2): a new
    note on the next track every block, JN_HEAVY (the heaviest type) with LAYER and DIFF full, NORM. Every
    block must end, our voices done by 0.8 of the frame, voices left out (and counted) when time is
    short, the newest note heard in most blocks, every buffer finite."""
    from dnfw.perc import guard as G
    from dnfw.junction import bench as DB           # noqa: PLC0415
    K, P = 2, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    kn = DB.panel_knobs(JN_HEAVY, **JN_PANEL)
    b_now = {"b": 0}

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        base = (b_now["b"] + 1) * P
        m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})
    tracks = {t: (kn, 36.0 + (t * 5) % 24) for t in range(16)}
    nb = 40

    def fb(b):
        b_now["b"] = b
        return dd_frame(sound, machines, tracks, trig=(b % 16,) if b >= 2 else ())
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    st = rr.get("state")
    skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
    end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
    mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
    rr.pop("state", None)
    heard = tot = 0
    for b in range(4, nb - 1):
        t = b % 16
        tot += 1
        blks = [rr["fsc"][x] if x < len(rr["fsc"]) else {} for x in (b, b + 1)]
        if any(t in blk and V.peak(blk[t]["out"]) > 1e-4 for blk in blks):
            heard += 1
    fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
    out = {"ok": rr["ok"], "skips": skips, "our_end_over_P": round(((end - mark0) & 0xFFFFFFFF) / P, 3)
           if end is not None else None, "newest_heard": heard / max(tot, 1), "finite": fin,
           "instructions_per_block": rr.get("instructions", 0) // nb}
    print(f"    dstress: {out}", flush=True)
    checks = {
        "every block returns": out["ok"],
        "our voices done by 0.8 of the frame (the guard's limit holds)":
            out["our_end_over_P"] is not None and out["our_end_over_P"] <= 0.8,
        "with time short, voices are left out and counted": bool(out["skips"]),
        "the newest note heard in most blocks (newest first)": out["newest_heard"] >= 0.8,
        "every buffer finite": out["finite"],
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def _is_ramp(buf) -> bool:
    """RIFT v0.48: the guard's fade (perc.guard ramp): 32 equal steps down to (about) 0, not silence"""
    if abs(buf[0]) < 1e-6:
        return False
    st = buf[0] / 31.0
    return abs(buf[-1]) <= 1e-5 * abs(buf[0]) + 1e-9 and all(
        abs((buf[i] - buf[i + 1]) - st) <= 1e-4 * abs(buf[0]) for i in range(31))


DEADLINE_SLACK = 666_667 // 16   # RIFT v0.50 (its review's D-B2): the most our voices may run past the deadline: the margin HARD keeps, P/16, at any K


def step_f23(init, sound, machines) -> dict:
    """stabilization (the Stability Auditor's F23, 2026-12-11): the guard's test is made before a voice runs, on what it
    cost before, and SPALL and CONTOUR have no deadline of their own inside a block. A held voice struck at block 1 on
    its machine's default knobs, its knobs moved to its heaviest (rcost's) at block 30, 60 blocks; the clock at K 3,
    a measured tail of 0.29 P poked each block, and the frame's start moved back by ENTRY (150,000, 250,000, 330,000
    cycles of stock work before ours). Each block: our part's end (OURS_END - MARK0) must stay at or before
    P - TAIL, where the stock's tail would run out of frame. With guard.BUDGET on and off."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.spall import bench as SB            # noqa: PLC0415
    from dnfw.contour import bench as CB          # noqa: PLC0415
    P, K, TAILP = 666_667, 3, 193_333
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    nb, jump = 60, 30
    machines_ = {"SPALL": (lambda kn, b: sp_frame(sound, machines, {0: (kn, 48.0)}, trig=(0,) if b == 1 else ()),
                           SB.panel_knobs(), _spl_heavy()),
                 "CONTOUR": (lambda kn, b: ct_frame(sound, machines, {0: (kn, 48.0)}, trig=(0,) if b == 1 else ()),
                             CB.panel_knobs(), _ctr_heavy())}
    # (REVIEW-v0.57 T-B1: more of the machines with no deadline of their own: STRATA, its default and every
    # density/size/blur/ring knob up; ORGAN, a held preset and every control up)
    from dnfw.strata import bench as STB           # noqa: PLC0415
    from dnfw.organ import live as OLf             # noqa: PLC0415
    import importlib.util                          # noqa: PLC0415
    _spec = importlib.util.spec_from_file_location("organ_ref", ROOT / "scripts" / "organ_ref.py")
    _OR = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_OR)
    org_light = {c: int(v) for c, v in zip(OLf.CONTROLS, _OR.CASES["INFINITE"][0])}
    org_heavy = {c: (127 if c[0] == "R" and c[1:].isdigit() else v) for c, v in org_light.items()}   # every rank drawn
    machines_["STRATA"] = (lambda kn, b: st_frame(sound, machines, {0: (kn, 48.0)}, trig=(0,) if b == 1 else ()),
                           STB.panel_knobs(), STB.panel_knobs(SIZE=127, DENS=127, MRPH=127, BLUR=127, RING=127, TURB=127))
    machines_["ORGAN"] = (lambda kn, b: og_frame(sound, machines, {0: (kn, 48.0)}, trig=(0,) if b == 1 else ()),
                          org_light, org_heavy)
    out, checks = {}, {}
    for name, (mk, light, heavy) in machines_.items():
        # (E: the entry from block 20 on; the note is struck at 150,000 so it starts, then the stock side grows to E, then
        # the knobs jump at block 30: E near HARD less the light voice is the case that tests the last resort)
        for E in (150_000, 250_000, 300_000, 310_000, 320_000, 330_000):
            b_now = {"b": 0}
            ends = []

            def clock(r, E=E):
                base = (b_now["b"] + 1) * P
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

            def at_perc(r, E=E):
                if b_now["b"] > 0:
                    ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
                m2.poke(r.state, G.TAIL, TAILP)
                base = (b_now["b"] + 1) * P
                e_now = E if b_now["b"] >= 20 else min(E, 150_000)
                m2.poke(r.state, G.MARK0, (base - e_now) & 0xFFFFFFFF)
                m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
                m2.poke(r.state, sets, SMg.SETS_MAGIC)
                m2.poke(r.state, sets + 4, 0)            # SAFE
            hooks = {dsp.PERC_SW: at_perc}
            hooks.update({s_: clock for s_ in sites})

            def fb(b, mk=mk, light=light, heavy=heavy):
                b_now["b"] = b
                return mk(heavy if b >= jump else light, b)
            rr = run_blocks(init, fb, nb, extra_hooks=hooks)
            rr.pop("state", None)
            heard = sum(1 for b in range(nb) if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b]
                        and V.peak(rr["fsc"][b][0]["out"]) > 1e-5)
            worst = max(ends) if ends else None
            key = f"{name} ENTRY {E}"
            # (REVIEW-v0.57 T-B1: at the lowest entry the voice must sound, so a voice silent throughout cannot pass)
            ok = bool(rr["ok"] and worst is not None and worst <= P - TAILP and (E > 150_000 or heard >= nb - 5))
            out[key] = {"ok": ok, "worst_end": worst, "limit": P - TAILP, "heard_blocks": heard, "ends_after_jump": ends[jump - 2:jump + 6]}
            checks[f"{key}{' (BUDGET)' if G.BUDGET else ''}: our part ends by P - TAIL on every block (worst {worst})"] = ok
            print(f"    f23 {key}: worst end {worst} (limit {P - TAILP}), heard {heard}/{nb}, ends at the jump {out[key]['ends_after_jump']}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_f30(init, sound, machines) -> dict:
    """stabilization (the Stability Auditor's F30, report 11, 2026-12-12): every FASCIA audition patch alone on track 0,
    struck at block 1 and held F30_NB (16) blocks, the frame's start moved back by ENTRY from the first block (F30_E:
    100,000, 150,000, 200,000, 250,000 cycles of stock work before ours), the clock at K F30_K (1.3, 2), a measured tail
    of F30_TAIL (344,000, the units' FUNC lines) poked each block. Each block our part's end (OURS_END - MARK0) must stay
    at or before P - TAIL; the blocks heard are reported (a patch not admitted at an entry is no failure, an overrun is).
    F30_ONLY limits the patches (comma-separated names)."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P = 666_667
    TAILP = int(os.environ.get("F30_TAIL", 344_000))
    nb = int(os.environ.get("F30_NB", 16))
    Es = tuple(int(x) for x in os.environ.get("F30_E", "100000,150000,200000,250000").split(","))
    Ks = tuple(float(x) for x in os.environ.get("F30_K", "1.3,2").split(","))
    pats = fsc_audition()
    names = os.environ["F30_ONLY"].split(",") if os.environ.get("F30_ONLY") else list(pats)
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    out, checks = {}, {}
    for name in names:
        panel = pats[name][0]
        for K in Ks:
            row_txt = []
            for E in Es:
                b_now = {"b": 0}
                ends = []

                def clock(r, K=K):
                    base = (b_now["b"] + 1) * P
                    r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

                def at_perc(r, K=K, E=E):
                    if b_now["b"] > 0:
                        ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
                    m2.poke(r.state, G.TAIL, TAILP)
                    base = (b_now["b"] + 1) * P
                    m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
                    m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
                    m2.poke(r.state, sets, SMg.SETS_MAGIC)
                    m2.poke(r.state, sets + 4, 0)            # SAFE
                hooks = {dsp.PERC_SW: at_perc}
                hooks.update({s_: clock for s_ in sites})

                def fb(b, panel=panel):
                    b_now["b"] = b
                    return fsc_frame(sound, machines, {0: (panel, 60.0, 1.0)}, trig=(0,) if b == 1 else ())
                rr = run_blocks(init, fb, nb, extra_hooks=hooks)
                rr.pop("state", None)
                row = "".join("x" if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-5
                              else "." for b in range(nb))
                worst = max(ends) if ends else None
                ok = bool(rr["ok"] and worst is not None and worst <= P - TAILP)
                key = f"{name} K {K} ENTRY {E}"
                out[key] = {"ok": ok, "worst_end": worst, "limit": P - TAILP, "row": row}
                checks[f"{key}: our part ends by P - TAIL on every block (worst {worst})"] = ok
                row_txt.append(f"E{E // 1000}K {row} {worst}")
            print(f"    f30 {name} K {K}: " + " | ".join(row_txt) + f" (limit {P - TAILP})", flush=True)
    bad = [k for k, v in checks.items() if not v]
    for k in bad:
        print(f"  FAIL  {k}", flush=True)
    return {"ok": not bad, "checks": checks, "numbers": out}


def step_stages(init, sound, machines) -> dict:
    """a probe (2026-12-12, the walk's fixed cost): the instruction count at each of our routines' entries, per block,
    on an idle frame (every track FM Tone) and with STG_MACH's voice on track 0 (fascia: the vibraphone)."""
    names = [n for n in dir(dsp) if n.endswith("_SW") and isinstance(getattr(dsp, n), int)]
    out = {}
    for label, fb in (("idle", lambda b: fsc_frame(sound, machines, {}, trig=())),
                      ("FASCIA vib", lambda b: fsc_frame(sound, machines, {0: (fsc_audition()["03_vibraphone"][0], 60.0, 1.0)},
                                                        trig=(0,) if b == 1 else ()))):
        seen = []
        hooks = {}
        for n in names:
            a = getattr(dsp, n)
            hooks[a] = (lambda r, n=n: seen.append((n, getattr(r, "steps_n", 0))))
        rr = run_blocks(init, fb, 6, extra_hooks=hooks)
        print(f"    stages {label}: total instructions {rr.get('instructions')}", flush=True)
        # the last block's entries
        last = seen[-40:]
        for n, st in last:
            print(f"      {n} at {st}", flush=True)
        out[label] = last
    return {"ok": True, "checks": {"probe": True}, "numbers": out}


def step_csingle(init, sound, machines) -> dict:
    """the owner (2026-12-12, on his unit): CONTOUR with FDBK above 2 starts its note almost a second late, and around
    5 or 6 not at all, alone (one note). CONTOUR on track 0, struck at block 2 and held to the end, C4 (CS_NOTE),
    FM CS_FM; per FDBK (CS_FDBK, default 0,2,3,5,6,10): the first block heard after the strike, the blocks heard, the
    skips; K CS_K (1), TAIL CS_TAIL (328,000), ENTRY CS_E (183,000), GUARD CS_MODE (0 SAFE). A diagnosis: reported,
    judged only on every block returning and every buffer finite."""
    import math                                  # noqa: PLC0415
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.contour import bench as CB         # noqa: PLC0415
    P = 666_667
    K = float(os.environ.get("CS_K", 1))
    TAILP = int(os.environ.get("CS_TAIL", 328_000))
    E = int(os.environ.get("CS_E", 183_000))
    mode = int(os.environ.get("CS_MODE", 0))
    note = float(os.environ.get("CS_NOTE", 60))
    fm = int(os.environ.get("CS_FM", 8))
    nb = int(os.environ.get("CS_NB", 120))
    fdbks = tuple(int(x) for x in os.environ.get("CS_FDBK", "0,2,3,5,6,10").split(","))
    idle = tuple(int(x) for x in os.environ["CS_IDLE"].split(",")) if os.environ.get("CS_IDLE") else ()   # machine types on tracks 1.., never struck
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    out, ok_all = {}, True
    for fd in fdbks:
        ck = CB.panel_knobs(FDBK=fd, FM=fm)
        b_now = {"b": 0}
        ends = []

        def frame(b):
            f = base_frame(sound, machines, t0=CTP.TYPE, trigger=False,
                           others={1 + i: ty for i, ty in enumerate(idle)})
            f.header(FR.MACHINE, 0, CTP.TYPE)
            for i, ty in enumerate(idle):
                f.header(FR.MACHINE, 1 + i, ty)
            for w, c_ in zip(CB.knobs_words(ck), CB.DM.CONTROLS):
                f.param(0, CB.DM.SLOTS[c_][1], w)
            f.header(FR.NOTE, 0, FB.note_word(note))
            f.header(FSP.VEL_OFFSET, 0, 127 << 8)
            if b == 2:
                f.trigger(0, masks=(34,))
            return f.to_bytes()

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            if b_now["b"] > 0:
                ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, mode)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return frame(b)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        st = rr.get("state")
        heard = [max(abs(x) for x in blk[0]) > 1e-4 for blk in rr.get("buffers", [])]
        fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for x in blk[0])
        first = next((b for b in range(2, len(heard)) if heard[b]), None)
        row = "".join("x" if h else "." for h in heard)
        skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
        ok_all = ok_all and bool(rr["ok"] and fin)
        out[f"FDBK {fd}"] = {"first_heard": first, "heard": sum(heard), "skips": skips,
                             "worst_end": max(ends) if ends else None, "row": row}
        print(f"    csingle FDBK {fd}: first heard {first}, heard {sum(heard)}/{nb}, skips {skips}, worst end "
              f"{max(ends) if ends else None} (P - TAIL {P - TAILP})\n      {row}", flush=True)
    return {"ok": ok_all, "checks": {"every block returns, every buffer finite": ok_all}, "numbers": out}


def step_fretrig(init, sound, machines) -> dict:
    """2026-12-17 (the Stability Auditor's report 34: F79's record on the right block, F83's raise gone for FASCIA): the
    vibraphone at VOICES 1, a note every 16 blocks, 80 blocks, at the owner's unit's figures (K 1.28, TAIL 348,000):
    ENTRY 166,000, then 180,000 from block 30 (before the fix the line went silent at the first retrigger there, where
    it fits). fsingle's checks: every note starts (no cut piece), our part ends by P - TAIL"""
    res = {}
    # (2026-12-17, the auditor's F84: the same line on GUARD OFF, which must start every note SAFE starts)
    for mode in ("0", "2"):
        env = {"FS_K": "1.28", "FS_TAIL": "348000", "FS_PATCH": "03_vibraphone", "FS_EVERY": "16", "FS_NB": "80",
               "FS_E": "166000", "FS_RISE": "30:180000", "FS_ALL_TO": "200000", "FS_MODE": mode}
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            r = step_fsingle(init, sound, machines)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        res[mode] = r
    if not isinstance(res["0"], dict):
        return res["0"]
    out = dict(res["0"])
    out["ok"] = bool(res["0"].get("ok")) and bool(res["2"].get("ok"))
    out["numbers"] = {"SAFE": res["0"].get("numbers"), "OFF": res["2"].get("numbers")}
    for key in ("checks",):
        if key in res["0"] and key in res["2"]:
            out[key] = {**{f"SAFE: {k}": v for k, v in res["0"][key].items()},
                        **{f"OFF: {k}": v for k, v in res["2"][key].items()}}
    return out


PAIR_PAUSES = True   # fsingle's pair: a pause per snare strike allowed (perf/fascia-lean, 2026-12-17); False: one lag only


def step_dspid(init, sound, machines) -> dict:
    """2026-12-20 (FASCIA silent after an update until a power cycle): link.c asks the DSP, at power-on, for the sums of
    the build's identity (dsp.DSP_ID_DDR, 8 words this image loads; CMD_VERIFY) and compares them with the ones the build
    gave it (cpage's WR_DSP_ID_A/B = dsp.dsp_id_sums). Here: the command as the ColdFire sends it, on this image: the
    answer carries the command's sequence and exactly those sums. Control: the identity's words as another firmware's DDR
    would hold them (one word changed): the sums differ (link.c then puts up POWER OFF AND ON)."""
    if not getattr(dsp, "DSP_ID", False):
        print("    dspid: DSP_ID off: nothing to check", flush=True)
        return {"ok": True, "checks": {"DSP_ID off": True}}
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    want = dsp.dsp_id_sums()

    def run(spoil):
        cur = {"b": 0}

        def at_dispatch(r):
            if cur["b"] == 1:                    # the identity as the image loads it (the harness's test pool wrote over
                for k, w in enumerate(dsp.dsp_id_words()):   # the directory page; test_waverider_dsp checks the image holds it)
                    m2.poke(r.state, dsp.DSP_ID_DDR + 4 * k, w)
                if spoil == "bufs":              # (the auditor's F103) every half of BOUNCE's buffer directory written,
                    for k in range(SM.BUF_HALVES * SM.BUF_ENTRY // 4):   # as takes and ARM write them: not the identity
                        m2.poke(r.state, dsp.SMP_POOL_DDR + SM.BUF_DIR + 4 * k, 0x5A5A0000 + k)
                elif spoil:
                    m2.poke(r.state, dsp.DSP_ID_DDR + 12, 0x12345678)
                for k, w in enumerate((0x4D21, SM.CMD_VERIFY, dsp.DSP_ID_OFF // 4, 8, 0, 0)):
                    m2.poke(r.state, cmd_at + 4 * k, w)
            cur["b"] += 1
        rr = run_blocks(init, lambda b: fsc_frame(sound, machines, {}, trig=()), 12, extra_hooks={m3.DISPATCH: at_dispatch})
        if not rr["ok"]:
            return rr["ok"], None
        st = rr["state"].state
        for page in SM.REPLY_PAGES:
            h = []
            for k in range(8):
                w = m2.word(st, page + SM.REPLY_TAIL + 4 * k) or 0
                h += [w & 0xFFFF, w >> 16]
            if h[14] == 0x4D21:
                return True, (h[10] | h[11] << 16, h[12] | h[13] << 16)
        return True, None
    ok_a, got = run(False)
    ok_b, got_b = run(True)
    ok_c, got_c = run("bufs")
    print(f"    dspid: want {want[0]:#x} {want[1]:#x}; this image {got and tuple(hex(v) for v in got)}; "
          f"another's words {got_b and tuple(hex(v) for v in got_b)}", flush=True)
    checks = {
        "every block returns": ok_a and ok_b,
        "this image: the DSP answers the command with the build's sums": got == want,
        "control: the identity's words another firmware's: the DSP answers, with other sums": got_b is not None and got_b != want,
        "every buffer-directory half written first (takes, ARM): still the build's sums": ok_c and got_c == want,
    }
    return {"ok": all(checks.values()), "checks": checks}


def warm_unloaded() -> list[tuple[int, int]]:
    """(warmflash) every byte span of RIFT's DSP objects' reviewed footprint (docs/memmap-footprint.json) that the
    image does not load (dsp.spans, l2_spans, ddr_spans): what a warm restart leaves as the firmware before wrote it.
    L1 spans that more than one object lists (the frame and stock's own words, written each block) are left out."""
    import json as _j                            # noqa: PLC0415
    import sharc_memmap as MM_                   # noqa: PLC0415
    fp = _j.loads((ROOT / "docs/memmap-footprint.json").read_text())["spans"]
    loaded = []
    for fn in (dsp.spans, dsp.l2_spans, dsp.ddr_spans):
        for _, at, pl in fn():
            loaded.append((MM_.norm(at), MM_.norm(at + len(pl) - 4) + 4))
    l1_count: dict = {}
    for sp in fp.values():
        for lo, hi in sp:
            if int(lo, 16) < 0x400000:
                l1_count[(lo, hi)] = l1_count.get((lo, hi), 0) + 1
    import os as _o                              # noqa: PLC0415
    only_obj = set(filter(None, _o.environ.get("WARM_OBJ", "").split(",")))
    only_sp = set(filter(None, _o.environ.get("WARM_SPACE", "").split(",")))   # L1, L2, DDR (the link's tables apart)

    def space(a):
        return "L1" if a < 0x400000 else "L2" if 0x20000000 <= a < 0x20200000 else "DDR"
    out = []
    for obj, sp in fp.items():
        if only_obj and obj not in only_obj:
            continue
        for lo, hi in sp:
            if int(lo, 16) < 0x400000 and l1_count[(lo, hi)] > 1:
                continue
            if only_sp and space(int(lo, 16)) not in only_sp:
                continue
            if dsp.LINK_TABLES_DDR <= int(lo, 16) < dsp.LINK_TABLES_DDR + len(dsp.link_tables()):
                continue                         # the link's tables: filled apart (WARM_LINK)
            segs = [(int(lo, 16), int(hi, 16))]
            for a, b in loaded:
                nxt = []
                for x, y in segs:
                    if b <= x or a >= y:
                        nxt.append((x, y))
                        continue
                    if x < a:
                        nxt.append((x, a))
                    if b < y:
                        nxt.append((b, y))
                segs = nxt
            out += segs
    # words stock also owns (docs/memmap.json's shared list with "stock" among the owners): stock's own boot writes
    # them on the unit, and the snapshot holds stock's init of them: not stale
    sh = [(int(e["lo"], 16), int(e["hi"], 16)) for e in _j.loads((ROOT / "docs/memmap.json").read_text())["shared"]
          if "stock" in e.get("owners", ())]
    cut = []
    for x, y in out:
        segs = [(x, y)]
        for a, b in sh:
            nxt = []
            for u, v in segs:
                if b <= u or a >= v:
                    nxt.append((u, v))
                    continue
                if u < a:
                    nxt.append((u, a))
                if b < v:
                    nxt.append((b, v))
            segs = nxt
        cut += segs
    out = sorted(set(cut))
    # L1 is the DSP's own SRAM: every block the boot stream loads (stock's sections and ours, zero blocks included) is
    # written again at the restart; only L1 words outside all of them keep what the firmware before left
    from dnfw.image import bootstream as _bs     # noqa: PLC0415
    regs = []
    for at, data in _bs.load_regions((OUT / "m5_section7_waverider.bin").read_bytes()):
        a0 = at - MM_.ALIAS if MM_.ALIAS <= at < MM_.ALIAS + 0x400000 else at
        n0 = MM_.norm(a0)
        if n0 is not None and n0 < 0x400000:
            regs.append((n0, n0 + (len(data) if n0 == a0 else 4 * len(data) // 4)))
    cut = []
    for x, y in out:
        if x >= 0x400000:
            cut.append((x, y))
            continue
        segs = [(x, y)]
        for a, b in regs:
            nxt = []
            for u, v in segs:
                if b <= u or a >= v:
                    nxt.append((u, v))
                    continue
                if u < a:
                    nxt.append((u, a))
                if b < v:
                    nxt.append((b, v))
            segs = nxt
        cut += segs
    out = sorted(set(cut))
    if _o.environ.get("WARM_IDX"):               # a slice of the spans (bisecting)
        a_, b_ = (int(v) for v in _o.environ["WARM_IDX"].split(":"))
        out = out[a_:b_]
        print(f"    warmflash spans {a_}:{b_}: {[(hex(x), hex(y)) for x, y in out][:12]}", flush=True)
    return out


def step_warmflash(init, sound, machines) -> dict:
    """2026-12-20 (the owner's unit, 0.62-t4; "since the beginning", almost every build): FASCIA silent right after a
    firmware update, fine after a power cycle. The update ends in a warm restart: the DSP's image is loaded again, but
    every word of ours it does not load keeps what the firmware before left (DDR, L2, our L1 state), READY's magic
    included, until the ColdFire's link sends this firmware's tables (seconds later). Here: before block 0, every such
    word (warm_unloaded) filled with WARM_FILL (rand: a seeded pattern of floats and integers; nan; ones; or a dump
    file), the link's tables overwritten the same way and READY holding the magic; the link as link.c sends it
    (LINK_UNREADY): READY zeroed at block 8, this firmware's tables at 12, the magic at 16. FASCIA's default sound (the
    vibraphone) on track 0, struck at blocks 2 (stale tables: anything, but finite), 24, 40 and 64. Checks: every block
    returns; every buffer finite; the notes from 24 on heard, and equal to the control's (the same run from clean
    memory) sample for sample."""
    import random as _r                          # noqa: PLC0415
    import os as _os                             # noqa: PLC0415
    spans = warm_unloaded()
    shipped = dsp.link_tables()
    nwords = sum((y - x) // 4 for x, y in spans)
    mode = _os.environ.get("WARM_FILL", "rand")
    rng = _r.Random(20261220)

    def fillv(a):
        if mode == "nan":
            return 0x7FC00000
        if mode == "ones":
            return 0x3F800000
        k = rng.random()
        return (struct.unpack("<I", struct.pack("<f", rng.uniform(-2.0, 2.0)))[0] if k < 0.5 else
                rng.randrange(0, 64) if k < 0.8 else rng.getrandbits(32))
    vib = (fsc_audition()["03_vibraphone"][0], 60.0, 1.0)
    nb, strikes = 80, tuple(int(v) for v in _os.environ.get("WARM_STRIKES", "24,40,64").split(","))
    T_UNREADY, T_TABLES, T_READY = 8, 12, 16

    def run(stale):
        b_now = {"b": 0}

        def at_perc(r):
            b = b_now["b"]
            if not stale:                          # the control: a cold start (READY zero until the link sets it)
                if b == 0 and not b_now.get("c0"):
                    b_now["c0"] = True
                    m2.poke(r.state, dsp.LINK_READY_DDR, 0)
                elif b == T_READY and not b_now.get("cR"):
                    b_now["cR"] = True
                    m2.poke(r.state, dsp.LINK_READY_DDR, SM.TABLE_MAGIC)
                return
            if b == 0 and not b_now.get("done0"):
                b_now["done0"] = True
                for x, y in spans:
                    for a in range(x, y, 4):
                        m2.poke(r.state, a, fillv(a))
                if _os.environ.get("WARM_LINK", "1") == "1":
                    for k in range(0, len(shipped), 4):
                        m2.poke(r.state, dsp.LINK_TABLES_DDR + k, fillv(k))
                m2.poke(r.state, dsp.LINK_READY_DDR, SM.TABLE_MAGIC)
            elif b == T_UNREADY and not b_now.get("doneU"):
                b_now["doneU"] = True
                for k in range(0, 512, 4):
                    m2.poke(r.state, dsp.LINK_READY_DDR + k, 0)
            elif b == T_TABLES and not b_now.get("doneT"):
                b_now["doneT"] = True
                for k in range(0, len(shipped), 4):
                    m2.poke(r.state, dsp.LINK_TABLES_DDR + k, struct.unpack_from("<I", shipped, k)[0])
                m2.poke(r.state, dsp.LINK_READY_DDR, 0)
            elif b == T_READY and not b_now.get("doneR"):
                b_now["doneR"] = True
                m2.poke(r.state, dsp.LINK_READY_DDR, SM.TABLE_MAGIC)

        def fb(b):
            b_now["b"] = b
            return fsc_frame(sound, machines, {0: vib}, trig=(0,) if b in strikes else ())
        rr = run_blocks(init, fb, nb, extra_hooks={dsp.PERC_SW: at_perc})
        if not rr["ok"]:
            print(f"    warmflash ({'stale' if stale else 'control'}): stopped: blocks {rr.get('blocks')}, halt {str(rr.get('halt'))[:300]}", flush=True)
        out0 = [list(blk[0]) for blk in rr["buffers"]] if rr.get("buffers") else []
        fin = all(all(x == x and abs(x) < 1e30 for x in blk[t]) for blk in rr.get("buffers", []) for t in range(len(blk)))
        return rr["ok"], out0, fin
    ok_s, o_s, fin_s = run(True)
    ok_c, o_c, fin_c = run(False) if _os.environ.get("WARM_NOCTRL") != "1" else (ok_s, o_s, fin_s)

    def pk(o, b):
        return max((abs(x) for x in o[b]), default=0.0) if b < len(o) else 0.0
    heard_s = [max(pk(o_s, b) for b in range(s_, min(s_ + 4, nb))) for s_ in strikes]
    heard_c = [max(pk(o_c, b) for b in range(s_, min(s_ + 4, nb))) for s_ in strikes]
    first_diff = next((b for b in range(T_READY, min(len(o_s), len(o_c))) if o_s[b] != o_c[b]), None)
    print(f"    warmflash ({mode}, {nwords} words stale): peaks after each strike {[f'{h:.3g}' for h in heard_s]}; "
          f"control {[f'{h:.3g}' for h in heard_c]}; first block from 24 unlike the control: {first_diff}", flush=True)
    checks = {
        "every block returns (both runs)": ok_s and ok_c,
        "every track buffer finite (both runs)": fin_s and fin_c,
        "control: every note heard": all(h > 1e-4 for h in heard_c),
        "after the link's tables: every note heard": all(h > 1e-4 for h in heard_s),
        "after the link's tables: track 0 equals the control's from block 24, sample for sample": first_diff is None,
    }
    return {"ok": all(checks.values()), "checks": checks, "heard": heard_s, "heard_control": heard_c,
            "first_diff": first_diff, "stale_words": nwords}


def step_l2stale(init, sound, machines) -> dict:
    """0.62-t1 LEAN (a tester's unit, 2026-12-18): FASCIA silent while every other machine plays. fascia.program's L2_TABLES
    copies FASCIA's tables and the walk's sine from DDR into L2 once, on the first block READY holds TABLE_MAGIC, and never
    again. On a warm restart READY's magic is still in DDR from the firmware before, so that first copy is taken from what
    that firmware left (the sine was not over the link before v0.57: here, zeros), before this firmware's link sends its
    own. Cold start (the snapshot's image: the L2 flag zero), READY set, the sine's DDR words zeroed until block 4 and
    right from then (a warm restart); at block 40 the L2 copy's sine zeroed (anything overwriting the copy); a
    vibraphone on track 0 struck at blocks 30, 36 and 66. Each note must be heard (a block with a sample over 1e-4 within
    its first three blocks): fascia.program.L2_REFRESH copies the whole table again within 21 blocks. On 0.62-t1's copy
    once, no note is heard. Control: the sine right from the start, nothing overwritten (every note heard)."""
    from dnfw.shft import live as SL_
    from dnfw.fascia import program as FPg
    _, at = SL_.tables_bytes()
    sin_ddr = dsp.SHFT_TABLES_DDR + at["sin"]
    shipped = dsp.link_tables()
    off = sin_ddr - dsp.LINK_TABLES_DDR
    good = [struct.unpack_from("<I", shipped, off + 4 * k)[0] for k in range(FPg.SIN_WORDS)]
    vib = (fsc_audition()["03_vibraphone"][0], 67.0, 1.0)
    nb, strikes = 72, (30, 36, 66)
    l2_sin = FPg.layout().sin if hasattr(FPg.layout(), "sin") else dsp.FSC_TABLES_L2 + 4 * FPg.TABLE_WORDS

    def run(stale):
        b_now = {"b": 0}

        def at_perc(r):
            b = b_now["b"]
            if stale and b == 0:
                for k in range(FPg.SIN_WORDS):
                    m2.poke(r.state, sin_ddr + 4 * k, 0)
            elif stale and b == 4:
                for k in range(FPg.SIN_WORDS):
                    m2.poke(r.state, sin_ddr + 4 * k, good[k])
            elif stale and b == 40:
                for k in range(FPg.SIN_WORDS):
                    m2.poke(r.state, l2_sin + 4 * k, 0)

        def fb(b):
            b_now["b"] = b
            return fsc_frame(sound, machines, {0: vib}, trig=(0,) if b in strikes else ())
        rr = run_blocks(init, fb, nb, extra_hooks={dsp.PERC_SW: at_perc})
        f_ = rr.get("fsc", [])

        def pk(b):
            return V.peak(list(f_[b][0]["out"])) if b < len(f_) and 0 in f_[b] and f_[b][0]["out"] else 0.0
        heard = [any(pk(b) > 1e-4 for b in range(s_, min(s_ + 3, nb))) for s_ in strikes]
        flag = m2.word(rr["state"].state, FPg.l2_tables_flag()) if rr.get("state") is not None else None
        return rr["ok"], heard, flag
    ok_s, heard_s, flag_s = run(True)
    ok_c, heard_c, flag_c = run(False)
    print(f"    l2stale: stale sine until block 4: heard {heard_s} (flag {flag_s}); control: heard {heard_c}", flush=True)
    checks = {
        "every block returns": ok_s and ok_c,
        "control: every note heard (the sine right from the start)": all(heard_c),
        "every note heard though the first walk saw a stale sine (a warm restart from older firmware) and the copy was overwritten at block 40": all(heard_s),
    }
    return {"ok": all(checks.values()), "checks": checks, "heard": heard_s, "heard_control": heard_c}



def _fcut_scene(init, sound, machines, patches, entry, nb, k=1.28, tailp=348_000, kdrop=None, gmode=0, solo=-1) -> dict:
    """(fcut) the auditor's audit_strikecut scene (report 42): len(patches) FASCIA tracks struck together on block 2 at
    the unit's figures; per slot the first block heard and the peaks of its first 3 heard blocks"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P = 666_667
    pats = fsc_audition()
    n = len(patches)
    tracks = {t: (pats[patches[t]][0], 48 + (t * 5) % 24, 0.9) for t in range(n)}
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia")) | set(_after_emuclk("smear"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    b_now = {"b": 0}

    def k_now():
        return kdrop[1] if kdrop and b_now["b"] >= kdrop[0] else k

    def clock(r):
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b_now["b"] + 1) * P + k_now() * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        base = (b_now["b"] + 1) * P
        m2.poke(r.state, G.TAIL, tailp)
        m2.poke(r.state, G.MARK0, (base - entry) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + k_now() * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, gmode)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})

    def fb(b):
        b_now["b"] = b
        trig = ((solo,) if solo >= 0 else tuple(range(n))) if b == 2 else ()
        return fsc_frame(sound, machines, tracks, trig=trig)
    st_, first, peaks, ok = init, {}, {t: [] for t in range(n)}, True
    for b in range(nb):
        rr = run_blocks(st_, lambda _b, b=b: fb(b), 1, extra_hooks=hooks)
        if not rr["ok"]:
            ok = False
            break
        st_ = rr["state"]
        blk = rr["fsc"][0] if rr.get("fsc") else {}
        for t in range(n):
            if t in blk and V.peak(blk[t]["out"]) > 1e-6:
                first.setdefault(t, b)
                if len(peaks[t]) < 3:
                    peaks[t].append(round(float(V.peak(blk[t]["out"])), 5))
    return {"ok": ok, "first": first, "peaks": peaks, "drops": m2.word(st_.state, G.DROPS), "kills": m2.word(st_.state, G.KILLS)}


def step_fcut(init, sound, machines) -> dict:
    """the Stability Auditor's F93 (report 42, 2026-12-19): a FASCIA strike the deadline meets on its strike block.
    (a) SAFE, K 1.28, TAIL 348,000, ENTRY 60,000: a vibraphone and snare wires struck together; the snare's strike is
    let in and cut. Every slot is heard by block 4 (the strike block + 2), and the snare's first heard peak is its
    strike's (its solo run's, ENTRY 0, within 1 %): struck again whole (fascia.program.STRIKE_AGAIN), not the
    attack-less rest (0.28 of 0.52) or silence (the tip before: never heard).
    (b) one snare at ENTRY 120,000 (its strike cannot fit), the clock at K 1.0 from block 14: nothing of it heard
    after block 8 (the tip before: a fading-in piece at block 137; STRIKE_LATE drops it, DROPS counted)"""
    pair = ("03_vibraphone", "20_snare_wires")
    solo = _fcut_scene(init, sound, machines, pair, 0, 6, solo=1)
    a = _fcut_scene(init, sound, machines, pair, 60_000, 10)
    ref = solo["peaks"][1][0] if solo["peaks"][1] else 0.0
    got = a["peaks"][1][0] if a["peaks"][1] else 0.0
    print(f"    fcut pair: first heard {a['first']} peaks {a['peaks']} KILLS {a['kills']}; snare alone {solo['peaks'][1]}", flush=True)
    nb_g = int(os.environ.get("FCUT_NB", 150))
    g = _fcut_scene(init, sound, machines, ("20_snare_wires",), 120_000, nb_g, kdrop=(14, 1.0))
    print(f"    fcut ghost: first heard {g['first']} peaks {g['peaks']} KILLS {g['kills']} DROPS {g['drops']} ({nb_g} blocks)", flush=True)
    checks = {
        "ran": solo["ok"] and a["ok"] and g["ok"],
        "pair: both heard by block 4": all(a["first"].get(t, 99) <= 4 for t in range(2)),
        "pair: the snare's first block is its whole strike": ref > 0 and abs(got - ref) <= 0.01 * ref,
        "ghost: nothing heard after block 8": all(b_ <= 8 for b_ in g["first"].values()),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"snare_ref": ref, "snare_got": got, "ghost_first": g["first"].get(0, -1), "ghost_drops": g["drops"]}}


def step_orgl2(init, sound, machines) -> dict:
    """0.62-t24 (organ.machines.PIPES_L2; the owner's yes of 2026-12-31, "as long as we can try to make sure the silent issue doesnt happen"): ORGAN's
    pipes read an L2 copy of their tables once it is whole. An ORGAN note on track 0 (struck at 280, 530 and 548), one on track 1 held from before the
    restart (never struck) and one on track 2 struck at 2 from the stale tables (anything, but finite: a voice's pipes start where its own noise left off, so
    its later notes are other draws and are not compared). A warm restart at its worst: every word of ours the image does not load is stale, READY's magic is there from block 0 over the
    firmware before's tables (rand: garbage; other: this build's tables 0x400 bytes off, as another firmware lays them), long enough for a WHOLE stale copy
    (244 blocks); then the link as link.c sends it: READY zero at 264, the tables at 268, the magic at 272. At 540, under the sounding note, READY goes
    away (in the cold start too: ORGAN rests without it, L2 or not) and the copy is NaN in the same block; back at 544: every RIFT machine rests from READY's loss to its next
    strike; the note at 548, the copy still bad, plays from the link's words. Checks: finite everywhere; tracks 0 and 1 are the cold start's on every block, sample for sample;
    the stale copy was whole, was dropped at 264, was whole again before 530 and dropped at 540.
    Control: a whole copy made garbage at 256 under a note is heard (the scene sees a bad copy), and is the tables again 246 blocks later."""
    import random as _r                          # noqa: PLC0415
    from dnfw.organ import machines as OM, program as OPg   # noqa: PLC0415
    if not OM.PIPES_L2:
        return {"ok": True, "checks": {"PIPES_L2 is off in this build: ORGAN reads DDR as before 0.62-t24, nothing to check here": True}}
    KW, WHOLE = dsp.ORGAN_L2_CTL, dsp.ORGAN_L2_CTL + 4
    n_ = OPg.TABLE_WORDS
    shipped = dsp.link_tables()
    words = struct.unpack(f"<{len(shipped) // 4}I", shipped)
    spans = warm_unloaded()
    at0 = (dsp.ORGAN_TABLES_DDR - dsp.LINK_TABLES_DDR) // 4
    U, T, R, NB, STR = 264, 268, 272, 560, (280, 530, 548)
    panel = {"STOP": 2, "R8": 100, "R4": 80, "R16": 90}

    def junk(rng):
        k = rng.random()
        return struct.unpack("<I", struct.pack("<f", rng.uniform(-2.0, 2.0)))[0] if k < 0.7 else rng.randrange(0, 64)

    def go(nb, strikes, acts, watch):
        """ACTS {block: f(state)} once each before the walk; WATCH: blocks whose WHOLE word is read after them"""
        now, done, seen = {"b": 0}, set(), {}

        def at_perc(r):
            b = now["b"]
            if b in done:
                return
            done.add(b)
            if b - 1 in watch:
                seen[b - 1] = m2.word(r.state, WHOLE)
            if b in acts:
                acts[b](r.state)

        def fb(b):
            now["b"] = b
            return og_frame(sound, machines, {0: (panel, 60.0), 1: (panel, 67.0), 2: (panel, 48.0)}, trig=(0,) if b in strikes else (2,) if b == 2 else ())
        rr = run_blocks(init, fb, nb, extra_hooks={dsp.PERC_SW: at_perc})
        out = [[list(blk[t]) for t in (0, 1, 2)] for blk in rr["buffers"]] if rr.get("buffers") else []
        return rr, out, seen

    def ready(v):
        return lambda st: m2.poke(st, dsp.LINK_READY_DDR, v)

    def tables(st):
        for k, w in enumerate(words):
            m2.poke(st, dsp.LINK_TABLES_DDR + 4 * k, w)

    def fill_copy(st, f):
        for k in range(n_):
            m2.poke(st, dsp.ORGAN_TABLES_L2 + 4 * k, f(k))

    def stale(mode):
        rng = _r.Random(20261231)

        def act(st):
            for x, y in spans:
                for a in range(x, y, 4):
                    m2.poke(st, a, junk(rng))
            for k in range(len(words)):
                m2.poke(st, dsp.LINK_TABLES_DDR + 4 * k, junk(rng) if mode == "rand" else words[(k + 256) % len(words)])
            fill_copy(st, lambda k: 0x7FC00000)
            ready(SM.TABLE_MAGIC)(st)
        return act

    def away(st):
        ready(0)(st)
        fill_copy(st, lambda k: 0x7FC00000)
    checks, bad_at = {}, {}
    rc, cold, seen_c = go(NB, STR, {0: ready(0), R: ready(SM.TABLE_MAGIC), 540: ready(0), 544: ready(SM.TABLE_MAGIC)}, (R - 1, 529))
    pk = lambda o, t, b0: max((abs(x) for b in range(b0, min(b0 + 8, len(o))) for x in o[b][t]), default=0.0)   # noqa: E731
    checks["cold start: every block returns, both notes heard"] = bool(rc["ok"] and len(cold) == NB and pk(cold, 0, 282) > 1e-3 and pk(cold, 0, 532) > 1e-3)
    checks["cold start: the note struck after READY came back is heard"] = pk(cold, 0, 549) > 1e-3
    checks["cold start: no copy before READY, whole before 530"] = seen_c == {R - 1: 0, 529: 1}
    for mode in ("rand", "other"):
        rr, o, seen = go(NB, STR, {0: stale(mode), U: ready(0), T: tables, R: ready(SM.TABLE_MAGIC), 540: away, 544: ready(SM.TABLE_MAGIC)}, (U - 1, U, 529, 540))
        fin = all(x == x and abs(x) < 1e30 for b in o for t in b for x in t)
        bad_at[mode] = next((b for b in range(NB) if b >= len(o) or o[b][:2] != cold[b][:2]), None)
        checks[f"{mode}: every block returns, every sample finite"] = bool(rr["ok"] and len(o) == NB and fin)
        checks[f"{mode}: the stale copy was whole, dropped at {U}, whole again by 529, dropped at 540"] = seen == {U - 1: 1, U: 0, 529: 1, 540: 0}
        checks[f"{mode}: tracks 0 and 1 are the cold start's on every block, sample for sample"] = bad_at[mode] is None
        print(f"    orgl2 {mode}: finite {fin}, whole words {seen}, first block unlike the cold start {bad_at[mode]}", flush=True)
    rng = _r.Random(7)
    same_ = {}

    def look(st):
        same_["n"] = sum(1 for k in range(n_) if m2.word(st, dsp.ORGAN_TABLES_L2 + 4 * k) != words[at0 + k])
    r0, a0, _ = go(262, (250,), {0: ready(SM.TABLE_MAGIC)}, ())
    r1, a1, _ = go(504, (250,), {0: ready(SM.TABLE_MAGIC), 256: lambda st: fill_copy(st, lambda k: junk(rng)), 503: look}, ())
    told = sum(1 for b in range(256, 262) if a0[b][0] != a1[b][0]) if len(a0) == 262 and len(a1) == 504 else 0
    checks["control: garbage in a whole copy is heard (the pipes read it)"] = told >= 4
    checks["control: and the copy is the tables again 247 blocks later"] = bool(r0["ok"] and r1["ok"] and same_.get("n") == 0)
    for k, v in checks.items():
        print(f"    orgl2 {'ok  ' if v else 'FAIL'} {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"told": told, "copy_wrong": same_.get("n")}}


def step_l2unready(init, sound, machines) -> dict:
    """the Stability Auditor's F91 (report 41): the sample machines' L2 copy of the DT2 reader's table
    (sampler.program.tables_l2) is taken once, on the first sample voice rendered with READY's magic. A unit that keeps
    DDR over a restart can show the magic (DN2 mk2 and older RIFT write the same word) before RIFT's tables are sent:
    the copy is then another firmware's words for the session. Here: READY's magic and the reader's table zero from
    block 0 (ONESHOT's kick on track 0 struck at block 2: copies the zeros); the link's protocol as link.c sends it
    with LINK_UNREADY: READY zeroed at block 4, the table right at block 6, the magic at block 8; kicks at 12 and 30.
    Checks: the kicks at 12 (from its second block; its first carries the kick at 2's last output, by construction)
    and 30 are the control's (the same frames and READY's protocol, the table right
    throughout), sample for sample, and the L2 copy is the table at the end. (Without READY_CLEARS: the copy is
    never taken again: both kicks silent.)"""
    n_ = len(SP.tables_bytes()) // 4
    shipped = dsp.link_tables()
    off = dsp.SMP_TABLES_DDR - dsp.LINK_TABLES_DDR
    good = [struct.unpack_from("<I", shipped, off + 4 * k)[0] for k in range(n_)]
    ONE = SM.TYPE_OF["ONESHOT"]
    strikes, nb = (2, 12, 30), 36

    def run(stale):
        b_now = {"b": 0}

        def at_perc(r):
            b = b_now["b"]
            if b == 0:
                m2.poke(r.state, dsp.LINK_READY_DDR, SM.TABLE_MAGIC)
                if stale:
                    for k in range(n_):
                        m2.poke(r.state, dsp.SMP_TABLES_DDR + 4 * k, 0)
            if b == 4:
                m2.poke(r.state, dsp.LINK_READY_DDR, 0)
            if stale and b == 6:
                for k in range(n_):
                    m2.poke(r.state, dsp.SMP_TABLES_DDR + 4 * k, good[k])
            if b == 8:
                m2.poke(r.state, dsp.LINK_READY_DDR, SM.TABLE_MAGIC)

        def fb(b):
            b_now["b"] = b
            return base_frame(sound, machines, t0=ONE, overrides=smp_words(), note=0x3C00, trigger=b in strikes).to_bytes()
        rr = run_blocks(init, fb, nb, extra_hooks={dsp.PERC_SW: at_perc})
        bufs = [list(rr["buffers"][b][0]) for b in range(len(rr["buffers"]))]
        wrong = sum(1 for k in range(n_) if (m2.word(rr["state"].state, dsp.SMP_TABLES_L2 + 4 * k) or 0) != good[k]) if rr.get("state") is not None else -1
        return rr["ok"], bufs, wrong
    ok_c, c, wc = run(False)
    ok_s, s_, ws = run(True)
    same, peaks = {}, {}
    for b0 in (12, 30):
        span = range(b0, min(b0 + 6, nb))
        # (the kick at 12's first block carries the voice's last output from block 3, the kick at 2 heard in the control
        # and the zero table's silence here: 32 samples, under 0.003, by construction; judged from its second block)
        same[b0] = all(c[b] == s_[b] for b in span if b != 12) and max(abs(x - y) for x, y in zip(c[b0], s_[b0])) < 0.003
        if not same[b0]:
            d_ = [(b, sum(1 for x, y in zip(c[b], s_[b]) if x != y), max(abs(x - y) for x, y in zip(c[b], s_[b]))) for b in span]
            print(f"    l2unready kick at {b0}: (block, samples differing, largest) {d_}", flush=True)
        peaks[b0] = (max(abs(x) for b in span for x in c[b]), max(abs(x) for b in span for x in s_[b]))
        print(f"    l2unready kick at {b0}: control peak {peaks[b0][0]:.5f}, here {peaks[b0][1]:.5f}, the same {same[b0]}", flush=True)
    print(f"    l2unready: L2 words wrong at the end {ws} (control {wc}) of {n_}", flush=True)
    checks = {"ran": ok_c and ok_s, "the control sounds": peaks[12][0] > 1e-3 and peaks[30][0] > 1e-3,
              "kick at 12 the control's": same[12], "kick at 30 the control's": same[30], "the L2 copy is the table": ws == 0}
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"wrong": ws, "peaks": {str(k): v for k, v in peaks.items()}}}

def musical_fsingle(rr, bell, strikes, nb, E) -> dict:
    """HEADROOM 1-A on fsingle's plain runs (informational: fsingle's verdict is its own): track 0's DSP output judged
    against the model in a free frame (fsc_live), per intended note (VOICES 1: a note's solo is the reference from its
    strike to the next); prints how many of the intended notes sounded whole"""
    import numpy as np                           # noqa: PLC0415
    import musical_check as MC                   # noqa: PLC0415
    got = fsc_bits(rr, 0)
    dsp_out = np.concatenate([np.array(g, np.uint32).view(np.float32) if g is not None else np.zeros(32, np.float32)
                              for g in got[:nb]]).astype(np.float64)
    ref = np.concatenate(fsc_live(bell[0], {b: (bell[1], bell[2]) for b in strikes}, nb, 0)).astype(np.float64)
    events = []
    for i, b in enumerate(strikes):
        a0, a1 = b * 32, (strikes[i + 1] * 32 if i + 1 < len(strikes) else nb * 32)
        solo = np.zeros_like(ref)
        solo[a0:a1] = ref[a0:a1]
        events.append({"at": a0, "end": a1, "name": f"strike {b}", "solo": solo})
    fails = MC.check(dsp_out, ref, events)
    bad = {f["event"] for f in fails if f["event"]}
    sounded = len(events) - len(bad)
    print(f"    fsingle musical, ENTRY {E}: {sounded} of {len(events)} intended notes sounded whole"
          + (f"; {fails[0]['event']}: {fails[0]['what']} ({fails[0]['detail']})" if fails else ""), flush=True)
    return {"sounded": sounded, "intended": len(events), "failures": [{k: v for k, v in f.items()} for f in fails[:8]]}


def step_fsingle(init, sound, machines) -> dict:
    """v0.58 (a tester's unit, 2026-12-11, #claude-troubleshooting-rift: one FASCIA track, VOICES 1, a note on every
    step; GUARD OFF plays every note clean, SAFE and LOOSE start none): FASCIA's bell on track 0, struck every 8
    blocks, 64 blocks; K 3, a tail of 0.29 P poked, the frame's start moved back by ENTRY (120,000 to 260,000). Per
    entry: the strikes heard (a note sounds within two blocks of its strike) and our part's latest end. With
    guard.BUDGET_STRIKE the strike is tested against HARD; every note must start at the entries where its floor fits
    under HARD, and our part must end by P - TAIL on every block.
    v0.58 (REVIEW-v0.58 T-B1, into the gate): the unit's numbers by default (K 1.3, TAIL 328,000, the tester's FUNC
    photos), the entries round F43's band (60,000 to 160,000): every note starts up to 126,000 (F43: from the second
    note on, none did at 118,000 to 130,000), and again with the slot's first strike a heavy patch (snare wires) and
    the bell after it (REVIEW-v0.58 G-B1: a heavy strike's record refused the light notes after it)."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P, K, TAILP = 666_667, float(os.environ.get("FS_K", 1.3)), int(os.environ.get("FS_TAIL", 328_000))
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    bell = (fsc_audition()[os.environ.get("FS_PATCH", "01_tubular_bell")][0], 60.0, 1.0)
    nb, every = int(os.environ.get("FS_NB", 64)), int(os.environ.get("FS_EVERY", 8))
    mode = int(os.environ.get("FS_MODE", 0))
    entries = tuple(int(x) for x in os.environ["FS_E"].split(",")) if os.environ.get("FS_E") else (60_000, 100_000, 118_000, 126_000, 160_000)
    strikes = [b for b in range(nb) if b % every == 2]
    out, checks = {}, {}
    first = fsc_audition()[os.environ.get("FS_FIRST", "20_snare_wires")][0]
    # (v0.60: 118,700 after a heavy strike started none of seven notes on v0.59: the cut strike's cost refused every
    # bell note after it; guard.FSTRIKE_OWN)
    runs = [(E, False) for E in entries] + ([(E, True) for E in (100_000, 118_000, 118_700, 125_000)] if not os.environ.get("FS_E") else [])
    # (v0.60, REVIEW-v0.60 G-B1 / the auditor's F61: snare wires on every strike at 118,700, where its strike cannot
    # finish in the frame: each note either starts or is silent, never a cut piece; with FSTRIKE_OWN and no
    # guard.STRIKE_SILENT each note was a two-block tick)
    runs += [(118_700, "every")] if not os.environ.get("FS_E") else []
    # (v0.60, REVIEW-v0.60's second pass 2G-B1 and 2T-B1: the same with its continuous controls moving every block, as
    # an LFO does (HARD and TUNE, outside the fingerprint), and with HARD locked differently on alternate strikes; and a
    # vibraphone held on track 1 beside it, every one of its blocks equal to its run alone after the first strike's)
    runs += [(118_700, "lfo"), (118_700, "lock"), (118_700, "pair")] if not os.environ.get("FS_E") else []
    if os.environ.get("FS_HEAVY"):                   # (debug: one heavy run at that entry; FS_KIND every/lfo/lock/pair)
        runs = [(int(os.environ["FS_HEAVY"]), os.environ.get("FS_KIND") or True)]
    for E, heavy in runs:
        b_now = {"b": 0}
        ends = []

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r, E=E):
            if os.environ.get("FS_DEBUG") and b_now["b"] < 20:
                print(f"     b {b_now['b']} KILLS {m2.word(r.state, G.KILLS)} SKIPS {m2.word(r.state, G.SKIPS)}"
                      + (" " + " ".join(f"s{t_}:cut{m2.word(r.state, G.CUTFP + 4 * t_):x}/sfp{m2.word(r.state, G.SFP + 4 * t_):x}/fpw{m2.word(r.state, G.FPW):x}/cost{m2.word(r.state, FSC_L.cost + 4 * t_) & 0xFFFFFF}/whole{m2.word(r.state, FSC_L.cost + G.WHOLE_OFF + 4 * t_) & 0xFFFFFF}"
                                        for t_ in range(16) if m2.word(r.state, G.SFP + 4 * t_)) if os.environ.get("FS_DEBUG2") else ""), flush=True)
            if b_now["b"] > 0:
                ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            sp_ = os.environ.get("FS_SPIKE")       # (debug: "b:E", one busy frame: the stock's part E on block b)
            E_ = int(sp_.split(":")[1]) if sp_ and b_now["b"] == int(sp_.split(":")[0]) else E
            rs_ = os.environ.get("FS_RISE")        # ("b:E", 2026-12-17, F83: ENTRY E from block b on)
            if rs_ and b_now["b"] >= int(rs_.split(":")[0]):
                E_ = int(rs_.split(":")[1])
            m2.poke(r.state, G.MARK0, (base - E_) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, mode)         # SAFE (FS_MODE: 1 LOOSE, 2 OFF)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        vib = (fsc_audition()["03_vibraphone"][0], 67.0, 1.0)

        def fb(b, heavy=heavy, alone=False):
            b_now["b"] = b
            if heavy in ("every", "lfo", "lock", "pair"):
                pt = dict(first)
                if heavy == "lfo":
                    pt["HARD"] = 100 + (b % 16)
                    pt["TUNE"] = 64 + (b % 9)
                elif heavy == "lock":
                    pt["HARD"] = 115 if (b // every) % 2 else 90
                pnl = (pt, 60.0, 1.0)
            else:
                pnl = (first, 60.0, 1.0) if (heavy and b < strikes[1]) else bell
            if heavy == "pair":
                # (REVIEW-v0.61 T-B2: the snare track empties after nb blocks and the run goes 24 more: the paused
                # vibraphone must be heard again)
                tr = {1: vib} if (alone or b >= nb) else {0: pnl, 1: vib}
                return fsc_frame(sound, machines, tr, trig=tuple(x for x in ((0,) if (b in strikes and not alone) else ()) + ((1,) if b == 1 else ())))
            if os.environ.get("FS_MACH") == "STRATA":     # 2026-12-19: STRATA's floor (STRATA_FLOOR_L1), its default panel
                from dnfw.strata import bench as _STB     # noqa: PLC0415
                return st_frame(sound, machines, {0: (_STB.panel_knobs(DETH=127), 48.0)}, trig=(0,) if b in strikes else ())
            return fsc_frame(sound, machines, {0: pnl}, trig=(0,) if b in strikes else ())
        rr = run_blocks(init, fb, nb + (24 if heavy == "pair" else 0), extra_hooks=hooks)
        if not heavy and not os.environ.get("FS_MACH"):
            out[f"musical {E}"] = musical_fsingle(rr, bell, strikes, nb, E)
        pair_bad, lag, back = None, 0, None
        if heavy == "pair":
            ra = run_blocks(init, lambda b: fb(b, alone=True), nb, extra_hooks=hooks)
            def blk(r_, b):
                f_ = r_.get("fsc", [])
                return list(f_[b][1]["out"]) if b < len(f_) and 1 in f_[b] else None
            # (the first strike has no record: struck at the floor and cut, it can leave the vibraphone out once, which
            # then runs that block late (a held voice is paused, not lost). After it, every block must be the run
            # alone's at one lag: never crushed, never a second gap)
            after = [b for b in range(strikes[0] + 3, nb - 2)]
            lag = max((0, 1, 2), key=lambda d: sum(blk(rr, b) == blk(ra, b - d) for b in after))
            # (v0.61: with WHOLE_SLEW the snare plays its notes (v0.60 refused them all), and at this ENTRY the pair does
            # not fit: the held vibraphone is the one paused, by the owner's rule of 2026-12-11 (a note that does not fit
            # takes the room; a held voice is paused, never ended: D1 'keep', v0.59). So a vibraphone block is either
            # its run alone's at the lag or silent (paused): never a crushed or partial block. Who yields is D1's,
            # on the owner's to-do)
            silent = lambda x: x is None or V.peak(x) <= 1e-5        # noqa: E731
            if PAIR_PAUSES:
                # (perf/fascia-lean, 2026-12-17: with a cheaper FASCIA the snare's later strikes are let in too, and the
                # held vibraphone is paused on each, not only on the first. A pause is the guard's left-out block: a
                # fade from its last sample to 0 (fade_lasts) or silence; the voice comes back one block later (the
                # lag grows by one) with a fade-in block (CLICKLESS), each sample within the run alone's. Every other
                # block must still equal the run alone's at the current lag: never crushed, never a partial block.
                # c802c79f passed the one-lag test only because the snare was refused for good after its first strike)
                def fade_out(x):
                    if x is None:
                        return True
                    d = x[0] - x[1]
                    return all(abs((x[j] - x[j + 1]) - d) <= 1e-6 for j in range(len(x) - 1)) and abs(x[-1]) <= abs(d) + 1e-6

                def fade_in(x, a):
                    return x is not None and a is not None and all(abs(u) <= abs(v) + 1e-7 for u, v in zip(x, a))
                pair_bad, lg, was_paused = [], lag, False
                for b in after:
                    x = blk(rr, b)
                    if silent(x) or fade_out(x):
                        lg += 1
                        was_paused = True
                        continue
                    a = blk(ra, b - lg) if b - lg >= 0 else None
                    if x != a and not (was_paused and fade_in(x, a)):
                        pair_bad.append(b)
                    was_paused = False
            else:
                pair_bad = [b for b in after if not silent(blk(rr, b)) and blk(rr, b) != blk(ra, b - lag)]
            back = sum(1 for b in range(nb + 8, nb + 24) if not silent(blk(rr, b)))   # (T-B2) heard again, 16 blocks
            paused = sum(1 for b in after if silent(blk(rr, b)))
            print(f"    pair: the vibraphone paused {paused} of {len(after)} blocks beside the snare; heard {back} of 16 after it", flush=True)
            if os.environ.get("FS_DEBUG"):
                pk = lambda x: (f"{V.peak(x):.3g}" if x is not None else "-")
                print("    pair vib alone: " + " ".join(pk(blk(ra, b)) for b in range(min(nb, 16))), flush=True)
                print("    pair vib pair : " + " ".join(pk(blk(rr, b)) for b in range(min(nb, 16))), flush=True)
                f0 = lambda b: (rr["fsc"][b][0]["out"] if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] else None)
                print("    pair snare    : " + " ".join(pk(f0(b)) for b in range(min(nb, 16))), flush=True)
        rr.pop("state", None)
        heard_b = [b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-5
                   for b in range(nb)]
        judged = strikes[1:] if heavy else strikes   # (after the heavy first strike: the bell's; with "every", the notes after the first)
        # (v0.60, REVIEW-v0.60 T-B1: a note starts when four of its first six blocks are heard, as silt4's F54 rule; a
        # strike with one to three of them heard is a cut piece, a tick)
        started = sum(1 for s_ in judged if sum(heard_b[s_:s_ + 6]) >= 4)
        ticks = sum(1 for s_ in judged if 0 < sum(heard_b[s_:s_ + 6]) < 4)
        worst = max(ends) if ends else None
        key = f"ENTRY {E}" + {"every": " snare wires on every strike", "lfo": " snare wires on every strike, HARD and TUNE moving",
                              "lock": " snare wires on every strike, HARD locked by turns",
                              "pair": " snare wires on every strike beside a held vibraphone"}.get(heavy, " after a heavy strike" if heavy else "")
        if os.environ.get("FS_DEBUG"):
            print("    fsingle heard: " + "".join("x" if h else "." for h in heard_b), flush=True)
        out[key] = {"started": started, "strikes": len(judged), "worst_end": worst, "limit": P - TAILP}
        checks[f"{key}: our part ends by P - TAIL on every block (worst {worst})"] = bool(rr["ok"] and worst is not None and worst <= P - TAILP)
        if heavy in ("every", "lfo", "lock", "pair"):
            checks[f"{key}: no note is a cut piece ({ticks} of {len(judged)})"] = ticks == 0
            if heavy == "pair":
                checks[f"{key}: the vibraphone's every block as alone (lag {lag}) or paused (silent), after the first strike's ({pair_bad[:6]})"] = not pair_bad
                checks[f"{key}: the paused vibraphone is heard again once the snare stops ({back} of 16 blocks)"] = back == 16
        elif E <= int(os.environ.get("FS_ALL_TO", 126_000)):
            checks[f"{key}: every note starts ({started} of {len(judged)})"] = started == len(judged)
        print(f"    fsingle {key}: started {started}/{len(judged)}, cut pieces {ticks}, worst end {worst} (limit {P - TAILP})", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_fwhole(init, sound, machines) -> dict:
    """v0.59 (the Stability Auditor's F45, seventeenth report: WHOLE[t] only changed on a block its voice ran, so a held
    FASCIA note left out once at a too-high WHOLE stayed out until its next note, with a third of the frame free). The
    DN2 mk2 poke test: the vibraphone struck once at block 2 and held, K 1.3, TAIL 328,000, ENTRY 100,000, SAFE;
    WHOLE[0] forced to 250,000 (FASCIA's stamp) before block 13, 130 blocks. The voice must sound again within 560
    blocks of the poke, and our part end by P - TAIL on every block. The control: the poke is seen (the voice falls
    silent within 4 blocks of it, after CLICKLESS's fade). On the tip before guard.WHOLE_FALLS: never back (12 of 130 heard)."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P, K, TAILP, E = 666_667, 1.3, 328_000, 100_000
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    vib = (fsc_audition()["03_vibraphone"][0], 60.0, 1.0)
    nb, poke_b, within = 600, 13, 560      # (v0.59: WHOLE falls 1/256 a block, guard.WHOLE_FALL_SHIFT: from 250,000 to the room in ~400)
    b_now = {"b": 0}
    ends = []

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        if b_now["b"] > 0:
            ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
        if b_now["b"] == poke_b:
            m2.poke(r.state, FSC_L.whole, 250_000 | (G.FSTAMP << G.STAMP_SHIFT))
        m2.poke(r.state, G.TAIL, TAILP)
        base = (b_now["b"] + 1) * P
        m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, 0)              # SAFE
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})

    def fb(b):
        b_now["b"] = b
        return fsc_frame(sound, machines, {0: vib}, trig=(0,) if b == 2 else ())
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    rr.pop("state", None)
    heard = [b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-5 for b in range(nb)]
    back = next((b for b in range(poke_b + 1, nb) if heard[b]), None)
    worst = max(ends) if ends else None
    checks = {"every run returns": bool(rr["ok"]),
              f"heard before the poke (blocks 3 to 12: {sum(heard[3:poke_b])} of 10)": all(heard[3:poke_b]),
              f"the poke is seen: silent on a block from {poke_b} to {poke_b + 3} (after the one-block fade)": not all(heard[poke_b:poke_b + 4]),
              f"back within {within} blocks of the poke (block {back})": back is not None and back <= poke_b + within,
              f"our part ends by P - TAIL on every block (worst {worst})": worst is not None and worst <= P - TAILP}
    print(f"    fwhole: heard {sum(heard)}/{nb}, back at block {back}, worst end {worst} (limit {P - TAILP})", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"heard": sum(heard), "back": back, "worst_end": worst}}


def step_jkept(init, sound, machines) -> dict:
    """v0.59 (the Stability Auditor's F46, seventeenth report: a JUNCTION strike is asked its TYPE table against LIMIT,
    and a refused strike is never measured: on a unit with a long stock tail no CYMBAL hit started above ENTRY 106,800
    and no HAT above 149,800, with half the frame free). One JUNCTION track at the bench's panel for the type, a hit
    every 8 blocks, 34 blocks; K 1.3, TAIL 328,000, SAFE. CYMBAL at ENTRY 140,000 and HAT at 160,000 (both refused
    before junction.KEPT_HALF): every hit starts within two blocks of its trig. CYMBAL at 100,000 (started before
    too) the control. Our part ends by P - TAIL on every block."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as JB
    P, K, TAILP = 666_667, 1.3, 328_000
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    nb, every = 34, 8
    strikes = [b for b in range(nb) if b % every == 2]
    out, checks = {}, {}
    for kind, E in (("CYMBAL", 100_000), ("CYMBAL", 140_000), ("HAT", 160_000)):
        b_now = {"b": 0}
        ends = []

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r, E=E):
            if b_now["b"] > 0:
                ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)          # SAFE
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})
        kn = JB.panel_knobs(kind)

        def fb(b):
            b_now["b"] = b
            return dd_frame(sound, machines, {0: (kn, 55.0)}, trig=(0,) if b in strikes else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        heard = [b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-5 for b in range(nb)]
        started = sum(1 for s_ in strikes if any(heard[s_:s_ + 3]))
        worst = max(ends) if ends else None
        key = f"{kind} ENTRY {E}"
        out[key] = {"started": started, "strikes": len(strikes), "heard": sum(heard), "worst_end": worst}
        checks[f"{key}: every hit starts within two blocks ({started} of {len(strikes)})"] = started == len(strikes)
        checks[f"{key}: our part ends by P - TAIL on every block (worst {worst})"] = bool(rr["ok"] and worst is not None and worst <= P - TAILP)
        print(f"    jkept {key}: started {started}/{len(strikes)}, heard {sum(heard)}/{nb}, worst end {worst} (limit {P - TAILP})", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_fsteal(init, sound, machines) -> dict:
    """v0.59, budget stage 2 (the owner, 2026-12-11: a note that does not fit steals the oldest voice with a short fade;
    the Stability Auditor's report 17, section 9: on SAFE the NEW note was the one that lost, a second FASCIA note beside
    a ringing one never starting at ENTRY 145,000). Two vibraphones, K 1.3, TAIL 328,000, SAFE: track 0 struck at block 2
    (ENTRY 60,000, risen to E from block 6), track 1 struck at block 20; 60 blocks.
    released: track 0's note-off at block 4. The new note starts within 3 blocks of its strike (guard.FKEPT_HALF: a kept
    strike tried at half); every block ends by P - TAIL; where the frame cannot hold both, the released voice is the one
    that goes (guard.STEAL_RELEASED: its stolen word set, silent to the end) and the new note plays on.
    held: no note-off. The new note starts as above; the held voice is never stolen (the owner's D1, open)."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P, K, TAILP = 666_667, 1.3, 328_000
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    vib = fsc_audition()["03_vibraphone"][0]
    nb, s2 = 60, 20
    out, checks = {}, {}
    for E in (145_000, 180_000):        # (where the strike's 76,800 still fits; at 200,000 it does not, and no rule starts it)
        for rel in (True, False):
            b_now = {"b": 0}
            ends, stolen0 = [], []

            def clock(r):
                base = (b_now["b"] + 1) * P
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

            def ent(E=E):
                return 60_000 if b_now["b"] < 6 else E

            def at_perc(r):
                if b_now["b"] > 0:
                    ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
                    stolen0.append(m2.word(r.state, FSC_L.stolen))
                m2.poke(r.state, G.TAIL, TAILP)
                base = (b_now["b"] + 1) * P
                m2.poke(r.state, G.MARK0, (base - ent()) & 0xFFFFFFFF)
                m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
                m2.poke(r.state, sets, SMg.SETS_MAGIC)
                m2.poke(r.state, sets + 4, 0)      # SAFE
            hooks = {dsp.PERC_SW: at_perc}
            hooks.update({s_: clock for s_ in sites})

            def fb(b, rel=rel):
                b_now["b"] = b
                tr = ((0,) if b == 2 else ()) + ((1,) if b == s2 else ())
                return fsc_frame(sound, machines, {0: (vib, 60.0, 1.0), 1: (vib, 67.0, 1.0)}, trig=tr,
                                 offs=(0,) if (rel and b == 4) else ())
            rr = run_blocks(init, fb, nb, extra_hooks=hooks)
            rr.pop("state", None)

            def heard(t):
                return [b < len(rr.get("fsc", [])) and t in rr["fsc"][b] and V.peak(rr["fsc"][b][t]["out"]) > 1e-5 for b in range(nb)]
            h0, h1 = heard(0), heard(1)
            started = any(h1[s2:s2 + 4])
            worst = max(ends) if ends else None
            key = f"ENTRY {E}, track 0 {'released' if rel else 'held'}"
            was_stolen = any(stolen0)
            out[key] = {"new_starts": started, "new_heard": sum(h1), "old_heard_after": sum(h0[s2:]), "old_stolen": was_stolen,
                        "worst_end": worst}
            checks[f"{key}: the new note starts within 3 blocks"] = started
            checks[f"{key}: our part ends by P - TAIL on every block (worst {worst})"] = bool(rr["ok"] and worst is not None and worst <= P - TAILP)
            if not rel:
                checks[f"{key}: the held voice is never stolen"] = not was_stolen
            print(f"    fsteal {key}: new note started {started}, heard {sum(h1)}/{nb}; old heard {sum(h0[s2:])}/{nb - s2} after the new strike, "
                  f"stolen {was_stolen}; worst end {worst} (limit {P - TAILP})", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_flock(init, sound, machines) -> dict:
    """The voice budget's stage 2 (the owner, 2026-12-25): when a block is full a locked track's released note goes first, then the oldest
    unlocked voice, last the oldest locked one (perc.guard.LOCK_ORDER; the locks as the ColdFire sends them, the settings' second word).
    Eleven vibraphones ring on tracks 0 (the oldest) to 10, struck two blocks apart; at block 26 a twelfth is struck on track 11 and the frame
    is short from the block before (0.62-t16: from that very block until the guard read the last frame's start exactly, F139: a strike after a roomy
    frame is a full one, and with ten tracks locked it has no room; E is the first ENTRY where, with no lock, one voice is lost; low enough that a strike's own 77,000 cycles fit,
    fsteal's note). Who is lost, by lock and release; every block ends by P - TAIL.
    2026-12-26 (guard.AFTER_WAIT): a voice struck within STRIKE_QUIET blocks is left out and comes back, it is not stolen. So who is LOST is asked
    of settled voices: the twelfth is struck ten blocks later (D), when the youngest is 14 blocks old. The old timing stays as a case of its own:
    the same voice gives way (it is the one left out), and it is back at the end."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P, K, TAILP, N = 666_667, 1.3, 328_000, 12
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    vib = fsc_audition()["03_vibraphone"][0]
    checks, out = {}, {}

    def run(E, locks, off, D=10):
        nb = 44 + D
        b_now, ends = {"b": 0}, []

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            if b_now["b"] > 0:
                ends.append((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF)
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - (60_000 if b_now["b"] < 25 + D else E)) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, locks << 16)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return fsc_frame(sound, machines, {t: (vib, 50.0 + 2 * t, 1.0) for t in range(N)},
                             trig=(b // 2 - 1,) if b in range(2, 24, 2) else (N - 1,) if b == 26 + D else (), offs=off if b == 24 + D else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        last = [b for b in range(nb - 8, nb)]
        gone = [t for t in range(N) if not any(b < len(rr.get("fsc", [])) and t in rr["fsc"][b]
                                               and V.peak(rr["fsc"][b][t]["out"]) > 1e-5 for b in last)]
        silent = {t: n for t in range(N) if (n := sum(not (b < len(rr.get("fsc", [])) and t in rr["fsc"][b] and V.peak(rr["fsc"][b][t]["out"]) > 1e-5)
                                                      for b in range(26 + D, nb)))}
        print(f"        silent blocks from the twelfth's strike on, by track: {silent}", flush=True)
        run.silent = silent
        return gone, bool(rr["ok"]) and max(ends) <= P - TAILP, max(ends)
    full = None
    first = 184_000                                   # (nothing is lost here or below: from 148,000 until 0.62-t16)
    for E in range(first, 212_000, 6_000):
        gone, ok, worst = run(E, 0, ())
        print(f"    flock no lock, ENTRY {E}: lost {gone}, worst end {worst}", flush=True)
        if gone:
            full = E
            checks[f"no lock, ENTRY {E}: the oldest goes, alone"] = gone == [0]
            checks[f"no lock, ENTRY {E}: the frame holds"] = ok
            break
    checks["an ENTRY where one voice is lost, and none at the first"] = full is not None and full > first
    if full is not None:
        for name, locks, off, want in (("track 1 locked: the oldest unlocked goes", 0x001, (), [1]),
                                       ("all but track 10 and the new note's locked: the one unlocked that rings goes", 0x5FF, (), [9]),
                                       ("all locked: the oldest goes", 0xFFF, (), [0]),
                                       ("all locked but the new note's: the new note plays, the oldest goes (F141)", 0x7FF, (), [0]),
                                       ("track 11 locked and released: it goes", 0x400, (10,), [10]),
                                       ("track 11 locked and released, track 1 released: the locked one goes", 0x400, (0, 10), [10]),
                                       ("track 11 released, track 1 locked: the released one goes", 0x001, (10,), [10])):
            gone, ok, worst = run(full, locks, off)
            print(f"    flock {name}: lost {gone}, worst end {worst}", flush=True)
            out[name] = gone
            checks[f"{name}"] = gone == want
            checks[f"{name}: the frame holds"] = ok
        gone, ok, worst = run(full, 0x400, (10,), 0)
        print(f"    flock a young voice (four blocks), locked and released: lost {gone}, worst end {worst}", flush=True)
        checks["a young voice, locked and released: it alone is left out, and it comes back"] = (
            gone == [] and run.silent.get(10, 0) > 0 and not [t for t in run.silent if t not in (10, 11)])
        checks["a young voice, locked and released: the frame holds"] = ok
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_silt4(init, sound, machines) -> dict:
    """v0.59 (the Stability Auditor's report 18: F48, Discord Q-R-20; F47). Four SILT tracks on the default panel, notes a
    fourth apart, all struck together every 30 blocks, K 1.3, TAIL 328,000, SAFE, 100 blocks.
    (a) ENTRY 120,000, where all four fit (the frame ends near 287,000 with four running): every track starts every
    note within two blocks (F48: the last-walked strike was asked LIGHT_FLOOR against the halfway line and refused for
    good; guard.SKEPT_HALF asks a kept strike half).
    (b) ENTRY 140,000, where the fourth does not fit: the deadline cuts at most 2 of blocks 25 to 49 (F47: a voice let in
    on a WHOLE measured while it waited was cut on every block, 25 in a row, a block-rate buzz; guard.DEAD_RAN_ALL).
    Our part ends by P - TAIL on every block."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.silt import bench as SIB
    from dnfw.silt import machines as SIM
    # (2026-12-22: SILT 2 sets a note up in a block of its own, silent, and the guard takes a chord of four in two a block: its
    # later pair is heard on the strike's fourth block, 2.7 ms. A note refused for good, F48, is still never heard)
    within = 3 if SIM.SILT_V1 else 4
    P, K, TAILP = 666_667, 1.3, 328_000
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kn = SIB.panel_knobs()
    out, checks = {}, {}
    for E, nb, every in ((120_000, 100, 30), (140_000, 60, 48)):
        b_now = {"b": 0}
        ends, kills = [], []
        strikes = [b for b in range(nb) if b % every == 2]

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r, E=E):
            kills.append(m2.word(r.state, G.KILLS) or 0)
            if b_now["b"] > 0:
                ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)          # SAFE
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b, strikes=strikes):
            b_now["b"] = b
            return sl_frame(sound, machines, {t: (kn, 48.0 + 5 * t, 110) for t in range(4)},
                            trig=tuple(range(4)) if b in strikes else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        worst = max(ends) if ends else None
        key = f"ENTRY {E}"

        def heard(t):
            return [b < len(rr.get("fsc", [])) and t in rr["fsc"][b] and V.peak(rr["fsc"][b][t]["out"]) > 1e-5 for b in range(nb)]
        hs = {t: heard(t) for t in range(4)}
        # (the first note of a slot waits for its lines to clear, about 24 blocks: judged from the second note on)
        later = strikes[1:]
        # (REVIEW F54: a start is the track heard on a block of s+1..s+3 AND still heard 8 blocks on: the old note's
        # last block on the strike block itself is not a start)
        started = {t: sum(1 for s_ in later if any(hs[t][s_ + 1:s_ + 1 + within]) and hs[t][min(s_ + 8, nb - 1)]) for t in range(4)}
        cut25 = (kills[50] - kills[25]) if len(kills) > 50 else None
        out[key] = {"started_later_notes": started, "worst_end": worst, "kills_25_49": cut25,
                    "rows": {t: "".join("h" if x else "." for x in hs[t]) for t in range(4)}}
        checks[f"{key}: our part ends by P - TAIL on every block (worst {worst})"] = bool(rr["ok"] and worst is not None and worst <= P - TAILP)
        if E == 120_000:
            # (tracks 0 to 2 every note; track 3, walked last, at least 2 of 3: before SKEPT_HALF 0 of 3. Its note at block
            # 62 is still refused: a sounding SILT slot's strike is expected at its last cost x 1.25 (gbefore's grow), which
            # the kept half does not reach. Open, TAKEN-stability report 18)
            checks[f"{key}: every track starts every later note within {within} blocks ({started})"] = all(v == len(later) for v in started.values())
        else:
            checks[f"{key}: the deadline cuts at most 2 of blocks 25 to 49 ({cut25})"] = cut25 is not None and cut25 <= 2
        print(f"    silt4 {key}: later notes started {started} of {len(later)}, kills 25..49 {cut25}, worst end {worst} (limit {P - TAILP})", flush=True)
        for t in range(4):
            print(f"      t{t} {out[key]['rows'][t]}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}



# 2026-12-20 (the owner's unit, 0.62-t4: a FASCIA voice dropped while FORM turned and stayed silent until the machine was
# cleared; FUNC line GUARD OFF, TRK 233K LIM 240K, ENT 20K, WST -58K, D 999, T 349/329K). His patch from the photos:
# BODA CHIME, BODB GLASS; page 3 MORPH 0 FORM 78 SHIFT +18 RING 0 / SIDE 0 FOLD 5 LPG 127 CHAR 0; CTYP SNAP, XMOD TRADE;
# the rest the defaults (not readable).
FFORM_PANEL = {"BODA": 64, "BODB": 83, "MORPH": 0, "FORM": 78, "SHIFT": 82, "RING": 0, "SIDE": 0, "FOLD": 5,
               "LPG": 127, "CHAR": 0, "CTYP": 10, "XMOD": 110}
# the controls the photos do not show, heavy (fprof: the strike 225K at K 1, the unit's TRK 233K)
FFORM_HEAVY = {"TYPA": 50, "TYPB": 120, "MIX": 64, "FDBK": 127, "BUZZ": 127, "WATR": 127, "VARY": 127, "RING": 64}


def step_fformkill(init, sound, machines) -> dict:
    """2026-12-20 (the owner's unit report on 0.62-t4: a FASCIA track silent after FORM was turned, until its machine
    was cleared; the Stability Auditor's F105, reports 51-52). One FASCIA track on his patch (FFORM_PANEL, the photos)
    with heavy values for the controls the photos do not show (FFORM_HEAVY), TAIL 349,000 (his FUNC line), ENTRY 20,000,
    K 1.33 (where this patch's strike fits at FORM 0 and not at FORM 78: the unit's TRK fits K about 1.33).
    Arm "sweep": FORM 0, a note at block 2 held while FORM goes 0..127..78 over blocks 4..44, notes every 8 blocks from
    50 to 122, FORM back at 0 from block FFORM_BACK (76). Run on SAFE and on OFF (FFORM_MODES). Checks: every block
    returns; our part ends by P - TAIL on every block; every note after FORM is back starts (4 of its first 6 blocks
    heard). The control, fascia.program.FP_FORM off: on SAFE the first notes after FORM is back are refused (3 of 6)."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P = 666_667
    K = float(os.environ.get("FFORM_K", 1.33))
    TAILP = int(os.environ.get("FFORM_TAIL", 349_000))
    BACK = int(os.environ.get("FFORM_BACK", 76))
    E = int(os.environ.get("FFORM_ENTRY", 20_000))
    from dnfw.fascia import program as FSPk
    ESQ = int(os.environ.get("FFORM_SQUEEZE", 0))
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    nb = 130
    later = list(range(50, 123, 8))
    out, checks = {}, {}
    runs = [(a, int(m)) for a in os.environ.get("FFORM_ARMS", "sweep").split(",") for m in os.environ.get("FFORM_MODES", "0,2").split(",")]
    for arm, mode in runs:
        b_now = {"b": 0}
        kills, cost, ends = [], [], []

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            kills.append(m2.word(r.state, G.KILLS) or 0)
            cost.append((m2.word(r.state, FSC_L.cost) or 0) & 0xFFFFF)   # FASCIA's slot 0 cost word (the walk's layout; a tag above bit 20)
            if b_now["b"] > 0:
                ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            e_now = ESQ if ESQ and 4 <= b_now["b"] <= 44 else E      # FFORM_SQUEEZE: a busy stretch while FORM moves
            m2.poke(r.state, G.MARK0, (base - e_now) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, mode)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def form_at(b, arm=arm):
            if BACK and b >= BACK:
                return 0
            if arm == "fresh":
                return 78
            if b < 4:
                return 0
            if b <= 24:
                return round(127 * (b - 4) / 20)
            if b <= 44:
                return round(127 - 49 * (b - 24) / 20)
            return 78

        def fb(b):
            b_now["b"] = b
            pan = {**FFORM_PANEL, **FFORM_HEAVY, **json.loads(os.environ.get("FFORM_EXTRA", "{}")), "FORM": form_at(b)}
            tr = (0,) if (b == 2 and arm == "sweep") or b in later or (arm == "fresh" and b == 2) else ()
            return fsc_frame(sound, machines, {0: (pan, 60, 1.0)}, trig=tr)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        hs = [b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-5 for b in range(nb)]
        pk = [V.peak(rr["fsc"][b][0]["out"]) if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] else 0.0 for b in range(nb)]
        started = sum(1 for s_ in later if sum(hs[s_ + 1:s_ + 7]) >= 4)
        after = [s_ for s_ in later if s_ >= BACK] if BACK else later
        st_after = sum(1 for s_ in after if sum(hs[s_ + 1:s_ + 7]) >= 4)
        worst = max(ends) if ends else None
        hard = P - TAILP - G.hard_margin(P)
        key = f"{arm} {('SAFE', 'LOOSE', 'OFF')[mode]}"
        out[key] = {"started": started, "of": len(later), "after_back": st_after, "of_after": len(after), "kills_total": (kills[-1] if kills else None),
                    "cost_max": max(cost) if cost else None, "row": "".join("h" if x else "." for x in hs),
                    "cost": cost, "kills": kills, "ends": ends, "peaks": [round(x, 5) for x in pk]}
        checks[f"{key}: every block returns"] = bool(rr["ok"])
        checks[f"{key}: our part ends by P - TAIL on every block (worst {worst})"] = bool(rr["ok"] and worst is not None and worst <= P - TAILP)
        checks[f"{key}: every note after FORM is back starts ({st_after} of {len(after)})"] = st_after == len(after)
        print(f"    fformkill {key}: notes {started}/{len(later)}, after FORM back {st_after}/{len(after)}, kills {kills[-1] if kills else None}, "
              f"slot cost max {max(cost) if cost else None}, worst end {worst} (HARD {hard}, P - TAIL {P - TAILP})", flush=True)
        print(f"      row  {out[key]['row']}", flush=True)
        if os.environ.get("FFORM_ROWS"):
            for b0 in range(0, nb, 10):
                print(f"      b{b0:3d} cost {cost[b0:b0 + 10]} kills {kills[b0:b0 + 10]}", flush=True)
    if os.environ.get("FFORM_JSON"):
        pathlib.Path(os.environ["FFORM_JSON"]).write_text(json.dumps(out))
    return {"ok": all(checks.values()), "checks": checks, "numbers": {k: {kk: v[kk] for kk in ("started", "of", "kills_total", "cost_max")} for k, v in out.items()}}


def step_jbusy(init, sound, machines) -> dict:
    """v0.61 (a tester's report 2026-12-15: KICK and SNARE, the SNARE silent unless GUARD OFF; REVIEW-v0.61 T-B1). KICK
    on t0 and SNARE on t1, a hit each every 8 blocks, K 1, TAIL 310,000, SAFE. At ENTRY 185,000 and 199,000 (his FUNC
    line: ENT 199K), from block 30 to 46 the stock's part 240,000 (a busy moment), then back. A hit starts when 4 of
    its first 6 blocks are heard (fsingle's rule since REVIEW-v0.60 T-B1). Checks: at 185,000 every SNARE hit before
    the busy moment after the first two (the seed's two steps) starts, and every one after it; at 199,000 the SNARE
    starts again after the busy moment (every hit). The control: every seed cleared (v0.60's
    rule) at E_CTL: the SNARE starts no hit before the busy moment (the table refused for good), and with the seeds it does."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB
    P, K, TAILP, ES = 666_667, float(os.environ.get("J_K", "1")), int(os.environ.get("J_TAIL", 310_000)), 240_000
    s0, s1, nb = 30, 46, 110
    E_CTL = int(os.environ.get("J_ECTL", 242_000))      # (0.62-t16, STRIKE_TO_HARD: the table fits at 232,000; 212,000 until then)
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kits = {0: DB.panel_knobs("KICK"), 1: DB.panel_knobs("SNARE")}
    hits = {0: tuple(b for b in range(nb) if b % 8 == 2), 1: tuple(b for b in range(nb) if b % 8 == 6)}

    def run(E0, control=False):
        b_now = {"b": 0}

        def E():
            return ES if s0 <= b_now["b"] < s1 else E0

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - E()) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)          # SAFE
            if control:                            # the control: every seed (a record of 1 or 2 cycles) cleared, as v0.60
                for t_ in range(16):
                    w_ = m2.word(r.state, G.STRIKE + 4 * t_)
                    if w_ and (w_ & G.STRIKE_COST) <= 2:
                        m2.poke(r.state, G.STRIKE + 4 * t_, 0)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return dd_frame(sound, machines, {t: (kn, 55.0) for t, kn in kits.items()},
                            trig=tuple(t for t in kits if b in hits[t]), offs=tuple(t for t in kits if (b - 4) in hits[t]))
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        rows = {t: "".join("h" if (b < len(rr.get("fsc", [])) and t in rr["fsc"][b] and V.peak(rr["fsc"][b][t]["out"]) > 1e-5)
                           else "." for b in range(nb)) for t in kits}
        st = {h: rows[1][h:h + 6].count("h") >= 4 for h in hits[1]}
        before = [h for h in hits[1] if h < s0]
        after = [h for h in hits[1] if h >= s1]
        print(f"    jbusy {E0}: t0 {rows[0]}", flush=True)
        print(f"    jbusy {E0}: t1 {rows[1]}", flush=True)
        return rr["ok"], st, before, after
    checks = {}
    ok, st, before, after = run(185_000)
    checks["185,000: every run returns"] = ok
    checks[f"185,000: the SNARE starts every hit before the busy moment after its first two ({sum(st[h] for h in before[2:])} of {len(before[2:])})"] = all(st[h] for h in before[2:])
    checks[f"185,000: the SNARE starts every hit after it ({sum(st[h] for h in after)} of {len(after)})"] = all(st[h] for h in after)
    ok, st, before, after = run(199_000)
    checks["199,000: every run returns"] = ok
    checks[f"199,000: the SNARE starts every hit after the busy moment ({sum(st[h] for h in after)} of {len(after)})"] = all(st[h] for h in after)
    # (0.62-t14, HALF_CREDIT: the table itself fits at 185,000 now; the control and its twin where it does not, E_CTL)
    ok, st, before, after = run(E_CTL)
    checks[f"{E_CTL:,}: every run returns"] = ok
    checks[f"{E_CTL:,}: the SNARE starts a hit before the busy moment, by its seeds ({sum(st[h] for h in before)} of {len(before)})"] = any(st[h] for h in before)
    ok, st, before, after = run(E_CTL, control=True)
    checks[f"control (every seed cleared, v0.60's rule): the SNARE starts no hit before the busy moment ({sum(st[h] for h in before)} of {len(before)})"] = ok and not any(st[h] for h in before)
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": {}}

def step_lateguard(dk, snap, m2mach, stock, sound, machines, hit=1.6, blocks=16, hit_at=8) -> dict:
    """RIFT 0.62-t3 (DN2 mk2's F30, its stability audit): the guard takes the frame as MARK0 less the last MARK0, and
    MARK0 is when a block STARTED. Here each block starts at its frame or, if later, when the block before it ended
    (0.65 of a frame each, block HIT_AT HIT frames): the blocks after the long one start late, and their differences
    are block lengths (1.6, then 0.65 frames), not the frame. Built: LIMIT is the same on every block after the long
    one as before it (a reading outside PERIOD_MIN..PERIOD_MAX is kept out). The control: the same build with the band
    as it was (300,000..3,000,000, patched into the PERC object) moves LIMIT after the long block, as mk2's audit
    measured. (The runner has no DMA: frames lost are F28's, step pageslip; this is the guard's reading alone.)
    2026-12-25: and one block of 1.08 frames, whose late start passes the band (guard.TICK_LEFT, the auditor's F138): the block
    that starts late has its LIMIT lowered by about its lateness, the one after it is given what every block is. Its control,
    the time left taken as endless, gives the late block a whole frame."""
    import tempfile as _tf                           # noqa: PLC0415
    from dnfw.image import sharc_object              # noqa: PLC0415
    from dnfw.perc import guard as G                 # noqa: PLC0415
    P = 666_667
    work = pathlib.Path(_tf.mkdtemp(dir=OUT))

    def enc(v):
        return sharc_object.load_bytes(m3._selas_line(f"R10 = {v:#x};", work)[0])
    real = dsp.objects
    swap = {enc(G.PERIOD_MIN): enc(300_000), enc(G.PERIOD_MAX): enc(3_000_000)}
    caps = {enc(2 * G.P_NOM + G.TICK_SLACK): enc(0x7FFFFFFF)}

    def starts(hit):
        out, t = [], float(P)
        for b in range(blocks):                      # block b's frame is posted at (b + 1) P
            t = max(t, (b + 1) * P)
            out.append(int(t))
            t += hit * P if b == hit_at else 0.65 * P
        return out

    def frame(b):
        return base_frame(sound, machines, trigger=False).to_bytes()
    got = {}
    for label, start, sw in (("build", starts(hit), None), ("control", starts(hit), swap), ("near", starts(1.08), None), ("near control", starts(1.08), caps)):
        if sw:
            def patched(sw=sw):
                o = dict(real())
                for a_, b_ in sw.items():
                    assert o["perc"].count(a_) == 1, "the band's constants are not in the PERC object once each"
                    o["perc"] = o["perc"].replace(a_, b_)
                return o
            dsp.objects = patched
        try:
            img = Image(dk, dsp.section7(stock))
        finally:
            dsp.objects = real
        init = init_on(snap, m2mach, img, warm=True)
        init._cache = {}
        cur, limits = {"b": 0}, []

        def at_perc(r, start=start):
            m2.poke(r.state, G.MARK0, start[cur["b"]] & 0xFFFFFFFF)
            if cur["b"] == 0:
                m2.poke(r.state, G.PREV, (start[0] - P) & 0xFFFFFFFF)

        rr = run_blocks(init, lambda b: (cur.__setitem__("b", b), frame(b))[1], blocks,
                        extra_hooks={dsp.PERC_SW: at_perc, m3.DISPATCH: lambda r: limits.append((cur["b"], m2.word(r.state, G.LIMIT) or 0))})
        per = {}
        for b, lim in limits:                        # the LIMIT at each block's dispatch: the last block's guard entry set it
            per.setdefault(b, lim)
        got[label] = {"ok": rr["ok"], "limit": [per.get(b) for b in range(blocks)]}
        del init, img
        gc.collect()
    b_, c_ = got["build"]["limit"], got["control"]["limit"]
    before = b_[hit_at]
    n_, nc = got["near"]["limit"], got["near control"]["limit"]
    late_ = min(range(hit_at, blocks), key=lambda b: n_[b])      # the block that started late (its LIMIT read as the next begins)
    checks = {f"runs return": all(v["ok"] for v in got.values()),
              f"a block of 1.08 frames: the late one's LIMIT is lowered ({before} -> {n_[late_]}), every other block's as before":
                  before - 40_000 < n_[late_] < before - 20_000 and all(x == before for b, x in enumerate(n_) if b >= hit_at and b != late_),
              f"its control gives the late one a whole frame ({min(nc[hit_at:])})": min(nc[hit_at:]) == before,
              f"one block of {hit} frames: LIMIT on every later block as before it ({before})":
                  all(x == before for x in b_[hit_at:]),
              "the control (the band before 0.62-t3) moves LIMIT after the long block":
                  any(x != c_[hit_at] for x in c_[hit_at + 1:])}
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"start_frames": [round(x / P, 3) for x in starts(hit)], **{k: v["limit"] for k, v in got.items()}}}


def step_latevoice(dk, snap, m2mach, stock, sound, machines) -> dict:
    """0.62-t16 (the Stability Auditor's F138, report 73, its scripts/audit_late_start.py): one held FASCIA 2 note (COUPLED, every
    colour) near the ENTRY where it no longer fits, and one block that starts late; a later block starts late too by as much as the
    one before it, with stock's tail, ran past its tick. 60,000 late: the late block gives the voice up and ends by its own tick's
    line, the next brings it back (before: 18,859 past the line, then 32 silent blocks). 20,000 late: it fits, nothing is left out.
    The control, the time left taken as endless: the late block ends past its line."""
    import tempfile as _tf                           # noqa: PLC0415
    from dnfw.image import sharc_object              # noqa: PLC0415
    from dnfw.perc import guard as G                 # noqa: PLC0415
    from dnfw.fascia2 import bench as B2, machines as F2M   # noqa: PLC0415
    from dnfw.fascia import bench as FB              # noqa: PLC0415
    P, K, TAILP, LATE, nb = 666_667, 1.28, 348_000, 40, 60
    line, work = P - TAILP, pathlib.Path(_tf.mkdtemp(dir=OUT))

    def enc(v):
        return sharc_object.load_bytes(m3._selas_line(f"R10 = {v:#x};", work)[0])
    real, a_, b_ = dsp.objects, enc(2 * G.P_NOM + G.TICK_SLACK), enc(0x7FFFFFFF)

    def patched():
        o = dict(real())
        assert o["perc"].count(a_) == 1, "the tick's constant is not in the PERC object once"
        o["perc"] = o["perc"].replace(a_, b_)
        return o
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    entry = lambda b: min(225_000, 100_000 + 5_000 * max(0, b - 6))      # noqa: E731  (struck with room, then the frame fills)

    def frame(trig):
        f = base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
        f.header(FR.MACHINE, 0, FSM.TYPE)
        for c, w in B2.words(B2.panel(BODY="COUPLED", EXCT="HAMMER", **F2_COLOURS)).items():
            f.param(0, F2M.SLOTS[c][1], w)
        f.header(FR.NOTE, 0, FB.note_word(60))
        f.header(FSP.VEL_OFFSET, 0, 100 << 8)
        if trig:
            f.trigger(0)
        return f.to_bytes()
    checks, nums = {}, {}
    for label, X, ctl in (("60,000 late", 60_000, False), ("20,000 late", 20_000, False), ("70,000 late", 70_000, False), ("the control, 60,000 late", 60_000, True)):
        dsp.objects = patched if ctl else real
        try:
            img = Image(dk, dsp.section7(stock))
        finally:
            dsp.objects = real
        init = init_on(snap, m2mach, img, warm=True)
        init._cache = {}
        now, seen, late = {"b": 0}, {}, {LATE: X}
        base = lambda b: (b + 1) * P + entry(b) + late.get(b, 0)         # noqa: E731,B023  (our entry's time; the tick at (b + 1) P)

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base(now["b"]) + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)   # noqa: B023

        def at_perc(r):
            b = now["b"]                             # noqa: B023
            if b:
                end = ((m2.word(r.state, G.OURS_END) or 0) - b * P) & 0xFFFFFFFF       # (block b - 1's, from its own tick)
                seen[b - 1] = end                    # noqa: B023
                if b > LATE:
                    late[b] = max(0, end + TAILP - P)    # noqa: B023
            m0 = ((b + 1) * P + late.get(b, 0)) & 0xFFFFFFFF    # noqa: B023
            m2.poke(r.state, G.TAIL, TAILP)
            if b == 0:
                m2.poke(r.state, G.PREV, (m0 - P) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK0, m0)
            m2.poke(r.state, G.MARK, int(base(b) + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)    # noqa: B023
        rr = run_blocks(init, lambda b: (now.__setitem__("b", b), frame(b == 2))[1], nb, extra_hooks={dsp.PERC_SW: at_perc, **{x: clock for x in sites}})   # noqa: B023
        pk = [V.peak(rr["fsc"][b][0]["out"]) if b < len(rr.get("fsc", [])) and "out" in rr["fsc"][b].get(0, {}) else 0.0 for b in range(nb)]
        silent = [b for b in range(4, nb) if pk[b] < 1e-3]
        past = max(seen[b] - line for b in range(3, nb - 1) if b in seen)
        nums[label] = {"silent": silent, "past": past, "late": {b: v for b, v in late.items() if v}}
        print(f"    latevoice {label}: silent blocks {silent}, the worst end {past:+} from its tick's line, late {nums[label]['late']}", flush=True)
        if ctl:
            checks[f"{label}: the late block ends past its line ({past:+})"] = past > 10_000
        elif X > 66_333:
            # (F140, report 74: past the old band's edge the block was given a whole frame and ended 28,477 past its line; now the voice gives way and the
            # fixed part alone is past it, 10,160)
            checks[f"{label}: runs return, at most one block silent ({len(silent)}), the voice given up: under 15,000 past its line ({past:+})"] = (
                rr["ok"] and len(silent) <= 1 and past < 15_000)
        else:
            checks[f"{label}: runs return, at most one block silent ({len(silent)}), and no block ends 2,000 past its line ({past:+})"] = (
                rr["ok"] and len(silent) <= (1 if X > 40_000 else 0) and past < 2_000)
        del init, img, rr
        gc.collect()
    return {"ok": all(checks.values()), "checks": checks, "numbers": nums}


def step_pageslip(snap, m2mach, m5, stock_img) -> dict:
    """RIFT 0.62-t3 (DN2 mk2 v1.06's F28, its stability audit): stock's audio task loop, run with late blocks
    (scripts/sharc_page_slip.py). As stock, an odd number of skipped passes leaves every later block writing the page
    the DMA is playing (every track distorted until a power cycle); that is the control. The build's page_slip.asm
    flips the page word on a skipped pass: every scene ends right, and SLIPS counts the skips."""
    import sharc_page_slip as PS                     # noqa: PLC0415
    from dnfw.perc import guard as G                 # noqa: PLC0415
    got = {}
    for label, img in (("stock", stock_img), ("build", m5)):
        r = init_on(snap, m2mach, img)
        r._cache = {}                                # the image's own instructions, not the last load's
        got[label] = PS.verdicts(r)
    bad = []
    for name, verdict in got["stock"].items():
        want = "slipped" if name in PS.SLIPS_AS_STOCK else "right"
        if verdict != want:
            bad.append(f"stock control, {name}: {verdict}, want {want}")
    for name, verdict in got["build"].items():
        if verdict != "right":
            bad.append(f"build, {name}: {verdict}")
    r = init_on(snap, m2mach, m5)
    r._cache = {}
    m2.poke(r.state, PS.PAGE, 0)
    m2.poke(r.state, G.SLIPS, 0)
    r2, left, page, ran = PS.one_pass(r, 2)
    slips = m2.word(r2.state, G.SLIPS)
    if ran or page != 1 or slips != 1:
        bad.append(f"one skipped pass: ran {ran}, page {page}, SLIPS {slips} (want False, 1, 1)")
    checks = {"stock's own loop slips where the audit found it (the control)": not any(b.startswith("stock") for b in bad),
              "the build never slips (8 scenes)": not any(b.startswith("build") for b in bad),
              "one skipped pass flips the page word and counts SLIPS": not any(b.startswith("one") for b in bad)}
    return {"ok": not bad, "checks": checks, "bad": bad, "stock": got["stock"], "build": got["build"]}


def step_jhatk(init, sound, machines) -> dict:
    """v0.62 (the Stability Auditor's F86, report 37; the hats' and cymbals' glitch): one JUNCTION track at its panel,
    a hit every 16 blocks (blocks 2, 18, 34, 50), 56 blocks, the owner's K 1.28 and TAIL 348,000, SAFE. v0.61's record
    let the first hit in on its seed and then asked every later hit 1.25 x the cold first strike's measure, which a
    refusal never lowered: HAT at ENTRY 150,000 and CYMBAL at 130,000 played the first hit and then none. With
    guard.JFALL a refused strike's measured record falls an eighth a block. A hit starts on the first block within 5 of
    its trigger on which JUNCTION's strike routine (j_trig) ran and the track is heard (the auditor's F87, report 38:
    reading it from a changed STRIKE record missed a repeat that measures exactly the record; "heard" alone counts the
    old ring). A KICK at 150,000 too (its repeats measure the same twice). Checks, each type: every hit starts, the third and fourth within one block of their trigger, and our part
    ends by P - TAIL on every block. The control (HAT at E_CTL, each block's fall undone: v0.61's record): one hit of 4, where every hit starts with it."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB
    P, K, TAILP, nb = 666_667, 1.28, 348_000, 56
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    hits = (2, 18, 34, 50)

    def run(kind, E, control=False):
        b_now = {"b": 0}
        ends, prev, words, trigs = [], {"w": None}, [], []

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            if b_now["b"] > 0:
                ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
            m2.poke(r.state, G.TAIL, TAILP)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)          # SAFE
            w = m2.word(r.state, G.STRIKE) or 0
            words.append(w)                        # words[b]: the record after block b - 1
            trigs.append(sum(fx.PCHIST.get(x, 0) for x in trig_pcs))   # trigs[b]: the strike routines' entries before block b
            p_ = prev["w"]
            if control and p_ is not None and (w & ~G.STRIKE_COST) == (p_ & ~G.STRIKE_COST):
                c, pc = w & G.STRIKE_COST, p_ & G.STRIKE_COST
                if pc >= 8 and c == pc - (pc >> 3):    # the fall of one refused block: undone (v0.61's record)
                    m2.poke(r.state, G.STRIKE, p_)
                    w = p_
            prev["w"] = w
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return dd_frame(sound, machines, {0: (DB.panel_knobs(kind), 55.0)}, trig=(0,) if b in hits else ())
        fx.PCHIST = {}
        try:
            rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        finally:
            fx.PCHIST = None
        rr.pop("state", None)
        pk = [(V.peak(rr["fsc"][b][0]["out"]) if (b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b]) else 0.0) for b in range(nb)]

        def ran(b):                                # a strike ran in block b: j_trig entered during it
            return b + 1 < len(trigs) and trigs[b + 1] > trigs[b]
        late = {}
        for h in hits:
            late[h] = next((b - h for b in range(h, min(h + 6, nb)) if ran(b) and pk[b] > 1e-5), None)
        worst = max(ends) if ends else None
        if os.environ.get("JHATK_RECORD"):
            print("    record " + " ".join(f"{b}:{w & G.STRIKE_COST}" for b, w in enumerate(words)), flush=True)
        print(f"    jhatk {kind} {E}{' control' if control else ''}: {''.join('h' if x > 1e-5 else '.' for x in pk)}"
              f"  late {late}  worst end {worst} (limit {P - TAILP})", flush=True)
        return rr["ok"], late, worst
    regs = _asm_regions("fascia")
    # (2026-12-22: CYMBAL 2's hit is its own routine, j_cym; the network's types' j_trig)
    trig_pcs = [min(pc for pc, r_ in regs.items() if r_ == nm) for nm in ("rt:j_trig", "rt:j_cym") if nm in set(regs.values())]
    checks = {}
    for kind, E in (("HAT", 150_000), ("CYMBAL", 130_000), ("KICK", 150_000)):
        ok, late, worst = run(kind, E)
        n = sum(v is not None for v in late.values())
        checks[f"{kind} {E}: every hit starts ({n} of {len(hits)})"] = ok and n == len(hits)
        checks[f"{kind} {E}: the third and fourth within one block of their trigger ({late[hits[2]]}, {late[hits[3]]})"] = all(late[h] is not None and late[h] <= 1 for h in hits[2:])
        checks[f"{kind} {E}: our part ends by P - TAIL on every block (worst {worst})"] = worst is not None and worst <= P - TAILP
    # (0.62-t14, HALF_CREDIT: at 150,000 a repeat's 1.25 x its first fits without the fall; the control and its twin where it does not)
    E_CTL = int(os.environ.get("JHATK_ECTL", 220_000))      # (0.62-t16, STRIKE_TO_HARD: 218,000 to 223,000; 197,000 until then)
    ok, late, worst = run("HAT", E_CTL)
    n = sum(v is not None for v in late.values())
    checks[f"HAT {E_CTL:,}: every hit starts ({n} of {len(hits)})"] = ok and n == len(hits)
    checks[f"HAT {E_CTL:,}: our part ends by P - TAIL on every block (worst {worst})"] = worst is not None and worst <= P - TAILP
    ok, late, worst = run("HAT", E_CTL, control=True)
    n = sum(v is not None for v in late.values())
    checks[f"control (HAT {E_CTL:,}, the fall undone: v0.61's record): one hit of {len(hits)} starts ({n})"] = ok and n == 1
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": {}}


def step_drel(init, sound, machines) -> dict:
    """v0.59 (the Stability Auditor's F51: no gate scene released a drum, so STEAL_RELEASED on JUNCTION and KEPT_OFF beside
    kept strikes were untested). dcrush's seven JUNCTION tracks (KICK, SNARE, HAT, CLAP, TOM, CYMBAL RING 120, CYMBAL DEC
    127), every note released 16 blocks after its strike; HAT and the cymbals struck at blocks 2 and 50, the others at
    26; K 1.3, TAIL 328,000, ENTRY 120,000, SAFE, 74 blocks. Every hit that starts is heard to its end or its fade:
    once a track falls silent after a strike it stays silent to its next strike (no click: a hit of 1 to 4 blocks
    then silence while its note should ring is what is caught as a restart); our part ends by P - TAIL."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB
    P, K, TAILP, E = 666_667, 1.3, 328_000, 120_000
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kits = {0: DB.panel_knobs("KICK"), 1: DB.panel_knobs("SNARE"), 2: DB.panel_knobs("HAT"), 3: DB.panel_knobs("CLAP"),
            4: DB.panel_knobs("TOM"), 5: DB.panel_knobs("CYMBAL", RING=120), 6: DB.panel_knobs("CYMBAL", DEC=127)}
    hits = {t: ((2, 50) if t in (2, 5, 6) else (26,)) for t in kits}
    nb = 74
    b_now = {"b": 0}
    ends = []

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        if b_now["b"] > 0:
            ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
        m2.poke(r.state, G.TAIL, TAILP)
        base = (b_now["b"] + 1) * P
        m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, 0)              # SAFE
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})

    def fb(b):
        b_now["b"] = b
        return dd_frame(sound, machines, {t: (kn, 55.0) for t, kn in kits.items()},
                        trig=tuple(t for t in kits if b in hits[t]), offs=tuple(t for t in kits if (b - 16) in hits[t]))
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    rr.pop("state", None)
    rows = {t: "".join("h" if (b < len(rr.get("fsc", [])) and t in rr["fsc"][b] and V.peak(rr["fsc"][b][t]["out"]) > 1e-5) else "."
                       for b in range(nb)) for t in kits}
    worst = max(ends) if ends else None
    checks = {"every run returns": bool(rr["ok"]),
              f"our part ends by P - TAIL on every block (worst {worst})": worst is not None and worst <= P - TAILP}
    # 2026-12-23: with CYMBAL 2 and the lighter KICK and TOM all seven drums start here (five did), and HAT, 27 blocks into its hit, gives
    # way for one block as CLAP comes in: faded out, one block silent, faded in, the guard's turn for a voice it leaves
    # out once. So a hit may miss its turn once: at most 2 silent blocks, after 5 heard, both edges under 1/8 of the level
    # (a cut or a snap back is a click). Anything else that sounds again is a restart, as before
    def whole(tail, edge):
        if "." not in tail:
            return True
        a = tail.index(".")
        rest = tail[a:].lstrip(".")
        if not rest:
            return True                        # silent to its next strike
        z = len(tail) - len(rest)
        return a >= 5 and z - a <= 2 and "h" not in rest[len(rest) - len(rest.lstrip("h")):] and edge(a, z)

    def edges(t, at):
        out = lambda b: rr["fsc"][b][t]["out"]                  # noqa: E731
        return lambda a, z: (abs(out(at + a - 1)[-1]) <= V.peak(out(at + a - 2)) / 8
                             and abs(out(at + z)[0]) <= V.peak(out(at + z)) / 8)
    checks["controls: a tick then a restart, a second gap, a gap of 3 blocks and an unfaded edge each fail"] = not any((
        whole("hh..hhhhhh", lambda a, z: True), whole("hhhhhh.hhhhh.hhh", lambda a, z: True),
        whole("hhhhhh...hhh", lambda a, z: True), whole("hhhhhh.hhhh", lambda a, z: False))) and whole("hhhhhh.hhhh", lambda a, z: True)
    for t, r_ in rows.items():
        segs = []
        for h in hits[t]:
            nxt = min([x for x in hits[t] if x > h] + [nb])
            seg = r_[h:nxt]
            first = seg.find("h")
            if first < 0:
                continue
            tail = seg[first:]
            # heard from its start without a gap, then silent: no hit that sounds, stops and starts again
            segs.append(whole(tail, edges(t, h + first)))
        checks[f"t{t}: every hit that starts is heard whole to its end (no restart)"] = all(segs)
        started_n = len(segs)
        want_n = {0: 1, 1: 1, 2: 2, 3: 1, 4: 1, 5: 2, 6: 2}[t]   # (2026-12-23: every one; {1, 0, 2, 0, 1, 0, 0} before. The auditor's F54: today's count as the floor. With F46
        checks[f"t{t}: at least {want_n} hit(s) start ({started_n})"] = started_n >= want_n   # off (v0.59) SNARE, CLAP and both
        # CYMBALs are refused at this ENTRY; raise these when F46 returns)
        print(f"    drel t{t}: {r_}", flush=True)
    print(f"    drel: worst end {worst} (limit {P - TAILP})", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"rows": rows, "worst_end": worst}}


def step_jorgan(init, sound, machines) -> dict:
    """stabilization (the owner, 2026-12-11 15:20: six JUNCTION tracks sequenced as percussion and a 4-note ORGAN
    chord; the chord "ducks" in the drums' rhythm, an almost tremolo, only while the drums play). JUNCTION on tracks
    0-5 (KICK, SNARE, HAT, CLAP, TOM, HAT) struck in a beat (all on every 8th block, the hats every 2nd), ORGAN on
    tracks 6-9 holding C, E, G, B from block 1; the clock moved at K x the instructions (as dcrush), SAFE, with no tail
    and with a measured tail of 0.29 P. Per block and ORGAN track: x heard, f fading, . silent; DUCKS counts an ORGAN
    track going x -> f/. -> x after its first block. With guard.BUDGET on the chord must never duck while no voice
    was ended by the deadline (KILLS 0); with it off (v0.56's guard) the rows are reported, not judged."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB           # noqa: PLC0415
    from dnfw.fascia import bench as FB             # noqa: PLC0415
    from dnfw.organ import bench as OB, live as OL  # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kinds = [("KICK", {}), ("SNARE", dict(WIRE=112)), ("HAT", dict(OPEN=60)), ("CLAP", dict(REBD=100)),
             ("TOM", {}), ("HAT", {})]
    drums = {t: (DB.panel_knobs(ty, **kw), 48.0 + 3 * t) for t, (ty, kw) in enumerate(kinds)}
    import importlib.util                        # noqa: PLC0415
    spec = importlib.util.spec_from_file_location("organ_ref", ROOT / "scripts" / "organ_ref.py")
    OR = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(OR)
    panel = {c: int(v) for c, v in zip(OL.CONTROLS, OR.CASES["INFINITE"][0])}   # a held pipe organ preset
    chord = {6: 60.0, 7: 64.0, 8: 67.0, 9: 71.0}
    nb = 48

    def frame(b):
        f = base_frame(sound, machines, t0=DDP.TYPE, trigger=False)
        for t, (kn, note) in drums.items():
            f.header(FR.MACHINE, t, DDP.TYPE)
            for w, c_ in zip(DB.knobs_words(kn), DB.DM.CONTROLS):
                f.param(t, DB.DM.SLOTS[c_][1], w)
            f.header(FR.NOTE, t, FB.note_word(note))
            f.header(FSP.VEL_OFFSET, t, 127 << 8)
        for t, note in chord.items():
            f.header(FR.MACHINE, t, OGP.TYPE)
            if panel is not None:
                for w, ride in zip(OB.knobs_words(panel), OL.RIDES):
                    f.param(t, FSM.SLOTS[ride][1], w)
            f.header(FR.NOTE, t, FB.note_word(note))
        for t in chord:
            if b == 1:
                f.trigger(t)
        for t in drums:
            if b >= 4 and (b % 8 == 4 or (t in (2, 5) and b % 2 == 0)):
                f.trigger(t, masks=(34,))
        return f.to_bytes()
    out, ok_all = {}, True
    for K, tail in ((2, 0), (3, 0), (3, 193_333)):
        b_now = {"b": 0}

        def clock(r, K=K):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r, K=K, tail=tail):
            if tail:
                m2.poke(r.state, G.TAIL, tail)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)            # SAFE
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return frame(b)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        st = rr.get("state")
        kills = m2.word(st.state, G.KILLS) if rr["ok"] else None
        rr.pop("state", None)
        rows = {t: "" for t in chord}
        for b in range(nb):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            bufs = rr["buffers"][b] if b < len(rr.get("buffers", [])) else None
            for t in chord:
                if t in fv and V.peak(fv[t]["out"]) > 1e-4:
                    rows[t] += "x"
                elif bufs is not None and max(abs(v) for v in bufs[t]) > 1e-4:
                    rows[t] += "f"
                else:
                    rows[t] += "."
        ducks = {t: r[2:].strip(".").replace("f", ".").count("x.") for t, r in rows.items()}
        heard = all("x" in r for r in rows.values())
        key = f"K{K}" + (f" tail {tail / P:.2f} P" if tail else "")
        # (K 2: the frame has room for the chord beside the drums under HARD, and v0.56's guard still ducks it at
        # LIMIT: judged. K 3: a real overload; stage 1 keeps v0.56's rest cadence there and admission at the strike
        # (stage 2) decides it: reported)
        judged = K == 2
        good = bool(rr["ok"] and heard and (not G.BUDGET or not judged or all(n == 0 for n in ducks.values())))   # (REVIEW-v0.57 T-B1: no "or kills")
        ok_all = ok_all and good
        out[key] = {"ok": good, "ducks": ducks, "kills": kills, "rows": rows}
        print(f"    jorgan {key}: ducks {ducks}, KILLS {kills}", flush=True)
        for t, r in rows.items():
            print(f"      t{t} {r}", flush=True)
    checks = {"every block returns and the chord is heard": all("x" in "".join(o["rows"].values()) for o in out.values()),
              ("BUDGET on: at K 2 (room under HARD) the chord never ducks; K 3 (overload) reported" if G.BUDGET else
               "BUDGET off (v0.56's guard): the rows reported, not judged"): ok_all or not G.BUDGET}
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_dcrush(init, sound, machines) -> dict:
    """RIFT v0.48 diagnosis (owner, 2026-12-04: "3 notes from 7 JUNCTION tracks hit at once" sound crushed, no CPU
    sign; it should drop out cleanly): seven JUNCTION tracks (the owner's kinds: KICK, SNARE with noise, HAT, CLAP
    with hands, CYMBAL with the plunk, TOM, CYMBAL) struck together every 24 blocks, the clock moved at K x the
    instructions, SAFE and LOOSE. Per block and track: x heard, f fading, . silent. A track that goes x . x within one
    hit (FLICKER) is the crushed sound: a voice let in and out block by block. A gate step since v0.48 (its review's
    G-C1: LOOSE too, the flicker counted a hit at a time, every fade checked to start from the block before's
    last sample and end at 0)"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB           # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kinds = [("KICK", {}), ("SNARE", dict(WIRE=112)), ("HAT", dict(OPEN=60)), ("CLAP", dict(REBD=100)),
             ("CYMBAL", dict(RING=120)), ("TOM", {}), ("CYMBAL", dict(DEC=127))]
    tracks = {t: (DB.panel_knobs(ty, **kw), 48.0 + 3 * t) for t, (ty, kw) in enumerate(kinds)}
    nb, every = 50, 24
    out = {}
    fades = []                          # (v0.48 review G-C1: every fade's start against the last sample before it, and its end)
    # v0.50: K3 with the GUARD OFF, the deadline alone; and (its review's D-B1) the same with a tail measured (0.29 P poked
    # into TAIL each block), the branch a unit runs: HARD = P - TAIL - P/16
    # (v0.52, the v0.50 review's D-B1.1: and one heavy tail, 0.5 P)
    for K, mode, tail in ((2, 0, 0), (3, 0, 0), (3, 1, 0), (3, 2, 0), (3, 2, 193_333), (3, 2, 333_333)):
        b_now = {"b": 0}

        def clock(r, K=K):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        ends = []                       # RIFT v0.50: each block's end of our voices, after its MARK0 (OURS_END - MARK0)

        def at_perc(r, K=K, mode=mode, tail=tail):
            if tail:
                m2.poke(r.state, G.TAIL, tail)
            if b_now["b"] > 0:          # (the block before's: its MARK0 and OURS_END still there)
                ends.append(((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, mode)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return dd_frame(sound, machines, tracks, trig=tuple(tracks) if b % every == 2 else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        st = rr.get("state")
        skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
        rr.pop("state", None)
        rows = {t: "" for t in tracks}
        for b in range(nb):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            bufs = rr["buffers"][b] if b < len(rr.get("buffers", [])) else None
            for t in tracks:
                # x: the voice ran (its block); f: left out, its buffer fading (v0.48's ramp); .: silent
                if t in fv and V.peak(fv[t]["out"]) > 1e-4:
                    rows[t] += "x"
                elif bufs is not None and max(abs(v) for v in bufs[t]) > 1e-4:
                    rows[t] += "f"
                # the guard's fade (a ramp to 0 over the block: x heard above, as any sound): from the block before's
                # last sample, so its first is 31/32 of it (v0.48 review G-C1, G-B4)
                else:
                    rows[t] += "."
                # (read at FASCIA's tail, before the stock chain's filter and amp reshape the slot's block)
                pv = rr["fsc"][b - 1].get(t) if b else None
                if t in fv and fv[t]["out"] and pv and pv["out"] and _is_ramp(fv[t]["out"]):
                    fades.append((pv["out"][-1], fv[t]["out"][0], fv[t]["out"][-1], f"K{K} m{mode} b{b} t{t}"))
        flick = {}
        for t, r in rows.items():
            n = 0
            for h0 in range(2, nb, every):
                seg = r[h0:h0 + every].replace("f", ".").rstrip(".")
                n = max(n, seg.count("x.") if "x" in seg else 0)     # (the review's G-C1: a hit at a time)
            flick[t] = n
        key = f"K{K} {('SAFE', 'LOOSE', 'OFF')[mode]}" + (f" tail {tail / P:.2f} P" if tail else "")
        kills = m2.word(st.state, G.KILLS) if rr["ok"] else None
        # v0.52 (the v0.50 review's X-B1: HARD's two formulas, never under LIMIT): the words the last block left
        hw = {w: m2.word(st.state, getattr(G, w)) for w in ("HARD", "LIMIT", "TAIL")} if rr["ok"] else None
        hard = (P - tail - G.hard_margin(P)) if tail else (P - P // 4)
        out[key] = {"ok": rr["ok"], "skips": skips, "flicker": flick, "rows": rows, "end_max": max(ends) if ends else None,
                    "hard": max(hard, G.LIMIT_DEFAULT if not tail else 0), "kills": kills, "words": hw,
                    "instructions_per_block": rr.get("instructions", 0) // nb}
        print(f"    dcrush {key}: ok={rr['ok']} skips={skips} flicker={flick} our voices' latest end {max(ends) if ends else None:,} "
              f"(the deadline {max(hard, 0):,}), deadline kills {kills}", flush=True)
        for t, r in rows.items():
            print(f"      {kinds[t][0]:>6} {r}", flush=True)
    # RIFT v0.48: the owner's case held to: no hit let in and out (at most one gap a hit on any track), and at K2 and
    # K3 at least three tracks heard through their whole hit (from its first block to the next strike: x or f)
    def whole(row):
        n = 0
        for h0 in range(2, nb, every):
            seg = row[h0:h0 + every]
            first = next((i for i, ch in enumerate(seg) if ch == "x"), None)
            if first is not None and seg[first:min(len(seg), first + 16)].count(".") == 0:
                n += 1
        return n
    checks = {"every block returns": all(o["ok"] for o in out.values())}
    for key in ("K2 SAFE", "K3 SAFE"):
        if key in out:
            o = out[key]
            checks[f"{key}: no hit let in and out (a gap at most once a hit on any track)"] = max(o["flicker"].values()) <= 1
            need = 3 if key.startswith("K2") else 2        # (at K3 the frame holds about two of these hits)
            checks[f"{key}: at least {need} tracks heard whole, both hits"] = sum(1 for r in o["rows"].values() if whole(r) >= 2) >= need
    if "K3 LOOSE" in out:
        checks["K3 LOOSE: no hit let in and out"] = max(out["K3 LOOSE"]["flicker"].values()) <= 1
    # RIFT v0.50 (the owner, 2026-12-05: never the CPU burst): with every machine's deadline, our voices never end
    # more than DEADLINE_SLACK past the deadline (LIMIT here), however far the clock is pushed (K3: three cycles an
    # instruction); the slack is the work after a voice's last check (FASCIA's post, the walk, the sample voices)
    for key, o in out.items():
        if o.get("end_max") is not None:
            # (0.62-t14: with a tail the reserve is the guard's own, hard_margin, and an end past it is past the frame's line)
            slack = min(DEADLINE_SLACK, G.hard_margin(P)) if (o.get("words") or {}).get("TAIL") else DEADLINE_SLACK
            checks[f"{key}: our voices end by the deadline + {slack:,}"] = o["end_max"] <= o["hard"] + slack
    # (2026-12-22: with CYMBAL 2, a sixth of the old cost, no voice straddles the line of the case without a tail (nor with an eighth
    # track, tried); the two with a tail, the branch a unit runs, are asked instead, each of them)
    from dnfw.junction import names as JNm
    # (0.62-t14: at P/32 the deadline stands 20,833 cycles later and the drums are lighter, so at a tail of 0.50 P the guard's skips alone
    # keep the frame, 71 of them; one of the two cases must reach it. Each engine cut at each of its own checks is the step dlall's)
    acted = {x: out[x].get("kills") for x in (("K3 OFF",) if JNm.CYMBAL_V1 else [x for x in out if x.startswith("K3 OFF tail")]) if x in out}
    checks[f"the deadline acted in a case (a voice ended by it, KILLS): {acted}"] = any(acted.values())
    # v0.52 (the v0.51 review's X-B1: "dcrush: 0 at K2 SAFE"): where the guard keeps the frame, the deadline never fires
    checks["K2 SAFE: the deadline never fired (KILLS 0)"] = out.get("K2 SAFE", {}).get("kills") == 0
    # HARD = max(LIMIT, P - TAIL - P/16) with a tail, max(LIMIT, P - P/4) with none (perc/guard.py tail_limit),
    # from the words the guard itself left: both formulas, and never under LIMIT
    def hard_of(w):
        t, lim = w["TAIL"], w["LIMIT"]
        return max(lim, (P - t - G.hard_margin(P)) if t else (P - (P >> 2)))
    for key, o in out.items():
        w = o.get("words")
        if w:
            checks[f"{key}: HARD is its formula ({f'P - TAIL - {G.hard_margin(P)}' if w['TAIL'] else 'P - P/4'}, never under LIMIT)"] = (
                w["HARD"] == hard_of(w) and w["HARD"] >= w["LIMIT"])

    # RIFT v0.49 (REVIEW-v0.48 G-B3; Discord Q-R-2): a hit that sounds at all is heard for at least 4 blocks (no tick of
    # one block and a fade), at K2
    def shortest(row):
        n = None
        for h0 in range(2, nb, every):
            seg = row[h0:h0 + every]
            if "x" in seg:                   # the blocks heard in the hit (a single gap is the flicker check's)
                run = seg.count("x")
                n = run if n is None else min(n, run)
        return n
    def first_run(row):                 # (the v0.49 review's 2X-B1: the first hit's first unbroken run, G-B3's own symptom)
        seg = row[2:2 + every].lstrip(".f")
        return len(seg) - len(seg.lstrip("x")) if seg.startswith("x") else None
    if "K2 SAFE" in out:
        short = {kinds[t][0]: shortest(r) for t, r in out["K2 SAFE"]["rows"].items() if shortest(r) is not None}
        firsts = {kinds[t][0]: first_run(r) for t, r in out["K2 SAFE"]["rows"].items() if first_run(r) is not None}
        print(f"    dcrush K2 SAFE: each track's shortest heard hit, blocks: {short}; the first hit's first run: {firsts}", flush=True)
        checks["K2 SAFE: every hit heard at all is heard for at least 4 blocks"] = all(v >= 4 for v in short.values())
        checks["K2 SAFE: every first hit heard at all runs unbroken for at least 4 blocks (no block and a fade)"] = \
            all(v >= 4 for v in firsts.values())
    # RIFT v0.49 (Discord Q-R-1, QA's plan 1 (c): "two drum voices should fit"): two of the dearest JUNCTION tracks
    # alone (CYMBAL with the plunk, HAT open), struck together; at K2 nothing is left out
    two = {0: (DB.panel_knobs("CYMBAL", RING=120), 48.0), 1: (DB.panel_knobs("HAT", OPEN=60), 51.0)}
    b2 = {"b": 0}

    def clock2(r):
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b2["b"] + 1) * P + 2 * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc2(r):
        base = (b2["b"] + 1) * P
        m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + 2 * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, 0)
    hooks2 = {dsp.PERC_SW: at_perc2}
    hooks2.update({s_: clock2 for s_ in sites})

    def fb2(b):
        b2["b"] = b
        return dd_frame(sound, machines, two, trig=(0, 1) if b % every == 2 else ())
    r2 = run_blocks(init, fb2, nb, extra_hooks=hooks2)
    sk2 = m2.word(r2["state"].state, G.SKIPS) if r2["ok"] else None
    print(f"    dcrush two JUNCTION tracks alone, K2 SAFE: ok={r2['ok']} skips={sk2}", flush=True)
    checks["two JUNCTION tracks alone (CYMBAL plunk, HAT open), K2 SAFE: nothing left out"] = bool(r2["ok"]) and sk2 == 0
    # RIFT v0.49 (the v0.49 review's 2Q-B1; QA's plan 2 for Discord Q-R-2): one CLAP track alone, 24 hits 12 blocks
    # apart, K2 SAFE: nothing left out
    one = {0: (DB.panel_knobs("CLAP", REBD=100), 50.0)}
    b2["b"] = 0

    def fb3(b):
        b2["b"] = b
        return dd_frame(sound, machines, one, trig=(0,) if b % 12 == 2 and b < 2 + 24 * 12 else ())
    r3 = run_blocks(init, fb3, 2 + 24 * 12, extra_hooks=hooks2)
    sk3 = m2.word(r3["state"].state, G.SKIPS) if r3["ok"] else None
    print(f"    dcrush one CLAP track alone, 24 hits, K2 SAFE: ok={r3['ok']} skips={sk3}", flush=True)
    checks["one CLAP track alone, 24 hits, K2 SAFE: nothing left out"] = bool(r3["ok"]) and sk3 == 0

    def fade_ok(last, first, end, where=""):
        if last is None or not (abs(last) < 2.0):
            return abs(first) < 1e-6 and abs(end) < 1e-6
        return abs(first - last * 31 / 32) <= 1e-5 + 1e-4 * abs(last) and abs(end) <= 1e-5 + 1e-4 * abs(last)
    checks["every fade starts from the block before's last sample and ends at 0"] = all(fade_ok(*f_) for f_ in fades)
    for f_ in fades:
        if not fade_ok(*f_):
            print(f"      fade not as asked: {f_[3]}: last {f_[0]}, first {f_[1]}, end {f_[2]}", flush=True)
    print(f"    dcrush fades: {len(fades)}; checks: {checks}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


SMPCOST_DDR, SMPCOST_EST = 300, 17_000     # RIFT v0.49: a ringing ONESHOT/GRID voice a block, less the same slot with no note


def step_smpfull(init, sound, machines) -> dict:
    """2026-12-26 (SMP_FIT): ENTRY 185,000 and 222,000, K 1.28, TAIL 348,000, SAFE, one sample track, three notes (the second over the
    sounding first): each is heard from its own block or the next, our part ends by P - TAIL, and the dearest block costs less than
    SMP_FLOOR asks. Until then 64,000 was asked against LIMIT and all three were silent from ENTRY 150,000 on. Control: ENTRY
    270,000, where nothing can fit: silent, and still inside the line"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg, program as SPg        # noqa: PLC0415
    P, K, TAILP, nb, hits = 666_667, 1.28, 348_000, 48, (6, 20, 34)
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA

    def run(name, w, E, mode=0, memory=False, hits=hits, tight=None):         # TIGHT: the ENTRY of blocks 10..25 (0.62-t21, F166)
        b_now, ends, costs = {"b": 0}, [], []
        counts, undo = _count_memory() if memory else ({}, lambda: None)      # (F143: the unit's cost model, smpcost's: instructions + 0.95 x (4 L2 + 10 DDR))
        counts.update({"L1": 0, "L2": 0, "DDR": 0, "nohook": True, "on": True} if memory else {})

        def spent(r):
            return K * (getattr(r, "steps_n", 0) + (0.95 * (4 * counts["L2"] + 10 * counts["DDR"]) if memory else 0))

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b_now["b"] + 1) * P + spent(r)) & 0xFFFFFFFF)

        def at_perc(r):
            if b_now["b"]:
                ends.append((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF)
                costs.append(m2.word(r.state, G.COST_SMP) or 0)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.TAIL, TAILP)
            m2.poke(r.state, G.MARK0, (base - (tight if tight and 10 <= b_now["b"] < 26 else E)) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + spent(r)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, mode)       # SAFE 0, OFF 2
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            if memory:                         # (steps_n starts again with each block's frame, so these do too)
                counts.update({"L1": 0, "L2": 0, "DDR": 0})
            f = base_frame(sound, machines, t0=SMg.TYPE_OF[name], overrides=smp_words(w(b) if callable(w) else w), trigger=b in hits)
            f.put(SP.TEMPO_OFFSET, 120 * 120)
            return f.to_bytes()
        try:
            rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        finally:
            undo()
        pk = [max(abs(float(v)) for v in blk[0]) for blk in rr["buffers"]]
        on = [v > 3e-3 for v in pk]
        print(f"    smpfull {name} ENTRY {E} mode {mode}{' memory counted' if memory else ''}: ok {rr['ok']} {''.join('h' if x else '.' for x in on)} dearest {max(costs)} worst end {max(ends)} "
              f"(line {P - TAILP})", flush=True)
        last.update(words=costs, pk=pk, ends=ends[hits[0]:],     # (from the first note on: block 0 has the start-up's copies from DDR)
                     bits=[bytes(np.asarray(blk[0], np.float32)) for blk in rr["buffers"]])
        slow = SPg.SMP_SLOW * 4 // 5             # (F166: the word kept before a block that goes sample by sample, no block's cost)
        return rr["ok"], on, max(c for c in costs if c != slow), max(ends)
    import numpy as np                           # noqa: PLC0415
    checks, last = {}, {}
    # 0.62-t21 (the auditor's F166, F167): a ringing sample in a frame that fills up under it (room to HARD 27,400 and 17,400) plays on, SAFE and OFF, as in a
    # calm frame, bit for bit. In 0.62-t20 it was asked 25,000 (OFF 30,000) on every block, so it was refused twice and stopped until its next note
    kick, two = {SMg.SAMP_REC: 1}, (6, 34)
    run("ONESHOT", kick, 150_000, hits=two)
    calm, calm_pk = last["bits"], last["pk"]
    for tight in (235_000, 245_000):
        for mode, nm in ((0, "SAFE"), (2, "OFF")):
            ok, on, _d, end = run("ONESHOT", kick, 150_000, mode=mode, hits=two, tight=tight)
            checks[f"a ringing ONESHOT, the frame filling to {tight:,}, {nm}: every block as in a calm frame"] = ok and last["bits"] == calm and any(on[10:26])
            checks[f"... our part ends by P - TAIL (worst {end})"] = end <= P - TAILP
    ok, on, _d, end = run("ONESHOT", kick, 150_000, hits=two, tight=270_000)
    checks[f"control (filling to 270,000, no room): the note is stopped, only its fading tail left ({last['pk'][25]:.3g} of {calm_pk[25]:.3g}), and nothing is late"] = ok and last["pk"][25] < 0.2 * calm_pk[25] and end <= P - TAILP
    cases = {"ONESHOT": {SMg.SAMP_REC: 1}, "GRID": {SMg.SAMP_REC: 4}, "REPITCH": {SMg.SAMP_REC: 1, SMg.BARS_REC: 13}}
    for name, w in cases.items():
        for E in ((185_000, 222_000) if name == "ONESHOT" else (185_000,)):
            ok, on, dear, end = run(name, w, E)
            checks[f"{name} at {E:,}: each of three notes heard within two blocks"] = ok and len(on) == nb and \
                all(any(on[h:h + 3]) for h in hits)
            checks[f"{name} at {E:,}: our part ends by P - TAIL (worst {end})"] = end <= P - TAILP
            # (the word keeps one render's cost, SMP_TWICE; the dearest strike, a note over the sounding one, is two)
            checks[f"{name} at {E:,}: the dearest strike, two renders, under what a strike is asked ({2 * dear} of {SPg.SMP_FLOOR})"] = 0 < 2 * dear < SPg.SMP_FLOOR
    ok, on, _dear, end = run("ONESHOT", cases["ONESHOT"], 222_000, mode=2)
    for E in (222_000, 227_500):               # (F143: a note over the sounding one renders twice; the block after it was asked 1.25 x that, and was silent)
        _ok, _on, _d, _e = run("ONESHOT", cases["ONESHOT"], E, memory=True)
        gaps = [b for b in range(hits[0] + 1, nb) if len(_on) == nb and not _on[b]]
        checks[f"ONESHOT at {E:,}, the memory counted: no silent block from the first note on ({gaps[:6]})"] = _ok and len(_on) == nb and not gaps
        checks[f"ONESHOT at {E:,}, the memory counted: our part ends by P - TAIL (worst {_e})"] = _e <= P - TAILP
    checks["ONESHOT at 222,000 on GUARD OFF: each of three notes heard within two blocks"] = ok and all(any(on[h:h + 3]) for h in hits)
    checks[f"ONESHOT at 222,000 on GUARD OFF: our part ends by P - TAIL (worst {end})"] = end <= P - TAILP
    ok, on, _dear, end = run("ONESHOT", cases["ONESHOT"], 270_000)
    checks["control (270,000, no room): silent"] = ok and not any(on)
    checks[f"control: our part ends by P - TAIL (worst {end})"] = end <= P - TAILP
    # 0.62-t21 (the auditor's F172, REVIEW-v0.62-t21 B1, B4): the dear blocks (PLAY at REV goes sample by sample, a note over the sounding one is two renders)
    # near HARD, the memory counted: whatever starts ends inside the line, on OFF as on SAFE; and PLAY turned to REV under the note, which the cost kept from
    # the block before cannot know (asked 12,000)
    rev = {SMg.SAMP_REC: 1, SMg.PLAY_REC: 0, SMg.STRT_REC: 0}
    ok, on, _dear, end = run("ONESHOT", cases["ONESHOT"], 270_000, mode=2)
    checks["control on GUARD OFF (270,000, no room): silent"] = ok and not any(on)
    for E in (222_000, 229_000, 240_000, 258_500):    # (a strike is let in until ENTRY 229,300 or so; from there on nothing starts)
        ok, on, _dear, _end = run("ONESHOT", rev, E, mode=2, memory=True)
        end = max(last["ends"])
        checks[f"ONESHOT in reverse at {E:,} on GUARD OFF, a note over the sounding one: our part ends by P - TAIL (worst {end})"] = ok and end <= P - TAILP
        if E <= 229_000:
            checks[f"... and at {E:,} every note is heard within two blocks"] = len(on) == nb and all(max(last["pk"][h:h + 3]) > 1e-3 for h in hits)
    for mode, nm in ((0, "SAFE"), (2, "OFF")):
        for E in (240_000, 246_500):
            ok, on, _dear, end = run("ONESHOT", lambda b: rev if b >= 16 else kick, 150_000, mode=mode, hits=(6,), tight=E, memory=True)
            end = max(last["ends"])
            checks[f"PLAY turned to REV under the note, the frame at {E:,}, {nm}: our part ends by P - TAIL (worst {end})"] = ok and end <= P - TAILP
    print(f"    smpfull checks: {checks}", flush=True)
    return {"ok": bool(checks) and all(checks.values()), "checks": checks}


def step_smpcost(init, sound, machines) -> dict:
    """RIFT v0.49 (DN2 mk2 v0.86 LEAN's smpcost, ported with RIFT's own limits): the DT2 reader's coefficients are
    read from L2 (dsp.SMP_TABLES_L2, copied once from the link's DDR copy). A ringing ONESHOT and GRID voice at block
    40, less the same machine with no note at block 40: DDR accesses at most SMPCOST_DDR (v0.48: about 865, the
    table's six taps a sample from DDR) and the unit's cost model at most SMPCOST_EST; and the table in L2 equals
    the link's copy word for word"""
    from dnfw.sampler import program as SP_
    counts, undo = _count_memory()
    counts["nohook"] = True

    def last(fb):
        st = init
        for b in range(41):
            for k in ("L1", "L2", "DDR"):
                counts[k] = 0
            counts["on"] = True
            rr = run_blocks(st, lambda _b, b=b: fb(b), 1)
            counts["on"] = False
            if not rr["ok"]:
                return None, None
            st = rr["state"]
        return (rr.get("instructions", 0), counts["L2"], counts["DDR"]), st
    cases = {
        "ONESHOT": lambda tr: base_frame(sound, machines, t0=SM.TYPE_OF["ONESHOT"], overrides=smp_words(), trigger=tr).to_bytes(),
        "GRID": lambda tr: base_frame(sound, machines, t0=SM.TYPE_OF["GRID"], overrides=smp_words({SM.SAMP_REC: 4}), trigger=tr).to_bytes(),
    }
    checks, numbers = {}, {}
    try:
        for name, fb in cases.items():
            quiet, _ = last(lambda b, fb=fb: fb(False))
            ring, st = last(lambda b, fb=fb: fb(b == 1))
            if quiet is None or ring is None:
                checks[f"{name}: every block returns"] = False
                continue
            d = tuple(x - y for x, y in zip(ring, quiet))
            est = d[0] + 0.95 * (4 * d[1] + 10 * d[2])
            numbers[name] = {"instructions": d[0], "L2": d[1], "DDR": d[2], "estimate": round(est)}
            print(f"    smpcost {name} ringing less no note (instructions, L2, DDR): {d}; estimate {est:,.0f}", flush=True)
            checks[f"{name}: DDR accesses a block at most {SMPCOST_DDR}"] = d[2] <= SMPCOST_DDR
            checks[f"{name}: cost a block at most {SMPCOST_EST:,}"] = est <= SMPCOST_EST
            tb = SP_.tables_bytes()
            n = len(tb) // 4
            same = all(m2.word(st.state, dsp.SMP_TABLES_L2 + 4 * k) == struct.unpack_from("<I", tb, 4 * k)[0] for k in range(n))
            checks[f"{name}: the table in L2 is the link's, word for word, and its flag set"] = same and \
                m2.word(st.state, dsp.SMP_TABLES_L2 + 4 * n) == SM.TABLE_MAGIC
    finally:
        undo()
    print(f"    smpcost checks: {checks}", flush=True)
    return {"ok": bool(checks) and all(checks.values()), "checks": checks, "numbers": numbers}


def step_dhold(init, sound, machines) -> dict:
    """RIFT v0.48 (its review's G-B1, G-B4): one SILT note (the start sound, a bowed string) struck once and held;
    every voice left out on three blocks FAR apart (more than guard.FORGIVE run between them): the note plays on
    to the end (v0.48's first rule stopped it at the third, counted over the whole note). The same three left out IN A
    ROW: until 0.62-t18 stopped (STEAL_SHORT), silent to the end; since guard.SILT_RESTS it rests REST_HOLD blocks, silent, and plays on. Each left-out block after a block it ran
    fades; none is heard as a fade when the block before was not run"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.silt import bench as SB            # noqa: PLC0415
    from dnfw.organ import live as OL            # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    skn = SB.panel_knobs()
    gap = G.FORGIVE + 12
    late_far = (40, 40 + gap, 40 + 2 * gap)     # (SILT's note sounds from about block 27: its lines cleared first)
    nb = late_far[-1] + 20

    def frame(b):
        f = base_frame(sound, machines, t0=SLP.TYPE, trigger=False)
        for w, ride in zip(SB.knobs_words(skn), OL.RIDES):
            f.param(0, FSM.SLOTS[ride][1], w)
        f.header(FR.MACHINE, 0, SLP.TYPE)
        f.header(FR.NOTE, 0, FB.note_word(48.0))
        f.header(FSP.VEL_OFFSET, 0, 100 << 8)
        if b == 1:
            f.trigger(0, masks=(34,))
        return f.to_bytes()

    out = {}
    for name, late in (("far apart", late_far), ("in a row (control)", (40, 41, 42))):
        b_now = {"b": 0}

        def clock(r):
            base = (b_now["b"] + 1) * P
            extra = 3 * P if b_now["b"] in late else 0
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + extra + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)
            if os.environ.get("DHOLD_DEBUG") and 36 <= b_now["b"] <= 44:
                print(f"      b{b_now['b']}: BLOCKS {m2.word(r.state, G.BLOCKS)} AT {m2.word(r.state, G.AT)} RUN {m2.word(r.state, G.RUN)}"
                      f" LASTS {m2.word(r.state, G.LASTS):#x}", flush=True)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return frame(b)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        skips = m2.word(rr["state"].state, G.SKIPS) if rr["ok"] and rr.get("state") else None
        rr.pop("state", None)
        row = ""
        fs_ = rr.get("fsc", [])                 # (at FASCIA's tail: before the stock chain reshapes the block)
        ramps = [b for b in range(1, len(fs_)) if 0 in fs_[b] and fs_[b][0]["out"] and _is_ramp(fs_[b][0]["out"])]
        for b in range(nb):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            bufs = rr["buffers"][b] if b < len(rr.get("buffers", [])) else None
            if 0 in fv and V.peak(fv[0]["out"]) > 1e-4:
                row += "x"
            elif bufs is not None and max(abs(v) for v in bufs[0]) > 1e-4:
                row += "f"
            else:
                row += "."
        out[name] = {"ok": rr["ok"], "row": row, "late": list(late), "skips": skips, "ramps": ramps}
        print(f"    dhold {name} (left out at {late}): ok={rr['ok']} skips={skips} fades at {ramps}", flush=True)
        if late[1] == late[0] + 1:              # (what the stopped voice's buffer holds after: its own fade, never a repeat)
            bb_ = rr.get("buffers", [])
            print("      after the stop, peak and first sample a block: " + " ".join(
                f"{b}:{max(abs(v) for v in bb_[b][0]):.2e}/{bb_[b][0][0]:+.2e}" for b in range(40, min(len(bb_), 76))), flush=True)
            out[name]["repeats"] = sum(1 for b in range(42, len(bb_)) if any(bb_[b][0]) and bb_[b][0] == bb_[b - 1][0])
        print(f"      SILT {row}", flush=True)
    far, ctl = out["far apart"]["row"], out["in a row (control)"]["row"]
    checks = {"every block returns": all(o["ok"] for o in out.values()),
              # (a late block shows in the next block's buffer: the frame is built a block ahead)
              "far apart: each late block left the note out (a fade), and only those":
                  out["far apart"]["skips"] == 3 and len(out["far apart"]["ramps"]) == 3
                  and all(any(r in (b, b + 1) for r in out["far apart"]["ramps"]) for b in late_far),
              "far apart: the note heard to the end": far[-10:] == "x" * 10,
              "in a row: one fade (the first), none after (the voice ran not the block before)":
                  len(out["in a row (control)"]["ramps"]) == 1 and out["in a row (control)"]["ramps"][0] in (40, 41),
              ("in a row: silent for its rest, then heard to the end" if G.SILT_RESTS else "in a row (the control): stopped, silent to the end"):
                  ("x" not in ctl[44:40 + G.REST_HOLD] and "." not in ctl[40 + G.REST_HOLD + 12:].replace("f", ".")
                   if G.SILT_RESTS else "x" not in ctl[44:]),
              "in a row: the stopped slot's buffer never repeats a block": out["in a row (control)"].get("repeats", 0) == 0,
              "both: heard before the first late block": far[39] == "x" and ctl[39] == "x"}
    print(f"    dhold checks: {checks}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_qr12(init, sound, machines) -> dict:
    """RIFT v0.52 (Discord Q-R-12, a second report of Q-R-11; QA's note of 2026-12-07; the v0.52 review's Q-B1, N-B1):
    FASCIA and STRATA "disappear shortly after being selected ... upon interacting with any other track". FASCIA (a pad)
    on track 4 and STRATA on track 1 struck at block 2 and held; FASCIA on tracks 2 and 3 struck from block 36 to 115
    (80 blocks: a steal, at STEAL_AT 64, can happen); SILT on track 0 struck at 2 (its lines clear over 24 blocks) and released at 60, under that load;
    fresh notes on tracks 4 and 1 at 160 (the others' rings over by about 140). The clock at K x the instructions: K 1 SAFE, K 2 SAFE and LOOSE, K 3 SAFE
    and OFF. Held: at K 1 the held notes heard through the others and on after them; at every K the fresh notes
    heard (track 4 not at K 3: a FASCIA pad alone does not fit that frame); and SILT released under load rests (N-B1:
    v0.32..v0.51 lost a note-off that came on a left-out block, and the bow went on). No negative control in the step:
    KEPT_OFF's off position is v0.51 (its SILT row at K 2 bows to the end)"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.strata import bench as STB          # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    pad = fsc_audition()["08_glass_harmonica"][0]
    other = fsc_audition()["20_snare_wires"][0]
    skn = STB.panel_knobs()
    from dnfw.silt import bench as SIB            # noqa: PLC0415
    sil = SIB.panel_knobs()
    nb = 180

    def frame(b):
        trig = [t for t, on in ((4, b in (2, 160)), (1, b in (2, 160)), (2, 36 <= b < 116 and b % 4 == 0),
                                 (3, 36 <= b < 116 and b % 4 == 2), (0, b == 2)) if on]
        offs = [0] if b == 60 else []             # (the v0.52 review's N-B1: a note-off under load)
        return st_frame(sound, machines, {1: (skn, 48.0)}, trig=trig, offs=offs, silts={0: (sil, 50.0)},
                        fascias={4: (pad, 55.0, 0.9), 2: (other, 60.0 + (b // 4) % 5, 0.9), 3: (other, 64.0 + (b // 4) % 3, 0.9)})
    out, checks = {}, {}
    for K, mode in ((1, 0), (2, 0), (2, 1), (3, 0), (3, 2)):
        b_now = {"b": 0}

        def clock(r, K=K):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r, K=K, mode=mode):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, mode)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return frame(b)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        rows = {t: "" for t in range(5)}
        for b in range(nb):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            for t in range(5):
                rows[t] += "x" if t in fv and V.peak(fv[t]["out"]) > 1e-4 else "."
        speak = [V.peak(rr["fsc"][b][0]["out"]) if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] else 0.0 for b in range(nb)]
        key = f"K{K} {('SAFE', 'LOOSE', 'OFF')[mode]}"
        out[key] = {"ok": rr["ok"], "rows": rows}
        print(f"    qr12 {key}: ok={rr['ok']}", flush=True)
        for t, r_ in rows.items():
            print(f"      t{t} {('SILT tapped', 'STRATA', 'FASCIA other', 'FASCIA other', 'FASCIA pad')[t]:>12} {r_}", flush=True)
        checks[f"{key}: every block returns"] = rr["ok"]
        for t in (4, 1):
            if K == 1:                           # (at K 2 the pad and STRATA alone do not both fit: the pad waits; the walk's fairness is QA's)
                checks[f"{key}: track {t}'s held note heard on once the other tracks stop (no new note)"] = rows[t][145:160].count("x") >= 8
            if K < 3 or (t == 1 and mode == 2):  # (at K 3 a FASCIA pad alone does not fit the frame; v0.52, QA's Finding A: with a late
                                                 # FASCIA voice no longer silent for its note, at K 3 SAFE the frame holds the pad's fresh note
                                                 # and the ringing others, and STRATA's waits: the walk's fairness, v0.53)
                checks[f"{key}: track {t} heard after its fresh note"] = rows[t][160:170].count("x") >= 5
        # the v0.52 review's N-B1: SILT released at block 40, under the others' load: it rests (silent at the end, and heard before 36); before
        # v0.52 a note-off on a block the guard left it out was lost and the bow went on
        checks[f"{key}: SILT heard before the load"] = rows[0][26:36].count("x") >= 5
        # (v0.52: SILT now with its panel's knobs, as the frame meant (st_frame's SILT block had landed in ct_frame): its
        # release outlasts the run, so "rests" is its level at most half what it bowed at by the end: the live model alone, unloaded, is at 0.25 by then; a note-off lost bows on at its level)
        bowed, tail_ = max(speak[26:60] or [0.0]), max(speak[160:180] or [0.0])
        out[key]["silt_bowed_tail"] = (bowed, tail_)
        # 2026-12-19: SILT's long tail (silt.live.LONG_TAIL) rings on past 180 where nothing steals it (K 1 and 3, SAFE: 0.94 of
        # its bowed level), so the note-off's delivery is read from the DSP's own gate word, 0 from block 70 to the end; a
        # lost note-off bows on (gate 1). The old reading, half its bowed level by the end, still passes where it holds
        gates = [rr["fsc"][b][0].get("gate") for b in range(70, nb) if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b]]
        released = bool(gates) and all(g == 0 for g in gates)
        out[key]["silt_gate_after_70"] = sorted(set(gates))
        checks[f"{key}: SILT released under load fades (half its bowed level or less by the end, or its gate 0 and not louder)"] = \
            bowed > 0 and (tail_ <= 0.5 * bowed or (released and tail_ <= bowed))
        if K == 1:
            for t in (4, 1):
                checks[f"{key}: track {t} heard through the other track's notes (normal load)"] = (
                    rows[t][36:116].count("x") >= 64)    # (v0.52, Finding A: the pad left out every other block while SILT bows, 69 of 80)
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_soak(init, sound, machines, seed: int = 1, nb: int = 300) -> dict:
    """Stabilization: a randomized session at K 1 (no overload). Sixteen tracks; each block, at random, a track's machine
    changes (FASCIA, STRATA, SILT or a stock machine), notes start and stop, FASCIA's sound changes. Asked of every block:
    it returns; every RIFT voice equals its model (output and state, on the DSP's own memory); every output sample is
    finite; nothing is wiped (BLOWN) and the deadline ends nothing (KILLS). A held FASCIA note on a sustained sound is
    heard on every block from its note to its note-off (a voice the guard has no reason to touch, at K 1)."""
    import random
    from dnfw.perc import guard as G
    from dnfw.strata import bench as STB          # noqa: PLC0415
    from dnfw.silt import bench as SIB            # noqa: PLC0415
    rnd = random.Random(seed)
    pads = fsc_audition()
    names = sorted(pads)
    held_pad = pads["08_glass_harmonica"][0]
    mach = {t: rnd.choice(("fascia", "strata", "silt", "stock")) for t in range(16)}
    panel = {t: pads[rnd.choice(names)][0] for t in range(16)}
    note = {t: float(rnd.choice((43, 48, 55, 60, 67))) for t in range(16)}
    held = {}                                     # t -> (first block, note-off block): the sustained FASCIA note on track 4
    events = []                                   # per block: (trig, offs, snapshot of the tracks)
    for b in range(nb):
        trig, offs = [], []
        for t in range(16):
            if t == 4:
                continue
            r = rnd.random()
            if r < 0.02:
                mach[t] = rnd.choice(("fascia", "strata", "silt", "stock"))
            elif r < 0.06:
                trig.append(t)
                note[t] = float(rnd.choice((43, 48, 55, 60, 67, 72)))
            elif r < 0.08:
                offs.append(t)
            elif r < 0.09:
                panel[t] = pads[rnd.choice(names)][0]
        if b % 100 == 5:
            trig.append(4)
            held[b] = b + 80
        if b % 100 == 85:
            offs.append(4)
        events.append((trig, offs, dict(mach), dict(panel), dict(note)))
    skn, sil = STB.panel_knobs(DETH=127), SIB.panel_knobs()

    def fb(b):
        trig, offs, m, pn, nt = events[b]
        fas = {t: (pn[t], nt[t], 0.9) for t in range(16) if t != 4 and m[t] == "fascia"}
        fas[4] = (held_pad, 55.0, 0.9)
        spl = {t: (skn, nt[t]) for t in range(16) if t != 4 and m[t] == "strata"}
        sil_ = {t: (sil, nt[t]) for t in range(16) if t != 4 and m[t] == "silt"}
        return st_frame(sound, machines, spl, trig=trig, fascias=fas, offs=offs, silts=sil_)
    rr = run_blocks(init, fb, nb)
    state = rr.pop("state", None)
    checks = {"every block returns": rr["ok"]}
    om = sm = nonfinite = 0
    row = ""
    for b, blk in enumerate(rr.get("fsc", [])):
        for t, v in blk.items():
            om += v["out_mismatches"]
            sm += v["state_mismatches"]
            nonfinite += sum(1 for w in v.get("bits", []) if (w >> 23) & 0xFF == 0xFF)
        row += "x" if 4 in blk and V.peak(blk[4]["out"]) > 1e-4 else "."
    checks["every RIFT voice equals its model, every block (output and state)"] = rr["ok"] and om == 0 and sm == 0
    checks["every output sample finite"] = rr["ok"] and nonfinite == 0
    if state is not None:
        st_ = getattr(state, "state", state)
        blown, kills = m2.word(st_, G.BLOWN_COUNT), m2.word(st_, G.KILLS)
        checks["nothing wiped (BLOWN_COUNT 0)"] = blown == 0
        checks["the deadline ended nothing (KILLS 0)"] = kills == 0
    else:
        blown = kills = None
    for a, z in held.items():
        if z <= nb:
            checks[f"the held pad on track 4 heard on every block from {a + 2} to {z}"] = row[a + 2:z].count("x") == z - a - 2
    print(f"    soak seed {seed}: ok={rr['ok']} mismatches {om}/{sm} nonfinite {nonfinite} blown {blown} kills {kills}", flush=True)
    print(f"    track 4: {row}", flush=True)
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"seed": seed, "blocks": nb, "out_mismatches": om, "state_mismatches": sm, "nonfinite": nonfinite,
                        "blown": blown, "kills": kills, "row4": row}}


def lsoak_frame(sound, machines, tracks: dict, trig=(), offs=()) -> bytes:
    """the long soak's frame: TRACKS = {t: (kind, knobs or panel, note)}, kind one of LSOAK_KINDS or "stock" (FM Tone,
    as base_frame leaves a track). Every walk machine's header, knobs and note as its own frame helper writes them"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.organ import bench as OB, live as OL   # noqa: PLC0415
    from dnfw.silt import bench as SIB           # noqa: PLC0415
    from dnfw.ligature import bench as LB        # noqa: PLC0415
    from dnfw.junction import bench as DB        # noqa: PLC0415
    from dnfw.contour import bench as CB         # noqa: PLC0415
    from dnfw.spall import bench as SPB          # noqa: PLC0415
    from dnfw.strata import bench as STB         # noqa: PLC0415
    walk = {"organ": (OGP.TYPE, OB.knobs_words, OL.RIDES), "silt": (SLP.TYPE, SIB.knobs_words, OL.RIDES),
            "ligature": (LGP.TYPE, LB.knobs_words, OL.RIDES), "junction": (DDP.TYPE, DB.knobs_words, DB.RIDES),
            "contour": (CTP.TYPE, CB.knobs_words, CB.RIDES), "spall": (SPLP.TYPE, SPB.knobs_words, SPB.RIDES),
            "strata": (STRP.TYPE, STB.knobs_words, STB.RIDES)}
    # 2026-12-26: the sample machines and SMEAR, by a replayed pattern only (LSOAK_KINDS, the seeded runs, stays as it was)
    smp = {"oneshot": (SM.TYPE_OF["ONESHOT"], smp_words({SM.SAMP_REC: 1})), "grid": (SM.TYPE_OF["GRID"], smp_words({SM.SAMP_REC: 4})),
           "smear": (SMR, smr_words(dict(BLND=64))), "smeargrn": (SMR, smr_words(dict(BLND=127, DENS=127, OVLP=127))),
           # 2026-12-29 (the owner's goal: 8 RIFT machines beside 8 sample machines; pat_8x8): FLEX on a pool sample, as no buffer is recorded here
           "stretch": (SM.TYPE_OF["STRETCH"], smp_words()), "repitch": (SM.TYPE_OF["REPITCH"], smp_words()),
           "slice": (SM.TYPE_OF["SLICE"], smp_words({SM.SAMP_REC: 4})), "flex": (SM.TYPE_OF["FLEX"], smp_words())}
    k0 = tracks.get(0, ("stock",))[0]
    t0 = FSM.TYPE if k0 == "fascia" else walk[k0][0] if k0 in walk else smp[k0][0] if k0 in smp else 5
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, (kind, kn, note) in tracks.items():
        if kind == "fascia":
            f.header(FR.MACHINE, t, FSM.TYPE)
            fsc_params(f, t, kn)
            f.header(FR.NOTE, t, FB.note_word(note))
            f.header(FSP.VEL_OFFSET, t, FB.vel_word(0.9))
        elif kind in smp:
            f.header(FR.MACHINE, t, smp[kind][0])
            f.header(FR.NOTE, t, 0x3C00)
            for slot, w in smp[kind][1].items():
                f.param(t, slot, w)
        elif kind in walk:
            typ, words, rides = walk[kind]
            f.header(FR.MACHINE, t, typ)
            if typ == SLP.TYPE:                  # 2026-12-19: SILT's TUNE at 0, as a unit's (sl_frame)
                f.param(t, 25, 0x4000)
            for w, ride in zip(words(kn), rides):
                f.param(t, own_slot(typ, ride), w)
            if kind == "strata" and LSOAK_FIELD:
                from dnfw.strata import machines as STM     # noqa: PLC0415
                f.param(t, STM.FIELD_SLOT, STM.FIELD_MARK)
            f.header(FR.NOTE, t, FB.note_word(note))
            f.header(FSP.VEL_OFFSET, t, 110 << 8)
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in offs:
        f.trigger(t, masks=(36,))
    if any(v[0] in ("stretch", "repitch", "slice", "flex") for v in tracks.values()):
        f.put(SP.TEMPO_OFFSET, 120 * 120)            # (they follow the tempo; the older patterns' frames stay as they were)
    return f.to_bytes()


LSOAK_SMP = ("oneshot", "grid", "stretch", "repitch", "slice", "flex")
# LSOAK_STRATA="EROD=110,COHE=94": every STRATA in the soak on this panel (2026-12-30, FIELD's 8 + 8)
LSOAK_FIELD = os.environ.get("LSOAK_FIELD") == "1"    # every STRATA in the soak on STRATA FIELD (its mark set; a DNFW_FIELD=1 build)
LSOAK_STR = {a_: int(b_) for a_, b_ in (x_.split("=") for x_ in os.environ.get("LSOAK_STRATA", "").split(",") if x_)}
LSOAK_KINDS = tuple(k for k in ("fascia", "organ", "silt", "ligature", "junction", "contour", "spall", "strata", "stock")
                    if k != "ligature" or __import__("dnfw.ligature.machines", fromlist=["x"]).ON_DSP)   # (2026-12-20: ON_DSP)


def step_lsoak(init, sound, machines) -> dict:
    """Stabilization plan, the long soak (not a gate step: ~2.5 s a block in the runner; run overnight, one process a
    K): sixteen tracks, each block at random a track's machine changes among every RIFT walk machine and a stock one,
    notes start and stop, a FASCIA track's sound changes, for LSOAK_BLOCKS blocks (10,000) at a clock of LSOAK_K
    cycles an instruction (1, 2 or 3: 3 is past what any unit measured), on SAFE, the frame P. Run in chunks of
    LSOAK_CHUNK blocks, the DSP's state carried over (and the first chunk's stack top). Asked of every block: it
    returns; every output sample finite; nothing wiped (BLOWN_COUNT 0); our voices end inside the frame (OURS_END -
    MARK0 < P: a block past it is a lost frame). At K 1 also: every RIFT voice equals its model, and the deadline
    ends nothing (KILLS 0). Reported: the worst end, KILLS and SKIPS (at K 2..3 the guard is meant to leave voices out)."""
    import random
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.organ import bench as OB           # noqa: PLC0415
    from dnfw.silt import bench as SIB           # noqa: PLC0415
    from dnfw.ligature import bench as LB        # noqa: PLC0415
    from dnfw.junction import bench as DB        # noqa: PLC0415
    from dnfw.contour import bench as CB         # noqa: PLC0415
    from dnfw.spall import bench as SPB          # noqa: PLC0415
    from dnfw.strata import bench as STB         # noqa: PLC0415
    # 2026-12-19 (the Stability Auditor's F90): LSOAK_UNIT=1, the unit's figures: TAIL 348,000 poked, ENTRY drawn per
    # chunk (120,000 .. 185,000; a busy block at 215,000 now and then), K 1.28 by default; the frame check against
    # P - TAIL (asserted at K <= 1.28, reported above); no model check (the guard acts); then a coda: 64 calm blocks
    # (ENTRY 100,000, K 1, no events) and every RIFT track struck once, 4 blocks apart: each heard within 3 blocks.
    # LSOAK_GMODE: 0 SAFE (default), 1 LOOSE, 2 OFF. Without LSOAK_UNIT: the model-equality soak, as before
    unit = os.environ.get("LSOAK_UNIT") == "1"
    K = float(os.environ.get("LSOAK_K", "1.28" if unit else "1"))
    gmode = int(os.environ.get("LSOAK_GMODE", "0"))
    # LSOAK_REST=1 (0.62-t15): a project that sends nothing to chorus, delay or reverb: they rest (their silent-block counts set there), and the unit's tail
    # is less what they take: LSOAK_FX, 50,000 by default (39,137 instructions x 1.28, no memory wait counted: scripts/fx_cost.py)
    fxr = os.environ.get("LSOAK_REST") == "1" and dsp.FXREST
    TAILP = (int(os.environ.get("LSOAK_TAIL", "348000")) - (int(os.environ.get("LSOAK_FX", "50000")) if fxr else 0)) if unit else 0
    nb = int(os.environ.get("LSOAK_BLOCKS", "10000"))
    chunk = int(os.environ.get("LSOAK_CHUNK", "250"))
    seed = int(os.environ.get("LSOAK_SEED", "1"))
    P = 666_667
    rnd = random.Random(seed)
    pads = fsc_audition()
    names = sorted(pads)
    jtypes = ("KICK", "SNARE", "HAT", "CLAP", "TOM", "CYMBAL")

    def knobs(kind):
        if kind == "fascia":
            return pads[rnd.choice(names)][0]
        return {"organ": lambda: dict(OB.DEFAULTS), "silt": SIB.panel_knobs, "ligature": LB.panel_knobs,
                "junction": lambda: DB.panel_knobs(rnd.choice(jtypes)), "contour": CB.panel_knobs,
                "spall": SPB.panel_knobs, "strata": lambda: STB.panel_knobs(**{"DETH": 127, **LSOAK_STR})}.get(kind, lambda: None)()
    kind = {t: rnd.choice(LSOAK_KINDS) for t in range(16)}
    kn = {t: knobs(kind[t]) for t in range(16)}
    note = {t: float(rnd.choice((43, 48, 55, 60, 67))) for t in range(16)}
    events = []
    # 2026-12-20 (HEADROOM 1-B, the hostile-player bench): LSOAK_REPLAY, a JSON file of events (scripts/hostile_bench.py:
    # [[trig, offs, {track: [kind, knobs, note]}], ...] a block each) played in place of the seeded ones (its length is
    # the run's); LSOAK_DUMP, the events this run plays written to that file (any run replayable)
    rp = os.environ.get("LSOAK_REPLAY")
    if rp:
        # a track's knobs in a replay: a list or dict as written; for FASCIA a pad's name (fsc_audition), for JUNCTION
        # its type's name, None the machine's defaults (STRATA at DETH 127, as here)
        def resolve(kind_, k_):
            if isinstance(k_, str):
                return pads[k_][0] if kind_ == "fascia" else DB.panel_knobs(k_)
            if k_ is None:
                return {"fascia": lambda: pads[names[0]][0], "organ": lambda: dict(OB.DEFAULTS), "silt": SIB.panel_knobs,
                        "ligature": LB.panel_knobs, "junction": lambda: DB.panel_knobs("KICK"), "contour": CB.panel_knobs,
                        "spall": SPB.panel_knobs, "strata": lambda: STB.panel_knobs(**{"DETH": 127, **LSOAK_STR})}.get(kind_, lambda: None)()
            return k_
        events = [(list(tr_), list(of_), {int(t_): (v_[0], resolve(v_[0], v_[1]), float(v_[2])) for t_, v_ in tk_.items()})
                  for tr_, of_, tk_ in json.loads(pathlib.Path(rp).read_text())["events"]]
        nb = len(events)
    for b in range(0 if rp else nb):
        trig, offs = [], []
        for t in range(16):
            r = rnd.random()
            if r < 0.01:
                kind[t] = rnd.choice(LSOAK_KINDS)
                kn[t] = knobs(kind[t])
            elif r < 0.05:
                trig.append(t)
                note[t] = float(rnd.choice((36, 43, 48, 55, 60, 67, 72)))
            elif r < 0.07:
                offs.append(t)
            elif r < 0.075 and kind[t] == "fascia":
                kn[t] = knobs("fascia")
        events.append((trig, offs, {t: (kind[t], kn[t], note[t]) for t in range(16) if kind[t] != "stock"}))
    if os.environ.get("LSOAK_DUMP"):
        pathlib.Path(os.environ["LSOAK_DUMP"]).write_text(json.dumps(
            {"seed": seed, "events": [[tr_, of_, {str(t_): list(v_) for t_, v_ in tk_.items()}] for tr_, of_, tk_ in events]}))
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia")) | set(_after_emuclk("smear"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    cur = {"b": 0, "K": K, "E": 0}
    erng = random.Random(seed + 7919)               # (unit) the entries: their own stream, so the events stay the seed's
    entry_of = {}                                   # block -> ENTRY (unit)

    # LSOAK_CLOCK=A-B: every read of the clock in the blocks A..B, its time from the frame's start, the instruction and the cost words changed since
    # LSOAK_MEM=A,F (2026-12-29; F160): the unit's memory on the clock: A cycles a DDR access and F a line fill of a data cache of 128 sets of 2 ways of 64
    # bytes, cold at each block, from our entry on (ENTRY and TAIL are the unit's own figures). 34,160 fit the owner's three photos of 0.62-t18; a fit, no proof
    mem_p = [float(x) for x in os.environ["LSOAK_MEM"].split(",")] if os.environ.get("LSOAK_MEM") else None
    mem_c, mem_undo, mem_s = None, None, {"sets": {}, "fills": 0}
    if mem_p:
        mem_c, mem_undo = _count_memory()

        def csim_(a):
            if a < 0x80000000:
                return
            ln = a >> 6
            ws = mem_s["sets"].setdefault(ln % 128, [])
            if ln in ws:
                ws.remove(ln)
            else:
                mem_s["fills"] += 1
            ws.append(ln)
            if len(ws) > 2:
                ws.pop(0)
        mem_c["csim"] = csim_

    def waited():
        return mem_p[0] * mem_c["DDR"] + mem_p[1] * mem_s["fills"] if mem_p else 0
    ck = [int(x) for x in os.environ["LSOAK_CLOCK"].split("-")] if os.environ.get("LSOAK_CLOCK") else None
    seen_cost = {}
    prof_b, prof_s = int(os.environ.get("LSOAK_PROF", "-1")), {}

    # 2026-12-29: ENTRY on a unit is MARK - MARK0, read as our part begins: stock's share before it is in it. Until today stock's instructions of the
    # block (about 24,000, 31,000 cycles) came on top: at LSOAK_ENTRY 150,000 the guard read 181,044. LSOAK_OLDENTRY=1: as then
    n0_ = {"n": 0}

    def clock(r, at_=0):
        if prof_b == cur["b"] and mem_p and "mhist" in mem_c:          # LSOAK_PROF=B (2026-12-29): what our part does in block B before its first voice
            h_ = mem_c.pop("mhist")
            print(f"      prof b{cur['b']}: {getattr(r, 'steps_n', 0) - prof_s['n0']} instructions, DDR {mem_c['DDR']}, L2 {mem_c['L2']}, line fills {mem_s['fills']}", flush=True)
            for (pc_, g_), n_ in sorted(h_.items(), key=lambda x: -x[1])[:60]:
                print(f"      prof pc {pc_ or 0:#x} {g_} {n_}", flush=True)
        base = (cur["b"] + 1) * P + (entry_of.get(cur["b"], cur["E"]) if unit else 0)       # (our entry: the tick is regular)
        now = int(base + cur["K"] * (getattr(r, "steps_n", 0) - n0_["n"]) + waited())
        if ck and ck[0] <= cur["b"] <= ck[1]:
            cw = [(m2.word(r.state, FSC_L.cost + 4 * t_) or 0) & 0xFFFFF for t_ in range(16)]
            chg_ = {t_: v_ for t_, v_ in enumerate(cw) if seen_cost.get(t_) != v_}
            seen_cost.update(chg_)
            print(f"      clock b{cur['b']} {now - ((m2.word(r.state, G.MARK0) or 0) & 0xFFFFFFFF)} at {at_:#x} limit {m2.word(r.state, G.LIMIT)} cost {chg_}", flush=True)
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(now & 0xFFFFFFFF)

    def at_perc(r):
        base = (cur["b"] + 1) * P + (entry_of.get(cur["b"], cur["E"]) if unit else 0)       # (our entry: the tick is regular)
        e_ = entry_of.get(cur["b"], cur["E"]) if unit else 0
        m2.poke(r.state, G.MARK0, (base - e_) & 0xFFFFFFFF)
        if mem_p:
            mem_c.update(DDR=0, L2=0, L1=0, on=True)
            mem_s.update(sets={}, fills=0)
            if prof_b == cur["b"]:
                mem_c["mhist"], prof_s["n0"] = {}, getattr(r, "steps_n", 0)
                print(f"      prof entry b{cur['b']}: {prof_s['n0']} instructions before our part, MARK - MARK0 will read {e_ + cur['K'] * prof_s['n0']:.0f}, the entry asked for {e_}", flush=True)
        if not os.environ.get("LSOAK_OLDENTRY"):
            n0_["n"] = getattr(r, "steps_n", 0)
        m2.poke(r.state, G.MARK, int(base + cur["K"] * (getattr(r, "steps_n", 0) - n0_["n"])) & 0xFFFFFFFF)
        if TAILP:
            m2.poke(r.state, G.TAIL, TAILP)
        if fxr:
            from dnfw.waverider import fxrest as FX     # noqa: PLC0415
            for k_, e_x in enumerate(FX.EFFECTS):
                m2.poke(r.state, FX.rec(k_) + 4 * FX.R_AGE, e_x.need)
        if cur["b"] == 0:
            m2.poke(r.state, G.PREV, (base - e_ - P) & 0xFFFFFFFF)       # (the last frame's start, a frame before this one's: without e_ the
            #                                                              guard refused the reading and block 0 ran on LIMIT_DEFAULT)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, gmode)           # SAFE (LSOAK_GMODE)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: (lambda r, s_=s_: clock(r, s_)) for s_ in sites})
    state, i7 = init, m2.word_reg(init, "I7")
    tot = {"om": 0, "sm": 0, "nonfinite": 0, "worst_end": 0, "over": 0, "blocks": 0, "halt": None}
    # 2026-12-19 (the fresh-eyes session's F2): the model has no guard, so a slot the guard left out (SKIPMASK, read as
    # the block ends) or a block the deadline cut (KILLS rising) differs from it by construction. The model starts each
    # block from the DSP's own memory, so only that block is left out of the model check, counted in "excused".
    marks = {}                                       # block -> (SKIPMASK, KILLS) as it ended
    trace = {} if os.environ.get("LSOAK_TRACE") else None       # (HEADROOM 1-F) a block's guard words, for the host replay
    mism = []                                        # (block, track, out mismatches, state mismatches), nonzero only
    t_start = time.time()
    line = P - TAILP if unit else P
    for c0 in range(0, nb, chunk):
        n = min(chunk, nb - c0)
        ends = {}
        if unit:
            e_c = erng.choice((120_000, 150_000, 170_000, 185_000))
            fixed_e = int(os.environ.get("LSOAK_ENTRY", "0"))       # (a diagnostic: every block at this ENTRY)
            for b_ in range(c0, c0 + n):
                entry_of[b_] = 215_000 if erng.random() < 0.02 else e_c
                if fixed_e:
                    entry_of[b_] = fixed_e
                # Fresh Eyes 2 (2026-12-23): LSOAK_PARKED=N models park.asm on a unit: N of the project's stock voices are idle
                # and parked, so the stock's part before our entry is N x 12,437 cycles shorter (audit_park_trial.py on this
                # image: 11,113 instructions and 352 DDR reads a parked FM TONE voice a block, the fitted clock), plus park.asm's
                # own 468; never under 20,000 (the owner's FUNC line with no stock voice running: ENT 20K)
                if os.environ.get("LSOAK_PARKED"):
                    entry_of[b_] = max(20_000, entry_of[b_] - 12_437 * int(os.environ["LSOAK_PARKED"]) + 468)

        def fb(b, c0=c0):
            cur["b"] = c0 + b
            trig, offs, tr = events[c0 + b]
            return lsoak_frame(sound, machines, tr, trig=trig, offs=offs)

        def at_dispatch(r):                          # the last block's end against its start, read as the next begins
            if cur["b"]:
                ends.setdefault(cur["b"] - 1, ((m2.word(r.state, G.OURS_END) or 0)
                                                - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF)
                marks.setdefault(cur["b"] - 1, (m2.word(r.state, G.SKIPMASK) or 0, m2.word(r.state, G.KILLS) or 0))
                if trace is not None and cur["b"] - 1 not in trace:     # (HEADROOM 1-F) the guard's view of that block
                    w_ = lambda a_: (m2.word(r.state, a_) or 0) & 0xFFFFFFFF                      # noqa: E731
                    b_ = cur["b"] - 1
                    trace[b_] = {"entry": entry_of.get(b_, 0), "end": ends[b_], "tail": w_(G.TAIL), "limit": w_(G.LIMIT),
                                 "reserve": w_(G.RESERVE), "skipmask": w_(G.SKIPMASK), "kills": w_(G.KILLS),
                                 "skips": w_(G.SKIPS),
                                 "cost": [w_({**{k_: G.COST_SMP for k_ in LSOAK_SMP}, "smear": dsp.SMEAR_MBOX + 16 * 128,
                                              "smeargrn": dsp.SMEAR_MBOX + 16 * 128}.get(events[b_][2].get(t_, ("stock",))[0], FSC_L.cost) + 4 * t_)
                                          & 0xFFFFF for t_ in range(16)],
                                 "costw": [w_(FSC_L.cost + 4 * t_) for t_ in range(16)],
                                 "strikes": [w_(FSC_L.strikes + 4 * t_) for t_ in range(16)],
                                 "stolen": [w_(FSC_L.stolen + 4 * t_) for t_ in range(16)],
                                 "whole": [w_(FSC_L.whole + 4 * t_) for t_ in range(16)],
                                 "son": [w_(dsp.SMP_STATE_DM + 128 * t_) for t_ in range(16)],     # a sample voice's "on"
                                 "words": {"HARD": w_(G.HARD), "LASTBITS": w_(G.LASTBITS), "TRIGPREV": w_(G.TRIGPREV), "LASTSTRIKE": w_(G.LASTSTRIKE)},
                                 "struck": [[t_, events[b_][2].get(t_, ("stock",))[0]] for t_ in events[b_][0]],
                                 "offs": list(events[b_][1]),
                                 "kinds": {str(t_): v_[0] for t_, v_ in events[b_][2].items()}}
        rr = run_blocks(state, fb, n, extra_hooks={**hooks, m3.DISPATCH: at_dispatch}, i7=i7)
        st = rr.pop("state", None)
        if not rr["ok"]:
            tot["halt"] = f"block {c0 + rr.get('blocks', 0)}: {rr.get('halt')}"
            break
        state = st
        for k_b, blk in enumerate(rr.get("fsc", [])):
            for t, v in blk.items():
                if v["out_mismatches"] or v["state_mismatches"]:
                    mism.append((c0 + k_b, t, v["out_mismatches"], v["state_mismatches"], v.get("state_diff")))
                tot["nonfinite"] += sum(1 for w in v.get("bits", []) if (w >> 23) & 0xFF == 0xFF)
        e_ = [e for e in ends.values() if e < 0x80000000]
        tot["worst_end"] = max([tot["worst_end"], *e_])
        tot["over"] += sum(1 for e in e_ if e >= line)
        for b_, e in sorted(ends.items()):           # (F90) which blocks, at what ENTRY, with what struck
            if line <= e < 0x80000000:
                tot.setdefault("over_blocks", []).append((b_, e, entry_of.get(b_, 0), events[b_][0]))
                print(f"    lsoak: block {b_} ends at {e} (line {line}), ENTRY {entry_of.get(b_, 0)}, struck {[(t_, events[b_][2].get(t_, ('stock',))[0]) for t_ in events[b_][0]]}, "
                      f"machines {sorted(set(v[0] for v in events[b_][2].values()))}, "
                      f"RIFT tracks {sum(1 for v in events[b_][2].values() if v[0] != 'stock')}", flush=True)
        tot["blocks"] = c0 + n
        if trace is not None:
            pathlib.Path(os.environ["LSOAK_TRACE"]).write_text(json.dumps(
                {"seed": seed, "K": K, "gmode": gmode, "unit": unit, "P": P, "line": line,
                 "blocks": [trace[b_] for b_ in sorted(trace)]}))
        s_ = getattr(state, "state", state)
        print(f"    lsoak K {K} seed {seed}: {c0 + n}/{nb} blocks, {time.time() - t_start:.0f} s; mismatches "
              f"{'NOT COMPARED' if os.environ.get('RUN_NOMODEL') == '1' else len(mism)} track-blocks differ (excused or not) nonfinite {tot['nonfinite']} worst end {tot['worst_end']} over {tot['over']} "
              f"blown {m2.word(s_, G.BLOWN_COUNT)} kills {m2.word(s_, G.KILLS)} skips {m2.word(s_, G.SKIPS)}", flush=True)
        del rr
        gc.collect()
    coda = None
    if unit and tot["halt"] is None:              # (F90's coda) after any history, a calm frame plays every note
        ours = [t for t in range(16) if events[-1][2].get(t, ("stock",))[0] != "stock"]
        tr_last = events[-1][2]
        cur.update(K=1.0, E=100_000)
        strike_at = {t: 64 + 4 * i for i, t in enumerate(ours)}
        n_c = 64 + 4 * len(ours) + 4

        def fbc(b):
            cur["b"] = nb + b
            return lsoak_frame(sound, machines, tr_last, trig=[t for t, sb in strike_at.items() if sb == b], offs=[])
        rc = run_blocks(state, fbc, n_c, extra_hooks=hooks, i7=i7, models=True)
        heard = {t: False for t in ours}
        if rc["ok"]:
            for t, sb in strike_at.items():
                for b in range(sb, min(sb + 3, n_c)):
                    blk = rc["fsc"][b] if b < len(rc.get("fsc", [])) else {}
                    if t in blk and V.peak(blk[t]["out"]) > 1e-6:
                        heard[t] = True
                    if tr_last[t][0] in (*LSOAK_SMP, "smear", "smeargrn") and max(abs(float(x)) for x in rc["buffers"][b][t]) > 1e-4:
                        heard[t] = True
        coda = {"ok": rc["ok"], "heard": heard}
        print(f"    lsoak coda (ENTRY 100,000, K 1): every RIFT track struck once: heard {heard}", flush=True)
        state = rc.get("state") or state
    s_ = getattr(state, "state", state)
    blown, kills, skips = (m2.word(s_, G.BLOWN_COUNT), m2.word(s_, G.KILLS), m2.word(s_, G.SKIPS))
    if tot["blocks"]:
        marks.setdefault(tot["blocks"] - 1, (m2.word(s_, G.SKIPMASK) or 0, kills or 0))
    tot["excused"] = 0
    for b_, t, om, sm, sd in ([] if unit else mism):   # (unit: no model check; the guard acts by design)
        mk, kl = marks.get(b_, (0xFFFF, 1))          # (a block whose end was not read: excused, counted)
        cut = kl != marks.get(b_ - 1, (0, 0))[1]
        if (mk >> t) & 1 or cut:
            tot["excused"] += 1
            continue
        prev = [(b_ - k, (marks.get(b_ - k, (0, 0))[0] >> t) & 1) for k in (1, 2, 3)]
        kb = events[b_][2].get(t, ("stock",))[0]
        chg = next((bb for bb in range(b_, -1, -1) if events[bb][2].get(t, ("stock",))[0] != kb), None)
        lastn = next((bb for bb in range(b_, -1, -1) if t in events[bb][0]), None)
        # (2026-12-19, seen in this step's K 1 runs, both by construction:) a track whose machine changed since its
        # last note, not struck on the new machine yet: the model makes its voice fresh at once (the machine's tag and
        # seed), the DSP when its first note comes; the output is 0 on both, only state words differ. And the block
        # after the guard left a track out: the guard's fade-in (CLICKLESS) on the output, state the same
        if om == 0 and chg is not None and (lastn is None or lastn <= chg):
            tot["excused_fresh"] = tot.get("excused_fresh", 0) + 1
            continue
        if sm == 0 and prev[0][1]:
            tot["excused_fadein"] = tot.get("excused_fadein", 0) + 1
            continue
        tot["om"] += om
        tot["sm"] += sm
        print(f"    lsoak: block {b_} track {t} ({events[b_][2].get(t, ('stock',))[0]}) differs: out {om} state {sm}; "
              f"left out on the blocks before {prev}; struck {t in events[b_][0]}; machine since block "
              f"{None if chg is None else chg + 1}, last note block {lastn}; state words (index, model, dsp) {sd}",
              flush=True)
    checks = {f"all {nb} blocks return": tot["halt"] is None and tot["blocks"] == nb,
              "every output sample finite": tot["nonfinite"] == 0,
              "nothing wiped (BLOWN_COUNT 0)": blown == 0,
              f"our voices end inside the frame on every block (worst {tot['worst_end']} of {line})": tot["over"] == 0}
    if unit and K > 1.28:                         # (F90) reported above the unit's measured K, not asserted
        print(f"    lsoak: K {K} past the unit's: blocks past P - TAIL {tot['over']} (reported)", flush=True)
        checks.pop(next(k_ for k_ in checks if k_.startswith("our voices end")))
    if coda is not None:
        checks["the coda: after the soak, every RIFT track struck in a calm frame is heard within 3 blocks"] = bool(coda["ok"] and all(coda["heard"].values()))
    if K <= 1 and not unit:
        checks[f"every RIFT voice equals its model on every block the guard ran it whole (output and state; "
               f"excused: {tot['excused']} left out or cut by the guard, {tot.get('excused_fresh', 0)} a new machine not yet "
               f"struck, {tot.get('excused_fadein', 0)} the guard's fade-in)"] = tot["om"] == 0 and tot["sm"] == 0
        checks["the deadline ended nothing (KILLS 0)"] = kills == 0
    for k_, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k_}", flush=True)
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"K": K, "seed": seed, **tot, "blown": blown, "kills": kills, "skips": skips}}


def flt_bits(w: int) -> float:
    import struct                                 # noqa: PLC0415
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def step_mswitch(init, sound, machines) -> dict:
    """Stabilization (after a tester's video on v0.48, 2026-12-10; NOT a reproduction of it: v0.51's tree passes this too,
    so the video's cause lies outside a DSP-only scene, likely MACHINE SEL on the ColdFire; kept as a regression scene):
    a one-note pattern on track 4 (a note every 10 blocks) while
    the track's machine is switched every 20 blocks, FASCIA and a stock machine in turn, four times each. Every FASCIA
    turn must be heard from its first note to the switch. Case "loaded late": the first block of each FASCIA turn far
    past the deadline (K 40), as a machine's load can be (v0.48..v0.51 silenced the voice for its note there, so FASCIA
    played only on some selections); case "clock": K 1 throughout."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    pad = fsc_audition()["08_glass_harmonica"][0]
    seg, nb = 20, 160

    def is_fascia(b):
        return (b // seg) % 2 == 0

    def frame(b):
        trig = [4] if b % 10 == 2 else []
        return st_frame(sound, machines, {}, trig=trig, offs=[],
                        fascias={4: (pad, 55.0, 0.9)} if is_fascia(b) else {})
    out, checks = {}, {}
    for case, kof in (("clock", lambda b: 1),
                      ("loaded late", lambda b: 40 if is_fascia(b) and b % seg == 0 else 1)):
        b_now = {"b": 0}

        def clock(r, kof=kof):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r, kof=kof):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)
            heads[b_now["b"]] = slot4(r)
        heads, tails = {}, {}                     # 2026-12-27 (F11): track 4's block as our part starts (stock's own voice) and ends

        def slot4(r):
            from dnfw.perc import program as PPt  # noqa: PLC0415
            at = m2.word(r.state, PPt.BUFFERS + 16)
            return [flt_bits(m2.word(r.state, at + 4 * k) or 0) for k in range(32)]

        def at_tail(r):
            tails[b_now["b"]] = slot4(r)
        hooks = {dsp.PERC_SW: at_perc, dsp.PING_SW: at_tail}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return frame(b)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        row = ""
        for b in range(nb):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            row += "x" if 4 in fv and V.peak(fv[4]["out"]) > 1e-4 else "."
        out[case] = {"ok": rr["ok"], "row": row}
        print(f"    mswitch {case}: ok={rr['ok']} {row}", flush=True)
        checks[f"{case}: every block returns"] = rr["ok"]
        for k in range(0, nb // seg, 2):
            a = k * seg
            heard = row[a + 4:a + seg].count("x")
            checks[f"{case}: FASCIA turn {k // 2 + 1} (blocks {a}..{a + seg - 1}) heard from its first note to the switch"] = \
                heard >= seg - 5
        if G.CHANGE_LINE:
            for b in range(seg, nb, 2 * seg):     # FASCIA to the stock machine, no note on that block
                x0, y = tails[b - 1][31], [v - u for v, u in zip(tails[b], heads[b])]
                far = max(abs(v - x0 * (1 - (k + 1) / 32)) for k, v in enumerate(y))
                print(f"    mswitch {case}: block {b}: from {x0:.6f}: {y[0]:.6f} .. {y[31]:.6f} over stock's, at most {far:.2e} from the line", flush=True)
                checks[f"{case}: the switch at block {b}: a straight line from FASCIA's last sample to 0, over the stock machine; the next block stock's alone"] = \
                    abs(x0) > 1e-5 and far < 1e-4 * abs(x0) and tails[b + 1] == heads[b + 1]
    if G.CHANGE_LINE:                          # 2026-12-27 (F11): from a sample track, whose walk is its own (its last sample handed over), and between two of
        from dnfw.waverider import fxrest as FXc     # noqa: PLC0415    RIFT's machines, the new one struck on the change's block (REVIEW-v0.62-t18 B1: the sum)
        _site = _change_line_site()
        site = _site[0]
        at_b = 14

        def one_shot(trig):
            return base_frame(sound, machines, t0=SMg.TYPE_OF["ONESHOT"], overrides=smp_words({SMg.SAMP_REC: 1}), trigger=trig)

        def plain(ty):
            return lambda b: base_frame(sound, machines, t0=ty, trigger=False)

        def organ(b):
            return og_frame(sound, machines, {0: ({"STOP": 0}, 60.0)}, trig=[0] if b == at_b else [])

        def fascia(b):
            return st_frame(sound, machines, {}, trig=[0] if b == 3 else [], offs=[], fascias={0: (pad, 55.0, 0.9)})
        for frm, first, to, then, ctl in (("ONESHOT", one_shot, "FASCIA", plain(FSM.TYPE), False), ("ONESHOT", one_shot, "FASCIA", plain(FSM.TYPE), True),
                                          ("ONESHOT", one_shot, "a stock machine", plain(0), False), ("ONESHOT", one_shot, "ORGAN, struck", organ, False),
                                          ("FASCIA", fascia, "ORGAN, struck", organ, False)):
            under, tails, b_now = {}, {}, {"b": 0}      # the slot's block before the line (the new machine's own), and as our part ends

            def slot0(r):
                from dnfw.perc import program as PPt    # noqa: PLC0415
                at = m2.word(r.state, PPt.BUFFERS)
                return [flt_bits(m2.word(r.state, at + 4 * k) or 0) for k in range(32)]

            def head(r):
                under[b_now["b"]] = None
                if ctl:                                 # (control: the word emptied before the walk, so nothing is handed over)
                    m2.poke(r.state, FXc.CHANGE_SMP, 0)

            def before(r):                              # (the site is met only where there is a line to add)
                if m2.word(r.state, _site[1]) == 0:     # (the slot whose turn it is)
                    under[b_now["b"]] = slot0(r)

            def tail(r):
                tails[b_now["b"]] = slot0(r)

            def fb2(b):
                b_now["b"] = b
                f = first(b == 3) if first is one_shot and b < at_b else first(b) if b < at_b else then(b)
                if hasattr(f, "to_bytes") and not isinstance(f, (bytes, bytearray)):
                    f.put(SP.TEMPO_OFFSET, 120 * 120)
                    f = f.to_bytes()
                return f
            rr = run_blocks(init, fb2, at_b + 4, extra_hooks={dsp.PERC_SW: head, site: before, dsp.PING_SW: tail})
            x0, got = tails[at_b - 1][31], under[at_b]
            name = f"{frm} to {to}"
            if ctl:
                print(f"    mswitch {name} (control): ok {rr['ok']} from {x0:.6f}: a line {got is not None}", flush=True)
                checks[f"control: {name}, nothing handed over: no line"] = rr["ok"] and abs(x0) > 1e-4 and got is None and V.peak(tails[at_b]) == 0.0
                continue
            y = [v - u for v, u in zip(tails[at_b], got)] if got else [9.0] * 32
            far = max(abs(v - x0 * (1 - (k + 1) / 32)) for k, v in enumerate(y))
            print(f"    mswitch {name}: ok {rr['ok']} from {x0:.6f}: {y[0]:.6f} .. {y[31]:.6f} over the new machine's (peak {V.peak(got) if got else -1:.4f}), "
                  f"at most {far:.2e} from the line", flush=True)
            checks[f"{name}: a straight line from the old machine's last sample to 0 over the new one's own block; none on the next"] = \
                rr["ok"] and abs(x0) > 1e-4 and far < 1e-4 * abs(x0) and under[at_b + 1] is None
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_fdead(init, sound, machines) -> dict:
    """RIFT v0.52 (QA's reply on Q-R-12, Finding A): a FASCIA pad on track 4 struck at block 2 and held, alone; at
    block 20 one block's clock far past the deadline (K 40), every other block K 1. The voice the deadline met plays on
    from the next block (v0.50..v0.51: its flag stayed set until the next note-on, so one late block silenced it).
    The control: K 40 from block 20 on: silent after it (what the check would see of v0.51's flag). REVIEW-v0.53 G-B1:
    again with the frame busy after the late block (room for the pad, not for the cap): it plays again; its control
    with no room: silent"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    pad = fsc_audition()["08_glass_harmonica"][0]
    nb = 44

    def frame(b):
        return st_frame(sound, machines, {}, trig=[4] if b == 2 else [], offs=[], fascias={4: (pad, 55.0, 0.9)})
    out, checks = {}, {}
    # (REVIEW-v0.53 G-B1) "busy after it": from block 21 the frame already BUSY cycles used when the walk starts (the
    # tracks before it busy), room for the pad's real cost but not for 250,000 (v0.53's first DEAD_COST read a met
    # voice as the cap for good). Its control: ROOMLESS used, room for nothing: silent after it
    BUSY, ROOMLESS = 180_000, 395_000
    if G.BUDGET:
        # (the budget's stage 1: a sounding voice is tested against HARD, 0.75 P with no tail measured, not LIMIT's
        # 0.6 P: "room for nothing" is then past HARD less the pad)
        ROOMLESS = 495_000
    for case, kof, used in (("one late block", lambda b: 40 if b == 20 else 1, lambda b: 0),
                            ("control: late from 20 on", lambda b: 40 if b >= 20 else 1, lambda b: 0),
                            ("one late block, busy after it", lambda b: 40 if b == 20 else 1, lambda b: BUSY if b > 20 else 0),
                            ("control: no room after it", lambda b: 40 if b == 20 else 1, lambda b: ROOMLESS if b > 20 else 0)):
        b_now = {"b": 0}

        def clock(r, kof=kof, used=used):
            base = (b_now["b"] + 1) * P + used(b_now["b"])
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r, kof=kof, used=used):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + used(b_now["b"]) + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return frame(b)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        row = ""
        for b in range(nb):
            fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
            row += "x" if 4 in fv and V.peak(fv[4]["out"]) > 1e-4 else "."
        out[case] = {"ok": rr["ok"], "row": row, "killed": rr.get("kills")}
        print(f"    fdead {case}: ok={rr['ok']} {row}", flush=True)
        checks[f"{case}: every block returns"] = rr["ok"]
        checks[f"{case}: heard before block 20"] = row[6:20].count("x") >= 12
        if case == "one late block":
            checks[f"{case}: heard again from the next block on"] = row[21:44].count("x") >= 22
        elif case.startswith("one"):
            checks[f"{case}: heard again within four blocks and on to the end"] = "x" in row[21:25] and row[25:44].count("x") >= 18
        elif case == "control: no room after it":
            checks[f"{case}: silent after it (the room, not the cut, decides)"] = row[23:44].count("x") == 0
        else:
            checks[f"{case}: silent after it (the check sees a silenced voice)"] = row[22:44].count("x") == 0
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_qwrap(init, sound, machines) -> dict:
    """RIFT v0.53 (Q-R-12's second reporter, v0.51: "both faded after 64 steps"; QA's assessment of 2026-12-07, plan 1): a
    FASCIA pad on track 4 and STRATA on track 1 struck at block 2 and held; every 48 blocks (a pattern's wrap) FASCIA on
    tracks 2 and 3 and SILT on track 0 struck together, that block's clock at K 4 (the wrap's burst past the deadline), K 1
    otherwise; three wraps. Both held notes heard again within three blocks of each wrap and through to the next (v0.50..
    v0.51: a FASCIA voice the deadline met once stayed silent for its note: QA's Finding A, fixed in v0.52)"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.strata import bench as STB          # noqa: PLC0415
    from dnfw.silt import bench as SIB            # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    pad = fsc_audition()["08_glass_harmonica"][0]
    other = fsc_audition()["20_snare_wires"][0]
    skn = STB.panel_knobs()
    sil = SIB.panel_knobs()
    wraps = (40, 88, 136)
    nb = 170
    b_now = {"b": 0}

    def kof(b):
        return 4 if b in wraps else 1

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        base = (b_now["b"] + 1) * P
        m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, int(base + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        m2.poke(r.state, sets, SMg.SETS_MAGIC)
        m2.poke(r.state, sets + 4, 0)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})

    def fb(b):
        b_now["b"] = b
        trig = [4, 1] if b == 2 else ([2, 3, 0] if b in wraps else [])
        return st_frame(sound, machines, {1: (skn, 48.0)}, trig=trig, offs=[0] if b - 8 in wraps else [],
                        silts={0: (sil, 50.0)}, fascias={4: (pad, 55.0, 0.9), 2: (other, 60.0, 0.9), 3: (other, 64.0, 0.9)})
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    rr.pop("state", None)
    rows = {t: "" for t in range(5)}
    for b in range(nb):
        fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
        for t in range(5):
            rows[t] += "x" if t in fv and V.peak(fv[t]["out"]) > 1e-4 else "."
    for t, r_ in rows.items():
        print(f"      t{t} {r_}", flush=True)
    checks = {"every block returns": rr["ok"]}
    for t in (4, 1):
        checks[f"track {t} heard before the first wrap"] = rows[t][10:40].count("x") >= 28
        for w in wraps:
            nxt = min([x for x in wraps if x > w] + [nb])
            checks[f"track {t} back within 3 blocks of the wrap at {w}"] = "x" in rows[t][w + 1:w + 4]
            checks[f"track {t} heard on to the next wrap after {w}"] = rows[t][w + 4:nxt].count("x") >= (nxt - w - 4) - 2
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "rows": rows}


def step_dtail(init, sound, machines) -> dict:
    """RIFT v0.53 (YT-1, "errors and clicks"; guard.CLICKLESS, junction.program.DEAD_TAIL): a JUNCTION KICK and TOM (smooth
    waves: a step in them is a click) and a SNARE struck at block 2 and again at 30, the GUARD OFF (and (b) again on SAFE and LOOSE: REVIEW-v0.53 T-B1). (a) At block 12 one
    block's clock far past the deadline (K 40): the walk leaves the voices out that block. (b) K 3 throughout with four
    more drums (dcrush's): the deadline itself meets voices (KILLS). In both, KICK's and TOM's waves from block 4 never step by more than an eighth of
    their level there (v0.48..v0.52: a left-out block ramped to 0 and the next came back at full size, a step of the
    whole level; the deadline cut a voice to 0 in 8 samples). The check's control: v0.52's curve from the same sample
    (ramp out, then back at once) fails it. Every voice heard again after (a)'s late block"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB           # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    kinds_all = [("KICK", {}), ("TOM", {}), ("SNARE", dict(WIRE=112)), ("HAT", dict(OPEN=60)), ("CLAP", dict(REBD=100)),
                 ("CYMBAL", dict(RING=120)), ("CYMBAL", dict(DEC=127))]
    nb, late, again = 44, 12, 30
    checks, out = {}, {}
    DT_KS = tuple(float(x) if "." in x else int(x) for x in os.environ.get("DTAIL_KS", "6.5").split(","))
    # 2026-12-23: KICK and TOM at half rate finish before any deadline K can bring them (no K both admits one and cuts it; at K 3 seven drums met no deadline either, so 3.5; 0.62-t14, the reserve P/32 and lighter drums: none at 3.5 and 4, so 4.5; asmopt's drums: none at 4.5, one kill at 5.5, three at 6.5, so 6.5):
    # each alone, admitted on the true time, and at block 12 the clock a frame on from its Nth read in the walk (1 the guard admits it, 2..9 its own checks)
    alone = [(f"the clock jumps at read {n_} of block 12, {ty_} alone", lambda b: 1, ty_, 0)
             for ty_ in ("KICK", "TOM") for n_ in map(int, os.environ.get("DTAIL_READS", "2,5,9").split(","))]
    for case, kof, nk, gm in (*alone, ("one late block", lambda b: 40 if b == late else 1, 3, 2),
                              *((f"K {k_} throughout, seven drums", lambda b, k_=k_: k_, 7, 2) for k_ in DT_KS),
                              # (REVIEW-v0.53 T-B1: dtail ran with the GUARD OFF only, where DEAD_COST leaves nothing
                              # out; SAFE and LOOSE run the met voice's tail against the walk)
                              # (v0.54, 2T-C1: K 3 throughout ran no kill on SAFE or LOOSE, whose walk leaves the voices out
                              # before any deadline; one block at K 8 after their strikes runs voices it admitted past it)
                              # (0.62-t16: K 10, at 8 the lighter drums meet no deadline)
                              ("K 10 at block 12, seven drums, SAFE", lambda b: 10 if b == late else 1, 7, 0),
                              ("K 10 at block 12, seven drums, LOOSE", lambda b: 10 if b == late else 1, 7, 1)):
        if os.environ.get("DTAIL_ONLY") and os.environ["DTAIL_ONLY"] not in case:
            continue
        kinds = [(nk, {})] if isinstance(nk, str) else kinds_all[:nk]
        tracks = {t: (DB.panel_knobs(ty, **kw), 48.0 + 3 * t) for t, (ty, kw) in enumerate(kinds)}
        b_now = {"b": 0}
        w0s = {}
        jump = int(case.split("read ")[1].split()[0]) if "jumps at read" in case else None
        reads = {}
        walk_only = gm != 2                     # (2T-C1: SAFE and LOOSE: K from the walk's start, so it admits the voices first)

        def clock(r, kof=kof, walk_only=walk_only, w0s=w0s, jump=jump, reads=reads):
            base = (b_now["b"] + 1) * P
            n = getattr(r, "steps_n", 0)
            w0 = w0s.get(b_now["b"]) if walk_only else None
            eff = kof(b_now["b"]) * n if w0 is None else w0 + kof(b_now["b"]) * (n - w0)
            if jump and w0 is not None:
                reads[b_now["b"]] = reads.get(b_now["b"], 0) + 1
                eff += P if b_now["b"] == late and reads[late] >= jump else 0
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + eff) & 0xFFFFFFFF)

        def at_walk(r, w0s=w0s):
            w0s.setdefault(b_now["b"], getattr(r, "steps_n", 0))

        def at_perc(r, kof=kof, gm=gm, walk_only=walk_only):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + (1 if walk_only else kof(b_now["b"])) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, gm)         # (the GUARD: OFF, SAFE or LOOSE)
        hooks = {dsp.PERC_SW: at_perc, dsp.FSC_SW: at_walk}
        hooks.update({s_: clock for s_ in sites})

        def fb(b, tracks=tracks):
            b_now["b"] = b
            return dd_frame(sound, machines, tracks, trig=tuple(tracks) if b in (2, again) else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        st = rr.pop("state", None)
        kills = m2.word(st.state, G.KILLS) if rr["ok"] and st is not None else None
        checks[f"{case}: every block returns"] = rr["ok"]
        print(f"    dtail {case}: KILLS {kills}, reads {reads.get(late)}", flush=True)
        res = {"kills": kills}
        for t, (ty, _) in enumerate(kinds):
            w = []
            for b in range(nb):
                fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
                o = fv.get(t, {}).get("out") if t in fv else None
                w.extend(list(o) if o else [0.0] * 32)
            rows = "".join("x" if max(abs(v) for v in w[32 * b:32 * b + 32]) > 1e-4 else "." for b in range(nb))
            worst, where = 0.0, None
            for b in list(range(4, again)) + list(range(again + 2, nb)):
                seg = w[32 * b - 1:32 * b + 32]
                lvl = max(abs(v) for v in w[32 * max(0, b - 2):32 * (b + 1)])
                if lvl > 1e-3:
                    sw = max(abs(seg[i + 1] - seg[i]) for i in range(len(seg) - 1)) / lvl
                    if sw > worst:
                        worst, where = sw, (b, [round(v, 3) for v in w[32 * b - 3:32 * b + 3]], [round(v, 3) for v in w[32 * b + 26:32 * b + 34]])
            # (REVIEW-v0.53-2 2T-C1) after a met or faded voice falls silent, the slot stays silent until its next note: a
            # block over ten times the silence threshold after a silent one, before the next note, is a voice come back
            pk = [max(abs(v) for v in w[32 * b:32 * b + 32]) for b in range(nb)]
            heard = next((b for b in range(2, again) if pk[b] > 1e-3), again)      # (a strike kept a block or two starts late)
            # 2026-12-24: `drel`'s rule: a hit may miss one turn (the guard leaves it out a block or two, faded out and in) and play on. The HAT does at K 4.5,
            # its third block, on every tree since the scene moved there. Back after three silent blocks or more, or a second time, is a voice come back
            quiet, gaps, back = 0, 0, []
            for b in range(heard, again):
                if pk[b] <= 1e-4:
                    quiet += 1
                elif pk[b] > 1e-3:
                    gaps += quiet > 0
                    # 0.62-t17 (guard.AFTER_WAIT): a note struck STRIKE_QUIET blocks ago or less waits up to AFTER_WAIT blocks before it is given up, so its
                    # one missed turn may be AFTER_WAIT - 1 blocks long there (the TOM's is 3, at block 7)
                    # 0.62-t18 (JUNCTION's cheaper write-back): with seven drums struck at once at K 6.5 the TOM, which had been given up at block 9,
                    # now misses two turns (blocks 4-5 and 8, each faded) and then plays to its next note: allowed for that drum in that case only
                    # (REVIEW-v0.62-t18 E5)
                    young = b - 2 <= G.STRIKE_QUIET
                    if quiet and (quiet > (G.AFTER_WAIT - 1 if G.AFTER_WAIT and young else 2) or gaps > (2 if young and ty == "TOM" and case.startswith("K 6.5 ") else 1)):
                        back.append(b)
                    quiet = 0
            res[ty] = {"rows": rows, "worst_step_of_level": round(worst, 4), "back": back}
            checks[f"{case}: {ty} silent from its fade to its next note (one missed turn of two blocks at most allowed, five while just struck; the TOM at K 6.5 two)"] = not back
            print(f"    dtail {case} {ty}: {rows} worst step {worst:.3f} of its level at {where}", flush=True)
            if ty in ("KICK", "TOM"):
                checks[f"{case}: {ty} never steps by more than 1/8 of its level"] = worst <= 0.125
            if case.startswith("one"):
                checks[f"{case}: {ty} heard again after the late block"] = "x" in rows[late + 1:late + 4]
        if jump:
            checks[f"{case}: cut off once, at that check"] = kills == 1
        if nk == 7:                           # (2T-C1: on SAFE and LOOSE too, so their tails are tested at all)
            checks[f"{case}: the deadline met the voices (KILLS)"] = bool(kills)
        out[case] = res
    # the control: v0.52's left-out block from a sample of size 1 (ramp to 0, then back at 1) fails the measure
    v52 = [1.0] + [1.0 - (j + 1) / 32 for j in range(32)] + [1.0] * 4
    # (2T-C1) the silence check's control: a voice faded to silence that bumps back before its note is caught
    bump = [0.5, 0.2, 0.0, 0.0, 0.3, 0.3]
    checks["control: a voice back after its fade fails the silence check"] = any(
        bump[b] > 1e-3 and any(bump[x] <= 1e-4 for x in range(0, b)) for b in range(len(bump)))
    checks["control: v0.52's ramp out and step back fails the measure"] = max(abs(v52[i + 1] - v52[i]) for i in range(len(v52) - 1)) > 0.125
    for kk, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {kk}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_gcut(init, sound, machines) -> dict:
    """The Stability Auditor's report 64 at the smaller reserve (HARD at P/32), one voice, the frame filled so that its slot is reached at a set clock:
    F120: a STRATA note on a light panel; at block 12 its panel turns heavy with the slot reached 19,500 before HARD: a check cuts it, and it is not let in
      to be cut again on every block (KILLS rises by 2 at most in 12 blocks). The control: its kept cost put back to the light panel's before every block,
      as the guard left it before DEAD_RAN_EVERY: cut again and again.
    F119: a CYMBAL struck on a roomy block, the frame full from two blocks later: GUARD OFF plays as many blocks as SAFE does, 8 or more"""
    from dnfw.perc import guard as G
    from dnfw.junction import bench as DB           # noqa: PLC0415
    from dnfw.strata import bench as SB2            # noqa: PLC0415
    P, K, TAILP = 666_667, 1.28, 348_000
    HARD_ = P - TAILP - G.hard_margin(P)      # (one RIFT slot: none behind it)
    sites = set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SM.SETS_AREA

    def run(fb, nb, reach, gmode=0, hold=None):
        """REACH(b): the clock at which the walk begins on block b (None: as it falls); HOLD(state, b): before the walk"""
        now, busy = {"b": 0, "kills": {}}, {}

        def steps(r):
            return K * getattr(r, "steps_n", 0)

        def clock(r):
            b = now["b"]
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b + 1) * P + steps(r) + busy.get(b, 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (now["b"] + 1) * P
            m2.poke(r.state, G.TAIL, TAILP)
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + steps(r)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SM.SETS_MAGIC)
            m2.poke(r.state, sets + 4, gmode)

        def at_walk(r):
            b = now["b"]
            now["kills"][b] = m2.word(r.state, G.KILLS) or 0         # (before this block's walk)
            if reach(b) is not None:
                busy[b] = max(0, reach(b) - steps(r))
            if hold:
                hold(r.state, b)

        def frame(b):
            now["b"] = b
            return fb(b)
        rr = run_blocks(init, frame, nb, extra_hooks={dsp.PERC_SW: at_perc, dsp.FSC_SW: at_walk, **{a_: clock for a_ in sites}})
        pk = [V.peak(rr["fsc"][b][0]["out"]) if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] else 0.0 for b in range(nb)]
        return rr["ok"], now["kills"], pk
    checks, out = {}, {}
    light = SB2.panel_knobs()
    whole = {}

    def fb(b):
        return st_frame(sound, machines, {0: (light if b < 12 else _str_heavy(), 48.0)}, trig=(0,) if b == 2 else ())

    def reach(b):
        return HARD_ - 19_500 if b >= 12 else None

    def old_cost(state, b):
        if b == 11:
            whole["w"] = m2.word(state, FSC_L.whole)
        elif b >= 12:
            m2.poke(state, FSC_L.whole, whole["w"])
    ok, kills, pk = run(fb, 26, reach)
    rose = kills[25] - kills[12] if ok else -1
    okc, kc, _pk = run(fb, 26, reach, hold=old_cost)
    rosec = kc[25] - kc[12] if okc else -1
    print(f"    gcut F120: KILLS +{rose} in 13 blocks after the panel turns heavy; the control (the cost not learned) +{rosec}; peaks {[round(x, 3) for x in pk[10:18]]}", flush=True)
    checks["F120: the heavy panel meets the deadline, and is not cut on every block after"] = ok and 1 <= rose <= 2
    checks["F120 control: with its old cost it is cut again and again"] = okc and rosec >= 6
    out["F120"] = (rose, rosec)

    # F122 (reports 65, 66): heavy for blocks 12..14 only, the slot reached 30,000 before HARD (SPALL 13,000; 17,000 until asmopt made it a quarter cheaper: KILLS 0 there): cut, then heard again within 64 blocks. With
    # the panel left heavy: after the first cut nothing at all, no piece of the note on a try the deadline cuts. The control: WHOLE never falls
    from dnfw.spall import bench as SPB             # noqa: PLC0415
    fr = {"STRATA": (lambda b, h: st_frame(sound, machines, {0: (_str_heavy() if h else light, 48.0)}, trig=(0,) if b == 2 else ()), 30_000),
          "SPALL": (lambda b, h: sp_frame(sound, machines, {0: (_spl_heavy() if h else SPB.panel_knobs(), 48.0)}, trig=(0,) if b == 2 else ()), 13_000)}

    def held(state, b, mem={}):                     # noqa: B006  (the control: the largest WHOLE it has had, put back each block)
        w = m2.word(state, FSC_L.whole) or 0
        if b == 13:
            mem["w"] = w
        if b > 13:
            m2.poke(state, FSC_L.whole, mem["w"])
    for nm, (fr_, room) in fr.items():
        for g, hold in ((0, None), (2, None), (0, held)):
            ok, kills, pk = run(lambda b, fr_=fr_: fr_(b, 12 <= b < 15), 86, lambda b, room=room: HARD_ - room if b >= 12 else None, gmode=g, hold=hold)
            back = next((b for b in range(15, 86) if pk[b] > 1e-3), None)
            rose = kills[85] - kills[12] if ok else -1
            tag = f"F122 {nm} {('SAFE', '', 'OFF')[g]}" + (" control: a cost that never falls" if hold else "")
            print(f"    gcut {tag}: KILLS +{rose}, silent from the cut, heard again at block {back}", flush=True)
            if hold:
                checks[f"{tag}: not heard again"] = ok and rose >= 1 and back is None
            else:
                checks[f"{tag}: cut, then heard again within 64 blocks and to the end"] = ok and rose >= 1 and back is not None and back <= 15 + 64 and min(pk[back + 1:86]) > 1e-4
            out[tag] = (rose, back)
    ok, kills, pk = run(lambda b: fr["STRATA"][0](b, b >= 12), 160, lambda b: HARD_ - 19_500 if b >= 12 else None)
    rose, most = kills[159] - kills[12] if ok else -1, max(pk[14:])
    print(f"    gcut F122 STRATA, its panel left heavy: KILLS +{rose} in 148 blocks, the loudest block after the first cut {most:.2e}", flush=True)
    checks["F122: with the load left on, it is tried again and each try is silent"] = ok and rose >= 2 and most < 1e-5

    def cy(b):
        return dd_frame(sound, machines, {0: (DB.panel_knobs("CYMBAL"), 55.0)}, trig=(0,) if b == 2 else ())
    for at in (HARD_ - 39_059, HARD_ - 22_034):          # (258,775 and 275,800 at P/32)
        got = {}
        for nm, g in (("SAFE", 0), ("OFF", 2)):
            ok, _k, pk = run(cy, 14, lambda b, at=at: at if b >= 4 else None, gmode=g)
            got[nm] = sum(x > 1e-5 for x in pk[2:]) if ok else -1
        print(f"    gcut F119: a CYMBAL, its slot reached at {at}: blocks heard of 12, SAFE {got['SAFE']}, OFF {got['OFF']}", flush=True)
        checks[f"F119 at {at}: OFF plays at least what SAFE plays, 8 blocks or more"] = got["OFF"] >= got["SAFE"] >= 8
        out[f"F119 {at}"] = (got["SAFE"], got["OFF"])
    for k_, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k_}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_dlall(init, sound, machines) -> dict:
    """2026-12-23 (guard.DL_ALL, the owner's two-day order: "No engine may be able to pass the line"): every sounding engine alone on its dearest
    panel, struck at block 2 and again at 24 (cut there too, on five of them: F137). A first run counts its reads of the clock on block 12 and on the strike's; then the clock jumps a frame on
    at one of its own checks (the first, the middle, the last). Each time: every block returns, one voice is cut (KILLS), nothing not finite, the cut
    block is never louder than the voice was, silence until the next note, the next note heard; and from the jump the walk ends within the
    reserve (P/32, 20,833 unit cycles: x 1.28, L2 4 and DDR 10 by 0.95). The control: with no jump, no kill"""
    from dnfw.perc import guard as G
    from dnfw.junction import bench as DB           # noqa: PLC0415
    from dnfw.strata import bench as SB2            # noqa: PLC0415
    from dnfw.silt import bench as SLB              # noqa: PLC0415
    P, ROOM, BUSY, JUMP = 666_667, 666_667 // 32, 440_000, 190_000        # (alone: P/32 as before; HARD keeps more, hard_margin)
    sites = set(_after_emuclk("fascia"))
    free = dict(DENS=127, BLUR=127, DRV=127, EROD=60, FLOW=90, MRPH=40, FORM=100, SETL=20, TURB=90, DETH=127)
    cases = {"CONTOUR": lambda tr: ct_frame(sound, machines, {0: (_ctr_heavy(), 48.0)}, trig=tr),
             "SPALL": lambda tr: sp_frame(sound, machines, {0: (_spl_heavy(), 48.0)}, trig=tr),
             "ORGAN": lambda tr: og_frame(sound, machines, {0: (dict(STOP=4, R16=127, R8=127, R4=127, CELESTE=80, TREM=60), 60.0)}, trig=tr),
             "SILT": lambda tr: sl_frame(sound, machines, {0: (SLB.panel_knobs(), 55.0, 110)}, trig=tr),
             "STRATA": lambda tr: st_frame(sound, machines, {0: (_str_heavy(), 48.0)}, trig=tr),
             "STRATA FREE": lambda tr: st_frame(sound, machines, {0: (SB2.panel_knobs(**free), 48.0)}, trig=tr),
             **{f"JUNCTION {nm}": (lambda tr, nm=nm: dd_frame(sound, machines, {0: (DB.panel_knobs(nm, **{**JN_PANEL, "PICK": 0}), 55.0)}, trig=tr)) for nm in DB.LV.TYPES},
             **{nm: (lambda tr, k=k: f2_frame(sound, machines, {0: (k, 60, 1.0)}, tr)) for nm, k in f2_rprof_cases().items()}}
    only = os.environ.get("DLALL_ONLY")
    counts, undo = _count_memory()
    counts["on"] = True
    checks, out = {}, {}

    # what a struck block's load leaves out, for its strike to be let in (t14's gate: not enough for CLAP, whose figure in the guard's table was a third
    # over its cost, REVIEW-v0.62-t15 B9: the table was put right, not this); 110,000 makes the jump so long that the guard books it as the voice's own
    EASE = 70_000

    def unit(r):
        return 1.28 * (getattr(r, "steps_n", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"]))

    def run(fb, at, jump, nb, again, struck=1, busy=BUSY, far=JUMP):
        now, reads, seen = {"b": 0}, {}, {}
        when = {}                                    # block: the unit time at each read, and at the walk's end

        def clock(r):
            b = now["b"]
            reads[b] = reads.get(b, 0) + 1
            when.setdefault(b, []).append(unit(r))
            eff = getattr(r, "steps_n", 0) + seen.get("busy", 0) * (b == at)
            if b == at and jump and reads[b] >= jump:
                seen.setdefault("from", unit(r))
                eff += far + EASE * (at in (2, again, again + 1))      # (a strike is let in only to halfway between LIMIT and HARD)
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b + 1) * P + eff) & 0xFFFFFFFF)

        # the frame busy before the walk (its clock at BUSY there, 185,000 before HARD, which is 625,000 with no TAIL set), then JUMP at the check: not a
        # whole frame at the check, which the guard would take for the voice's own cost (DEAD_RAN) and leave it out for good
        def at_walk(r):
            if now["b"] == at:
                seen["busy"] = max(0, busy - EASE * (at in (2, again, again + 1)) - getattr(r, "steps_n", 0))

        def at_perc(r):
            base = (now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_end(r):
            when.setdefault(now["b"], []).append(unit(r))
            if now["b"] == at and "from" in seen:
                seen.setdefault("to", unit(r))

        def frame(b):
            now["b"] = b
            return fb(tuple(range(struck)) if b in (2, again) else ())
        hooks = {dsp.PERC_SW: at_perc, dsp.FSC_SW: at_walk, dsp.PING_SW: at_end, **{a_: clock for a_ in sites}}
        rr = run_blocks(init, frame, nb, extra_hooks=hooks)
        st = rr.pop("state", None)
        kills = m2.word(st.state, G.KILLS) if rr["ok"] and st is not None else None
        w = []                                       # (the walk's own output, as dtail reads it: JUNCTION's never reaches "buffers")
        for b in range(nb if rr["ok"] else 0):
            o = (rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}).get(0, {}).get("out")
            w.append(list(o) if o else [0.0] * 32)
        return rr["ok"], kills, when, w, round(seen["to"] - seen["from"]) if "to" in seen else None
    # 2026-12-23 (the auditor's report 67): fifteen more of the same behind the cut voice (at rest: struck ones cost the same after a deadline, each only
    # passed), the jump at its last own check, and the longest gap between two checks before it: within what HARD keeps for the walk's first slot
    room15 = G.hard_margin(P) + 15 * G.HARD_BEHIND
    for name, fb1 in {"SILT": lambda tr: sl_frame(sound, machines, {t: (SLB.panel_knobs(), 55.0, 110) for t in range(16)}, trig=tr),
                      "STRATA": lambda tr: st_frame(sound, machines, {t: (_str_heavy(), 48.0) for t in range(16)}, trig=tr)}.items():
        if only and not {"BEHIND", "LASTOF16"} & set(only.split(",")):
            continue
        nb, again, at = (42, 60, 38) if name == "SILT" else (16, 40, 12)
        ok, _k, when, _w, _l = run(fb1, -1, 0, nb, again)
        _ok, _k, solo, _w, _l = run(cases[name], -1, 0, nb, again)
        n = len(solo.get(at, [])) - 1
        last = n - 2                                 # (its last own check: the two after it are the cost's and the walk's end)
        gap = max((y - x for x, y in zip(solo[at][1:n - 3], solo[at][2:n - 2])), default=0.0)      # between two of its own checks
        after = solo[at][n - 2] - solo[at][n - 3]    # from its last own check to the next read, its cost's: the deadline just missed, it ends as ever
        ok2, kills, _r, _w, left = run(fb1, at, last, nb, again)
        ok3, kills3, _r, _w, left3 = run(fb1, at, last + 1, nb, again)
        most = max((left or 0) + gap, (left3 or 0) + after)
        checks[f"{name}, fifteen behind it: cut at its last check, or the deadline just after it: the walk ends within its reserve ({room15})"] = bool(
            ok and _ok and ok2 and ok3 and kills and left and left3 and most <= room15)
        out[f"{name}, fifteen behind"] = {"kills": [kills, kills3], "left": [left, left3], "before": [round(gap), round(after)], "room": room15}
        print(f"    dlall {name}, fifteen behind: cut (KILLS {kills}): {round(gap)} + {left}; just missed (KILLS {kills3}): {round(after)} + {left3}; of {room15}", flush=True)
        # 0.62-t15 (the auditor's F126): the deadline met by the last sounding voice: only hard_margin(P) is kept, and 1,000 for each RIFT slot at rest after it, and
        # from it come its longest stretch without a check and the walk's end for sixteen slots. (The frame hardly busy before the walk, so all sixteen run)
        if only and "BEHIND" not in only.split(",") and "LASTOF16" not in only.split(","):
            continue
        many = 16 if name == "SILT" else 8           # (sixteen of STRATA's dearest do not fit a frame: eight sound, eight rest after them)
        room0 = G.hard_margin(P) + (16 - many) * G.HARD_BEHIND
        rest = (len(when.get(at, [])) - len(solo.get(at, []))) // 15       # the clock's reads a resting slot
        ok, _k, whole, w16, _l = run(fb1, -1, 0, nb, again, struck=many, busy=30_000)
        tm = whole.get(at, [])
        n = len(tm) - 1 - rest * (16 - many)       # the last sounding voice's end
        heard = sum(max(abs(v) for v in b_) > 1e-4 for b_ in w16[at:at + 1])
        gap, after = tm[n - 3] - tm[n - 4], tm[n - 2] - tm[n - 3]         # the last voice's: between its last two checks; after the last
        okc, killc, _r, _w, leftc = run(fb1, at, n - 2, nb, again, struck=many, busy=30_000, far=600_000)
        okm, killm, _r, _w, leftm = run(fb1, at, n - 1, nb, again, struck=many, busy=30_000, far=600_000)
        most = max((leftc or 0) + gap, (leftm or 0) + after)
        checks[f"{name}, the last one sounding on sixteen tracks: cut at its last check, or the deadline just after it: the walk ends within {room0} (F126)"] = bool(
            ok and okc and okm and heard and killc and leftc and leftm and most <= room0)
        out[f"{name}, the last of sixteen"] = {"reads": n, "kills": [killc, killm], "left": [leftc, leftm], "before": [round(gap), round(after)], "room": room0}
        print(f"    dlall {name}, the last of {many} sounding ({n} of {len(tm) - 1} reads): cut (KILLS {killc}): {round(gap)} + {leftc}; just missed (KILLS {killm}): "
              f"{round(after)} + {leftm}; of {room0}", flush=True)
    for name, fb in cases.items():
        if only and not any(name.startswith(x) for x in only.split(",")):
            continue
        # (SILT 1 sounds about 22 blocks after its trigger: its ringing block, and the next note, later)
        nb, again, ring = (72, 44, 38) if name.startswith("SILT") else (34, 24, 12)
        ok, kills0, when, w0, _ = run(fb, -1, 0, nb, again)
        checks[f"{name}: control: no jump, no kill"] = ok and kills0 == 0
        if not ok:
            checks[f"{name}: every block returns"] = False
            continue
        res = {}
        # (the auditor's F137: and a note struck over a ringing one: the block it arrives on, FASCIA 2's fade of the old note, and the one after)
        over = (("struck over", again), ("struck over, the block after", again + 1)) if name in ("F2 BAR", "CONTOUR", "SPALL", "ORGAN", "STRATA") else ()
        # (F152: blocks on which SILT's note waits for its lines, after the note's own; it reads all its knobs on each)
        wait_ = (("waiting", 3), ("waiting, later", 8)) if name == "SILT" else ()
        for what, at in (("ringing", ring), ("strike", 2), *wait_, *over):
            till = nb if at >= again else again
            tm = when[at]                            # each read, then the walk's end
            n = len(tm) - 1                     # 1: the guard lets it in; the last two: its cost measured, the walk's end; between: the voice's own
            own = list(range(2, n - 1))
            if not own:                              # no check of its own on this block: the whole block has to fit the reserve
                res[f"{what} whole"] = round(tm[-1] - tm[0])
                checks[f"{name} {what}: no check of its own, and the whole block within P/32"] = tm[-1] - tm[0] <= ROOM
                print(f"    dlall {name} {what}: no check; {round(tm[-1] - tm[0])} cycles from its admission to the walk's end", flush=True)
                continue
            lefts = {}
            for j in sorted({own[len(own) // 2], own[-1]} | (set() if at >= again else {own[0]})):
                ok, kills, _r, w, left = run(fb, at, j, nb, again)
                lefts[j] = left or 0
                tag = f"{name} {what}, check {j - 1} of {len(own)}"
                pk = [max(abs(v) for v in b_) for b_ in w] if ok else []
                fin = ok and all(math.isfinite(v) for b_ in w for v in b_)
                pk0 = [max(abs(v) for v in b_) for b_ in w0]
                checks[f"{tag}: returns, finite, the voice cut (SILT counts each player)"] = bool(fin and (kills == 1 or name.startswith("SILT") and kills > 1))
                if ok and not name.startswith("JUNCTION"):    # (JUNCTION's DEAD_TAIL ends the hit by design; one late block may not end another machine's note)
                    checks[f"{tag}: the note goes on after one late block"] = max(pk[at + 1:at + 7]) > 0.1 * max(pk0[at + 1:at + 7])
                checks[f"{tag}: the walk ends within P/32"] = left is not None and left <= ROOM
                if ok:
                    checks[f"{tag}: the cut block no louder than the voice"] = pk[at] <= 1.05 * max(pk0[max(0, at - 2):at + 1]) + 1e-4
                    if G.CUT_FADES and what != "strike" and not name.startswith(("SILT", "JUNCTION")):       # (F121: no click where it comes back)
                        f0 = [v for b_ in w0[at - 4:at + 4] for v in b_]
                        own_step = max(abs(y - x) for x, y in zip(f0, f0[1:]))
                        # (0.62-t15: or the slope of the fade itself, a line over the block's 32 samples: a slow, quiet tone's own steps are smaller
                        # than any fade's. The halving fade t14 failed with, half the level at once, is 16 times over it)
                        if name.startswith("F2 "):       # (its alone: the others pass without it)
                            own_step = max(own_step, 0.55 * max(abs(v) for v in f0) / 32)
                        back = next((b for b in range(at + 1, till) if pk[b] > 1e-5), None)
                        # (F124: and into the cut block)
                        checks[f"{tag}: no step past twice its own into the cut block"] = abs(w[at][0] - w[at - 1][-1]) <= 2 * own_step
                        checks[f"{tag}: no step past twice its own where it comes back"] = back is not None and abs(w[back][0] - w[back - 1][-1]) <= 2 * own_step
                    checks[f"{tag}: the next note heard"] = max(pk[again:]) > 0.25 * max(pk0[again:]) > 0
                    checks[f"{tag}: quiet or ringing on after it, never back from silence"] = not any(
                        pk[b] > 1e-3 and any(pk[x] <= 1e-4 and min(pk0[x], pk0[x - 1]) > 1e-4 for x in range(at + 1, b)) for b in range(at + 2, again))
                    # (2026-12-23: a block silent in the uncut note too, there or a block sooner (the cut one is late), is the patch's own: a TUBE
                    # speaks a block after its strike, and every colour at full dips)
                    if os.environ.get("DLALL_PEAKS"):
                        print(f"      {tag}\n        uncut {['%.4f' % x for x in pk0[at:again]]}\n        cut   {['%.4f' % x for x in pk[at:again]]}", flush=True)
                res[f"{what} {j - 1}/{len(own)}"] = (kills, left)
                print(f"    dlall {tag}: KILLS {kills}, {left} cycles to the walk's end, peaks {[round(x, 3) for x in pk[max(0, at - 1):at + 4]]}", flush=True)
            # the worst case: the deadline passes just after a check was read. The voice runs to its next one and is cut there (the
            # dearest cut measured), or, after its last, to the walk's end as it is
            gap = max((b_ - a_ for a_, b_ in zip(tm[1:n - 3], tm[2:n - 2])), default=0.0)
            worst = max(gap + max(lefts.values()) if gap else 0, tm[-1] - tm[n - 3])      # (n - 3: the last of its own; then the guard's two)
            res[f"{what}: past a check just passed"] = round(worst)
            checks[f"{name} {what}: a check passed just before the deadline: the walk still ends within P/32"] = worst <= ROOM
            print(f"    dlall {name} {what}: {round(worst)} cycles after a check just passed (between two checks {round(gap)}, from the last to the "
                  f"end {round(tm[-1] - tm[n - 3])}); from its admission to its first check {round(tm[1] - tm[0])}", flush=True)
        out[name] = res
    undo()
    for kk, v in checks.items():
        if not v or not only:
            print(f"  {'PASS' if v else 'FAIL'}  {kk}", flush=True)
    return {"ok": bool(checks) and all(checks.values()), "checks": checks, "numbers": out}


def step_dkept(init, sound, machines) -> dict:
    """RIFT v0.54 (REVIEW-v0.53-3's 3G-C1): DEAD_COST after STRIKE_EASE. A JUNCTION KICK on track 0 struck at block 2 and
    again at block 16, the GUARD on SAFE. A first run at K 1 measures the walk's start on block 16 (PRE steps) and the
    strike's cost (C); then block 16's clock runs at K from the walk's start, U cycles already used (the tracks before it busy), U and K
    chosen so the strike is admitted (now + its expectation under LIMIT) and then runs past the deadline (KILLS counts
    it). The slot's cost word after block 16 is the word it held before it, unchanged: the kept cost is not eased. The
    control: v0.53's first order (the kept cost, then STRIKE_EASE's three quarters) would store a different word, so the
    check tells the two orders apart"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB           # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    tracks = {0: (DB.panel_knobs("KICK", DEC=127), 40.0)}
    nb, hit = 20, 16
    checks, out = {"every run returns": True}, {}

    def run(kk, uu):
        b_now = {"b": 0}
        seen, pre = {}, {}

        def kof(b):
            return kk if b == hit else 1

        def used(b):
            return uu if b == hit else 0

        def clock(r):                            # K from the walk's start on (the tracks before it as U)
            base = (b_now["b"] + 1) * P + used(b_now["b"])
            n = getattr(r, "steps_n", 0)
            w0 = pre.get(b_now["b"])
            eff = n if w0 is None else w0 + kof(b_now["b"]) * (n - w0)
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + eff) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            seen[b_now["b"]] = (m2.word(r.state, FSC_L.cost), m2.word(r.state, G.KILLS))   # as the block starts
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + used(b_now["b"]) + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)          # SAFE

        def at_walk(r):
            pre.setdefault(b_now["b"], getattr(r, "steps_n", 0))
        hooks = {dsp.PERC_SW: at_perc, dsp.FSC_SW: at_walk}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return dd_frame(sound, machines, tracks, trig=(0,) if b in (2, hit) else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        checks["every run returns"] = checks["every run returns"] and rr["ok"]
        return seen, pre
    seen1, pre1 = run(1, 0)
    pre_n = pre1.get(hit, 0)
    c = ((seen1.get(hit + 1, (0, 0))[0] & G.COST_MASK) * 4) // 3     # the strike's cost (stored as 3/4 of it)
    met = []
    for room in (300_000, 330_000):              # where the walk starts: room under LIMIT for the strike's expectation
        kk = max(2, -(-(560_000 - room) // max(c, 1)) + 1)
        uu = room - pre_n
        if uu < 0 or c <= 0:
            print(f"    dkept: no case from {room} (K {kk}, PRE {pre_n}, C {c})", flush=True)
            continue
        seen, _ = run(kk, uu)
        before, k0 = seen.get(hit, (0, 0))
        after, k1 = seen.get(hit + 1, (0, 0))
        killed = k1 > k0
        out[f"K {kk} from {uu}"] = {"before": before, "after": after, "killed": killed}
        print(f"    dkept K {kk} from {uu} (PRE {pre_n}, C {c}): cost word {before:#x} -> {after:#x}, "
              f"the deadline met the strike: {killed}", flush=True)
        if killed:
            met.append(kk)
            cb = before & G.COST_MASK
            old = (before & ~G.COST_MASK) | (cb - (cb >> 2))
            checks[f"K {kk}: the kept cost word unchanged"] = after == before
            checks[f"K {kk}: control: the old order's word differs"] = old != before and cb >= 4
    checks["the deadline met the strike in at least one case"] = bool(met)
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_dstrike(init, sound, machines) -> dict:
    """RIFT v0.54 (REVIEW-v0.53-3's 3E-B1, perc.guard STRIKE_EXPECT): a JUNCTION slot's strike is expected at its last
    strike of the same TYPE record x 1.25, not at the type's table. For each type tried (the panel's defaults, ECO), a
    run at K 1 strikes slot 0 at blocks 2 and 16: STRIKE[0] holds the TYPE record and the strike's cost, and the cost
    word the eased 3/4 of it (the same measure). Then block 16's walk starts with room between the measured expectation
    and the table's: the strike plays (no left-out block counted). Controls: STRIKE[0] cleared before block 16, and
    STRIKE[0] with another TYPE record: the table speaks, the strike is left out (kept for the next block); and STRIKE[0]
    measured at twice the table, the walk started just over the table before LIMIT: expected at the table (the cap), so
    it plays; and (REVIEW-v0.54 S-B1) the heavy NORM panel on the same TYPE record at block 16: another tag, the table,
    left out"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.junction import bench as DB, program as DPg      # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    nb, hit = 20, 16
    checks, out = {"every run returns": True}, {}

    def run(ty, uu=0, poke=None, heavy=False):
        tracks = {0: (DB.panel_knobs(ty), 48.0)}
        # the heavy NORM panel (JN_PANEL, its TYPE record kept) for block 16's strike
        hv = {0: (DB.panel_knobs(ty, **{k: v for k, v in JN_PANEL.items() if k != "TYPE"}), 48.0)}
        b_now = {"b": 0}
        seen, pre = {}, {}

        def used(b):
            return uu if b == hit else 0

        def clock(r):
            base = (b_now["b"] + 1) * P + used(b_now["b"])
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            b = b_now["b"]
            base = (b + 1) * P
            seen[b] = {"strike": m2.word(r.state, G.STRIKE), "cost": m2.word(r.state, FSC_L.cost),
                       "skips": m2.word(r.state, G.SKIPS), "limit": m2.word(r.state, G.LIMIT), "hard": m2.word(r.state, G.HARD)}
            if poke is not None and b == hit:
                m2.poke(r.state, G.STRIKE, poke(seen[b]["strike"]) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + used(b) + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)          # SAFE

        def at_walk(r):
            pre.setdefault(b_now["b"], getattr(r, "steps_n", 0))
        hooks = {dsp.PERC_SW: at_perc, dsp.FSC_SW: at_walk}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return dd_frame(sound, machines, hv if heavy and b >= hit else tracks, trig=(0,) if b in (2, hit) else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        checks["every run returns"] = checks["every run returns"] and rr["ok"]
        return seen, pre
    tested = 0
    for ty in ("CYMBAL", "CLAP", "SNARE", "HAT"):
        seen, pre = run(ty)
        w, cw = seen[3]["strike"], seen[3]["cost"] & G.COST_MASK
        c, rec = w & G.STRIKE_COST, (w >> G.STRIKE_SHIFT) & 0x7F
        table = DPg.EXPECT[ty]
        lo = max(min(c + (c >> 2), table), table >> 1, 53_000)
        print(f"    dstrike {ty}: STRIKE {w:#x} (record {rec}, cost {c}), cost word {cw}; expected {lo} against the "
              f"table's {table}", flush=True)
        checks[f"{ty}: STRIKE kept at the first strike, its record the TYPE's"] = c > 0 and DPg.TYPE_FROM[DPg.TYPES.index(ty)] <= rec
        checks[f"{ty}: the cost word is the eased 3/4 of STRIKE's cost"] = cw == c - (c >> 2)
        if table - lo < 12_000 or tested:
            continue
        tested += 1
        room = (lo + table) // 2                   # where the walk starts: this far before the strike's line
        # (case, STRIKE[0] at block 16, room, the strike plays)
        for case, poke, rm, plays in (("measured", None, room, True),
                                      ("control: STRIKE cleared", lambda w_: 0, room, False),
                                      ("control: another TYPE record", lambda w_: w_ ^ (1 << G.STRIKE_SHIFT), room, False),
                                      # the cap: measured at twice the table, expected at the table, so room just over
                                      # the table lets it in (uncapped, 2.5 x the table would not)
                                      ("measured over the table, room over the table",
                                       lambda w_, table=table: (w_ & ~G.STRIKE_COST) | (2 * table), table + 12_000, True),
                                      # (REVIEW-v0.54 S-B1) the type's heavy NORM panel at block 16, the same TYPE record:
                                      # another tag, so the table, not the light strike's measure: left out
                                      ("control: a heavier panel on the same record", "heavy", room, False)):
            # (0.62-t14, program.HALF_CREDIT: the strike's line is halfway from LIMIT to HARD, so the room is counted from there)
            # (0.62-t16, guard.STRIKE_TO_HARD: from HARD)
            line = max(seen[hit]["hard"], seen[hit]["limit"]) if getattr(G, "STRIKE_TO_HARD", False) else seen[hit]["limit"] + (max(seen[hit]["hard"] - seen[hit]["limit"], 0) // 2 if getattr(DPg, "HALF_CREDIT", False) else 0)
            uu = line - rm - pre.get(hit, 0)
            if uu <= 0:
                checks[f"{ty} {case}: room to build it"] = False
                continue
            if poke == "heavy":
                sn, _ = run(ty, uu, None, heavy=True)
            else:
                sn, _ = run(ty, uu, poke)
            left = sn[hit + 1]["skips"] - sn[hit]["skips"]
            out[f"{ty} {case}"] = {"left_out": left, "room": rm}
            print(f"    dstrike {ty} {case}: room {rm}, left out at the strike: {left}", flush=True)
            checks[f"{ty} {case}: " + ("the strike plays" if plays else "the table speaks: left out")] = \
                (left == 0) if plays else (left > 0)
    checks["a type with room between its measure and its table was tested"] = tested > 0
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_grest(init, sound, machines) -> dict:
    """RIFT v0.55 (the owner, 2026-12-09, render D; QA's guard-cadence note): the guard's rest. QA's scene of 2026-12-08:
    STRATA (t1) and the FASCIA pad 08_glass_harmonica (t4) held from block 2, JUNCTION HAT OPEN 127 (t2) and CYMBAL
    RING 127 (t3) struck at block 8, SAFE. At K 2 (the overload: v0.53..v0.54 left the pad out one block in three, a
    500 Hz chop) no track changes between sounding and silent more than twice in any 64 blocks after the hit, the pad
    rests and comes back (out at least 24 blocks in a row, back at least 48), and the deadline ends nothing. At K 1.5
    every track sounds every block from its note on (the rest costs nothing where the frame has room). The check's
    control: v0.54's row (x x . repeated) fails it. 300 blocks"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.strata import bench as SB              # noqa: PLC0415
    from dnfw.junction import bench as DB            # noqa: PLC0415
    from dnfw.fascia import bench as FB              # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    pad = fsc_audition()["08_glass_harmonica"][0]
    skn = SB.panel_knobs()
    hat = DB.panel_knobs("HAT", OPEN=127, DEC=127)
    cym = DB.panel_knobs("CYMBAL", RING=127, DEC=127)
    nb, hit = 300, 8
    checks, out = {}, {}

    def flips(row, lo, hi):
        return max((sum(1 for i in range(a + 1, min(a + 64, hi)) if row[i] != row[i - 1]) for a in range(lo, max(lo + 1, hi - 63))),
                   default=0)

    def runs(row, ch):
        r, best, cur = [], 0, 0
        for x in row:
            cur = cur + 1 if x == ch else 0
            best = max(best, cur)
        return best
    for K in (2.0, 1.5, 2.5):                  # (RIFT v0.56, REVIEW-v0.55 K-B1: K 2.5, past what a rest absorbs)
        b_now = {"b": 0}
        kills = []

        def frame(b):
            fo = base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
            trig = []
            fo.header(FR.MACHINE, 1, STRP.TYPE)
            for w, k_ in zip(SB.knobs_words(skn), SB.DM.CONTROLS):
                fo.param(1, SB.DM.SLOTS[k_][1], w)
            fo.header(FR.NOTE, 1, FB.note_word(48.0))
            fo.header(FSP.VEL_OFFSET, 1, 127 << 8)
            fo.header(FR.MACHINE, 4, FSM.TYPE)
            fsc_params(fo, 4, pad)
            fo.header(FR.NOTE, 4, FB.note_word(55.0))
            fo.header(FSP.VEL_OFFSET, 4, FB.vel_word(0.9))
            if b == 2:
                trig += [1, 4]
            for t, kn in ((2, hat), (3, cym)):
                fo.header(FR.MACHINE, t, DDP.TYPE)
                for w, k_ in zip(DB.knobs_words(kn), DB.DM.CONTROLS):
                    fo.param(t, DB.DM.SLOTS[k_][1], w)
                fo.header(FR.NOTE, t, FB.note_word(60.0))
                fo.header(FSP.VEL_OFFSET, t, 127 << 8)
                if b == hit:
                    trig.append(t)
            for t in trig:
                fo.trigger(t, masks=(34,))
            return fo.to_bytes()

        def clock(r, K=K):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r, K=K):
            kills.append(m2.word(r.state, G.KILLS) or 0)
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)          # SAFE
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return frame(b)
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        rows = {t: "" for t in range(1, 5)}
        for b in range(len(rr.get("fsc", []))):
            fv = rr["fsc"][b]
            for t in rows:
                rows[t] += "x" if t in fv and V.peak(fv[t]["out"]) > 1e-4 else "."
        n = len(rows[1])
        kn = (kills[-1] - kills[0]) if len(kills) > 1 else 0
        out[f"K {K}"] = {"blocks": n, "kills": kn, "rows": rows, "halt": rr.get("halt")}
        for t, r_ in rows.items():
            print(f"    grest K {K} t{t}: {r_}", flush=True)
        name = f"K {K}"
        checks[f"{name}: {nb} blocks run"] = n >= nb
        if K == 2.5 and G.WHOLE_FALLS and G.PROBE_SILENT:
            # (v0.59, F45: past what a rest absorbs, a held FASCIA voice is tried again when its WHOLE has fallen under
            # the room, and a try that does not fit is cut by its checks, silent (PROBE_SILENT). So at K 2.5 the deadline
            # may end a block, but never one that is heard: on every block whose KILLS rose, the pad (t4) is silent)
            cut = [b for b in range(min(len(kills) - 1, n)) if kills[b + 1] != kills[b]]
            checks[f"{name}: the deadline ends no block that is heard ({len(cut)} cut, all silent)"] = all(rows[4][b] == "." for b in cut)
        else:
            checks[f"{name}: the deadline ends nothing"] = kn == 0
        if K == 2.0:
            # (RIFT v0.55's qwrap fix: no rest starts within G.STRIKE_QUIET blocks of a strike, where a burst and a
            # steady overload look alike; so the hit's own blocks may dip block by block, as v0.54 did, and the count
            # starts after them)
            q0 = hit + G.STRIKE_QUIET + 2
            for t, r_ in rows.items():
                checks[f"{name}: t{t} changes state at most twice in any 64 blocks from {q0} (the hit + its quiet)"] = flips(r_, q0, n) <= 2
                if t != 4:                         # (REVIEW-v0.55 G-C1: a track that never sounds would pass the count)
                    checks[f"{name}: t{t} sounds every block from {q0}"] = "." not in r_[q0:n]
            pr = rows[4][q0:]
            if G.BUDGET:
                # (stabilization, the budget's stage 1: a sounding voice meets only the last resort, now + WHOLE > HARD;
                # at K 2 the pad fits under HARD, so it is not rested: whole, every block. The rest cadence is K 2.5's)
                checks[f"{name} (BUDGET): the pad fits under HARD and sounds every block from {q0}"] = "." not in pr
            else:
                checks[f"{name}: the pad rests at least 24 blocks in a row and is back at least 48"] = (
                    runs(pr, ".") >= 24 and runs(pr[pr.find("."):], "x") >= 48)
        elif K == 1.5:
            for t, r_ in rows.items():
                start = 3 if t in (1, 4) else hit + 1
                checks[f"{name}: t{t} sounds every block from its note"] = "." not in r_[start:n]
        # (K 2.5: a kept voice tested against HARD is left out where it cannot end by it: the deadline ends nothing,
        # above; v0.55's blind keep killed it on most blocks there, by QA's arithmetic)
        elif G.BUDGET:
            # (the budget's stage 1, K 2.5: a real overload under HARD; v0.56's rest cadence keeps the pad from a
            # block-rate chop: it changes state at most twice in any 64 blocks after the hit's quiet)
            q0 = hit + G.STRIKE_QUIET + 2
            checks[f"{name} (BUDGET): the pad changes state at most twice in any 64 blocks from {q0}"] = flips(rows[4], q0, n) <= 2
    v54 = "xx." * 100
    checks["control: v0.54's one block in three fails the 64-block check"] = flips(v54, 0, len(v54)) > 2
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_koff(init, sound, machines) -> dict:
    """RIFT v0.52 (its review's second pass, K-B1): a note-off kept from a left-out block (KEPT_OFF) is not delivered to a
    slot that has a note on the block it would be: a note wins. SILT on track 0 struck at block 2 and bowed (its lines clear
    over 24 blocks); at block 50 its clock far past the deadline (K 40, SAFE: the walk leaves it out) and its note-off
    there; (a) a new note at 51: it bows (at least a third of its first note's level through 80..110); (b) the control,
    no new note: it fades (its level through 350..400 under (a)'s least through 80..110 and under 0.8 of its own bowed
    level; 2026-12-19: SILT's long tail (silt.live.LONG_TAIL) rings on, 0.67 of the bowed level at 350..400 in the
    model, where the old 52 ms release had it under (a)'s by 100..110; a note-off never delivered keeps it bowed)"""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.silt import bench as SIB            # noqa: PLC0415
    from dnfw.silt import machines as SIM         # noqa: PLC0415
    # (2026-12-22: SILT 2 swells more slowly: its model's new note is at 0.31 of the first through 80..110; one the old note-off released reads 0)
    part, said = (3, "a third") if SIM.SILT_V1 else (5, "a fifth")
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    sil = SIB.panel_knobs()
    nbs = {True: 120, False: 400}
    lv = {}
    checks = {}
    for case, renote in (("a new note on the block after", True), ("control: no new note", False)):
        b_now = {"b": 0}

        def kof(b):
            return 40 if b == 50 else 1

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + kof(b_now["b"]) * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, SMg.SETS_MAGIC)
            m2.poke(r.state, sets + 4, 0)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b, renote=renote):
            b_now["b"] = b
            trig = [0] if b == 2 or (renote and b == 51) else []
            return st_frame(sound, machines, {}, trig=trig, offs=[0] if b == 50 else [], silts={0: (sil, 50.0)})
        nb = nbs[renote]
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        rr.pop("state", None)
        pk = [V.peak(rr["fsc"][b][0]["out"]) if b < len(rr.get("fsc", [])) and 0 in rr["fsc"][b] else 0.0 for b in range(nb)]
        lv[case] = (max(pk[40:50]), min(pk[80:110]), max(pk[350:400]) if nb >= 400 else 0.0)
        print(f"    koff {case}: ok={rr['ok']} bowed {lv[case][0]:.4f} least 80..110 {lv[case][1]:.4f} most 350..400 {lv[case][2]:.4f}", flush=True)
        checks[f"{case}: every block returns"] = rr["ok"]
    a_, c_ = lv["a new note on the block after"], lv["control: no new note"]
    checks["a new note after a kept note-off bows: never under " + said + " of the first note's level through 80..110"] = a_[0] > 0 and a_[1] >= a_[0] / part
    checks["control: without it the note fades: by 350..400 under the new note's level and 0.8 of its own"] = \
        c_[2] < a_[1] and c_[2] < 0.8 * c_[0]
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": {k: list(v) for k, v in lv.items()}}


def step_mixcut(init, sound, machines) -> dict:
    """RIFT v0.32 (owner, 2026-11-28: a SILT line, one note at a time; a FASCIA sound played over it cuts the SILT
    voice out; CONTOUR's FDBK past 2 with anything else sounding cuts out all audio): SILT on track 0 struck every
    eighth block, FASCIA on track 1 struck at block 6 and held, CONTOUR on track 2 high (above B4, its four steps a
    sample) with FDBK stepped 0, 2, 3, 5, 10, 40 every eight blocks; the clock moved as fstress's at K x the
    instructions (K 1, 2, 3), the GUARD at each mode. Reported a block at a time: who is heard, the voices left
    out, our end over the frame, every buffer finite. A diagnosis step: its checks are the owner's case, each
    voice heard while the frame has room"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.silt import bench as SB            # noqa: PLC0415
    from dnfw.organ import live as OL            # noqa: PLC0415
    from dnfw.contour import bench as CB         # noqa: PLC0415
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    panel = fsc_audition()["20_snare_wires"][0]
    skn = SB.panel_knobs()
    fdbk = (0, 2, 3, 5, 10, 40)
    # (RIFT v0.55: 96 blocks, FDBK 40 from block 40 on. The guard's rest holds a voice out 32 blocks at a time; in 48
    # a rest begun at block 28 runs past the end, and "heard again in the last 16" read it as silenced for the note)
    nb = 8 * len(fdbk) + 48

    def frame(b):
        ck = CB.panel_knobs(FDBK=fdbk[min(b // 8, len(fdbk) - 1)])
        f = base_frame(sound, machines, t0=SLP.TYPE, trigger=False, others={1: FSM.TYPE, 2: CTP.TYPE})
        for w, ride in zip(SB.knobs_words(skn), OL.RIDES):
            f.param(0, FSM.SLOTS[ride][1], w)
        f.header(FR.MACHINE, 0, SLP.TYPE)
        f.header(FR.NOTE, 0, FB.note_word(48.0 + (b // 8) % 5))
        f.header(FSP.VEL_OFFSET, 0, 100 << 8)
        f.header(FR.MACHINE, 1, FSM.TYPE)
        fsc_params(f, 1, panel)
        f.header(FR.NOTE, 1, FB.note_word(55.0))
        f.header(FSP.VEL_OFFSET, 1, FB.vel_word(0.9))
        f.header(FR.MACHINE, 2, CTP.TYPE)
        for w, k_ in zip(CB.knobs_words(ck), CB.DM.CONTROLS):
            f.param(2, CB.DM.SLOTS[k_][1], w)
        f.header(FR.NOTE, 2, FB.note_word(74.0))
        f.header(FSP.VEL_OFFSET, 2, 127 << 8)
        trig = [t for t, on in ((0, b % 8 == 1), (1, b == 6), (2, b == 3)) if on]
        offs = [0] if b % 8 == 0 and b else []
        for t in trig:
            if t == 1:
                f.trigger(t)                     # (FASCIA's own, as fsc_frame)
            else:
                f.trigger(t, masks=(34,))
        for t in offs:
            f.trigger(t, masks=(36,))
        return f.to_bytes()

    out = {}
    heard = {}
    for K, mode in ((1, 0), (3, 0), (3, 1)):
        if True:
            b_now = {"b": 0}

            def clock(r, K=K):
                base = (b_now["b"] + 1) * P
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

            def at_perc(r, K=K, mode=mode):
                base = (b_now["b"] + 1) * P
                m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
                m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
                m2.poke(r.state, sets, SMg.SETS_MAGIC)
                m2.poke(r.state, sets + 4, mode)
            hooks = {dsp.PERC_SW: at_perc}
            hooks.update({s_: clock for s_ in sites})

            def fb(b):
                b_now["b"] = b
                return frame(b)
            rr = run_blocks(init, fb, nb, extra_hooks=hooks)
            st = rr.get("state")
            skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
            rr.pop("state", None)
            row = []
            for b in range(nb):
                blk = rr["buffers"][b] if b < len(rr["buffers"]) else None
                fv = rr["fsc"][b] if b < len(rr.get("fsc", [])) else {}
                if blk is None:
                    row.append("?")
                    continue
                h = "".join("x" if t in fv and V.peak(fv[t]["out"]) > 1e-4 else "." for t in range(3))
                fin = all(math.isfinite(x) for t in range(16) for x in blk[t])
                row.append(h if fin else "NaN")
            key = f"K{K} {'SAFE' if mode == 0 else 'LOOSE'}"
            out[key] = {"ok": rr["ok"], "skips": skips, "blocks": " ".join(row),
                        "instructions_per_block": rr.get("instructions", 0) // nb}
            heard[key] = row
            print(f"    mixcut {key}: ok={rr['ok']} skips={skips}  (SILT FASCIA CONTOUR; FDBK {fdbk} every 8)", flush=True)
            print("      " + " ".join(row), flush=True)
    def back(key, t, after=8):
        """track T never out longer than a rest from block AFTER on (not silenced for its note). RIFT v0.55: was
        "heard again in the last 16 blocks", which a 32-block rest (perc.guard.REST_HOLD) ending past the run failed"""
        r = heard.get(key, [])
        run, worst = 0, 0
        for x in r[after:]:
            run = run + 1 if not (len(x) == 3 and x[t] == "x") else 0
            worst = max(worst, run)
        return worst <= G.REST_HOLD + 9 and any(len(x) == 3 and x[t] == "x" for x in r[after:])
    checks = {"every block returns": all(o["ok"] for o in out.values()),
              "every buffer finite": all("NaN" not in o["blocks"] for o in out.values()),
              "K1: each machine heard throughout once struck (no voice left out)": out["K1 SAFE"]["skips"] == 0,
              # RIFT v0.32: a voice left out is not stolen at the second block: at three times the instructions,
              # with FASCIA struck over them, SILT and CONTOUR come back within the run (until v0.31, CONTOUR was
              # silent from FASCIA's strike to the end)
              "K3: SILT, FASCIA and CONTOUR each heard, never out longer than a rest from block 8 (none silenced for the note)":
                  all(back("K3 SAFE", t) for t in range(3)),
              # RIFT v0.34 (fair turns): on LOOSE too (v0.32 left CONTOUR, last in the order, out to the end there)
              **({"K3 LOOSE: SILT, FASCIA and CONTOUR each heard again in the last 16 blocks (fair turns)":
                  all(back("K3 LOOSE", t) for t in range(3))} if __import__("dnfw.perc.guard", fromlist=["x"]).FAIR_TURNS else {
                  # RIFT v0.34 (the v0.35 review's C1): v0.35's rule on LOOSE: at most one voice waits, the rest play
                  # whole (each heard in 14 or more of the last 16 blocks)
                  "K3 LOOSE (no turns): at least two of SILT, FASCIA and CONTOUR heard in 14 of the last 16 blocks":
                      sum(sum(1 for x in heard.get("K3 LOOSE", [])[-16:] if len(x) == 3 and x[t] == "x") >= 14
                          for t in range(3)) >= 2})}
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_gmode(init, sound, machines) -> dict:
    """RIFT v0.31 (the owner, 2026-11-28: "i want an option to lessen or remove it for users"): RIFT
    SETTINGS' GUARD (voices rendered: block buffers with sound in them), as the ColdFire's two words at the WIRE area's end give it (SM.SETS_AREA, poked at
    PERC's entry every block, as link.c's K_SETS leaves them), on dstress's load (sixteen JUNCTION
    voices, CY ALLOY, a note a block, the clock made to move). No words, a wrong magic and a mode
    that is none (3) must all be SAFE: every buffer bit for bit the run with SAFE's own words; under
    each setting every block returns, every buffer is finite and our voices end inside the frame (OFF:
    by 0.95 of it, the limit still kept before a voice starts). Where the setting decides (all sixteen
    struck on one block, each slot's last cost 160,000 cycles), LOOSE leaves out fewer voices than SAFE
    and OFF fewer than LOOSE, each running further into the frame.
    Then the walk's cost stamps (a tester: JUNCTION dropping its first notes after it was loaded):
    every slot's cost word poked (160,000 cycles stamped JUNCTION, 200,000 FASCIA) on the block that strikes all sixteen. Stamped by
    JUNCTION itself (its last cost: it speaks), far more voices are left out than when stamped by
    FASCIA (another machine's cost: none, only the floors speak) or garbage (0xFFFFFFFF); FASCIA's
    and garbage's alike. The negative control: without the stamps the two would be the same."""
    from dnfw.perc import guard as G
    from dnfw.junction import bench as DB           # noqa: PLC0415
    from dnfw.sampler import machines as SMg        # noqa: PLC0415
    P = 666_667
    # (0.62-t14: the engines' savings let SAFE fit every voice of the first load at two cycles an instruction, 0.68 of the frame: three there;
    # the sixteen struck on one block stay at two)
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    # RIFT v0.43: JUNCTION's KICK (its lightest strike, near DIGIDRUM's drums): with CYMBAL one strike takes most of the
    # frame, and on the block that strikes all sixteen SAFE and LOOSE then fit the same one voice (no setting decides)
    kn = DB.panel_knobs("KICK", DEC=127, LAYER=127, DIFF=127, QUAL=0)
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    tracks = {t: (kn, 36.0 + (t * 5) % 24) for t in range(16)}
    nb = 24

    def run(words, cost_word=None, trig_all=False):
        K = 2 if trig_all else 3
        b_now = {"b": 0}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            for k, w in enumerate(words if words is not None else (0, 0)):
                m2.poke(r.state, sets + 4 * k, w & 0xFFFFFFFF)
            if cost_word is not None and b_now["b"] == 8:
                for t in range(16):
                    m2.poke(r.state, FSC_L.cost + 4 * t, cost_word)
                m2.poke(r.state, G.SKIPS, 0)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            if trig_all:
                return dd_frame(sound, machines, tracks, trig=tuple(range(16)) if b == 8 else ())
            return dd_frame(sound, machines, tracks, trig=(b % 16,) if b >= 2 else ())
        rr = run_blocks(init, fb, 9 if trig_all else nb, extra_hooks=hooks)
        st = rr.get("state")
        out = {"ok": rr["ok"], "halt": rr.get("halt")}
        if rr["ok"]:
            out["skips"] = m2.word(st.state, G.SKIPS)
            out["mode"] = m2.word(st.state, G.GMODE)
            out["end"] = round(((m2.word(st.state, G.OURS_END) - m2.word(st.state, G.MARK0)) & 0xFFFFFFFF) / P, 3)
            out["finite"] = all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
            out["bits"] = [tuple(blk[t]) for blk in rr["buffers"] for t in range(16)]
            # the voices rendered: a block's track buffer with sound in it (a voice left out is zeroed)
            out["rendered"] = sum(1 for blk in rr["buffers"] for t in range(16) if max(abs(x) for x in blk[t]) > 1e-6)
            out["per_block"] = [sum(1 for t in range(16) if max(abs(x) for x in blk[t]) > 1e-6) for blk in rr["buffers"]]
        print(f"    gmode {words} {cost_word}: { {k: v for k, v in out.items() if k != 'bits'} }", flush=True)
        return out
    M = SMg.SETS_MAGIC
    r = {"safe": run((M, 0)), "none": run(None), "magic": run((M ^ 1, 2)), "three": run((M, 3)),
         "loose": run((M, 1)), "off": run((M, 2))}
    good = all(x["ok"] and x["finite"] for x in r.values())
    sk = {k: x.get("skips") for k, x in r.items()}
    checks = {
        "every block returns, every buffer finite, under each setting": good,
        "GMODE as the words say (SAFE 0 for none, a wrong magic, a 3)":
            good and [r[k]["mode"] for k in ("safe", "none", "magic", "three", "loose", "off")] == [0, 0, 0, 3, 1, 2],
        "no words, a wrong magic, a 3: SAFE bit for bit": good and all(r[k]["bits"] == r["safe"]["bits"] for k in ("none", "magic", "three")),
        "SAFE leaves voices out on this load (the control)": good and sk["safe"] > 0,
        "our voices end inside the frame (SAFE, LOOSE by 0.8; OFF by 0.95)":
            good and r["safe"]["end"] <= 0.8 and r["loose"]["end"] <= 0.8 and r["off"]["end"] <= 0.95,
    }
    # the setting where it decides: all sixteen struck on one block, each slot's cost word JUNCTION's own
    # 160,000 cycles (expected 200,000), so how far into the frame a voice may start is the expected cost's
    # (on dstress's load the limit itself binds, so every setting renders alike there)
    # RIFT v0.43 (the step run): a JUNCTION strike block costs about 82,000 cycles whatever the panel (its networks
    # built at the trig), more than LOOSE's quarter off a capped word (62,500 at COST_CAP), so at 200,000 SAFE and
    # LOOSE fitted the same two (starts near 67k, 149k, 231k into the frame, the limit near 400k). At 160,000 SAFE
    # expects 200,000 (a start by about 200k: two) and LOOSE 150,000 (by about 250k: three)
    # RIFT v0.49 (JUNCTION's strike about a fifth cheaper: at 160,000 SAFE and LOOSE fitted the same three): 200,000,
    # SAFE expecting 250,000 (two start) and LOOSE 187,500 (three)
    own_word = (5 << G.STAMP_SHIFT) | 200_000
    md = {k: run((M, k), own_word, True) for k in (0, 1, 2)}
    okm = all(x["ok"] and x["finite"] for x in md.values())
    # (a voice's first sound is the block after its strike: the strike block's measure is the voices left
    # out on it, the skips, and how far into the frame our voices ran)
    # (v0.58: under BUDGET_STRIKE a strike is tested halfway between LIMIT and HARD on SAFE too, so SAFE may start as
    # many of these JUNCTION strikes as LOOSE (13 skips each; v0.57's LIMIT test: 14 and 13); LOOSE never fewer, OFF
    # still fewer than both)
    if G.BUDGET and G.BUDGET_STRIKE:
        ok_order = md[0]["skips"] >= md[1]["skips"] > md[2]["skips"] and md[0]["end"] <= md[1]["end"] < md[2]["end"]
    else:
        ok_order = md[0]["skips"] > md[1]["skips"] > md[2]["skips"] and md[0]["end"] < md[1]["end"] < md[2]["end"]
    checks["the voices struck together: LOOSE leaves out no more than SAFE (fewer without BUDGET_STRIKE), OFF fewer than LOOSE, each running further into the frame"] = \
        okm and ok_order
    checks["OFF still ends inside the frame (by 0.95) with all sixteen struck"] = okm and md[2]["end"] <= 0.95
    own = md[0]
    other, junk = run((M, 0), (1 << G.STAMP_SHIFT) | 200_000, True), run((M, 0), 0xFFFFFFFF, True)
    ok2 = all(x["ok"] and x["finite"] for x in (own, other, junk))
    checks["a cost JUNCTION measured speaks: more voices left out than with FASCIA's cost or garbage (none)"] = \
        ok2 and own["skips"] > other["skips"] and own["skips"] > junk["skips"]
    checks["FASCIA's cost and garbage alike: neither speaks for JUNCTION"] = ok2 and other["skips"] == junk["skips"] \
        and other["bits"] == junk["bits"]
    nums = {k: {kk: vv for kk, vv in x.items() if kk != "bits"} for k, x in r.items()}
    nums.update({f"struck_{('safe', 'loose', 'off')[k]}": {kk: vv for kk, vv in x.items() if kk != "bits"} for k, x in md.items()})
    nums.update({"stamp_fascia": {kk: vv for kk, vv in other.items() if kk != "bits"},
                 "stamp_garbage": {kk: vv for kk, vv in junk.items() if kk != "bits"}})
    return {"ok": all(checks.values()), "checks": checks, "numbers": nums}


def step_gfloor(init, sound, machines) -> dict:
    """RIFT v0.41 (the second review's 2-G1): the guard's strike floor through LOOSE and OFF, on a FASCIA note.
    At the walk's entry (wr_fsc) on one chosen block, LIMIT is set ROOM cycles past the clock there, so the
    room a slot finds is about ROOM less the walk's own work before it.
    (a) A FASCIA note struck on a resting slot with 80,000 of room: left out on its strike block and kept
    (FASCIA_FLOOR 108,000), on LOOSE as on SAFE (LOOSE no longer eases a floor: before, 45,000 fitted); with
    140,000 of room it plays (the control). The kept note sounds on the blocks after.
    (b) OFF: a FASCIA strike with 18,000 of room: left out and kept (it needs its floor less P/8, about 24,700);
    a FASCIA voice already sounding, at the same room and no note: plays on OFF; the control: SAFE's words leave
    that sounding voice out."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg        # noqa: PLC0415
    K, P = 2, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    M_ = SMg.SETS_MAGIC
    panel = dict(DEC=90, MIX=40)

    def run(mode, room, at_block, strike_block, blocks, hard=False):
        b_now = {"b": 0}
        seen = {}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, M_)
            m2.poke(r.state, sets + 4, mode)

        def at_fsc(r):
            if b_now["b"] == at_block:
                m2.poke(r.state, G.LIMIT, (K * getattr(r, "steps_n", 0) + room) & 0xFFFFFFFF)
                if hard:                   # v0.57 (BUDGET: a sounding voice is tested against HARD): HARD the same
                    m2.poke(r.state, G.HARD, (K * getattr(r, "steps_n", 0) + room) & 0xFFFFFFFF)
                seen["skips0"] = m2.word(r.state, G.SKIPS)
        hooks = {dsp.PERC_SW: at_perc, dsp.FSC_SW: at_fsc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return fsc_frame(sound, machines, {0: (panel, 60, 1.0)}, trig=(0,) if b == strike_block else ())
        rr = run_blocks(init, fb, blocks, extra_hooks=hooks)
        st = rr.get("state")
        out = {"ok": rr["ok"], "halt": rr.get("halt")}
        if rr["ok"]:
            out["skips"] = (m2.word(st.state, G.SKIPS) or 0) - (seen.get("skips0") or 0)
            out["kept"] = (m2.word(st.state, G.KEPT) or 0) & 1
            out["sound"] = [float(max(abs(x) for x in blk[0])) for blk in rr["buffers"]]
        print(f"    gfloor mode {mode} room {room} at {at_block} strike {strike_block}: "
              f"{ {k: v for k, v in out.items() if k != 'sound'} }", flush=True)
        return out
    # (a) the strike block is 4; runs to it (its skips and kept bit), then on (the kept note heard)
    # (v0.58: under BUDGET_STRIKE a strike is tested halfway between LIMIT and HARD: the room is set on both, as (b)'s
    # control does for a sounding voice; with HARD left at P - P/4 the strike fitted under the halfway line)
    hs = bool(G.BUDGET and G.BUDGET_STRIKE)
    SHORT, ROOM, HELD = 80_000, 140_000, 18_000
    if not FSM.FASCIA_V1:                        # FASCIA 2's plain note: its floor 25,000, 18,750 if LOOSE eased it; about 8,000 held
        SHORT, ROOM, HELD = 22_500, 45_000, 7_000
    a_loose = run(1, SHORT, 4, 4, 5, hard=hs)
    a_safe = run(0, SHORT, 4, 4, 5, hard=hs)
    a_room = run(1, ROOM, 4, 4, 5, hard=hs)
    a_on = run(1, SHORT, 4, 4, 14, hard=hs)
    # (b) OFF: a strike at block 4 with 18,000 of room; a voice struck at block 2 and sounding, 18,000 at block 8
    # (2026-12-17, the auditor's F84: with OFF asking min(SAFE's, floor - P/8), the strike's room is the halfway line's
    # unless HARD is poked beside LIMIT, as (a) and (b)'s control already do)
    b_strike = run(2, HELD, 4, 4, 5, hard=hs if G.F84_OFF_MIN else False)
    b_sound = run(2, HELD, 8, 2, 9)
    b_safe = run(0, HELD, 8, 2, 9, hard=G.BUDGET)   # (BUDGET: with HARD as low as LIMIT, as v0.56's test)
    allr = (a_loose, a_safe, a_room, a_on, b_strike, b_sound, b_safe)
    ok_runs = all(x["ok"] for x in allr)
    checks = {
        "every run returns every block": ok_runs,
        f"(a) LOOSE, {SHORT:,} of room: the struck FASCIA note left out and kept": ok_runs
            and a_loose["skips"] == 1 and a_loose["kept"] == 1,
        "(a) SAFE decides the same (LOOSE eases no floor)": ok_runs and a_safe["skips"] == 1 and a_safe["kept"] == 1,
        f"(a) the control: {ROOM:,} of room plays it": ok_runs and a_room["skips"] == 0,
        "(a) the kept note sounds on the blocks after": ok_runs and any(v > 1e-6 for v in a_on["sound"][6:]),
        f"(b) OFF, {HELD:,} of room: a FASCIA strike left out and kept": ok_runs
            and b_strike["skips"] == 1 and b_strike["kept"] == 1,
        "(b) OFF, the same room: a sounding FASCIA voice plays": ok_runs and b_sound["skips"] == 0,
        "(b) the control: SAFE leaves that sounding voice out": ok_runs and b_safe["skips"] == 1,
    }
    nums = {n: {k: v for k, v in x.items() if k != "sound"} for n, x in zip(
        ("a_loose", "a_safe", "a_room", "a_on", "b_strike", "b_sound", "b_safe"), allr)}
    return {"ok": all(checks.values()), "checks": checks, "numbers": nums}



GCHORD_KEEP_CONTROL = True   # 2026-12-17 (perf/fascia-lean): gchord's control = the strike's block left notes out


def step_gchord(init, sound, machines) -> dict:
    """RIFT v0.42 (the second review's 2-G2): how many FASCIA notes struck together on one step play before
    the guard leaves one out, on SAFE and LOOSE. N FASCIA tracks (1..8) struck on block 4, the guard's own
    LIMIT (no reading of the stock's tail here: 0.6 P), the clock at K = 2 cycles an instruction (gfloor's
    model, not the unit's: the unit's own figures come from RIFT SETTINGS' FUNC line, A3). Checks: every run
    returns every block; one note always plays; more notes never leave fewer out; as many voices sound after
    the strike as play on it; three notes: the one left out is kept and heard. The counts are the finding
    (numbers): which notes are heard after a chord past what a block holds."""
    import numpy as np                           # noqa: PLC0415
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg        # noqa: PLC0415
    K, P = 2, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    M_ = SMg.SETS_MAGIC
    panel = dict(DEC=90, MIX=40)
    if not FSM.FASCIA_V1:                        # FASCIA 2 plays eight of these at K 2: its heaviest, on a slower clock
        K, panel = 4, f2_heavy()
    STRIKE, BLOCKS = 4, 14                       # (v0.43: a kept note may come up to KEEP_MAX blocks late)

    def run(mode, n):
        b_now = {"b": 0}
        seen = {}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
            m2.poke(r.state, sets, M_)
            m2.poke(r.state, sets + 4, mode)
            if b_now["b"] == STRIKE:
                seen["skips0"] = m2.word(r.state, G.SKIPS) or 0
            if b_now["b"] == STRIKE + 1:
                seen["skips1"] = m2.word(r.state, G.SKIPS) or 0
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return fsc_frame(sound, machines, {t: (panel, 48 + 3 * t, 1.0) for t in range(n)},
                             trig=tuple(range(n)) if b == STRIKE else ())
        rr = run_blocks(init, fb, BLOCKS, extra_hooks=hooks)
        out = {"ok": rr["ok"], "halt": rr.get("halt")}
        if rr["ok"] and "skips1" in seen:
            out["left_out"] = seen["skips1"] - seen["skips0"]
            out["heard_after"] = [t for t in range(n)
                                  if any(b_ is not None and float(np.max(np.abs(np.array(b_, np.uint32).view(np.float32)))) > 1e-6
                                         for b_ in fsc_bits(rr, t)[STRIKE + 2:])]
            out["heard_on"] = [t for t in range(n)        # (sounding by the strike's next block: the control)
                               if any(b_ is not None and float(np.max(np.abs(np.array(b_, np.uint32).view(np.float32)))) > 1e-6
                                      for b_ in fsc_bits(rr, t)[STRIKE:STRIKE + 2])]
        print(f"    gchord mode {mode} notes {n}: { {k: v for k, v in out.items()} }", flush=True)
        return out
    res = {m: {n: run(m, n) for n in (1, 2, 3, 4, 6, 8)} for m in (0, 1)}
    ok_runs = all(x["ok"] and "left_out" in x for r in res.values() for x in r.values())

    def plays(m):
        return max((n for n, x in res[m].items() if x.get("left_out") == 0), default=0)
    checks = {
        "every run returns every block": ok_runs,
        "one FASCIA note always plays (SAFE, LOOSE)": ok_runs and all(res[m][1]["left_out"] == 0 for m in res),
        "more notes on the step never leave fewer out": ok_runs and all(
            [res[m][n]["left_out"] for n in sorted(res[m])] == sorted(res[m][n]["left_out"] for n in res[m])
            for m in res),
        # (the finding, 2026-12-02: past what one block holds, the notes left out are not all heard later: the
        # guard keeps one note, and the rest go silent while the voices before them in the order fill the block;
        # held to what the block holds: as many voices sound after the strike as could sound on it, and a note
        # left out on its strike, when it is the one kept, is heard)
        "as many voices sound after the strike as play on it": ok_runs and all(
            len(x["heard_after"]) >= min(n, plays(m)) for m, r in res.items() for n, x in r.items()),
        "the note kept is heard after (one note left out on a short block)": ok_runs and all(
            res[m][3]["heard_after"] == [0, 1, 2] for m in res),
        # RIFT v0.43 (v0.42's review, G-B1): a kept note is kept again up to KEEP_MAX blocks, so a chord past
        # what one block holds comes in a note or two a block: every note sounds (is struck), up to eight. (Past
        # what the frame holds at the runner's clock, the guard then leaves voices out as ever: some notes struck
        # go quiet again; how many hold is the FUNC readings' question, not this check's)
        "every note of a chord sounds, up to eight (G-B1)": ok_runs and all(
            sorted(set(x["heard_on"]) | set(x["heard_after"])) == list(range(n)) for r in res.values() for n, x in r.items()),
        # the control the review asked for: eight notes do not all sound by the strike's next block, so the
        # check above stands on the keep, not on a block that holds them all
        # (perf/fascia-lean, 2026-12-17: a lean voice is cheap enough that the four notes left out on the strike's
        # block are kept and struck on the next, inside this window: the control now asks that the strike's own block
        # left notes out, which is what makes the check above stand on the keep)
        "the control: eight notes are not all sounding by the strike's next block": ok_runs and all(
            (res[m][8]["left_out"] > 0) if GCHORD_KEEP_CONTROL else (len(res[m][8]["heard_on"]) < 8) for m in res),
    }
    nums = {"notes that play on one step (runner clock)": {"SAFE": plays(0), "LOOSE": plays(1)},
            "notes heard after the strike": {("SAFE", "LOOSE")[m]: {n: x.get("heard_after") for n, x in r.items()}
                                             for m, r in res.items()},
            "runs": {("SAFE", "LOOSE")[m]: {n: {k: v for k, v in x.items()} for n, x in r.items()}
                     for m, r in res.items()}}
    print(f"    gchord: notes that play on one step: SAFE {plays(0)}, LOOSE {plays(1)}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": nums}


def step_functime(init, sound, machines) -> dict:
    """RIFT v0.42 (its review, C2): the FUNC line's units in the idle packet (tdm_tx, LINK_BUF): a FASCIA note on
    track 0 (slot 0) puts its slot's cost, the walk's own cost word less its stamp, / 4, in unit 23 (the review's
    B1: it read PERC's COST_PERC, 0 in RIFT); LIMIT / 16 in unit 39; the worst headroom signed + 0x8000 in unit 42
    (B2), a frame's in the block it was measured. The control: stock tracks only, unit 23 is 0."""
    from dnfw.perc import guard as G
    from dnfw.fascia import program as FP           # noqa: PLC0415
    walk_cost = FP.layout().cost
    panel = dict(DEC=90, MIX=40)

    K, P = 2, 666_667                               # gfloor's clock: 2 cycles an instruction
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    def run(with_note):
        seen = []

        def after_smp(r):
            u = [(m2.word(r.state, SM.LINK_BUF + 4 * k) or 0) & 0xFFFF for k in range(43)]
            seen.append({"magic": u[0], "u23": u[23], "u39": u[39], "u42": u[42],
                         "walk": ((m2.word(r.state, walk_cost) or 0) & G.COST_MASK) >> 2,
                         "limit": ((m2.word(r.state, G.LIMIT) or 0) & 0xFFFFFFFF) >> 4})

        b_now = {"b": 0}

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def fb(b):
            b_now["b"] = b
            if with_note:
                return fsc_frame(sound, machines, {0: (panel, 60, 1.0)}, trig=(0,) if b == 1 else ())
            return base_frame(sound, machines, t0=4, trigger=False).to_bytes()
        hooks = {dsp.PING_SW: after_smp, dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})
        rr = run_blocks(init, fb, 6, extra_hooks=hooks)
        print(f"    functime note={with_note}: {seen[-3:]}", flush=True)
        return rr["ok"], seen
    ok1, s1 = run(True)
    ok0, s0 = run(False)
    # the packet is built at PING_SW of block b from the words the walk left in block b - 1
    idle = [x for x in s1[2:] if x["magic"] == SM.POS_MAGIC]
    checks = {
        "both runs return every block": ok1 and ok0,
        "the idle packet goes out (POS_MAGIC) on the blocks read": bool(idle),
        "a FASCIA note: unit 23 is its slot's cost / 4, not 0, and the walk's own word's (B1)":
            bool(idle) and all(x["u23"] > 0 for x in idle)
            and any(abs(x["u23"] - y["walk"]) <= 1 for x, y in zip(s1[3:], s1[2:])),
        "unit 39 is LIMIT / 16": bool(idle) and all(abs(x["u39"] - min(x["limit"], 0xFFFF)) <= 1 for x in idle),
        "unit 42 is a signed reading (+ 0x8000), 0xFFFF only with none (B2)":
            bool(idle) and all(x["u42"] != 0 for x in idle),
        "the control: stock tracks only, unit 23 is 0": ok0 and all(x["u23"] == 0 for x in s0[2:]),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"note": s1, "stock": s0}}

# -- RIFT v0.17: PLATEAU, the first FX machine -----------------------------------------------------
def plt_frame(sound, machines, plts: dict, fascias: dict, trig=()) -> bytes:
    """a frame: PLTS = {t: (knobs, note, mask)} on PLATEAU, FASCIAS = {t: (panel, note, vel)} on FASCIA;
    TRIG the tracks triggered (mask 34); every slot routed to its own track (0xa5a + 2 t: the tracks'
    blocks PLATEAU's bus reads, TRK_BUF, and its own track's word)"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.plateau import bench as PB, machines as PM_   # noqa: PLC0415
    t0 = PLP.TYPE if 0 in plts else FSM.TYPE
    f = base_frame(sound, machines, t0=t0, trigger=False)
    for t, (kn, note, mask) in plts.items():
        f.header(FR.MACHINE, t, PLP.TYPE)
        for w, ride in zip(PB.knobs_words(kn), PB.RIDES):
            f.param(t, FSM.SLOTS[ride][1], w)
        for v, ride in zip(PM_.mask_values(mask), PM_.MASK_RIDES):
            f.param(t, FSM.SLOTS[ride][1], FSM.word_of(ride, v))
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, 127 << 8)
    for t, (panel, note, vel) in fascias.items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t, masks=(34,))
    for t in range(16):
        f.put(0xA5A + 2 * t, t)
        if os.environ.get("LSOAK_FILTER"):           # (0.62-t20) every track on this filter type, FREQ 100, RESO 80; its time after our part is TAIL's
            f.header(FR.FILTER, t, int(os.environ["LSOAK_FILTER"]))
            f.param(t, 67, 100 * 256)
            f.param(t, 68, 80 * 256)
    return f.to_bytes()


def plt_live(rr, t: int, knobs_of, notes: dict, mask: int, shared=None, skew=0):
    """live.Voice for SLOT T on the bus the DSP read (each block's TRK_BUF, captured at FASCIA's entry):
    KNOBS_OF(b), NOTES = {block: note}. SKEW (the negative control) moves LEV in live only"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    from dnfw.plateau import bench as PB, live as PLV   # noqa: PLC0415
    v = PLV.Voice(t, shared)
    out, note = [], 60.0
    for b, blk in enumerate(rr.get("fsc", [])):
        k = PB.live_knobs(PB.knobs_words(knobs_of(b)))
        k["LEV"] = min(127, k["LEV"] + skew)
        trk = blk.get(t, {}).get("trk")
        if trk is None:
            out.append(np.zeros(32, np.float32))
            continue
        ls = [np.array(x[:32], np.uint32).view(np.float32) for x in trk]
        rs = [np.array(x[32:], np.uint32).view(np.float32) for x in trk]
        if b in notes:
            note = notes[b]
        out.append(np.asarray(v.block(k, b in notes, FB.note_seen(note), PLV.bus_sum(ls, rs, mask, t)), np.float32))
    return out


def step_plateau(init, sound, machines) -> dict:
    """RIFT v0.17: PLATEAU's assembled code against live.Voice, bit for bit, in FASCIA's walk, on the bus
    the DSP read: two FASCIA tracks playing into it (its own track in the mask too: never summed); the
    lines' clearing (silent), then the reverb; every knob moving; TUNED and HOLD with DRV; a second
    PLATEAU track taking the one instance (the first goes silent); a negative control (LEV + 1 in live)."""
    import numpy as np                           # noqa: PLC0415
    from dnfw.plateau import bench as PB, live as PLV   # noqa: PLC0415
    res, bad = {}, []
    clear = -(-PLV.TOTAL // PLV.CHUNK)
    T, mask = 3, (1 << 0) | (1 << 5) | (1 << 3)
    fp = fsc_audition()["01_tubular_bell"][0]
    srcs = {0: (fp, 60, 1.0), 5: (fp, 67, 0.8)}

    def judge(name, rr, want, t=T, need_sound=True):
        ex = fsc_exact(rr)
        lb, dmax = fsc_vs_live(rr, t, want)
        got = [np.array(b_, np.uint32).view(np.float32) for b_ in fsc_bits(rr, t) if b_ is not None]
        pk = float(max((np.max(np.abs(np.nan_to_num(g, nan=0.0, posinf=0.0, neginf=0.0))) for g in got), default=0.0))
        ok = bool(rr["ok"] and ex[1:] == (0, 0) and lb == 0 and (pk > 1e-4 or not need_sound))
        bus_pk, bus_bad = 0.0, 0                 # the bus as it read it (its sources heard? not finite?)
        for blk in rr.get("fsc", []):
            trk = blk.get(t, {}).get("trk")
            if trk:
                for k in range(16):
                    if mask >> k & 1 and k != t:
                        xs = np.array(trk[k], np.uint32).view(np.float32)
                        bus_bad += int(np.sum(~np.isfinite(xs)))
                        fin = xs[np.isfinite(xs)]
                        bus_pk = max(bus_pk, float(np.max(np.abs(fin))) if fin.size else 0.0)
        res[name] = {"ok": ok, "model_mismatch": ex[1:], "live_blocks_differing": lb, "max_abs_diff": dmax,
                     "peak": pk, "bus_peak": bus_pk, "bus_not_finite": bus_bad, "halt": rr.get("halt")}
        if not ok:
            bad.append(name)
        print(f"    plateau {name}: {'ok' if ok else 'FAIL'} (max |dsp - live| {dmax:.3g}, peak {pk:.3g}, bus {bus_pk:.3g} ({bus_bad} not finite), "
              f"fsc slots {sorted({k for blk in rr.get('fsc', []) for k in blk})})", flush=True)
    n = clear + 22
    pk_ = PB.panel_knobs(DCAY=100, IGN=110)

    def trig_at(b, extra=()):
        return tuple(t for t, at in ((T, 1), (0, 3), (5, 3), (0, clear + 4), (5, clear + 8)) if b == at) + extra
    rr = run_blocks(init, lambda b: plt_frame(sound, machines, {T: (pk_, 60.0, mask)}, srcs, trig=trig_at(b)), n)
    want = plt_live(rr, T, lambda b: pk_, {1: 60.0}, mask)
    judge("two FASCIA tracks into it, its own track never summed", rr, want)
    quiet = all(not any(x for x in (fsc_bits(rr, T)[b] or [])) for b in range(clear))
    res["silent while its lines clear"] = {"ok": quiet}
    lb_neg = fsc_vs_live(rr, T, plt_live(rr, T, lambda b: pk_, {1: 60.0}, mask, skew=1))[0]
    res["negative control: LEV + 1 in live only"] = {"ok": lb_neg > 0, "live_blocks_differing": lb_neg}
    print(f"    plateau negative control: {'ok' if lb_neg > 0 else 'FAIL'} ({lb_neg} blocks told apart)", flush=True)

    def moving(b):
        return [(pk_[j] + 5 * b * (j + 1)) % 128 for j in range(16)]
    rr = run_blocks(init, lambda b: plt_frame(sound, machines, {T: (moving(b), 55.0, mask)}, srcs, trig=trig_at(b)), n)
    judge("every knob moving", rr, plt_live(rr, T, moving, {1: 55.0}, mask), need_sound=False)
    def held(b):
        return PB.panel_knobs(TUND=1, HOLD=1 if b > clear + 12 else 0, DRV=127, DCAY=127, MDEP=127, MSPD=127)
    rr = run_blocks(init, lambda b: plt_frame(sound, machines, {T: (held(b), 48.0, mask)}, srcs, trig=trig_at(b)), n)
    judge("TUNED, then HOLD, with DRV at its top", rr, plt_live(rr, T, held, {1: 48.0}, mask))
    T2 = 9
    n2 = clear + 16

    def two(b):
        return plt_frame(sound, machines, {T: (pk_, 60.0, mask), T2: (pk_, 60.0, mask)}, srcs,
                         trig=trig_at(b, (T2,) if b == clear + 6 else ()))
    rr = run_blocks(init, two, n2)
    from dnfw.fascia import bench as _FB          # noqa: PLC0415
    # the walk renders the newest slot first (PERC's ORDER): live runs the two in that order on the one
    # instance's lines
    sh = PLV.Shared()
    v1, v2 = PLV.Voice(T, sh), PLV.Voice(T2, sh)
    order_ok = True
    w1, w2 = [], []
    for b, blk in enumerate(rr.get("fsc", [])):
        k = PB.live_knobs(PB.knobs_words(pk_))
        outs = {}
        for t_, v_ in ((T2, v2), (T, v1)) if b >= clear + 6 else ((T, v1), (T2, v2)):
            trk = blk.get(t_, {}).get("trk")
            if trk is None:
                outs[t_] = np.zeros(32, np.float32)
                continue
            ls = [np.array(x[:32], np.uint32).view(np.float32) for x in trk]
            rs = [np.array(x[32:], np.uint32).view(np.float32) for x in trk]
            trig = (t_ == T and b == 1) or (t_ == T2 and b == clear + 6)
            outs[t_] = np.asarray(v_.block(k, trig, _FB.note_seen(60.0), PLV.bus_sum(ls, rs, mask, t_)), np.float32)
        w1.append(outs[T])
        w2.append(outs[T2])
    lb1 = fsc_vs_live(rr, T, w1)[0]
    lb2 = fsc_vs_live(rr, T2, w2)[0]
    got1 = fsc_bits(rr, T)
    after = [got1[b] for b in range(clear + 8, n2) if b < len(got1)]
    silent1 = all(g is not None and not any(g) for g in after)
    ex = fsc_exact(rr)
    ok2 = bool(rr["ok"] and ex[1:] == (0, 0) and silent1 and (lb1 == 0 or lb2 == 0))
    res["a second PLATEAU track takes the one instance"] = {"ok": ok2, "model_mismatch": ex[1:], "first_silent": silent1,
                                                           "live_blocks_differing": (lb1, lb2)}
    if not ok2:
        bad.append("second")
    print(f"    plateau second track takes it: {'ok' if ok2 else 'FAIL'} (first silent {silent1}, live {lb1}, {lb2})", flush=True)
    checks = {
        "its lines clear first: silent while they do": res["silent while its lines clear"]["ok"],
        "two FASCIA tracks into it (its own track never summed): bit-exact to the model and live":
            res["two FASCIA tracks into it, its own track never summed"]["ok"],
        "the comparison tells live with LEV one step off apart (negative control)":
            res["negative control: LEV + 1 in live only"]["ok"],
        "every knob moving: bit-exact": res["every knob moving"]["ok"],
        "TUNED, then HOLD, with DRV at its top: bit-exact": res["TUNED, then HOLD, with DRV at its top"]["ok"],
        "a second PLATEAU track takes the one instance; the first goes silent; the walk exact to its model":
            res["a second PLATEAU track takes the one instance"]["ok"],
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"cases": res, "failing": bad}}


def step_pstress(init, sound, machines) -> dict:
    """RIFT v0.17: a PLATEAU track beside fifteen FASCIA voices under the guard (the clock made to move,
    K = 2): a new FASCIA note every block, PLATEAU summing all fifteen at its densest. Every block returns,
    our voices done by 0.8 of the frame, voices left out (and counted) when time is short, every buffer
    finite."""
    from dnfw.perc import guard as G
    from dnfw.plateau import bench as PB, live as PLV   # noqa: PLC0415
    K, P = 2, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    b_now = {"b": 0}

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        base = (b_now["b"] + 1) * P
        m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})
    fp = fsc_audition()["01_tubular_bell"][0]
    fasc = {t: (fp, 36 + (t * 5) % 24, 1.0) for t in range(15)}
    kn = PB.panel_knobs(DCAY=127, MDEP=127, DRV=60, ERLY=80, SIZE=127)
    clear = -(-PLV.TOTAL // PLV.CHUNK)
    nb = clear + 20

    def fb(b):
        b_now["b"] = b
        return plt_frame(sound, machines, {15: (kn, 60.0, 0x7FFF)}, fasc,
                         trig=((15,) if b == 1 else ()) + ((b % 15,) if b >= 2 else ()))
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    st = rr.get("state")
    skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
    end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
    mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
    rr.pop("state", None)
    fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
    heard = rr["ok"] and any(15 in blk and V.peak(blk[15]["out"]) > 1e-5 for blk in rr["fsc"][clear + 2:])
    out = {"ok": rr["ok"], "skips": skips, "our_end_over_P": round(((end - mark0) & 0xFFFFFFFF) / P, 3)
           if end is not None else None, "finite": fin, "plateau_heard": heard,
           "instructions_per_block": rr.get("instructions", 0) // nb}
    print(f"    pstress: {out}", flush=True)
    checks = {
        "every block returns": out["ok"],
        "our voices done by 0.8 of the frame (the guard's limit holds)":
            out["our_end_over_P"] is not None and out["our_end_over_P"] <= 0.8,
        "with time short, voices are left out and counted": bool(out["skips"]),
        "every buffer finite": out["finite"],
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


# -- RIFT v0.18: GLASS, the FLTR type 6 -----------------------------------------------------------
def glass_frame(sound, machines, fm: dict, fascias: dict, trig=(), filt=6) -> bytes:
    """a frame: FM = {t: settings} WaveTone tracks (stock voices), FASCIAS = {t: (panel, note, vel, settings)}; every one on
    filter FILT with SETTINGS = {slot: word} on its filter records (frame.RECORD_FIELDS' slots)"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    f = base_frame(sound, machines, t0=FSM.TYPE, others={t: 1 for t in fm}, trigger=False)   # (WaveTone, its own sound)
    for t, sets in fm.items():
        f.header(FR.FILTER, t, filt)
        f.header(FR.NOTE, t, 0x3C00)
        for slot, w_ in sets.items():
            f.param(t, slot, w_)
    for t, (panel, note, vel, sets) in fascias.items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
        f.header(FR.FILTER, t, filt)
        for slot, w_ in sets.items():
            f.param(t, slot, w_)
    for t in trig:
        f.trigger(t)
    for t in range(16):
        f.put(0xA5A + 2 * t, t)
    return f.to_bytes()


def glass_vs_live(rr, t, freq_skew=0.0):
    """(blocks where GLASS's DSP output differs from live.Voice run on what it read, blocks where the model
    differs from the DSP, the peak, blocks seen)"""
    import numpy as np                           # noqa: PLC0415
    from dnfw.glass import live as GLV           # noqa: PLC0415
    v = GLV.Voice()
    bad = mbad = seen = 0
    pk = ipk = 0.0
    for blk in rr.get("glass", []):
        g = blk.get(t)
        if not g:
            continue
        seen += 1
        rec = {o: np.array([x or 0], np.uint32).view(np.float32)[0] for o, x in g["rec"].items()}
        if freq_skew:
            rec[GLV.R_FREQ] = np.float32(rec[GLV.R_FREQ] + np.float32(freq_skew))
        x = np.array([w_ or 0 for w_ in g["x"]], np.uint32).view(np.float32)
        nn = np.float32(np.float32(g["note"] or 0) * np.float32(1.0 / 256.0))
        want = v.block(rec, g["trig"], nn, x)
        got = np.array([w_ or 0 for w_ in (g["dsp"] or [0] * 32)], np.uint32)
        if not np.array_equal(got, want.view(np.uint32)):
            bad += 1
        if g["model"] is None or [m_ or 0 for m_ in g["model"]] != list(got):
            mbad += 1
        gf = got.view(np.float32)
        pk = max(pk, float(np.max(np.abs(np.nan_to_num(gf)))))
        ipk = max(ipk, float(np.max(np.abs(np.nan_to_num(x)))))
    return bad, mbad, pk, seen, ipk


A2_I = dict(MODE=66, FREQ=67, RES=68, DEPTH=69, MOD2=70, ATK=71, DEC=72, FRQ2=73, RES2=74, KEYT=79)   # frame.RECORD_FIELDS' slots


def a2_sound(cut, res, mode, frq2, res2, mod2, atk=10, dec=60, depth=96, keyt=0) -> dict:
    """(w0ts's dn2-wishes, scripts/sharc_a2f_step.py) 0..127 knobs -> the frame's 16-bit words"""
    t_ = lambda k: (k * 0x7F00) // 127
    u_ = lambda k: (k * 0x8000) // 128
    return {A2_I["MODE"]: t_(mode * 25 + 12), A2_I["FREQ"]: u_(cut), A2_I["RES"]: u_(res), A2_I["DEPTH"]: u_(depth),
            A2_I["MOD2"]: t_(mod2 * 25 + 12), A2_I["ATK"]: t_(atk), A2_I["DEC"]: t_(dec), A2_I["FRQ2"]: t_(frq2),
            A2_I["RES2"]: t_(res2), A2_I["KEYT"]: keyt * 200}


def a2_frame(sound, machines, wt: dict, fascias: dict, trig=()) -> bytes:
    """a frame: WT = {t: (filter type, sound)} WaveTone tracks (stock voices), FASCIAS = {t: (panel, note, vel, filter
    type, sound)} FASCIA tracks"""
    from dnfw.fascia import bench as FB          # noqa: PLC0415
    f = base_frame(sound, machines, t0=FSM.TYPE, others={t: 1 for t in wt}, trigger=False)
    for t, (ft, sets) in wt.items():
        f.header(FR.FILTER, t, ft)
        f.header(FR.NOTE, t, 0x3C00)
        for slot, w_ in sets.items():
            f.param(t, slot, w_)
    for t, (panel, note, vel, ft, sets) in fascias.items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        fsc_params(f, t, panel)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
        f.header(FR.FILTER, t, ft)
        for slot, w_ in sets.items():
            f.param(t, slot, w_)
    for t in trig:
        f.trigger(t)
    for t in range(16):
        f.put(0xA5A + 2 * t, t)
    return f.to_bytes()


def step_a2f(init, sound, machines) -> dict:
    """RIFT v0.45: ANALOG 2's filters (filter types 6..10, dnfw.a2filters; w0ts's dn2-wishes, from Optimist) at FASCIA's
    walk's end. At a2f.asm's entry (dsp.A2F_SW) the pass's run-mode model (dnfw.a2filters.live.run) runs on the DSP's own
    memory; at the shared tail's entry (after the RTS and the sanitizer) every word the model wrote must be the DSP's,
    bit for bit (the slot buffers and the pass's state; its scratch words may differ). (After the fork's own step.)

    1. Three WaveTone tracks on SVF2, DIOD and MS20 (track 2 to OTA at block 12, track 3 to LADR at 8), cutoffs and
       modes moved, and a FASCIA track on LADR: bit for bit every block; the filters change the sound; only those
       slots; every buffer finite; FASCIA's walk model (with the pass after it) still exact.
    2. Every track on a stock filter (Multi-Mode): the buffers after the pass are the buffers before it.
    3. A negative control: the model with FREQ one step off differs.
    4. RIFT v0.45 (the release review's F-B2, F-C2): the refusal. The runner's EMUCLK does not move, so the clock is fed
       at the pass's one read as if the frame were spent (and a frame's PERIOD and LIMIT given), on blocks 9 and 10 (block 9 a trig): every slot on a filter
       is zeroed and marked in the guard's SKIPMASK, its trig kept (its STG word 1); before and after, bit for bit to
       the model; the control is part 1 (the same frames with the clock still: filtered, nothing marked)."""
    from dnfw.glass import coldfire as _GLCF      # noqa: PLC0415
    if not _GLCF.ON:                              # RIFT v0.46: the filters out of the build (FASCIA's walk has no CALL)
        fa = (ROOT / "csrc/waverider/sharc/fascia.asm").read_text()
        none = f"CALL {dsp.A2F_SW:#x};" not in fa
        return {"ok": none, "checks": {"RIFT v0.46: ANALOG 2's filters out of the build: fascia.asm CALLs no a2f": none},
                "numbers": {}}

    from dnfw.a2filters import live as AL         # noqa: PLC0415
    from dnfw.a2filters import program as AP      # noqa: PLC0415
    from dnfw.perc.dsl import Mem as _Mem         # noqa: PLC0415
    import numpy as np                           # noqa: PLC0415
    fp = fsc_audition()["01_tubular_bell"][0]

    def setup(b):
        wt = {1: (6, a2_sound(70 if b < 16 else 40, 100, 1, 90, 30, 3)),
              2: (9 if b < 12 else 8, a2_sound(55, 120, 0, 100, 60, 2, depth=110)),
              3: (10 if b < 8 else 7, a2_sound(80, 127, 4, 50, 110, 0, keyt=64))}
        fs = {4: (fp, 55, 1.0, 7, a2_sound(60, 90, 1, 80, 40, 0))}
        return wt, fs

    from dnfw.perc import guard as G               # noqa: PLC0415
    feed_at = _after_emuclk("a2f")

    def run(n, on=True, skew=False, force=()):
        caps, cur = [], {}
        blk = {"b": -1}

        def at_a2f(r):
            cur.clear()
            blk["b"] += 1
            cur["b"] = blk["b"]
            if blk["b"] in force:                    # the runner measures no frame (PERIOD 0: admit all); give it one
                m2.poke(r.state, G.PERIOD, 666_667)
                m2.poke(r.state, G.LIMIT, G.LIMIT_DEFAULT)
            mem = _Mem(lambda a, r=r: m2.word(r.state, a) or 0)
            if skew:                                 # the negative control: slot 1's FREQ a step up
                rec = V.track_record(1) + AP.R_FREQ
                mem.put(rec, np.float32(np.uint32(m2.word(r.state, rec) or 0).view(np.float32) + np.float32(1 / 128)).view(np.uint32).item())
            p_ = AL.run(mem)
            cur["want"] = dict(mem.w)
            cur["steps"] = p_.steps
            cur["ptr"] = [m2.word(r.state, AP.BUFFERS + 4 * s) or 0 for s in range(16)]
            cur["in"] = [[m2.word(r.state, cur["ptr"][s] + 4 * j) or 0 for j in range(32)] for s in range(16)]

        def at_tail(r):
            if "want" not in cur or "out" in cur:
                return
            scratch = range(AP.SCRATCH, AP.TABLES)
            recs = range(V.track_record(0), V.track_record(15) + 0x234)
            cur["bad"] = [a for a, v in cur["want"].items() if a not in scratch and a not in recs and (m2.word(r.state, a) or 0) != v]
            cur["out"] = [[m2.word(r.state, cur["ptr"][s] + 4 * j) or 0 for j in range(32)] for s in range(16)]
            cur["mask"] = m2.word(r.state, G.SKIPMASK) or 0
            cur["stg"] = [m2.word(r.state, AP.STATE + 64 * s + 4 * AP.STG) or 0 for s in range(16)]
            caps.append(dict(cur))

        def feed(r):
            if blk["b"] in force:
                mark0 = m2.word(r.state, G.MARK0) or 0
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((mark0 + 0x10000000) & 0xFFFFFFFF)

        def fb(b):
            wt, fs = setup(b)
            if not on:
                wt = {t: (0, s_) for t, (ft, s_) in wt.items()}
                fs = {t: (a, n_, v_, 0, s_) for t, (a, n_, v_, ft, s_) in fs.items()}
            return a2_frame(sound, machines, wt, fs, trig=(1, 2, 3, 4) if b % 8 == 1 else ())
        hooks = {dsp.A2F_SW: at_a2f, dsp.PING_SW: at_tail}
        if force:
            hooks[feed_at[0]] = feed
        rr = run_blocks(init, fb, n, extra_hooks=hooks)
        return caps, rr

    checks, numbers = {}, {}
    caps, rr = run(24)
    fl = lambda w: float(np.uint32(w).view(np.float32))
    exact = bool(caps) and len(caps) == 24 and all(not c.get("bad") for c in caps)
    checks["filter machines: every word the pass wrote is its model's, bit for bit (24 blocks: SVF2, DIOD -> OTA, "
           "MS20 -> LADR, a FASCIA track on LADR, cutoffs and modes moved, trigs)"] = exact
    changed = sum(1 for c in caps for s in (1, 2, 3, 4) for j in range(32) if c["out"][s][j] != c["in"][s][j])
    checks["filter machines: they change the sound"] = changed > 500
    checks["filter machines: no other slot touched"] = bool(caps) and all(
        c["out"][s] == c["in"][s] for c in caps for s in range(16) if s not in (1, 2, 3, 4))
    checks["every buffer finite, every block returned"] = rr["ok"] and all(
        math.isfinite(fl(w)) for c in caps for s in range(16) for w in c["out"][s])
    ex = fsc_exact(rr)
    checks["FASCIA's walk model, with the pass after it, still exact"] = ex[1:] == (0, 0)
    numbers["first mismatch"] = next(((b, [hex(a) for a in c["bad"][:6]]) for b, c in enumerate(caps) if c.get("bad")), None)
    numbers["the model's steps a block (min, max)"] = (min(c["steps"] for c in caps), max(c["steps"] for c in caps)) if caps else None
    numbers["walk_model"] = ex
    caps2, rr2 = run(8, on=False)
    checks["stock filters: every buffer after the pass is the buffer before it"] = bool(caps2) and all(c["out"] == c["in"] for c in caps2)
    caps3, _ = run(6, skew=True)
    checks["negative control: FREQ a step off in the model is seen"] = any(c.get("bad") for c in caps3)
    FORCED = (9, 10)
    caps4, rr4 = run(14, force=FORCED)
    on4 = (1, 2, 3, 4)
    got = {c["b"]: c for c in caps4}
    checks["refusal: the pass reads the clock once (its _admit)"] = len(feed_at) == 1
    checks["refusal: control (part 1, clock still): nothing marked, the slots filtered"] = bool(caps) and all(
        c["mask"] & 0x1E == 0 for c in caps) and changed > 500
    checks["refusal: on a spent frame every slot on a filter is zeroed and marked in SKIPMASK"] = rr4["ok"] and all(
        b in got and all(w == 0 for s in on4 for w in got[b]["out"][s]) and got[b]["mask"] & 0x1E == 0x1E for b in FORCED)
    checks["refusal: the other slots untouched on those blocks"] = all(
        b in got and all(got[b]["out"][s] == got[b]["in"][s] for s in range(16) if s not in on4) for b in FORCED)
    checks["refusal: the trig on a refused block is kept (STG 1)"] = 9 in got and all(got[9]["stg"][s] == 1 for s in on4)
    checks["refusal: before and after, bit for bit to the model"] = len(caps4) == 14 and all(
        not c.get("bad") for c in caps4 if c["b"] not in FORCED) and all(
        any(c["out"][s] != c["in"][s] for s in on4) for c in caps4 if c["b"] in (11, 12))
    numbers["refusal masks (blocks 8..12)"] = [hex(got[b]["mask"]) for b in range(8, 13) if b in got]
    print(f"    a2f: {checks} {numbers}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}


def step_glass(init, sound, machines) -> dict:
    """RIFT v0.18: GLASS's assembled code against live.Voice, bit for bit, on what it read: two WaveTone
    tracks (stock voices) and a FASCIA track on filter 6, each its own settings (RES high, the morph, ENV
    with bends, LPG); the walk's model of every FASCIA slot still exact; a track on Multi-Mode beside them
    untouched by GLASS; a negative control (FREQ + 1/128 in live).
    RIFT v0.28 (RUBBER pulled, glass.coldfire.ON False): filter 6 is the stock's (its unpack: no filter): no
    GLASS code in fascia.asm, and the same frames (WaveTone and FASCIA on filter 6) play: every block returns,
    every buffer finite, the FASCIA slot bit-exact to its model."""
    from dnfw.glass import program as _GLPR      # noqa: PLC0415
    if not _GLPR.RUBBER:                          # RIFT v0.45: (was glass.coldfire.ON, which now offers ANALOG 2's filters)
        fp = fsc_audition()["01_tubular_bell"][0]
        s0 = {67: 0x5800, 68: 0x7400, 66: 0x0000}
        s3 = {67: 0x6000, 68: 0x5000, 66: 0x3F80, 70: 0x7F00, 72: 0x4000}
        rr = run_blocks(init, lambda b: glass_frame(sound, machines, {1: s0, 2: s0}, {3: (fp, 60, 1.0, s3)},
                                                    trig=(1, 2, 3) if b in (1, 12) else ()), 16)
        ex = fsc_exact(rr)
        asm = (ROOT / "csrc/waverider/sharc/fascia.asm").read_text()
        fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        heard = rr["ok"] and any(3 in b_ and V.peak(b_[3]["out"]) > 1e-4 for b_ in rr["fsc"])   # (FASCIA's output, at its walk's end)
        checks = {"v0.28: RUBBER pulled: no GLASS routine in fascia.asm": "wr_fs_rt_g_slot" not in asm,
                  "v0.28: tracks with filter 6 in the frame: every block returns, every buffer finite": fin,
                  "v0.28: a FASCIA track on filter 6 sounds, bit-exact to its model": heard and ex[1:] == (0, 0)}
        print(f"    glass (pulled): {checks} walk_model={ex}", flush=True)
        return {"ok": all(checks.values()), "checks": checks, "numbers": {"walk_model": ex}}
    res = {}
    fp = fsc_audition()["01_tubular_bell"][0]
    s0 = {67: 0x5800, 68: 0x7400, 66: 0x0000}                          # LP, RES high
    s1 = {67: 0x4000, 68: 0x6000, 66: 0x7F00, 69: 0x6400, 71: 0x1800, 72: 0x3000, 73: 0x1000, 74: 0x7000}   # HP, ENV, bends
    s3 = {67: 0x6000, 68: 0x5000, 66: 0x3F80, 70: 0x7F00, 72: 0x4000}   # BP, LPG
    n = 24
    rr = run_blocks(init, lambda b: glass_frame(sound, machines, {1: s0, 2: s1}, {3: (fp, 60, 1.0, s3)},
                                                trig=(1, 2, 3) if b in (1, 12) else ()), n)
    ex = fsc_exact(rr)
    for t, name in ((1, "WaveTone, LP, RES high"), (2, "WaveTone, HP, ENV with bends"), (3, "FASCIA, BP, LPG")):
        bad, mbad, pk, seen, ipk = glass_vs_live(rr, t)
        ok = bool(rr["ok"] and bad == 0 and mbad == 0 and seen >= n - 2 and ipk > 1e-3 and pk > 1e-4)
        res[name] = {"ok": ok, "live_blocks_differing": bad, "model_blocks_differing": mbad, "peak": pk,
                     "input_peak": ipk, "blocks": seen}
        print(f"    glass {name}: {'ok' if ok else 'FAIL'} (live {bad}, model {mbad}, peak {pk:.3g}, its input {ipk:.3g}, "
              f"{seen} blocks)", flush=True)
    neg = glass_vs_live(rr, 3, freq_skew=1.0 / 128)[0]
    print(f"    glass negative control: {'ok' if neg > 0 else 'FAIL'} ({neg} blocks told apart)", flush=True)
    rr2 = run_blocks(init, lambda b: glass_frame(sound, machines, {1: s0, 2: s1}, {3: (fp, 60, 1.0, s3)},
                                                 trig=(1, 2, 3) if b in (1, 12) else (), filt=0), 8)
    untouched = rr2["ok"] and not any(blk for blk in rr2.get("glass", []))
    print(f"    glass Multi-Mode tracks: {'not ours' if untouched else 'FAIL'}", flush=True)
    checks = {
        "two WaveTone tracks (stock voices) on GLASS (LP with RES high; HP with ENV and bends): bit-exact to the model and live":
            res["WaveTone, LP, RES high"]["ok"] and res["WaveTone, HP, ENV with bends"]["ok"],
        "a FASCIA track on GLASS (BP, LPG): bit-exact; the walk's own models exact": res["FASCIA, BP, LPG"]["ok"] and ex[1:] == (0, 0),
        "the comparison tells live with FREQ 1/128 off apart (negative control)": neg > 0,
        "tracks on Multi-Mode: GLASS leaves them alone": untouched,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"cases": res, "walk_model": ex}}


# -- RIFT v0.16: SMEAR ---------------------------------------------------------------------------
SMR = SM.TYPE_OF["WERP"]


def smr_words(kn: dict) -> dict:
    """frame slot -> word for SMEAR: smp_words plus the knobs KN {name: 0..127} on their records"""
    from dnfw.smear import live as SLV
    vals = {SM.SMEAR_RECORDS[c]: (round(v * SM.RECORDS[SM.SMEAR_RECORDS[c]][2] / 127) if c != "SAMP" else v)
            for c, v in {**SLV.DEFAULTS, "SAMP": 4, **kn}.items() if c != "TUNE"}
    return smp_words(vals)


def smr_frame(sound, machines, tracks: dict, trig=(), words: dict | None = None) -> bytes:
    """TRACKS = {t: knobs}: SMEAR on each; TRIG the tracks triggered; WORDS {frame slot: word} over every track's"""
    t0 = 0 if 0 in tracks else None
    f = base_frame(sound, machines, t0=SMR if t0 == 0 else 0, overrides={**smr_words(tracks[0]), **(words or {})} if t0 == 0 else None,
                   trigger=False)
    for t, kn in tracks.items():
        if t:
            f.header(FR.MACHINE, t, SMR)
        f.header(FR.NOTE, t, 0x3C00)
        for slot, w in {**smr_words(kn), **(words or {})}.items():
            f.param(t, slot, w)
    for t in trig:
        f.trigger(t, masks=(34,))
    return f.to_bytes()


def smr_check(rr) -> dict:
    blocks = [b for b in rr["smr"] if b is not None]
    mism = sum(v["mismatches"] for b in blocks for v in b["tracks"].values())
    words = all(b["words_ok"] for b in blocks)
    st = sum(b["state_mismatches"] for b in blocks)
    peak = 0.0
    for b in blocks:
        for v in b["tracks"].values():
            for x in v["bits"]:
                f_ = V.bits_f32(x)
                if math.isfinite(f_):
                    peak = max(peak, abs(f_))
    fin = all(math.isfinite(V.bits_f32(x)) for b in blocks for v in b["tracks"].values() for x in v["bits"])
    return {"blocks": len(blocks), "out_mismatches": mism, "words_ok": words, "state_mismatches": st,
            "peak": peak, "finite": fin, "ok": rr["ok"]}


def _spl_heavy():
    from dnfw.spall import bench as SB           # noqa: PLC0415
    return SB.panel_knobs(TYPE=70, ALG=5, DENS=127, CLMP=127, GAP=0, SIZE=100)


def _ctr_heavy(**over):
    """rprof's heavy CONTOUR panel (OVER: a control changed, e.g. FDBK=0; panel_knobs gives a list, not a mapping)"""
    from dnfw.contour import bench as CB         # noqa: PLC0415
    kn = dict(SURF=4 * 16 + 3, MORPH=90, FOLD=60, GRIT=0, FM=80, FDBK=50, WARP=70, DRFT=100, ROT=40)
    kn.update(over)
    return CB.panel_knobs(**kn)


GLASS_SLOT = 5_000                     # RIFT v0.22: GLASS's worst cost a slot a block (rcost)
_GL_HEAVY = {67: 0x4000, 68: 0x7400, 66: 0x3F80, 69: 0x6400, 70: 0x7F00, 71: 0x1800, 72: 0x3000, 73: 0x1000, 74: 0x7000}


def _chr_heavy():
    from dnfw.chorus import bench as HB          # noqa: PLC0415
    return HB.panel_knobs(SRC=HB.src_knob(0), DEL=127, DEP=127, FB=100, SPD=127)


def step_rcost(init, sound, machines) -> dict:
    """RIFT v0.18 (the owner's unit went silent after a SMEAR note: the emulator counts instructions,
    the unit also waits on memory): each machine's worst block on the unit's cost model --
    instructions + 0.95 x (4 x L2 + 10 x DDR accesses), 0.95 fitted so an idle frame is the 416,000
    cycles the unit measures (docs/dsp-cost.md) -- less an idle frame's, over a hop and more after its
    note. Checks: SMEAR's VOC never costs more than VOC_PEAK, the guard's expectation for it; every
    machine's worst block, beside an idle frame, inside 0.92 of the 666,667-cycle frame."""
    from dnfw.smear import stage as SMS, fft as SMF   # noqa: PLC0415
    from dnfw.plateau import bench as PB          # noqa: PLC0415
    from dnfw.a2filters import design as _A2D_, program as _A2P_   # noqa: PLC0415  (RIFT v0.45)
    counts, undo = _count_memory()
    FRAME = 666_667

    def worst(fb, n):
        st, rows = init, []
        for b in range(n):
            for k in ("L1", "L2", "DDR"):
                counts[k] = 0
            counts["on"] = True
            rr = run_blocks(st, lambda _b, b=b: fb(b), 1)
            counts["on"] = False
            if not rr["ok"]:
                return None
            st = rr["state"]
            rows.append(rr.get("instructions", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"]))
        return rows
    out = {}
    try:
        idle = worst(lambda b: fsc_frame(sound, machines, {}, trig=()), 3)
        base = max(idle) if idle else 0.0
        fp = fsc_audition()["01_tubular_bell"][0]
        cases = {
            "SMEAR VOC (BLND 0)": (lambda b: smr_frame(sound, machines, {0: dict(BLND=0)}, trig=(0,) if b == 1 else ()), 50),
            "SMEAR PLAY (BLND 64)": (lambda b: smr_frame(sound, machines, {0: dict(BLND=64)}, trig=(0,) if b == 1 else ()), 24),
            "SMEAR GRN (BLND 127)": (lambda b: smr_frame(sound, machines, {0: dict(BLND=127, DENS=127, OVLP=127)}, trig=(0,) if b == 1 else ()), 24),
            "the master reverb (RIFT v0.21: the stock core's place, noise in)": (lambda b: mv_frame(sound, machines, (0, 0x6000, 0x4000, 0x4000)), 24),
            "FASCIA (a bell)": (lambda b: plt_frame(sound, machines, {}, {0: (fp, 60, 1.0)}, trig=(0,) if b == 1 else ()), 12),
            "SPALL (TONE, SUM: six oscillators, dense clumps)": (lambda b: sp_frame(sound, machines, {0: (_spl_heavy(), 48.0)}, trig=(0,) if b == 1 else ()), 8),
            "CONTOUR (every land control on, MORPH into EDGE)": (lambda b: ct_frame(sound, machines, {0: (_ctr_heavy(), 48.0)}, trig=(0,) if b == 1 else ()), 8),
            "CONTOUR 4 steps (the same, FDBK on, note 84)": (lambda b: ct_frame(sound, machines, {0: (_ctr_heavy(), 84.0)}, trig=(0,) if b == 1 else ()), 8),
            "CHORUS (DEL 127, DEP 127, FB 100, the input; RIFT v0.35)": (lambda b: ch_frame(sound, machines, {0: _chr_heavy()}, trig=(0,) if b == 1 else ()), 8),
            "15 WaveTone tracks, Multi-Mode": (lambda b: glass_frame(sound, machines, {t: _GL_HEAVY for t in range(1, 16)}, {}, trig=tuple(range(1, 16)) if b == 1 else (), filt=0), 8),
            "15 WaveTone tracks on GLASS (RES high, ENV, LPG)": (lambda b: glass_frame(sound, machines, {t: _GL_HEAVY for t in range(1, 16)}, {}, trig=tuple(range(1, 16)) if b == 1 else ()), 8),
            # RIFT v0.45: ANALOG 2's filters, each model on fifteen tracks (its cost a slot against COST_BY_MODEL, _admit's bound)
            **{f"15 WaveTone tracks on A2 {m_}": ((lambda ft: lambda b: a2_frame(sound, machines, {t: (ft, a2_sound(70, 120, 1, 90, 100, 3, depth=110)) for t in range(1, 16)}, {}, trig=tuple(range(1, 16)) if b == 1 else ()))(ft_), 8)
               for ft_, m_ in _A2D_.TYPES.items()},
        }
        for name, (fb, n) in cases.items():
            r = worst(fb, n)
            out[name] = {"worst_delta": (max(r) - base) if r else None, "ok_run": r is not None}
            print(f"    rcost {name}: {out[name]}", flush=True)
    finally:
        undo()
    voc = out["SMEAR VOC (BLND 0)"]["worst_delta"] or 1e12
    from dnfw.glass import coldfire as _GLC      # noqa: PLC0415  (RIFT v0.28: RUBBER pulled: filter 6 is the stock's)
    g15, m15 = out["15 WaveTone tracks on GLASS (RES high, ENV, LPG)"]["worst_delta"], out["15 WaveTone tracks, Multi-Mode"]["worst_delta"]
    from dnfw.glass import program as _GLPR      # noqa: PLC0415
    glass_slot = ((g15 - m15) / 15 if g15 is not None and m15 is not None else 1e12) if _GLPR.RUBBER else 0.0
    print(f"    rcost GLASS a slot: {glass_slot:,.0f}", flush=True)
    a2_slot = {m_: ((out[f"15 WaveTone tracks on A2 {m_}"]["worst_delta"] - m15) / 15
                    if out[f"15 WaveTone tracks on A2 {m_}"]["worst_delta"] is not None and m15 is not None else 1e12)
               for m_ in _A2D_.TYPES.values()}
    print(f"    rcost A2 a slot: {a2_slot}", flush=True)
    checks = {"an idle frame measured": base > 0,
              f"SMEAR's VOC worst block within the guard's VOC_PEAK ({SMS.VOC_PEAK:,})": voc <= SMS.VOC_PEAK,
              f"v0.20: CONTOUR's 4-step worst block within the guard's CTR_PEAK ({CTP.CTR_PEAK:,})":
              (out["CONTOUR 4 steps (the same, FDBK on, note 84)"]["worst_delta"] or 1e12) <= CTP.CTR_PEAK,
              "every other machine's worst block, beside an idle frame, inside 0.92 of the frame":
              all(v["worst_delta"] is not None and base + v["worst_delta"] <= 0.92 * FRAME
                  for k, v in out.items() if not k.startswith("SMEAR VOC") and not k.startswith("15 WaveTone")),
              # RIFT v0.22 (the owner's GLASS overload): GLASS a slot, fifteen tracks on it less the same on
              # Multi-Mode, within GLASS_SLOT (v0.18..v0.21's register-less loop: about 7,200; v0.22 about 4,200).
              # Fifteen busy tracks on GLASS are past the frame by design: the guard's limit leaves them room
              f"v0.22: GLASS's cost a slot within {GLASS_SLOT:,}": glass_slot <= GLASS_SLOT,
              # RIFT v0.45: each ANALOG 2 model's cost a slot within its admission bound (a2filters.program.COST_BY_MODEL)
              "v0.45: every ANALOG 2 model's cost a slot within COST_BY_MODEL": all(a2_slot[m_] <= _A2P_.COST_BY_MODEL[m_] for m_ in a2_slot)}
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"idle": base, "glass_slot": glass_slot, "a2_slot": a2_slot, **out}}


def _print_hist(hist_pc: dict, name: str) -> None:
    """RIFT v0.30: a PC histogram by fascia.asm's labels (the nearest label before each instruction)"""
    src = (ROOT / "csrc/waverider/sharc/fascia.asm").read_text().splitlines()
    meta = json.loads((ROOT / "csrc/waverider/sharc/fascia.json").read_text())
    offs, base = meta["instruction_offsets"], int(str(meta["load_sw"]), 0)
    lab, k, at = "?", 0, {}
    for ln in src:
        t = ln.strip()
        if not t or t.startswith("//") or t.startswith("."):
            continue
        if t.endswith(":") and " " not in t:
            if t.startswith(("wr_fs_rt_", "wr_fs_sub_")) or not t.startswith("wr_fs_"):
                lab = t[:-1]                    # routines, leaves, entries: not the branches' labels
            continue
        if k < len(offs):
            at[base + offs[k] // 2] = lab
        k += 1
    by = {}
    for pc, n in hist_pc.items():
        by[at.get(pc, "(not fascia.asm)")] = by.get(at.get(pc, "(not fascia.asm)"), 0) + n
    tot = sum(by.values())
    print(f"    rprof {name} PC histogram ({tot} steps): " +
          ", ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda kv: -kv[1])[:40]), flush=True)


IDLE_MH: dict = {}


def _str_heavy() -> list:
    """RIFT v0.41: STRATA's heaviest panel (every per-sample branch taken)"""
    from dnfw.strata import bench as STB         # noqa: PLC0415
    return STB.panel_knobs(DENS=127, COHE=127, RING=127, BED=127, BLUR=127, DRV=127, EROD=60, FLOW=90, MRPH=40,
                           FORM=100, SETL=20, TURB=90, DETH=127)


def _asm_regions(name: str):
    """NAME.asm's instructions by sw address -> the region each sits in: the nearest label before it that names a
    routine or leaf (wr_*_rt_X, wr_*_sub_X, or the walk's machine labels), else the last label"""
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    base = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
    offs = spec["instruction_offsets"]
    region, k, out = "(top)", 0, {}
    for ln in (SHARC / f"{name}.asm").read_text().splitlines():
        c = ln.split("//", 1)[0].strip()
        if not c or c.startswith("."):
            continue
        if c.endswith(":"):
            lab = c[:-1].rstrip(".")
            import re as _re
            m = _re.search(r"_(rt|sub)_(\w+)$", lab)
            if m:
                region = f"{m.group(1)}:{m.group(2)}"
            elif not _re.search(r"_(loop|else|fi|ret|rret|vloop|skip|then|end|top|go|next|nx|l|lbl)\w*_?\d+$", lab) and not _re.search(r"\d+$", lab):
                region = lab                     # (a named label, not a generated one)
            continue
        out[base + offs[k] // 2] = region
        k += 1
    return out


def _asm_lines(name: str) -> dict:
    """NAME.asm's instructions by sw address -> the line's text (for FPROF_LINES)"""
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    base = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
    offs = spec["instruction_offsets"]
    k, out, last = 0, {}, ""
    for ln in (SHARC / f"{name}.asm").read_text().splitlines():
        c = ln.split("//", 1)[0].strip()
        if not c or c.startswith("."):
            continue
        if c.endswith(":"):
            last = c
            continue
        out[base + offs[k] // 2] = f"{last:28.28s} {ln.strip()[:110]}"
        k += 1
    return out


def _prof_frames(sound, machines) -> dict:
    """2026-12-18 (the engine work): one slot of each of the walk's machines at its bench panel, a frame builder
    taking the trig tuple (fprof's FPROF_MACH; rprof's own cases are the same notes)"""
    from dnfw.silt import bench as SB            # noqa: PLC0415
    from dnfw.ligature import bench as LB        # noqa: PLC0415
    from dnfw.junction import bench as DB        # noqa: PLC0415
    organ_full = {"STOP": 4, "R16": 127, "R8": 127, "R4": 127, "CELESTE": 80, "TREM": 60}
    return {
        "ORGAN": lambda tr: og_frame(sound, machines, {0: (organ_full, 60.0)}, trig=tr),
        "SILT": lambda tr: sl_frame(sound, machines, {0: (SB.panel_knobs(**json.loads(os.environ.get("FPROF_SILT", "{}"))), 55.0, 110)}, trig=tr),
        "LIGATURE": lambda tr: lg_frame(sound, machines, {0: (LB.panel_knobs(PATCH="INIT"), 55.0, 110)}, trig=tr),
        # (fresh-eyes: FPROF_JHEAVY=1 takes rprof's heavy panel, JN_PANEL)
        "JUNCTION": lambda tr: dd_frame(sound, machines, {0: (DB.panel_knobs(os.environ.get("FPROF_JTYPE", "SNARE"),
                                                                             **(JN_PANEL if os.environ.get("FPROF_JHEAVY") else {})), 55.0)}, trig=tr),
        "CONTOUR": lambda tr: ct_frame(sound, machines, {0: (_ctr_heavy(), 48.0)}, trig=tr),
        "SPALL": lambda tr: sp_frame(sound, machines, {0: (_spl_heavy(), 48.0)}, trig=tr),
        "STRATA": lambda tr: st_frame(sound, machines, {0: (_str_heavy(), 48.0)}, trig=tr),
        # fresh-eyes: the FX machines and the lighter panels
        "CHORUS": lambda tr: ch_frame(sound, machines, {0: _chr_heavy()}, trig=tr),
        "STRATA_DEF": lambda tr: st_frame(sound, machines, {0: (__import__("dnfw.strata.bench", fromlist=["x"]).panel_knobs(), 48.0)}, trig=tr),
    }


def step_fprof(init, sound, machines) -> dict:
    """2026-12-15 (the owner: "really optimize the way this code works"; a probe, not a gate step): one FASCIA voice
    (FPROF_PATCH, default the tubular bell), struck on block 2 and left ringing, FPROF_N blocks. Per block and per
    routine of fascia.asm: instructions, L2 and DDR accesses and the unit's cost (instructions + 0.95 (4 L2 + 10 DDR)),
    less an idle FASCIA slot's. Prints the routines by cost: where the cycles go, the first input to any rewrite."""
    counts, undo = _count_memory()
    fpn = os.environ.get("FPROF_PATCH", "01_tubular_bell")
    mach = os.environ.get("FPROF_MACH", "FASCIA")   # 2026-12-18 (the engine work): any of the walk's machines, at its panel
    if mach == "FASCIA":
        if os.environ.get("FPROF_PANEL"):         # 2026-12-20: a panel of its own (JSON over FFORM_PANEL, the owner's t4 patch)
            fp, fpn = {**FFORM_PANEL, **json.loads(os.environ["FPROF_PANEL"])}, "panel"   # (FFORM_HEAVY: pass it in the JSON)
        else:
            fp = fsc_audition()[fpn][0]

        def mk(tr):
            return fsc_frame(sound, machines, {0: (fp, 60, 1.0)}, trig=tr)
    else:
        # 2026-12-29: lsoak's kinds too (FPROF_MACH=oneshot with FPROF_ASM=smp: the sample machines' own code)
        mk = _prof_frames(sound, machines).get(mach) or (lambda tr: lsoak_frame(sound, machines, {0: (mach, None, 60.0)}, trig=tr))
        fpn = mach
    n = int(os.environ.get("FPROF_N", 10))
    reg = _asm_regions(os.environ.get("FPROF_ASM", "fascia"))
    res = {}
    # F160: 128 sets of 2 ways of 64 bytes, the oldest out, cold at each block: fills and distinct lines of DDR, a block
    cs = {"sets": {}, "fills": 0, "lines": set()}

    lo_, hi_ = (int(x, 0) for x in os.environ.get("FPROF_CSIM_AT", "0x82400000-0x824C0800").split("-"))      # (SILT's lines)

    def csim(a):
        if not lo_ <= a < hi_:
            return
        ln = a >> 6
        cs["lines"].add(ln)
        ws = cs["sets"].setdefault(ln % 128, [])
        if ln in ws:
            ws.remove(ln)
        else:
            cs["fills"] += 1
        ws.append(ln)
        if len(ws) > 2:
            ws.pop(0)
    counts["csim"] = csim if os.environ.get("FPROF_CSIM") else None
    try:
        def run(with_note):
            st, per = init, []
            for b in range(n):
                hist, mh = {}, {}
                fx.PCHIST, counts["mhist"] = hist, mh
                counts["on"] = True
                cs.update(sets={}, fills=0, lines=set())
                fb = (lambda _b, b=b: mk((0,) if b == 2 else ())) if with_note else (lambda _b: mk(()))
                rr = run_blocks(st, fb, 1)
                counts["on"] = False
                fx.PCHIST, counts["mhist"] = None, None
                st = rr["state"]
                if with_note and counts["csim"] is not None:
                    print(f"    csim block {b}: {cs['fills']} DDR line fills, {len(cs['lines'])} lines", flush=True)
                by = {}
                for pc, c in hist.items():
                    r_ = reg.get(pc)
                    if r_ is None:
                        continue
                    e = by.setdefault(r_, [0, 0, 0])
                    e[0] += c
                for (pc, g), c in mh.items():
                    r_ = reg.get(pc)
                    if r_ is None:
                        continue
                    e = by.setdefault(r_, [0, 0, 0])
                    e[1 if g == "L2" else 2] += c
                per.append(by)
                if with_note:
                    note_hist.append(dict(hist))
                    note_mem.append(dict(mh))
            return per
        note_hist, note_mem = [], []
        idle = run(False)
        note = run(True)

        def cost(e):
            return e[0] + 0.95 * (4 * e[1] + 10 * e[2])
        for b in range(n):
            tot = {r_: [a - (idle[b].get(r_, [0, 0, 0])[i]) for i, a in enumerate(e)] for r_, e in note[b].items()}
            allc = sum(cost(e) for e in tot.values())
            top = sorted(tot.items(), key=lambda kv: -cost(kv[1]))[:14]
            print(f"    fprof {fpn} block {b}: voice cost {round(allc)} (instructions {sum(e[0] for e in tot.values())}, "
                  f"L2 {sum(e[1] for e in tot.values())}, DDR {sum(e[2] for e in tot.values())})", flush=True)
            for r_, e in top:
                if cost(e) > 200:
                    print(f"      {r_:28s} {round(cost(e)):>7} ({100 * cost(e) / max(1, allc):4.1f} %)  instr {e[0]:>6}  L2 {e[1]:>5}  DDR {e[2]:>4}", flush=True)
            res[b] = {r_: e for r_, e in tot.items()}
            if os.environ.get("FPROF_DUMP") and b == n - 1:       # 2026-12-18: the last block's PC counts (fascia.asm sw -> count)
                pathlib.Path(os.environ["FPROF_DUMP"]).write_text(json.dumps({str(k_): v_ for k_, v_ in note_hist[-1].items()}))
            if os.environ.get("FPROF_MEM") and b == n - 1:        # 2026-12-28: the lines that wait for DDR (FPROF_MEM=DDR) or L2, their accesses
                txt = _asm_lines(os.environ.get("FPROF_ASM", "fascia"))
                for (pc, g), c_ in sorted(note_mem[-1].items(), key=lambda kv: -kv[1])[:4000]:
                    if (g == "L2") == (os.environ["FPROF_MEM"] == "L2") and pc in txt and c_ >= 8:
                        print(f"      {c_:6d}  {g}  {reg.get(pc)}  {pc:#x}  {txt[pc][:110]}", flush=True)
            if os.environ.get("FPROF_LINES") and b == n - 1:      # 2026-12-16 (fascia lean): the hottest lines of one routine
                want = os.environ["FPROF_LINES"]
                txt = _asm_lines(os.environ.get("FPROF_ASM", "fascia"))
                agg = {}
                for pc, c_ in note_hist[-1].items():
                    if reg.get(pc) == want:
                        lab = txt.get(pc, "?").split()[0]
                        agg[lab] = agg.get(lab, 0) + c_
                for lab, c_ in sorted(agg.items(), key=lambda kv: -kv[1])[:40]:
                    print(f"      {c_:6d}  {lab}", flush=True)
    finally:
        fx.PCHIST = None
        undo()
    return {"ok": True, "checks": {"ran": True}, "numbers": {str(k): v for k, v in res.items()}}


def step_rprof(init, sound, machines) -> dict:
    """RIFT v0.27 (the optimization pass): a probe, not a gate step. Each RIFT machine's cost a block on the
    unit's cost model (rcost's), less an idle frame's: a slot of the machine with no note (idle), its strike
    block, and its blocks after (ringing). What the time guard's FLOOR should be for each machine."""
    from dnfw.silt import bench as SB            # noqa: PLC0415
    from dnfw.ligature import bench as LB        # noqa: PLC0415
    from dnfw.junction import bench as DB        # noqa: PLC0415
    counts, undo = _count_memory()
    counts["nohook"] = counts["nohook"] or bool(os.environ.get("RPROF_NOHOOK"))    # v0.40 (QA): the runner's hooks' reads left out

    # 2026-12-23 (the owner's two-day order, item 2): RPROF_GAPS: the unit cycles (x 1.28) from each read of the clock in the walk
    # to the next, and from the last to the walk's end: what a voice can still run after a check it passed
    gaps_on, greads = bool(os.environ.get("RPROF_GAPS")), []

    def gmark(nm):
        return lambda r: greads[-1].append((nm, 1.28 * (getattr(r, "steps_n", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"]))))
    ghooks = {} if not gaps_on else {dsp.FSC_SW: gmark("walk"), dsp.PING_SW: gmark("end"),
                                     **{a_: gmark(hex(a_)) for a_ in _after_emuclk("fascia")}}

    def rows(fb, n):
        st, out = init, []
        for b in range(n):
            for k in ("L1", "L2", "DDR"):
                counts[k] = 0
            counts["on"] = True
            if gaps_on:
                greads.append([])
            rr = run_blocks(st, lambda _b, b=b: fb(b), 1, **({"extra_hooks": ghooks} if gaps_on else {}))
            counts["on"] = False
            if not rr["ok"]:
                return None
            st = rr["state"]
            out.append(rr.get("instructions", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"]))
            parts.append((rr.get("instructions", 0), counts["L2"], counts["DDR"]))
        return out
    parts = []
    only = os.environ.get("RPROF_ONLY", "").split(",") if os.environ.get("RPROF_ONLY") else None
    res = {}
    try:
        idle = rows(lambda b: fsc_frame(sound, machines, {}, trig=()), 60)
        base = max(idle[:3])
        print(f"    rprof idle frame: first {round(idle[0])}, blocks 1..3 {[round(x) for x in idle[1:4]]}, "
              f"last {[round(x) for x in idle[-3:]]}; changes at {[(k, round(idle[k])) for k in range(1, 60) if abs(idle[k] - idle[k - 1]) > 500]}", flush=True)
        fp = fsc_audition()["01_tubular_bell"][0]
        organ_full = {"STOP": 4, "R16": 127, "R8": 127, "R4": 127, "CELESTE": 80, "TREM": 60}
        cases = {
            "FASCIA": lambda tr: plt_frame(sound, machines, {}, {0: (fp, 60, 1.0)}, trig=tr),
            "ORGAN": lambda tr: og_frame(sound, machines, {0: (organ_full, 60.0)}, trig=tr),
            "SILT": lambda tr: sl_frame(sound, machines, {0: (SB.panel_knobs(), 55.0, 110)}, trig=tr),
            # 2026-12-22: SILT 2's: each material bowed SOLO and at its heaviest (SWARM, GLISS, DEEP, every colour up)
            **{f"SILT {mt}{nm}": (lambda tr, kn=dict(MAT=mt, **kw): sl_frame(sound, machines, {0: (SB.panel_knobs(**kn), 55.0, 110)}, trig=tr))
               for mt in ("FIBER", "SILT", "SKIN", "FLUID")
               for nm, kw in (("", {}), *((nm_, dict(GEST=ge, MODE=mo, QUAL=qu, VOICES=127, SPREAD=90, GLISS=100, DENS=100, MORPH=60, AIR=80,
                                                     PRESS=100, BODY=127, FORM=127, GRAIN=gr))
                                         for nm_, ge, mo, qu, gr in ((" HEAVY", "GLISS", "SWARM", "DEEP", 55), (" MASS", "SCRAPE", "MASS", "DEEP", 110),
                                                                     (" PAIR", "SCRAPE", "MASS", "NORMAL", 110), (" SOLO", "SCRAPE", "SOLO", "DEEP", 110))))},
            "LIGATURE": lambda tr: lg_frame(sound, machines, {0: (LB.panel_knobs(PATCH="INIT"), 55.0, 110)}, trig=tr),
            "JUNCTION": lambda tr: dd_frame(sound, machines, {0: (DB.panel_knobs(), 55.0)}, trig=tr),
            # RIFT v0.43: every JUNCTION type on the heavy panel (JN_PANEL)
            **{f"JUNCTION {nm}": (lambda tr, nm=nm: dd_frame(sound, machines, {0: (DB.panel_knobs(nm, **JN_PANEL), 55.0)}, trig=tr))
               for nm in DB.LV.TYPES},
            "CONTOUR": lambda tr: ct_frame(sound, machines, {0: (_ctr_heavy(), 48.0)}, trig=tr),
            "SPALL": lambda tr: sp_frame(sound, machines, {0: (_spl_heavy(), 48.0)}, trig=tr),
            # RIFT v0.41: STRATA with every mechanism on (all twelve partials, COHE, RING, BED, BLUR, DRV, EROD, FLOW)
            "STRATA": lambda tr: st_frame(sound, machines, {0: (_str_heavy(), 48.0)}, trig=tr),
            # 2026-12-22: its default panel, and every colour that couples no partials
            "STRATA INIT": lambda tr: st_frame(sound, machines, {0: (__import__("dnfw.strata.bench", fromlist=["x"]).panel_knobs(), 48.0)}, trig=tr),
            # 2026-12-30, STRATA FIELD's cost trial (DNFW_FIELD=1): the default panel, EROD up, everything up, COHE up
            "STRATA P0": lambda tr: st_frame(sound, machines, {0: (__import__("dnfw.strata.bench", fromlist=["x"]).panel_knobs(), 48.0)}, trig=tr),
            "STRATA P1": lambda tr: st_frame(sound, machines, {0: (__import__("dnfw.strata.bench", fromlist=["x"]).panel_knobs(EROD=100), 48.0)}, trig=tr),
            "STRATA P2": lambda tr: st_frame(sound, machines, {0: (__import__("dnfw.strata.bench", fromlist=["x"]).panel_knobs(EROD=127, FLOW=127, TURB=90, DENS=127), 48.0)}, trig=tr),
            "STRATA P3": lambda tr: st_frame(sound, machines, {0: (__import__("dnfw.strata.bench", fromlist=["x"]).panel_knobs(EROD=110, FLOW=80, TURB=70, COHE=94), 48.0)}, trig=tr),
            # ... the same panels with FIELD's mark (P: plain STRATA on the same build), and FIELD's dearest without RING and BED, for FLOOR_FIELD
            **{f"STRATA {nm}": (lambda tr, kn=kn: st_frame(sound, machines, {0: (__import__("dnfw.strata.bench", fromlist=["x"]).panel_knobs(**kn), 48.0)},
                                                          trig=tr, field=(0,)))
               for nm, kn in {"F0": {}, "F1": dict(EROD=100), "F2": dict(EROD=127, FLOW=127, TURB=90, DENS=127), "F3": dict(EROD=110, FLOW=80, TURB=70, COHE=94),
                              "F4": dict(DENS=127, BLUR=127, DRV=127, EROD=127, FLOW=127, MRPH=40, FORM=100, SETL=20, TURB=127, DETH=127, COHE=127)}.items()},
            "STRATA FREE": lambda tr: st_frame(sound, machines, {0: (__import__("dnfw.strata.bench", fromlist=["x"]).panel_knobs(
                DENS=127, BLUR=127, DRV=127, EROD=60, FLOW=90, MRPH=40, FORM=100, SETL=20, TURB=90, DETH=127), 48.0)}, trig=tr),
            "CHORUS": lambda tr: ch_frame(sound, machines, {0: _chr_heavy()}, trig=tr),
            "ONESHOT": lambda tr: base_frame(sound, machines, t0=SM.TYPE_OF["ONESHOT"], overrides=smp_words(),
                                             trigger=bool(tr)).to_bytes(),
            "GRID": lambda tr: base_frame(sound, machines, t0=SM.TYPE_OF["GRID"], overrides=smp_words({SM.SAMP_REC: 4}),
                                          trigger=bool(tr)).to_bytes(),
            "STRETCH": lambda tr: base_frame(sound, machines, t0=SM.TYPE_OF["STRETCH"], overrides=smp_words(), trigger=bool(tr)).to_bytes(),
            "REPITCH": lambda tr: base_frame(sound, machines, t0=SM.TYPE_OF["REPITCH"], overrides=smp_words(), trigger=bool(tr)).to_bytes(),
            "SLICE": lambda tr: base_frame(sound, machines, t0=SM.TYPE_OF["SLICE"], overrides=smp_words({SM.SAMP_REC: 4}), trigger=bool(tr)).to_bytes(),
            "CONTOUR4 FDBK up mid-note": lambda tr: ct_frame(sound, machines, {0: (_ctr_heavy() if not tr else _ctr_heavy(FDBK=0), 84.0)}, trig=tr),
            "SMEAR PLAY": lambda tr: smr_frame(sound, machines, {0: dict(BLND=64)}, trig=tr),
            "SMEAR VOC": lambda tr: smr_frame(sound, machines, {0: dict(BLND=0)}, trig=tr),
            "SMEAR GRN": lambda tr: smr_frame(sound, machines, {0: dict(BLND=127, DENS=127, OVLP=127)}, trig=tr),
            "CONTOUR2": lambda tr: ct_frame(sound, machines, {0: (_ctr_heavy(), 66.0)}, trig=tr),    # FDBK up, 2 steps
            "CONTOUR4": lambda tr: ct_frame(sound, machines, {0: (_ctr_heavy(), 84.0)}, trig=tr),    # 4 steps
        }
        if not FSM.FASCIA_V1:                           # 2026-12-21: FASCIA 2's bodies in FASCIA 1's place
            del cases["FASCIA"]
            cases = {**{nm: (lambda tr, k=k: f2_frame(sound, machines, {0: (k, 60, 1.0)}, tr)) for nm, k in f2_rprof_cases().items()}, **cases}
        ibase = parts[-1]
        if os.environ.get("RPROF_PCS"):                 # v0.40: the idle frame's own memory accesses by PC, blocks 30..39
            ms0 = []
            for nb_ in (30, 40):
                mh_ = {}
                counts["mhist"] = mh_
                fx.PCHIST = {}
                try:
                    rows(lambda b: fsc_frame(sound, machines, {}, trig=()), nb_)
                finally:
                    fx.PCHIST = None
                    counts["mhist"] = None
                ms0.append(mh_)
            d0 = {k: v - ms0[0].get(k, 0) for k, v in ms0[1].items()}
            IDLE_MH.clear(); IDLE_MH.update(d0)
            print("    rprof idle frame top PCs (pc, region, accesses in 10 blocks):",
                  [(hex(k[0]), k[1], v) for k, v in sorted(d0.items(), key=lambda kv: -kv[1])[:30]], flush=True)
        print(f"    rprof idle frame parts (instructions, L2, DDR): {ibase}", flush=True)
        if only and "STAGES" in only:                                   # RIFT v0.28: our stages' own cost, a block
            marks = {}
            names = (("perc", dsp.PERC_SW), ("smp", dsp.SMP_SW), ("smear", dsp.SMEAR_SW), ("walk", dsp.FSC_SW),
                     ("tail", dsp.PING_SW), ("mverb", dsp.MVERB_SW))

            def mk(nm):
                def f(r):
                    marks[nm] = (getattr(r, "steps_n", 0), counts["L2"], counts["DDR"])
                return f
            scen = {"idle (FM Tone on 16)": lambda b: fsc_frame(sound, machines, {}, trig=()),
                    "16 idle FASCIA": lambda b: fsc_frame(sound, machines, {t: (fp, 60, 1.0) for t in range(16)}, trig=()),
                    "16 ONESHOT no note": lambda b: base_frame(sound, machines, t0=SM.TYPE_OF["ONESHOT"], overrides=smp_words(),
                                                               others={t: SM.TYPE_OF["ONESHOT"] for t in range(1, 16)}, trigger=False).to_bytes()}
            for sn, fb_ in scen.items():
                st_ = init
                for b in range(4):
                    marks.clear()
                    for k_ in ("L1", "L2", "DDR"):
                        counts[k_] = 0
                    counts["on"] = True
                    rr_ = run_blocks(st_, fb_, 1, extra_hooks={a_: mk(n_) for n_, a_ in names})
                    counts["on"] = False
                    st_ = rr_["state"]
                order = sorted(marks.items(), key=lambda kv: kv[1][0])
                seg = [(order[i][0], order[i + 1][1][0] - order[i][1][0], order[i + 1][1][1] - order[i][1][1],
                        order[i + 1][1][2] - order[i][1][2]) for i in range(len(order) - 1)]   # (steps, L2, DDR)
                print(f"    rprof STAGES {sn}: entries {[(n_, v_[0]) for n_, v_ in order]}; from each to the next (steps) {seg}; "
                      f"block total {rr_.get('instructions')}", flush=True)
        if only and "MVERB" in only:                                    # RIFT v0.28: the master reverb's own cost
            from dnfw.mverb import program as MVP_       # noqa: PLC0415
            mark = {}

            def at_in(r):
                mark["in"] = (getattr(r, "steps_n", 0), counts["L2"], counts["DDR"])

            def at_out(r):
                a_ = mark.get("in")
                if a_:
                    mark.setdefault("d", []).append((getattr(r, "steps_n", 0) - a_[0], counts["L2"] - a_[1], counts["DDR"] - a_[2]))
            st_ = init
            for b in range(40):
                for k_ in ("L1", "L2", "DDR"):
                    counts[k_] = 0
                counts["on"] = True
                rr_ = run_blocks(st_, lambda _b: mv_frame(sound, machines, (0x2000, 0x6000, 0x4000, 0x4000)), 1,
                                 extra_hooks={dsp.MVERB_SW: at_in, MVP_.RESUME_SW: at_out})
                counts["on"] = False
                st_ = rr_["state"]
            d_ = mark.get("d", [])
            print(f"    rprof MVERB a block (steps, L2, DDR), last 3 of {len(d_)}: {d_[-3:]}; rcost "
                  f"{[round(x + 0.95 * (4 * y + 10 * z)) for x, y, z in d_[-3:]]}", flush=True)
        if only and "IDLES" in only:                                    # idle FASCIA slots, by how many
            for n in ():
                rows(lambda b: fsc_frame(sound, machines, {t: (fp, 60, 1.0) for t in range(n)}, trig=()), 16)
                print(f"    rprof {n} idle FASCIA slots less idle (instructions, L2, DDR): {tuple(x - y for x, y in zip(parts[-1], ibase))}", flush=True)
            hist = {}
            counts["hist2"] = hist
            rows(lambda b: fsc_frame(sound, machines, {t: (fp, 60, 1.0) for t in range(2)}, trig=()), 3)
            h15 = dict(hist); hist.clear()
            rows(lambda b: fsc_frame(sound, machines, {}, trig=()), 3)
            d = {k: (h15.get(k, 0) - hist.get(k, 0)) // 3 for k in set(h15) | set(hist)}
            counts["hist2"] = None
            print("    rprof L2 256-byte pages, 2 idle FASCIA less none, a block:", sorted(((hex(k << 8), v) for k, v in d.items() if v), key=lambda kv: kv[0]), flush=True)
        for name, fb in cases.items():
            if only and name not in only:
                continue
            r_idle = rows(lambda b: fb(()), 40)                      # the machine on slot 0, no note
            if os.environ.get("RPROF_HIST"):          # RIFT v0.30: an idle slot's instructions, blocks 30..39
                hs, ms = [], []
                for nb_ in (30, 40):
                    hist_pc, mh_ = {}, {}
                    fx.PCHIST = hist_pc
                    counts["mhist"] = mh_
                    try:
                        rows(lambda b: fb(()), nb_)
                    finally:
                        fx.PCHIST = None
                        counts["mhist"] = None
                    hs.append(hist_pc)
                    ms.append(mh_)
                _print_hist({k: v - hs[0].get(k, 0) for k, v in hs[1].items()}, name + " no note, blocks 30..39")
                for g_ in ("L2", "DDR"):                 # v0.40 (QA): an idle slot's memory accesses, by routine
                    _print_hist({k[0]: v - ms[0].get(k, 0) for k, v in ms[1].items() if k[1] == g_},
                                name + f" no note, blocks 30..39, {g_} accesses")
                if os.environ.get("RPROF_PCS"):          # v0.40: the top PCs of an idle slot's (L2+DDR) and of the idle frame's
                    d_ = {}
                    for k, v in ms[1].items():
                        d_[k] = v - ms[0].get(k, 0)
                    top = sorted(d_.items(), key=lambda kv: -kv[1])[:30]
                    print("    rprof no-note top PCs (pc, region, accesses in 10 blocks):",
                          [(hex(k[0]), k[1], v) for k, v in top], flush=True)
                    dd_ = {k: d_.get(k, 0) - IDLE_MH.get(k, 0) for k in set(d_) | set(IDLE_MH)}
                    print("    rprof no-note less the idle frame, top PCs:",
                          [(hex(k[0]), k[1], v) for k, v in sorted(dd_.items(), key=lambda kv: -abs(kv[1]))[:30]], flush=True)
            print(f"    rprof {name} no note: first {[round(x - base) for x in r_idle[:3]]}, last {[round(x - idle[min(k, 59)]) for k, x in list(enumerate(r_idle))[-3:]]} (against the idle frame's same block)", flush=True)
            pi = parts[-1]
            print(f"    rprof {name} no note parts less idle (instructions, L2, DDR): {tuple(x - y for x, y in zip(pi, ibase))}", flush=True)
            greads.clear()
            r = rows(lambda b: fb((0,) if b == 1 else ()), int(os.environ.get("RPROF_BLOCKS", 40)))
            if gaps_on and r:
                for what, bl in (("strike", greads[1:2]), ("after", greads[2:])):
                    g_ = {}
                    for rd in bl:
                        w_ = next((k for k, x in enumerate(rd) if x[0] == "walk"), 0)
                        for (a_, x_), (b_, y_) in zip(rd[w_:], rd[w_ + 1:]):
                            g_[(a_, b_)] = max(g_.get((a_, b_), 0), round(y_ - x_))
                    print(f"    gaps {name} {what}: reads {max(len(x) for x in bl)}; "
                          f"{sorted(((v, k) for k, v in g_.items()), reverse=True)[:5]}", flush=True)
            if os.environ.get("RPROF_HIST"):          # RIFT v0.30: where the ringing block's instructions go
                hs = []
                ms = []
                for nb_ in (30, 40):                     # blocks 30..39 (ringing): 40 blocks' less 30's
                    hist_pc, mh_ = {}, {}
                    fx.PCHIST = hist_pc
                    counts["mhist"] = mh_
                    try:
                        rows(lambda b: fb((0,) if b == 1 else ()), nb_)
                    finally:
                        fx.PCHIST = None
                        counts["mhist"] = None
                    hs.append(hist_pc)
                    ms.append(mh_)
                _print_hist({k: v - hs[0].get(k, 0) for k, v in hs[1].items()}, name + " blocks 30..39")
                if os.environ.get("RPROF_DUMP"):         # v0.40: the ringing blocks' PCs and memory, for offline reading
                    pathlib.Path(os.environ["RPROF_DUMP"] + f"_{name.replace(' ', '_')}.json").write_text(json.dumps({
                        "pc": {str(k): v - hs[0].get(k, 0) for k, v in hs[1].items()},
                        "mem": {f"{k[0]}:{k[1]}": v - ms[0].get(k, 0) for k, v in ms[1].items()}}))
                for g_ in ("L2", "DDR"):                 # v0.40 (QA): where the memory accesses go
                    _print_hist({k[0]: v - ms[0].get(k, 0) for k, v in ms[1].items() if k[1] == g_},
                                name + f" blocks 30..39, {g_} accesses")
            print(f"    rprof {name} ringing (block 40) parts less idle (instructions, L2, DDR): {tuple(x - y for x, y in zip(parts[-1], ibase))}", flush=True)
            res[name] = {"idle": round(max(r_idle[:3]) - base) if r_idle else None,
                         "strike": round(r[1] - base) if r else None,
                         "after": [round(x - idle[min(k + 2, 59)]) for k, x in enumerate(r[2:])] if r else None,
                         "worst": round(max(r) - base) if r else None}
            print(f"    rprof {name}: idle {res[name]['idle']}, strike {res[name]['strike']}, worst {res[name]['worst']}, "
                  f"after {res[name]['after'][:6] if r else None} ... {res[name]['after'][-3:] if r else None}", flush=True)
    finally:
        undo()
    return {"ok": True, "checks": {"measured": True}, "numbers": res}


def mv_frame(sound, machines, words) -> bytes:
    """RIFT v0.21: an idle frame with the reverb's PRE, DEC, FREQ and GAIN words (the FX slot, 2586..)"""
    from dnfw.mverb import program as MVP       # noqa: PLC0415
    f = bytearray(fsc_frame(sound, machines, {}, trig=()))
    for k, w_ in enumerate(words):
        f[MVP.FRAME_PRE + 2 * k:MVP.FRAME_PRE + 2 * k + 2] = int(w_).to_bytes(2, "little")
    return bytes(f)


def step_mverb(warm, sound, machines) -> dict:
    """RIFT v0.21 (owner, 2026-11-23: the stock master reverb replaced by the plate): the stock FX function
    jumps to wr_mv in the stock core's place. Its input (the stock input stage's 32 samples) is noise poked
    at wr_mv's entry; its 64 outputs, read where the FX function resumes, against live.Verb fed the same,
    bit for bit, every block: three settings, the controls moving; silence in: silence out (as the stock
    core gives); a negative control (live with PRE one step off told apart)."""
    import numpy as np                           # noqa: PLC0415
    from dnfw.mverb import live as MVL, program as MVP   # noqa: PLC0415
    res, ok_all = {}, True

    def case(name, words_of, x_of, n, need_sound=True, skew=None):
        got, seen = [], []

        def at_in(r):
            x = x_of(len(seen))
            seen.append(x)
            for i in range(32):
                m2.poke(r.state, MVP.IN_BUF + 4 * i, int(np.float32(x[i]).view(np.uint32)))

        def at_out(r):
            got.append((np.array([m2.word(r.state, MVP.OUT_L + 4 * i) for i in range(32)], np.uint32),
                        np.array([m2.word(r.state, MVP.OUT_R + 4 * i) for i in range(32)], np.uint32)))
        rr = run_blocks(warm(), lambda b: mv_frame(sound, machines, words_of(b)), n,
                        extra_hooks={dsp.MVERB_SW: at_in, MVP.RESUME_SW: at_out})
        v = MVL.Verb()
        if PP_RIFT and hasattr(dsp, "SMEAR_SW"):    # the warm start's silent blocks (SMEAR's power-on tables)
            from dnfw.smear import fft as SMF       # noqa: PLC0415
            for _ in range(SMF.INIT_PARTS):        # ran wr_mv too: its lines' clearing began there
                v.block((0, 0, 0, 0), np.zeros(32, np.float32))
        bad, peak = None, 0.0
        for b, (gl, gr) in enumerate(got):
            w_ = words_of(b)
            if skew:
                w_ = skew(w_)
            wl, wr = v.block(w_, seen[b] if b < len(seen) else np.zeros(32, np.float32))
            peak = max(peak, float(np.max(np.abs(wl))))
            if bad is None and not (np.array_equal(gl, wl.view(np.uint32)) and np.array_equal(gr, wr.view(np.uint32))):
                bad = b
        ok = bool(rr["ok"] and len(got) == n and len(seen) == n and bad is None and ((peak > 1e-4) == need_sound))
        res[name] = {"ok": ok, "blocks": len(got), "calls": len(seen), "first_mismatch": bad, "peak": peak,
                     "halt": rr.get("halt")}
        print(f"    mverb {name}: {res[name]}", flush=True)
        return res[name]

    def noise(seed):
        rs = np.random.RandomState(seed)
        return lambda b: (rs.randn(32) * 0.3).astype(np.float32)
    zero = lambda b: np.zeros(32, np.float32)          # noqa: E731
    # (each case starts from the warm start: live.Verb is given its silent blocks first)
    r_sil = case("silence in, the controls at 0: silence out", lambda b: (0, 0, 0, 0), zero, 30, need_sound=False)
    r1 = case("noise, PRE 0, DEC 0x6000, FREQ and GAIN mid", lambda b: (0, 0x6000, 0x4000, 0x4000), noise(1), 70)
    r2 = case("noise, everything at 0x7f00 (the longest pre-delay)", lambda b: (0x7F00,) * 4, noise(2), 40, need_sound=False)
    r3 = case("noise, the controls moving", lambda b: tuple((b * 0x0700 * (j + 1)) % 0x7F00 for j in range(4)) if b < 60 else (0, 0x7000, 0x7000, 0x7000),
              noise(3), 70)
    neg = case("negative control: live with PRE one step longer", lambda b: (0, 0x6000, 0x4000, 0x4000), noise(4), 60,
               skew=lambda w_: (w_[0] + 0x100, w_[1], w_[2], w_[3]))
    # stabilization (the audit's F10): a NaN in the plate's tank (as one from a stock slot would leave it): the
    # block silent, the instance fresh (its lines cleared over the next blocks, silent), then the plate sounds again
    wipe = {}
    if getattr(MVP, "WIPE", False):
        outs, k_nan = [], 40

        def at_in_w(r):
            rs = np.random.RandomState(len(outs) + 7)
            x = (rs.randn(32) * 0.3).astype(np.float32)
            for i in range(32):
                m2.poke(r.state, MVP.IN_BUF + 4 * i, int(x[i].view(np.uint32)))
            if len(outs) == k_nan:               # (a NaN on the input is absorbed on its way in: the tank's end)
                m2.poke(r.state, dsp.MVERB_DDR + MVP.ST["endA"], 0x7FC00000)

        blown_w = {}

        def at_out_w(r):
            outs.append([V.bits_f32(m2.word(r.state, MVP.OUT_L + 4 * i)) for i in range(64)])
            from dnfw.perc import guard as _Gb       # noqa: PLC0415  (REVIEW-v0.57 W-B1: the wipe counted)
            blown_w["n"] = m2.word(r.state, _Gb.BLOWN_COUNT)
        n_w = 100
        rr = run_blocks(warm(), lambda b: mv_frame(sound, machines, (0, 0x6000, 0x4000, 0x4000)), n_w,
                        extra_hooks={dsp.MVERB_SW: at_in_w, MVP.RESUME_SW: at_out_w})
        fin = all(math.isfinite(x) for o in outs for x in o)
        pk = [max(abs(x) if math.isfinite(x) else 1e9 for x in o) for o in outs]
        # (the NaN reaches the output once the tank's taps read it: the wipe is the first silent block after it)
        w_at = next((b for b in range(k_nan, len(pk)) if pk[b] == 0), None)
        wipe = {"blocks": len(outs), "finite": fin, "before": max(pk[k_nan - 10:k_nan], default=0), "wiped_at": w_at,
                "silent_while_clearing": w_at is not None and all(p_ == 0 for p_ in pk[w_at:w_at + 16]),
                "after": max(pk[w_at + 30:], default=0) if w_at is not None else 0}
        wipe["blown_count"] = blown_w.get("n")
        wipe["ok"] = bool(rr["ok"] and len(outs) == n_w and fin and wipe["before"] > 1e-4 and w_at is not None
                          and (blown_w.get("n") or 0) >= 1
                          and w_at <= k_nan + 20 and wipe["silent_while_clearing"] and wipe["after"] > 1e-4)
        print(f"    mverb NaN in: {wipe}", flush=True)
    checks = {"silence in, the controls at 0: silence out, every block": r_sil["ok"],
              "noise through the plate: bit-exact to live.Verb, every block": r1["ok"],
              "the longest pre-delay: bit-exact": r2["ok"],
              "the controls moving: bit-exact": r3["ok"],
              "the comparison tells a wrong program apart (negative control)": neg["first_mismatch"] is not None,
              "wr_mv runs once a block": all(v_["calls"] == v_["blocks"] for v_ in res.values())}
    if wipe:
        checks["a NaN in: every output finite, the plate silent while it clears, then sounding again (stabilization, F10)"] = wipe["ok"]
        res["NaN in"] = wipe
    return {"ok": all(checks.values()), "checks": checks, "numbers": res}


def step_sanitize(init, sound, machines) -> dict:
    """RIFT v0.18 (the owner, 2026-11-22: a SMEAR note gave a burst, then the whole unit silent until a
    reboot): fascia.asm's last pass (fascia.program.sanitize) zeroes any slot's block holding a sample not
    finite or not under 64, and marks the slot's voice to start afresh (its last-type word -1). Poked at
    fascia.asm's entry, read at its end: NaN, +inf, -inf, 100.0 and -64.0 blocks zeroed; 1.0 and -63.9
    blocks kept bit for bit (the negative controls); the untouched slots' blocks as they were."""
    from dnfw.fascia import program as FPg     # noqa: PLC0415
    from dnfw.perc import guard as GD          # noqa: PLC0415
    nan, inf = 0x7FC00000, 0x7F800000
    pokes = {2: nan, 3: inf, 4: 0xFF800000, 5: 0x42C80000, 6: 0xC2800000, 7: 0x3F800000, 8: 0xC27F999A,
             10: nan,                           # 10: a stock machine's slot: left as stock leaves it
             11: nan, 12: 0x42C80000}           # stabilization (F10): ONESHOT's and FLEX's slots, ours too
    bad_slots, kept_slots = {2, 3, 4, 5, 6, 11, 12}, {7, 8}
    smp_slots = {11: 8, 12: 17}                 # (the sample machines with no sample: the poke stands)
    got, before = {}, {}
    L = FPg.layout() if hasattr(FPg, "layout") else None

    def at_entry(r):
        for t in range(16):
            a = m2.word(r.state, V.TRACK_BUFFERS + 4 * t)
            if t in pokes:
                for k in range(32):
                    m2.poke(r.state, a + 4 * k, pokes[t] if k == 9 else 0x3E800000)
            before[t] = [m2.word(r.state, a + 4 * k) for k in range(32)]
        m2.poke(r.state, GD.SILT_CLEAN, 0xFFFF)  # stabilization (F9): every slot's SILT lines "clean" going in

    def at_end(r):
        got["clean"] = m2.word(r.state, GD.SILT_CLEAN)
        got.setdefault("blown", m2.word(r.state, GD.BLOWN_COUNT))   # (the first block's: the pokes' wipes)
        got["bufs"] = {t: [m2.word(r.state, m2.word(r.state, V.TRACK_BUFFERS + 4 * t) + 4 * k) for k in range(32)]
                       for t in range(16)}
        if L is not None:
            got["last"] = {t: m2.word(r.state, L.lasttype + 4 * t) for t in range(16)}
    # the poked slots are SMEAR's with an empty slot (the stage writes nothing there, fascia's walk passes
    # them): our code's slots; the rest stay stock's machines, never touched (the runner's stock part)
    ours = {t: dict(SAMP=0) for t in (bad_slots | kept_slots) - set(smp_slots)}

    def frame(_b):
        f = base_frame(sound, machines, t0=0, trigger=False)
        for t, kn in ours.items():
            f.header(FR.MACHINE, t, SMR)
            f.header(FR.NOTE, t, 0x3C00)
            for slot, w in smr_words(kn).items():
                f.param(t, slot, w)
        for t, ty in smp_slots.items():
            f.header(FR.MACHINE, t, ty)
            f.header(FR.NOTE, t, 0x3C00)
        return f.to_bytes()
    rr = run_blocks(init, frame, 3,
                    extra_hooks={dsp.FSC_SW: at_entry, dsp.PING_SW: at_end})
    bufs = got.get("bufs", {})
    zeroed = {t: all(w == 0 for w in bufs.get(t, [1])) for t in bad_slots}
    kept = {t: bufs.get(t) == before.get(t) for t in kept_slots | (set(range(16)) - bad_slots - kept_slots)}
    # (slot 10, a stock machine's, keeps its NaN: the pass is ours only; the stock part holds stock's blocks)
    last = got.get("last", {})
    marked = all((last.get(t, 0) & 0xFFFFFFFF) == 0xFFFFFFFF for t in bad_slots) if L is not None else True
    clean = got.get("clean", 0)
    blown = got.get("blown")
    clean_ok = (all(not (clean >> t) & 1 for t in bad_slots)
                and all((clean >> t) & 1 for t in set(range(16)) - bad_slots))
    checks = {"every block returns": bool(rr["ok"]),
              "NaN, +inf, -inf, 100.0 and -64.0 blocks zeroed (and ONESHOT's and FLEX's, F10)": all(zeroed.values()),
              "a wiped slot's SILT lines no longer clean, every other slot's bit kept (stabilization, F9)": clean_ok,
              "each wipe counted (BLOWN_COUNT, the FUNC line's WIPE; REVIEW-v0.57 W-B1)": blown == len(bad_slots),
              "their voices marked to start afresh (last-type -1)": marked,
              "negative controls: 1.0 and -63.9 kept, and every other slot's block, bit for bit": all(kept.values())}
    print(f"    sanitize: zeroed {zeroed}, kept {kept}, last {last}, SILT_CLEAN {clean:#06x}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"zeroed": zeroed, "kept": kept}}


def _route_identity(r):
    """RIFT v0.30 (QA's review of v0.29, C1): voice v plays track v, as the unit's allocator leaves a fresh
    kit (the runner left TRK_ROUTE at zero: every voice on track 0, so SMEAR's one-voice rule faded every
    other SMEAR voice and the several-voice cases played one at a time)"""
    for v in range(0, 16, 2):
        m2.poke(r.state, SM.TRK_ROUTE + 2 * v, v | (v + 1) << 16)


def step_smrdl(init, sound, machines) -> dict:
    """2026-12-25 (smear.program.DEADLINE, the owner's order: "No engine may be able to pass the line"): SMEAR alone, PLAY and its dearest grains, struck at
    block 2 and again at 24. The clock jumps past the deadline on block 12 (and on the strike) at the voice's admission (left out), its first check, the
    middle one and the last. Each time: every block returns, the cut counted (KILLS; a block left out is not one), nothing not finite, the block a line
    down from the last sample (no step past twice the tone's own, there or where it comes back), the note goes on, the next note heard; and from the jump
    to the end of SMEAR's stage within the reserve (P/32 of the unit's cycles). The control: no jump, no kill, and the model's bits"""
    from dnfw.perc import guard as G
    P, ROOM = 666_667, 666_667 // 32
    sites = set(_after_emuclk("smear"))
    counts, undo = _count_memory()
    counts["on"] = True
    checks, out = {}, {}

    def unit(r):
        return 1.28 * (getattr(r, "steps_n", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"]))

    def run(kn, at, jump, nb=34, again=24):
        now, reads, seen, when = {"b": 0}, {}, {}, {}

        def clock(r):
            b = now["b"]
            reads[b] = reads.get(b, 0) + 1
            when.setdefault(b, []).append(unit(r))
            eff = getattr(r, "steps_n", 0)
            if b == at and jump and reads[b] >= jump:
                seen.setdefault("from", unit(r))
                eff += 640_000
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((b + 1) * P + eff) & 0xFFFFFFFF)

        def at_perc(r):
            base = (now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_end(r):
            when.setdefault(now["b"], []).append(unit(r))
            if now["b"] == at and "from" in seen:
                seen.setdefault("to", unit(r))

        def frame(b):
            now["b"] = b
            return smr_frame(sound, machines, {0: kn}, trig=(0,) if b in (2, again) else ())
        rr = run_blocks(init, frame, nb, extra_hooks={dsp.PERC_SW: at_perc, dsp.FSC_SW: at_end, m3.DISPATCH: _route_identity, **{a_: clock for a_ in sites}})
        st = rr.pop("state", None)
        kills = m2.word(st.state, G.KILLS) if rr["ok"] and st is not None else None
        w = []
        for b in range(nb if rr["ok"] else 0):
            o = ((rr["smr"][b] or {}).get("tracks", {}) if b < len(rr["smr"]) else {}).get(0, {}).get("bits")
            w.append([V.bits_f32(x) for x in o] if o else [0.0] * 32)
        return rr, kills, when, w, round(seen["to"] - seen["from"]) if "to" in seen else None
    for name, kn in {"PLAY": dict(BLND=64), "GRN": dict(BLND=127, DENS=127, OVLP=127)}.items():
        rr, kills0, when, w0, _ = run(kn, -1, 0)
        c = smr_check(rr)
        checks[f"{name}: control: no jump, no kill, the model's bits"] = bool(c["ok"] and kills0 == 0 and c["out_mismatches"] == 0 and c["state_mismatches"] == 0)
        if not rr["ok"]:
            continue
        pk0 = [max(abs(v) for v in b_) for b_ in w0]
        f0 = [v for b_ in w0[8:16] for v in b_]
        own_step = max(max(abs(y - x) for x, y in zip(f0, f0[1:])), max(abs(v) for v in f0) / 32)
        for what, at in (("sounding", 12), ("strike", 2)):
            tm = when[at]                            # the admission, its own checks, its cost measured, the stage's end
            own = list(range(2, len(tm) - 1))
            checks[f"{name} {what}: it asks the deadline"] = len(own) >= 8
            for j in (1, own[0], own[len(own) // 2], own[-1]):
                rj, kills, _w, w, left = run(kn, at, j)
                tag = f"{name} {what}, " + ("left out" if j == 1 else f"check {j - 1} of {len(own)}")
                pk = [max(abs(v) for v in b_) for b_ in w] if w else []
                fin = bool(w) and all(math.isfinite(v) for b_ in w for v in b_)
                checks[f"{tag}: returns, finite, " + ("no cut counted" if j == 1 else "the cut counted")] = fin and kills == (j != 1)
                if not fin:
                    continue
                checks[f"{tag}: the stage ends within P/32"] = left is not None and left <= ROOM
                checks[f"{tag}: the note goes on"] = max(pk[at + 1:at + 8]) > 0.3 * max(pk0[at + 1:at + 8]) > 0
                checks[f"{tag}: the next note heard"] = max(pk[25:]) > 0.5 * max(pk0[25:]) > 0
                if what != "strike":
                    checks[f"{tag}: no step into it, nor where it comes back"] = (abs(w[at][0] - w[at - 1][-1]) <= 2 * own_step
                                                                                 and abs(w[at + 1][0] - w[at][-1]) <= 2 * own_step)
                out[tag] = {"kills": kills, "left": left}
                print(f"    smrdl {tag}: KILLS {kills}, {left} cycles to the stage's end, peaks {[round(x, 3) for x in pk[at - 1:at + 4]]}", flush=True)
            gap = max((y - x for x, y in zip(tm[1:-2], tm[2:-1])), default=0.0)
            worst = gap + max(o["left"] or 0 for k, o in out.items() if k.startswith(f"{name} {what}, check"))
            checks[f"{name} {what}: the deadline just after a check: the stage still ends within P/32"] = worst <= ROOM
            print(f"    smrdl {name} {what}: {len(own)} checks, at most {round(gap)} between two; {round(worst)} cycles at worst; from its admission to its first check "
                  f"{round(tm[1] - tm[0])}; whole {round(tm[-1] - tm[0])}", flush=True)
    undo()
    for kk, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {kk}", flush=True)
    return {"ok": bool(checks) and all(checks.values()), "checks": checks, "numbers": out}


def step_smear(init, sound, machines) -> dict:
    """RIFT v0.16: SMEAR's stage (smear.asm) against its program run on the DSP's own memory each
    block (dnfw.smear.stage, itself held to live.Voice by test_smear_stage), bit for bit: VOC
    alone (a lane), PLAY, GRN, two tracks at once taking both lanes, a third stealing one, an
    empty slot; every output, the stage's words and every voice's state"""
    res = {}
    n = 60
    cases = {
        "VOC alone": ({0: dict(BLND=0, SPD=72)}, {0: (1,)}),
        "PLAY and GRN": ({0: dict(BLND=64, SPD=90), 1: dict(BLND=127, DENS=100, OVLP=90)}, {0: (1,), 1: (2,)}),
        "three tracks, two lanes": ({0: dict(BLND=20), 1: dict(BLND=30), 2: dict(BLND=10)}, {0: (1,), 1: (3,), 2: (5, 30)}),
        "an empty slot": ({0: dict(BLND=64, SAMP=0)}, {0: (1,)}),
        # RIFT v0.22: FRZ (the read point held, PLAY's share to the grains) beside a track playing on
        "v0.22 FRZ": ({0: dict(BLND=0, SPD=90, FRZ=127, DENS=127, OVLP=100), 1: dict(BLND=20, SPD=100)}, {0: (1,), 1: (2,)}),
    }
    for name, (tracks, trigs) in cases.items():
        rr = run_blocks(init, lambda b, tracks=tracks, trigs=trigs: smr_frame(
            sound, machines, tracks, trig=tuple(t for t, bs in trigs.items() if b in bs)), n,
            extra_hooks={m3.DISPATCH: _route_identity})
        c = smr_check(rr)
        need = name != "an empty slot"
        c["ok"] = bool(c["ok"] and c["blocks"] >= n - 2 and c["out_mismatches"] == 0 and c["words_ok"]
                       and c["state_mismatches"] == 0 and c["finite"] and ((c["peak"] > 1e-3) == need))
        res[name] = c
        print(f"    smear {name}: {c}", flush=True)
    checks = {f"{k}: bit-exact (outputs, words, states), finite, {'sounding' if k != 'an empty slot' else 'silent'}": v["ok"]
              for k, v in res.items()}
    # RIFT v0.29 (owner: "we should limit smear to one voice"): two DSP voices on one track (TRK_ROUTE),
    # the second note on block 20: the first fades out within that block (MONO), the second sounds;
    # negative control: the two voices on two tracks, both still sounding
    from dnfw.smear import stage as SG           # noqa: PLC0415
    # RIFT v0.30 (QA's B1): two notes on one block on one track: the rule on state keeps one (the higher
    # voice), the other silent from the block after; control: the same two on two tracks, both sounding
    for same in (True, False):
        def hook2(r, same=same):
            m2.poke(r.state, SM.TRK_ROUTE, 0 if same else 1 << 16)
        tr = {0: dict(BLND=64, SPD=90), 1: dict(BLND=64, SPD=90)}
        rr = run_blocks(init, lambda b, tr=tr: smr_frame(sound, machines, tr, trig=(0, 1) if b == 1 else ()),
                        20, extra_hooks={m3.DISPATCH: hook2})
        c = smr_check(rr)
        blocks = rr.get("smr", [])

        def pk2(v, lo, hi):
            return max((abs(V.bits_f32(x)) for b in blocks[lo:hi] if b for x in b["tracks"].get(v, {}).get("bits", [])
                        if math.isfinite(V.bits_f32(x))), default=0.0)
        c.update({"v0_after": pk2(0, 3, 20), "v1_after": pk2(1, 3, 20)})
        exact = c["ok"] and c["out_mismatches"] == 0 and c["words_ok"] and c["state_mismatches"] == 0 and c["finite"]
        key = "v0.30 MONO: two notes on one block, one track" if same else "v0.30 MONO (control): two notes on one block, two tracks"
        ok = exact and (c["v0_after"] == 0.0 and c["v1_after"] > 1e-3 if same else c["v0_after"] > 1e-3 and c["v1_after"] > 1e-3)
        res[key] = c
        print(f"    smear {key}: {c}", flush=True)
        checks[f"{key}: bit-exact; " + ("one voice left (the higher)" if same else "both sounding")] = ok
    for same in (True, False):
        def hook(r, same=same):
            # voices 0, 1 (the word's low and high halves): both track 0, or tracks 0 and 1 (the runner
            # leaves the routing at zero otherwise: every voice track 0)
            m2.poke(r.state, SM.TRK_ROUTE, 0 if same else 1 << 16)
        tr = {0: dict(BLND=64, SPD=90), 1: dict(BLND=64, SPD=90)}
        rr = run_blocks(init, lambda b, tr=tr: smr_frame(sound, machines, tr, trig=(0,) if b == 1 else (1,) if b == 20 else ()),
                        34, extra_hooks={m3.DISPATCH: hook})
        c = smr_check(rr)
        blocks = rr.get("smr", [])

        def pk(v, lo, hi):
            return max((abs(V.bits_f32(x)) for b in blocks[lo:hi] if b for x in b["tracks"].get(v, {}).get("bits", [])
                        if math.isfinite(V.bits_f32(x))), default=0.0)
        c.update({"v0_before": pk(0, 10, 20), "v0_after": pk(0, 21, 34), "v1_after": pk(1, 21, 34)})
        exact = c["ok"] and c["out_mismatches"] == 0 and c["words_ok"] and c["state_mismatches"] == 0 and c["finite"]
        key = "v0.29 MONO: two voices on one track" if same else "v0.29 MONO (control): two tracks"
        if same:
            ok = exact and c["v0_before"] > 1e-3 and c["v0_after"] == 0.0 and c["v1_after"] > 1e-3 and SG.MONO
        else:
            ok = exact and c["v0_after"] > 1e-3 and c["v1_after"] > 1e-3
        res[key] = c
        print(f"    smear {key}: {c}", flush=True)
        checks[f"{key}: bit-exact; " + ("the first note gone after the second, the second sounding" if same
                                         else "both notes still sounding")] = ok
    return {"ok": all(checks.values()), "checks": checks, "numbers": res}


def step_smrnan(init, sound, machines) -> dict:
    """0.62-t22 (DN2 mk2's F97 and F98): a NaN in a SMEAR voice's kept state (its limiter) leaves nothing non-finite in the track's block, and the
    track's next note sounds; the states' marks are cleared at the stage's power-on. Controls: the state put back as it was (as before the cure):
    the next note is silent; no power-on: the marks stay"""
    from dnfw.smear import program as SPr, stage as SG           # noqa: PLC0415
    S = dsp.smear_layout()
    vm = SPr
    nan, G_MS = 0x7FC00000, S.V.G.MS - S.V.MAGIC
    g = dict(BLND=100, SPD=90, DENS=127, OVLP=40, SPRY=0)         # (grains: they pass the limiter, PLAY alone does not)
    kn = {0: g, 5: g}                          # (REVIEW-v0.62-t22 C1: the poison on track 5, so a wrong index shows; track 0 beside it stays as it was)
    BAD = 5
    at = lambda t, w=0: S.STATE + SG.STATE_BYTES * t + w         # noqa: E731

    def go(poison, back=False):
        b_now = {"b": 0}

        def hook(r):
            b = b_now["b"]
            if poison and b >= 12 and (b == 12 or (back and b <= 40)):
                m2.poke(r.state, at(BAD), vm.STATE_MAGIC)
                m2.poke(r.state, at(BAD, G_MS), nan)
            b_now["b"] += 1
        rr = run_blocks(init, lambda b: smr_frame(sound, machines, kn, trig=(0, BAD) if b in (2, 24) else ()), 40, extra_hooks={m3.DISPATCH: hook})
        blk = [[float(v) for v in x[BAD]] for x in rr["buffers"]]
        beside.append([[float(v) for v in x[0]] for x in rr["buffers"]])
        fin = all(math.isfinite(v) for x in blk for v in x)
        pk = [max((abs(v) for v in x if math.isfinite(v)), default=0.0) for x in blk]
        return rr["ok"], fin, max(pk[6:11]), min(pk[10:16]), max(pk[26:40])
    beside: list = []

    def marks(poweron):
        first = {"n": 0}

        def hook(r):
            if first["n"] == 0:
                for t in range(16):
                    m2.poke(r.state, at(t), vm.STATE_MAGIC)
                m2.poke(r.state, S.INIT, 0 if poweron else SG.INIT_MAGIC)
            first["n"] += 1
        rr = run_blocks(init, lambda b: smr_frame(sound, machines, {BAD: g}, trig=()), 6, extra_hooks={m3.DISPATCH: hook})
        return rr["ok"], sum((m2.word(rr["state"].state, at(t)) or 0) == vm.STATE_MAGIC for t in range(16) if t != BAD)
    calm, bad, old, on, off = go(False), go(True), go(True, back=True), marks(True), marks(False)
    print(f"    smrnan calm {calm}, a NaN in the state {bad}, put back each block {old}; marks left after a power-on {on}, without {off}", flush=True)
    checks = {"calm: finite, both notes sound": calm[0] and calm[1] and calm[2] > 1e-3 and calm[4] > 1e-3,
              "a NaN in the voice's state: its block is wiped (what is left is the filter's tail), every block finite, and the next note sounds": bad[0] and bad[1] and bad[2] > 1e-3 and bad[3] < 0.5 * calm[3] and bad[4] > 1e-3,
              "control (the state put back as before the cure): finite, but the next note is silent": old[0] and old[1] and old[4] == 0.0,
              "the voice beside it plays on, sample for sample": max(abs(v) for x in beside[0] for v in x) > 1e-3 and beside[1] == beside[0],
              "the stage's power-on clears all 15 other states' marks, slot 0's among them": on == (True, 0),
              "control (no power-on): the marks stay": off == (True, 15)}
    return {"ok": all(checks.values()), "checks": checks}


def step_smridle(init, sound, machines) -> dict:
    """The owner's unit, 2026-12-23: an idle project with one SMEAR track ran every block past the frame (GUARD OFF, ENTRY
    200,000, a tail of 325,000). SMEAR struck at block 1 and left alone: our part's end each block against P - TAIL, in
    each GUARD mode (SMRI_MODES), at ENTRY SMRI_E, tail SMRI_TAIL, the clock at K SMRI_K, with no note as the control."""
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    P = 666_667
    TAILP = int(os.environ.get("SMRI_TAIL", 325_000))
    nb = int(os.environ.get("SMRI_NB", 60))
    K = float(os.environ.get("SMRI_K", 1.28))
    Es = tuple(int(x) for x in os.environ.get("SMRI_E", "100000,200000").split(","))
    modes = tuple(int(x) for x in os.environ.get("SMRI_MODES", "0,2").split(","))
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia")) | set(_after_emuclk("smear"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    # his track 8, decoded from the project. DENS 0 and OVLP 106: grains seconds long, so all eight sound at once after some
    # seconds; the scene fills them with DENS 127 for SMRI_FILL blocks, then takes his knobs (a grain's rate is the block's)
    fill = int(os.environ.get("SMRI_FILL", 30))
    his = dict(BLND=64, SPD=14, DENS=0, OVLP=106, SPRY=41, PRND=50, WIN=28, LEV=100)
    cases = {"no note": (dict(BLND=64), ()), "default": ({}, (1,)),
             "GRN dense": (dict(BLND=127, DENS=127, OVLP=127), (1,)),
             "owner": (his, (1,))}
    if os.environ.get("SMRI_CASES"):
        cases = {k: v for k, v in cases.items() if k in os.environ["SMRI_CASES"].split(",")}
    tune_slot = SM.RECORDS[SM.TUNE_REC][0]
    # the clock waits on memory too (rcost's model): K x instructions + SMRI_L2 x L2 + SMRI_DDR x DDR accesses
    cL2, cDDR = float(os.environ.get("SMRI_L2", 3.8)), float(os.environ.get("SMRI_DDR", 9.5))
    counts, undo = _count_memory()
    counts["on"] = True
    out, checks = {}, {}
    for name, (kn, trigs) in cases.items():
        for mode in modes:
            for E in Es:
                b_now = {"b": 0}
                ends, ran, zero, mem = [], [], {"L2": 0, "DDR": 0, "steps": 0}, []

                def now(r):
                    return int((b_now["b"] + 1) * P + K * (getattr(r, "steps_n", 0) - zero["steps"])
                               + cL2 * (counts["L2"] - zero["L2"]) + cDDR * (counts["DDR"] - zero["DDR"])) & 0xFFFFFFFF

                def clock(r):
                    r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(now(r))

                def at_fsc(r):                           # SMEAR's stage is done: its cost word, and what it read
                    ran.append(m2.word(r.state, dsp.smear_layout().COST))
                    mem.append((counts["DDR"] - zero["DDR"], getattr(r, "steps_n", 0) - zero["steps"]))

                def at_perc(r, E=E, mode=mode):
                    if b_now["b"] > 0:
                        ends.append((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF)
                    m2.poke(r.state, G.TAIL, TAILP)
                    base = (b_now["b"] + 1) * P
                    m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
                    zero.update(L2=counts["L2"], DDR=counts["DDR"], steps=getattr(r, "steps_n", 0))
                    m2.poke(r.state, G.MARK, base & 0xFFFFFFFF)
                    m2.poke(r.state, sets, SMg.SETS_MAGIC)
                    m2.poke(r.state, sets + 4, mode)
                hooks = {dsp.PERC_SW: at_perc, dsp.FSC_SW: at_fsc}
                hooks.update({s_: clock for s_ in sites})

                def fb(b, kn=kn, trigs=trigs):
                    b_now["b"] = b
                    kb = {**kn, "DENS": 127, "OVLP": 127} if name == "owner" and b < fill else kn
                    return smr_frame(sound, machines, {0: kb}, trig=(0,) if b in trigs else (),
                                     words={tune_slot: 0x63FF} if name == "owner" else None)
                rr = run_blocks(init, fb, nb, extra_hooks=hooks)
                lim, hard = (m2.word(rr["state"].state, w) for w in (G.LIMIT, G.HARD)) if rr["ok"] else (0, 0)
                rr.pop("state", None)
                over = sum(e > P - TAILP for e in ends)
                key = f"{name}, GUARD {mode}, ENTRY {E}"
                out[key] = {"worst_end": max(ends, default=None), "last": ends[-4:], "over": over, "limit": lim, "hard": hard,
                            "smear_cost": (max(ran, default=0), ran[-6:]), "ddr_and_steps_to_walk": mem[-1:]}
                checks[f"{key}: our part ends by P - TAIL on every block"] = bool(rr["ok"] and ends and over == 0)
                print(f"    smridle {key}: {out[key]} (line {P - TAILP})", flush=True)
    undo()
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_ownprj(init, sound, machines) -> dict:
    """A probe, not gated: a project's tracks (OWN_JSON: {track: {type, words {slot: word}}}, decoded from its file) played
    together: RIFT's tracks struck at block 1 and held, the clock with memory's waits, ENTRY OWN_E, tail OWN_TAIL, GUARD
    OWN_MODES. OWN_DROP: tracks (0-based) put on FM Tone. Our part's end each block against P - TAIL."""
    import json as _j
    from dnfw.perc import guard as G
    from dnfw.sampler import machines as SMg
    trk = {int(k): v for k, v in _j.load(open(os.environ["OWN_JSON"])).items()}
    P, TAILP = 666_667, int(os.environ.get("OWN_TAIL", 230_000))
    E, nb, K = int(os.environ.get("OWN_E", 200_000)), int(os.environ.get("OWN_NB", 40)), float(os.environ.get("OWN_K", 1.0))
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia")) | set(_after_emuclk("smear"))
    sets = dsp.SMP_POOL_DDR + SMg.SETS_AREA
    samp = SM.RECORDS[SM.SAMP_REC][0]
    counts, undo = _count_memory()
    counts["on"] = True
    out, checks = {}, {}
    for drop in [tuple(int(x) for x in d.split("+") if x) for d in os.environ.get("OWN_DROP", ",7,8,0").split(",")]:
        for mode in [int(x) for x in os.environ.get("OWN_MODES", "2,0").split(",")]:
            use = {t: v for t, v in trk.items() if v["type"] and t not in drop}
            b_now, zero, ends, stages = {"b": 0}, {"L2": 0, "DDR": 0, "steps": 0}, [], []

            def now(r):
                return int((b_now["b"] + 1) * P + K * (getattr(r, "steps_n", 0) - zero["steps"])
                           + 3.8 * (counts["L2"] - zero["L2"]) + 9.5 * (counts["DDR"] - zero["DDR"])) & 0xFFFFFFFF

            def clock(r):
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(now(r))

            def mark(name):
                def h(r):
                    stages.append((b_now["b"], name, (now(r) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF))
                return h

            def at_perc(r, mode=mode):
                if b_now["b"] > 0:
                    ends.append((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK0)) & 0xFFFFFFFF)
                m2.poke(r.state, G.TAIL, TAILP)
                base = (b_now["b"] + 1) * P
                m2.poke(r.state, G.MARK0, (base - E) & 0xFFFFFFFF)
                zero.update(L2=counts["L2"], DDR=counts["DDR"], steps=getattr(r, "steps_n", 0))
                m2.poke(r.state, G.MARK, base & 0xFFFFFFFF)
                m2.poke(r.state, sets, SMg.SETS_MAGIC)
                m2.poke(r.state, sets + 4, mode)
            hooks = {dsp.PERC_SW: at_perc, dsp.SMEAR_SW: mark("smp"), dsp.FSC_SW: mark("smear"), m3.DISPATCH: _route_identity}
            hooks.update({s_: clock for s_ in sites})

            def fb(b):
                b_now["b"] = b
                f = base_frame(sound, machines, t0=use[0]["type"] if 0 in use else 0, overrides=None, trigger=False)
                for t, v in use.items():
                    if t:
                        f.header(FR.MACHINE, t, v["type"])
                    f.header(FR.NOTE, t, 0x3C00)
                    for s_, w in v["words"].items():
                        if 25 <= int(s_) <= 80:
                            f.param(t, int(s_), w)
                    if v["type"] in (SM.TYPE_OF["WERP"], SM.TYPE_OF["ONESHOT"]):
                        f.param(t, samp, 4 << 8)              # (a sample the runner's pool holds)
                    if b == 1:
                        f.trigger(t, masks=(34,))
                return f.to_bytes()
            rr = run_blocks(init, fb, nb, extra_hooks=hooks)
            lim, hard = (m2.word(rr["state"].state, w) for w in (G.LIMIT, G.HARD)) if rr["ok"] else (0, 0)
            costs = [m2.word(rr["state"].state, dsp.fsc_layout().cost + 4 * t) & G.COST_MASK for t in range(16)] if rr["ok"] and hasattr(dsp, "fsc_layout") else []
            rr.pop("state", None)
            key = f"without {[t + 1 for t in drop]}, GUARD {mode}"
            out[key] = {"worst": max(ends, default=None), "last": ends[-6:], "over": sum(e > P - TAILP for e in ends), "limit": lim, "hard": hard,
                        "stages": stages[-2:], "costs": costs}
            print(f"    ownprj {key}: {out[key]} (line {P - TAILP}, LIMIT - worst {lim - max(ends, default=0)})", flush=True)
            checks[key] = bool(rr["ok"])
    undo()
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_fixedcost(init, sound, machines) -> dict:
    """A probe (the owner's two-day order, item 3, 2026-12-23): where the walk's fixed cost goes: our part's stages with no
    voice sounding, at rcost's memory clock x FIX_K, for sixteen FM Tone tracks and for eight and twelve RIFT tracks never
    struck; and each stage's dearest routines (instructions, L2, DDR a block)."""
    from dnfw.perc import guard as G
    K = float(os.environ.get("FIX_K", 1.28))
    counts, undo = _count_memory()
    counts["on"] = True
    types = [int(x) for x in os.environ.get("FIX_TYPES", "18,22,20,26,29,25,18,22,19,22,18,22").split(",")]
    order = [("perc", dsp.PERC_SW), ("smp", dsp.SMP_SW), ("smear", dsp.SMEAR_SW), ("walk", dsp.FSC_SW), ("end", dsp.PING_SW)]
    out = {}
    for name, use in (("16 FM Tone", {}), ("8 RIFT idle", dict(enumerate(types[:8]))), ("12 RIFT idle", dict(enumerate(types)))):
        rows, cur = [], []

        def mark(n):
            return lambda r: cur.append((n, getattr(r, "steps_n", 0), counts["L2"], counts["DDR"]))
        hooks = {a: mark(n) for n, a in order}
        hooks[m3.DISPATCH] = _route_identity

        def fb(b):
            cur.clear()
            f = base_frame(sound, machines, t0=use.get(0, 0), overrides=None, trigger=False)
            for t, ty in use.items():
                if t:
                    f.header(FR.MACHINE, t, ty)
                f.header(FR.NOTE, t, 0x3C00)
            return f.to_bytes()
        hs = []
        for nb in (int(os.environ.get("FIX_N", 40)), int(os.environ.get("FIX_N", 40)) + 4):
            fx.PCHIST, counts["mhist"] = {}, {}
            try:
                rr = run_blocks(init, fb, nb, extra_hooks=hooks)
            finally:
                hs.append((fx.PCHIST, counts["mhist"]))
                fx.PCHIST, counts["mhist"] = None, None
            assert rr["ok"], rr.get("halt")
            rr.pop("state", None)
        st = {}
        for (a, i0, l0, d0), (_b, i1, l1, d1) in zip(cur, cur[1:]):
            i, l, d = i1 - i0, l1 - l0, d1 - d0
            st[a] = (i, l, d, round(K * (i + 0.95 * (4 * l + 10 * d))))
        out[name] = st
        print(f"    fixedcost {name}: {st}, in all {sum(v[3] for v in st.values()):,}", flush=True)
        pcs = {k: (v - hs[0][0].get(k, 0)) / 4 for k, v in hs[1][0].items()}
        mem = {k: (v - hs[0][1].get(k, 0)) / 4 for k, v in hs[1][1].items()}
        cost = {}
        for k, v in pcs.items():
            cost[k] = cost.get(k, 0) + v
        for (k, g), v in mem.items():
            cost[k] = cost.get(k, 0) + 0.95 * (4 if g == "L2" else 10) * v
        pathlib.Path(f"out/fixed_{name.replace(' ', '_')}.json").write_text(json.dumps({"cost": {str(k): v for k, v in cost.items()}, "stages": st}))
    undo()
    return {"ok": True, "checks": {"probe": True}, "numbers": out}


def step_mstress(init, sound, machines) -> dict:
    """RIFT v0.16: sixteen SMEAR tracks (VOC, PLAY and GRN), a note on the next track every block:
    every block returns, every buffer finite, the stage bit-exact to its program"""
    tracks = {t: dict(BLND=(t * 9) % 128, DENS=110, OVLP=110) for t in range(16)}
    nb = 24
    rr = run_blocks(init, lambda b: smr_frame(sound, machines, tracks, trig=(b % 16,) if b >= 1 else ()), nb,
                    extra_hooks={m3.DISPATCH: _route_identity})   # RIFT v0.30 (QA C1): sixteen tracks, sixteen voices
    c = smr_check(rr)
    fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
    out = {**c, "buffers_finite": fin, "instructions_per_block": rr.get("instructions", 0) // nb}
    print(f"    mstress: {out}", flush=True)
    checks = {"every block returns": bool(rr["ok"]), "every buffer finite": bool(fin),
              "the stage bit-exact to its program": c["out_mismatches"] == 0 and c["words_ok"] and c["state_mismatches"] == 0}
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_fchords(init, sound, machines, blocks=8) -> dict:
    """v0.45: several FASCIA voices at once, and FASCIA beside the other machines of ours. A:
    four FASCIA voices, a chord (the audition's CHORD, four patches), struck together; B: FASCIA
    on track 0 beside PERC (track 1), ONESHOT (track 2) and a Monomachine voice (track 3), all
    struck on block 1. Every FASCIA voice bit-exact to its model and to live.py; PERC (and the
    Monomachine voice) to PERC's model; ONESHOT to the sample machines'."""
    from dnfw.mnm import machines as MMx         # noqa: PLC0415
    pats = fsc_audition()
    names = ["07_glass_bowl", "03_vibraphone", "10_steel_pan", "20_snare_wires"]
    chord = [(60, 0.9), (64, 0.9), (67, 0.9), (71, 0.9)]
    tracks = {t: (pats[names[t]][0], chord[t][0], chord[t][1]) for t in range(4)}
    n = blocks + 2
    ra = run_blocks(init, lambda b: fsc_frame(sound, machines, tracks, trig=tuple(range(4)) if b == 1 else ()), n)
    a_ok, a_n = ra["ok"], {}
    for t in range(4):
        want = fsc_live(tracks[t][0], {1: chord[t]}, n, t)
        lb, dmax = fsc_vs_live(ra, t, want)
        a_n[t] = {"patch": names[t], "live_blocks_differing": lb, "max_abs_diff": dmax}
        a_ok = a_ok and lb == 0
    ea = fsc_exact(ra)
    a_ok = a_ok and ea[1:] == (0, 0) and ea[0] == 4 * n
    from dnfw.perc import program as PP          # noqa: PLC0415
    if PP.RIFT:   # RIFT: no PERC or Monomachine; FASCIA beside ONESHOT and a second FASCIA voice
        others = {2: (SM.TYPE_OF["ONESHOT"], smp_words({SM.SAMP_REC: 4}))}
    else:
        sid = MMx.NAMES.index("SID 6581")
        others = {1: (5, perc_words(0)), 2: (SM.TYPE_OF["ONESHOT"], smp_words({SM.SAMP_REC: 4})),
                  3: (MMx.TYPES[sid], mnm_words(sid))}
    pan = pats["13_tabla"][0]
    ftr = {0: (pan, 48, 1.0), **({3: (pats["07_glass_bowl"][0], 67, 0.8)} if PP.RIFT else {})}
    rb = run_blocks(init, lambda b: fsc_frame(sound, machines, ftr, trig=(0, 1, 2, 3) if b == 1 else (),
                                              others=others), n)
    want = fsc_live(pan, {1: (48, 1.0)}, n, 0)
    lb, dmax = fsc_vs_live(rb, 0, want)
    eb = fsc_exact(rb)
    if PP.RIFT:
        lb3, dmax3 = fsc_vs_live(rb, 3, fsc_live(ftr[3][0], {1: (67, 0.8)}, n, 3))
        se = smp_exact(rb)
        heard2 = V.peak([x for blk in rb.get("smp", [])[2:] if 2 in blk for x in blk[2]["out"]]) if rb["ok"] else 0.0
        checks = {
            "A: four FASCIA voices at once (a chord): every block returns, each bit-exact to its model and live.py": a_ok,
            "B (RIFT): two FASCIA voices beside ONESHOT: both FASCIA bit-exact to their model and live.py":
                rb["ok"] and eb[1:] == (0, 0) and eb[0] == 2 * n and lb == 0 and lb3 == 0,
            "B (RIFT): ONESHOT bit-exact to the sample machines' model, and heard": se[1:] == (0, 0) and heard2 > 1e-4,
        }
        return {"ok": all(checks.values()), "checks": checks,
                "numbers": {"A": {"voices": a_n, "exact": ea},
                            "B": {"fascia": {0: {"live_blocks_differing": lb, "max_abs_diff": dmax},
                                             3: {"live_blocks_differing": lb3, "max_abs_diff": dmax3}},
                                  "exact": eb, "smp_exact": se, "peak_ONESHOT": heard2}}}
    pe = perc_exact(rb)
    se = smp_exact(rb)
    # what each machine left in its slot at its program's tail (PERC's for 1 and 3, the sample
    # machines' for 2), as the chords steps hear them (the end-of-block buffers are the stock's)
    def _heard(key, t):
        return V.peak([x for blk in rb.get(key, [])[2:] if t in blk for x in blk[t]["out"]]) if rb["ok"] else 0.0
    peaks = {1: _heard("perc", 1), 2: _heard("smp", 2), 3: _heard("perc", 3)}
    others_heard = rb["ok"] and all(peaks[t] > 1e-4 for t in (1, 2, 3))
    checks = {
        "A: four FASCIA voices at once (a chord): every block returns, each bit-exact to its model and live.py": a_ok,
        "B: FASCIA beside PERC, ONESHOT and a Monomachine voice: FASCIA bit-exact to its model and live.py":
            rb["ok"] and eb[1:] == (0, 0) and eb[0] == n and lb == 0,
        "B: PERC and the Monomachine voice bit-exact to PERC's model, ONESHOT to the sample machines', all heard":
            pe[1:] == (0, 0) and se[1:] == (0, 0) and others_heard,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"A": {"voices": a_n, "exact": ea}, "B": {"fascia": {"live_blocks_differing": lb, "max_abs_diff": dmax},
                                                                "exact": eb, "perc_exact": pe, "smp_exact": se,
                                                                "peaks_PERC_ONESHOT_MnM": peaks}}}


def step_fgarbage(init, sound, machines) -> dict:
    """v0.45: FASCIA started on garbage: its sixteen voices' state (both L2 rooms), its block's
    scratch (L1) and its bookkeeping (the guard's costs, strikes, steals) filled with NaN
    (0xFFFFFFFF) or random words before the first block. FASCIA on tracks 0..3 (four patches,
    struck on block 2, a second note on block 4), the other twelve tracks FASCIA unstruck. Every
    block must return, every FASCIA buffer be finite (and within the knee), and from the strike on
    each voice bit-exact to its model (which reads the same memory at FASCIA's entry)."""
    import random as _r
    import numpy as np                           # noqa: PLC0415
    fills = {"nan": lambda k: 0xFFFFFFFF, "random": (lambda g: lambda k: g.getrandbits(32))(_r.Random(18))}
    spans = [(FSC_L.state, 8 * FSP.STRIDE), (FSC_L.state2, 8 * FSP.STRIDE),
             (FSC_L.scratch, FSC_L.scratch_end - FSC_L.scratch), (FSC_L.cost, 0x40), (FSC_L.strikes, 0x80)]
    pats = fsc_audition()
    names = ["01_tubular_bell", "23_bowed_string_resin", "29_water_droplet_vibe", "15_tzfm_clank"]
    res, bad = {}, []
    for fname, fill in fills.items():
        done = {"n": 0}

        def poke(r, fill=fill, done=done):
            if done["n"]:
                return
            done["n"] = 1
            for a, n in spans:
                for k in range(0, n, 4):
                    m2.poke(r.state, a + k, fill(k))
        tracks = {t: (pats[names[t]][0] if t < 4 else {}, 60 + t, 0.9) for t in range(16)}
        rr = run_blocks(init, lambda b: fsc_frame(sound, machines, tracks,
                                                  trig=tuple(range(4)) if b in (2, 4) else ()), 8,
                        extra_hooks={dsp.PERC_SW: poke})
        fin = rr["ok"] and all(blk is not None and all(math.isfinite(x) and abs(x) <= 0.7 for x in blk)
                               for t in range(16) for blk in [[V.bits_f32(w) for w in (b_ or [])] for b_ in fsc_bits(rr, t)])
        exact = rr["ok"] and all(v["out_mismatches"] == 0 and v["state_mismatches"] == 0
                                 for blk in rr["fsc"][2:] for t, v in blk.items() if t < 4)
        res[fname] = {"ok": rr["ok"] and fin and exact, "finite": fin, "exact_from_strike": exact,
                      "halt": rr.get("halt")}
        if not res[fname]["ok"]:
            bad.append(fname)
        print(f"    fgarbage {fname}: {res[fname]}", flush=True)
    checks = {"FASCIA on NaN or random voice state, scratch and bookkeeping: every block returns, every "
              "buffer finite, each struck voice bit-exact to its model from its strike": not bad}
    return {"ok": not bad, "checks": checks, "numbers": res}


def step_fsilence(init, sound, machines) -> dict:
    """v0.45: FASCIA on all sixteen tracks, no trig: every buffer zeros every block, and FASCIA's
    whole loop costs little (instructions from its entry to its tail, a block)"""
    ins = {"sum": 0, "n": 0}

    def at_in(r):
        ins["a"] = r.steps_n

    def at_out(r):
        if "a" in ins:
            ins["sum"] += r.steps_n - ins.pop("a")
            ins["n"] += 1
    tracks = {t: ({}, 60, 1.0) for t in range(16)}
    rr = run_blocks(init, lambda b: fsc_frame(sound, machines, tracks), 6,
                    extra_hooks={dsp.FSC_SW: at_in, dsp.PING_SW: at_out})
    zeros = rr["ok"] and all(not any(b_ or [1]) for t in range(16) for b_ in fsc_bits(rr, t))
    per = ins["sum"] // max(ins["n"], 1)
    checks = {"sixteen untriggered FASCIA tracks: every buffer zeros, every block": zeros,
              "and the whole FASCIA loop costs under 16,000 instructions a block (1,000 a slot)": per < 16_000}
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"instructions_per_block": per, "exact": fsc_exact(rr)}}


def step_fcost(init, sound, machines) -> dict:
    """v0.45: what a FASCIA voice costs, per audition patch, one voice sounding: instructions of
    FASCIA's loop a block (entry to tail, less the silent loop's), and its L2 and DDR accesses:
    the strike's block, the attack (the exciters running) and the ring. -> typical (median) and
    worst; and how many voices fit in the guard's 0.6 of a frame at K = 1 and K = 3"""
    import statistics as _st
    counts, undo = _count_memory()
    rows = {}

    def measure(name, panel, note, vel, n=10):
        per = []

        def at_in(r):
            per.append([r.steps_n, None, counts["L2"], counts["DDR"]])
            counts["on"] = True

        def at_out(r):
            if per and per[-1][1] is None:
                per[-1][1] = r.steps_n
                per[-1][2] = counts["L2"] - per[-1][2]
                per[-1][3] = counts["DDR"] - per[-1][3]
            counts["on"] = False
        rr = run_blocks(init, lambda b: fsc_frame(sound, machines, {0: (panel, note, vel)}, trig=(0,) if b == 1 else ()),
                        n, extra_hooks={dsp.FSC_SW: at_in, dsp.PING_SW: at_out})
        cost = [(b - a, l2, ddr) for a, b, l2, ddr in per if b is not None]
        return rr["ok"], cost
    try:
        ok0, base = measure("(nothing)", {}, 60, 1.0, 4)
        b0 = min(c[0] for c in base) if base else 0
        for name, (panel, evs, secs, trem) in fsc_audition().items():
            ok, cost = measure(name, panel, evs[0][1], evs[0][2])
            ins = [c[0] - b0 for c in cost]
            rows[name] = {"ok": ok, "strike": ins[1] if len(ins) > 1 else None,
                          "attack": max(ins[2:6]) if len(ins) > 5 else None,
                          "ring": ins[-1] if ins else None,
                          "L2_ring": cost[-1][1] if cost else None, "DDR_ring": cost[-1][2] if cost else None}
            print(f"    fcost {name}: {rows[name]}", flush=True)
    finally:
        undo()
    ok = all(r["ok"] for r in rows.values())
    vals = [r for r in rows.values() if r["ok"] and r["ring"] is not None]
    typical = {k: int(_st.median(r[k] for r in vals)) for k in ("strike", "attack", "ring")} if vals else {}
    worst = {k: max(r[k] for r in vals) for k in ("strike", "attack", "ring")} if vals else {}
    P = 666_667
    fit = {f"K{K}": {k: int(0.6 * P // (K * max(v, 1))) for k, v in (("typical_ring", typical.get("ring", 1)),
                                                                     ("typical_attack", typical.get("attack", 1)),
                                                                     ("worst_attack", worst.get("attack", 1)))}
           for K in (1, 3)}
    return {"ok": ok, "checks": {"every audition patch measured (every block returned)": ok},
            "numbers": {"per_patch": rows, "typical": typical, "worst": worst, "voices_in_0.6P": fit}}


def step_fkeep(init, sound, machines, K: float = 1.0) -> dict:
    """RIFT v0.11 (a tester's report, 2026-11-19): two FASCIA notes struck and held (no note-off);
    then a melody, a note a block on the next track, each block's note-off ending the one
    before (its tail rings on), the clock moved as fstress's so time runs short. The held
    voices must be rendered before the melody's released tails, so they keep sounding to the
    end; the newest melody note must sound too. Also REUSE: one track re-struck and released
    over and over beside two held."""
    from dnfw.perc import guard as G
    P = 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    pats = fsc_audition()
    panel = pats["20_snare_wires"][0]
    if not FSM.FASCIA_V1:                        # FASCIA 2 leaves none of these out, and they ring out: its heaviest, held by
        K, panel = 3.0 * K, f2_heavy()           # its FDBK, on a slower clock
    out = {}
    # 2026-12-16 (fascia-lean: a FASCIA voice at about half its former cost): REUSE's three held voices and a re-strike no
    # longer run short of time at K 1; the scene is run again at K 2, then 3, until they do, so the keep rule is still
    # tested under pressure (the K used is reported)
    runs = [("melody", K), ("reuse", K), ("reuse", 1.25 * K), ("reuse", 1.5 * K), ("reuse", 1.75 * K)]
    for label, K in runs:
        if label == "reuse" and "reuse" in out and out["reuse"]["skips"]:
            continue
        b_now = {"b": 0}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int(base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})
        tracks = {t: (panel, 48 + (t * 5) % 24, 0.9) for t in range(16)}
        nb = 24

        def fb(b, tracks=tracks, label=label):
            b_now["b"] = b
            if b == 0:
                return fsc_frame(sound, machines, tracks, trig=(0, 1) if label == "melody" else (0, 1, 2))
            if label == "melody":
                t = 2 + (b - 1) % 14
                prev = 2 + (b - 2) % 14 if b > 1 else None
                return fsc_frame(sound, machines, tracks, trig=(t,), offs=() if prev is None else (prev,))
            # reuse: three held; track 2 released on odd blocks, struck again on even ones
            return fsc_frame(sound, machines, tracks, trig=() if b % 2 else (2,), offs=(2,) if b % 2 else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        st = rr.get("state")
        skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
        rr.pop("state", None)

        def heard(b, t):
            blk = rr["fsc"][b] if b < len(rr["fsc"]) else {}
            return t in blk and V.peak(blk[t]["out"]) > 1e-4
        last = range(nb - 6, nb)
        held = all(heard(b, t) for b in last for t in (0, 1))
        print("    fkeep " + label + " heard: " + " ".join("".join("x" if heard(b, t) else "." for t in range(6)) for b in range(nb)), flush=True)
        if label == "melody":
            newest = sum(heard(b, 2 + (b - 1) % 14) for b in range(2, nb)) / (nb - 2)
        else:
            newest = sum(heard(b, 2) for b in range(2, nb, 2)) / len(range(2, nb, 2))
        fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        out[label] = {"ok": rr["ok"], "skips": skips, "held_to_the_end": held, "newest_heard": round(newest, 3),
                      "finite": fin, "K": K}
        print(f"    fkeep {label}: {out[label]}", flush=True)
    checks = {
        "every block returns": all(o["ok"] for o in out.values()),
        "time ran short (voices left out)": all(o["skips"] for o in out.values()),
        "the two held notes sound to the end (melody)": out["melody"]["held_to_the_end"],
        "the two held notes sound to the end (REUSE re-strikes)": out["reuse"]["held_to_the_end"],
        "the newest note heard in most blocks": all(o["newest_heard"] >= 0.8 for o in out.values()),
        "every buffer finite": all(o["finite"] for o in out.values()),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_gstress(init, sound, machines) -> dict:
    """RIFT v0.29 (QA's reviews of v0.27 and v0.28, C1 / C2 / addendum B1: the guard's floors had no case that fails
    if they are wrong): sixteen ONESHOT tracks, all struck together every fourth block while the last notes still
    ring (a retrigger renders twice: the old note's fade, then the new), the clock made to move as fstress's (every
    read of EMUCLK gets the block's start plus K x the instructions so far). Every block returns, our voices done by
    0.8 of the frame (the limit holds with the new floors), every buffer finite, most tracks heard between the
    downbeats"""
    from dnfw.perc import guard as G
    K, P = 3, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia")) | set(_after_emuclk("smear"))
    ONE = SM.TYPE_OF["ONESHOT"]
    b_now = {"b": 0}

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    def at_perc(r):
        base = (b_now["b"] + 1) * P
        m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})
    nb = 18

    def fb(b):
        b_now["b"] = b
        f = base_frame(sound, machines, t0=ONE, overrides=smp_words(), others={t: ONE for t in range(1, 16)},
                       trigger=b % 4 == 1, trigger_others=True)
        for t in range(1, 16):
            for slot, w in smp_words().items():
                f.param(t, slot, w)
        return f.to_bytes()
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    st = rr.get("state")
    skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
    end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
    mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
    rr.pop("state", None)
    fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
    heard = []
    for b in range(2, nb):
        blk = rr["smp"][b] if b < len(rr["smp"]) else {}
        heard.append(sum(1 for t in range(16) if t in blk and V.peak(blk[t]["out"]) > 1e-4))
    out = {"ok": rr["ok"], "skips": skips, "finite": fin, "heard_per_block": heard,
           "our_end_over_P": round(((end - mark0) & 0xFFFFFFFF) / P, 3) if end is not None else None,
           "instructions_per_block": rr.get("instructions", 0) // nb}
    print(f"    gstress: {out}", flush=True)
    checks = {
        "every block returns": out["ok"],
        "our voices done by 0.8 of the frame (the guard's limit holds with the new floors)":
            out["our_end_over_P"] is not None and out["our_end_over_P"] <= 0.8,
        "every buffer finite": fin,
        "between the downbeats, at least six of the sixteen tracks heard (the clock at three times the instructions)": bool(heard) and sorted(heard)[len(heard) // 2] >= 6,   # (v0.29: 8 of 16 at K = 3, three times the instructions)
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_guardmark(init, sound, machines) -> dict:
    """RIFT v0.34 (the v0.32 release review's B2, B4 and C1): the guard's CPU mark and steal, each with a
    control, the clock made to move as fstress does.
    MARK: sixteen FASCIA notes struck together from silence at MARK_K times the instructions: every slot left
    out on that block is in SKIPMASK (a new note left out is lost whole: the mark must show it); the control,
    the same sixteen tracks never struck, sets no bit (idle slots never light it).
    STEAL: one held FASCIA note, then every block made to run out of time (the clock a frame on): after
    STEAL_AT left-out blocks in a row it is stolen, so it stays silent once the clock is back, until its next
    note sounds again; the control, the same note left out on every other block for as many blocks, is never
    stolen (strikes count in a row) and is heard when the clock is back."""
    from dnfw.perc import guard as G
    K, P = 3, 666_667
    # 2026-12-28 (0.62-t19): sixteen FASCIA notes at three times the instructions all fit now, so MARK had no note left out to look at
    MARK_K = int(os.environ.get("GM_MARK_K", "6"))
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia")) | set(_after_emuclk("smear"))
    pats = fsc_audition()
    out = {}

    def hooks_for(b_now, late, K=K):
        def clock(r):
            base = (b_now["b"] + 1) * P + (P if late(b_now["b"]) else 0)
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        h = {dsp.PERC_SW: at_perc}
        h.update({s_: clock for s_ in sites})
        return h
    # 2026-12-28 (guard.SILT_RESTS): a sounding SILT note left out on four blocks of five comes back once the frame has room (its rest is REST_HOLD
    # blocks) and stays; the control: a JUNCTION hit in the same frames is over (STEAL_SHORT)
    from dnfw.silt import bench as SBq           # noqa: PLC0415
    from dnfw.junction import bench as DBq       # noqa: PLC0415
    rn = 30                                      # the strike: past a first note's wait for its lines
    crowd = (rn + 8, rn + 9, rn + 11, rn + 12)
    for label, mkf in () if os.environ.get("GM_RESTS") == "2" else (("silt rests", lambda tr: sl_frame(sound, machines, {0: (SBq.panel_knobs(), 55.0, 110)}, trig=tr)),
                       ("junction is over", lambda tr: dd_frame(sound, machines, {0: (DBq.panel_knobs("CYMBAL"), 55.0)}, trig=tr))):
        b_now = {"b": 0}
        nb = rn + 13 + 2 * G.REST_HOLD + 8

        def fb(b, mkf=mkf):
            b_now["b"] = b
            return mkf((0,) if b == rn else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks_for(b_now, lambda b: b in crowd))
        heard = [bool(rr["ok"] and b < len(rr["fsc"]) and 0 in rr["fsc"][b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-6) for b in range(nb)]
        rr.pop("state", None)
        out[label] = {"ok": rr["ok"], "struck_heard": heard[rn + 7], "blocks_heard_after": sum(heard[rn + 13:]), "last_eight": all(heard[-8:])}
        print(f"    guardmark {label}: {out[label]}  {''.join('x' if h else '.' for h in heard[rn - 2:])}", flush=True)
    # 2026-12-28 (F158, guard.REST_SILENT): a held SILT note in a frame with half the room it needs is tried after each rest and not heard; heard again
    # once the frame has room. The extra time is set from the note's own words on a calm run, so the scene keeps its shape when SILT's cost moves
    b_now, seen, extra = {"b": 0}, {}, {"at": rn + 8, "to": rn + 8 + 2 * 48 + 4, "E": 0}
    nb = extra["to"] + G.REST_HOLD + 16
    base_h = hooks_for(b_now, lambda b: False)

    def late_e():
        return extra["E"] if extra["at"] <= b_now["b"] < extra["to"] else 0

    def moved(h):
        def f(r):
            h(r)
            if h is base_h[dsp.PERC_SW]:
                m2.poke(r.state, G.MARK, ((m2.word(r.state, G.MARK) or 0) + late_e()) & 0xFFFFFFFF)
            else:
                v = r.state.uregs[fx.UREG_CODES["R8"]]
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((v.value + late_e()) & 0xFFFFFFFF)
        return f

    def fbr(b):
        b_now["b"] = b
        return sl_frame(sound, machines, {0: (SBq.panel_knobs(), 55.0, 110)}, trig=(0,) if b == rn else ())
    calm = run_blocks(init, fbr, rn + 8, extra_hooks={k_: moved(h_) for k_, h_ in base_h.items()})
    w_ = lambda a: m2.word(calm["state"].state, a) or 0      # noqa: E731
    began = (w_(G.START) - w_(G.MARK0)) & 0xFFFFFFFF
    whole = w_(FSC_L.cost + G.WHOLE_OFF) & G.COST_MASK
    line = max(w_(G.HARD), w_(G.LIMIT))
    extra["E"] = line - began - whole * 3 // 4     # (F162: 3/4 of the note fits. At half, a rested voice is never tried, and the case said nothing of REST_SILENT)
    calm.pop("state", None)
    rr = run_blocks(init, fbr, nb, extra_hooks={k_: moved(h_) for k_, h_ in base_h.items()})
    ran = [bool(rr["ok"] and b < len(rr["fsc"]) and 0 in rr["fsc"][b]) for b in range(nb)]
    heard = [ran[b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-6 for b in range(nb)]
    rr.pop("state", None)
    out["almost fits"] = {"ok": rr["ok"], "whole": whole, "line": line, "began": began, "E": extra["E"],
                          "heard_before": all(heard[rn + 4:extra["at"]]), "heard_crowded": sum(heard[extra["at"] + 3:extra["to"]]),
                          "heard_after": all(heard[-8:])}
    print(f"    guardmark almost fits: {out['almost fits']}  {''.join('x' if h else '.' for h in heard[rn - 2:])}", flush=True)
    if os.environ.get("GM_RESTS"):               # (this scene alone, for a look)
        return {"ok": True, "checks": {"probe": True}, "numbers": {}}
    panel = pats["20_snare_wires"][0]
    tracks = {t: (panel, 48 + (t * 5) % 24, 0.9) for t in range(16)}
    for label, struck in (("mark", True), ("mark control", False)):
        b_now = {"b": 0}

        def fb(b, struck=struck):
            b_now["b"] = b
            return fsc_frame(sound, machines, tracks, trig=tuple(range(16)) if struck and b == 2 else ())
        rr = run_blocks(init, fb, 3, extra_hooks=hooks_for(b_now, lambda b: False, K=MARK_K))
        st = rr.get("state")
        mask = m2.word(st.state, G.SKIPMASK) if rr["ok"] else None
        rr.pop("state", None)
        blk = rr["fsc"][2] if rr["ok"] and len(rr["fsc"]) > 2 else {}
        left = [t for t in range(16) if not (t in blk and V.peak(blk[t]["out"]) > 1e-6)]
        out[label] = {"ok": rr["ok"], "skipmask": mask, "left_out_on_the_strike": left}
        print(f"    guardmark {label}: {out[label]}", flush=True)
    if os.environ.get("GM_MARK_ONLY"):           # (for a look)
        return {"ok": True, "checks": {"probe": True}, "numbers": {}}
    if os.environ.get("GM_PROBE"):               # fresh-eyes: the MARK scene on for 8 blocks, slots 0..3 a block
        b_now = {"b": 0}

        def fbp(b):
            b_now["b"] = b
            return fsc_frame(sound, machines, tracks, trig=tuple(range(16)) if b == 2 else ())
        st_ = init
        ever = set()
        for b in range(int(os.environ.get("GM_N", "8"))):
            rr = run_blocks(st_, lambda _b, b=b: fbp(b), 1, extra_hooks=hooks_for(b_now, lambda b: False))
            st_ = rr["state"]
            blk = rr["fsc"][0] if rr.get("fsc") else {}
            pk = [round(V.peak(blk[t]["out"]), 4) if t in blk else None for t in range(4)]
            w = {n: m2.word(st_.state, a) for n, a in (("SKIPMASK", G.SKIPMASK), ("KILLS", G.KILLS), ("KEPT", G.KEPT), ("DROPS", G.DROPS), ("SKIPS", G.SKIPS))}
            heard = [t for t in range(16) if t in blk and V.peak(blk[t]["out"]) > 1e-6]
            ever |= set(heard)
            print(f"    gmprobe block {b}: peaks t0..3 {pk}; heard {heard}; {w}", flush=True)
        print(f"    gmprobe: slots ever heard {sorted(ever)}; never {[t for t in range(16) if t not in ever]}", flush=True)
        return {"ok": True, "checks": {"probe": True}, "numbers": {}}
    bell = {0: (pats["01_tubular_bell"][0], 60, 1.0)}
    steal_n = 70                                 # (v0.52: STEAL_AT is 1 << 30, no steal on the walk: past v0.51's 64)
    for label, late in (("steal", lambda b: 3 <= b < 3 + steal_n),
                        ("steal control", lambda b: 3 <= b < 3 + 2 * steal_n and b % 2 == 1)):
        b_now = {"b": 0}
        span = 2 * steal_n if label == "steal control" else steal_n
        back, renote = 3 + span + 2, 3 + span + 8
        nb = renote + 4

        def fb(b, renote=renote):
            b_now["b"] = b
            return fsc_frame(sound, machines, bell, trig=(0,) if b in (1, renote) else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks_for(b_now, late))
        heard = [bool(rr["ok"] and b < len(rr["fsc"]) and 0 in rr["fsc"][b] and V.peak(rr["fsc"][b][0]["out"]) > 1e-6)
                 for b in range(nb)]
        rr.pop("state", None)
        out[label] = {"ok": rr["ok"], "heard_before": heard[2], "heard_when_back": any(heard[back:renote]),
                      "heard_after_the_next_note": any(heard[renote:])}
        print(f"    guardmark {label}: {out[label]}", flush=True)
    # RIFT v0.36 (the v0.32 review's B2): a note left out on its struck block is kept (KEPT) and starts on the
    # next block, the same sound one block late; the control, the same note on time, keeps nothing
    def one(label, strike, late_b, nb):
        b_now = {"b": 0}

        def fb(b):
            b_now["b"] = b
            return fsc_frame(sound, machines, bell, trig=(0,) if b == strike else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks_for(b_now, lambda b: b in late_b if isinstance(late_b, tuple) else b == late_b))
        st = rr.get("state")
        kept = m2.word(st.state, G.KEPT) if rr["ok"] and st is not None else None
        if rr["ok"] and st is not None:                                     # (was its note LIGHT: 0.62-t15)
            light[label] = m2.word(st.state, dsp.FSC_STATE_L2 + 4 * F2_LIGHT_AT)
        drops[label] = m2.word(st.state, G.DROPS) if rr["ok"] and st is not None and hasattr(G, "DROPS") else None
        rr.pop("state", None)
        outs = [rr["fsc"][b][0]["out"] if rr["ok"] and b < len(rr["fsc"]) and 0 in rr["fsc"][b] else None
                for b in range(nb)]
        return rr["ok"], kept, outs
    drops, light = {}, {}
    ok1, kept1, _ = one("kept after the strike", 1, 1, 2)
    ok2, kept2, late_o = one("kept, started", 1, 1, 3)
    # the reference is struck on that block after the same late frame (0.62-t15): with room it is a full note, and the kept one, whose last frame
    # ran out, is rightly LIGHT (guard.if_crowded). "on time, with room" is that full note: the two must differ, or the row says nothing of LIGHT
    ok3, kept3, ref_o = one("on time", 2, 1, 3)
    okr, _, room_o = one("on time, with room", 2, -1, 3)
    okc, keptc, _ = one("control", 1, -1, 2)
    # (the v0.33 re-cut's R-B2: kept once only: left out on its struck block and on the next, the note is not kept again)
    ok4, kept4, _ = one("left out twice", 1, (1, 2), 3)
    # RIFT v0.43 (v0.42's review, G-B1): kept again up to KEEP_MAX blocks in a row (left out twice: still kept), and
    # no further: left out KEEP_MAX + 1 times in a row, nothing is kept after
    ok5, kept5, late5 = one("left out KEEP_MAX times, then heard", 1, tuple(range(1, 1 + G.KEEP_MAX)), 2 + G.KEEP_MAX)
    ok6, kept6, _ = one("left out KEEP_MAX + 1 times", 1, tuple(range(1, 2 + G.KEEP_MAX)), 2 + G.KEEP_MAX)
    # RIFT v0.34 (the v0.33 re-cut review's R-B3): SMEAR's own leave-out keeps the note too, once
    def smr_one(late_b, nb):
        b_now = {"b": 0}

        def fb(b):
            b_now["b"] = b
            return smr_frame(sound, machines, {0: dict(BLND=64)}, trig=(0,) if b == 1 else ())
        rr = run_blocks(init, fb, nb, extra_hooks=hooks_for(b_now, lambda b: b in late_b))
        st = rr.get("state")
        kept = m2.word(st.state, G.KEPT) if rr["ok"] and st is not None else None
        rr.pop("state", None)
        heard = [bool(rr["ok"] and b < len(rr["smr"]) and rr["smr"][b]
                      and any(x & 0x7FFFFFFF for x in rr["smr"][b]["tracks"].get(0, {}).get("bits", []))) for b in range(nb)]
        return rr["ok"], kept, heard
    oks1, smr_kept1, _ = smr_one((1,), 2)
    oks2, smr_kept2, smr_heard = smr_one((1,), 4)
    out["smear kept"] = {"ok": oks1 and oks2, "kept_after_strike": smr_kept1, "kept_after_next": smr_kept2,
                         "heard": smr_heard}
    print(f"    guardmark smear kept: {out['smear kept']}", flush=True)
    late_heard = [o is not None and V.peak(o) > 1e-6 for o in late_o]
    same = bool(late_o[2] is not None and ref_o[2] is not None and list(late_o[2]) == list(ref_o[2]))
    out["kept"] = {"ok": ok1 and ok2 and ok3 and okc and ok4 and ok5 and ok6, "kept_after_twice": kept4,
                   "kept_max_heard": [o is not None and V.peak(o) > 1e-6 for o in late5], "kept_after_max_plus_one": kept6, "kept_after_strike": kept1, "kept_after_next": kept2,
                   "kept_control": keptc, "heard": late_heard, "same_as_on_time": same, "drops": drops, "light": light,
                   "same_as_with_room": bool(okr and room_o[2] is not None and list(late_o[2] or []) == list(room_o[2]))}
    print(f"    guardmark kept: {out['kept']}", flush=True)
    m, mc, s_, sc = out["mark"], out["mark control"], out["steal"], out["steal control"]
    checks = {
        "every block returns": all(o["ok"] for o in out.values()),
        "MARK: SKIPMASK is exactly the slots left out on the strike block (none that sounded), and some were": bool(
            m["skipmask"] is not None and m["left_out_on_the_strike"]
            and m["skipmask"] == sum(1 << t for t in m["left_out_on_the_strike"])),
        "MARK control: idle slots never struck set no bit": mc["skipmask"] == 0,
        "a held SILT note that almost fits is not heard in pieces (F158), and is heard to the end once the frame has room": bool(
            out["almost fits"]["heard_before"] and not out["almost fits"]["heard_crowded"] and out["almost fits"]["heard_after"]),
        # v0.52 (Q-R-12: a held note stolen at 64 was the reporters' silence): guard.STEAL_AT 1 << 30, so a held note left
        # out 70 blocks in a row keeps its note and is heard when time is back (v0.36..v0.51: stolen at 64, silent)
        "STEAL (v0.52: none): left out 70 blocks in a row, the held note is kept (heard when time is back), the next note sounds":
            bool(s_["heard_before"] and s_["heard_when_back"] and s_["heard_after_the_next_note"]),
        "STEAL control: left out on every other block as long, never stolen (heard when time is back)":
            bool(sc["heard_before"] and sc["heard_when_back"]),
        "SILT (2026-12-28): a sounding note left out on four blocks of five is back within two rests and stays; the control, a JUNCTION hit, is over":
            bool(out["silt rests"]["struck_heard"] and out["silt rests"]["last_eight"] and out["junction is over"]["struck_heard"]
                 and not out["junction is over"]["blocks_heard_after"]),
        "KEPT: a note left out on its struck block is kept (bit set), starts on the next (heard, the bit cleared), "
        "the same sound as the note struck on that block after the same late frame": bool(out["kept"]["kept_after_strike"] == 1
            and out["kept"]["kept_after_next"] == 0 and not out["kept"]["heard"][1] and out["kept"]["heard"][2]
            and out["kept"]["same_as_on_time"]),
        "KEPT and LIGHT (0.62-t15): started after a frame that ran out it is LIGHT, as the reference is; with room the note is full": bool(
            light.get("kept, started") and light.get("on time") and light.get("on time, with room") == 0),
        "KEPT control: the same note on time keeps nothing": out["kept"]["kept_control"] == 0,
        "KEPT again (v0.43, G-B1): left out on its struck block and the next, still kept": bool((out["kept"]["kept_after_twice"] or 0) & 1),
        "KEPT up to KEEP_MAX blocks: left out KEEP_MAX times in a row, the note is heard on the block after":
            bool(out["kept"]["kept_max_heard"]) and out["kept"]["kept_max_heard"][1 + G.KEEP_MAX],
        "KEPT no further: left out KEEP_MAX + 1 times in a row, nothing is kept after": (out["kept"]["kept_after_max_plus_one"] or 0) & 1 == 0,
        # stabilization (the Stability Auditor's F4): the note lost after KEEP_MAX + 1 is counted (DROPS, the FUNC line's DROP)
        "DROPS (F4): the note lost after KEEP_MAX + 1 counted once; kept KEEP_MAX times and heard, none counted":
            not hasattr(G, "DROPS") or (drops.get("left out KEEP_MAX + 1 times") == 1
                                        and drops.get("left out KEEP_MAX times, then heard") == 0 and drops.get("control") == 0),
        "SMEAR KEPT (R-B3): its note left out on its struck block is kept, then heard": bool(
            out["smear kept"]["kept_after_strike"] == 1 and out["smear kept"]["kept_after_next"] == 0
            and not out["smear kept"]["heard"][1] and any(out["smear kept"]["heard"][2:])),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


from dnfw.fascia2 import program as _F2P, slot as _F2S       # noqa: E402  (2026-12-21)
F2_LIGHT_AT = _F2S.HOME + _F2P.STATE.index("light")


def f2_frame(sound, machines, tracks, trig) -> bytes:
    """2026-12-21: a frame of FASCIA 2 (dnfw.fascia2) on TRACKS {t: (panel, note, velocity)}, struck on TRIG"""
    from dnfw.fascia import bench as FB
    from dnfw.fascia2 import bench as B2, machines as F2M
    f = base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
    for t, (k, note, vel) in tracks.items():
        f.header(FR.MACHINE, t, FSM.TYPE)
        for c, w in B2.words(k).items():
            f.param(t, F2M.SLOTS[c][1], w)
        f.header(FR.NOTE, t, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, t, FB.vel_word(vel))
    for t in trig:
        f.trigger(t)
    return f.to_bytes()


F2_COLOURS = dict(COUP=60, FDBK=60, BUZZ=60, CLIK=70, TREM=50, FOLD=40, LPG=60, CHAR=50, VARY=60, BEND=50, WATR=70, DUST=40, AIR=40)


def f2_heavy() -> dict:
    """FASCIA 2's costliest panel that goes on sounding: COUPLED, every colour, FDBK"""
    from dnfw.fascia2 import bench as B2
    return B2.panel(BODY="COUPLED", EXCT="HAMMER", DEC=100, **F2_COLOURS)


def f2_rprof_cases() -> dict:
    """each body struck plain, bowed, and struck with every colour up: rprof's names -> panels"""
    from dnfw.fascia2 import bench as B2
    out = {}
    for b in ("BAR", "TINE", "STRING", "TUBE", "MODAL", "COUPLED"):
        out[f"F2 {b}"] = B2.panel(BODY=b, EXCT="HAMMER")
        out[f"F2 {b} BOW"] = B2.panel(BODY=b, EXCT="BOW")
        out[f"F2 {b} COLOURS"] = B2.panel(BODY=b, EXCT="HAMMER", **F2_COLOURS)
    for c, v in F2_COLOURS.items():                    # (each colour alone on the bar: what it adds; RPROF_ONLY="F2 BAR +BUZZ,...")
        out[f"F2 BAR +{c}"] = B2.panel(BODY="BAR", EXCT="HAMMER", **{c: v})
    return out


def step_fstress(init, sound, machines) -> dict:
    """v0.45: sixteen FASCIA voices under the guard, the clock made to move (as step 3s: every
    read of EMUCLK in our code gets the block's start plus K = 3 x the instructions run so far).
    A new note on the next track every block (dynamic allocation) on a heavy patch (two coupled
    bodies with BUZZ and a click), then the same on the heaviest (WATR) patch. Every block must
    end, our voices done by 0.8 of the frame, voices left out (and counted) when time is short,
    the newest note heard in most blocks, every buffer finite."""
    from dnfw.perc import guard as G
    K, P = 3, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    out = {}
    if FSM.FASCIA_V1:
        pats = fsc_audition()
        todo = (("A", "20_snare_wires"), ("B", "29_water_droplet_vibe"))
    else:                                        # 2026-12-21: FASCIA 2's: the default, a bowed string, the heaviest patch
        from dnfw.fascia2 import bench as B2, machines as F2M
        pats = {"default": (B2.panel(),), "bowed string": (B2.panel(BODY="STRING", EXCT="BOW", BUZZ=60, LPG=40),),
                "coupled, every colour": (B2.panel(BODY="COUPLED", EXCT="HAMMER", COUP=60, FDBK=60, BUZZ=60, CLIK=70, TREM=50, FOLD=40,
                                                   LPG=60, CHAR=50, VARY=60, BEND=50, WATR=70, DUST=40, AIR=40),)}
        todo = tuple(zip("ABC", pats))

    def stress_frame(tracks, trig):
        return fsc_frame(sound, machines, tracks, trig=trig) if FSM.FASCIA_V1 else f2_frame(sound, machines, tracks, trig)
    only = [x for x in os.environ.get("F2_CASES", "").split(",") if x]          # (parts of the scene, run beside each other)
    for label, name in todo:
        if only and label not in only:
            continue
        b_now = {"b": 0}

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
        hooks = {dsp.PERC_SW: at_perc}
        hooks.update({s_: clock for s_ in sites})
        panel = pats[name][0]
        tracks = {t: (panel, 48 + (t * 5) % 24, 0.9) for t in range(16)}
        nb = 20

        def fb(b, tracks=tracks):
            b_now["b"] = b
            return stress_frame(tracks, (b % 16,))
        rr = run_blocks(init, fb, nb, extra_hooks=hooks)
        st = rr.get("state")
        skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
        end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
        mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
        rr.pop("state", None)
        heard = tot = 0
        for b in range(2, nb):
            t = b % 16
            tot += 1
            blk = rr["fsc"][b] if b < len(rr["fsc"]) else {}
            # (FASCIA 2: or struck, by its on word: a string or tube is silent for its first period. A slot struck again
            # fades its old note on this block, heard, and strikes on the next, as FASCIA 1)
            if t in blk and (V.peak(blk[t]["out"]) > 1e-4 or (not FSM.FASCIA_V1 and blk[t]["on"] == 1)):
                heard += 1
        fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        out[label] = {"ok": rr["ok"], "skips": skips, "our_end_over_P": round(((end - mark0) & 0xFFFFFFFF) / P, 3)
                      if end is not None else None, "newest_heard": heard / max(tot, 1), "finite": fin, "halt": rr.get("halt"),
                      "instructions_per_block": rr.get("instructions", 0) // nb}
        print(f"    fstress {label} ({name}): {out[label]}", flush=True)
    checks = {
        "every block of A and B returns": all(o["ok"] for o in out.values()),
        "our voices done by 0.8 of the frame (the guard's limit holds)":
            all(o["our_end_over_P"] is not None and o["our_end_over_P"] <= 0.8 for o in out.values()),
        # (FASCIA 2's default must fit whole, all sixteen; its heaviest patch must still meet the guard, or this scene
        # would no longer show the guard working)
        "with time short, voices are left out and counted; FASCIA 2's default leaves out none":
            all((o["skips"] == 0) if (k == "A" and not FSM.FASCIA_V1) else o["skips"] for k, o in out.items()),
        "the newest note heard in most blocks (newest first)": all(o["newest_heard"] >= 0.8 for o in out.values()),
        "every buffer finite": all(o["finite"] for o in out.values()),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_sstress(init, sound, machines) -> dict:
    """RIFT: sixteen SILT voices under the guard, as fstress (the clock made to move, K = 2): every
    slot fresh (its lines clearing over the first 24 blocks), then a new note on the next track every
    block on the heaviest patch (FIBER, MASS, DEEP, struck with the wood so it sounds at once). Every
    block must end, our voices done by 0.8 of the frame, voices left out (and counted) when time is
    short, the newest note heard in most blocks, every buffer finite."""
    from dnfw.perc import guard as G
    from dnfw.silt import bench as SB            # noqa: PLC0415
    from dnfw.silt import machines as SIM         # noqa: PLC0415
    late = 1 if SIM.SILT_V1 else 3                # (2026-12-22: SILT 2 sets a note up in a silent block, and its bow's onset is soft)
    most = 0.735                                  # (0.62-t16: SILT 1's 0.731, below; 0.745 is SILT 2's)
    # K = 2, not fstress's 3: at 3 clocks an instruction one MASS DEEP voice, its expected cost
    # x 1.5, is past the limit on its own, so even the newest is left out (measured 2026-11-17:
    # newest heard 0.50 at K = 3, 0.89 at K = 2 and at K = 1, with skips at every K)
    K, P = 2, 666_667
    sites = set(_after_emuclk("perc")) | set(_after_emuclk("smp")) | set(_after_emuclk("fascia"))
    kn = SB.panel_knobs(MAT="FIBER", MODE="MASS", QUAL="DEEP", GEST="LEGNO", VOICES=127, SPREAD=70, DENS=60, SNAP=110)
    b_now = {"b": 0}

    def clock(r):
        base = (b_now["b"] + 1) * P
        r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

    ends, kills = {}, {}

    def at_perc(r):
        base = (b_now["b"] + 1) * P
        ends[b_now["b"] - 1] = ((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF      # (the block before's)
        kills[b_now["b"]] = m2.word(r.state, G.KILLS) or 0
        m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, (base + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)
    hooks = {dsp.PERC_SW: at_perc}
    hooks.update({s_: clock for s_ in sites})
    tracks = {t: (kn, 40 + (t * 5) % 24, 120) for t in range(16)}
    nb = 46

    def fb(b):
        b_now["b"] = b
        return sl_frame(sound, machines, tracks, trig=(b % 16,) if b >= 25 else ())
    rr = run_blocks(init, fb, nb, extra_hooks=hooks)
    st = rr.get("state")
    skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
    end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
    mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
    if rr["ok"]:
        ends[nb - 1] = (end - mark0) & 0xFFFFFFFF
        kills[nb] = m2.word(st.state, G.KILLS) or 0
    worst = max((v for b, v in ends.items() if b >= 0), default=None)
    rr.pop("state", None)
    heard = tot = 0
    for b in range(27, nb - late):                # SILT's amp opens over its first block: its block or the next
        t = b % 16
        tot += 1
        blks = [rr["fsc"][x] if x < len(rr["fsc"]) else {} for x in range(b, b + late + 1)]
        if any(t in blk and V.peak(blk[t]["out"]) > 1e-4 for blk in blks):
            heard += 1
    fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
    out = {"ok": rr["ok"], "skips": skips, "our_end_over_P": round(((end - mark0) & 0xFFFFFFFF) / P, 3)
           if end is not None else None, "worst_end_over_P": round(worst / P, 3) if worst else None, "kills": max(kills.values(), default=None), "newest_heard": heard / max(tot, 1), "finite": fin,
           "instructions_per_block": rr.get("instructions", 0) // nb}
    print(f"    sstress: {out}", flush=True)
    checks = {
        "every block returns": out["ok"],
        # v0.52 (the v0.50 review's X-C2): held to what it measures (0.642..0.645 at v0.50..v0.52) plus a margin,
        # under the deadline's 0.75 P, so SILT running into its deadline fails here (0.8 let it pass)
        # 2026-12-22: SILT 2 rings on where SILT 1 was cut, so its voices fill the room up to HARD (0.75 P): 0.735 at most over 84
        # blocks, level from block 45; a note struck again within 11 ms waits 4 to 6 blocks for its lines, and every one sounds
        # 0.62-t15: every block's end, not the last one's alone, and no voice ended by its deadline: what the figure stood for. The figure rose with
        # a lighter SILT (0.631 with 138 voices left out, 0.670 with 121, 0.707 with 93: the room is used), 0.717 at most on block 30
        # 0.62-t16: 0.731 at most with 79 left out, so SILT 1 is held to 0.735 (SILT 2's bound is 0.745), under HARD's 0.75; a voice its deadline ends fails below
        f"our voices done by {most:.3f} of the frame on every block (the guard's limit holds, under the deadline's 0.75)":
            out["worst_end_over_P"] is not None and out["worst_end_over_P"] <= most,
        "no voice runs into its deadline": out["kills"] == 0,
        "with time short, voices are left out and counted": bool(out["skips"]),
        "the newest note heard in most blocks (newest first)": out["newest_heard"] >= 0.8,
        "every buffer finite": out["finite"],
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_stock(snap, m2mach, m5: Image, stock: Image, sound, machines, blocks) -> dict:
    others = {1: 1, 2: 0, 3: 2, 4: 3}                       # WaveTone, FM Tone, FM Drum, Swarmer

    def frames(t0):
        return lambda b: base_frame(sound, machines, t0=t0, others=others, trigger=(b == 1),
                                    trigger_others=True).to_bytes()

    a = run_blocks(init_on(snap, m2mach, m5), frames(4), blocks)        # no type-5 track, M5 image
    b = run_blocks(init_on(snap, m2mach, stock), frames(4), blocks)     # the same, stock image
    c = run_blocks(init_on(snap, m2mach, m5), frames(5), blocks)        # track 0 type 5, M5 image
    d = run_blocks(init_on(snap, m2mach, m5), frames(SM.TYPE_OF["ONESHOT"]), blocks)   # track 0 ONESHOT
    e = run_blocks(init_on(snap, m2mach, m5), frames(SM.TYPE_OF["WERP"]), blocks)      # track 0 WERP
    # v0.33: each Monomachine machine on track 0 (the owner's v0.32 report: with one MnM track a
    # noise on every track's notes, the stock machines' and the input's): tracks 1-15 must stay
    # the stock run's, bit for bit, while it plays
    from dnfw.mnm import machines as MMx

    def mnm_frames(k):
        def f(b):
            fr = base_frame(sound, machines, t0=MMx.TYPES[k], others=others, trigger=(b == 1), trigger_others=True)
            for slot, w in mnm_words(k).items():
                fr.param(0, slot, w)
            return fr.to_bytes()
        return f
    mn = {MMx.NAMES[k]: run_blocks(init_on(snap, m2mach, m5), mnm_frames(k), blocks) for k in range(len(MMx.NAMES))}
    # v0.45: FASCIA on track 0 (struck with the others): tracks 1-15 stay the stock run's
    from dnfw.fascia import bench as _FB             # noqa: PLC0415

    def fsc_frames(b):
        fr = base_frame(sound, machines, t0=FSM.TYPE, others=others, trigger=(b == 1), trigger_others=True)
        if FSM.FASCIA_V1:
            for c_, w_ in _FB.panel_words({}).items():
                fr.param(0, FSM.SLOTS[c_][1], w_)
        else:
            fsc_params(fr, 0, {})
        fr.header(FSP.VEL_OFFSET, 0, _FB.vel_word(0.8))
        return fr.to_bytes()
    fs = run_blocks(init_on(snap, m2mach, m5), fsc_frames, blocks)
    mn["FASCIA"] = fs
    ok_runs = a["ok"] and b["ok"] and c["ok"] and d["ok"] and e["ok"] and all(x["ok"] for x in mn.values())
    mn_bad = {n: [t for t in range(1, 16) if any(blk[t] != sb[t] for blk, sb in zip(x["buffer_bits"], b["buffer_bits"]))]
              for n, x in mn.items()} if ok_runs else None
    # compared as bit patterns: the runner's FM Tone voice can produce NaN, and NaN != NaN
    all16 = ok_runs and a["buffer_bits"] == b["buffer_bits"]
    t1_15 = ok_runs and [blk[1:] for blk in c["buffer_bits"]] == [blk[1:] for blk in b["buffer_bits"]]
    _t16 = init_on(snap, m2mach, stock)
    table16 = [m2.word(_t16.state, 0x257EA8 + 4 * k) for k in range(16)]
    active = [t for t in range(1, 16) if ok_runs and any(any(blk[t]) for blk in b["buffer_bits"])]
    nan = [t for t in range(16) if ok_runs and any(x != x for blk in b["buffers"] for x in blk[t])]
    checks = {
        "the five runs return every block": ok_runs,
        "no type-5 track: all 16 track buffers bit-identical, M5 image vs stock": all16,
        "track 0 type 5: tracks 1-15 bit-identical to the stock run": t1_15,
        "v0.13: track 0 ONESHOT (8), then WERP (9): tracks 1-15 bit-identical to the stock run":
            ok_runs and all([blk[1:] for blk in x["buffer_bits"]] == [blk[1:] for blk in b["buffer_bits"]]
                            for x in (d, e)),
        "v0.33: a Monomachine machine on track 0 (each of them), v0.45 FASCIA: tracks 1-15 bit-identical to "
        "the stock run":
            ok_runs and not any(mn_bad.values()),
        "v0.45: FASCIA on track 0 sounds, bit-exact to its model": ok_runs and fsc_exact(fs)[1:] == (0, 0)
            and fsc_exact(fs)[0] == len(fs["fsc"]) and any(any(b_["bits"]) for blk in fs["fsc"] for b_ in blk.values()),
        "stock machines wrote their tracks (non-zero bits on at least one of tracks 1-4)":
            bool(set(active) & {1, 2, 3, 4}),
        "FM TONE is heard on the stock run (over 0.001), so its comparison says something":
            ok_runs and max(abs(x) for blk in b["buffers"] for x in blk[2] if x == x) > 1e-3,
        # RIFT v0.42 (QA's deep read of v0.39, A1): the mixer's block table (built at boot, sw 0x1c14de, by a
        # Type 3b long-word store with a normal-word modifier) holds all sixteen voices' blocks in order, so a
        # voice above 8 reaches the track buffers in the runner (v0.41's runner: [v0, v1, 0, 0, v2, v3, 0, 0, ..])
        "v0.42: the mixer's block table holds the sixteen voices' blocks, in order": table16 is not None
            and None not in table16 and len(set(table16)) == 16 and table16 == sorted(table16),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"others": others, "tracks_with_nonzero_bits_stock": active, "mnm_tracks_differing": mn_bad,
                        "block_table": [hex(w) if w is not None else None for w in table16],
                        "tracks_with_nan_stock": nan,
                        "peaks_stock": [max((V.peak([x for x in blk[t] if x == x]) for blk in b["buffers"]), default=0)
                                        for t in range(16)] if ok_runs else None,
                        "loop_entries": {"m5_no_type5": a.get("loop_entries"), "stock": b.get("loop_entries"),
                                         "m5_type5": c.get("loop_entries")},
                        "halts": {k: r.get("halt") for k, r in (("a", a), ("b", b), ("c", c), ("d", d), ("e", e))
                                  if not r["ok"]}}}


# -- (step 6, PING, removed in v0.45; docs/ping.md) -----------------------------------------------------------------

PING_FIELDS = (0x1C8, 0x1CC, 0x1D0, 0x1EC, 0x1F0, 0x1F4, 0x1F8, 0x1FC, 0x204, 0x208)


def f32_of(word) -> float:
    return struct.unpack("<f", struct.pack("<I", (word or 0) & 0xFFFFFFFF))[0]


def bits_of(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def ping_settings(kind: int, *, freq=0x4800, res=0x6000, drive=0x4000, atk=0x0300, dec=0x5800,
                  curve=0x6800, strike=0x7f00, depth=0x4000, keyt=0) -> dict:
    """Frame parameter words for a FLTR page set to PING: param index -> 16-bit value
    (the stock filter parameters 66..79, frame.RECORD_FIELDS)."""
    return {66: int((kind + 0.5) / 4 * 32512), 67: freq, 68: res, 69: depth, 70: drive,
            71: atk, 72: dec, 73: curve, 74: strike, 79: keyt}


# v0.45: PING removed (owner, 2026-11-08): run_ping and step_ping went with it. ping.asm is
# now the shared tail alone (the register restore and the rejoin at 0x1c944c), still entered
# at PING_SW; ping_settings, f32_of, bits_of and PING_FIELDS stay for the steps below.


# -- step 7: SHFT (docs/shft.md) -----------------------------------------------------------------

def shft_settings(mode: int, *, freq=0x5400, fdbk=0x0000, drive=0x3000, atk=0x0300, dec=0x5000,
                  mix=0x7f00, depth=0x4000, keyt=0) -> dict:
    """Frame parameter words for a FLTR page set to SHFT (the stock filter parameters)."""
    return {66: int((mode + 0.5) / 3 * 32512), 67: freq, 68: fdbk, 69: depth, 70: drive,
            71: atk, 72: dec, 73: mix, 79: keyt}


def run_filter_pair(init, sound, machines, blocks, ftypes, settings):
    """Track 0 (Waverider) and track 1 (WaveTone) on filter types FTYPES[0], FTYPES[1],
    with frame parameter words SETTINGS[0], SETTINGS[1], triggered on block 1; taps as
    run_ping's, at wr_ping's entry."""
    taps = []
    # v0.17: track 0's PERC voice is the Machinedrum's TRX-CY (a long ring, so a grain
    # scattered late still finds sound): its TYPE and its eight parameters, no effects
    cy = PM.NAMES.index("TRX-CY")
    source = {PERC_TYPE_SLOT: perc_type_word(cy)}
    for (_rid, slot, lo, top), x in zip(PM.PARAMS, PL.defaults("TRX-CY")):
        source[slot] = PL.word_of(x, top, lo)

    def at_entry(r):
        bufs = [m2.word(r.state, V.TRACK_BUFFERS + 4 * t) for t in range(16)]
        trig = (m2.word(r.state, TRIG_WORD) or 0) >> 16
        tap = {}
        for t in range(16):
            rec = V.track_record(t)
            tap[t] = {"before": [m2.word(r.state, bufs[t] + 4 * k) or 0 for k in range(BLOCK)],
                      "rec": {o: f32_of(m2.word(r.state, rec + o)) for o in PING_FIELDS},
                      "note": f32_of(m2.word(r.state, NOTE_CELL + 4 * t)),
                      "trig": bool(trig & (1 << t)),
                      "ftype": frame_word(r.state, FR.FILTER + 2 * t)}
        taps.append(tap)

    def frames(b):
        f = base_frame(sound, machines, t0=5, others={1: 1}, trigger=(b == 1), trigger_others=True,
                       overrides={WAV1: 0x3C00, **source, **settings[0]})
        f.header(FR.FILTER, 0, ftypes[0])
        f.header(FR.FILTER, 1, ftypes[1])
        f.sound(1, {**machines.get(1, {}), TUN1: TUN1_ZERO, **settings[1]})
        return f.to_bytes()
    run = run_blocks(init, frames, blocks, extra_hooks={dsp.PING_SW: at_entry})
    return run, taps


def step_shft(init, sound, machines, blocks) -> dict:
    """SHFT on its own (UP with feedback beside DOWN with the envelope), then beside PING
    (BOTH on track 0, PING VCFQ on track 1): every SHFT track bit-exact to
    dnfw.shft.live, every PING track still bit-exact to dnfw.ping.live."""
    from dnfw.ping import live as PL
    from dnfw.shft import live as SL
    PT, ST = PL.tables(), SL.tables()
    cases = {
        "UP+fdbk / DOWN+env": ((SL.FILTER_TYPE, SL.FILTER_TYPE),
                               (shft_settings(0, fdbk=0x7800), shft_settings(1, freq=0x3000, depth=0x7000))),
        "BOTH / PING VCFQ": ((SL.FILTER_TYPE, PL.FILTER_TYPE),
                             (shft_settings(2, freq=0x6000, mix=0x4000, keyt=0x7f00),
                              ping_settings(2, freq=0x3C00))),
    }
    results = {}
    for name, (ftypes, settings) in cases.items():
        run, taps = run_filter_pair(init, sound, machines, blocks, ftypes, settings)
        if not run["ok"] or len(taps) != blocks:
            results[name] = {"ok": False, "why": run.get("halt") or f"{len(taps)} entries"}
            continue
        sv = {t: SL.Voice() for t in range(16)}
        pv = {t: PL.Voice() for t in range(16)}
        mism, peaks, untouched, seen = {}, {}, True, set()
        for b, tap in enumerate(taps):
            after = run["machine"][b]
            for t in range(16):
                x = tap[t]
                if x["ftype"] == SL.FILTER_TYPE:
                    want = SL.block(sv[t], [f32_of(w) for w in x["before"]], x["rec"], x["note"], x["trig"], ST)
                elif x["ftype"] == PL.FILTER_TYPE:
                    want = PL.block(pv[t], [f32_of(w) for w in x["before"]], x["rec"], x["note"], x["trig"], PT)
                else:
                    untouched &= [bits_of(v) for v in after[t]] == x["before"]
                    continue
                seen.add((t, x["ftype"]))
                got = [bits_of(v) for v in after[t]]
                mism[t] = mism.get(t, 0) + sum(1 for g, w in zip(got, want) if g != bits_of(w))
                peaks[t] = max(peaks.get(t, 0.0), max(abs(v) for v in after[t] if v == v))
        results[name] = {"ok": True, "mismatches": mism, "peaks": peaks, "others_untouched": untouched,
                         "tracks": sorted(seen), "want": [(0, ftypes[0]), (1, ftypes[1])]}
    checks = {
        "SHFT runs on every track set to filter type 7, beside SHFT and beside PING":
            all(r.get("ok") and r["tracks"] == r["want"] for r in results.values()),
        "every SHFT track bit-exact to dnfw.shft.live, and PING beside it to dnfw.ping.live, "
        "fed the DSP's own inputs, in every block (UP, DOWN, BOTH)":
            all(r.get("ok") and not any(r["mismatches"].values()) for r in results.values()),
        "every SHFT / PING track is audible and bounded (0.001 < peak <= 1.0)":
            all(r.get("ok") and all(0.001 < p <= 1.0 + 1e-6 for p in r["peaks"].values())
                for r in results.values()),
        "tracks on other filter types pass through bit-identical":
            all(r.get("ok") and r["others_untouched"] for r in results.values()),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {k: {kk: vv for kk, vv in v.items() if kk != "want"} for k, v in results.items()}}


# -- step 7b: GRAN (docs/gran.md) -----------------------------------------------------------------

GRAN_BLOCKS = 24                # 768 samples: grains start, overlap, end and read back the feedback


def gran_settings(mode: int, *, size=0x3000, dens=0x7f00, sprd=0x4000, drive=0x3000, fdbk=0,
                  mix=0x7f00) -> dict:
    """Frame parameter words for a FLTR page set to GRAN (the stock filter parameters)."""
    return {66: int((mode + 0.5) / 4 * 32512), 67: size, 68: dens, 69: sprd, 70: drive,
            71: fdbk, 73: mix}


def step_gran(init, sound, machines) -> dict:
    """GRAN in each mode, beside itself and beside SHFT: every GRAN track bit-exact to
    dnfw.grain.live (its buffer carried from block to block), SHFT beside it still
    bit-exact to dnfw.shft.live, every other track untouched."""
    from dnfw.grain import live as GL
    from dnfw.shft import live as SL
    GT, ST = GL.tables(), SL.tables()
    cases = {
        "NORM / UP+fdbk": ((GL.FILTER_TYPE, GL.FILTER_TYPE),
                           (gran_settings(0), gran_settings(1, size=0x1000, fdbk=0x6000, mix=0x5000))),
        "DOWN+sprd / REV": ((GL.FILTER_TYPE, GL.FILTER_TYPE),
                            # (v0.17: track 0's source is the MD's TRX-CY, which starts at the
                            # note: a spread of 0x7f00 put this case's one grain before it)
                            (gran_settings(2, sprd=0x2000, dens=0x2000), gran_settings(3, size=0x0800, dens=0))),
        "GRAN / SHFT": ((GL.FILTER_TYPE, SL.FILTER_TYPE),
                        (gran_settings(0, sprd=0x0400, fdbk=0x7f00), shft_settings(0, fdbk=0x7800))),
    }
    results = {}
    for name, (ftypes, settings) in cases.items():
        run, taps = run_filter_pair(init, sound, machines, GRAN_BLOCKS, ftypes, settings)
        if not run["ok"] or len(taps) != GRAN_BLOCKS:
            results[name] = {"ok": False, "why": run.get("halt") or f"{len(taps)} entries"}
            continue
        gv = {t: GL.Voice() for t in range(16)}
        sv = {t: SL.Voice() for t in range(16)}
        mism, peaks, untouched, seen = {}, {}, True, set()
        for b, tap in enumerate(taps):
            after = run["machine"][b]
            for t in range(16):
                x = tap[t]
                if x["ftype"] == GL.FILTER_TYPE:
                    want = GL.block(gv[t], [f32_of(w) for w in x["before"]], x["rec"], x["note"], x["trig"], GT)
                elif x["ftype"] == SL.FILTER_TYPE:
                    want = SL.block(sv[t], [f32_of(w) for w in x["before"]], x["rec"], x["note"], x["trig"], ST)
                else:
                    untouched &= [bits_of(v) for v in after[t]] == x["before"]
                    continue
                seen.add((t, x["ftype"]))
                got = [bits_of(v) for v in after[t]]
                mism[t] = mism.get(t, 0) + sum(1 for g, w in zip(got, want) if g != bits_of(w))
                peaks[t] = max(peaks.get(t, 0.0), max(abs(v) for v in after[t] if v == v))
        results[name] = {"ok": True, "mismatches": mism, "peaks": peaks, "others_untouched": untouched,
                         "tracks": sorted(seen), "want": [(0, ftypes[0]), (1, ftypes[1])],
                         "grains_started": {t: gv[t].idx for t, ft in enumerate(ftypes)
                                            if ft == GL.FILTER_TYPE}}
    checks = {
        "GRAN runs on every track set to filter type 8, beside GRAN and beside SHFT":
            all(r.get("ok") and r["tracks"] == r["want"] for r in results.values()),
        "every GRAN track bit-exact to dnfw.grain.live, fed the DSP's own inputs, in every block of "
        f"{GRAN_BLOCKS} (NORM, UP, DOWN, REV; feedback; scatter), and SHFT beside it to dnfw.shft.live":
            all(r.get("ok") and not any(r["mismatches"].values()) for r in results.values()),
        "every GRAN / SHFT track is audible and bounded (0.001 < peak <= 1.0), and grains start":
            all(r.get("ok") and all(0.001 < p <= 1.0 + 1e-6 for p in r["peaks"].values())
                and all(n > 0 for n in r["grains_started"].values()) for r in results.values()),
        "tracks on other filter types pass through bit-identical":
            all(r.get("ok") and r["others_untouched"] for r in results.values()),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {k: {kk: vv for kk, vv in v.items() if kk != "want"} for k, v in results.items()}}


# -- step 8: the Monomachine machines (v0.26, docs/mnm.md) ---------------------------------------

def mnm_words(k: int, knobs=None) -> dict:
    """frame slot -> word for the Monomachine machine K's eight knobs (0..127, default its
    own defaults), on PERC's eight parameter records (as page.c's mnm_knob reads them)"""
    from dnfw.mnm import machines as MM
    knobs = MM.DEFAULTS[MM.NAMES[k]] if knobs is None else knobs
    return {slot: PL.knob_word(x, top, lo) for (_rid, slot, lo, top), x in zip(PM.PARAMS, knobs)}


def _slim(run: dict) -> dict:
    """a run without the emulator's state (the Monomachine step keeps 16 runs: memory)"""
    run.pop("state", None)
    return run


def step_mnm(init, sound, machines, blocks) -> dict:
    """Each Monomachine machine (its own machine type, PERC's voice) on track 0, beside the
    next one on track 1, and with every knob up: every such track's buffer and state
    bit-exact to dnfw.perc.program run on the DSP's memory at PERC's entry, every block;
    audible and bounded; an untriggered track silent; the DSP budget in track order. (Their
    pitch is test_perc_live's, on the same program in the model.)"""
    from dnfw.mnm import machines as MM
    types = {k: typ for typ, k in PP.MNM_TYPES.items()}

    def frames(k, note=0x3C00, trig=(1,), knobs=None, other=None):
        def fb(b):
            others = {1: types[other]} if other is not None else None
            f = base_frame(sound, machines, t0=types[k], overrides=mnm_words(k, knobs), note=note,
                           trigger=b in trig, others=others, trigger_others=True)
            if other is not None:
                f.header(FR.NOTE, 1, note)               # the same note on track 1
                for slot, w in mnm_words(other).items():
                    f.param(1, slot, w)
            return f.to_bytes()
        return fb

    runs = {}
    for k, name in enumerate(MM.NAMES):
        t0 = time.perf_counter()
        runs[f"{name}"] = _slim(run_blocks(init, frames(k, other=(k + 1) % len(MM.NAMES)), blocks))
        runs[f"{name}_tops"] = _slim(run_blocks(init, frames(k, knobs=[127] * 8), blocks))
        print(f"    {name}: {round(time.perf_counter() - t0)} s", flush=True)
    runs["silent"] = _slim(run_blocks(init, frames(0, trig=()), blocks))
    # the budget: SID on tracks 0..3 at once; those whose cost fits PP.MNM_BUDGET in track
    # order play, the rest are silent
    sid = MM.NAMES.index("SID 6581")
    fits = PP.MNM_BUDGET // PP.MNM_COST["SID 6581"]

    def four(b):
        f = base_frame(sound, machines, t0=types[sid], overrides=mnm_words(sid), trigger=b == 1,
                       others={t: types[sid] for t in (1, 2, 3)}, trigger_others=True)
        for t in (1, 2, 3):
            for slot, w in mnm_words(sid).items():
                f.param(t, slot, w)
        return f.to_bytes()
    runs["budget"] = _slim(run_blocks(init, four, blocks))

    # v0.29: dynamic voice allocation -- each new note on a new slot (0, 1, 2, 3 at blocks
    # 1, 3, 5, 7), the older voices still sounding: the newest always plays, and once more
    # than fit, the oldest are the ones silenced (before, the first slots kept the budget)
    def dyn(b):
        f = base_frame(sound, machines, t0=types[sid], overrides=mnm_words(sid), trigger=b == 1,
                       others={t: types[sid] for t in (1, 2, 3)})
        for t in (1, 2, 3):
            for slot, w in mnm_words(sid).items():
                f.param(t, slot, w)
            if b == 1 + 2 * t:
                f.trigger(t)
        return f.to_bytes()
    dyn_blocks = max(blocks, 9)
    runs["dynamic"] = _slim(run_blocks(init, dyn, dyn_blocks))

    # v0.29: a voice whose sound has died away after the chain rests after
    # PP.MNM_QUIET_BLOCKS blocks -- no cost -- and its next note wakes it. The runner's AMP
    # never closes (no note-off), so the chain's silence is made right after track 0's amp
    # (its buffer zeroed there, as an AMP envelope that has closed would leave it, which is
    # what PERC's entry reads next block); the voice's own render, taken at the sample
    # machines' entry, is what the check reads after the wake
    REST_AT = PP.MNM_QUIET_BLOCKS + 4
    seen_cost = {}

    def rest_frame(b):
        return base_frame(sound, machines, t0=types[sid], overrides=mnm_words(sid),
                          trigger=b in (1, REST_AT)).to_bytes()

    def rest_hook(r):
        seen_cost[len(seen_cost)] = m2.word(r.state, PERC_L.md.mnm.scratch + PP.MNM_COSTS_OFF) or 0

    def hush(r):                                # after the amp: the chain's block silent
        if len(seen_cost) <= REST_AT - 1:
            buf = m2.word(r.state, PP.BUFFERS) or 0
            for k in range(BLOCK):
                m2.poke(r.state, buf + 4 * k, 0)
    rr = run_blocks(init, rest_frame, REST_AT + 3, extra_hooks={dsp.SMP_SW: rest_hook, AMP_RETURN: hush})
    rest_peak_after = max(V.peak(rr["perc"][b][0]["out"]) for b in (REST_AT, REST_AT + 1, REST_AT + 2)) \
        if rr["ok"] and all(0 in rr["perc"][b] for b in (REST_AT, REST_AT + 1, REST_AT + 2)) else 0.0
    rest_ok = rr["ok"] and seen_cost.get(REST_AT - 2) == 0 and seen_cost.get(2, 0) > 0 and rest_peak_after > 0.01
    rr.pop("state", None)
    ok_runs = all(r["ok"] for r in runs.values())
    exact = {k: perc_exact(r) for k, r in runs.items() if r["ok"]}
    peaks = {name: V.peak(perc_series(runs[name], 0)) if runs[name]["ok"] else None for name in MM.NAMES}
    budget = [V.peak(perc_series(runs["budget"], t)) if runs["budget"]["ok"] else None for t in range(4)]
    # still sounding at the end (a voice that writes over its own words falls silent after
    # its first block, and its model with it: v0.26 WIP)
    late = {name: V.peak(perc_series(runs[name], 0)[-4 * BLOCK:]) if runs[name]["ok"] else None
            for name in MM.NAMES}
    other = {name: V.peak(perc_series(runs[name], 1)) if runs[name]["ok"] else None for name in MM.NAMES}
    silent = perc_series(runs["silent"], 0)
    n = {"exact_voice_blocks_out_state_mismatches": exact, "peaks": peaks, "peaks_track1": other,
         "instructions_per_block": {k: round(r.get("instructions", 0) / max(blocks, 1))
                                    for k, r in runs.items() if r["ok"]},
         "wall_s": {k: r.get("wall_s") for k, r in runs.items()},
         "halts": {k: r.get("halt") for k, r in runs.items() if not r["ok"]}}
    checks = {
        "every run returns every block": ok_runs,
        "every Monomachine track's buffer and state, every block of every run, are bit-exact to "
        "dnfw.perc.program run on the DSP's memory at PERC's entry":
            ok_runs and all(v[0] > 0 and v[1] == 0 and v[2] == 0 for k, v in exact.items() if k != "silent")
            and exact.get("silent", (0, 1, 1))[1:] == (0, 0),
        "each machine sounds on track 0 and beside it on track 1 (peak > 0.005; VO-6's onset is 0.009)":
            all(v is not None and v > 0.005 for v in list(peaks.values()) + list(other.values())),
        "each machine is still sounding in the run's last four blocks (peak > 0.005)":
            all(v is not None and v > 0.005 for v in late.values()),
        "nothing is non-finite or above 4.0 in any buffer":
            ok_runs and all(math.isfinite(x) and abs(x) <= 4.0 for r in runs.values() for blk in r["perc"]
                            for v in blk.values() for x in v["out"]),
        "control: no trigger is silent (every sample 0)": bool(silent) and all(x == 0.0 for x in silent),
        f"the budget: of four SID tracks the first {fits} play, the rest are silent":
            None not in budget and all(v > 0.01 for v in budget[:fits]) and all(v == 0.0 for v in budget[fits:]),
    }
    dynr = runs["dynamic"]

    def dpk(b, t):
        return V.peak(dynr["perc"][b][t]["out"]) if dynr["ok"] and t in dynr["perc"][b] else 0.0
    newest = [max(dpk(1 + 2 * k, k), dpk(2 + 2 * k, k)) for k in range(4)]   # (a SID note's onset can fall in the next block)
    last = [dpk(dyn_blocks - 1, t) for t in range(4)]
    checks["v0.29, dynamic allocation: each new note sounds by the block after its own; at the end the newest " \
           f"{fits} play and the oldest are silent"] = (
        all(v > 0.01 for v in newest) and all(v > 0.01 for v in last[4 - fits:])
        and all(v == 0.0 for v in last[:4 - fits]))
    n["dynamic_newest_peaks"], n["dynamic_last_peaks"] = newest, last
    checks["v0.29: a voice whose sound has died away rests (no cost) and its next note wakes it"] = rest_ok
    n["rest_costs"] = {k: seen_cost.get(k) for k in (2, REST_AT - 2, REST_AT + 1)}
    n["rest_peak_after"] = rest_peak_after
    n["budget_peaks"] = budget
    n["late_peaks"] = late
    return {"ok": all(checks.values()), "checks": checks, "numbers": n, "runs": runs}


def step_filters_stock(snap, m2mach, m5: Image, stock: Image, sound, machines, blocks) -> dict:
    """Tracks 1-6 on the six stock filter types (0..5), no PING: every track buffer and
    the amp's input and output bit-identical between the modified image and stock."""
    def frames(b):
        f = base_frame(sound, machines, t0=1, others={t: 1 for t in range(1, 7)}, trigger=(b == 1),
                       trigger_others=True)
        for t, ft in enumerate(range(6), start=1):
            f.header(FR.FILTER, t, ft)
        return f.to_bytes()
    a = run_blocks(init_on(snap, m2mach, m5), frames, blocks)
    b = run_blocks(init_on(snap, m2mach, stock), frames, blocks)
    ok = a["ok"] and b["ok"]
    checks = {
        "the two runs return every block": ok,
        "stock filter types 0-5 (tracks 1-6): every track buffer bit-identical, modified image vs stock":
            ok and a["buffer_bits"] == b["buffer_bits"],
        "the amp stage's input and output on track 0 bit-identical":
            ok and [bits_of(x) for x in a["amp_in"]] == [bits_of(x) for x in b["amp_in"]]
            and [bits_of(x) for x in a["amp_out"]] == [bits_of(x) for x in b["amp_out"]],
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"halts": {k: r.get("halt") for k, r in (("mod", a), ("stock", b)) if not r["ok"]}}}


# -- step 5 -------------------------------------------------------------------------------------------

def step_frame(init, frames, blocks) -> dict:
    for fr in frames:
        if len(fr) != FR.FRAME_BYTES:
            raise SystemExit(f"a frame is {len(fr)} bytes, not {FR.FRAME_BYTES}")
    run = run_blocks(init, lambda b: frames[min(b, len(frames) - 1)], blocks)
    kinds = [struct.unpack_from("<H", fr, FR.MACHINE)[0] for fr in frames]
    if any(k >= FSM.TYPE for k in kinds):        # 0.62-t15 (mk2's cfframe): RIFT's machines, from the firmware's own frames (scripts/emu_cf_frame.py)
        n, om, sm = fsc_exact(run) if run["ok"] else (0, -1, -1)
        loud = {}
        for b, blk in enumerate(run.get("fsc", [])):
            k = kinds[min(b, len(kinds) - 1)]
            loud[k] = max([loud.get(k, 0.0)] + [V.peak(v["out"]) for v in blk.values()])
        if os.environ.get("FRAME_SEE"):
            for b, blk in enumerate(run.get("fsc", [])):
                print("     ", b, kinds[min(b, len(kinds) - 1)], {t: round(V.peak(v["out"]), 6) for t, v in blk.items() if V.peak(v["out"]) > 0}, flush=True)
        print(f"    frame: {n} voices' blocks compared; each type's peak {loud}", flush=True)
        checks = {"the run returns every block": run["ok"],
                  "every voice is its model's, word for word": n > 0 and (om, sm) == (0, 0),
                  "every machine in the frames is heard (peak > 0.001)": bool(loud) and set(loud) == set(kinds) and min(loud.values()) > 1e-3}
        return {"ok": all(checks.values()), "checks": checks, "run": run, "numbers": {"exact": [n, om, sm], "peaks": loud}}
    types = sorted({t for i in run["t5_inputs"] for t in i}) if run["ok"] else []
    exact = perc_exact(run) if run["ok"] else (0, -1, -1)
    checks = {"the run returns every block": run["ok"],
              "at least one track is type 5": bool(types),
              "every type-5 track is bit-exact to dnfw.perc.program": exact[0] > 0 and exact[1:] == (0, 0)}
    if any(fr[FR.TRIG_NOTE] & 1 for fr in frames):
        # a frame that triggers track 0: it must be heard at the amp's output
        checks["triggered: track 0 audible at the amp's output (peak > 0.02)"] = (
            run["ok"] and V.peak(run["amp_out"]) > 0.02)
    return {"ok": all(checks.values()), "checks": checks, "run": run,
            "numbers": {"type5_tracks": types, "exact": exact,
                        "inputs_last_block": run["t5_inputs"][-1] if run["ok"] and run["t5_inputs"] else None,
                        "amp_out_peak": V.peak(run["amp_out"]) if run["ok"] else None,
                        "halt": run.get("halt")}}


if __name__ == "__main__":
    raise SystemExit(main())
