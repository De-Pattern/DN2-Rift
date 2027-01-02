"""HEAPTRAP's negative control (RIFT v0.54, from DN2 mk2's dc01bed; HANDOFF-ghidra-rift §0.2).

The allocator guard (emulib/heaptrap.py) runs in every emulator step with DNFW_HEAPTRAP=1. This shows it can fail:
on the build, booted from the gate's snapshot, stock's free (0x401201EE) is called on the allocator's own state
(0x4029EBA0), the USB MULTI crash's kind. The process must end with `HEAPTRAP FAIL` and exit 98. Run by the gate
with DNFW_HEAPTRAP=1; this script prints CONTROL OK only if it was installed (the gate reads the exit code and the
line)."""

from __future__ import annotations

import argparse
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_erase as E                                   # noqa: E402

FREE, STATE = 0x401201EE, 0x4029EBA0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--child", action="store_true")
    a = p.parse_args()
    if not a.child:                             # the parent: run the bad free in a child, judge its end
        import subprocess
        r = subprocess.run([sys.executable, "-u", __file__, "--build", a.build, "--snapshot", a.snapshot, "--child"],
                           capture_output=True, text=True, timeout=1500, env={**os.environ, "DNFW_EXCTRAP": "0"})   # (stock's free answers this pointer with its own illegal instruction: EXCTRAP would end the child first)
        seen = [ln for ln in r.stdout.splitlines() if ln.startswith("HEAPTRAP FAIL")]
        ok = r.returncode == 98 and bool(seen) and "inside the allocator's own state" in seen[0]
        print(f"child exit {r.returncode}; its guard line: {(seen[0][16:200] if seen else 'none')}", flush=True)
        print("PASS: the guard failed the bad free" if ok else "FAIL: the guard did not fail the bad free", flush=True)
        return 0 if ok else 1
    if os.environ.get("DNFW_HEAPTRAP") != "1":
        print("FAIL: DNFW_HEAPTRAP is not set: the guard is not installed", flush=True)
        return 1
    disk = E.Disk()
    machine, _st = E.harness(a, disk, ready=False)
    print("the bad free: stock's free on the allocator's own state", flush=True)
    E.guest_call(machine, FREE, STATE, limit=2_000_000)
    print("CONTROL OK: the free ran; the guard must now fail this process (exit 98)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
