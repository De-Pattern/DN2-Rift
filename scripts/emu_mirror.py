"""The working project's mirror: every machine type survives SAVE then LOAD (v0.81).

    DT2_SECTIONS=../sec111 ../digikit/.venv/bin/python -u scripts/emu_mirror.py \\
        --build out/mirror-build --snapshot ../digikit/out/snapshots/dn2-1.11/ui800M-v014.snap \\
        --scenario roundtrip [--stock] [--json out.json]

**Why** (QA, 2026-12-02, docs/poweron-restore.md): a tester's active project came back from
power-on with its machines reset to FM TONE and its patterns intact. Power-on never reads the
+Drive: it restores the working project from the MIRROR, a RAM image (`0x405cd96c`, 0xc4b114
bytes with its header) that the power-fail routine dumps to one of two eMMC banks. The image is
written by the serialiser `0x400e1494(image, project, 0, -1, progress)` and read back by
`0x400e2a82(project, image, &converted)` (checks, then the deserialiser `0x400e1782`). A sound
whose stored version is not 3, a kit whose version is not 4 or whose tail magic is missing, or a
type outside the LOAD bound comes back as a default FM TONE sound. The emulator has no eMMC, so
the dump and the bank read are out of reach; what the mod could break -- SAVE and LOAD
disagreeing about a sound -- is here.

**roundtrip.** On the booted snapshot with the build installed:

1. serialise the live project into the mirror (a valid image to start from);
2. in the image, give the 32 track sounds of kits 0 and 1 the types -1, 0..TYPES_LAST (stock: -1,
   0..4), cycling;
3. restore it into the live project with `0x400e2a82`, counting the default constructors
   (`0x400e7e66` kit sound, `0x400e7044` kit, `0x400e7d4c` sound): there must be none;
4. clear those 32 type bytes in the image and serialise again: each must hold its type once more,
   with its version long 3, and the kits' version 4 and tail magic `bacef00c`.

The stock image is the control: the same steps with types -1..4.

**type.** A machine change reaches the mirror only through a queued job (`Sound::updateMirror`
with no info: the setter `0x4004cc08` writes the live type, then queues `SAVE(mirror, sound)`,
body `0x4004af2c`); a parameter edit is written at once. Here: MACHINE SEL's own commit
`0x40031880(app + 0xF4, track, type, 1, 1)` on track 0 (a stock type) and track 1 (one of ours),
then the UI run on: the active kit's record in the mirror must hold each type, version 3, and no
other kit record may change. `--block-save` makes the job's body return at once: the negative
control, which must fail.
"""

from __future__ import annotations

import sys as _osport_sys, pathlib as _osport_pl  # noqa: E401
_osport_sys.path.insert(0, str(_osport_pl.Path(__file__).resolve().parents[1] / 'src'))
A = int                              # (the sibling firmware's address map: OS 1.11's addresses as they are)

import argparse
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from emulib.image import differences                    # noqa: E402
from emulib.machine import Machine                      # noqa: E402
from emu_project_load import call                       # noqa: E402
from emulib import bounded                              # noqa: E402

PROJECT = A(0x41218970)              # the live project (the boot's, 0x400bb2c4)
IMAGE = A(0x405CD96C)                # the mirror
SERIALISE = A(0x400E1494)            # (image, project, 0, -1, progress)
RESTORE = A(0x400E2A82)              # (project, image, &converted) -> ok
FAULT_REPORTER = A(0x4011EA6A)
APP = A(0x4018A97A)                  # the app singleton (built on first use)
COMMIT = A(0x40031880)               # MACHINE SEL's commit (model, track, type, 1, 1)
MIRROR_SAVE_JOB = A(0x4004AF2C)      # the queued job's body: SAVE(mirror record, sound)
STACK_TOP, SENTINEL = 0x46A20000, 0x46A20400
DEFAULTS = {A(0x400E7E66): "kit sound default", A(0x400E7044): "kit default",
            A(0x400E7D4C): "sound default", A(0x400E7740): "pattern default"}

KITS_AT, KIT_BYTES = 0xAE0200, 0x2A00
SOUND_AT, SOUND_BYTES = 0x3C, 0x167
TYPE_AT, SVER_AT = 244, 4
KIT_MAGIC_AT = 0x28AB
TRAILER_AT = 0xC4B000


def sound_off(kit, track):
    return KITS_AT + KIT_BYTES * kit + SOUND_AT + SOUND_BYTES * track


def guest(m, fn, *args, limit=60_000_000):
    """FN(ARGS) from the harness, the interrupted context's registers kept -> d0"""
    from unicorn import m68k_const as K
    uc = m.uc
    regs = [getattr(K, f"UC_M68K_REG_{r}{i}") for r in "DA" for i in range(8)]
    saved = [uc.reg_read(r) for r in regs]
    pc0, sr0 = uc.reg_read(K.UC_M68K_REG_PC), uc.reg_read(K.UC_M68K_REG_SR)
    sp = STACK_TOP - 0x200
    m.write(sp, struct.pack(">I", SENTINEL) + b"".join(struct.pack(">I", x & 0xFFFFFFFF) for x in args))
    m.write(SENTINEL, bytes.fromhex("4e714e71"))
    uc.reg_write(K.UC_M68K_REG_A7, sp)
    bounded.run(uc, m.m, fn, SENTINEL, limit)
    d0 = uc.reg_read(K.UC_M68K_REG_D0)
    for r, v in zip(regs, saved):
        uc.reg_write(r, v)
    uc.reg_write(K.UC_M68K_REG_PC, pc0)
    uc.reg_write(K.UC_M68K_REG_SR, sr0)
    m.pc = pc0
    return d0


def kit_types(m):
    """{(kit, track): (type byte, version)} for all 129 kit records of the mirror"""
    blob = m.read(IMAGE + KITS_AT, KIT_BYTES * 129)
    out = {}
    for k in range(129):
        for t in range(16):
            o = KIT_BYTES * k + SOUND_AT + SOUND_BYTES * t
            out[(k, t)] = (blob[o + TYPE_AT], struct.unpack(">I", blob[o + SVER_AT:o + SVER_AT + 4])[0])
    return out


def scenario_type(m, a, last):
    from emulib.panel import Panel          # noqa: PLC0415
    if a.block_save:
        m.write(MIRROR_SAVE_JOB, bytes.fromhex("4e75"))     # rts: the job does nothing
        m.flush()
    panel = Panel(m, png_dir=a.png_dir or "out/mirror-screens")
    panel.settle(20_000_000)
    before = kit_types(m)
    app = guest(m, APP)
    panel.settle(5_000_000)
    plan = [(0, 3), (1, 2 if a.stock else last)]
    res = {"plan": plan, "app": app}
    for tr, ty in plan:
        guest(m, COMMIT, app + 0xF4, tr, ty, 1, 1)
        panel.settle(20_000_000)
    after = kit_types(m)
    changed = {k: (before[k], after[k]) for k in after if after[k] != before[k]}
    res["changed"] = [[k[0], k[1], list(v[0]), list(v[1])] for k, v in sorted(changed.items())]
    kits = sorted({k for k, _ in changed})
    held = {}
    for tr, ty in plan:
        hits = [k for k in range(129) if after[(k, tr)] == (ty & 0xFF, 3) and before[(k, tr)][0] != ty & 0xFF]
        held[tr] = hits
    res["held"] = {str(t): h for t, h in held.items()}
    res["kits_changed"] = kits
    res["ok"] = (len(kits) == 1 and all(held[tr] == kits for tr, _ in plan)
                 and len(changed) == len(plan))
    return res


def scenario_values(m, a, last):
    """2026-12-23 (the sibling firmware's finding: stock tracks nobody touched came back from a power-on load with three
    values moved). Every kit k < KITS holds one of the mod's machines on track k % 16 and stock machines on the rest;
    every byte of every sound's settings gets a pattern of its own. Restored as at power-on, the UI run on, saved again.
    The image is written out: the caller compares the build's with stock's, byte for byte, on the stock tracks."""
    from emulib.panel import Panel          # noqa: PLC0415
    progress, convp = m.alloc(64), m.alloc(16)
    call(m, SERIALISE, IMAGE, PROJECT, 0, 0xFFFFFFFF, progress)
    kits, ours = 20, [9, 18, 19, 20, 22, 25, 26, 28, 29, 5, 6, 7, 8, 10, 11, 9]
    for k in range(kits):
        for t in range(16):
            o = IMAGE + sound_off(k, t)
            rec = bytearray(m.read(o, SOUND_BYTES))
            for j in range(0x18, TYPE_AT, 2):             # the settings' low bytes: the fraction, in range for any value
                rec[j + 1] = (j * 5 + t * 29 + k * 53) & 0x7F
            rec[TYPE_AT] = ours[k % len(ours)] if t == k % 16 and not a.all_stock else (t + k) % 4
            m.write(o, bytes(rec))
    m.flush()
    asked = bytes(m.read(IMAGE + KITS_AT, KIT_BYTES * kits))
    ok = call(m, RESTORE, PROJECT, IMAGE, convp)
    m.write(IMAGE + KITS_AT, bytes(KIT_BYTES * kits))     # so that only the save below can fill it
    m.flush()
    call(m, SERIALISE, IMAGE, PROJECT, 0, 0xFFFFFFFF, progress)
    loaded = bytes(m.read(IMAGE + KITS_AT, KIT_BYTES * kits))
    panel = Panel(m, png_dir=a.png_dir or "out/mirror-screens")
    panel.settle(10_000_000)
    if not a.all_stock:                                   # MACHINE SEL on track 1: each family of ours in turn, then FM TONE
        app = guest(m, APP)
        for ty in (9, 18, 20, 25, 29, 0):
            guest(m, COMMIT, app + 0xF4, 0, ty, 1, 1)
            panel.settle(6_000_000)
    if a.move:                                            # the control: one stock value of kit 0 moved by the mod
        kit = struct.unpack(">I", m.read(0x800052A0, 4))[0]
        at = kit + 52 + 1163 * 5 + 72                     # stored +94 (a sound's fields sit 22 bytes on in the image):
        m.write(at, bytes([m.read(at, 1)[0] ^ 1]))        # its high byte, which every save keeps
    # through guest(): after the panel has run, a plain call returned at once and saved nothing (found by the control,
    # 2026-12-23). The kits are blanked first, so a save that does not run cannot pass
    m.write(IMAGE + KITS_AT, bytes(KIT_BYTES * kits))
    m.flush()
    guest(m, SERIALISE, IMAGE, PROJECT, 0, 0xFFFFFFFF, progress, limit=3_000_000_000)
    after = bytes(m.read(IMAGE + KITS_AT, KIT_BYTES * kits))
    if a.dump:
        pathlib.Path(a.dump).write_bytes(asked + loaded + after)

    def where(x, y):
        out = {}
        for i in (i for i in range(len(x)) if x[i] != y[i]):
            k, r = divmod(i, KIT_BYTES)
            t, b = divmod(r - SOUND_AT, SOUND_BYTES)
            key = f"kit{k}/t{t + 1}" if r >= SOUND_AT and t < 16 else f"kit{k}/+{r:#x}"
            out.setdefault(key, []).append([b if r >= SOUND_AT and t < 16 else 0, x[i], y[i]])
        return {k: v[:6] for k, v in list(out.items())[:12]}, len(out)
    return {"restore_ok": ok & 0xFF, "converted": m.read(convp, 1)[0], "asked_vs_loaded": where(asked, loaded),
            "loaded_vs_after_ui": where(loaded, after), "saved_again": any(after), "ok": (ok & 0xFF) == 1 and any(after) and not [i for i in range(len(loaded)) if loaded[i] != after[i]
                                            and not SOUND_AT <= i < SOUND_AT + SOUND_BYTES]}   # kit 0's track 1: MACHINE SEL's


def scenario_ctrlall(m, a, last):
    """2026-12-25 (owner: CONTROL ALL is a feature; stock moves the same KNOB on every track, whatever its machine). Tracks 1 and 2
    hold a machine of ours (--machine), 3..13 FM TONE, 14 WAVETONE, 15 and 16 two more of ours (--stock: WAVETONE on
    1 and 2, FM TONE elsewhere). [TRK] held, each knob of page 1 turned down, then up, from track 1; then from track 3 (FM TONE). On
    every track only the setting ITS machine has under that knob may move, the way the knob went, inside its record's range; and
    every FM TONE track that has room must move. The control: the lookup as it was (wr_ca_from 0), and a wrong setting moves."""
    from emulib.panel import Panel          # noqa: PLC0415
    panel = Panel(m, png_dir=a.png_dir or "out/ctrlall-screens")
    panel.settle(20_000_000)
    app = guest(m, APP)
    want = [1, 1] + [0] * 14 if a.stock else [a.machine] * 2 + [0] * 11 + [1, 18 if a.machine != 18 else 9, 8 if a.machine != 8 else 20]
    for t in range(16):
        guest(m, COMMIT, app + 0xF4, t, want[t], 1, 1)
        panel.settle(3_000_000)
    panel.settle(20_000_000)
    kit = struct.unpack(">I", m.read(0x800052A0, 4))[0]
    sound = lambda t: m.read(kit + 52 + 1163 * t, 0xE0)                                  # noqa: E731
    words = lambda t: [struct.unpack_from(">H", sound(t), 20 + 2 * k)[0] for k in range(101)]   # noqa: E731
    types = [sound(t)[0xDE] for t in range(16)]
    u32 = lambda at, n=1: struct.unpack(f">{n}I", m.read(at, 4 * n))                     # noqa: E731

    def ids(ty):
        """page 1's eight record ids of machine type TY: stock's own table, or ours"""
        if ty <= 4:
            return u32(u32(0x42432AD4 + 16 * ty + 4)[0] + 8, 8)
        from dnfw.waverider import pages    # noqa: PLC0415
        if 0 <= ty - 8 < 6:
            return pages.SMP_PAGES[ty - 8]
        M = next(x for x in (pages._fsc, pages._org, pages._slt, pages._dgd, pages._ctr, pages._spl, pages._chr, pages._str) if x.TYPE == ty)
        return [M.SLOTS[c][0] if c else 0 for c in list(M.PAGES.values())[0]]
    rec = lambda i: struct.unpack(">5i", m.read(0x401F7F94 + 60 * i, 20))                 # noqa: E731  (page, slot, low, high, default)
    TRK, TRIG = divmod(16 - 1, 8), lambda t: divmod(25 + t - 2, 8)                       # noqa: E731
    sym = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    rows, wrong, moved = {}, [], 0
    was = [words(t) for t in range(16)]

    def turn(tag, enc, d, act):
        """[TRK] held, knob ENC turned 40 detents D's way on track ACT + 1 -> the faults, and how many FM TONE tracks moved"""
        nonlocal was
        m.pc = panel.panelin.press(m.m, panel.profile, *TRK)
        panel.settle(2_000_000)
        for _ in range(40):                               # past the knob's rest guard (emu_fine_swap)
            m.pc = panel.panelin.encoder(m.m, panel.profile, enc, d)
            panel.settle(200_000)
        panel.settle(8_000_000)
        m.pc = panel.panelin.release(m.m, panel.profile, *TRK)
        panel.settle(5_000_000)
        now, bad, fm = [words(t) for t in range(16)], [], 0
        rows[tag] = {t + 1: [(k, x, y) for k, (x, y) in enumerate(zip(was[t], now[t])) if x != y] for t in range(16) if now[t] != was[t]}
        on = ids(types[act])[enc]                         # 0: no knob there, nothing to spread
        for t in range(16):
            i = ids(types[t])[enc] if on else 0
            _p, slot, lo, hi, _d = rec(i) if i else (0, -1, 0, 0, 0)
            for k, x, y in rows[tag].get(t + 1, []):
                if k != slot or (y - x) * d < 0 or (types[t] <= 4 and not lo <= y <= hi):
                    bad.append((tag, t + 1, k, x, y, "its knob is slot", slot))
            if i and types[t] == 0:
                room = was[t][slot] > lo if d < 0 else was[t][slot] < hi
                fm += now[t][slot] != was[t][slot]
                if rows[tag] and room and now[t][slot] == was[t][slot]:     # (a turn that moved no track at all, the active
                    # one included, was not taken by the UI: stock drops one too; counted below)
                    bad.append((tag, t + 1, slot, was[t][slot], "did not follow"))
        was = now
        return bad, fm
    for d in (-1, 1):
        for enc in range(8):
            bad, fm = turn(f"TRK + {'ABCDEFGH'[enc]} {'down' if d < 0 else 'up'}", enc, d, 0)
            wrong += bad
            moved += fm > 0
    m.pc = panel.panelin.press(m.m, panel.profile, *TRK)  # FM TONE's track 3 active, ours behind it
    panel.settle(1_000_000)
    panel.tap(TRIG(3), after=1_000_000)
    m.pc = panel.panelin.release(m.m, panel.profile, *TRK)
    panel.settle(5_000_000)
    ok = types == want and moved >= 5 and m.read(0x42431A6C, 1)[0] == 2
    ours = 0
    for enc in range(8):
        bad, _ = turn(f"track 3, TRK + {'ABCDEFGH'[enc]}", enc, 1, 2)
        wrong += bad
        ours += 1 in rows[f"track 3, TRK + {'ABCDEFGH'[enc]}"]
    taken = sum(1 for k, v in rows.items() if k.startswith("track 3") and v)
    ok = ok and not wrong and ours >= 3 and taken >= 5
    ctl = []
    if not a.stock:                                       # the control: the active track's page for every track, as it was
        m.write(sym["wr_ca_from"], struct.pack(">I", 0))
        m.flush()
        ctl, _ = turn("control, track 3, TRK + E", 4, -1, 2)
        ok = ok and bool(ctl)
    try:
        panel.screen("ctrlall")
    except Exception as e:                                # noqa: BLE001 (the picture is only for reading)
        rows["screen"] = str(e)
    for k, v in rows.items():
        print("  ", k, v)
    return {"types": types, "wrong": wrong, "knobs FM TONE followed": moved, "knobs ours followed": ours, "control": ctl[:4], "ok": ok}


PAGE_KEYS = {"SYN": 2, "FLTR": 3, "AMP": 4, "FX": 5, "MOD": 6}


def scenario_heal(m, a, last):
    """2026-12-25 (owner, 2026-12-23: a project saved with FM TONE's RATIO B past its range, "existing projects must recover"): csrc/sampler/
    heal.c. In the live project, kits 0, 1, 70 and 127 get FM TONE's ALGO and RATIOs past their lists, one or more a track; every other setting of
    every stock machine is any value at all, past its range too (stock's factory sounds have such: they must stay); one track a kit is RIFT's.
    After the UI loop has run: every spoiled value is its record's default, nothing else in the 128 kits has changed; then again after a
    project load is noted. --move: the control, heal_on 0: the spoiled values stay."""
    from emulib.panel import Panel          # noqa: PLC0415
    import random                           # noqa: PLC0415
    syms = json.loads(pathlib.Path(a.layout or "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    panel = Panel(m, png_dir=a.png_dir or "out/heal-screens")
    panel.settle(10_000_000)
    rng, rec = random.Random(5), lambda i: struct.unpack(">5i", m.read(0x401F7F94 + 60 * i, 20))
    u32 = lambda at, n=1: struct.unpack(f">{n}I", m.read(at, 4 * n))                      # noqa: E731
    slots = {}
    for ty in range(4):
        n, at = u32(0x42432AD4 + 16 * ty, 2)
        ids = [i for k in range(n) for i in u32(at + 44 * k + 8, 8) if i]
        slots[ty] = {rec(i)[1]: rec(i)[2:] for i in ids}
    kit0 = PROJECT + 0xEF371C
    m.write(syms["heal_on"], struct.pack(">I", 0))
    m.write(syms["smp_booted"], struct.pack(">I", 2))     # (no DSP here to answer the link)

    def spoil():
        bad = 0
        for k in (0, 1, 70, 127):
            for t in range(16):
                at = kit0 + 23921 * k + 52 + 1163 * t
                if t == 15:                               # one of ours: any words at all
                    m.write(at + 0xDE, bytes([18]))
                    m.write(at + 20 + 50, bytes(rng.randrange(256) for _ in range(82)))
                    continue
                ty = t % 4
                m.write(at + 0xDE, bytes([ty]))
                for i, (s, (lo, hi, dflt)) in enumerate(sorted(slots[ty].items())):
                    v = rng.randint(lo, hi)
                    if (ty or not 25 <= s <= 28) and rng.random() < .3:
                        v = rng.randrange(65536)          # stock's to keep
                    elif ty == 0 and 25 <= s <= 28 and (i % 4 == t // 4 or (k == 0 and s == 28)):
                        over = hi + 1 if hi & 0xFF else (hi | 0xFF) + 1
                        v = rng.randint(over, 0xFFFF) if not lo or rng.random() < .5 else rng.randint(0, lo - 1)
                        bad += 1
                        want[(k, t, s)] = dflt
                    elif not hi & 0xFF and rng.random() < .1:
                        v = hi | rng.randrange(256)       # the last whole step and a fraction: stock keeps those
                    m.write(at + 20 + 2 * s, struct.pack(">H", v))
        m.flush()
        return bad
    checks, res = {}, {}
    for tag in ("power-on", "a load"):
        want = {}
        bad = spoil()
        before = bytearray(m.read(kit0, 23921 * 128))
        n0 = u32(syms["heal_fixed"])[0]
        if tag == "power-on":
            m.write(syms["heal_next"], bytes(4))
            m.write(syms["heal_on"], struct.pack(">I", 0 if a.move else 1))
        else:
            m.write(syms["smp_pj_loads"], struct.pack(">I", u32(syms["smp_pj_loads"])[0] + 1))
        for _ in range(30):
            panel.settle(5_000_000)
            if u32(syms["heal_next"])[0] >= 128:
                break
        after = m.read(kit0, 23921 * 128)
        for (k, t, s), d in want.items():
            struct.pack_into(">H", before, 23921 * k + 52 + 1163 * t + 20 + 2 * s, d)
        diff = [i for i in range(len(after)) if before[i] != after[i]]
        checks[f"{tag}: {bad} values past their range are at their default, all else in the 128 kits as it was"] = not diff
        checks[f"{tag}: counted"] = u32(syms["heal_fixed"])[0] - n0 == bad
        res[tag] = [bad, len(diff), u32(syms["heal_fixed"])[0] - n0, u32(syms["heal_next"])[0],
                    [(i // 23921, (i % 23921 - 52) // 1163, (i % 23921 - 52) % 1163) for i in diff[:6]]]
    # 2026-12-25 (the t16 review's B2): the playing kit alone spoiled after all that, as a reload of a kit or a sound does it, in stock's running copy
    # too (what the frames are built from: 0x80003B12 + 202 a voice, whose track is the table's at 0x800052A8 + 96): both are put back
    kit, spoilt = u32(0x800052A0)[0], {}
    of = [(0, 2, 5, 9)[v % 4] for v in range(16)]               # (no note has played in the snapshot: every voice is track 0's there)
    m.write(0x800052A8 + 96, struct.pack(">16I", *of))
    for t in (0, 2, 5):
        m.write(kit + 52 + 1163 * t + 0xDE, bytes([0]))
        for s in range(25, 29):
            lo, hi, dflt = slots[0][s]
            bad = s == 25 + t % 4 or t == 5
            v = (hi | 0xFF) + 1 + 256 * t if bad else dflt
            m.write(kit + 52 + 1163 * t + 20 + 2 * s, struct.pack(">H", v))
            for w in [w for w in range(16) if of[w] == t]:
                m.write(0x80003B12 + 202 * w + 2 * s, struct.pack(">H", v))
            spoilt[(t, s)] = dflt
    m.flush()
    n0 = u32(syms["heal_fixed"])[0]
    for _ in range(60):
        panel.settle(5_000_000)
        if u32(syms["heal_fixed"])[0] - n0 >= 6:
            break
    word = lambda at: struct.unpack(">H", m.read(at, 2))[0]                              # noqa: E731
    left = [(t, s) for (t, s), d in spoilt.items() if word(kit + 52 + 1163 * t + 20 + 2 * s) != d & 0xFFFF]
    runs = [(t, s, w) for (t, s), d in spoilt.items() for w in range(16) if of[w] == t and word(0x80003B12 + 202 * w + 2 * s) != d & 0xFFFF]
    checks["a kit reloaded with such values: put back in the kit"] = not left
    checks["and in stock's running copy, for every voice of those tracks"] = not runs and [u32(0x800052A8 + 96 + 4 * v)[0] for v in range(16)] == of
    res["reloaded"] = [u32(syms["heal_fixed"])[0] - n0, left[:6], runs[:6], of]
    return {"checks": checks, "numbers": res, "ok": all(checks.values())}


def scenario_ctrlwide(m, a, last):
    """2026-12-25 (owner: CONTROL ALL must be 100 % as stock's). Every page, one knob after another, [TRK] held, on a kit of mixed machines:
    --active names the machines the active track 1 takes in turn, --kit the other fifteen tracks'. For each, every page its [SYN] key
    reaches, and with --common the FLTR, AMP, FX and MOD pages too. What moved on each track is written to --json (the values before and
    after), so a stock-only kit's run on untouched stock and on the build can be compared (ctrlwide_same). Checked here for any kit:
    a track moves only the setting its own machine has under that knob, the way the knob went, and every stock machine's track that has one,
    with room, follows, also when track 1 stands at its end. --letgo: [TRK] let go half way: the other tracks stop there and track 1 goes on; and the knob
    pressed while it is turned."""
    from emulib.panel import Panel          # noqa: PLC0415
    from dnfw.waverider import pages        # noqa: PLC0415
    panel = Panel(m, png_dir=a.png_dir or "out/ctrlwide-screens")
    panel.settle(20_000_000)
    app = guest(m, APP)
    ints = lambda x: [int(v) for v in x.split(",")]                                       # noqa: E731
    kit_types, actives = ints(a.kit), ints(a.active)
    u32 = lambda at, n=1: struct.unpack(f">{n}I", m.read(at, 4 * n))                     # noqa: E731
    kit = u32(0x800052A0)[0]
    allw = m.read(kit + 52, 16 * 1163)
    words = lambda: [[struct.unpack_from(">H", allw, 1163 * t + 20 + 2 * k)[0] for k in range(101)] for t in range(16)]     # noqa: E731
    rec = lambda i: struct.unpack(">5i", m.read(0x401F7F94 + 60 * i, 20))                 # noqa: E731  (page, slot, low, high, default)

    def listed(ty, i):
        """record I is a list on machine TY of ours (a turn goes a whole choice, by its own detents: smp_quant)"""
        M = next(x for x in (pages._fsc, pages._org, pages._slt, pages._dgd, pages._ctr, pages._spl, pages._chr, pages._str) if x.TYPE == ty)
        return any(M.is_choice(c) for c in M.SLOTS if M.SLOTS[c][0] == i)

    def syn_pages(ty):
        """the record ids of machine type TY's SYN pages: stock's own table, or ours"""
        if ty <= 4:
            n, at = u32(0x42432AD4 + 16 * ty, 2)
            return [list(u32(at + 44 * k + 8, 8)) for k in range(n)]
        if 0 <= ty - 8 < 6 or ty == 17:
            return None                                   # (the sample machines': page 1 is ctrlall's; what moved is still checked)
        M = next(x for x in (pages._fsc, pages._org, pages._slt, pages._dgd, pages._ctr, pages._spl, pages._chr, pages._str) if x.TYPE == ty)
        return [([M.SLOTS[c][0] if c else 0 for c in pg] + [0] * 8)[:8] for pg in M.PAGES.values()]   # (a page may have fewer than eight)
    TRK = divmod(16 - 1, 8)
    press = lambda c: setattr(m, "pc", panel.panelin.press(m.m, panel.profile, *c))       # noqa: E731
    letgo = lambda c: setattr(m, "pc", panel.panelin.release(m.m, panel.profile, *c))     # noqa: E731
    rows, wrong, many, moved, silent = [], [], [], 0, 0

    def read():
        nonlocal allw
        allw = m.read(kit + 52, 16 * 1163)
        return words()

    def step(u, address, size, user):                     # the knob step 0x4011336e(state, ...): stock's guard against a knob nudged
        st = struct.unpack(">I", m.read(u.reg_read(_K.UC_M68K_REG_A7) + 4, 4))[0]     # after a rest (its counter, state + 16) emptied,
        for k in range(8):                                # (state + 32 + 20 k is knob k's, + 16 its counter)
            u.mem_write(st + 48 + 20 * k, bytes(4))       # so every record moves the value (emu_encoder_trace --rest 0)
    from unicorn import UC_HOOK_CODE, m68k_const as _K     # noqa: PLC0415
    m.uc.hook_add(UC_HOOK_CODE, step, begin=0x4011336E, end=0x4011336E)

    def detents(enc, d, n):                               # one record of N: the panel task sends what it has summed, 15 times a second
        m.pc = panel.panelin.encoder(m.m, panel.profile, enc, d * n)
        panel.settle(3_500_000)

    def turn(name, enc, d, half=False, pressed=False, again=3):
        was = read()
        press(TRK)
        panel.settle(1_500_000 + 370_000 * (3 - again))       # (a drop hangs on the panel's timing: another one each try)
        if pressed:
            press(divmod(41 + enc - 1, 8))
            panel.settle(500_000)
        detents(enc, d, a.detents)
        if half:
            letgo(TRK)
            panel.settle(1_500_000)
            detents(enc, d, a.detents)
        if pressed:
            letgo(divmod(41 + enc - 1, 8))
            panel.settle(500_000)
        if not half:
            letgo(TRK)
        panel.settle(3_000_000)
        now = read()
        for _ in range(6):                                # (an LFO's destination lands late: until two reads agree)
            panel.settle(3_000_000)
            then, now = now, read()
            if then == now:
                break
        if now == was and again and not half and not pressed:        # nothing moved: a knob that does nothing, or a turn the emulated
            return turn(name, enc, d, again=again - 1)               # panel dropped (seen on stock as on the build): again
        got = {t + 1: [(k, x, y) for k, (x, y) in enumerate(zip(was[t], now[t])) if x != y] for t in range(16) if now[t] != was[t]}
        rows.append([name, "ABCDEFGH"[enc], d, got])
        print("  ", name, "ABCDEFGH"[enc], d, got, flush=True)
        return was, now, got

    for t, ty in enumerate(kit_types):
        guest(m, COMMIT, app + 0xF4, t + 1, ty, 1, 1)
        panel.settle(3_000_000)
    for ty in actives:
        guest(m, COMMIT, app + 0xF4, 0, ty, 1, 1)
        panel.settle(6_000_000)
        types = [m.read(kit + 52 + 1163 * t + 0xDE, 1)[0] for t in range(16)]
        if types != [ty] + kit_types:
            wrong.append(("the kit", types))
        syn = {t: syn_pages(types[t]) for t in range(16)}
        n_syn = u32(0x42432AD4 + 16 * ty)[0] if ty <= 4 else len(syn[0]) if syn[0] else 2
        todo = [("SYN", k) for k in range(n_syn)] + ([(k, n) for k in ("FLTR", "AMP", "FX", "MOD") for n in range(3)] if a.common else [])
        at = None
        for key, n in todo:
            if key != at:                                 # another key's page first, so this one opens at its page 1
                panel.tap(divmod(PAGE_KEYS["AMP" if key != "AMP" else "FLTR"] - 1, 8), after=1_500_000)
                at = key
            panel.tap(divmod(PAGE_KEYS[key] - 1, 8), after=2_000_000)
            for enc in range(8):
                name = f"{ty} {key} {n + 1}"
                any_ = {}
                for d in ((1, -1) if (enc + n) & 1 else (-1, 1)):
                    was, now, got = turn(name, enc, d)
                    any_.update(got)
                    for t in range(16):                   # (track 1 at its end that way: the others move all the same, as on stock)
                        i = syn[t][n][enc] if key == "SYN" and syn[t] is not None and n < len(syn[t]) else 0
                        slot, lo, hi = rec(i)[1:4] if i else (-1, 0, 0)
                        for k, x, y in got.get(t + 1, []):
                            # (a list's record at its top drops a fraction another machine's fine step left, 105.02 -> 105.00: the same choice)
                            if key == "SYN" and syn[t] is not None and (k != slot or (y - x) * d < 0 and x >> 8 != y >> 8) \
                                    or k not in {c[0] for v in got.values() for c in v if key != "SYN"} | ({k} if key == "SYN" else set()):
                                wrong.append((name, enc, d, t + 1, (k, x, y), "its knob is slot", slot))
                    if key == "SYN":                      # 0.62-t16: on STRT's, LEN's and LOOP's records (a sample machine's range, live) RIFT's
                        steps = [abs(y - x) for v in got.values() for _k, x, y in v]      # engines go the step the other tracks go, as on stock
                        step = max(set(steps), key=steps.count) if steps else 0
                        for t in range(16):
                            if types[t] < 18 or n >= len(syn[t] or []) or syn[t][n][enc] not in (239, 257, 258) or listed(types[t], syn[t][n][enc]):
                                continue
                            for k, x, y in got.get(t + 1, []):
                                if abs(y - x) != step and not (0 < abs(y - x) < step and y in (0, 0x7F00)) and x >> 8 != y >> 8:
                                    wrong.append((name, enc, d, t + 1, (k, x, y), "not the other tracks' step", step))
                        if key == "SYN" and slot >= 0 and types[t] <= 4 and got and now[t][slot] == was[t][slot] \
                                and (was[t][slot] > lo if d < 0 else was[t][slot] < hi) and rec(syn[0][n][enc])[1] >= 0:
                            wrong.append((name, enc, d, t + 1, slot, was[t][slot], "did not follow"))
                        if key != "SYN" and got and len({c[0] for v in got.values() for c in v}) > 1:
                            many.append((name, enc, d))
                moved += bool(any_)
                silent += not any_
    if a.letgo:
        for ty in actives:
            guest(m, COMMIT, app + 0xF4, 0, ty, 1, 1)
            panel.settle(6_000_000)
            panel.tap(divmod(PAGE_KEYS["AMP"] - 1, 8), after=1_500_000)
            panel.tap(divmod(PAGE_KEYS["SYN"] - 1, 8), after=2_000_000)
            for enc in (0, 1, 4):
                turn(f"{ty} let go", enc, -1, half=True)
                turn(f"{ty} pressed", enc, 1, pressed=True)
    try:
        panel.screen("ctrlwide")
    except Exception as e:                                # noqa: BLE001 (the picture is only for reading)
        print("   no screen:", e)
    return {"rows": rows, "wrong": wrong[:20], "wrongs": len(wrong), "common knobs with more than one slot": sorted(set(many))[:20], "knobs moved": moved, "knobs that do nothing": silent,
            "ok": not wrong and moved >= 5 * len(actives)}


def ctrlwide_same(one: dict, two: dict) -> list:
    """two --json files of ctrlwide on the same stock-only kit: the turns that did not move the same settings to the same values"""
    a, b = one["rows"], two["rows"]
    if [r[:2] for r in a] != [r[:2] for r in b]:
        return [("the runs took other turns", len(a), len(b))]
    # let go half way, and pressed: how far track 1 went depends on the emulated panel's timing; which settings moved does not
    what = lambda r: [r[0], r[1], {t: [k[0] for k in v] for t, v in r[3].items()}] if "let go" in r[0] or "pressed" in r[0] else r   # noqa: E731
    return [(x, y) for x, y in zip(a, b) if what(x) != what(y)]


SPARE_AT = 243                       # a stored sound's byte before its type: stock writes 0 there, RIFT keeps a setting of its own


def moved_from_stock(mine: bytes, stock: bytes) -> list:
    """0.62-t15: two --dump files of scenario values, the build's and stock's: the stock tracks' bytes that differ after the load and after the
    save that follows the UI and MACHINE SEL, as (when, kit, track, byte, the build's, stock's). Track k % 16 of kit k is RIFT's own"""
    n, out = len(stock) // 3, []
    if len(mine) != len(stock) or not n or n % KIT_BYTES:
        return [("size", len(mine), len(stock))]
    for name, at in (("asked", 0), ("loaded", n), ("saved", 2 * n)):
        for k in range(n // KIT_BYTES):
            for t in range(16):
                if t == k % 16 or name == "saved" and (k, t) == (0, 0):
                    continue
                o = at + k * KIT_BYTES + SOUND_AT + t * SOUND_BYTES
                x, y = mine[o:o + SOUND_BYTES], stock[o:o + SOUND_BYTES]
                out += [(name, k, t + 1, i, x[i], y[i]) for i in range(SOUND_BYTES) if x[i] != y[i] and i != SPARE_AT]
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True, help="a directory with the build's section_3_MAIN_OS.bin")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--scenario", default="roundtrip", choices=("roundtrip", "type", "values", "ctrlall", "ctrlwide", "heal"))
    p.add_argument("--machine", type=int, default=9, help="ctrlall: the machine type on tracks 1 and 2")
    p.add_argument("--active", default="0,1,2,3,4", help="ctrlwide: track 1's machines, one after another")
    p.add_argument("--kit", default="0,1,2,3,4,0,1,2,3,4,0,1,2,3,4", help="ctrlwide: tracks 2 to 16")
    p.add_argument("--common", action="store_true", help="ctrlwide: the FLTR, AMP, FX and MOD pages too")
    p.add_argument("--letgo", action="store_true", help="ctrlwide: [TRK] let go half way, and the knob pressed as it turns")
    p.add_argument("--detents", type=int, default=6)
    p.add_argument("--stock", action="store_true", help="install nothing: the control")
    p.add_argument("--types-last", type=int, default=None, help="the build's last type (default: dnfw's)")
    p.add_argument("--json", default=None)
    p.add_argument("--block-save", action="store_true", help="type: the mirror's SAVE job does nothing (negative)")
    p.add_argument("--png-dir", default=None)
    p.add_argument("--dump", default=None, help="values: write the three images of the kits here")
    p.add_argument("--all-stock", action="store_true", help="values: no machine of ours")
    p.add_argument("--layout", default=None, help="heal: the build's symbols (default: waverider_code.json)")
    p.add_argument("--move", action="store_true", help="values: one stock value moved after the load (negative)")
    a = p.parse_args()

    m = Machine(a.snapshot)
    uc = m.uc
    from unicorn import UC_HOOK_CODE, UcError
    stock = open(os.path.join(os.environ["DT2_SECTIONS"], "section_3_MAIN_OS.bin"), "rb").read()
    snap_img = pathlib.Path(a.snapshot + ".section_3_MAIN_OS.bin")
    if snap_img.exists():                  # the snapshot was booted on a build of its own: back to stock
        m.apply([(va, stock[va - 0x40000400:va - 0x40000400 + len(b)])
                 for va, b in differences(stock, snap_img.read_bytes()) if va + len(b) <= 0x40000400 + len(stock)])
    if a.stock:
        last = 4 if a.types_last is None else a.types_last   # a larger one: the negative control
    else:
        image = (pathlib.Path(a.build) / "section_3_MAIN_OS.bin").read_bytes()
        m.apply(differences(stock, image))
        if len(image) > len(stock):
            from dnfw.mods import platform      # noqa: PLC0415
            for va, blob in platform.runtime(image):
                m.write(va, blob)
        if a.types_last is not None:
            last = a.types_last
        else:
            from dnfw.waverider import coldfire  # noqa: PLC0415
            last = coldfire.TYPES_LAST
    m.flush()

    counts: dict[str, int] = {}
    faults: list[str] = []

    def dflt(addr, name):
        def hit(u, address, size, user):
            counts[name] = counts.get(name, 0) + 1
        uc.hook_add(UC_HOOK_CODE, hit, begin=addr, end=addr)
    for addr, name in DEFAULTS.items():
        dflt(addr, name)

    def fault(u, address, size, user):
        faults.append("EXCEPTION")
        u.emu_stop()
    uc.hook_add(UC_HOOK_CODE, fault, begin=FAULT_REPORTER, end=FAULT_REPORTER)

    def rd(off, n):
        return m.read(IMAGE + off, n)

    res: dict = {"scenario": a.scenario, "stock": a.stock, "types_last": last}
    if a.scenario in ("type", "values", "ctrlall", "ctrlwide", "heal"):
        try:
            res.update({"type": scenario_type, "values": scenario_values, "ctrlall": scenario_ctrlall, "ctrlwide": scenario_ctrlwide, "heal": scenario_heal}[a.scenario](m, a, last))
        except UcError as exc:
            faults.append(f"UcError {exc}")
            res["ok"] = False
        res["ok"] = res.get("ok", False) and not faults
        res["faults"] = faults
        line = json.dumps(res)
        print(f"emu_mirror {a.scenario}: {line}")
        if a.json:
            pathlib.Path(a.json).write_text(line)
        return 0 if res["ok"] else 1
    progress = m.alloc(64)
    convp = m.alloc(16)
    try:
        call(m, SERIALISE, IMAGE, PROJECT, 0, 0xFFFFFFFF, progress)
        res["image_ok"] = (rd(0, 4).hex() == "beefbace" and rd(TRAILER_AT, 4).hex() == "bacef00c")
        types = [-1] + list(range(0, last + 1))
        want = {}
        for i in range(32):
            kit, tr = divmod(i, 16)
            t = types[i % len(types)]
            want[(kit, tr)] = t
            m.write(IMAGE + sound_off(kit, tr) + TYPE_AT, bytes([t & 0xFF]))
        res["types"] = sorted(set(want.values()))
        m.write(convp, bytes(16))
        m.flush()
        ok = call(m, RESTORE, PROJECT, IMAGE, convp)
        res["restore_ok"] = ok & 0xFF
        res["converted"] = m.read(convp, 1)[0]
        res["defaults_after_restore"] = dict(counts)
        for (kit, tr) in want:
            m.write(IMAGE + sound_off(kit, tr) + TYPE_AT, b"\x55")
        m.flush()
        call(m, SERIALISE, IMAGE, PROJECT, 0, 0xFFFFFFFF, progress)
        bad = []
        for (kit, tr), t in want.items():
            got = rd(sound_off(kit, tr) + TYPE_AT, 1)[0]
            ver = struct.unpack(">I", rd(sound_off(kit, tr) + SVER_AT, 4))[0]
            if got != (t & 0xFF) or ver != 3:
                bad.append({"kit": kit, "track": tr, "want": t, "got": got - 256 if got > 127 else got, "ver": ver})
        kits = []
        for kit in (0, 1):
            kv = struct.unpack(">I", rd(KITS_AT + KIT_BYTES * kit + 4, 4))[0]
            mg = rd(KITS_AT + KIT_BYTES * kit + KIT_MAGIC_AT, 4).hex()
            kits.append({"version": kv, "magic": mg})
        res.update(bad=bad, kits=kits, defaults=dict(counts))
        res["ok"] = (res["image_ok"] and res["restore_ok"] == 1 and res["converted"] == 0
                     and not counts and not bad and not faults
                     and all(k["version"] == 4 and k["magic"] == "bacef00c" for k in kits))
    except UcError as exc:
        faults.append(f"UcError {exc}")
        res["ok"] = False
    res["faults"] = faults
    line = json.dumps(res)
    print(f"emu_mirror {a.scenario}: {line}")
    if a.json:
        pathlib.Path(a.json).write_text(line)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
