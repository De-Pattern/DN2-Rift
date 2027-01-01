"""v0.49 FLEX on the ColdFire (docs/flex-design.md; replaces v0.48's bouncegone). FLEX takes
BOUNCE's type 17, so an older project's BOUNCE track and recorder trigs are a FLEX track's now:
recorder trigs (the lock store's third kind, stored id 202) and a slide beside them go through SAVE
and LOAD byte for byte; the buffers are on with a directory (rt_poll); the sequencer playing over
the trigs fires the ordinary trig every pass and the one-shot once (then spent), each a buffer take
sent to the DSP (rt_gen, rt_fired), the FLEX voice then hearing its buffer (SAMP 129 + 2 b); ARM OFF
fires nothing; a manual recording's place keeps clear of the buffer's planned take; the LED
compose's site is ours (recorder trigs on the [TRIG] LEDs while FLEX REC is up); record 244 reads
BUF 01..08 on FLEX only; FUNC + VOICE on the FLEX track opens FLEX REC. Kept from rectrig/bouncegone:
SAMP never glides (v0.45), the RECORDER's CHAN knob and FILE NAME keys (v0.44), the Monomachine's
TUNE text and steps (v0.47). The take itself and its playback are emu_coupled_flex.py's (both
processors)."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from emulib.image import differences                           # noqa: E402
from emulib import bounded                                      # noqa: E402
from emulib.machine import Machine                             # noqa: E402

ISR, ISR_RTE = 0x40025E36, 0x40027BC6
SRC, STATE = 0x80003AF0, 0x8000DE60
OWNER, FRAMES, TEMPO_AT = 0x80005308, 0x4058E8D4, 0x80005E60 + 216
KIT, SOUND_STRIDE = 0x800052A0, 1163
SYNC, UNDO, BITMAP_CLEAR = 0x4002549C, 0x400DAF44, 0x400DB052
BUILD, APPLY = 0x400D85E8, 0x400DB092
LOAD, SAVE, CLEAR = 0x400DE51E, 0x400DE718, 0x4003D14E
SEQ_PLAYING, SEQ_PATTERN, TRACK_CUR = 0x42C5A918, 0x42C5A9A0, 0x42C5A984
PAT_LENGTH, PAT_MODE = 122196, 122201
REC, RECS, INDEX, TABLE_BYTES = 258, 80, 20640, 22256 + 2048
LIST_BYTES = 20 + 202 * 8
STACK_TOP, SENTINEL = 0x46A20000, 0x46A20400
REC_FIRST = 123
RAM_REC, ID_REC, TAG = 0x52, 202, 0x20
PAT_LOCK_TABLE = 97872                  # v0.44: the pattern's lock table inside the pattern object (rectrig.c)
CTL_FRAME = 0x80005E60
BOUNCE = 17
SLOT_BUF, SLOT_SRC, SLOT_RLEN, SLOT_CHAN = 35, 38, 40, 46

report: dict = {"checks": {}}


def check(name, ok, detail=""):
    report["checks"][name] = {"ok": bool(ok), "detail": str(detail)}
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--png-dir", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()

    machine = Machine(a.snapshot)
    uc = machine.uc
    from unicorn import UC_PROT_ALL, UcError
    from unicorn import m68k_const as K
    stock = open(os.path.join(os.environ["DT2_SECTIONS"], "section_3_MAIN_OS.bin"), "rb").read()
    snap_image = pathlib.Path(a.snapshot + ".section_3_MAIN_OS.bin")
    if snap_image.exists():
        back = [(va, stock[va - 0x40000400:va - 0x40000400 + len(b)]) for va, b in
                differences(stock, snap_image.read_bytes()) if va + len(b) <= 0x40000400 + len(stock)]
        machine.apply(back)
    image = (pathlib.Path(a.build) / "section_3_MAIN_OS.bin").read_bytes()
    machine.apply(differences(stock, image))
    from dnfw.mods import platform                             # noqa: PLC0415
    from dnfw.sampler import machines as SM                    # noqa: PLC0415
    for va, blob in platform.runtime(image):
        machine.write(va, blob)
    for page in range(SM.MIRROR, SM.MIRROR + SM.MIRROR_BYTES, 0x100000):
        try:
            uc.mem_map(page, 0x100000, UC_PROT_ALL)
        except UcError:
            pass
    machine.flush()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    regs = [getattr(K, f"UC_M68K_REG_{r}{i}") for r in "DA" for i in range(8)]

    def call(fn, *args, until=None, limit=50_000_000):
        saved = [uc.reg_read(r) for r in regs]
        sp = STACK_TOP - 0x200
        machine.write(sp, struct.pack(">I", SENTINEL) + b"".join(struct.pack(">I", x & 0xFFFFFFFF) for x in args))
        machine.write(SENTINEL, bytes.fromhex("4e714e71"))
        uc.reg_write(K.UC_M68K_REG_A7, sp)
        bounded.run(uc, machine.m, fn, until if until is not None else SENTINEL, limit)
        d0 = uc.reg_read(K.UC_M68K_REG_D0)
        pc = uc.reg_read(K.UC_M68K_REG_PC)
        for r, v in zip(regs, saved):
            uc.reg_write(r, v)
        return d0, pc

    def L(name):
        return machine.long(lay[name])

    def put32(va, v):
        machine.write(va, struct.pack(">I", v & 0xFFFFFFFF))

    def put16(va, v):
        machine.write(va, struct.pack(">H", v & 0xFFFF))

    def setv(name, v):
        put32(lay[name], v)

    def frame():
        _, pc = call(ISR, until=ISR_RTE)
        return pc == ISR_RTE

    faults0 = len(getattr(machine.m, "faults", []))

    # ---- the sample link's directory: whole, every slot empty ---------------------------------
    DIR = SM.MIRROR
    machine.write(DIR + 8, b"\x00" * 16 * SM.POOL_SLOTS)
    setv("smp_dir_ok", 1)
    put16(TEMPO_AT, 120 * 120)

    # ---- the pattern: playing, per pattern, 16 steps; its lock table (the pattern object's)
    pat = machine.long(SEQ_PATTERN)
    machine.write(pat + PAT_MODE, b"\x00")
    put16(pat + PAT_LENGTH, 16)
    put32(SEQ_PLAYING, 0)
    table = pat + PAT_LOCK_TABLE
    # the model's table getter (vtable +40: *(model + 16)) must give the same address
    APP, TRACK_CTX = 0x4018A97A, 0x4003EFDE
    app = call(APP)[0]
    ctx = call(TRACK_CTX, app)[0]
    model = machine.long(ctx + 44)
    getter = machine.long(machine.long(model) + 40)
    got = call(getter, model)[0]
    check("the playing pattern's lock table is PATTERN + 97,872 (the model's getter says so)",
          got == table, f"getter {got:#x}, PATTERN + off {table:#x}")

    # ---- track 0 BOUNCE, as an older project holds it (type 17, BUF 1, R.LEN 4, SRC MAIN) ------
    T = 0
    kit = machine.long(KIT)

    def ctl_put(t, slot, value):
        snd = kit + 52 + SOUND_STRIDE * t
        put16(snd + 20 + 2 * slot, value << 8)          # v0.50: where the knob writes (was + 48)
        put16(CTL_FRAME + 168 + 2 * slot + 146 * t, value << 8)

    def type_put(t, ty):
        snd = kit + 52 + SOUND_STRIDE * t
        machine.write(snd + 0xDE, bytes([ty]))
        put16(CTL_FRAME + 148 + 2 * t, ty)
    # RIFT v0.34 (DN2 mk2 v0.77's fix): with no FLEX track in the kit MUTE SRC's frame pass returns
    # at once, but each track's LEVEL is still kept for the RECORDER's TRK takes (rt_lvl_bits)
    nflex = sum(1 for k in range(16) if call(lay["rt_is_bounce"], k)[0] & 0xFF)
    VT, LV, V3 = 0x80005308, CTL_FRAME + 116, 3
    vt0, lv0 = machine.long(VT + 4 * V3), machine.read(LV + 2 * V3, 2)
    put32(VT + 4 * V3, 5)
    put16(LV + 2 * V3, 50 << 8)
    scratch = STACK_TOP - 0x1000
    call(lay["ms_frame"], scratch, scratch + 0x100, 0)
    got_a = call(lay["rt_lvl_bits"], 7)[0] & 0xFFFFFFFF
    put16(LV + 2 * V3, 90 << 8)
    call(lay["ms_frame"], scratch, scratch + 0x100, 0)
    got_b = call(lay["rt_lvl_bits"], 7)[0] & 0xFFFFFFFF
    put32(VT + 4 * V3, vt0)
    machine.write(LV + 2 * V3, lv0)
    check("v0.34: no FLEX track in the kit: MUTE SRC's pass skipped, yet track 6's LEVEL is kept for the "
          "RECORDER's TRK takes (50 then 90)", nflex == 0 and got_a == 0x8000 | 50 << 8 and got_b == 0x8000 | 90 << 8,
          f"flex tracks {nflex}, rt_lvl_bits {got_a:#x} then {got_b:#x}")
    type_put(T, BOUNCE)
    ctl_put(T, SLOT_BUF, 0)
    ctl_put(T, SLOT_RLEN, 4)
    ctl_put(T, SLOT_SRC, 1)
    ctl_put(T, SLOT_CHAN, 0)

    def rec_lock(tab, step, k=2):
        return call(lay["sl_lock_get"], tab, T, step, k)[0] & 0xFFFF

    # ---- recorder trigs and a slide in the pattern, as v0.44..v0.47 saved them ----------------
    call(lay["sl_lock_set"], table, T, 4, 2, 1)       # a recorder trig on step 4
    call(lay["sl_lock_set"], table, T, 8, 2, 2)       # a one-shot on step 8
    call(lay["sl_lock_set"], table, T, 4, 0, 5)       # a slide on step 4 (the store's first kind)
    before = [rec_lock(table, 4), rec_lock(table, 8), rec_lock(table, 4, 0), rec_lock(table, 5)]
    machine.at = 0x46A30000
    stored = machine.alloc(TABLE_BYTES)
    call(SAVE, stored, table)
    ids = [machine.read(stored + REC * i, 1)[0] for i in range(RECS)]
    ram2 = machine.alloc(TABLE_BYTES)
    machine.write(ram2, b"\xff" * (REC * RECS))
    machine.write(ram2 + INDEX, b"\xff" * (16 * 101))
    call(LOAD, ram2, stored)
    after = [rec_lock(ram2, 4), rec_lock(ram2, 8), rec_lock(ram2, 4, 0), rec_lock(ram2, 5)]
    stored2 = machine.alloc(TABLE_BYTES)
    call(SAVE, stored2, ram2)
    check("recorder trigs (id 202) and a slide on the same step go through SAVE and LOAD as they were, "
          "and save again byte for byte", before == [1, 2, 5, 0xFFFF] and after == before and ID_REC in ids
          and machine.read(stored, TABLE_BYTES) == machine.read(stored2, TABLE_BYTES),
          f"before {before}, after {after}, ids {sorted(set(ids) - {255})}")

    # ---- the buffers on (a directory read), the allocator keeps clear of the buffer's plan ----
    put32(lay["smp_dir_ok"], 1)
    call(lay["fx_set"], T, 2, 1)                       # FLEX REC's R.LEN: one step (v0.51: the track's, FX_RLEN)
    call(lay["rt_poll"])
    put32(FRAMES, machine.long(FRAMES) + 200)
    call(lay["rt_poll"])
    rt_on = L("rt_on")
    nxp = machine.long(lay["rt_nx_place"])
    nxn = machine.long(lay["rt_nx_need"])
    rm = machine.alloc(8)
    p_m = call(lay["smp_rec_place"], 0, rm)[0]
    r_m = machine.long(rm)
    check("FLEX's buffers are on (a directory), buffer 1's next take planned, and a manual recording's "
          "place keeps clear of it", rt_on == 1 and nxn > 0 and (p_m + 2 * 0 >= nxp + nxn or p_m + r_m <= nxp)
          and r_m > 0, f"rt_on {rt_on}, plan {nxp:#x}+{nxn:#x}, recording {p_m:#x}+{r_m:#x}")

    # ---- the sequencer plays over the recorder trigs: the trig every pass, the one-shot once -----
    SAMP_SLOT, VOICE_SOUND, MIRROR = 43, 0x800052A8, 0x800068E4
    snd0 = kit + 52 + SOUND_STRIDE * T
    put32(VOICE_SOUND + 4 * 0, snd0)                   # voice 0 plays track 0's sound
    # v0.53: a voice plays the buffer its own BUF names (its target cell, the note's locks applied,
    # link.c smp_mod_apply); a note with no lock gives it the sound's BUF, as stock's note-on copies
    # the sound into the voice's target. No note plays here, so that copy is made by hand
    BUF_SLOT, TARGET = 35, 0x80003AF0
    machine.write(TARGET + 34 + 202 * 0 + 2 * BUF_SLOT, machine.read(snd0 + 0x14 + 2 * BUF_SLOT, 2))
    mir = MIRROR + 34 + 202 * 0 + 2 * SAMP_SLOT
    gen0, fired0 = L("rt_gen"), L("rt_fired")

    def passes(n):
        heard = []
        put32(SEQ_PLAYING, 1)
        for _ in range(n):
            for st in range(16):
                machine.write(TRACK_CUR + T, bytes([st]))
                for _ in range(2):
                    put32(FRAMES, machine.long(FRAMES) + 200)   # a step: past a one-step take's end
                    frame()
                    heard.append(struct.unpack(">H", machine.read(mir, 2))[0] >> 8)
                call(lay["rt_poll"])
        put32(SEQ_PLAYING, 0)
        return heard
    machine.write(lay["rt_last_step"], b"\xff" * 16)
    frames0 = machine.long(FRAMES)
    heard = passes(2)
    fired = L("rt_fired") - fired0
    check("two passes over the recorder trigs: the trig fires every pass and the one-shot once (3 takes), "
          "each sent to the DSP", fired == 3 and L("rt_gen") - gen0 == 3,
          f"fired {fired}, rt_gen +{L('rt_gen') - gen0}, refused {L('rt_refused')} (why {L('rt_why')})")
    check(".. the one-shot is spent, the trig kept", [rec_lock(table, 4), rec_lock(table, 8)] == [1, 3],
          f"{[rec_lock(table, 4), rec_lock(table, 8)]}")
    check(".. and the FLEX voice hears buffer 1 (SAMP 129) once it has a take", heard and heard[0] in (0, 129)
          and heard[-1] == 129, f"{sorted(set(heard))}")
    call(lay["fx_set"], T, 5, 0)                       # v0.51: the track's ARM (FX_ARM) OFF
    fired1 = L("rt_fired")
    passes(1)
    check("ARM OFF: a pass fires nothing", L("rt_fired") == fired1, f"fired +{L('rt_fired') - fired1}")
    call(lay["fx_set"], T, 5, 1)
    # ---- RIFT v0.18: GLASS (filter 6): its names on the FLTR page while the active track's filter is it --
    # (before any pass of the UI's interrupt: a call after one need not come back)
    if "glass_names" in lay:
        from dnfw.glass import pages as GLP              # noqa: PLC0415
        UI_T = 0x42431A6C
        ui_was = machine.read(UI_T, 1)
        snd_t = kit + 52 + SOUND_STRIDE * 5
        f_was = machine.read(snd_t + 0xDF, 1)
        machine.write(UI_T, bytes([5]))

        def long_of(rid):
            pt = machine.long(0x401F7F94 + 60 * rid + 0x28)
            return machine.read(pt, 16).split(b"\0")[0].decode("latin-1") if pt else ""
        stock_names = {rid: long_of(rid) for rid in GLP.ids()}
        def rows():                                      # v0.24: RUBBER's FLTR cells (page.c rubber_cells)
            return ([machine.long(0x424329D4 + 4 * j) for j in range(8)],
                    [machine.long(0x42432E44 + 4 * j) for j in range(8)])
        rows_before = rows()
        # RIFT v0.45: ANALOG 2's filters (6..10): each one's names; the FLTR rows stay stock's (RUBBER's cells are out)
        from dnfw.a2filters import design as A2D         # noqa: PLC0415
        on_names, rows_on, pcs = {}, {}, []
        for ft in sorted(A2D.TYPES):
            machine.write(snd_t + 0xDF, bytes([ft]))
            pcs.append(hex(call(lay["glass_names"])[1]))
            on_names[ft] = {rid: long_of(rid) for rid in GLP.ids()}
            rows_on[ft] = rows()
        machine.write(snd_t + 0xDF, bytes([0]))
        pcs.append(hex(call(lay["glass_names"])[1]))
        off_names = {rid: long_of(rid) for rid in GLP.ids()}
        rows_off = rows()
        r1, r2 = rows_before
        check("RIFT v0.45: on ANALOG 2's filters the FLTR rows stay Multi-Mode's (ATK DEC SUS REL / FREQ RES TYPE ENV; "
              "DLY . . KEYT): RUBBER's cell moves are out",
              r1 == [0x2D, 0x2E, 0x2F, 0x30, 0x24, 0x25, 0x26, 0x31] and r2[:4] == [0x2C, 0, 0, 0x33]
              and all(v == rows_before for v in rows_on.values()) and rows_off == rows_before,
              f"before {rows_before}, on {rows_on}, off {rows_off}")
        machine.write(snd_t + 0xDF, f_was)
        machine.write(UI_T, ui_was)
        call(lay["glass_names"])
        want = {ft: {rid: GLP.SETS[ft][rid][0] for rid in GLP.ids()} for ft in A2D.TYPES}
        check("RIFT v0.45: an ANALOG 2 filter track's FLTR records carry its names (MODE, FRQ2, RES2, MOD2) on each of "
              "6..10; Multi-Mode's own names come back on another filter", on_names == want and off_names == stock_names,
              f"on {on_names}, off {off_names}, returns {pcs}, kit {kit:#x} ptr {machine.long(0x800052A0):#x}")

    # ---- RIFT v0.45 (the release review's F-B3): the filter setter's change onto 6..10 opens FRQ2 and zeroes RES2 ----
    if "glass_fset" in lay:
        snd = kit + 52 + SOUND_STRIDE * 6
        keep = machine.read(snd + 0xA6, 4), machine.read(snd + 0xDF, 1)
        got = []
        for new, old_, want_set in ((7, 0, True), (6, 2, True), (8, 7, False), (0, 9, False), (11, 0, False), (5, 4, False)):
            machine.write(snd + 0xA6, bytes.fromhex("00004000"))     # SUS 0, REL 64 (the init sound's)
            uc.reg_write(K.UC_M68K_REG_A0, snd)
            uc.reg_write(K.UC_M68K_REG_D2, new)
            uc.reg_write(K.UC_M68K_REG_D5, old_)
            call(lay["glass_fset"])
            w = machine.read(snd + 0xA6, 4)
            ok_ = machine.read(snd + 0xDF, 1)[0] == new and (w == (bytes.fromhex("7f000000") if want_set else bytes.fromhex("00004000")))
            got.append((new, old_, w.hex(), ok_))
        machine.write(snd + 0xA6, keep[0])
        machine.write(snd + 0xDF, keep[1])
        check("RIFT v0.45: the filter setter stores the type; a change onto 6..10 from another filter sets FRQ2 (SUS) to 127 "
              "and RES2 (REL) to 0, a change between them or elsewhere leaves both", all(g[3] for g in got), f"{got}")

    # ---- RIFT v0.17: SRC BUS: the chosen tracks, kept in the sound; the take's source word ---------
    if "bus_mask" in lay:
        flex_bits = sum(1 << k for k in range(16) if call(lay["rt_is_bounce"], k)[0] & 0xFF)
        m0 = call(lay["bus_mask"], T)[0]
        check("RIFT v0.17: BUS by default: every track but the FLEX ones", m0 == 0xFFFF & ~flex_bits,
              f"{m0:#06x} (FLEX {flex_bits:#06x})")
        call(lay["bus_toggle"], T, 3)                  # [TRIG 4] on REC BUS: track 4 out
        call(lay["bus_toggle"], T, 9)                  # [TRIG 10]: out
        m1, st1 = call(lay["bus_mask"], T)[0], call(lay["bus_stored"], T)[0]
        call(lay["fx_set"], T, 1, 2)                   # CHAN R and R.LEN 1 again: the bus kept
        call(lay["fx_set"], T, 2, 1)
        m2_, ch = call(lay["bus_mask"], T)[0], call(lay["fx_get"], T, 1)[0]
        call(lay["fx_set"], T, 1, 0)
        check("RIFT v0.17: [TRIG 4] and [TRIG 10] take tracks 4 and 10 out, stored in the sound; CHAN and "
              "R.LEN set again keep it", m1 == m0 & ~(1 << 3 | 1 << 9) and st1 == m1 and m2_ == m1 and ch == 2,
              f"{m1:#06x} stored {st1:#06x} after {m2_:#06x} chan {ch}")
        call(lay["fx_set"], T, 0, 18)                  # SRC BUS
        gen0 = L("rt_gen")
        passes(1)
        w2 = machine.long(lay["rt_w"] + 8)
        check("RIFT v0.17: a take from SRC BUS sends source 18 with the bus's tracks in bits 16..31",
              L("rt_gen") != gen0 and w2 == 18 | m1 << 16, f"{w2:#010x} gen +{L('rt_gen') - gen0}")
        # 0.62-t23: a take saved with FUNC + YES carries its level: which take is of MAIN or IN (the DSP's own mark is for those two)
        of_main = {}
        for src_ in (18, 1, 0, 2):
            call(lay["fx_set"], T, 0, src_)
            gen0 = L("rt_gen")
            passes(1)
            call(lay["rt_take_handover"], T, STACK_TOP - 0x1000, STACK_TOP - 0xFF0)      # (as FUNC + YES takes it: rec.c bn_save)
            of_main[src_] = (L("rt_gen") != gen0, machine.long(lay["rt_w"] + 8) & 0xFF, call(lay["rt_take_main"], T)[0])
        check("0.62-t23: the take a FLEX track plays is known to be of MAIN or IN, or not",
              of_main == {18: (True, 18, 0), 1: (True, 1, 1), 0: (True, 0, 1), 2: (True, 2, 0)}, of_main)
        call(lay["fx_set"], T, 0, 0)
    put32(VOICE_SOUND + 4 * 0, 0)
    put32(FRAMES, frames0)                             # the clock back where the UI left it


    # ---- the LED compose's site is ours (FLEX REC's recorder trigs on the [TRIG] LEDs) -----------
    led_site = machine.read(0x4002C880, 6)
    check("the LED compose's site is ours (recorder trigs on the [TRIG] LEDs while FLEX REC is up)",
          led_site != bytes.fromhex("4eb94011d3b2"), led_site.hex())

    # ---- record 244: FLEX's BUF (01..08) on FLEX, stock's text elsewhere ----------------------
    REC244 = 0x401F7F94 + 60 * 244
    stock_f = machine.long(REC244 + 0x34)
    fs = []
    for kind in (13, 4, 0, 2):                         # FLEX, ONESHOT, a stock machine, SID
        call(lay["smp_formats"], kind)
        fs.append(machine.long(REC244 + 0x34))
    check("record 244 reads BUF on FLEX only (stock's text on ONESHOT, a stock machine, SID)",
          fs[0] != stock_f and all(f == stock_f for f in fs[1:]), f"{[hex(f) for f in fs]} stock {stock_f:#x}")
    call(lay["smp_formats"], 0)

    # ---- v0.45: SAMP never glides (the owner, v0.44: scrolling SAMP past the loaded samples,
    # trigs played the last loaded one). Track 1 ONESHOT, slots 0..2 loaded; SAMP moves from 2 to
    # 10 (past them) with the smoother still at 2: what the voice hears is 10 at once, not the
    # smoother's glide mapped onto the loaded slots (slot 2, SAMP 3, before the fix)
    T1, ONESHOT_TY, SAMP_SLOT, VOICE_SOUND = 1, 8, 43, 0x800052A8
    MIRROR = 0x800068E4
    import dnfw.waverider.dsp as DSPL
    for k in range(3):
        machine.write(DIR + 8 + 16 * k, struct.pack("<IIfI", DSPL.SMP_POOL_DDR + SM.DATA_OFFSET + 0x10000 * k,
                                                    4800, 1.0, 1))
    type_put(T1, ONESHOT_TY)
    snd1 = kit + 52 + SOUND_STRIDE * T1
    put32(VOICE_SOUND + 4 * T1, snd1)
    tgt = SRC + 34 + 202 * T1 + 2 * SAMP_SLOT
    mir = MIRROR + 34 + 202 * T1 + 2 * SAMP_SLOT
    st = STATE + 4 * (101 * T1 + 17 + SAMP_SLOT)
    ctl_put(T1, SAMP_SLOT, 2)
    put16(tgt, 2 << 8)
    put16(mir, 2 << 8)
    put32(st, (2 << 8) << 16)
    frame()
    heard0 = struct.unpack(">H", machine.read(mir, 2))[0] >> 8
    ctl_put(T1, SAMP_SLOT, 10)
    put16(tgt, 10 << 8)                                # the sound's SAMP; the smoother's state still at 2
    seen = []
    for _ in range(6):
        frame()
        seen.append(struct.unpack(">H", machine.read(mir, 2))[0] >> 8)
    check("SAMP past the loaded slots is heard at once, never a loaded one in its place "
          "(v0.45: the smoother's glide was taken for modulation)",
          heard0 == 2 and all(s == 10 for s in seen), f"before {heard0}, after {seen}")
    put32(VOICE_SOUND + 4 * T1, 0)
    type_put(T1, 0)
    machine.write(DIR + 8, b"\x00" * 16 * 3)

    # ---- 0.62-t18 (the owner's unit): the RECORDER after FLEX REC: its own SRC, CHAN, R.LEN, GAIN, and never FLEX's Q.REC -----
    call(lay["rt_poll"])
    if not machine.long(FRAMES):
        put32(FRAMES, 40_000)
    was_type = machine.read(kit + 52 + SOUND_STRIDE * T + 0xDE, 1)[0]
    type_put(T, BOUNCE)
    put32(SEQ_PLAYING, 1)

    def at_step(s):
        machine.write(TRACK_CUR, bytes([s]))
        for _ in range(2):
            put32(FRAMES, machine.long(FRAMES) + 1)
            frame()
    OWN = dict(rec_src=1, rec_chan=2, rec_rlen=12, rec_gain=5)
    FLEX = dict(rec_src=4, rec_chan=1, rec_rlen=32, rec_gain=-6)
    for k_, v_ in OWN.items():
        setv(k_, v_)
    for slot_, v_ in ((0, 4), (1, 1), (2, 32), (3, -6), (4, 8)):     # (rec.c's FX_SRC, FX_CHAN, FX_RLEN, FX_GAIN, FX_QREC: 8 PLEN)
        call(lay["fx_set"], T, slot_, v_)
    sgn = lambda x: x - (1 << 32) if x >> 31 else x      # noqa: E731
    now_ = lambda: {k: sgn(L(k)) for k in OWN}           # noqa: E731
    setv("rec_overlay", 1)
    setv("rec_phase", 0)
    call(lay["rec_poll"])
    up = (call(lay["bn_active"])[0], now_(), L("rt_qrec"))
    check("FLEX REC up: its track's settings and Q.REC PLEN (the control: Q.REC stays set after it, as on the unit)",
          up == (1, FLEX, 8), f"{up}")
    type_put(T, 8)                                     # the track's machine changed: the plain RECORDER
    call(lay["rec_poll"])
    check("the RECORDER's own SRC, CHAN, R.LEN and GAIN are back", now_() == OWN and call(lay["bn_active"])[0] == 0, f"{now_()}")
    at_step(6)                                         # the sequencer plays, between two boundaries
    c0, w0 = L("smp_cmds"), call(lay["rt_q_waiting"])[0]
    call(lay["rec_yes"])
    c1, w1 = L("smp_cmds"), call(lay["rt_q_waiting"])[0]
    check("YES on a normal track starts at once: a command sent, nothing waiting, Q.REC still PLEN",
          L("rt_qrec") == 8 and machine.long(SEQ_PLAYING) == 1 and c1 == c0 + 1 and (w0, w1) == (0, 0),
          f"commands {c0} -> {c1}, waiting {w0} -> {w1}, qrec {L('rt_qrec')}")
    # PLEN with the pattern in PER TRACK mode and no master length: a bar, not a wait without end
    machine.write(pat + PAT_MODE, b"\x01")
    put16(pat + PAT_LENGTH, 1)
    qw = machine.alloc(24)
    machine.write(qw, struct.pack(">6I", 0x0101, 2, 1, 0, 33, 5 << 24 | 4800))
    call(lay["rt_q_set"], qw)
    q0 = L("rt_qfired")
    for s in range(17, 34):
        put16(0x42C5A91C, s)                           # (rectrig.c SEQ_COUNTER)
        at_step(s % 16)
    check("PLEN with no master length goes on the next bar", L("rt_qfired") == q0 + 1, f"{q0} -> {L('rt_qfired')}")
    machine.write(pat + PAT_MODE, b"\x00")
    put16(pat + PAT_LENGTH, 16)
    type_put(T, was_type)
    put32(SEQ_PLAYING, 0)
    setv("rec_overlay", 0)
    setv("rt_qrec", 0)
    for slot_ in range(5):
        call(lay["fx_set"], T, slot_, 0)

    faults = getattr(machine.m, "faults", [])[faults0:]
    check("no memory faults", not faults, faults[:3])

    # ---- the RECORDER through the panel (last: it changes the UI) ----------------------------
    if a.png_dir:
        from emulib.panel import Panel                         # noqa: PLC0415
        panel = Panel(machine, png_dir=a.png_dir)

        def key(code):
            return ((code - 1) // 8, (code - 1) % 8)
        put32(SEQ_PLAYING, 0)
        panel.settle(5_000_000)
        # v0.45: the trig LEDs (stock's LedManager, docs/leds.md: modes at +40, palette values at
        # +256, 4 bytes an LED; the trig keys are ids 26..41) -- stock's before the panel opens
        LM_PTR = 0x446478E0

        def leds():
            lm = machine.long(LM_PTR)
            return [(machine.long(lm + 40 + 4 * i), machine.long(lm + 256 + 4 * i)) for i in range(26, 42)] if lm else []

        def leds_whole():
            """the trig LEDs once a refresh has finished (v0.46): the compose clears every LED, then
            the views set theirs one by one, so a read inside a refresh sees the last ones (0, 0); the
            unit shows them only after it. Up to 20 short settles until none is still cleared"""
            got = leds()
            for _ in range(20):
                if got and all(v != (0, 0) for v in got):
                    break
                panel.settle(1_000_000)
                got = leds()
            return got
        led_stock = leds_whole()
        call(lay["rec_combo"])                              # FUNC + VOICE on the FLEX track
        panel.settle(10_000_000)
        panel.screen("flex_rec")
        check("FUNC + VOICE on the FLEX track opens FLEX REC",
              L("rec_overlay") == 1 and L("rec_phase") == 0 and call(lay["bn_active"])[0] & 0xFF == 1,
              f"overlay {L('rec_overlay')}, phase {L('rec_phase')}, bn_active {call(lay['bn_active'])[0]}")
        led_up = leds_whole()
        check(".. and the trig LEDs show its recorder trigs (not stock's)", led_up != led_stock,
              f"{led_up[:4]} vs {led_stock[:4]}")
        # v0.53 (a tester): the page LEDs (ids 42..49) follow FLEX REC's page, as stock's follow the edited
        # page in grid recording (docs/leds.md): a 64-step pattern, PAGE twice -> page 3 green
        def pg_leds():
            lm = machine.long(LM_PTR)
            got = [(machine.long(lm + 40 + 4 * i), machine.long(lm + 256 + 4 * i)) for i in range(42, 50)] if lm else []
            for _ in range(20):
                if got and all(v != (0, 0) for v in got):
                    break
                panel.settle(1_000_000)
                got = [(machine.long(lm + 40 + 4 * i), machine.long(lm + 256 + 4 * i)) for i in range(42, 50)]
            return got
        put16(pat + PAT_LENGTH, 64)
        panel.settle(10_000_000)
        pg0 = pg_leds()
        panel.tap(key(22))
        panel.tap(key(22))
        panel.settle(10_000_000)
        pg2 = pg_leds()
        want0 = [(2, 33)] + [(2, 10)] * 3 + [(2, 2)] * 4
        want2 = [(2, 10)] * 2 + [(2, 33), (2, 10)] + [(2, 2)] * 4
        check("v0.53: the page LEDs follow FLEX REC's page (64 steps: page 1 green, PAGE twice: page 3 "
              "green; the other pages dim red, past the length near-off)",
              L("bn_page") == 2 and pg0 == want0 and pg2 == want2, f"bn_page {L('bn_page')}, {pg0} then {pg2}")
        put16(pat + PAT_LENGTH, 16)
        panel.settle(5_000_000)
        # (NO through the keys is emu_coupled_flex.py's check, on the firmware's own sequencer: here
        # the sequencer's interrupt was driven by hand above, and stock then takes this NO as its own)
        call(lay["rec_combo"])                              # FUNC + VOICE again: closes
        panel.settle(10_000_000)
        check("FUNC + VOICE again closes it", L("rec_overlay") == 0)

        # ---- RIFT v0.38 (the v0.36 review's M-B1): TRK + CLEAR on the FLEX track: BUF back at 01 ----
        snd_t = kit + 52 + SOUND_STRIDE * T
        was_buf = machine.read(snd_t + 20 + 2 * 35, 2)
        put16(snd_t + 20 + 2 * 35, 3 << 8)
        call(lay["fsc_cleared"], T)
        panel.settle(2_000_000)
        buf_after = int.from_bytes(machine.read(snd_t + 20 + 2 * 35, 2), "big")
        check("RIFT v0.38: TRK + CLEAR on a FLEX track puts BUF back at 01 (its own control: BUF 04 before)",
              buf_after == 0, f"BUF word {buf_after:#06x} after the clear")
        machine.write(snd_t + 20 + 2 * 35, was_buf)

        # ---- RIFT v0.17: PLATEAU (type 24) on track 7: its defaults and BUS, its BUS page --------
        if "px_on" in lay:
            from dnfw.plateau import machines as PLM            # noqa: PLC0415
            TP, UI_TRACK = 6, 0x42431A6C                        # (UI_TRACK_B: one byte)
            ui_was = machine.read(UI_TRACK, 1)
            snd_p = kit + 52 + SOUND_STRIDE * TP
            type_put(TP, PLM.TYPE)
            call(lay["fsc_cleared"], TP)                        # TRK + CLEAR's (and MACHINE SEL's) defaults
            panel.settle(5_000_000)

            def pmask():
                v = [machine.read(snd_p + 20 + 2 * sl, 2)[0] for sl in PLM.MASK_SLOTS]
                return PLM.mask_of(v)
            words = [int.from_bytes(machine.read(snd_p + 20 + 2 * PLM.SLOTS[c][1], 2), "big") for c in PLM.CONTROLS]
            dw = PLM.default_words()
            flexb = sum(1 << k for k in range(16) if call(lay["rt_is_bounce"], k)[0] & 0xFF)
            want0 = 0xFFFF & ~flexb & ~(1 << TP)
            m0, d0 = call(lay["bus_mask"], TP)[0] & 0xFFFF, call(lay["plt_default_mask"], TP)[0] & 0xFFFF
            check("RIFT v0.17: a PLATEAU track starts at its own defaults, its BUS every track but FLEX's, the FX "
                  "tracks and its own, in its three records", words == [dw[c] for c in PLM.CONTROLS]
                  and m0 == d0 == want0 == pmask(), f"bus {m0:#06x} default {d0:#06x} want {want0:#06x} "
                  f"records {pmask():#06x}; words {[hex(x) for x in words][:4]}")
            fm = call(lay["bus_mask"], T)[0] & 0xFFFF
            st_f = call(lay["bus_stored"], T)[0] & 0xFFFF
            check("RIFT v0.17: FLEX's BUS by default leaves the PLATEAU track out too",
                  st_f != 0 or not fm >> TP & 1, f"flex bus {fm:#06x} (stored {st_f:#06x})")
            machine.write(UI_TRACK, bytes([TP]))
            panel.settle(5_000_000)
            call(lay["rec_combo"])                              # FUNC + VOICE on the PLATEAU track
            panel.settle(10_000_000)
            panel.screen("plateau_bus")
            check("RIFT v0.17: FUNC + VOICE on a PLATEAU track opens its BUS page, not the RECORDER",
                  L("px_on") == 1 and L("rec_overlay") == 0, f"px_on {L('px_on')}, overlay {L('rec_overlay')}")
            led_p = leds_whole()
            lit = [k for k, (mode, _v) in enumerate(led_p) if mode == 2]
            check(".. its [TRIG] LEDs lit for the tracks in its BUS", lit == [k for k in range(16) if m0 >> k & 1],
                  f"lit {lit}")
            # (after a tap the UI task is mid-flight: a call from here need not come back (it stopped in
            # stock's 0x4011eb0e, D0 garbage), so what the taps did is read from memory: the records)
            panel.tap(key(25 + 2))                              # [TRIG 3]: track 3 out
            panel.settle(5_000_000)
            m1 = pmask()
            panel.tap(key(25 + TP))                             # [TRIG 7]: its own track: refused
            panel.settle(5_000_000)
            m2_ = pmask()
            panel.tap(key(25 + 0))                              # [TRIG 1]: the FLEX track in
            panel.settle(5_000_000)
            m3 = pmask()
            check(".. [TRIG 3] takes track 3 out, [TRIG 7] (its own) is refused, [TRIG 1] puts the FLEX track "
                  "in, each in its records", m1 == m0 & ~(1 << 2) and m2_ == m1 and m3 == m1 | 1,
                  f"{m0:#06x} -> {m1:#06x} -> {m2_:#06x} -> {m3:#06x}")
            panel.tap(key(12))                                  # NO: back
            panel.settle(10_000_000)
            check(".. NO closes it", L("px_on") == 0, f"px_on {L('px_on')}")
            call(lay["rec_combo"])
            panel.settle(5_000_000)
            machine.write(UI_TRACK, bytes([5]))                 # another track: it lets go
            panel.settle(10_000_000)
            check(".. and it closes when the track changes", L("px_on") == 0, f"px_on {L('px_on')}")
            machine.write(UI_TRACK, ui_was)
            type_put(TP, 0)
            panel.settle(5_000_000)
        # (v0.50: FLEX REC's knobs C and G, and the SYN page's BUF, are emu_coupled_flex.py's links 1e,
        # 1f, 8: here a knob turned on a FLEX track sent the UI task through this harness's SENTINEL
        # -- stock's event loop jumped to 0x46a20400, the crash dump -- on v0.49's build as on v0.50's,
        # with the panel opened by a call or by writes; the coupled test drives the firmware's own
        # interrupts and keys)

        # ---- v0.44 F1: the plain RECORDER (an ONESHOT track): CHAN as its own L/R icon over
        # SRC (the same place on the BOUNCE panel); knob B turns it L+R -> L -> R
        type_put(T, 8)                                      # ONESHOT (the UI reads the kit's sound)
        put32(lay["rec_overlay"], 1)                        # (a write, not a call: the UI task keeps the CPU)
        put32(lay["rec_phase"], 0)
        put32(lay["rec_chan"], 0)
        put32(lay["smp_overlay_dirty"], 1)
        panel.settle(10_000_000)
        panel.screen("recorder_chan_lr")
        panel.push_and_turn(1, 1, times=6)                  # knob B, a few detents up
        panel.settle(10_000_000)
        panel.screen("recorder_chan_l")
        check("knob B on the RECORDER turns CHAN (L+R -> L)", L("rec_chan") == 1, f"chan {L('rec_chan')}")
        check("the RECORDER is up on the ONESHOT track, phase REC", L("rec_overlay") == 1 and L("rec_phase") == 0)

        # ---- v0.44 F2: FILE NAME: UP/DOWN scroll the character at the cursor, LEFT/RIGHT move it
        put32(lay["rec_phase"], 2)                          # PH_NAME
        machine.write(lay["nm_text"], b"A\0\0\0\0\0\0\0")
        put32(lay["nm_cur"], 0)
        put32(lay["smp_overlay_dirty"], 1)
        panel.settle(10_000_000)
        panel.screen("file_name")
        panel.tap(key(11))                                  # UP
        panel.settle(10_000_000)
        ch1 = machine.read(lay["nm_text"], 1)
        check("UP on FILE NAME steps the character at the cursor on (A -> B)", ch1 == b"B", f"{ch1!r}")
        panel.tap(key(14))                                  # DOWN
        panel.settle(10_000_000)
        panel.tap(key(14))
        panel.settle(10_000_000)
        ch2 = machine.read(lay["nm_text"], 1)
        check("DOWN steps it back (B -> A -> space)", ch2 == b" ", f"{ch2!r}")
        panel.tap(key(15))                                  # RIGHT: the cursor moves
        panel.settle(10_000_000)
        check("RIGHT moves the cursor", L("nm_cur") == 1, f"cur {L('nm_cur')}")
        panel.tap(key(12))                                  # NO: the name as it is -> ASSIGN
        panel.settle(10_000_000)
        check("NO on FILE NAME goes on to ASSIGN", L("rec_phase") == 3, f"phase {L('rec_phase')}")
        panel.tap(key(12))                                  # NO: skip
        panel.settle(10_000_000)
        check("NO on ASSIGN: back to the RECORDER", L("rec_phase") == 0, f"phase {L('rec_phase')}")
        put32(lay["rec_overlay"], 0)
        put32(lay["smp_overlay_dirty"], 1)
        type_put(T, BOUNCE)
    # v0.47: the Monomachine's TUNE (knob H, record 240): its header text a signed knob
    # (-64..+63, 0 in tune), not stock's percentage; FUNC + turn steps by semitones (32)
    # RIFT v0.31: MACHINE SEL offers no Monomachine machine and their FUNC and text paths went with them, so
    # there record 240's text must be stock's on every kind (the mod's checks run only while one is offered)
    from dnfw.mnm import machines as _MM          # noqa: PLC0415
    from dnfw.waverider import coldfire as _CF    # noqa: PLC0415
    mnm_offered = any(t in _CF.LIST_NEW for t in _MM.TYPES)
    if "smp_quant" in lay and not mnm_offered:
        REC240 = 0x401F7F94 + 60 * 240
        stock_t = machine.long(REC240 + 0x34)
        texts = []
        for k in (0, 1, 2):
            call(lay["smp_formats"], k)
            texts.append(machine.long(REC240 + 0x34))
        call(lay["smp_formats"], 0)
        check("RIFT: record 240's text is stock's on every kind (no Monomachine machine offered)",
              all(t == stock_t for t in texts), f"{[hex(t) for t in texts]}, want {stock_t:#x}")
    if "smp_quant" in lay and mnm_offered:
        REC240 = 0x401F7F94 + 60 * 240
        stock_t = machine.long(REC240 + 0x34)
        call(lay["smp_formats"], 2)                          # SID 6581 (type 6, kind 2)
        f_t = machine.long(REC240 + 0x34)
        tt = []
        for v in (0, 25, 50, 75, 100):
            machine.write(SENTINEL + 0x100, bytes(16))
            call(f_t, v << 8, SENTINEL + 0x100)
            tt.append(machine.read(SENTINEL + 0x100, 8).split(b"\0")[0].decode("latin-1"))
        check("v0.47: the Monomachine's TUNE reads -64..+63, 0 in tune (not a percentage)",
              f_t != stock_t and tt == ["-64", "-32", "0", "+31", "+63"], f"{tt}")
        call(lay["smp_formats"], 1)                          # PERC (record 240 is its PD1)
        f_p = machine.long(REC240 + 0x34)
        call(lay["smp_formats"], 0)
        f_s = machine.long(REC240 + 0x34)
        check("v0.47: record 240's text is stock's on PERC and stock machines", f_p == stock_t and f_s == stock_t,
              f"perc {f_p:#x}, stock {f_s:#x}, want {stock_t:#x}")
        snd = SENTINEL + 0x200                               # a sound: type SID, TUNE (slot 29) in tune
        machine.write(snd, bytes(0x100))
        machine.write(snd + 0xDE, bytes([6]))
        TSLOT = 29

        def func_turn(d, v):
            put16(snd + 0x14 + 2 * TSLOT, v)
            put32(lay["smp_func_held"], 1)
            put32(lay["smp_knob_d"], d & 0xFFFFFFFF)
            put32(lay["smp_knob_at"], machine.long(FRAMES))
            r = call(lay["smp_quant"], snd, TSLOT, (v + (0x100 if d > 0 else -0x100)) & 0xFFFF, 240)[0] & 0xFFFF
            put32(lay["smp_func_held"], 0)
            return r

        def kn(v):
            c = v >> 8
            return (c * 254 + 100) // 200 - 64
        v, up, down = 50 << 8, [], []
        for _ in range(3):
            v = func_turn(1, v)
            up.append(kn(v))
        for _ in range(5):
            v = func_turn(-1, v)
            down.append(kn(v))
        check("v0.47: FUNC + turn on the Monomachine's TUNE steps by semitones (+1 semitone is the knob "
              "+33 or +31: the record has no +32)", up == [33, 63, 63] and down == [31, 0, -32, -64, -64],
              f"up {up}, down {down}")
        put16(snd + 0x14 + 2 * TSLOT, 50 << 8)
        put32(lay["smp_knob_d"], 1)
        put32(lay["smp_knob_at"], machine.long(FRAMES))
        plain = call(lay["smp_quant"], snd, TSLOT, 51 << 8, 240)[0] & 0xFFFF
        check("v0.47: without FUNC, TUNE turns as before (the value as written)", plain == 51 << 8, f"{plain:#x}")
    ok = all(c["ok"] for c in report["checks"].values())
    report["ok"] = ok
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    n = len(report["checks"])
    print(("PASS" if ok else "FAIL") + f": {sum(c['ok'] for c in report['checks'].values())}/{n} checks", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())