"""v0.38, per-project sample pools in the ColdFire emulator (csrc/sampler/pools.c,
docs/project-pools.md): the `pools` scenario of `emu_waverider_menu.py`'s link16 step, with
the +Drive and the DSP played by Python (as link16's other scenarios).

The OS's own project code runs where the emulator can: a LOAD through ProjectManager's load
`0x40042E6E` (its +Drive read `0x40042B92` and temp-slot write `0x40040190` stubbed to
succeed, as docs/project-pools-research.md's probe did), so the build's three detours there
and the stock slot setter run; a NEW through its slot-setting site `0x40042AF0` (entered
from a stub frame, the rest of NEW skipped: the emulator cannot run it to the end), so its
detour and the stock setter run. Then, every audio period, the DSP's directory is checked:
an entry the DSP holds is the switched-to project's, over frames that are whole -- never a
sample of another project, never one half sent.

What it checks, in order (each a key of the result's "facts"):

1. migration: an image as v0.37 left it (three samples), no lists: the first power-on writes
   the legacy list (the image's directory, byte for byte) and the superblock, and not one
   sector of the pool image;
2. LOAD of a project without a list (7): the legacy pool, nothing sent but entries;
3. a pool change in 7 (LOAD TO PROJECT of a library sample): 7's own list, at once;
4. LOAD 9 (no list): the legacy pool (7's new sample silent), then a change in 9: one
   slot emptied, a second library sample loaded -- placed clear of 7's sample (another
   project's extent is never reused);
5. LOAD 7, LOAD 9, LOAD 7 ...: each its own slots; shared and resident samples cost nothing;
6. NEW (-1) and NEW in slot 12: an empty pool; 12's list written empty; LOAD 5 (made before
   the feature): today's pool; LOAD 12: empty;
7. a power cycle: the lists and the owner read back; the kit's sample first; each list's
   pool as it was;
8. a corrupted list: its previous copy; both copies corrupted: the legacy pool;
9. frames changed behind our back (an older build): that slot silent, never the wrong one;
10. the image changed behind our back: kept, into the owner's list;
11. a power cut after each sector of a pool change's writes, and of a switch's: every
    power-on after it finds a whole pool, the right owner's, and no list lost;
12. every sector written lies in the pool image or the lists' region, none past the device;
    and the image, at the end, is one v0.37 reads as it reads its own (downgrade);
12b. (v0.40 review) a LOAD that ends with no switch waits half a second for a NEW, whether the
    period it ended in is even or odd (939cbc42 gave the wait up at once on an even one); the
    DSP's load stamped in the pass it is read reads as seen.
"""

from __future__ import annotations

import struct

ACTIVE = 0x405CD899
PJ_LOAD, PJ_GET_PROJECT = 0x40042E6E, 0x4018A97A
SAVE_AS = 0x400402D8                    # interactiveSave's (project, slot, cb)
STUB_OPEN, STUB_TEMP = 0x40042B92, 0x40040190      # the load's +Drive read, its temp-slot write
NEW_SITE, NEW_AFTER = 0x40042AF0, 0x40042AFA
STORE_SECTOR = 0x600000
PL_SB, PL_LISTS, PL_SPAN, PL_END = 0x6D0000, 0x6D0100, 256, 0x6D0100 + 2 * 129 * 256
LIB, LIB_DATA = 0x700000, 0x700000 + 1 + 256 + 4


def csum(b):
    a, c = 1, 0
    for x in b:
        a = (a + x) & 0xFFFFFFFF
        c = (c + a) & 0xFFFFFFFF
    return (c << 16 ^ a) & 0xFFFFFFFF


def adler(b, s=1):
    a_, b_ = s & 0xFFFF, s >> 16
    for x in b:
        a_ = (a_ + x) % 65521
        b_ = (b_ + a_) % 65521
    return b_ << 16 | a_


def run(cx):
    import os
    stop = int(os.environ.get("POOLS_STOP", "99"))     # (debugging: end after section N)
    m, call, long, period = cx["machine"], cx["call"], cx["long"], cx["period"]
    disk, io, pool, dsp, syms = cx["disk"], cx["io"], cx["pool"], cx["dsp"], cx["syms"]
    SL, SM, base, guest_call = cx["SL"], cx["SM"], cx["base"], cx["guest_call"]
    scratch = cx["scratch"]
    facts, notes = {}, {}
    wlog = []
    io["log"] = wlog
    io.pop("errors", None)                            # every write, in order: (sector, data)

    def i32(name):
        return struct.unpack(">i", m.read(syms[name], 4))[0]

    def put(name, v):
        m.write(syms[name], struct.pack(">i", v))

    def on_disk(sector, n):
        return b"".join(disk.get(sector + k, bytes(512)) for k in range(n))

    disk.clear()                                # (the snapshot's own boot ran on an empty +Drive)
    # -- the content: three samples in a v0.37 image, two in the library ------------------
    def tone(n, a, p):
        return [a * ((k * p % 200) / 100 - 1) for k in range(n)]
    snd = [tone(1200, 0.5, 7), tone(900, 0.4, 13), tone(700, 0.3, 29)]
    names = ["KICK", "SNARE", "HAT"]
    img = SL.pool_bytes(snd, base, [1.0] * 3, [SM.FMT_I16] * 3, names)
    img = bytearray(img + bytes((-len(img)) % 512))
    dir0 = bytes(img[:SM.DATA_OFFSET])
    magic, nbytes, ck = 0x444E3251, len(img), csum(dir0)
    disk[STORE_SECTOR] = struct.pack(">5I", magic, 2, nbytes, ck, (~magic ^ nbytes ^ ck) & 0xFFFFFFFF).ljust(512, b"\0")
    for k in range(len(img) // 512):
        disk[STORE_SECTOR + 1 + k] = bytes(img[512 * k:512 * k + 512])
    img_frames = {n: bytes(img[struct.unpack_from("<I", img, 8 + 16 * s)[0] - base:][:2 * len(snd[s])])
                  for s, n in enumerate(names)}

    import random
    rng = random.Random(38)
    libx = bytes(rng.randrange(256) for _ in range(2 * 1500))
    liby = bytes(rng.randrange(256) for _ in range(2 * 800))

    def lent(start, frames, folder, name, data):
        e = bytearray(64)
        struct.pack_into("<III", e, 0, start, frames, 0x3F800000)
        e[12], e[13] = 1, folder
        struct.pack_into("<I", e, 16, adler(data))
        struct.pack_into("<I", e, 20, (frames * 2 + 511) // 512)
        e[24:24 + len(name)] = name.encode()
        struct.pack_into("<I", e, 60, adler(bytes(e[:60])) ^ 0x4C494245)
        return bytes(e)
    xs, ys = LIB_DATA, LIB_DATA + (len(libx) + 511) // 512
    idx = lent(xs, 1500, 0, "LIBX ONE", libx) + lent(ys, 800, 0, "LIBY TWO", liby)
    sb = [0x444E324C, 1, 2048]
    sb.append((~sb[0] ^ sb[1] ^ sb[2] ^ 0x5AA5C33C) & 0xFFFFFFFF)
    disk[LIB] = struct.pack(">4I", *sb).ljust(512, b"\0")
    ix = idx.ljust(256 * 512, b"\0")
    for k in range(256):
        if any(ix[512 * k:512 * k + 512]):
            disk[LIB + 1 + k] = ix[512 * k:512 * k + 512]
    fold = (b"INCOMING".ljust(32, b"\0") + b"RECORDED".ljust(32, b"\0")).ljust(4 * 512, b"\0")
    for k in range(4):
        disk[LIB + 257 + k] = fold[512 * k:512 * k + 512]
    for start, data in ((xs, libx), (ys, liby)):
        pd = data + bytes((-len(data)) % 512)
        for k in range(len(pd) // 512):
            disk[start + k] = pd[512 * k:512 * k + 512]
    # what each frame address must hold (the image's samples now, the library's once loaded)
    by_name = {"LIBX ON": libx, "LIBY TW": liby}
    known = {struct.unpack_from("<I", img, 8 + 16 * s_)[0]: img_frames[n_] for s_, n_ in enumerate(names)}

    # -- what the DSP holds ------------------------------------------------------------------
    def dsp_entry(k):
        return tuple(pool.get(2 + 4 * k + j, 0) for j in range(4))

    def dsp_bytes(addr, n):
        lo = (addr - base) // 4
        return b"".join(struct.pack("<I", pool.get(lo + j, 0)) for j in range((n + 3) // 4))[:n]

    def image_dir():
        return on_disk(STORE_SECTOR + 1, 8)

    def entries(d):
        return [struct.unpack_from("<4I", d, 8 + 16 * k) for k in range(SM.POOL_SLOTS)]

    def name_of(d, k):
        return d[SM.NAMES_OFFSET + SM.NAME_BYTES * k:SM.NAMES_OFFSET + SM.NAME_BYTES * (k + 1)].split(b"\0")[0].decode("latin-1")

    def pool_names(d):
        return {k: name_of(d, k) for k, e in enumerate(entries(d)) if e[0] >= base + SM.DATA_OFFSET and e[1]}

    watch = {"target": None, "grace": 0, "bad": [], "checked": 0}

    def check_dsp():
        """every entry the DSP holds: the target's, over its own whole frames"""
        t = watch["target"]
        prev = None
        if t == "follow":
            watch["phase"] = "follow"                       # (outside a switch: the pool as it is now)
            t = target_from(image_dir())
            # an edit inside the same project (a slot emptied) reaches the +Drive's directory
            # one UI pass before the DSP's: the entry it had a moment ago, with its own bytes,
            # is that project's own sample still, for those few periods
            if t != watch.get("cur"):           # the pool as it was before its last change
                watch["prev"], watch["cur"] = watch.get("cur"), t
            prev = watch.get("prev")
        else:
            watch["prev"] = watch["cur"] = None
        if t is None or watch["grace"] > 0:
            watch["grace"] -= 1
            return
        want_e, want_n = t
        for k in range(SM.POOL_SLOTS):
            e = dsp_entry(k)
            if not e[0] and not e[1]:
                continue
            watch["checked"] += 1
            ok = e == want_e[k] and k in want_n
            if not ok and prev is not None and e == prev[0][k] and k in prev[1]:
                want_n = {**want_n, k: prev[1][k]}
                ok = True
                watch["edit_lag"] = watch.get("edit_lag", 0) + 1
            if ok:
                # the bytes it must hold: a library sample's by its name (wherever it was
                # placed), the image's own by its address (they keep it through renames)
                data = by_name.get(want_n[k]) or known.get(e[0])
                ok = data is not None and e[1] * 2 <= len(data) and dsp_bytes(e[0], 2 * e[1]) == data[:2 * e[1]]
            if not ok and len(watch["bad"]) < 8:
                watch["bad"].append((k, [hex(x) for x in e], want_n.get(k), watch.get("where"), watch.get("phase"),
                                     i32("smp_pl_state"), i32("smp_lstate"), long("smp_pl_switches")))

    def step(n=1):
        for _ in range(n):
            period()
            call("smp_boot")
            check_dsp()
            if watch.get("words") is not None:       # (v0.52, section 15: the browser's word each period)
                call("smp_pl_word")
                w_ = guest_call.returned["d0"] & 0xFFFFFFFF
                if w_:
                    watch["words"].add(m.read(w_, 24).split(b"\0")[0].decode("latin1"))

    def settle(limit=6000):
        quiet = 0
        for i in range(limit):
            step()
            if (i32("smp_pl_state") == 0 and i32("smp_lstate") in (0, 4) and long("smp_booted") == 2):
                quiet += 1
                if quiet > 15:
                    return i
            else:
                quiet = 0
        return -1

    def target_from(d):
        es = entries(d)
        return ([e if (e[0] >= base + SM.DATA_OFFSET and e[1]) else (0, 0, 0, 0) for e in es], pool_names(d))

    def os_load(slot):
        old = (m.read(STUB_OPEN, 4), m.read(STUB_TEMP, 4))
        m.write(STUB_OPEN, bytes.fromhex("70014e75"))
        m.write(STUB_TEMP, bytes.fromhex("70014e75"))
        guest_call(PJ_GET_PROJECT)
        proj = guest_call.returned["d0"]
        fn = scratch
        m.write(fn, bytes(32))
        guest_call(PJ_LOAD, proj, slot & 0xFFFFFFFF, fn, limit=20_000_000)
        m.write(STUB_OPEN, old[0])
        m.write(STUB_TEMP, old[1])
        return struct.unpack(">b", m.read(ACTIVE, 1))[0]

    def os_new(slot):
        stub = scratch + 0x100
        # link.w %fp,#0 ; movea.l 8(%fp),%a2 ; subq.l #4,%sp ; jmp NEW_SITE -- NEW's frame, to
        # the site; at NEW_AFTER (for this call only) unlk %fp ; rts back
        m.write(stub, bytes.fromhex("4e560000246e0008598f4ef9") + struct.pack(">I", NEW_SITE))
        old = m.read(NEW_AFTER, 4)
        m.write(NEW_AFTER, bytes.fromhex("4e5e4e75"))
        guest_call(PJ_GET_PROJECT)
        proj = guest_call.returned["d0"]
        guest_call(stub, proj, slot & 0xFFFFFFFF, limit=2_000_000)
        m.write(NEW_AFTER, old)
        return struct.unpack(">b", m.read(ACTIVE, 1))[0]

    def switch(fn, slot, want_dir=None):
        """a LOAD or NEW, then the periods until the pool is whole; the DSP watched throughout"""
        skipped0, sw0 = long("smp_pl_skipped"), long("smp_pl_switches")
        fs0 = {k: v for k, v in pool.items() if 4 * k >= SM.DATA_OFFSET}
        act = fn(slot)
        # until the ISR's blank lands, the DSP still holds the old pool: a few periods
        watch["target"] = None
        blank_at = None
        for i in range(40):
            step()
            if all(not dsp_entry(k)[0] and not dsp_entry(k)[1] for k in range(SM.POOL_SLOTS)) and blank_at is None:
                blank_at = i + 1
                break
        # until the switch is applied: nothing at all may play
        watch["target"] = ([(0, 0, 0, 0)] * SM.POOL_SLOTS, {})
        watch["phase"] = f"switch {fn.__name__}({slot}): silent"
        watch["grace"] = 0
        for i in range(6000):
            if long("smp_pl_switches") != sw0 or (i32("smp_pl_state") == 0 and i > 10):
                break
            step()
        d = image_dir()
        watch["target"] = target_from(want_dir if want_dir is not None else d)
        watch["phase"] = f"switch {fn.__name__}({slot}): the new pool"
        n = settle()
        watch["target"] = "follow"
        watch["cur"], watch["prev"] = target_from(image_dir()), None
        d = image_dir()
        changed = sum(1 for k, v in pool.items() if 4 * k >= SM.DATA_OFFSET and fs0.get(k) != v
                      and not SM.WIRE_AREA <= 4 * k < SM.WIRE_AREA + SM.WIRE_BYTES)   # (v0.12: wirings are not frames)
        return {"active": act, "blank_periods": blank_at, "settle": n, "owner": i32("smp_pl_owner"),
                "src": i32("smp_pl_src"), "switches": long("smp_pl_switches") - sw0,
                "skipped": long("smp_pl_skipped") - skipped0, "frame_words_written": changed,
                "pool": pool_names(d)}

    def dsp_pool():
        out = {}
        d = image_dir()
        for k in range(SM.POOL_SLOTS):
            e = dsp_entry(k)
            if e[0] or e[1]:
                out[k] = name_of(d, k)
        return out

    def list_dir(p):
        """list P's newest whole copy on the +Drive, as pools.c's reader takes it -> (dir, sums, seq)"""
        best = None
        for c in (0, 1):
            s = PL_LISTS + PL_SPAN * (2 * p + c)
            h = struct.unpack(">12I", disk.get(s, bytes(512))[:48])
            if h[0] != 0x444E324B or h[2] != p or h[11] != (csum(struct.pack(">11I", *h[:11])) ^ 0x504C4B31):
                continue
            body = on_disk(s + 1, 9)
            if csum(body[:512]) != h[6] or csum(body[512:]) != h[7]:
                continue
            if best is None or h[3] > best[2]:
                best = (body[512:], struct.unpack(">128I", body[:512]), h[3], h[4], c)
        return best

    def sb_read():
        best = None
        for c in (0, 1):
            w = struct.unpack(">11I", disk.get(PL_SB + c, bytes(512))[:44])
            if w[0] != 0x444E324A or w[10] != (csum(struct.pack(">10I", *w[:10])) ^ 0x504C5342):
                continue
            if best is None or w[2] > best[2]:
                best = w
        return best

    def power_cycle(active, limit=8000, until=None):
        """off and on: the DSP's memory gone, our RAM garbage, the counters as the chunk loads them"""
        pool.clear()
        dsp.update(seq=None, state=0, vdone=0, vsum=0, vsum2=0, send=None, ram=0)
        m.write(ACTIVE, struct.pack(">b", active))
        for n in ("smp_booted", "smp_lib_state", "smp_pl_on", "smp_pl_state", "smp_lstate",
                  "smp_pj_begins", "smp_pj_ends", "smp_pj_loads", "smp_pj_news", "smp_pj_last", "smp_blank_req"):
            put(n, 0)
        mir = cx["mirror"]
        m.write(mir + 0x140000, b"\xA5" * 0xDC000)       # (v0.12: and LIGATURE's wirings' RAM)
        m.write(mir + 0x220000, b"\x5A" * 0xC000 + b"\x5A" * 2560)
        watch["target"] = None
        for i in range(limit):
            period()
            call("smp_boot")
            if watch.get("words") is not None:       # (v0.52, section 15: the browser's word each period)
                call("smp_pl_word")
                w_ = guest_call.returned["d0"] & 0xFFFFFFFF
                if w_:
                    watch["words"].add(m.read(w_, 24).split(b"\0")[0].decode("latin1"))
            if (long("smp_booted") == 2 and i32("smp_pl_state") == 0 and i32("smp_lstate") in (0, 4) and i > 20
                    and (until is None or until())):
                break
        watch["target"] = target_from(image_dir())
        watch["phase"] = f"power-on {active}"
        watch["grace"] = 0
        settle()
        watch["target"] = "follow"
        watch["cur"], watch["prev"] = target_from(image_dir()), None
        return i32("smp_pl_boot_case")

    # -- RIFT v0.12: LIGATURE's wirings (lig.c's table at mirror + 0x218000; each list's after its
    # slice area, F_WIRE; the DSP's in the pool's WIRE area) --------------------------------------
    import os as _os
    import sys as _sys
    _sys.path.insert(0, str(_os.path.join(_os.path.dirname(__file__), "..", "src")))
    from dnfw.ligature import wire as LW            # noqa: PLC0415
    wbytes = 4 * LW.WTABLE_WORDS
    seedw = [LW.WMAGIC, LW.WVERSION]
    fac = LW.factory()
    for k_ in range(LW.WSLOTS):
        seedw += fac[min((k_ * LW.NP) >> 7, LW.NP - 1)]
    seedb = struct.pack(f"<{len(seedw)}I", *seedw)
    L_WIRE, WIRE_SECT = 26 + 128 * 768 // 512, (wbytes + 511) // 512

    def wram():
        return m.read(cx["mirror"] + 0x218000, wbytes)

    def dsp_wire():
        lo = SM.WIRE_AREA // 4
        return b"".join(struct.pack("<I", pool.get(lo + j, 0)) for j in range(LW.WTABLE_WORDS))

    def list_wire(p):
        """list P's newest copy's wirings (header flag F_WIRE and its sum), or None"""
        best = None
        for c in (0, 1):
            s_ = PL_LISTS + PL_SPAN * (2 * p + c)
            h = struct.unpack(">13I", disk.get(s_, bytes(512))[:52])
            if h[0] != 0x444E324B or h[2] != p or h[11] != (csum(struct.pack(">11I", *h[:11])) ^ 0x504C4B31):
                continue
            if not (h[5] & 4):
                body = None
            else:
                body = on_disk(s_ + L_WIRE, WIRE_SECT)
                if csum(body) != h[12]:
                    continue
            if best is None or h[3] > best[0]:
                best = (h[3], None if body is None else body[:wbytes])
        return None if best is None else best[1]

    edit = struct.pack("<25I", *([0x00640102 | (1 << 24), 0x00400064] + [0] * 22 + [0]))   # slot 3: one PHASE

    def edited(b):
        return b[4 * (2 + 25 * 3):4 * (2 + 25 * 4)] == edit

    watch["where"] = "1"
    # 1. migration -------------------------------------------------------------------------
    m.write(ACTIVE, struct.pack(">b", 4))
    wlog.clear()
    case = power_cycle(4)
    sbw = sb_read()
    leg = list_dir(128)
    img_writes = [s for s, _ in wlog if STORE_SECTOR <= s < PL_SB]
    facts["1 migration: legacy list == the image's directory, superblock owner 4, nothing written to the image"] = (
        case == 1 and leg is not None and leg[0] == dir0 and sbw is not None and sbw[4] == 4
        and not img_writes and i32("smp_pl_on") == 1 and dsp_pool() == {0: "KICK", 1: "SNARE", 2: "HAT"})
    notes["1"] = {"case": case, "writes": len(wlog), "image_writes": len(img_writes), "dsp": dsp_pool(),
                  "sb": list(sbw) if sbw else None}
    # the legacy list's sums, filled in once the load had read the frames
    leg = list_dir(128)
    facts["1b the legacy list's sums known after the power-on load"] = leg is not None and all(leg[1][k] for k in range(3))
    for _ in range(400):
        step()
        if dsp_wire() == seedb:
            break
    facts["W1 (v0.12) the wirings at power-on: the factory patches, in RAM, the legacy list and the DSP"] = (
        wram() == seedb and list_wire(128) == seedb and dsp_wire() == seedb)

    if stop < 2:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 2}
    watch["where"] = "2"
    # 2. LOAD 7 (no list): the legacy pool, nothing but entries sent ---------------------------
    r = switch(os_load, 7)
    notes["2"] = r
    facts["2 LOAD 7 (no list): the legacy pool, its samples resident (no frame sent)"] = (
        r["active"] == 7 and r["owner"] == 7 and r["src"] == 128 and r["pool"] == {0: "KICK", 1: "SNARE", 2: "HAT"}
        and r["frame_words_written"] == 0 and r["skipped"] == 3 and dsp_pool() == r["pool"]
        and (r["blank_periods"] or 99) <= 8)

    if stop < 3:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 3}
    watch["where"] = "3"
    # 3. a change in 7: LOAD TO PROJECT of LIBX -------------------------------------------------
    call("smp_lib_load", 0)
    for _ in range(3000):
        step()
        if long("smp_lp_done") >= 1 and i32("smp_lstate") in (0, 4) and i32("smp_pl_state") == 0:
            break
    step(200)
    l7 = list_dir(7)
    facts["3 a change in 7 (LOAD TO PROJECT): 7's own list at once, the DSP has it"] = (
        l7 is not None and pool_names(l7[0]) == {0: "KICK", 1: "SNARE", 2: "HAT", 3: "LIBX ON"}
        and dsp_pool().get(3) == "LIBX ON" and l7[1][3] != 0)
    x_ent = entries(image_dir())[3]
    known[x_ent[0]] = libx
    notes["3"] = {"list7": pool_names(l7[0]) if l7 else None, "x_entry": [hex(v) for v in x_ent],
                  "sum3": l7[1][3] if l7 else None}
    # v0.12: a wiring edited in 7 (as lig.c's EDIT writes one): 7's list, and the DSP, take it
    m.write(cx["mirror"] + 0x218000 + 4 * (2 + 25 * 3), edit)
    call("smp_wire_push", 3)
    call("smp_pl_wire_changed")
    for _ in range(3000):
        step()
        lw7 = list_wire(7)
        if lw7 is not None and edited(lw7) and edited(dsp_wire()):
            break
    step(50)
    facts["W2 (v0.12) a wiring edited in 7: 7's list holds it, the DSP has it, the rest as they were"] = (
        list_wire(7) is not None and edited(list_wire(7)) and edited(dsp_wire()) and edited(wram())
        and dsp_wire()[:4 * (2 + 25 * 3)] == seedb[:4 * (2 + 25 * 3)] and list_wire(128) == seedb)

    if stop < 4:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 4}
    watch["where"] = "4"
    # 4. LOAD 9 (no list), then changes in 9 ------------------------------------------------------
    r = switch(os_load, 9)
    notes["4"] = r
    facts["4 LOAD 9 (no list): the legacy pool; 7's sample silent, nothing sent"] = (
        r["owner"] == 9 and r["src"] == 128 and r["pool"] == {0: "KICK", 1: "SNARE", 2: "HAT"}
        and dsp_pool() == r["pool"] and r["frame_words_written"] == 0)
    facts["W3 (v0.12) LOAD 9 (no list): the legacy list's wirings (7's edit not there), in RAM and the DSP"] = (
        wram() == seedb and dsp_wire() == seedb)
    call("smp_discard", 1)
    step(100)
    call("smp_lib_load", 1)
    for _ in range(3000):
        step()
        if long("smp_lp_done") >= 2 and i32("smp_lstate") in (0, 4) and i32("smp_pl_state") == 0:
            break
    step(200)
    l9 = list_dir(9)
    y_ent = entries(image_dir())[1]
    known[y_ent[0]] = liby
    xa, xb = x_ent[0] - base, x_ent[0] - base + 2 * 1500
    ya, yb = y_ent[0] - base, y_ent[0] - base + 2 * 800
    facts["4b changes in 9 (slot 2 emptied, LIBY loaded): 9's own list; LIBY clear of 7's LIBX"] = (
        l9 is not None and pool_names(l9[0]) == {0: "KICK", 1: "LIBY TW", 2: "HAT"}
        and (yb <= (xa & ~511) or ya >= ((xb + 511) & ~511)) and dsp_pool() == {0: "KICK", 1: "LIBY TW", 2: "HAT"}
        and list_dir(128)[0] == dir0)
    notes["4b"] = {"x": [hex(xa), hex(xb)], "y": [hex(ya), hex(yb)], "list9": pool_names(l9[0]) if l9 else None}

    if stop < 5:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 5}
    watch["where"] = "5"
    # 5. back and forth ---------------------------------------------------------------------------
    rs = [switch(os_load, 7), switch(os_load, 9), switch(os_load, 7)]
    notes["5"] = rs
    facts["5 LOAD 7, 9, 7: each its own slots, shared samples never sent again"] = (
        rs[0]["pool"] == rs[2]["pool"] == {0: "KICK", 1: "SNARE", 2: "HAT", 3: "LIBX ON"}
        and rs[1]["pool"] == {0: "KICK", 1: "LIBY TW", 2: "HAT"}
        and all(r_["frame_words_written"] == 0 for r_ in rs) and all(r_["src"] == r_["owner"] for r_ in rs))
    facts["W4 (v0.12) LOAD 7 again: 7's edited wiring back, in RAM and the DSP"] = edited(wram()) and edited(dsp_wire())

    if stop < 6:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 6}
    watch["where"] = "6"
    # 6. NEW, NEW in a slot, a legacy project, the NEW one again ------------------------------------
    r_new = switch(os_new, -1)
    r_new12 = switch(os_new, 12)
    l12 = list_dir(12)
    r5 = switch(os_load, 5)
    r12 = switch(os_load, 12)
    notes["6"] = {"new": r_new, "new12": r_new12, "load5": r5, "load12": r12}
    facts["W5 (v0.12) NEW in 12, then LOAD 12: the factory patches"] = wram() == seedb and dsp_wire() == seedb
    facts["6 NEW: an empty pool; NEW in 12: its list empty; LOAD 5 (old): today's pool; LOAD 12: empty"] = (
        r_new["pool"] == {} and r_new["owner"] == -1 and r_new["active"] == -1
        and r_new12["pool"] == {} and r_new12["owner"] == 12 and l12 is not None and pool_names(l12[0]) == {}
        and r5["pool"] == {0: "KICK", 1: "SNARE", 2: "HAT"} and r5["src"] == 128
        and r12["pool"] == {} and r12["src"] == 12 and dsp_pool() == {})

    watch["where"] = "6b"
    # 6b. SAVE AS (the OS's 0x400402D8, its +Drive writes stubbed; no detour: the poll sees the
    # slot byte move): 9's pool becomes 42's too, and stays 9's
    switch(os_load, 9)
    old = m.read(STUB_TEMP, 4)
    m.write(STUB_TEMP, bytes.fromhex("70014e75"))
    guest_call(PJ_GET_PROJECT)
    proj = guest_call.returned["d0"]
    m.write(scratch, bytes(32))
    guest_call(SAVE_AS, proj, 42, scratch, limit=20_000_000)
    m.write(STUB_TEMP, old)
    act42 = struct.unpack(">b", m.read(ACTIVE, 1))[0]
    step(300)
    l42, l9 = list_dir(42), list_dir(9)
    r42 = switch(os_load, 42)
    facts["6b SAVE AS 42 from 9: 42's list is 9's pool, 9's kept; LOAD 42 gives it"] = (
        act42 == 42 and i32("smp_pl_owner") == 42 and l42 is not None and l9 is not None
        and pool_names(l42[0]) == pool_names(l9[0]) == {0: "KICK", 1: "LIBY TW", 2: "HAT"}
        and r42["src"] == 42 and r42["pool"] == {0: "KICK", 1: "LIBY TW", 2: "HAT"} and r42["frame_words_written"] == 0)
    notes["6b"] = {"active": act42, "load42": r42}

    if stop < 7:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 7}
    watch["where"] = "7"
    # 7. a power cycle, with 7 active; its kit's sample first -----------------------------------
    switch(os_load, 7)
    kit = struct.unpack(">I", m.read(0x800052A0, 4))[0]
    if kit:
        m.write(kit + 52 + 0xDE, bytes([8]))                 # track 1 a ONESHOT on SAMP 4 (LIBX)
        m.write(kit + 52 + 20 + 2 * 43, bytes([4, 0]))
    first = {}
    case = power_cycle(7)
    notes["7"] = {"case": case, "dsp": dsp_pool()}
    for _ in range(400):
        step()
        if edited(dsp_wire()):
            break
    facts["W6 (v0.12) a power cycle with 7 active: 7's edited wiring read back, in RAM and the DSP"] = (
        edited(wram()) and edited(dsp_wire()) and wram()[:8] == seedb[:8])
    order = list(m.read(syms["smp_l_order"], 4))

    # 7b. 2026-12-27: a track given its sample while the pool loads (a cleared one brought back, another kit): that slot goes next.
    # The control: smp_order_live 0, the slot's old turn, last
    def came(live):
        put("smp_order_live", live)
        types = [kit + 52 + 1163 * t + 0xDE for t in range(16)]
        was = [m.read(a_, 1) for a_ in types]
        for a_ in types:
            m.write(a_, bytes([1]))                          # no sample track as the load begins
        call("smp_load")
        seen = []
        for _ in range(200):                                 # until the blank lands: the DSP still holds the pool
            if not dsp_pool():
                break
            step()
        for _ in range(3000):
            step()
            for k_ in dsp_pool():
                if k_ not in seen:
                    seen.append(k_)
            if len(seen) == 1:
                m.write(types[0], bytes([8]))                # track 1: a ONESHOT on SAMP 4
            if len(seen) == 4 and i32("smp_lstate") in (0, 4):
                break
        for a_, b_ in zip(types, was):
            m.write(a_, b_)
        put("smp_order_live", 1)
        return seen
    if kit:
        notes["7b"] = {"live": came(1), "control": came(0)}
        facts["7b a track given its sample mid-load: its slot goes next (control: its old turn, last)"] = (
            notes["7b"]["live"][:1] == [0] and notes["7b"]["live"].index(3) < 3 and sorted(notes["7b"]["live"]) == [0, 1, 2, 3]
            and notes["7b"]["control"] == [0, 1, 2, 3])
    # 7c. REVIEW-v0.62-t18 P1: the +Drive refuses reads mid-load: the same read again, up to eight times more, and the pool whole; the control: it
    # refuses for good, and the load stops
    def refused(n):                                          # a power-on load (after another, the frames are still the DSP's: nothing is read)
        ent = dsp_entry(2)
        sec = STORE_SECTOR + 1 + (ent[0] - base) // 512 + 1  # inside slot 3's frames
        was = i32("smp_rd_refused")
        io["refuse_times"] = {sec: n}
        power_cycle(7)
        return {"slots": sorted(dsp_pool()), "refused": i32("smp_rd_refused") - was, "left": io.pop("refuse_times")[sec], "state": i32("smp_lstate")}
    if kit:
        notes["7c"] = {"3 refused": refused(3), "for good": refused(1000)}
        facts["7c the +Drive refuses three reads mid-load: read again, the pool whole (control: refused for good, nine tries, the load stops)"] = (
            notes["7c"]["3 refused"]["slots"] == [0, 1, 2, 3] and notes["7c"]["3 refused"]["refused"] == 3 and notes["7c"]["3 refused"]["state"] == 4
            and notes["7c"]["for good"]["refused"] == 9 and notes["7c"]["for good"]["state"] == 0 and len(notes["7c"]["for good"]["slots"]) < 4)
    r9 = switch(os_load, 9)
    facts["7 a power cycle: 7's pool loads (its kit's sample first); 9's change kept"] = (
        case == 9 and notes["7"]["dsp"] == {0: "KICK", 1: "SNARE", 2: "HAT", 3: "LIBX ON"}
        and (not kit or order[0] == 3) and r9["pool"] == {0: "KICK", 1: "LIBY TW", 2: "HAT"} and r9["src"] == 9)
    notes["7"]["order"] = order
    notes["7"]["load9"] = r9

    if stop < 8:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 8}
    watch["where"] = "8"
    # 8. a corrupted list: the previous copy; both: the legacy pool ---------------------------------
    nm = scratch + 0x200
    m.write(nm, b"HATTWO\0\0")
    call("smp_rename", 2, nm)
    step(200)
    l9 = list_dir(9)
    newest = l9[4]
    s_new = PL_LISTS + PL_SPAN * (2 * 9 + newest)
    disk[s_new + 3] = bytes(b ^ 0xFF for b in disk.get(s_new + 3, bytes(512)))
    r_c1 = switch(os_load, 9)
    s_old = PL_LISTS + PL_SPAN * (2 * 9 + (1 - newest))
    disk[s_old + 3] = bytes(b ^ 0xFF for b in disk.get(s_old + 3, bytes(512)))
    case8 = power_cycle(9)
    r_c2 = switch(os_load, 9)
    notes["8"] = {"one": r_c1, "case": case8, "both": r_c2}
    facts["8 a corrupted list: its previous copy (HAT, not HATTWO); both copies: the legacy pool"] = (
        r_c1["pool"] == {0: "KICK", 1: "LIBY TW", 2: "HAT"} and r_c1["src"] == 9
        and r_c2["pool"] == {0: "KICK", 1: "SNARE", 2: "HAT"} and r_c2["src"] == 128)

    if stop < 9:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 9}
    watch["where"] = "9"
    # 9. frames changed behind our back: silent, never wrong ----------------------------------------
    # (RIFT v0.52: with the library's give-back off, as v0.35..v0.51; on, section 15 has the slot come back)
    put("smp_pl_reload", 0)
    sec = STORE_SECTOR + 1 + (x_ent[0] - base) // 512 + 1
    disk[sec] = bytes(b ^ 0x55 for b in disk.get(sec, bytes(512)))
    mis0 = long("smp_pl_mismatch")
    again0 = long("smp_pl_again")                   # RIFT v0.36 (K-B6): the slot read a second time, failing again

    def is_bad(k):                                  # RIFT v0.35: link.c smp_pl_is_bad
        call("smp_pl_is_bad", k)
        return guest_call.returned["d0"] & 0xFF
    r_x = switch(os_load, 7, want_dir=None)
    # LIBX's frames on the +Drive no longer match: the DSP must not get its entry
    # RIFT v0.35 (the v0.34 STEADY review's S-B7): kept in the list (one bad read must not lose it), silent this
    # load, NOT LOADED on its page; the next load reads it again (10's power cycle, below)
    facts["9 frames changed behind our back: that slot silent, the rest play; v0.35: its entry kept, marked not loaded; v0.36: read twice"] = (
        long("smp_pl_mismatch") - mis0 == 2 and long("smp_pl_again") - again0 == 1 and 3 not in dsp_pool() and dsp_pool() == {0: "KICK", 1: "SNARE", 2: "HAT"}
        and 3 in pool_names(image_dir()) and is_bad(3) == 1)
    # (the v0.35 review's K-B2) the list written again with the frames still wrong (a change to the pool), and
    # a power cycle: the marked slot kept the sum its list asked for, so it is still silent, never a wrong sample
    lw0 = long("smp_pl_lists_written")
    call("smp_pl_changed")
    settle()
    written = long("smp_pl_lists_written") - lw0
    power_cycle(7)
    facts["9b v0.35: written again and powered on with the frames still wrong: still silent, still marked"] = (
        written >= 1 and 3 not in dsp_pool() and is_bad(3) == 1 and 3 in pool_names(image_dir()))
    notes["9"] = {"switch": r_x, "mismatch": long("smp_pl_mismatch") - mis0, "dsp": dsp_pool(), "written": written}
    disk[sec] = bytes(b ^ 0x55 for b in disk[sec])         # (put back for what follows)
    put("smp_pl_reload", 1)
    # 9c. RIFT v0.37 (the v0.36 review's R-B3): the same sector read wrong once, then right: the second read in
    # the same load finds it, the slot plays (its entry at the DSP), no longer marked
    mis1, again1 = long("smp_pl_mismatch"), long("smp_pl_again")
    io["garble_once"] = {sec}
    power_cycle(7)
    left = io.pop("garble_once", set())
    facts["9c v0.37: read wrong once and right the next time: the second read finds it, the slot plays"] = (
        not left and long("smp_pl_mismatch") - mis1 == 1 and long("smp_pl_again") - again1 == 1
        and dsp_pool().get(3) == "LIBX ON" and is_bad(3) == 0)
    notes["9c"] = {"mismatch": long("smp_pl_mismatch") - mis1, "again": long("smp_pl_again") - again1,
                   "dsp": dsp_pool(), "left": sorted(left)}

    if stop < 10:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 10}
    watch["where"] = "10"
    # 10. the image changed behind our back (an older build added a sample) ------------------------
    d = bytearray(image_dir())
    struct.pack_into("<4I", d, 8 + 16 * 5, *entries(d)[0])  # slot 6 = KICK's frames, as v0.37 might
    d[SM.NAMES_OFFSET + SM.NAME_BYTES * 5:SM.NAMES_OFFSET + SM.NAME_BYTES * 6] = b"OLDBLD\0\0"
    for k in range(8):
        disk[STORE_SECTOR + 1 + k] = bytes(d[512 * k:512 * k + 512])
    h = struct.unpack(">5I", disk[STORE_SECTOR][:20])
    ck = csum(bytes(d))
    disk[STORE_SECTOR] = struct.pack(">5I", h[0], 2, h[2], ck, (~h[0] ^ h[2] ^ ck) & 0xFFFFFFFF).ljust(512, b"\0")
    case10 = power_cycle(7)
    l7 = list_dir(7)
    facts["10 the image changed behind our back: kept, and into the owner's list"] = (
        case10 == 6 and l7 is not None and pool_names(l7[0]).get(5) == "OLDBLD" and dsp_pool().get(5) == "OLDBLD")
    facts["10b v0.35: 9's slot, its frames whole again, read again at this load and played"] = (
        3 in dsp_pool() and is_bad(3) == 0)
    notes["10"] = {"case": case10, "list7": pool_names(l7[0]) if l7 else None}

    def word():
        """RIFT v0.38: the browser's word for the lists (smp_pl_word), or None"""
        call("smp_pl_word")
        a = guest_call.returned["d0"] & 0xFFFFFFFF
        return bytes(m.read(a, 24)).split(b"\0")[0].decode() if a else None
    # 10c. RIFT v0.36 (the v0.35 review's K-A1): project 7's list refused by the device at its LOAD (from 9, the
    # legacy pool): not taken for "no list" -- no switch, 9's pool kept, 7's list untouched; let go, 7 loads its own
    switch(os_load, 9)
    lo7, hi7 = PL_LISTS + PL_SPAN * 14, PL_LISTS + PL_SPAN * 16
    before7 = {s_: disk.get(s_) for s_ in range(lo7, hi7)}
    ref0, pool_before = long("smp_pl_refused"), pool_names(image_dir())
    io["refuse"] = set(range(lo7, hi7))
    r_ref = switch(os_load, 7)
    w_ref = word()
    io.pop("refuse", None)
    io.pop("refuse_now", None)
    after7 = {s_: disk.get(s_) for s_ in before7}
    r_back = switch(os_load, 7)
    w_back = word()
    facts["10c v0.36: a list the device refuses at LOAD: no switch, the pool kept, the list untouched; then it loads"] = (
        long("smp_pl_refused") - ref0 >= 1 and r_ref["pool"] == pool_before and after7 == before7
        and r_back["src"] == 7 and r_back["pool"].get(5) == "OLDBLD")
    facts["10c v0.38: the refused LOAD has its word (NOT SWITCHED: RELOAD); gone once it loads"] = (
        w_ref == "NOT SWITCHED: RELOAD" and w_back is None)
    notes["10c"] = {"word": w_ref, "word_back": w_back, "refused": long("smp_pl_refused") - ref0, "pool": r_ref["pool"], "before": pool_before, "back": r_back,
                    "list_untouched": after7 == before7, "list7_before": (pool_names(list_dir(7)[0]) if list_dir(7) else None),
                    "owner_after_refusal": r_ref["owner"], "src_after_refusal": r_ref["src"]}

    # 10d. RIFT v0.37 (the v0.36 review's R-B4): project 7's list write refused: counted, the page's word up, not
    # tried again inside two seconds; the device back and two seconds on: written, the word gone
    lo7, hi7 = PL_LISTS + PL_SPAN * 14, PL_LISTS + PL_SPAN * 16
    FR = 0x4058E8D4

    def unsaved():
        return 1 if word() == "PROJECT LIST NOT SAVED" else 0      # (v0.38: the word itself)
    f0, lw0 = long("smp_pl_wr_fails"), long("smp_pl_lists_written")
    io["refuse_w"] = set(range(lo7, hi7))
    call("smp_pl_changed")
    settle()
    held = (long("smp_pl_wr_fails") - f0, unsaved(), long("smp_pl_lists_written") - lw0)
    w_held = word()
    fr_a = struct.unpack(">I", bytes(m.read(FR, 4)))[0]
    settle()
    adv = (struct.unpack(">I", bytes(m.read(FR, 4)))[0] - fr_a) & 0xFFFFFFFF   # (what a settle moves the clock)
    still = long("smp_pl_wr_fails") - f0                   # (no second try)
    io.pop("refuse_w", None)
    io.pop("refuse_now", None)
    def tick(n):
        m.write(FR, struct.pack(">I", (struct.unpack(">I", bytes(m.read(FR, 4)))[0] + n) & 0xFFFFFFFF))
    tick(max(0, 2990 - 3 * adv))                           # (the v0.37 review's Y-B4: just short of two seconds,
    settle()                                               # nothing tried; this is the step's own control)
    early = (long("smp_pl_wr_fails") - f0, long("smp_pl_lists_written") - lw0, unsaved())
    tick(20 + 3 * adv)
    settle()
    facts["10d v0.37: a list write refused: counted once, PROJECT LIST NOT SAVED up; two seconds on, written, the word gone"] = (
        held[0] == 1 and held[1] == 1 and held[2] == 0 and still == 1 and early == (1, 0, 1)
        and w_held == "PROJECT LIST NOT SAVED" and word() is None
        and long("smp_pl_lists_written") - lw0 >= 1 and unsaved() == 0)
    notes["10d"] = {"held": held, "still": still, "early": early, "settle_frames": adv, "written": long("smp_pl_lists_written") - lw0}

    # 10e. RIFT v0.37 (the v0.37 review's Y-A1): only the newer of project 7's two copies refused at its LOAD
    # (its header read, its body refused): not replaced by the older copy -- no switch, the list untouched;
    # control: the older copy refused in its place is no reason to stop (the newer is taken)
    def copy_seqs(p_):
        out = []
        for c in range(2):
            sec_ = PL_LISTS + PL_SPAN * (2 * p_ + c)
            out.append(struct.unpack(">I", disk[sec_][12:16])[0] if sec_ in disk else 0)
        return out
    switch(os_load, 9)
    sq = copy_seqs(7)
    newer = 0 if sq[0] > sq[1] else 1
    nlo = PL_LISTS + PL_SPAN * (14 + newer)
    before7 = {s_: disk.get(s_) for s_ in range(lo7, hi7)}
    ref0, pool_before = long("smp_pl_refused"), pool_names(image_dir())
    io["refuse"] = set(range(nlo + 1, nlo + PL_SPAN))
    r_new = switch(os_load, 7)
    io.pop("refuse", None)
    io.pop("refuse_now", None)
    after7 = {s_: disk.get(s_) for s_ in before7}
    switch(os_load, 9)
    olo = PL_LISTS + PL_SPAN * (14 + 1 - newer)
    io["refuse"] = set(range(olo + 1, olo + PL_SPAN))
    r_old = switch(os_load, 7)
    io.pop("refuse", None)
    io.pop("refuse_now", None)
    facts["10e v0.37: the newer copy refused: no switch to the older, the list untouched; the older refused: no reason to stop"] = (
        long("smp_pl_refused") - ref0 >= 1 and r_new["pool"] == pool_before and after7 == before7
        and r_old["src"] == 7 and r_old["pool"].get(5) == "OLDBLD")
    notes["10e"] = {"seqs": sq, "newer": newer, "refused": long("smp_pl_refused") - ref0, "pool": r_new["pool"],
                    "src_old_refused": r_old["src"], "list_untouched": after7 == before7}

    # 10f. RIFT v0.37 (the v0.37 review's Y-B2), v0.38 (the v0.38 review's T-B1): a list write refused, then a
    # LOAD of another project: no switch while the old project's list cannot be written (its changes would be in
    # no list); its retry writes it once the device is back, and then the word says to LOAD again
    f0 = long("smp_pl_wr_fails")
    l9_none = list_dir(9) is None                         # (9 with no list of its own: D-C1's adoption)
    io["refuse_w"] = set(range(lo7, hi7))
    call("smp_pl_changed")
    settle()
    up = unsaved()
    r_f = switch(os_load, 9)
    held_f = (r_f["owner"], unsaved(), long("smp_pl_wr_fails") - f0)
    io.pop("refuse_w", None)
    io.pop("refuse_now", None)
    lw_f = long("smp_pl_lists_written")
    tick(70000)
    settle()
    w_f = word()
    r_f2 = switch(os_load, 9)
    facts["10f v0.38: the old list refused at a LOAD: no switch, PROJECT LIST NOT SAVED; written later, NOT SWITCHED: RELOAD; then it loads"] = (
        up == 1 and held_f[0] == 7 and held_f[1] == 1 and held_f[2] >= 2
        and long("smp_pl_lists_written") - lw_f >= 1
        # (v0.39, the addendum's D-C1: a project with no list of its own adopts the pool once the old list is written)
        and w_f == (None if l9_none else "NOT SWITCHED: RELOAD")
        and r_f2["owner"] == 9 and word() is None)
    notes["10f"] = {"up": up, "held": held_f, "word_after": w_f, "owner_after": r_f2["owner"]}
    switch(os_load, 7)

    # 10h. RIFT v0.38 (the v0.38 review's T-A1): the superblock's write refused at a LOAD of 9 from 7: no switch,
    # the owner kept (no adoption of 7's pool into 9's list), 9's list untouched; let go, 9 loads its own.
    # Control: the same LOAD with nothing refused switches
    lo9, hi9 = PL_LISTS + PL_SPAN * 18, PL_LISTS + PL_SPAN * 20
    before9 = {s_: disk.get(s_) for s_ in range(lo9, hi9)}
    io["refuse_w"] = {PL_SB, PL_SB + 1}
    r_h = switch(os_load, 9)
    io.pop("refuse_w", None)
    io.pop("refuse_now", None)
    tick(70000)
    settle()
    after9 = {s_: disk.get(s_) for s_ in before9}
    own_h, w_h = i32("smp_pl_owner"), word()
    r_h2 = switch(os_load, 9)
    facts["10h v0.38: the superblock refused at a LOAD: no switch, no adoption, 9's list untouched; then it loads (control)"] = (
        r_h["owner"] == 7 and own_h == 7 and after9 == before9 and w_h == "NOT SWITCHED: RELOAD"
        and r_h2["owner"] == 9 and r_h2["switches"] >= 1)
    notes["10h"] = {"owner": r_h["owner"], "owner_later": own_h, "word": w_h, "list9_untouched": after9 == before9,
                    "control": {"owner": r_h2["owner"], "switches": r_h2["switches"]}}
    switch(os_load, 7)

    # 10g. RIFT v0.38 (the v0.36 review's R-B4 ceiling): refusals in a row wait twice as long each time: the second
    # try two seconds after the first, the third not two seconds after the second but four
    f0 = long("smp_pl_wr_fails")
    io["refuse_w"] = set(range(lo7, hi7))
    call("smp_pl_changed")
    settle()
    tries, ok_g = [long("smp_pl_wr_fails") - f0], True
    m_ = 3 * adv + 20
    for k in range(1, 8):                                  # (the v0.38 review's T-C1: to the eighth refusal)
        gap = 3000 << min(k - 1, 5)                        # 2, 4, 8, 16, 32, 64, 64 s
        tick(gap - 2 * m_)
        settle()
        early_ = long("smp_pl_wr_fails") - f0
        tick(2 * m_)
        settle()
        late_ = long("smp_pl_wr_fails") - f0
        tries.append((early_, late_))
        ok_g = ok_g and early_ == k and late_ == k + 1
    io.pop("refuse_w", None)
    io.pop("refuse_now", None)
    tick(200000)
    settle()
    facts["10g v0.38: a list write refused in a row: tried after 2, 4, 8, 16, 32, 64, 64 s (none sooner), then written"] = (
        ok_g and unsaved() == 0)
    notes["10g"] = {"tries": tries, "unsaved_after": unsaved()}

    # 10i. RIFT v0.38 (the v0.38 review's T-B3): a power-on with project 7's list refused: the pools off for the
    # session, its word LIST UNREAD: RESTART, 7's list untouched; the next power-on reads it and the word is gone
    before7 = {s_: disk.get(s_) for s_ in range(lo7, hi7)}
    io["refuse"] = set(range(lo7, hi7))
    power_cycle(7)
    io.pop("refuse", None)
    io.pop("refuse_now", None)
    case_i, w_i = i32("smp_pl_boot_case"), word()
    settle()
    after7 = {s_: disk.get(s_) for s_ in before7}
    power_cycle(7)
    facts["10i v0.38: a power-on with a list refused: pools off, LIST UNREAD: RESTART, the list untouched; then read again"] = (
        case_i == 10 and w_i == "LIST UNREAD: RESTART" and after7 == before7 and word() is None
        and i32("smp_pl_boot_case") != 10 and i32("smp_pl_owner") == 7)
    notes["10i"] = {"case": case_i, "word": w_i, "untouched": after7 == before7, "case_after": i32("smp_pl_boot_case")}

    # 10j. RIFT v0.39 (the QA chat on the independent review's RIFT-007): power-on's case 6 (the image changed
    # behind our back) with 7's list write refused: owed, not dropped -- counted, PROJECT LIST NOT SAVED; the
    # device back, the poll writes it and the list has the change. Control: the write unrefused writes it at once
    d = bytearray(image_dir())
    struct.pack_into("<4I", d, 8 + 16 * 6, *entries(d)[0])
    d[SM.NAMES_OFFSET + SM.NAME_BYTES * 6:SM.NAMES_OFFSET + SM.NAME_BYTES * 7] = b"OLDBLD2\0"
    for k in range(8):
        disk[STORE_SECTOR + 1 + k] = bytes(d[512 * k:512 * k + 512])
    h = struct.unpack(">5I", disk[STORE_SECTOR][:20])
    ck = csum(bytes(d))
    disk[STORE_SECTOR] = struct.pack(">5I", h[0], 2, h[2], ck, (~h[0] ^ h[2] ^ ck) & 0xFFFFFFFF).ljust(512, b"\0")
    f0 = long("smp_pl_wr_fails")
    io["refuse_w"] = set(range(lo7, hi7))
    case_j = power_cycle(7)
    held_j = (long("smp_pl_wr_fails") - f0, unsaved(), (pool_names(list_dir(7)[0]) if list_dir(7) else {}).get(6))
    io.pop("refuse_w", None)
    io.pop("refuse_now", None)
    tick(70000)
    settle()
    l7j = list_dir(7)
    facts["10j v0.39: power-on's case 6 with the list refused: owed and counted, the word up; the device back, written"] = (
        case_j == 6 and held_j[0] >= 1 and held_j[1] == 1 and held_j[2] != "OLDBLD2"
        and l7j is not None and pool_names(l7j[0]).get(6) == "OLDBLD2" and unsaved() == 0)
    notes["10j"] = {"case": case_j, "held": held_j, "after": pool_names(l7j[0]).get(6) if l7j else None}

    # 10k. RIFT v0.39 (the v0.39 review's H-A1): 10j's power-on, but the OS on project 9 (case 7's switch): the debt
    # holds the switch -- 7 keeps the pool, its list gets the change once the device is back, then NOT SWITCHED:
    # RELOAD, and a LOAD of 9 switches. Control: 10j (the OS on 7, no switch to hold)
    d = bytearray(image_dir())
    struct.pack_into("<4I", d, 8 + 16 * 7, *entries(d)[0])
    d[SM.NAMES_OFFSET + SM.NAME_BYTES * 7:SM.NAMES_OFFSET + SM.NAME_BYTES * 8] = b"OLDBLD3\0"
    for k in range(8):
        disk[STORE_SECTOR + 1 + k] = bytes(d[512 * k:512 * k + 512])
    h = struct.unpack(">5I", disk[STORE_SECTOR][:20])
    ck = csum(bytes(d))
    disk[STORE_SECTOR] = struct.pack(">5I", h[0], 2, h[2], ck, (~h[0] ^ h[2] ^ ck) & 0xFFFFFFFF).ljust(512, b"\0")
    io["refuse_w"] = set(range(lo7, hi7))
    case_k = power_cycle(9)
    own_k = i32("smp_pl_owner")
    io.pop("refuse_w", None)
    io.pop("refuse_now", None)
    tick(70000)
    settle()
    l7k = list_dir(7)
    w_k, own_k2 = word(), i32("smp_pl_owner")
    r_k = switch(os_load, 9)
    facts["10k v0.39: the debt at power-on holds case 7's switch: 7's list gets the change, NOT SWITCHED: RELOAD, then 9 loads"] = (
        case_k == 6 and own_k == 7 and own_k2 == 7 and l7k is not None and pool_names(l7k[0]).get(7) == "OLDBLD3"
        and w_k == "NOT SWITCHED: RELOAD" and r_k["owner"] == 9)
    notes["10k"] = {"case": case_k, "owner": [own_k, own_k2], "list7": pool_names(l7k[0]).get(7) if l7k else None,
                    "word": w_k, "after_load": r_k["owner"]}
    switch(os_load, 7)

    if stop < 11:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 11}
    watch["where"] = "11"
    # 11. power cuts: after each sector of a pool change, and of a switch ---------------------------
    def snapshot():
        return dict(disk)

    def replay(before, log, n):
        disk.clear()
        disk.update(before)
        done = 0
        for s, data in log:
            for k in range(len(data) // 512):
                if done >= n:
                    return
                disk[s + k] = data[512 * k:512 * k + 512]
                done += 1

    def sectors(log):
        return sum(len(d_) // 512 for _, d_ in log)

    def cut_points(log):
        """0, each write's end, and a sector inside each write of several (a torn write): every
        state a power cut can leave, up to which sectors of one write landed"""
        pts, at = {0}, 0
        for _, d_ in log:
            n_ = len(d_) // 512
            if n_ > 1:
                pts.add(at + 1)
                pts.add(at + n_ // 2)
            at += n_
            pts.add(at)
        return sorted(pts)

    cuts = []
    # (a) a rename in 7: the image's directory, its header, 7's list, the superblock
    before = snapshot()
    wlog.clear()
    m.write(nm, b"NEWNAME\0")
    call("smp_rename", 0, nm)
    step(300)
    log_a = list(wlog)
    after_a = snapshot()
    na = sectors(log_a)
    for n in cut_points(log_a):
        replay(before, log_a, n)
        c = power_cycle(7)
        l7 = list_dir(7)
        d = image_dir()
        nm0 = name_of(d, 0)
        ok = (l7 is not None and l7[0] == d and nm0 in ("KICK", "NEWNAME") and i32("smp_pl_owner") == 7
              and dsp_pool() == pool_names(d))
        cuts.append(("rename", n, c, nm0, ok))
    disk.clear()
    disk.update(after_a)
    power_cycle(7)
    # (b) a switch 7 -> 9: every cut, the OS keeping 9 (ACTIVE 9) or not (7). 9 first gets a
    # list of its own again (section 8 destroyed both of its copies): LIBY into its slot 2
    switch(os_load, 9)
    call("smp_discard", 1)
    step(100)
    call("smp_lib_load", 1)
    for _ in range(3000):
        step()
        if i32("smp_lstate") in (0, 4) and i32("smp_pl_state") == 0 and 1 in pool_names(image_dir()) \
                and pool_names(image_dir())[1] == "LIBY TW":
            break
    step(200)
    known[entries(image_dir())[1][0]] = liby
    want9 = pool_names(list_dir(9)[0]) if list_dir(9) else None
    switch(os_load, 7)
    before = snapshot()
    wlog.clear()
    switch(os_load, 9)
    log_b = list(wlog)
    after_b = snapshot()
    nb = sectors(log_b)
    want7 = pool_names(list_dir(7)[0])
    for n in cut_points(log_b):
        for act, want in ((9, want9), (7, want7)):
            replay(before, log_b, n)
            c = power_cycle(act)
            got = pool_names(image_dir())
            l7, l9 = list_dir(7), list_dir(9)
            ok = (got == want and i32("smp_pl_owner") == act and dsp_pool() == want
                  and l7 is not None and pool_names(l7[0]) == want7 and l9 is not None and pool_names(l9[0]) == want9)
            cuts.append(("switch", n, act, c, ok))
    disk.clear()
    disk.update(after_b)
    power_cycle(9)
    notes["11"] = {"want9": want9}
    facts[f"11 power cut after each of {na} sectors of a change and {nb} of a switch: a whole pool, the owner's, no list lost"] = (
        bool(cuts) and all(c_[-1] for c_ in cuts))
    notes["11"].update(bad=[c_ for c_ in cuts if not c_[-1]][:10], n=len(cuts))

    if stop < 12:
        return {"facts": facts, "notes": notes, "ok": False, "stopped": 12}
    watch["where"] = "12"
    # 12. where everything was written, and the image as v0.37 reads it ------------------------------
    written = sorted(disk)
    outside = [hex(s) for s in written if not (STORE_SECTOR <= s < STORE_SECTOR + 1 + SM.POOL_BYTES // 512
                                               or PL_SB <= s < PL_END or LIB <= s < LIB_DATA + 64)]
    hdr = struct.unpack(">5I", disk[STORE_SECTOR][:20])
    d = image_dir()
    v037 = (hdr[0] == 0x444E3251 and hdr[4] == (~hdr[0] ^ hdr[2] ^ hdr[3]) & 0xFFFFFFFF
            and hdr[3] == csum(d) and struct.unpack_from("<I", d, 0)[0] == SM.POOL_MAGIC
            and SM.DATA_OFFSET <= hdr[2] <= SM.POOL_BYTES)
    frames_ok = True
    for k, e in enumerate(entries(d)):
        if e[0] >= base + SM.DATA_OFFSET and e[1]:
            data = known.get(e[0])
            got = on_disk(STORE_SECTOR + 1 + (e[0] - base) // 512, (2 * e[1] + 1023) // 512)
            off = (e[0] - base) % 512
            frames_ok = frames_ok and data is not None and got[off:off + len(data)] == data
    facts["12 every write inside the image or the lists' region; the image whole as v0.37 reads it"] = (
        not outside and v037 and frames_ok and not io.get("errors"))
    notes["12"] = {"outside": outside[:5], "io_errors": io.get("errors", [])[:3], "v037_header": v037, "frames": frames_ok,
                   "pl_sectors_written": long("smp_pl_writes"), "lists_written": long("smp_pl_lists_written"),
                   "switches": long("smp_pl_switches"), "events": long("smp_pl_events"),
                   "skipped": long("smp_pl_skipped"), "blank_packets": long("smp_blank_sent")}

    watch["where"] = "12b"
    # 12b. v0.40 review: a LOAD that ends with no switch (it failed) waits half a second for a NEW
    # that may follow, at either parity of the period it ended in (939cbc42: end_at = periods | 1
    # made the same pass's unsigned difference 0xffffffff on an even period, and the wait was
    # given up at once: smp_load() ran in the pass the LOAD ended). The UI pass (smp_boot, its
    # pool poll inside) run at set periods; the counters a LOAD's detours keep, moved as they do.
    def ended_load(parity):
        settle()
        b, e = long("smp_pj_begins"), long("smp_pj_ends")
        put("smp_pj_begins", b + 1)                     # the LOAD's begin detour: silence
        step()
        began = i32("smp_pl_state")
        step(300)                                       # the LOAD's +Drive work (a fifth of a second)
        if long("smp_periods") % 2 != parity:
            step()
        end_p = long("smp_periods")
        put("smp_pj_ends", e + 1)                       # ... its end, no slot change: it failed
        call("smp_boot")                                # the UI pass the end is seen in
        at_end = i32("smp_pl_state")
        waited = None
        for _ in range(3000):
            if i32("smp_pl_state") == 0:
                waited = long("smp_periods") - end_p
                break
            step()
        settle()
        return {"began": began, "at_end": at_end, "periods_until_reload": waited, "even": end_p % 2 == 0}
    grace = [ended_load(0), ended_load(1)]
    p0 = (long("smp_periods") + 64) & ~1
    # v0.40 review: the DSP's load (display only, link.c) stamped in the pass it is read
    put("smp_periods", p0 + 8000)
    put("smp_load_peak", 500)
    put("smp_load_seen", (p0 + 8000) | 1)
    call("smp_dsp_load")
    load_shown = struct.unpack(">i", struct.pack(">I", guest_call.returned["d0"] & 0xFFFFFFFF))[0]
    notes["12b"] = {"grace": grace, "dsp_load": load_shown}
    facts["12b a LOAD that ends with no switch waits half a second for a NEW, on an even period and an odd one"] = (
        all(g["began"] == 1 and g["at_end"] == 1 and g["periods_until_reload"] is not None
            and 750 <= g["periods_until_reload"] < 1000 for g in grace)
        and [g["even"] for g in grace] == [True, False])
    facts["12b the DSP's load stamped in the same pass reads as seen (link.c, signed)"] = load_shown == 50
    settle()

    # 13. RIFT v0.50 (the owner, 2026-12-06: "the 32mb record space MUST clear with a new project"): the recordings'
    # area is the open project's alone. One valid list other than the owner's given a take over the area's whole
    # length (its RAM copy only, the owner flipped and back so the extents are built again): the recorder's room
    # here is the same as before and nothing holds it (v0.38..v0.49: under 64 KB, held by OTHER PROJS)
    settle()
    PLR = SM.MIRROR + 0x140000
    owner = i32("smp_pl_owner")
    other = next((p for p in range(129) if p != owner and m.read(PLR + 0xD3000 + 16 * p, 1)[0]), None)
    room13 = {}

    def room_now():
        call("smp_rec_place", 0, scratch)
        r = struct.unpack(">I", m.read(scratch, 4))[0]
        call("smp_rec_held", 0)
        return r, guest_call.returned["d0"] & 0xFFFFFFFF
    if other is not None:
        ldir = PLR + 0x1000 + 0x1000 * other
        k13 = 120                                   # a slot of the other list that holds nothing here
        was = m.read(ldir + 8 + 16 * k13, 16)

        def rebuild():                              # res_fresh rebuilds when the owner it was built for differs
            put("smp_pl_owner", 200)
            call("smp_pl_res_count")
            put("smp_pl_owner", owner)
        room13["before"] = room_now()
        m.write(ldir + 8 + 16 * k13, struct.pack("<IIII", base + SM.REC_OFFSET, SM.REC_BYTES // 2 - 256, 0x3F800000, 1))
        rebuild()
        room13["other_take"] = room_now()
        put("smp_place_skip", 4)                    # the control: other lists counted, as v0.38..v0.49
        room13["control"] = room_now()
        put("smp_place_skip", 0)
        m.write(ldir + 8 + 16 * k13, was)
        rebuild()
    notes["13"] = {"other_list": other, "rooms": room13}
    facts["13 another project's takes over the recordings' area hold none of it here (the area clears with the project)"] = (
        other is not None and room13["before"][0] >= 0x10000 and room13["other_take"] == room13["before"]
        and room13["control"][0] < 0x10000)          # (the control: the old rule sees the other take: NO ROOM)
    settle()

    # 14. RIFT v0.50: a project's takes in the area when its list is loaded (pools.c apply -> link.c smp_area_leave;
    # the v0.50 review's 2K-A1, 2K-A2): nothing is emptied. A take whose +DRIVE > RECORDED copy the library holds (its
    # LIBID: the library sum mixed with its area address, as rs_poll writes it) is queued and comes back from the
    # library into the pool's own room, its entry as it was but for the address; a take with no copy stays as it is
    # (apply holds it silent unless its list's sum checks: not reached here). (The directory set as the loaded list's
    # would leave it; smp_area_leave called as apply calls it.)
    watch["where"] = "14"
    call("smp_pl_dirp")
    dirp = guest_call.returned["d0"] & 0xFFFFFFFF
    k_back, k_kept = 100, 101
    area_at = base + SM.REC_OFFSET + 0x40000
    lib_sum = adler(libx)
    libid = (lib_sum ^ ((area_at * 0x9E3779B1) & 0xFFFFFFFF)) & 0xFFFFFFFF or 1
    e_back = struct.pack("<III", area_at, 1500, 0x3F800000) + bytes([1, 0, 0, 0])
    e_kept = struct.pack("<III", area_at + 0x10000, 900, 0x3F800000) + bytes([1, 0, 0, 0])
    m.write(dirp + 8 + 16 * k_back, e_back)
    m.write(dirp + SM.LIBID_OFFSET + 4 * k_back, struct.pack("<I", libid))
    m.write(dirp + SM.NAMES_OFFSET + SM.NAME_BYTES * k_back, b"LIBX ON".ljust(SM.NAME_BYTES, b"\0"))
    m.write(dirp + 8 + 16 * k_kept, e_kept)
    m.write(dirp + SM.LIBID_OFFSET + 4 * k_kept, struct.pack("<I", 0))
    # (v0.51, the review's negative control: a take of LIBX's frames whose LIBID is not LIBX's at its address: queued,
    # no copy found, it stays as it is, counted lost)
    k_wrong = 102
    e_wrong = struct.pack("<III", area_at + 0x20000, 1500, 0x3F800000) + bytes([1, 0, 0, 0])
    m.write(dirp + 8 + 16 * k_wrong, e_wrong)
    m.write(dirp + SM.LIBID_OFFSET + 4 * k_wrong, struct.pack("<I", libid ^ 0x5A5A))
    back0, lost0 = long("smp_ar_back"), long("smp_ar_lost")
    call("smp_area_leave")
    left = guest_call.returned["d0"] & 0xFFFFFFFF
    kept_now = [m.read(dirp + 8 + 16 * k, 16) for k in (k_back, k_kept)]
    m.write(dirp + 8 + 16 * k_kept, bytes(16))      # (the kept one's frames are not this harness's: out of the DSP watch)
    waited = None
    for i in range(4000):
        step()
        if long("smp_ar_back") > back0 and i32("smp_lstate") in (0, 4):
            waited = i
            break
    for i in range(400):                            # (the wrong one's turn: one take a pass)
        step()
        if long("smp_ar_lost") > lost0:
            break
    wrong_after = m.read(dirp + 8 + 16 * k_wrong, 16)
    m.write(dirp + 8 + 16 * k_wrong, bytes(16))
    settle()
    eb = struct.unpack_from("<4I", m.read(dirp + 8 + 16 * k_back, 16))
    in_area = base + SM.REC_OFFSET <= eb[0] < base + SM.REC_END
    got = on_disk(STORE_SECTOR + 1 + (eb[0] - base) // 512, (2 * 1500 + 1023) // 512) if eb[1] else b""
    off14 = (eb[0] - base) % 512
    frames_back = got[off14:off14 + 2 * 1500] == libx
    notes["14"] = {"left": left, "kept_at_once": [x == y for x, y in zip(kept_now, (e_back, e_kept))], "waited": waited,
                   "back": [hex(x) for x in eb], "ar_back": long("smp_ar_back") - back0,
                   "ar_lost": long("smp_ar_lost") - lost0, "frames_back": frames_back}
    notes["14"]["wrong_kept"] = wrong_after == e_wrong
    facts["14 a loaded project's takes stay named; one with a RECORDED copy comes back into the pool's room, whole; a wrong LIBID stays"] = (
        left == 2 and kept_now == [e_back, e_kept] and waited is not None and eb[1] == 1500
        and not in_area and eb[0] >= base + SM.DATA_OFFSET and frames_back and wrong_after == e_wrong
        and long("smp_ar_back") - back0 == 1 and long("smp_ar_lost") - lost0 == 1)
    settle()

    # 15. RIFT v0.52 (POOL IS FULL in a new project, the owner 2026-12-07: every project's samples held their room for
    # good, so a new project's LOAD TO PROJECT found none). (a) Another list's two library samples over both of the
    # pool's free areas: no room without the give-back; with it (a LOAD TO PROJECT's), room inside them. The control:
    # the same two with no library identity (LIBID 0) hold theirs either way. (b) A loaded project's library sample whose
    # frames another project's sample has since taken (LIBX's frames garbled under it): wrong twice, so it comes back
    # from the library into the pool's own room and plays, whole, its entry as before but for the address; the word
    # SAMPLES COMING BACK meanwhile. Section 9 is the control (the give-back off: silent, marked)
    watch["where"] = "15"
    settle()
    owner15 = i32("smp_pl_owner")
    other15 = next((p for p in range(129) if p != owner15 and m.read(PLR + 0xD3000 + 16 * p, 1)[0]), None)
    room15 = {}
    if other15 is not None:
        ld = PLR + 0x1000 + 0x1000 * other15
        lsum = PLR + 0x82000 + 0x200 * other15
        ks = (60, 61, 62, 63)
        was15 = (m.read(ld + 8 + 16 * 60, 64), m.read(ld + SM.LIBID_OFFSET + 4 * 60, 16), m.read(lsum + 4 * 60, 16))
        X = SM.REC_OFFSET - 0x10000                 # LIBX's copy here in the other list; everything else of both areas held
        xa = base + X
        ents = [struct.pack("<IIII", base + SM.DATA_OFFSET, (X - SM.DATA_OFFSET) // 2, 0x3F800000, 1),
                struct.pack("<IIII", xa, 1500, 0x3F800000, 1),
                struct.pack("<IIII", base + X + 0x1000, (SM.REC_OFFSET - X - 0x1000) // 2, 0x3F800000, 1),
                struct.pack("<IIII", base + SM.REC_END, (SM.POOL_BYTES - SM.REC_END) // 2, 0x3F800000, 1)]
        m.write(ld + 8 + 16 * 60, b"".join(ents))
        real = (adler(libx) ^ ((xa * 0x9E3779B1) & 0xFFFFFFFF)) & 0xFFFFFFFF or 1

        def rebuild15():
            put("smp_pl_owner", 200)
            call("smp_pl_res_count")
            put("smp_pl_owner", owner15)

        def room15_now(soft):
            call("smp_pool_room", 0x800, soft)
            return guest_call.returned["d0"] & 0xFFFFFFFF
        # (the review's P-A1: a LIBID the library has no copy for; P-A2: the list holds no sum for the slot)
        for tag, libid, sm in (("no_libid", 0, 1), ("libid_not_in_the_library", real ^ 0x5A5A, 1),
                               ("no_sum_in_its_list", real, 0), ("in_the_library", real, 1)):
            m.write(ld + SM.LIBID_OFFSET + 4 * 60, struct.pack("<IIII", 0, libid, 0, 0))
            m.write(lsum + 4 * 60, struct.pack("<IIII", 1, sm, 1, 1))
            rebuild15()
            u0 = long("smp_pl_soft_used")
            room15[tag] = (room15_now(0), room15_now(1), long("smp_pl_soft_used") - u0, long("smp_pl_res_soft"))
        m.write(ld + 8 + 16 * 60, was15[0])
        m.write(ld + SM.LIBID_OFFSET + 4 * 60, was15[1])
        m.write(lsum + 4 * 60, was15[2])
        rebuild15()
    notes["15a"] = {"other": other15, "rooms": {k: [hex(x) for x in v] for k, v in room15.items()}}
    held = [room15.get(t) for t in ("no_libid", "libid_not_in_the_library", "no_sum_in_its_list")]
    got = room15.get("in_the_library")
    facts["15a v0.52: another project's sample gives its room when the pool has none only if the library holds its copy and its list its sum (P-A1, P-A2); the rest keep theirs"] = (
        all(h is not None and h[0] == 0 and h[1] == 0 and h[2] == 0 for h in held)
        and got is not None and got[0] == 0 and got[1] == SM.REC_OFFSET - 0x10000 and got[2] == 1)
    settle()
    # (b) project 7 (its slot 3 is LIBX, its sum in 7's list) powered on with its frames wrong, as section 9b
    l15 = list_dir(7)
    r15 = {"owner": owner15}
    if l15 is not None and owner15 != 7 and pool_names(l15[0]).get(3) == "LIBX ON":
        e0 = entries(l15[0])[3]
        sec15 = STORE_SECTOR + 1 + (e0[0] - base) // 512 + 1
        disk[sec15] = bytes(b ^ 0x55 for b in disk.get(sec15, bytes(512)))
        q0, b0, mis15 = long("smp_ar_samples_q"), long("smp_ar_back"), long("smp_pl_mismatch")
        disk[sec15] = bytes(b ^ 0x55 for b in disk[sec15])   # (7 loaded whole first: then the frames go wrong under it)
        r15["switch"] = switch(os_load, 7)
        disk[sec15] = bytes(b ^ 0x55 for b in disk[sec15])
        words = watch["words"] = set()
        r15["case"] = power_cycle(7, limit=16000, until=lambda: long("smp_ar_back") > b0
                                  and entries(image_dir())[3][0] != e0[0])   # (back, and its directory saved: the watch's target)                # (the DSP's copy gone, as at a LOAD from a project without LIBX)
        for i in range(6000):
            step()
            if long("smp_ar_back") > b0 and i32("smp_pl_state") == 0 and i32("smp_lstate") in (0, 4):
                break
        settle()
        watch["words"] = None
        disk[sec15] = bytes(b ^ 0x55 for b in disk[sec15])   # (put back: the old place is no one's now)
        e1 = entries(image_dir())[3]
        got15 = on_disk(STORE_SECTOR + 1 + (e1[0] - base) // 512, (2 * 1500 + 1023) // 512)
        o15 = (e1[0] - base) % 512
        r15.update(queued=long("smp_ar_samples_q") - q0, back=long("smp_ar_back") - b0,
                   mismatch=long("smp_pl_mismatch") - mis15, moved=e1[0] != e0[0], same_rest=e1[1:] == e0[1:],
                   whole=got15[o15:o15 + 2 * 1500] == libx, plays=dsp_pool().get(3) == "LIBX ON",
                   bad=is_bad(3), words=sorted(words), steps=i, at=[hex(e0[0]), hex(e1[0])])
    notes["15b"] = r15
    facts["15b v0.52: a loaded project's sample whose room another took comes back from the library, whole, and plays"] = (
        r15.get("queued") == 1 and r15.get("back") == 1 and r15.get("mismatch") == 2 and r15.get("moved")
        and r15.get("same_rest") and r15.get("whole") and r15.get("plays") and r15.get("bad") == 0
        and "SAMPLES COMING BACK" in r15.get("words", []))
    settle()

    # 16. 2026-12-26: DN2 mk2's banks B..D (its own second list a project, 0x6E0600 and 0x6F0800): RIFT never read them, so a load could
    # land on their samples. Written here as mk2's pools.c writes them: project 40 (two copies, the newer counts), project 100 (the
    # second range), and project 41 of another generation (the control: void, as mk2 itself reads it)
    watch["where"] = "16"
    gen16, room0 = i32("smp_pl_gen"), {}
    MB = 1 << 20

    def bank_list(p_, c, seq, gen, banks):
        body = bytearray(463 * 512)
        for b_, ents in banks.items():
            at = (b_ - 1) * 25 * 512
            struct.pack_into("<I", body, at, 0x4C4F4F50)
            for k, (off, frames, fmt) in ents.items():
                struct.pack_into("<IIIBBBB", body, at + 8 + 16 * k, base + off, frames, 0x3F800000, fmt, 0, 0, 0)
        s_ = (0x6E0600 + 464 * (2 * p_ + c)) if p_ < 64 else (0x6F0800 + 464 * (2 * (p_ - 64) + c))
        h = struct.pack(">11I", 0x444E3242, 1, p_, seq, gen, csum(bytes(body)), 0, 0, 0, 0, 0)
        disk[s_] = (h + struct.pack(">I", csum(h) ^ 0x424C4B31)).ljust(512, b"\0")
        for k in range(463):
            blk = bytes(body[512 * k:512 * k + 512])
            if any(blk):
                disk[s_ + 1 + k] = blk

    def clash(lo, hi):
        call("smp_pl_clash", lo, hi)
        return guest_call.returned["d0"] & 0xFFFFFFFF
    top = 40 * MB
    spots = {"mono": (top, top + 20000), "stereo_end": (top + MB + 30000, top + MB + 40000), "range2": (top + 2 * MB, top + 2 * MB + 1000),
             "older": (top + 3 * MB, top + 3 * MB + 1000), "other_gen": (top + 4 * MB, top + 4 * MB + 1000),
             "past_end": (400 * MB - 4096, 400 * MB - 512)}
    for n_, (lo_, hi_) in spots.items():
        room0[n_] = clash(lo_, hi_)
    bank_list(40, 0, 7, gen16, {1: {0: (top, 10000, 1), 1: (400 * MB - 8192, 100000, 1)}, 3: {126: (top + MB, 10000, 2)}})
    bank_list(40, 1, 6, gen16, {2: {5: (top + 3 * MB, 500, 1)}})
    bank_list(100, 1, 1, gen16, {2: {9: (top + 2 * MB, 500, 1)}})
    bank_list(41, 0, 1, gen16 + 1, {1: {0: (top + 4 * MB, 500, 1)}})
    w16 = len(wlog)
    power_cycle(i32("smp_pl_owner"))
    room1 = {n_: clash(lo_, hi_) for n_, (lo_, hi_) in spots.items()}
    mk2_writes = [hex(x[0]) for x in wlog[w16:] if 0x6E0600 <= x[0] < 0x6F0000 or 0x6F0800 <= x[0] < 0x6FF000]
    notes["16"] = {"before": room0, "after": room1, "lists": i32("smp_pl_fx_lists"), "extents": i32("smp_pl_fx_n"), "on": i32("smp_pl_on"),
                   "writes": mk2_writes[:4]}
    facts["16 mk2's bank B, C, D samples are kept from use after a power-on (mono, a stereo one's second half, both ranges); an older copy and another generation's list hold nothing; its lists are never written"] = (
        not any(room0.values()) and i32("smp_pl_on") == 1 and i32("smp_pl_fx_lists") == 2 and i32("smp_pl_fx_n") == 4 and room1["past_end"] == 400 * MB
        and room1["mono"] == top + 20480 and room1["stereo_end"] == top + MB + 40448 and room1["range2"] == top + 2 * MB + 1024
        and room1["older"] == 0 and room1["other_gen"] == 0 and not mk2_writes)
    settle()
    # 16b. REVIEW-v0.62-t17 B5: the device refuses a read of one of mk2's lists: what it holds is not known, so the pools are off for this
    # power-on (K-A1's rule), and on again at the next
    io["refuse"] = {0x6F0800 + 464 * (2 * 36 + 1)}
    power_cycle(i32("smp_pl_owner"))
    off16, case16 = i32("smp_pl_on"), i32("smp_pl_boot_case")
    io.pop("refuse", None)
    io.pop("refuse_now", None)
    power_cycle(i32("smp_pl_owner"))
    notes["16b"] = {"on": off16, "case": case16, "back": i32("smp_pl_on"), "extents": i32("smp_pl_fx_n")}
    facts["16b a refused read of one of mk2's lists: the pools off for that power-on, nothing loaded over its samples; on again at the next"] = (
        off16 == 0 and case16 == 10 and i32("smp_pl_on") == 1 and i32("smp_pl_fx_n") == 4)
    settle()
    # 16c. REVIEW-v0.62-t18 B3: a read refused once (a header, and a bank's list of project 40) is asked for again: the pools on, all of mk2's kept
    io["refuse_once"] = {0x6F0800 + 464 * (2 * 36 + 1), 0x6E0600 + 464 * 2 * 40 + 1}
    power_cycle(i32("smp_pl_owner"))
    left16 = len(io.pop("refuse_once"))
    io.pop("refuse_now", None)
    notes["16c"] = {"on": i32("smp_pl_on"), "extents": i32("smp_pl_fx_n"), "not met": left16}
    facts["16c a read of mk2's lists refused once is asked for again: the pools on, the same samples kept"] = (
        left16 == 0 and i32("smp_pl_on") == 1 and i32("smp_pl_fx_n") == 4)
    settle()

    # 17. 0.62-t20 (after the owner's lost take): a take named and the project changed at once: its copy into RECORDED ends before the switch
    # (six seconds at most), whole, and nothing says it failed; a second one waiting too
    watch["where"] = "17"
    call("smp_pl_dirp")
    dirp = guest_call.returned["d0"] & 0xFFFFFFFF
    takes = {}
    for q_, (k_, n_) in enumerate(((96, 40000), (97, 9000))):
        at_ = SM.REC_OFFSET + 0x60000 + 0x20000 * q_
        fr_ = bytes(rng.randrange(256) for _ in range(2 * n_))
        pd_ = fr_ + bytes((-len(fr_)) % 512)
        for j_ in range(len(pd_) // 512):
            disk[STORE_SECTOR + 1 + at_ // 512 + j_] = pd_[512 * j_:512 * j_ + 512]
        m.write(dirp + 8 + 16 * k_, struct.pack("<III", base + at_, n_, 0x3F800000) + bytes([1, 0, 0, 0]))
        m.write(dirp + SM.LIBID_OFFSET + 4 * k_, bytes(4))
        known[base + at_] = fr_
        m.write(scratch + 0x300, f"ROAD {q_}".encode().ljust(36, b"\0"))
        takes[f"ROAD {q_}"] = fr_
        call("smp_rec_store_named", k_, scratch + 0x300)
    done17, fail17 = long("smp_rs_done"), long("rec_fail_why") if "rec_fail_why" in syms else 0
    other17 = 5 if i32("smp_pl_owner") != 5 else 6
    r17 = switch(os_load, other17)
    lib17 = {}
    for j_ in range(2048):
        e_ = on_disk(LIB + 1 + j_ // 8, 1)[64 * (j_ % 8):64 * (j_ % 8) + 64]
        nm_ = e_[24:60].split(b"\0")[0].decode("latin-1")
        if nm_ in takes:
            st_, fn_ = struct.unpack_from("<II", e_, 0)
            lib17[nm_] = 2 * fn_ == len(takes[nm_]) and on_disk(st_, (2 * fn_ + 511) // 512)[:2 * fn_] == takes[nm_]
    notes["17"] = {"done": long("smp_rs_done") - done17, "why": long("rec_fail_why") if "rec_fail_why" in syms else None, "why_before": fail17,
                   "in_recorded_whole": lib17, "owner": r17["owner"], "switches": r17["switches"]}
    facts["17 a take named and the project changed at once: both copies are in RECORDED, whole, before the switch, and nothing says they failed"] = (
        long("smp_rs_done") - done17 == 2 and lib17 == {n_: True for n_ in takes} and notes["17"]["why"] in (0, None, fail17)
        and r17["switches"] == 1 and r17["owner"] == other17)

    # 18. 0.62-t24: a take whose save the +Drive refused, then another change of the list, then off and on: neither the image's page nor the project's
    # list names it, and the power-on finds the image and its list agreeing (the superblock's sum is of the page as written, not of RAM: else case 6);
    # a switch away and back does not bring it either. Control: without the rule both name it
    if "smp_unsaved_out" in syms:
        watch["where"] = "18"
        settle()
        own18 = i32("smp_pl_owner")
        plain18 = power_cycle(own18)

        def lost18(k_, mb_):
            at_ = SM.REC_OFFSET + (mb_ << 20)
            lo_ = STORE_SECTOR + 1 + at_ // 512
            io["refuse_w"] = range(lo_, lo_ + 16)
            call("smp_save_recording", k_, at_ - SM.REC_OFFSET, 4000)
            for _ in range(4000):
                step()
                if i32("smp_saved") != 0:
                    break
            io.pop("refuse_w", None)
            return i32("smp_saved") == -1 and long("smp_save_why") == 4

        def other18(name):                       # another change: a sample that is in the list renamed
            k_ = min(pool_names(image_dir()))
            m.write(scratch + 0x300, name.encode().ljust(36, b"\0"))
            call("smp_rename", k_, scratch + 0x300)
            for _ in range(3000):
                step()
            settle()
            return name_of(image_dir(), k_)[:5] == name[:5]

        def named18(k_):
            l_ = list_dir(own18)
            return [bool(entries(image_dir())[k_][1]), None if l_ is None else bool(entries(l_[0])[k_][1]), None if l_ is None else bool(l_[1][k_])]
        fail18, ren18 = lost18(100, 20), other18("AFTER")
        ram18 = struct.unpack("<I", m.read(dirp + 8 + 16 * 100 + 4, 4))[0]
        n18 = named18(100)
        case18 = power_cycle(own18)
        n18b = named18(100)
        fail18b, ren18b = lost18(101, 21), other18("AGAIN")
        o18 = 5 if own18 != 5 else 6
        switch(os_load, o18)
        switch(os_load, own18)
        n18c = named18(101)
        put("smp_unsaved_out", 0)
        fail18c, ren18c = lost18(102, 22), other18("THIRD")
        n18d = named18(102)
        put("smp_unsaved_out", 1)
        call("smp_discard", 102)
        for _ in range(3000):
            step()
        notes["18"] = {"failed": [fail18, fail18b, fail18c], "renamed": [ren18, ren18b, ren18c], "in_ram": ram18, "named": n18, "after_power_on": n18b,
                       "after_switches": n18c, "control": n18d, "case": case18, "plain_case": plain18}
        facts["18 a take never saved, then another change, then off and on: in neither list nor its sums, and the power-on finds them agreeing"] = (
            fail18 and ren18 and ram18 == 4000 and n18 == [False] * 3 and n18b == [False] * 3 and case18 == plain18 != 6)
        facts["18b a take never saved, then another project and back: still in neither"] = fail18b and ren18b and n18c == [False] * 3
        facts["18c control: without the rule both lists name it"] = fail18c and ren18c and n18d[:2] == [True, True]

    facts["the DSP never held another project's sample, nor one half sent"] = not watch["bad"] and watch["checked"] > 0
    notes["dsp_watch"] = {"checked": watch["checked"], "bad": watch["bad"], "edit_lag": watch.get("edit_lag", 0)}
    io.pop("log", None)
    return {"facts": facts, "notes": notes, "ok": all(facts.values())}
