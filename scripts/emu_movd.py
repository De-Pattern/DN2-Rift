"""RIFT v0.53 (REVIEW-v0.53 M-B1): MSTR DRIVE LONGHAND's knob through stock's own path, on the coupled ColdFire.

The master overdrive's value is set where the instrument keeps it (the control side's target array, block 16 slot 68,
0x80003af0 + 3402: what the panel's knob writes, knob << 8), and stock's audio ISR runs (its mirror smoother, as the
instrument computes it: emu_coupled_flex.install_smoother_model; the frame builder; our ms_frame). Checks:
  - STOCK: the frame's word 1320 follows the knob (knob << 8 once settled), ms_movd untouched: the word is the overdrive
  - LONGHAND: the word is 0 in every frame the DSP gets, and ms_movd follows the knob (64, then 127, then 0), each
    change sent to the DSP
  - control: Pattern Volume (slot 69) moved: word 1321 follows, ms_movd does not move
Before this, the index came from a static read and the settings step planted the word it read back."""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
from emu_coupled import Coupled, CF_FRAME                         # noqa: E402
from emu_coupled_flex import install_smoother_model               # noqa: E402

TARGET = 0x80003AF0                     # the control side's target array (docs/fx-master-modulation.md 4c)
WORD = 1320                             # the frame's u16 index of slot 68 (csrc/sampler/rectrig.c FRAME_MOVD)


def tcell(slot: int) -> int:
    return TARGET + 34 + 202 * 16 + 2 * slot


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--stock", default=str(HERE.parent.parent / "Digitone_II_OS1.11.syx"))
    p.add_argument("--snapshot", default=str(HERE.parent.parent / "digikit/out/snapshots/dn2-1.11/ui800M-v014.snap"))
    p.add_argument("--json", default=None)
    a = p.parse_args()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True, dsp=False)
    c.watchdog()
    install_smoother_model(c)
    checks, nums = {}, {}

    def fw(i):
        return struct.unpack(">H", c.read(CF_FRAME + 2 * i, 2))[0]

    def u8(name):
        return c.read(lay[name], 1)[0]

    def u32(name):
        return struct.unpack(">I", c.read(lay[name], 4))[0]

    def knob(slot, k):
        c.poke(tcell(slot), struct.pack(">H", k << 8))

    def settle(n=150, watch=False):
        words = []
        for _ in range(n):
            c.period(ui=200_000)            # (the UI needs little here: the ISR's frames are what is watched)
            if watch:
                words.append(fw(WORD))
        return words

    # STOCK
    c.poke(lay["jmp_clip"], b"\x00")
    knob(68, 64)
    settle()
    m0 = u8("ms_movd")
    nums["stock"] = {"word": fw(WORD), "movd": m0}
    checks["STOCK: the frame's word 1320 follows the master overdrive (64 << 8, within one step)"] = abs(fw(WORD) - (64 << 8)) <= 0x100
    knob(68, 16)
    settle()
    checks["STOCK: ... and to 16 << 8 when the knob moves"] = abs(fw(WORD) - (16 << 8)) <= 0x100
    checks["STOCK: ms_movd untouched"] = u8("ms_movd") == m0
    # TAPE (RIFT v0.56; LONGHAND v0.53..v0.55)
    c.poke(lay["jmp_clip"], b"\x01")
    for k in (64, 127, 0):
        s0 = u32("ms_movd_sends")
        knob(68, k)
        words = settle(watch=True)
        got = u8("ms_movd")
        nums[f"tape {k}"] = {"movd": got, "sends": u32("ms_movd_sends") - s0, "words": sorted(set(words))[:4]}
        checks[f"TAPE knob {k}: the word 0 in every frame"] = set(words) == {0}
        checks[f"TAPE knob {k}: ms_movd follows the knob ({got})"] = abs(got - k) <= 1
        checks[f"TAPE knob {k}: sent to the DSP"] = u32("ms_movd_sends") > s0
    # control: Pattern Volume
    knob(69, 33)
    settle()
    # (the drive's own glide to 0 may still send its last step or two meanwhile: ms_movd stays at 0..1, never near 33)
    checks["control: Pattern Volume moves word 1321 (33 << 8), not ms_movd"] = (
        abs(fw(WORD + 1) - (33 << 8)) <= 0x100 and u8("ms_movd") <= 1)
    nums["control"] = {"w1321": fw(WORD + 1)}
    for k_, v in checks.items():
        print(("  ok    " if v else "  FAIL  ") + k_, flush=True)
    print(json.dumps(nums), flush=True)
    ok = all(checks.values()) and not c.faults()
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"ok": ok, "checks": checks, "numbers": nums}, indent=1))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
