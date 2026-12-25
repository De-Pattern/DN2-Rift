"""src/dnfw/codec/apopt.c -> apopt.wasm, the packer for the browser's patcher (Pyodide has no C compiler). Needs clang and wasm-ld.
    python3 scripts/gen_apopt_wasm.py
The first custom section names the source's sha256: test/test_apopt.py fails when the .c has changed since."""
import hashlib
import pathlib
import subprocess

D = pathlib.Path(__file__).resolve().parents[1] / "src/dnfw/codec"


def main() -> int:
    src, out = D / "apopt.c", D / "apopt.wasm"
    subprocess.run(["clang", "--target=wasm32", "-O2", "-nostdlib", "-ffreestanding", "-Wl,--no-entry", "-Wl,--export=apopt_pack", "-Wl,--export=apopt_work",
                    "-Wl,--export=__heap_base", "-Wl,--strip-all", "-o", str(out), str(src)], check=True)
    name, body = b"src", hashlib.sha256(src.read_bytes()).hexdigest().encode()
    sec = bytes([len(name)]) + name + body
    assert len(sec) < 128
    b = out.read_bytes()
    out.write_bytes(b[:8] + bytes([0, len(sec)]) + sec + b[8:])
    print(f"wrote {out.name}: {out.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
