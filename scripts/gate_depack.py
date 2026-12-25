"""2026-12-24, with codec/apopt.c (Fresh Eyes 3's packer): every compressed section of the build unpacked by Elektron's OWN depacker, the bootstrap's
routine at 0x80000432, run in digikit's emulator: the same length and the same bytes as our reader gives, which every other step reads. Our reader
agreeing with our packer says nothing of the unit; this does.
Controls: the stock file's sections by the same routine (so the address is the depacker in this bootstrap), and one bit of the build's
last section turned: it must not give the content.
    PYTHONPATH=src python3 scripts/gate_depack.py STOCK BUILD [--venv ../digikit/.venv/bin/python]"""
import argparse
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
CAP = 0x800000
CHILD = """
import sys
sys.path.insert(0, sys.argv[1])
from emu import oracle
boot = open(sys.argv[2], "rb").read()
for f in sys.argv[3:]:
    try:
        out = oracle.depack(boot, open(f, "rb").read())
    except Exception as e:
        out = b""
        print(f, "stopped:", type(e).__name__, e)
    open(f + ".out", "wb").write(out)
"""


def main() -> int:
    from dnfw.firmware.load import load
    a = argparse.ArgumentParser()
    a.add_argument("stock")
    a.add_argument("build")
    a.add_argument("--venv", default=str(ROOT.parent / "digikit/.venv/bin/python"))
    a.add_argument("--digikit", default=str(ROOT.parent / "digikit"))
    a = a.parse_args()
    ok = True
    with tempfile.TemporaryDirectory(prefix="depack_") as t:
        t = pathlib.Path(t)
        want, boot = {}, None
        for nm, path in (("stock", a.stock), ("build", a.build)):
            c = load(pathlib.Path(path).read_bytes()).container
            if nm == "stock":
                (t / "boot").write_bytes(c.find(2).unpack())
            for s in c.sections:
                w = s.unpack()
                if w is None:                    # (stored raw: updater, meta)
                    continue
                f = t / f"{nm}_{s.id}"
                f.write_bytes(s.stored)
                want[f] = w
        last = [f for f in want if f.name.startswith("build")][-1]
        bad = bytearray(last.read_bytes())
        bad[len(bad) // 2] ^= 0x10
        (t / "turned").write_bytes(bytes(bad))
        r = subprocess.run([a.venv, "-c", CHILD, a.digikit, str(t / "boot"), *map(str, want), str(t / "turned")], capture_output=True, text=True)
        print(r.stdout[-600:], r.stderr[-1500:], sep="")
        if r.returncode:
            ok = False
        for f, w in want.items():
            o = pathlib.Path(str(f) + ".out")
            same = o.is_file() and o.read_bytes() == w
            ok &= same
            print(f"  {'PASS' if same else 'FAIL'}  {f.name}: {f.stat().st_size:,} stored -> {len(w):,}, by the unit's own depacker")
        o = t / "turned.out"
        told = o.is_file() and o.read_bytes() != want[last]
        ok &= told and len([f for f in want if f.name.startswith("build")]) >= 3
        print(f"  {'PASS' if told else 'FAIL'}  control: one bit turned in {last.name} is not the content")
    print("PASS: every section of the build unpacks on the unit's own code" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
