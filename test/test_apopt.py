"""codec/apopt.c, the optimal parse (Fresh Eyes 3): it reads back, stays inside Elektron's limits, is never longer than the greedy parse, and the
WebAssembly build the browser's patcher uses gives the same bytes."""
import hashlib
import pathlib
import random
import shutil
import subprocess

import pytest

from dnfw.codec import aplib, aplibpack, limits, profile

D = pathlib.Path(aplibpack.__file__).parent


def cases():
    r = random.Random(3)
    yield "one byte", b"\x55"
    yield "two", b"ab"
    yield "zeros", bytes(9000)
    yield "noise", bytes(r.randrange(256) for _ in range(5000))
    yield "words", b"".join(r.choice([b"\x4e\x75", b"\x20\x3c\x00\x00", b"\x4e\xb9\x40\x00", b"\x60\x0a"]) for _ in range(6000))
    yield "far", bytes(r.randrange(4) for _ in range(300)) + bytes(r.randrange(256) for _ in range(20000)) + bytes(r.randrange(4) for _ in range(300)) * 3
    for k in range(25):
        n = r.randrange(1, 4000)
        a = r.choice((2, 5, 40, 256))
        yield f"random {k}", bytes(r.randrange(a) for _ in range(n)) * r.choice((1, 1, 2, 7))


CASES = dict(cases())


@pytest.mark.parametrize("name", CASES)
def test_reads_back_within_the_limits_and_no_longer(name):
    data = CASES[name]
    out = aplibpack._native(data, limits.PACK_MAX_OFFSET)
    if out is None:
        pytest.skip("no C compiler")
    assert aplib.depack(out) == data
    p = profile.profile(out)
    assert p.max_offset <= limits.PACK_MAX_OFFSET and p.max_length <= limits.MAX_MATCH
    assert len(out) <= len(aplibpack.pack_greedy(data))
    assert out == aplibpack._native(data, limits.PACK_MAX_OFFSET)


def test_a_small_window_is_kept():
    data = CASES["far"]
    out = aplibpack._native(data, 500)
    if out is None:
        pytest.skip("no C compiler")
    assert aplib.depack(out) == data and profile.profile(out).max_offset <= 500


def test_the_wasm_is_this_sources():
    b = (D / "apopt.wasm").read_bytes()
    assert b[:4] == b"\0asm" and hashlib.sha256((D / "apopt.c").read_bytes()).hexdigest().encode() in b[:90]


JS = """const fs=require('fs');const [w,i,o,mo,ml,dp]=process.argv.slice(1);const d=fs.readFileSync(i);
const m=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(w)),{}).exports;
const b=(m.__heap_base.value+15)&~15,u=(b+d.length+31)&~15,k=(u+2*d.length+79)&~15,e=k+(m.apopt_work(d.length)>>>0),h=m.memory.buffer.byteLength;
if(e>h)m.memory.grow(Math.ceil((e-h)/65536));new Uint8Array(m.memory.buffer).set(d,b);
const n=m.apopt_pack(b,d.length,+mo,+ml,+dp,u,k)>>>0;fs.writeFileSync(o,new Uint8Array(m.memory.buffer,u,n));"""


def a_node() -> str | None:
    """node on the path, or the one the laptop's Actions runner carries (until 0.62-t16 this test was skipped there: the review's C2)"""
    own = sorted(pathlib.Path.home().glob("actions-runner/externals/node*[0-9]/bin/node"))
    return shutil.which("node") or (str(own[-1]) if own else None)


def test_the_wasm_gives_the_same_bytes(tmp_path):
    node = a_node()
    if not node:
        pytest.skip("no node")
    for name in ("zeros", "words", "far", "random 3"):
        (tmp_path / "i").write_bytes(CASES[name])
        subprocess.run([node, "-e", JS, str(D / "apopt.wasm"), str(tmp_path / "i"), str(tmp_path / "o"), str(limits.PACK_MAX_OFFSET),
                        str(limits.MAX_MATCH), str(aplibpack.OPTIMAL_DEPTH)], check=True)
        assert (tmp_path / "o").read_bytes() == aplibpack._native(CASES[name], limits.PACK_MAX_OFFSET), name
