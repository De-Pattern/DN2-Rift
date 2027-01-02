"""v0.48 (owner, 2026-11-09: no text outside its place; every value of a control at one place and
size): the RECORDER drawn in every state its centre box has, and R.LEN through MAX and its step
counts, on the real screen (the emulator's untorn frame). Every lit pixel between the SRC column
and the THRES column is the box's dotted border (the same in every state) or inside the box; the
gutters either side stay dark; R.LEN's values share one line (the same top and bottom row) inside
their 32-pixel column. v0.51: FLEX REC SETUP's state column inside its 21 pixels in every state.""" 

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
PLT = 24                                  # RIFT v0.17: PLATEAU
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

    T = 0
    kit = machine.long(KIT)
    machine.write(kit + 52 + SOUND_STRIDE * T + 0xDE, bytes([8]))   # an ONESHOT track: the plain RECORDER
    machine.write(SM.MIRROR + 8, b"\x00" * 16 * SM.POOL_SLOTS)
    setv("smp_dir_ok", 1)
    from emulib.panel import Panel                             # noqa: PLC0415
    panel = Panel(machine, png_dir=a.png_dir or "out/rectext")
    panel.settle(5_000_000)
    put32(lay["rec_overlay"], 1)
    put32(lay["rec_phase"], 0)

    def show(name, heard=True, **vals):
        for k, v in vals.items():
            put32(lay[k], v)
        for _ in range(6):                                 # (rec_poll leaves these be: no DSP here)
            if heard:
                put32(lay["rec_heard"], machine.long(FRAMES) + 1)
            put32(lay["smp_overlay_dirty"], 1)
            panel.settle(2_000_000)
        panel.screen(name)
        return set(panel.panel.lit(bytes(panel.capture.frames[-1]))) if panel.capture.frames else set()

    # the box (smp_page.c rec_screen_draw: x 29..97, y 22..48, drawn bottom-up): screen rows 15..41
    BX0, BX1, R0, R1 = 29, 97, 63 - 48, 63 - 22

    def on_border(x, y):
        return (x in (BX0, BX1) and R0 <= y <= R1) or (y in (R0, R1) and BX0 <= x <= BX1)

    big = 999 * 96000
    states = [
        ("no_dsp", dict(heard=False, rec_state=0, rec_link=0, rec_room=big)),
        ("no_link", dict(rec_state=0, rec_link=-1, rec_room=big)),
        ("no_room", dict(rec_state=0, rec_link=0, rec_room=0, rec_dest=0)),
        ("armed_thres", dict(rec_state=1, rec_link=0, rec_rstrt=0)),
        ("armed_play", dict(rec_state=1, rec_link=0, rec_rstrt=1)),
        ("ready", dict(rec_state=0, rec_link=0, rec_room=big, as_done=-1, rec_saved_slot=-1)),
        ("on_trk", dict(rec_state=0, rec_link=0, rec_room=big, as_done=15, rec_saved_slot=122)),
        ("again_full", dict(rec_state=3, rec_link=0, rec_room=big, as_done=-1, rec_saved_slot=122, smp_rs_last=2, smp_rs_for=122)),
        ("again_saved", dict(rec_state=3, rec_link=0, rec_room=big, as_done=-1, rec_saved_slot=122, smp_rs_last=1, smp_rs_for=122)),
        # RIFT v0.36 (the v0.35 review's B6): the take's own store's answer, SAVING until it has one
        ("again_saving", dict(rec_state=3, rec_link=0, rec_room=big, as_done=-1, rec_saved_slot=122, smp_rs_last=0, smp_rs_for=122)),
        ("again_in_pool", dict(rec_state=3, rec_link=0, rec_room=big, as_done=-1, rec_saved_slot=122, smp_rs_last=1, smp_rs_for=121)),
        ("again_not_saved", dict(rec_state=3, rec_link=0, rec_room=big, as_done=-1, rec_saved_slot=122, smp_rs_last=3, smp_rs_for=122)),
        # RIFT v0.46 (the v0.46 review's F-B2): CUT n.nS, R.LEN's 64 steps over a second's room (last: rec_rlen stays)
        ("cut", dict(rec_state=0, rec_link=0, rec_room=96000, rec_rlen=64, as_done=-1, rec_saved_slot=-1)),
    ]
    border0, bad = None, {}
    for name, v in states:
        v = dict(v)                                       # (v0.59: kept for MON's pass below)
        heard = v.pop("heard", True)
        px = show("rec_" + name, heard, **v)
        border = {p for p in px if on_border(*p)}
        if border0 is None:
            border0 = border
        out = sorted(p for p in px if 27 <= p[0] <= 100 and R0 - 1 <= p[1] <= R1 + 1
                     and not on_border(*p) and not (BX0 < p[0] < BX1 and R0 < p[1] < R1))
        if out or border != border0:
            bad[name] = (out[:6], len(border ^ border0))
    check("every centre-box message of the RECORDER stays inside its box (no pixel in the gutters, "
          "the dotted border untouched) in all " + str(len(states)) + " states", not bad, bad)

    # v0.59 MON (C): "MON" in the box's top right corner (x 82..96, y 43..47: screen rows 16..20)
    # when on, in every state: drawn there and only there, over nothing any state draws there, the
    # box and the gutters as above; off (every state above) nothing there. (The label's first
    # column is x 82, inside the box: BX0 29 < 82, the border at 97 untouched.)
    MX0, MX1, MR0, MR1 = 82, 96, 63 - 47, 63 - 43
    mon_bad, mon_seen, base = {}, 0, {}
    for name, v in states:
        v = dict(v)
        heard = v.pop("heard", True)
        off = show("mon0_" + name, heard, rec_mon=0, **v)
        on = show("mon1_" + name, heard, rec_mon=1, **v)
        added = on - off
        corner = {q for q in off if MX0 <= q[0] <= MX1 and MR0 <= q[1] <= MR1}
        outside = sorted(q for q in added if not (MX0 <= q[0] <= MX1 and MR0 <= q[1] <= MR1))
        mon_seen += bool(added)
        border = {q for q in on if on_border(*q)}
        if not added or outside or corner or (off - on) or border != border0:
            mon_bad[name] = (len(added), outside[:4], sorted(corner)[:4], len(off - on))
        base[name] = len(added)
    put32(lay["rec_mon"], 0)
    check("v0.59: MON drawn in the box's top right corner in all " + str(len(states)) + " states, over "
          "nothing else, the border untouched; nothing there with MON off", not mon_bad and mon_seen == len(states),
          mon_bad or base)

    # RIFT v0.46 (F-B2): CUT is drawn when R.LEN asks for more than the room (the same R.LEN with room to spare
    # draws the free time instead: the box differs), and with room no CUT (the control: the box as at R.LEN 0)
    in_box = lambda q: BX0 < q[0] < BX1 and R0 < q[1] < R1          # noqa: E731
    cut = {q for q in show("cut_small", True, rec_state=0, rec_link=0, rec_room=96000, rec_rlen=64, as_done=-1,
                                rec_saved_slot=-1) if in_box(q)}
    roomy = {q for q in show("cut_roomy", True, rec_state=0, rec_link=0, rec_room=big, rec_rlen=64, as_done=-1,
                                  rec_saved_slot=-1) if in_box(q)}
    plain = {q for q in show("cut_plain", True, rec_state=0, rec_link=0, rec_room=big, rec_rlen=0, as_done=-1,
                                  rec_saved_slot=-1) if in_box(q)}
    check("v0.46: CUT drawn in the box when R.LEN (64 steps) asks for more than a second's room; with room to "
          "spare the same R.LEN draws what R.LEN 0 draws", bool(cut) and cut != roomy and roomy == plain,
          f"cut {len(cut)} px, roomy {len(roomy)}, plain {len(plain)}")
    put32(lay["rec_rlen"], 0)

    # 0.62-t25 (Q-R-10): SRC MAIN with the mix held down by stock's INT TO MAIN (its bytes 0x80005361: 0 OFF, 1 AUTO, 2 ON, and
    # 0x80005360, the USB host's) says MAIN IS OFF in the box; SRC IN, ON, or AUTO with no host draw what they drew
    was = machine.uc.mem_read(0x80005360, 2)
    seen, moff_bad = {}, {}
    for nm, v in (("ready", dict(rec_state=0)), ("armed", dict(rec_state=1, rec_rstrt=0)),
                  ("saved", dict(rec_state=3, rec_saved_slot=122, smp_rs_last=1, smp_rs_for=122))):
        for mode, host in ((2, 0), (2, 1), (1, 0), (1, 1), (0, 0)):
            for src in (0, 1):
                machine.write(0x80005360, bytes([host, mode]))
                full = show(f"mainoff_{nm}_{mode}{host}_{src}", True, **{**dict(rec_link=0, rec_room=big, rec_rlen=0, as_done=-1, rec_saved_slot=-1,
                                                                                rec_src=src), **v})
                seen[nm, mode, host, src] = {q for q in full if in_box(q)}
                if sorted(q for q in full if 27 <= q[0] <= 100 and R0 - 1 <= q[1] <= R1 + 1 and not on_border(*q) and not in_box(q)):
                    moff_bad[nm, mode, host, src] = "outside the box"
        base_ = seen[nm, 2, 0, 0]
        for (n_, mode, host, src), px in seen.items():
            if n_ == nm and (px != base_) != (src == 1 and (mode == 0 or (mode == 1 and host == 1))):
                moff_bad[n_, mode, host, src] = "says it" if px != base_ else "does not say it"
    machine.write(0x80005360, bytes(was))
    put32(lay["rec_src"], 0)
    put32(lay["rec_state"], 0)
    check("0.62-t25: SRC MAIN says MAIN IS OFF when stock's INT TO MAIN holds the mix down (OFF, or AUTO with a host), inside the box, "
          "ready, armed and after a take; never with SRC IN, INT TO MAIN ON, or AUTO without a host", not moff_bad, moff_bad or len(seen))

    # R.LEN (x 47, its 32-pixel column 31..62): MAX and step counts on one line
    rows, cols = {}, {}
    for rl in (0, 1, 16, 64, 128):
        px = show(f"rlen_{rl}", True, rec_state=0, rec_link=0, rec_room=big, rec_rlen=rl)
        val = [p for p in px if 28 <= p[0] <= 66 and 44 <= p[1] <= 56]
        rows[rl] = (min(p[1] for p in val), max(p[1] for p in val)) if val else None
        cols[rl] = (min(p[0] for p in val), max(p[0] for p in val)) if val else None
    one_line = len(set(rows.values())) == 1 and None not in rows.values()
    inside = all(c and 31 <= c[0] and c[1] <= 62 for c in cols.values())
    check("R.LEN's MAX and its step counts on one line, the same rows, inside their column", one_line and inside,
          f"rows {rows}, cols {cols}")
    put32(lay["rec_rlen"], 0)
    put32(lay["rec_overlay"], 0)

    # v0.51 (owner: "the EMPTY/RECORDING/READY text here on the top left NEEDS to fit ... account for
    # the longest possible version ... with the max amount of time listed after it"): FLEX REC SETUP's
    # state column (smp_page.c, the screen's left 21 pixels) in every state, the take's length at the
    # DSP's longest (66.0 s). Its pixels stay in x 0..18 (three dark columns before the SRC box at 22),
    # below the title and clear of the '<' arrow; nothing else on the screen changes between states
    machine.write(kit + 52 + SOUND_STRIDE * T + 0xDE, bytes([BOUNCE]))   # a FLEX track
    put32(lay["rt_on"], 1)
    put32(lay["bn_sub"], 1)
    put32(lay["rec_overlay"], 1)
    put32(lay["rec_phase"], 0)
    b = call(lay["rt_buf_of"], T)[0] & 7
    longest = 660 * 9600                                   # 66.0 s (rt_state: tenths = bytes / 9600)

    def flex_state(rbytes=0, rec=False, wait=False, busy=False, clip=False, mute=False):
        for k in range(16):
            put32(lay["rt_rbytes"] + 4 * k, rbytes if k == 2 * b else 0)
        put32(lay["rt_cur"], b if rec else 0xFFFFFFFF)
        put32(lay["rt_cur_end"], machine.long(FRAMES) + 10_000_000 if rec else 0)
        put32(SEQ_PLAYING, 1 if wait else 0)
        put32(lay["rt_req"], T + 1 if wait else 0)
        call(lay["fx_set"], T, 4, 4 if wait else 0)       # Q.REC 8 (FX_QREC) for a waiting take, else OFF
        put32(lay["bn_cleared"], 2 if busy else 0)
        put32(lay["bn_cleared_at"], machine.long(FRAMES) if busy else 0)
        put32(lay["bn_clear_ask"], 0)
        # v0.52: the meter in the column (CLIP at full scale) and H MUTE SRC ON (SRC TRK 3)
        put32(lay["rec_peak"], 32767 if clip else 0)
        put32(lay["rec_heard"], machine.long(FRAMES) + 1 if clip else 0)
        call(lay["fx_set"], T, 0, 4 if mute else 0)       # FX_SRC: TRK3 (2 + 2) or IN
        call(lay["fx_set"], T, 6, 1 if mute else 0)       # FX_MUTE

    fstates = [("empty", {}), ("ready_66s", dict(rbytes=longest)), ("rec_66s", dict(rbytes=longest, rec=True)),
               ("ready_short", dict(rbytes=9600)), ("wait", dict(wait=True)), ("busy", dict(rbytes=longest, busy=True)),
               ("clip_66s", dict(rbytes=longest, clip=True)), ("mute_on", dict(mute=True))]
    shots = {}
    for name, v in fstates:
        flex_state(**v)
        shots[name] = show("flex_setup_" + name, True)
    flex_state()
    put32(SEQ_PLAYING, 0)

    # 0.62-t25 (its review, C3): FLEX REC's trig view (bn_sub 0) with SRC MAIN: its second line says MAIN IS OFF while INT TO MAIN is OFF, and only
    # that line changes; with SRC IN nothing does
    was = machine.uc.mem_read(0x80005360, 2)
    view = {}
    for src in (0, 1):
        for mode in (2, 0):
            call(lay["fx_set"], T, 0, src)
            put32(lay["bn_sub"], 0)
            put32(lay["rec_overlay"], 1)
            machine.write(0x80005360, bytes([0, mode]))
            view[src, mode] = show(f"flex_trigs_src{src}_int{mode}", True)
    machine.write(0x80005360, bytes(was))
    moved = view[1, 2] ^ view[1, 0]
    rows_ = sorted({q[1] for q in moved})
    cols_ = sorted({q[0] for q in view[1, 0] if rows_ and rows_[0] <= q[1] <= rows_[-1]})
    check("0.62-t25: FLEX REC's trig view says MAIN IS OFF on its second line only, inside the screen; nothing with SRC IN",
          bool(moved) and rows_[-1] - rows_[0] <= 6 and cols_[-1] <= 125 and view[0, 2] == view[0, 0], f"rows {rows_[:1]}..{rows_[-1:]}, x to {cols_[-1:]}, IN {len(view[0, 2] ^ view[0, 0])}")
    call(lay["fx_set"], T, 0, 0)
    put32(lay["bn_sub"], 1)

    # RIFT v0.17: REC BUS (smp_page.c, bn_sub 2): sixteen cells, two rows of eight (x0 = 6 + 15 * (k & 7),
    # canvas y1 40 / 21, y0 = y1 - 8; screen row = 63 - y). A track in the bus: its cell filled; out: empty;
    # a FLEX track out: struck (two diagonals). Every lit pixel is the title band (rows <= 9), a cell, its
    # number (the eight rows above it) or the hint (rows >= 52). An empty bus is refused (the mask stays)
    def cell(k):
        x0 = 6 + 15 * (k & 7)
        y1 = 40 if k < 8 else 21
        return x0, y1 - 8, y1

    def interior(k):
        x0, y0, y1 = cell(k)
        return {(x, 63 - y) for x in range(x0 + 1, x0 + 10) for y in range(y0 + 1, y1)}

    def strike(k):
        x0, y0, _ = cell(k)
        return {(x0 + 1 + d, 63 - (y0 + d)) for d in range(1, 8)} | {(x0 + 9 - d, 63 - (y0 + d)) for d in range(1, 8)}

    def placed(p):
        x, r = p
        if r <= 9 or r >= 52:
            return True
        for k in range(16):
            x0, y0, y1 = cell(k)
            if x0 <= x <= x0 + 10 and 63 - y1 - 8 <= r <= 63 - y0:
                return True
        return False

    snd = kit + 52 + SOUND_STRIDE * T
    def bus_shot(name):
        put32(lay["rt_on"], 1)
        put32(lay["bn_sub"], 2)
        put32(lay["rec_overlay"], 1)
        return show("rec_bus_" + name, False)

    def bus_bad(px, mask, flex):
        why = []
        for k in range(16):
            inn = interior(k) & px
            x0, y0, y1 = cell(k)
            border = ({(x, 63 - y) for x in range(x0, x0 + 11) for y in (y0, y1)} |
                      {(x, 63 - y) for y in range(y0, y1 + 1) for x in (x0, x0 + 10)}) - \
                     {(x, 63 - y) for x in (x0, x0 + 10) for y in (y0, y1)}      # (box's corners are rounded)
            if not border <= px:
                why.append(f"cell {k + 1}: its box not whole")
            if mask >> k & 1:
                if inn != interior(k):
                    why.append(f"cell {k + 1}: in, not filled ({len(inn)}/63)")
            elif k in flex:
                if inn != strike(k):
                    why.append(f"cell {k + 1}: FLEX out, not struck")
            elif inn:
                why.append(f"cell {k + 1}: out, {len(inn)} pixels inside")
        stray = sorted(p for p in px if not placed(p))
        if stray:
            why.append(f"stray pixels {stray[:4]}")
        if not {p for p in px if p[1] <= 9}:
            why.append("no title")
        if not {p for p in px if p[1] >= 52}:
            why.append("no hint")
        return why

    t3 = snd - SOUND_STRIDE * T + SOUND_STRIDE * 3 + 0xDE
    t3_was = bytes(uc.mem_read(t3, 1))
    bus = {}
    m0 = call(lay["bus_mask"], T)[0] & 0xFFFF
    bus["default"] = (m0 == 0xFFFE, bus_bad(bus_shot("default"), m0, {T}), f"mask {m0:04x}")
    machine.write(t3, bytes([BOUNCE]))                    # track 4 a FLEX track too: out of the default, struck
    call(lay["bus_toggle"], T, 5)                         # [TRIG 6] and [TRIG 9]: out
    call(lay["bus_toggle"], T, 8)
    m1 = call(lay["bus_mask"], T)[0] & 0xFFFF
    want1 = 0xFFFF & ~(1 << T) & ~(1 << 3) & ~(1 << 5) & ~(1 << 8)
    st1 = call(lay["bus_stored"], T)[0] & 0xFFFF
    bus["edited"] = (m1 == want1 and st1 == want1, bus_bad(bus_shot("edited"), m1, {T, 3}),
                     f"mask {m1:04x}, stored {st1:04x}, wanted {want1:04x}")
    for k in range(16):                                   # down to track 3 alone, then [TRIG 3] once more
        if k != 2 and m1 >> k & 1:
            call(lay["bus_toggle"], T, k)
    call(lay["bus_toggle"], T, 2)
    m2 = call(lay["bus_mask"], T)[0] & 0xFFFF
    bus["one_left"] = (m2 == 1 << 2, bus_bad(bus_shot("one_left"), m2, {T, 3}), f"mask {m2:04x}")
    machine.write(t3, t3_was)
    bad_bus = {k: (ok, why, d) for k, (ok, why, d) in bus.items() if not ok or why}
    # RIFT v0.17: PLATEAU's BUS page (rec.c px_draw, the same drawing, its own screen): track 5 on
    # PLATEAU, FLEX on track 1 (T) and track 4: its own cell struck, FLEX's struck, nothing of the page
    # under it left (the title is its own)
    if "px_on" in lay:
        TPX = 4
        tpx = kit + 52 + SOUND_STRIDE * TPX + 0xDE
        tpx_was = bytes(uc.mem_read(tpx, 1))
        machine.write(tpx, bytes([PLT]))
        machine.write(t3, bytes([BOUNCE]))
        put32(lay["bn_sub"], 0)
        put32(lay["rec_overlay"], 0)
        mp = 0b1010101011100101                              # (as its three records would hold it)
        from dnfw.plateau import machines as PLM             # noqa: PLC0415
        for v, sl in zip(PLM.mask_values(mp), PLM.MASK_SLOTS):
            machine.write(kit + 52 + SOUND_STRIDE * TPX + 20 + 2 * sl, struct.pack(">H", v << 8))
        ui_was = bytes(uc.mem_read(0x42431A6C, 1))            # UI_TRACK_B (one byte): the PLATEAU track's
        machine.write(0x42431A6C, bytes([TPX]))              # (px_poll lets go of another track's)
        put32(lay["px_track"], TPX)
        put32(lay["px_on"], 1)
        mpx = call(lay["bus_mask"], TPX)[0] & 0xFFFF
        px = show("plateau_bus", False)
        why = bus_bad(px, mpx & ~(1 << TPX), {T, 3, TPX})
        if mpx != mp:
            why.append(f"mask {mpx:#06x}, records {mp:#06x}")
        if why:
            bad_bus["plateau"] = (False, why, f"mask {mpx:#06x}")
        put32(lay["px_on"], 0)
        machine.write(0x42431A6C, ui_was)
        machine.write(tpx, tpx_was)
        machine.write(t3, t3_was)
    check("v0.17 REC BUS: sixteen cells in two rows (in: filled, out: empty, a FLEX track out: struck), the "
          "title and the hint, nothing else drawn; the default (every track but FLEX's), an edited mask "
          "(stored in the sound) and an empty bus refused; PLATEAU's BUS page the same, its own screen, its own "
          "track struck (v0.17)", not bad_bus, bad_bus)
    put32(lay["rec_overlay"], 0)
    put32(lay["bn_sub"], 0)
    common = set.intersection(*shots.values()) if shots else set()
    arrow = {p for p in common if p[0] <= 20 and p[1] >= 52}
    bad = {}
    rest0 = {p for p in shots["empty"] if p[0] >= 20}
    for name, px in shots.items():
        col = {p for p in px if p[0] <= 21 and 11 <= p[1] <= 51}       # between the title and the arrow
        why = []
        if any(p[0] > 18 for p in col):
            why.append(f"column past x 18: {sorted(p for p in col if p[0] > 18)[:4]}")
        if {p for p in px if p[0] <= 21 and p[1] <= 10} - common:          # the title's rows: as in every state
            why.append("into the title")
        if {p for p in px if p[0] <= 21 and p[1] >= 52} - common:          # the arrow's rows: only the arrow
            why.append("into the arrow's rows")
        if any(abs(p[0] - q[0]) <= 1 and abs(p[1] - q[1]) <= 1 for p in col for q in arrow):
            why.append("touching the arrow")
        if {p for p in px if p[0] >= 20} != rest0:
            why.append("the rest of the screen changed")
        if not col:
            why.append("nothing drawn")
        if why:
            bad[name] = why
    # v0.52: MUTE ON changes only H's box (SRC's box reads TRK3); its pixels inside H's and A's columns
    mute_px = shots.get("mute_on", set()) ^ shots["empty"]
    if bad.get("mute_on") == ["the rest of the screen changed"] and all(
            20 <= p[0] <= 46 or 97 <= p[0] <= 125 for p in mute_px if p[0] >= 20):
        del bad["mute_on"]
    qrec_box = {p for p in shots["wait"] ^ shots["empty"] if p[0] >= 20}
    for name in ("wait",):                                 # (its Q.REC box reads 8: the setting that makes it wait)
        if bad.get(name) == ["the rest of the screen changed"] and all(45 <= p[0] <= 75 for p in qrec_box):
            del bad[name]
    check("FLEX REC SETUP's state column (EMPTY, READY and REC at 66.0 s, WAIT, BUSY; v0.52 the meter and CLIP, "
          "MUTE ON) inside x 0..18 (three "
          "dark columns before the SRC box), clear of the title and the arrow, the rest of the screen unchanged",
          bool(shots) and not bad, bad)

    # v0.51 (a tester, the owner: TUNE drawn as WaveTone's Osc1 Tune): the sample page's TUNE box (knob A,
    # smp_page.c w_bipolar) as a ruler under a fixed centre tick, octave numbers every 12. At 0, +0.50,
    # -0.01, +12, +60 and -60: every lit pixel in TUNE's column (x 21..45, the box's rows) is the box,
    # its two ticks or inside it; the ruler moves with a fraction (0 and +0.50 differ inside the box)
    machine.write(kit + 52 + SOUND_STRIDE * T + 0xDE, bytes([8]))       # ONESHOT
    tune_at = kit + 52 + SOUND_STRIDE * T + 20 + 2 * 25
    tshots = {}
    for name, w in (("0", 0x4000), ("p050", 0x4080), ("m001", 0x3FFD), ("p12", 0x4C00), ("p60", 0x7C00),
                    ("m60", 0x0400)):
        put16(tune_at, w)
        tshots[name] = show("tune_" + name, False)
    put16(tune_at, 0x4000)
    tcol = {k: {p for p in v if 19 <= p[0] <= 47 and 10 <= p[1] <= 30} for k, v in tshots.items()}
    xs = [p[0] for v in tcol.values() for p in v]
    ys = [p[1] for v in tcol.values() for p in v]
    box = (min(xs), max(xs), min(ys), max(ys)) if xs else None
    inner = {k: {p for p in v if box and box[0] < p[0] < box[1] and box[2] < p[1] < box[3]} for k, v in tcol.items()}
    moved = bool(box) and inner["0"] != inner["p050"] and inner["0"] != inner["p12"]
    within = bool(box) and box[1] - box[0] <= 22 and all(inner[k] for k in inner)
    check("TUNE's ruler (0, +0.50, -0.01, +12, +60, -60) inside its 21-pixel box, drawn in every case, moving "
          "with a fraction", within and moved, f"box {box}, inner pixels {{k: len(v) for k, v in inner.items()}}")

    faults = getattr(machine.m, "faults", [])[faults0:]
    check("no memory faults", not faults, faults[:3])
    ok = all(c["ok"] for c in report["checks"].values())
    report["ok"] = ok
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    n = len(report["checks"])
    print(("PASS" if ok else "FAIL") + f": {sum(c['ok'] for c in report['checks'].values())}/{n} checks", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
