"""v0.62: the +Drive export's requests through stock's whole receive and send path, thousands at a time.

    ../digikit/.venv/bin/python -u scripts/emu_export_soak.py --build DIR --syms SYMS.json [--runs plain,stall,...]
        [--asks N] [--json OUT]

DIR holds the built section 3 (`section_3_MAIN_OS.bin`), SYMS the build's layout symbols ({name: address});
`scripts/build_export_soak.py` writes both, for the link as it is and as it was before v0.62.

What runs is the firmware's own code: the USB endpoint interrupt (0x40006e9a), its receive callback, the
deferred-call task (0x40000ea0, priority 9), the MIDI parser (0x4011f0e0) and its pools, the MIDI input task
(0x40120722, priority 7), the SysEx router, RIFT's link, the +Drive's lock, stock's sender (0x40004734) with its
ring, descriptors and 50 ms watchdog (0x400042ba), the tick task that finishes a flush (0x4000713e), the
scheduler and the semaphores: nothing is satisfied by force, a task that waits stays waiting.

Modelled here, in Python: the USB controller's registers and descriptors (endpoint 1 both ways), a computer that
asks READ after READ and asks again when no answer comes, the time (100 instructions a microsecond; idle time is
skipped), DMA timer 1 (the sleep), and the card's transfer (a wait of --card microseconds under stock's lock).

NOT modelled: the audio interrupt and its load, the UI task's own work (a stand-in runs smp_ex_watch every 10 ms),
the real card controller and its interrupts, USB bus errors, the controller's own prefetch of a descriptor, the
cache, any silicon erratum, a real computer's drivers. A fault that lives there cannot show here.
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import random
import struct
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "digikit"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools"))
sys.path.insert(0, str(HERE.parent / "src"))

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE            # noqa: E402
from unicorn import m68k_const as K                                                # noqa: E402
from emu.harness import Machine                                                    # noqa: E402
from emulib.image import code_chunks                                               # noqa: E402
from emu_lib_nest import LIB, LIB_DATA, LIB_INDEX, adler, entry, old_library      # noqa: E402, F401
from dn2probe import pack7, unpack7                                                # noqa: E402

BASE = 0x40000400
IPUS = 100                                      # instructions a microsecond
H = 0x47800000                                  # this harness's own code and stacks (past every chunk)
IDLE, UI, CARD, POST, UI_SEM, CARD_SEM = H, H + 0x100, H + 0x200, H + 0x300, H + 0x400, H + 0x410
IDLE_TCB, UI_TCB, RET, OUT_TCB = H + 0x500, H + 0x600, H + 0x700, H + 0x800
STACKS = H + 0x10000
CUR, READY = 0x4664ACDC, 0x4664AC9C
E220, E224, E22C, E234 = 0x4058E220, 0x4058E224, 0x4058E22C, 0x4058E234
USB_LOCK = 0x4664ADE4
SPINS = (0x400047A2, 0x40004774)
HDR = bytes([0xF0, 0, 0x20, 0x3C, 0x7D, 1])


class Unit:
    def __init__(self, build, syms, card_us=400, frames=60000, seed=1):
        self.m = m = Machine()
        self.uc = uc = m.uc
        self.syms, self.card_us = syms, card_us
        self.rng = random.Random(seed)
        image = (pathlib.Path(build) / "section_3_MAIN_OS.bin").read_bytes()
        for va, size in ((0x40000000, 0x7900000), (0x4E000000, 0x1000000), (0x80000000, 0x100000)):
            uc.mem_map(va, size)
        m.load(image, BASE)
        chunks = code_chunks(image)
        for load, length, bss, _init, blob in chunks:
            m.load(blob + bytes(bss), load)
        self.now = 0.0                          # microseconds
        self.events = []                        # (time, serial, function)
        self.serial = 0
        self.pend = {}                          # vector -> level
        self.idle = False
        self.stats = collections.Counter()
        for load, code in [(BASE, image[:0x140000])] + [(c[0], c[4]) for c in chunks]:
            m.install_isa_patches_scoped(code, load)
        m.install_exceptions(on_unhandled=lambda v: self.dead(f"vector {v} with no handler"))
        self.fault = None
        self.usb_init()
        self.boot(frames)

    def dead(self, why):
        self.fault = f"{why} at pc {self.uc.reg_read(K.UC_M68K_REG_PC):#x}"

    # -- small things ------------------------------------------------------------------
    def r(self, a):
        return struct.unpack(">I", self.uc.mem_read(a, 4))[0]

    def w(self, a, v):
        if a >> 28 not in (4, 8):
            self.m.ensure(a)
        self.uc.mem_write(a, struct.pack(">I", v & 0xFFFFFFFF))

    def at(self, dt, fn):
        self.serial += 1
        self.events.append((self.now + dt, self.serial, fn))
        self.events.sort()

    def call(self, fn, *args):
        """before the scheduler runs: a routine called as the power-on code calls it"""
        sp = STACKS + 0x7000
        self.uc.mem_write(sp, struct.pack(">I", RET) + b"".join(struct.pack(">I", a & 0xFFFFFFFF) for a in args))
        self.uc.reg_write(K.UC_M68K_REG_SR, 0x2700)
        self.uc.reg_write(K.UC_M68K_REG_A7, sp)
        self.uc.emu_start(fn, RET, count=20_000_000)
        pc = self.uc.reg_read(K.UC_M68K_REG_PC)
        if pc != RET or self.fault:
            raise SystemExit(f"call {fn:#x} did not return: pc {pc:#x} {self.fault}")
        return self.uc.reg_read(K.UC_M68K_REG_D0)

    def task(self, tcb, code, prio, k):
        self.call(0x400012C8, tcb, code, prio, STACKS + 0x8000 * k, 0x4000)
        self.call(0x40001314, tcb)

    # -- power-on: the parts of it this path needs, each stock's own -----------------------
    def boot(self, frames):
        uc, m, s = self.uc, self.m, self.syms
        for v in range(2, 256):
            self.w(0x40000000 + 4 * v, 0x40001252)
        for v, h in ((32, 0x40000410), (205, 0x40000410), (134, 0x40006E9A), (207, 0x40002A18)):
            self.w(0x40000000 + 4 * v, h)

        def bitrev(uc_, a, n, u):               # (as emulib.machine: BITREV is not decoded by the emulator)
            sp = uc.reg_read(K.UC_M68K_REG_A7)
            fv, sr, pc = struct.unpack(">HHI", bytes(uc.mem_read(sp, 8)))
            op = struct.unpack(">H", bytes(uc.mem_read(pc, 2)))[0]
            if (fv >> 2) & 0xFF != 4 or op & ~0x207 != 0xC0:                # (BYTEREV, 0x02C0, is not either)
                self.fault = f"exception {(fv >> 2) & 0xFF} at {pc:#x} ({op:#06x})"
                uc.emu_stop()
                return
            reg = K.UC_M68K_REG_D0 + (op & 7)
            v = uc.reg_read(reg) & 0xFFFFFFFF
            uc.reg_write(reg, int.from_bytes(v.to_bytes(4, "big"), "little") if op & 0x200 else int(f"{v:032b}"[::-1], 2))
            uc.reg_write(K.UC_M68K_REG_A7, sp + 8)
            uc.reg_write(K.UC_M68K_REG_SR, sr)
            uc.reg_write(K.UC_M68K_REG_PC, pc + 2)
        uc.hook_add(UC_HOOK_CODE, bitrev, begin=0x40001252, end=0x40001252)
        self.call(0x4000045C)                   # the internal RAM's code and data
        uc.mem_write(IDLE, bytes.fromhex("60fe"))                              # bra.s itself
        ui = b"\x48\x79" + struct.pack(">I", UI_SEM) + bytes.fromhex("4eb94000141a588f")
        ui += (b"\x4e\xb9" + struct.pack(">I", s["smp_ex_watch"]) if "smp_ex_watch" in s else b"")
        uc.mem_write(UI, ui + bytes([0x60, (-len(ui) - 2) & 0xFF]))
        lock = b"\x48\x79" + struct.pack(">I", 0x4667AD00)
        card = lock + bytes.fromhex("4eb9400015a0588f")                       # stock's lock on the card
        self.card_start = CARD + len(card)
        card += b"\x48\x79" + struct.pack(">I", CARD_SEM) + bytes.fromhex("4eb94000141a588f")
        card += lock + bytes.fromhex("4eb9400016d2588f70004e75")
        uc.mem_write(CARD, card)
        self.posts = {}
        for k, sem in enumerate((UI_SEM, CARD_SEM)):
            va = POST + 0x40 * k                # an interrupt that posts SEM, as stock's timers' do
            uc.mem_write(va, bytes.fromhex("4feffff048d70303") + b"\x48\x79" + struct.pack(">I", sem)
                         + bytes.fromhex("4eb94000155c588f4cd703034fef00104e73"))
            self.w(0x40000000 + 4 * (240 + k), va)
            self.posts[sem] = 240 + k
        # the cable: what stock's USB interrupt calls when it goes (0x4000436e) and when the computer has set the
        # unit up again (0x400043e2, high speed)
        for vec, fn in ((242, b"\x42\xa7\x4e\xb9\x40\x00\x43\x6e"), (243, b"\x48\x78\x00\x01\x4e\xb9\x40\x00\x43\xe2")):
            va = POST + 0x40 * (vec - 240)
            uc.mem_write(va, bytes.fromhex("4feffff048d70303") + fn + bytes.fromhex("588f4cd703034fef00104e73"))
            self.w(0x40000000 + 4 * vec, va)
        self.call(0x400012C8, IDLE_TCB, IDLE, 1, STACKS, 0x4000)
        self.w(CUR, IDLE_TCB)
        self.call(0x40001314, IDLE_TCB)
        self.call(0x40001118)                   # the deferred-call task
        self.call(0x40002BF0)                   # the tick task
        self.call(0x4011EE3C)                   # the SysEx parser's pools
        self.call(0x4000434A, 0x4011F0E0, 0x4011F314)
        self.call(0x4000580A)                   # the descriptors
        for k in range(8):
            self.w(0x4058E2D8 + 4 * k, 0x4058E2F8 + 4 * k)
        self.w(0x4058E2D4, 8)                   # the USB timer callbacks' eight places
        self.call(0x40002AA4, 0x4000713E, 4)    # a flush's finish, by the tick task
        self.call(0x4012207A)                   # the MIDI input task and its queues
        self.task(UI_TCB, UI, 6, 2)
        self.w(0x446478D0, 1)
        # the library: 0x700000 on, sample 3 long enough to read for hours
        self.disk = {}
        old_library(self.disk)
        self.frames = frames
        self.data = random.Random(7).randbytes(2 * frames)
        first = LIB_DATA + 64
        for k in range((len(self.data) + 511) // 512):
            self.disk[first + k] = self.data[512 * k:512 * k + 512].ljust(512, b"\0")
        idx = bytearray(self.disk[LIB_INDEX])
        idx[192:256] = entry(first, frames, 4, "LONG", adler(self.data))
        self.disk[LIB_INDEX] = bytes(idx)
        uc.mem_write(0x4012C59A, b"\x4e\xf9" + struct.pack(">I", CARD))
        self.booting = True
        uc.hook_add(UC_HOOK_CODE, self.card_read, begin=0x4012C59A, end=0x4012C59A)
        uc.hook_add(UC_HOOK_CODE, self.card_go, begin=self.card_start, end=self.card_start)
        uc.mem_write(0x4012C780, bytes.fromhex("70004e75"))
        self.w(0x4461B68C, 1)
        self.w(0x4461B6B0, 0x3A00000)
        self.call(s["smp_lib_boot"])
        self.booting = False
        if self.r(s["smp_lib_state"]) != 2:
            raise SystemExit("the library was not read")
        uc.hook_add(UC_HOOK_CODE, self.at_idle, begin=IDLE, end=IDLE)
        for a in SPINS:
            uc.hook_add(UC_HOOK_CODE, self.at_spin, begin=a, end=a)
        uc.hook_add(UC_HOOK_MEM_WRITE, self.at_intfrc, begin=0xFC050014, end=0xFC050017)
        uc.hook_add(UC_HOOK_MEM_WRITE, self.at_timer, begin=0xFC074000, end=0xFC074007)
        uc.hook_add(UC_HOOK_CODE, lambda *a: self.count("rx_message"), begin=s["smp_rx"], end=s["smp_rx"])
        self.call(0x400043E2, 1)                # USB set up, high speed: what connecting the cable does
        # and go: the idle task first
        self.w(0x4058E208, 0)
        self.uc.reg_write(K.UC_M68K_REG_SR, 0x2000)
        self.uc.reg_write(K.UC_M68K_REG_A7, STACKS + 0x3F00)
        self.uc.reg_write(K.UC_M68K_REG_PC, IDLE)
        self.pend[205] = 1
        self.at(8800, self.tick)
        self.at(10000, self.usb_timer)
        self.at(10000, self.ui_tick)

    def count(self, what):
        self.stats[what] += 1

    def card_read(self, uc, a, n, u):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        sector, size, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        uc.mem_write(buf, b"".join(self.disk.get(sector + k, bytes(512)) for k in range(size // 512)))
        self.count("card_reads")

    def card_go(self, uc, a, n, u):
        if self.booting:
            self.w(CARD_SEM, 1)
        else:
            self.at(self.card_us, lambda: self.irq(self.posts[CARD_SEM], 2))

    def tick(self):
        self.irq(207, 3)
        self.at(8800, self.tick)

    def ui_tick(self):
        if "smp_periods" in self.syms:
            self.w(self.syms["smp_periods"], int(self.now * 1500 / 1e6))
        self.irq(self.posts[UI_SEM], 2)
        self.at(10000, self.ui_tick)

    # -- interrupts, time ----------------------------------------------------------------
    def irq(self, vec, level):
        self.pend[vec] = level

    def at_idle(self, uc, a, n, u):
        self.idle = True
        uc.emu_stop()

    def at_spin(self, uc, a, n, u):
        if a == SPINS[0]:                       # (each event passes here once: counted when it waits)
            waits = self.r(E224) + uc.reg_read(K.UC_M68K_REG_D2) > 4091
        else:
            waits = self.r(E224) >= uc.reg_read(K.UC_M68K_REG_D1)
        if waits:                               # only an interrupt can end it: on to the next event
            self.stats["spin_waits"] += 1
            self.idle = True
            uc.emu_stop()

    def at_intfrc(self, uc, t, a, n, v, u):
        if v & 0x2000:
            self.pend[205] = 1
        else:
            self.pend.pop(205, None)

    def at_timer(self, uc, t, a, n, v, u):
        if a == 0xFC074004:
            self.sleep_us = v
        elif a == 0xFC074000 and v & 1:
            self.count("sleeps")
            self.at(max(1, self.sleep_us), lambda: self.irq(97, 2))

    def step(self, limit):
        """to the next event or 400 instructions on, whichever is first"""
        while self.events and self.events[0][0] <= self.now:
            self.events.pop(0)[2]()
        ipl = (self.uc.reg_read(K.UC_M68K_REG_SR) >> 8) & 7
        todo = [(lv, v) for v, lv in self.pend.items() if lv > ipl]
        if todo:
            lv, v = max(todo)
            if v != 205:                        # (the scheduler clears its own request)
                del self.pend[v]
            else:
                self.pend.pop(205)
            self.m.raise_vector(v, level=lv)
            self.idle = False
        elif self.idle:                         # nothing to run: on to the next event
            self.now = min(self.events[0][0], limit)
            if self.now >= limit:
                return
            return
        self.idle = False
        n = 400
        pc = self.uc.reg_read(K.UC_M68K_REG_PC)
        self.uc.emu_start(pc, RET, count=n)
        if not self.idle:
            self.now += n / IPUS
        else:
            self.now += 0.5

    def run_until(self, t, done=lambda: False):
        while self.now < t and not self.fault and not done():
            self.step(t)
        if self.fault:
            raise SystemExit(f"the machine stopped: {self.fault}")

    # -- the USB controller --------------------------------------------------------------
    def usb_init(self):
        self.reg = collections.defaultdict(int)
        self.cur = {1: 0, 17: 0, 19: 0}         # the descriptor each direction is on (0: not primed); 19: endpoint 3 IN, USB AUDIO's stream
        self.audio = None                       # the computer takes endpoint 3's packets: called with each one's bytes
        self.reg[0xFC0B01A4] = 1 << 11          # the cable is in
        self.on_run = lambda up: None           # the unit starts or stops its controller
        self.host_q = collections.deque()       # packets to the unit
        self.host_in = bytearray()
        self.stalled = False                    # the computer takes nothing
        self.on_message = lambda b: None
        self.cut_in = self.cut_out = lambda: False
        self.uc.hook_add(UC_HOOK_MEM_READ, self.usb_read, begin=0xFC0B0140, end=0xFC0B01CF)
        self.uc.hook_add(UC_HOOK_MEM_WRITE, self.usb_write, begin=0xFC0B0140, end=0xFC0B01CF)
        self.polling = False

    def usb_read(self, uc, t, a, n, v, u):
        a &= ~3
        if a == 0xFC0B014C:
            self.reg[a] = int(self.now / 125) & 0x3FFF
        elif a == 0xFC0B01B8:
            self.reg[a] = sum(1 << b for b, d in self.cur.items() if d)
        elif a in (0xFC0B01B0, 0xFC0B01B4, 0xFC0B01AC):
            self.reg[a] = 0
        self.w(a, self.reg[a])

    def usb_write(self, uc, t, a, n, v, u):
        v &= 0xFFFFFFFF
        if a in (0xFC0B0144, 0xFC0B0178, 0xFC0B01BC, 0xFC0B01AC):      # write one to clear
            self.reg[a] &= ~v
        elif a == 0xFC0B01B0:
            for b, qh in ((1, 0x80), (17, 0xC0), (19, 0x1C0)):
                if v >> b & 1:
                    d = self.r(0x80000000 + qh + 8)
                    self.cur[b] = 0 if d & 1 else d
                    self.count("primes")
            self.kick()
        elif a == 0xFC0B01B4:
            for b in (1, 17, 19):
                if v >> b & 1 and self.cur[b]:
                    self.cur[b] = 0
                    self.count("flushes_with_data")
        else:
            was, self.reg[a] = self.reg[a], v
            if a == 0xFC0B0140 and (was ^ v) & 1:
                if not v & 1:                       # stopped: nothing goes either way, the computer sees the unit leave
                    self.cur = {b: 0 for b in self.cur}
                    self.host_q.clear()
                    self.host_in.clear()
                    self.sx = None
                    self.packets, self.bad_frames, self.live_frames = 0, 0, 0       # (what is counted is the new choice's)
                    getattr(self, "sizes", {}).clear()
                self.on_run(v & 1)

    # -- USB AUDIO's stream (endpoint 3 IN) and a change of USB CONFIG (2026-12-25, the owner's condition for USB MULTI) ----------
    def stream_init(self):
        s = lambda site: self.r(site + 2)       # noqa: E731  (what the build's jsr/jmp at a site goes to)
        self.um = {"send": s(0x40027772), "start": s(0x4000655E), "mode": s(0x40104B22)}
        q = H + 0x900                           # stock's USB queue (its readers are the UI's, not here)
        self.w(0x402875A8, q)
        for k, v in enumerate((0, 0, 0, 0, 15, q + 0x40, 0)):
            self.w(q + 4 * k, v)
        self.w(0x4058E2A8, 2)
        self.w(0x4058E2A4, 1076393392 + 40 * 2)
        save, rest = "4feffff048d70303", "4cd703034fef00104e73"
        frames = H + 0xA00
        for vec, fn in ((244, b"\x48\x78\x00\x20\x48\x79" + struct.pack(">I", frames) + b"\x4e\xb9" + struct.pack(">I", self.um["send"])),
                        (245, b"\x48\x78\x00\x01\x42\xa7\x4e\xb9" + struct.pack(">I", self.um["start"]))):
            va = H + 0x1000 + 0x40 * (vec - 244)
            if vec == 245:                      # (one argument: the alternate setting)
                fn = b"\x48\x78\x00\x01\x4e\xb9" + struct.pack(">I", self.um["start"]) + bytes.fromhex("588f")
            else:
                fn += bytes.fromhex("508f")
            self.uc.mem_write(va, bytes.fromhex(save) + fn + bytes.fromhex(rest))
            self.w(0x40000000 + 4 * vec, va)
        self.mode_sem, self.mode_arg, code = H + 0x420, H + 0x430, H + 0x1100    # a task beside the UI's: the menu's choice
        self.uc.mem_write(code, b"\x48\x79" + struct.pack(">I", self.mode_sem) + bytes.fromhex("4eb94000141a588f")
                          + b"\x2f\x39" + struct.pack(">I", self.mode_arg) + b"\x4e\xb9" + struct.pack(">I", self.um["mode"])
                          + bytes.fromhex("588f60e2"))
        va = H + 0x1180
        self.uc.mem_write(va, bytes.fromhex(save) + b"\x48\x79" + struct.pack(">I", self.mode_sem) + bytes.fromhex("4eb94000155c588f") + bytes.fromhex(rest))
        self.w(0x40000000 + 4 * 246, va)
        self.packets, self.sizes, self.blocks, self.took = 0, collections.Counter(), 0, 0.0
        for a in range(0, 0x1000, 4):           # each channel its own steady value: SSI slot c: 0x10000 (c + 1), SPI sample c likewise
            self.w(0x4E6DF100 + a, 0x10000 * (a // 4 % 16 + 1) if a // 4 % 16 < 14 else 0)
        self.uc.mem_write(0x800053C0, b"".join(bytes([15 + c, 0, 0]) for c in range(28)) * 32)
        chans = [2 + c + 1 for c in range(12)] + [15 + c for c in range(20)] + [1, 2] + [35 + c for c in range(8)]
        self.want = b"".join(bytes([0, 0, c]) for c in chans)
        self.bad_frames, self.live_frames = 0, 0

    def choose(self, cfg):
        """USB CONFIG picked in the menu: saved, then stock's own call (0x40104b22's target for both USB AUDIO choices)"""
        self.uc.mem_write(0x405CD898, bytes([cfg]))
        self.w(self.mode_arg, 2 if cfg == 0 else 5)
        self.count("usb_config")
        self.irq(246, 2)

    def block(self):
        self.irq(244, 5)
        self.blocks += 1
        self.at(2000 / 3, self.block)

    def frame_time(self):
        """each microframe the computer takes one packet of the stream, when there is one"""
        d = self.cur[19]
        if d and self.reg[0xFC0B0140] & 1 and self.r(d + 4) & 0x80:
            n, buf = self.r(d + 4) >> 16 & 0x7FFF, self.r(d + 8)
            got = bytes(self.uc.mem_read(buf, n))
            self.packets += 1
            self.sizes[n] += 1
            if n % 126 == 0:
                for o in range(0, n, 126):
                    if any(got[o:o + 126]):
                        self.live_frames += 1
                        self.bad_frames += got[o:o + 126] != self.want
            ioc = self.r(d + 4) & 0x8000
            e284, had = self.r(0x4058E284), self.pend.get(134)
            self.retire(19, 0)
            if not ioc and not had:             # (an interrupt only where the descriptor asks for one)
                self.pend.pop(134, None)
                self.w(0x4058E284, e284)
        self.at(125, self.frame_time)

    def set_up(self, stream):
        """the computer sees the unit and sets it up: stock's own interrupt calls the running mode's start; then the stream's setting"""
        self.w(0x4058E238, 1)
        self.uc.mem_write(0x4058E2AC, b"\x01")
        self.w(0x4058E284, self.r(0x4058E284) | 0x100)
        self.irq(134, 4)
        if stream:
            self.at(50_000, lambda: self.irq(245, 4))

    def kick(self):
        if not self.polling:
            self.polling = True
            self.at(60, self.bus)

    def retire(self, b, left, status=0):
        d = self.cur[b]
        tok = self.r(d + 4)
        self.w(d + 4, (left & 0x7FFF) << 16 | (tok & 0x8000) | status)
        self.w(d + 12, (self.r(d + 12) & ~0x7FF) | (int(self.now / 1000) & 0x7FF))
        nxt = self.r(d)
        self.cur[b] = 0 if nxt & 1 or status or not self.r(nxt + 4) & 0x80 else nxt
        self.reg[0xFC0B01BC] |= 1 << b
        self.w(0x4058E284, self.r(0x4058E284) | 1)
        self.irq(134, 4)

    def bus(self):
        """one turn of the computer's controller, every 60 us while there is anything to do"""
        self.polling = False
        d = self.cur[17]
        if not self.stalled:
            if d and self.r(d + 4) & 0x80:
                n, buf = self.r(d + 4) >> 16 & 0x7FFF, self.r(d + 8)
                got = bytes(self.uc.mem_read(buf, n))
                if self.cut_in():                   # the reply's second half never reaches the program
                    self.count("replies_cut")
                    got = got[:n // 8 * 4]
                self.host_in += got
                self.retire(17, 0)
                self.take()
            else:
                self.reg[0xFC0B0178] |= 1 << 17      # nothing for it: the NAK bit
        d = self.cur[1]
        if self.host_q and d and self.r(d + 4) & 0x80:
            p = self.host_q.popleft()
            if p == "error":                    # the transfer ends with the controller's error bit, then it halts
                self.retire(1, 512, 0x08)
                self.count("rx_errors")
            else:
                self.uc.mem_write(self.r(d + 8), p)
                self.retire(1, 512 - len(p))
                self.count("rx_packets")
                if not p:
                    self.count("rx_empty")
        if (self.host_q and self.cur[1]) or (self.cur[17] and not self.stalled):
            self.kick()

    def replug(self, out_ms=500):
        """the cable out for OUT_MS and in again; what was on its way is lost"""
        self.count("replugs")
        self.host_q.clear()
        self.host_in.clear()
        self.sx = None
        self.irq(242, 4)
        self.at(out_ms * 1000, lambda: self.irq(243, 4))
        self.run_until(self.now + out_ms * 1000 + 100_000)

    def usb_timer(self):
        if self.reg[0xFC0B0148] >> 24 & 1:
            if not self.stalled and not self.cur[17]:
                self.reg[0xFC0B0178] |= 1 << 17
            self.w(0x4058E284, self.r(0x4058E284) | 1 << 24)
            self.irq(134, 4)
        self.kick()
        self.at(10000, self.usb_timer)

    def take(self):
        out = getattr(self, "sx", None)
        for o in range(0, len(self.host_in) // 4 * 4, 4):
            cin, b = self.host_in[o] & 15, self.host_in[o + 1:o + 4]
            if cin not in (4, 5, 6, 7):
                continue
            b = b[:{4: 3, 5: 1, 6: 2, 7: 3}[cin]]
            if b[0] == 0xF0:
                out = bytearray()
            if out is None:
                self.count("host_stray")
                continue
            out += b
            if cin != 4:
                msg, out = bytes(out), None
                self.on_message(msg)
        del self.host_in[:len(self.host_in) // 4 * 4]
        self.sx = out

    def send(self, msg, packet=512):
        ev = b""
        for o in range(0, len(msg), 3):
            g = msg[o:o + 3]
            last = o + 3 >= len(msg)
            ev += bytes([4 if not last else 4 + len(g)]) + g.ljust(3, b"\0")
        if self.cut_out():                          # .. or a request's, the unit
            self.count("requests_cut")
            ev = ev[:len(ev) // 8 * 4]
        for o in range(0, len(ev), packet):
            self.host_q.append(ev[o:o + packet])
        self.kick()


class Page:
    """a computer exporting: one READ at a time, asked again after TIMEOUT without its answer"""

    def __init__(self, u, timeout=200_000, burst=1):
        self.u, self.timeout, self.burst = u, timeout, burst
        self.at, self.seq, self.good, self.wrong, self.retries, self.late = 0, 0, 0, 0, 0, 0
        self.wait = {}
        self.got = {}
        self.drop = lambda: False
        self.paused = False
        self.max_gap, self.last = 0, 0.0
        u.on_message = self.message

    def ask(self, cmd, payload):
        self.seq = (self.seq + 1) & 0x3FFF
        self.u.send(HDR + pack7(struct.pack(">HB", self.seq, cmd) + payload) + b"\xF7")
        return self.seq

    def pump(self):
        if self.paused:
            return
        while len(self.wait) < self.burst:
            if self.at >= len(self.u.data):
                self.at = 0
            self.one(self.at)
            self.at += 128
        for q, (at, t) in list(self.wait.items()):
            if self.u.now - t > self.timeout:
                del self.wait[q]
                self.retries += 1
                self.one(at)

    def one(self, at):
        q = self.ask(38, struct.pack("<HI", 3, at))
        self.wait[q] = (at, self.u.now)

    def message(self, msg):
        if not msg.startswith(HDR):
            return
        r = unpack7(msg[6:-1])
        if len(r) < 4:
            self.wrong += 1
            return
        q = r[0] << 8 | r[1]
        if r[2] == 38 | 0x80:
            if self.drop():
                self.u.count("replies_lost")
                return
            if q not in self.wait:
                self.late += 1
                return
            at, _t = self.wait.pop(q)
            if r[3] == 0 and bytes(r[4:]) == self.u.data[at:at + 128]:
                self.good += 1
                self.max_gap = max(self.max_gap, self.u.now - self.last)
                self.last = self.u.now
            else:
                self.wrong += 1
                self.wrong_log = getattr(self, "wrong_log", []) + [(round(self.u.now / 1e3), r[3], at, len(r) - 4, sum(x != y for x, y in zip(r[4:], self.u.data[at:at + 128])))]
        else:
            self.got[q] = (r[2] & 0x7F, r[3], bytes(r[4:]))
        self.pump()

    def query(self, cmd, payload=b"", wait=1_000_000, tries=3):
        """a request on its own, asked again up to TRIES times -> (status, payload) or None"""
        for _ in range(tries):
            q = self.ask(cmd, payload)
            self.u.run_until(self.u.now + wait, lambda: q in self.got)
            if q in self.got:
                return self.got.pop(q)[1:]
        return None

    def read(self, n, limit_s, each=None):
        """N more good answers, or LIMIT_S seconds of the unit's time without a single one"""
        goal, self.last, self.max_gap = self.good + n, self.u.now, 0
        nxt = 0
        self.trace, mark = [], self.good
        while self.good < goal and self.u.now - self.last < limit_s * 1e6:
            self.pump()
            self.u.run_until(self.u.now + 5000, lambda: self.good >= goal)
            # stock's words all along: in ten parts, each the most of the bytes queued and of the buffers in
            # use, the times 0x4058e220 was 0, the least armed
            if self.good >= mark:
                self.trace.append([self.good, 0, 0, 0, 9])
                mark += max(1, n // 10)
            w, t = words(self.u), self.trace[-1]
            t[1], t[2], t[3], t[4] = max(t[1], w["pending"]), max(t[2], w["buffers"]), t[3] + (not w["up"]), min(t[4], w["armed"])
            if each and self.good >= nxt:
                nxt = each(self.good)
        return self.good >= goal


def words(u):
    v = u.r(E224)
    return {"up": u.r(E220), "pending": v - (v >> 31 << 32), "buffers": bin(u.r(E22C)).count("1"), "armed": u.r(E234)}


def finish(u, p, out, name):
    """does it still answer? HELLO and STATUS, then the counters"""
    p.paused = True
    u.stalled = False
    p.wait.clear()
    u.run_until(u.now + 1_000_000)
    hello = p.query(1)
    st = p.query(3)
    out["hello_after"] = bool(hello and hello[0] == 0)
    if hello and len(hello[1]) > 22:            # 0.62-t20: byte 22, the length, then the exact version (an older build: 22 bytes, none)
        out["hello_version"] = bytes(hello[1][23:23 + hello[1][22]]).decode("latin-1")
        out["hello_after"] = out["hello_after"] and hello[1][22] == len(hello[1]) - 23 == len(out["hello_version"]) \
            and out["hello_version"] == (pathlib.Path(__file__).resolve().parents[1] / "VERSION").read_text().strip()
    if not out["hello_after"]:                  # dead: does the cable out and in bring it back, as on the unit?
        out["words_dead"] = words(u)
        u.replug()
        p.paused = False
        p.wait.clear()
        out["replug_resumes"] = p.read(300, 5)
        p.paused = True
        st = p.query(3)
    if st and len(st[1]) >= 28 + 72:
        names = ("asks", "out", "refused", "down", "busy", "full", "waited_ms", "deep", "e220", "e224", "e22c", "e234",
                 "pend_max", "buf_max", "drops", "freed", "primed", "unpend")
        out["status"] = dict(zip(names, struct.unpack_from(">18I", st[1], 28)))
    out.update(good=p.good, wrong=p.wrong, retries=p.retries, late=p.late, seconds=round(u.now / 1e6, 1),
               words=words(u), counts=dict(u.stats))
    out["trace"] = getattr(p, "first_trace", None) or p.trace
    out["run"] = name
    return out


def run(name, build, syms, asks):
    u = Unit(build, syms)
    u.run_until(100_000)
    p = Page(u)
    out = {}
    if name == "plain":
        out["alive"] = p.read(asks, 5)
    elif name == "faults":
        # stalls of 20..400 ms, answers lost on the computer, empty packets (at most 24 a USB set-up: 32 end
        # stock's receiver, the run "empties"), three requests at a time
        rng, p.burst = u.rng, 3
        p.drop = lambda: rng.random() < 0.01
        empties = [24]

        def each(good):
            k = rng.randrange(10)
            if k < 4:
                u.stalled = True
                ms = rng.choice((20, 45, 60, 90, 150, 400))
                u.count("stalls" if ms <= 50 else "stalls_over_50ms")
                u.at(ms * 1000, lambda: (setattr(u, "stalled", False), u.kick()))
            elif k == 4 and empties[0]:
                empties[0] -= 1
                u.host_q.append(b"")
            return good + rng.randrange(20, 120)
        out["alive"] = p.read(asks, 10, each)
    elif name == "empties":
        def each(good):
            if not u.host_q:
                u.host_q.append(b"")
            return good
        while p.read(20, 10, each) and u.stats["rx_empty"] < 100:
            pass
        out["alive"] = p.read(400, 10)
    elif name == "rxerror":
        # one receive transfer ends with the controller's error bit while the next waits behind it
        p.read(100, 5)
        u.host_q.append("error")
        out["alive"] = p.read(400, 10)
    elif name == "unprimed":
        # stock's receiver left with a descriptor the controller was never told of
        p.read(100, 5)
        p.paused = True
        u.run_until(u.now + 300_000)
        u.cur[1] = 0
        u.count("unprimed")
        p.paused = False
        out["alive"] = p.read(400, 10)
    elif name == "cut":
        # a reply or a request cut in the middle (its other half never comes), and stalls that begin with a reply
        # on its way: each asked again, the cable never touched
        rng = u.rng
        u.cut_in = lambda: rng.random() < 0.02
        u.cut_out = lambda: rng.random() < 0.02

        def each(good):
            if u.cur[17] or rng.random() < 0.2:
                u.stalled = True
                u.count("stalls_over_50ms")
                u.at(rng.choice((60, 120)) * 1000, lambda: (setattr(u, "stalled", False), u.kick()))
            return good + rng.randrange(20, 60)
        out["alive"] = p.read(asks, 10, each)
        u.cut_in = u.cut_out = lambda: False
    elif name == "late":
        # a busy computer: every reply waits 5 to 90 ms before it is taken; past 50 ms stock's own watchdog
        # (0x400042ba) throws it away and refuses to send until the computer reads again
        rng, turn = u.rng, [0]
        take = u.bus

        def late():
            d = u.cur[17]
            if d and not u.stalled and turn[0] != u.stats["rx_message"]:
                turn[0], u.stalled = u.stats["rx_message"], True
                ms = rng.uniform(5, 90)
                u.count("late_over_50ms" if ms > 50 else "late")
                u.at(ms * 1000, lambda: (setattr(u, "stalled", False), u.kick()))
            take()
        u.bus = late
        out["alive"] = p.read(asks, 10)
        turn[0] = -1
        u.bus = take
    elif name == "midsysex":
        # another SysEx of the unit's (Transfer's, say) begun and not ended: stock's word for it set for 60 ms
        # twenty times, then left set for good
        p.read(50, 5)
        early = [0]

        def begun(uc, a, n, u_):
            if u.r(0x4058E210) == 0xF0 and u.now < u.syx_until and uc.mem_read(u.r(uc.reg_read(K.UC_M68K_REG_A7) + 8), 1)[0] == 0xF0:
                early[0] += 1
        u.uc.hook_add(UC_HOOK_CODE, begun, begin=0x40004734, end=0x40004734)
        for _ in range(20):
            u.w(0x4058E210, 0xF0)
            u.syx_until = u.now + 60_000
            u.at(60_000, lambda: u.w(0x4058E210, 0))
            p.read(20, 5)
        u.w(0x4058E210, 0xF0)
        u.syx_until = 0
        out["alive"] = p.read(200, 5)
        out["sent_into_a_sysex"] = early[0]
    elif name == "replug":
        # the cable out and in again in the middle of an export, ten times, a request on its way each time
        out["alive"] = p.read(asks // 11, 5)
        for _ in range(10):
            u.replug(u.rng.choice((50, 300, 2000)))
            out["alive"] = out["alive"] and p.read(asks // 11, 5)
    elif name in ("multi", "stereo"):
        # 2026-12-25 (the owner's condition for USB MULTI): an export while 42 channels stream, and USB CONFIG changed in the middle of it, away
        # and back, to each other choice. `stereo`: the same with Elektron's own two channels, to compare
        mine = 3 if name == "multi" else 2
        size = 126 if name == "multi" else 8
        u.stream_init()
        u.run_until(u.now + 100_000, lambda: u.idle)
        regs = [getattr(K, f"UC_M68K_REG_{c}{i}") for c in "DA" for i in range(8)] + [K.UC_M68K_REG_SR, K.UC_M68K_REG_PC]
        keep = [u.uc.reg_read(x) for x in regs]
        u.task(H + 0xC00, H + 0x1100, 5, 4)
        for x, v in zip(regs, keep):
            u.uc.reg_write(x, v)
        u.pend[205] = 1
        cfg = [0]
        u.on_run = lambda up: up and u.at(100_000, lambda: u.set_up(cfg[0] >= 2))
        u.at(100, u.block)
        u.at(100, u.frame_time)
        steps, out["alive"] = [], True
        for c in (mine, 0, mine, 5 - mine, mine, 0, mine):
            p.read(5, 1)                        # a request on its way at the change
            cfg[0] = c
            u.choose(c)
            u.sizes.clear()
            u.packets = u.bad_frames = u.live_frames = 0
            t = u.now
            went = p.read(asks // 7, 5)
            n = 126 if c == 3 else 8
            u.run_until(max(u.now, t + 2_600_000))     # (stock leaves the bus for about 1.1 s)
            went = went and p.read(asks // 7, 5)
            ok = went and (c == 0 or u.packets > 8000 and set(u.sizes) <= {5 * n, 6 * n, 7 * n}) and not u.bad_frames and (c != 3 or u.live_frames > 48000)
            steps.append([c, bool(went), u.packets, {k: v for k, v in sorted(u.sizes.items())}, u.live_frames, u.bad_frames, round((u.now - t) / 1e6, 2)])
            print("   ", name, steps[-1], "ok" if ok else "FAIL", flush=True)
            out["alive"] = out["alive"] and bool(ok)
        out["steps"], out["frame"], out["wrong_log"] = steps, size, getattr(p, "wrong_log", [])[:4]
    elif name in ("lock", "pending"):
        # stock's sender stopped for 3 seconds: its lock held by another task, or its ring full
        p.read(100, 5)
        p.paused = True
        u.run_until(u.now + 300_000)
        p.wait.clear()
        if name == "lock":
            u.w(USB_LOCK, OUT_TCB)
        else:
            u.w(E224, u.r(E224) + 4090)
        rx0, sp0 = u.stats["rx_message"], u.stats["spin_waits"]
        for _ in range(60):                     # a request every 50 ms, whatever comes back
            p.ask(1, b"")
            u.run_until(u.now + 50_000)
        out["received_while_stopped"] = u.stats["rx_message"] - rx0
        out["asked_while_stopped"] = 60
        out["spins_while_stopped"] = u.stats["spin_waits"] - sp0
        out["midi_queue"] = u.r(0x445EF3E0 + 4)
        if name == "lock":                      # its owner lets go (and wakes who waits, as stock's unlock)
            cur = u.r(CUR)
            u.run_until(u.now + 100_000, lambda: u.idle)
            regs = [getattr(K, f"UC_M68K_REG_{c}{i}") for c in "DA" for i in range(8)] + [K.UC_M68K_REG_SR]
            keep = [u.uc.reg_read(x) for x in regs]
            cur = u.r(CUR)
            u.w(USB_LOCK, cur)
            w0 = u.r(USB_LOCK + 4)
            if w0:                              # the first waiter gets it: made ready by stock's own routine
                u.w(USB_LOCK, w0)
                if u.r(USB_LOCK + 8) == w0:
                    u.w(USB_LOCK + 4, 0)
                    u.w(USB_LOCK + 8, 0)
                else:
                    u.w(USB_LOCK + 4, u.r(w0 + 80))
                u.call(0x40001314, w0)
                u.pend[205] = 1
            else:
                u.w(USB_LOCK, 0)
            for x, v in zip(regs, keep):
                u.uc.reg_write(x, v)
            u.uc.reg_write(K.UC_M68K_REG_PC, IDLE)
        elif "smp_ex_watch" not in syms or u.r(E224) >= 4090:
            pass                                # (nobody clears it: a leaked count stays)
        p.paused = False
        out["alive"] = p.read(400, 10)
    else:
        raise SystemExit(f"no run {name}")
    return finish(u, p, out, name)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--build", required=True)
    a.add_argument("--syms", required=True)
    a.add_argument("--runs", default="plain,faults,late,cut,midsysex,replug,empties,rxerror,unprimed,lock,pending")
    a.add_argument("--asks", type=int, default=2000)
    a.add_argument("--json")
    o = a.parse_args()
    syms = json.loads(pathlib.Path(o.syms).read_text())
    syms = {k: int(v, 16) if isinstance(v, str) else v for k, v in syms.items()}
    rows = []
    for name in o.runs.split(","):
        t = time.time()
        r = run(name, o.build, syms, o.asks)
        r["name"] = name
        r["host_seconds"] = round(time.time() - t)
        rows.append(r)
        print(f"{name}: {'ALIVE' if r['alive'] and r['hello_after'] else 'DEAD'} {json.dumps(r)}", flush=True)
        if o.json:
            pathlib.Path(o.json).write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
