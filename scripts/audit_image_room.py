"""The Stability Auditor (2026-12-13): the DSP image's room, measured. Read-only; builds nothing.

    PYTHONPATH=src python3 scripts/audit_image_room.py ../Digitone_II_OS1.11.syx size
        the image's unpacked length as dnfw.waverider.dsp.section7 makes it from this tree's objects
        (what preflight's "DSP program fits" check reads), and each object's bytes

    ... audit_image_room.py STOCK dead 0xb82d1a [--json OUT]
        the stock function at that short-word address, the functions only it reaches by cjump (the call graph of
        scripts/sharc_callgraph.py), every other reference to any address inside them (a 24/32-bit operand in the
        code regions, a plain data word anywhere loaded), and the bytes the image would lose with those ranges
        as zeros (each range's first KEEP bytes kept, so the stream gains no block before them)
"""
import argparse, json, pathlib, struct, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from dnfw.cli.files import read_image
from dnfw.firmware.load import load
from dnfw.image import bootstream
from dnfw.waverider import dsp

L2B = 0x1E900000          # load = 2 * sw + L2B for sw 0xb8xxxx.. (the 0x20000000 region)
L1B = 0x28000000          # load = 2 * sw + L1B for sw 0x1cxxxx..  (stream addresses of that region)


def stock7(path):
    fw = load(read_image(pathlib.Path(path)))
    return fw.container.find(7).unpack()


def blocks(stream):
    """[(target, flags, count, payload offset)] of every block, by walking the headers"""
    out, off = [], 0
    while off < len(stream):
        code, target, count, arg = struct.unpack_from("<4I", stream, off)
        assert code >> 24 == bootstream.SIGNATURE, hex(off)
        flags = (code >> 8) & 0xFF
        has = not (flags & bootstream.FLAG_FILL) and not (flags & bootstream.FLAG_FINAL and count == 0)
        out.append((target, flags, count, off + 16 if has else None, off))
        off += 16 + (count if has else 0)
        if flags & bootstream.FLAG_FINAL:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stock"); ap.add_argument("what", choices=("size", "dead"))
    ap.add_argument("sw", nargs="?"); ap.add_argument("--json"); ap.add_argument("--keep", type=int, default=8)
    a = ap.parse_args()
    s7 = stock7(a.stock)
    if a.what == "size":
        img = dsp.section7(s7)
        print(f"stock section 7: {len(s7):,}   this tree's: {len(img):,} of 1,048,575 ({1048575 - len(img):+,} free)")
        for k, v in sorted(dsp.objects().items(), key=lambda kv: -len(kv[1])):
            if isinstance(v, (bytes, bytearray)):
                print(f"  {k:14s} {len(v):8,} bytes, {v.count(0):7,} of them zero")
        return
    import sharc_callgraph as cg, subprocess, tempfile
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([sys.executable, str(ROOT / "scripts/sharc_callgraph.py"), a.stock, "--json", td + "/g.json"],
                       check=True, stdout=subprocess.DEVNULL)
        g = json.load(open(td + "/g.json"))
    ent = sorted(int(e, 16) for e in g["entries"])
    core = 2 * int(a.sw, 16) + L2B
    callers = {}
    for f, cs in g["graph"].items():
        for c, n in cs.items():
            callers.setdefault(int(c, 16), {})[int(f, 16)] = n
    dead = {core}
    grew = True
    while grew:
        grew = False
        for f in ent:
            cs = callers.get(f)
            if f not in dead and cs and all(c in dead for c in cs):
                dead.add(f); grew = True
    regs = [(r["base"], r["end"]) for r in g["code_regions"]]
    rng = []
    for f in sorted(dead):
        nxt = ent[ent.index(f) + 1]
        rng.append((f, nxt))
    print(f"functions reached only through sw {a.sw} (cjump call graph):")
    for lo, hi in rng:
        print(f"  load {lo:#x}..{hi:#x} (sw {(lo - L2B) // 2:#x}..{(hi - L2B) // 2:#x}): {hi - lo:5,} bytes; "
              f"cjump callers {{{', '.join(f'{k:#x}: {v}' for k, v in callers.get(lo, {}).items())}}}")
    total = sum(hi - lo for lo, hi in rng)
    print(f"  total {total:,} bytes")
    # every loaded byte, by load address
    bl = blocks(s7)
    inside = lambda x: any(lo <= x < hi for lo, hi in rng)
    hits_code, hits_data = [], []
    for target, flags, count, po, _ in bl:
        if po is None:
            continue
        pay = s7[po:po + count]
        iscode = any(lo <= target < hi or lo < target + count <= hi or (target <= lo and hi <= target + count) for lo, hi in regs)
        for i in range(0, count - 3, 2):
            at = target + i
            b = pay[i:i + 4]
            # an operand's low 24 bits in a 48-bit instruction: bytes [a23..16, x, a7..0, a15..8]
            sw = (b[0] << 16) | (b[3] << 8) | b[2]
            ld = 2 * sw + L2B
            if b[0] in (0xB8, 0xB9, 0xBA, 0xBB, 0xBC) and inside(ld) and any(lo <= at < hi for lo, hi in regs):
                hits_code.append((at - 2, sw, pay[i - 2:i + 4].hex() if i >= 2 else b.hex(), inside(at)))
            if i % 4 == 0:
                w = struct.unpack_from("<I", b)[0]
                if (0xB80000 <= w < 0xBD0000 and inside(2 * w + L2B)) or inside(w):
                    hits_data.append((at, w, inside(at), iscode))
    print("\noperands in the code regions that hold an address inside those ranges (instruction's load address, target sw, its 6 bytes, from inside?):")
    for at, sw, hx, ins in hits_code:
        print(f"  {at:#x}  -> sw {sw:#x}  {hx}  {'inside' if ins else 'OUTSIDE'}")
    print(f"  {sum(1 for h in hits_code if not h[3])} from outside the ranges")
    print("\nplain 32-bit words (4-aligned, anywhere loaded) holding such an address:")
    for at, w, ins, ic in hits_data:
        print(f"  {at:#x}: {w:#x} {'inside' if ins else 'OUTSIDE'} {'code region' if ic else 'data'}")
    print(f"  {len(hits_data)} words")
    # the saving: this tree's image with those ranges as zeros (first --keep bytes of each run kept)
    img = bytearray(dsp.section7(s7))
    before = len(img)
    # rewrite: rebuild the stream block by block, the touched payload blocks through dsp._blocks
    out = bytearray()
    for target, flags, count, po, ho in blocks(bytes(img)):
        hdr = bytes(img[ho:ho + 16])
        if po is None:
            out += hdr; continue
        pay = bytearray(img[po:po + count])
        touched = False
        # merge adjacent ranges
        for lo, hi in rng:
            lo2 = lo + a.keep
            s, e = max(lo2, target), min(hi, target + count)
            if s < e:
                pay[s - target:e - target] = bytes(e - s); touched = True
        if touched and flags == 0:
            out += dsp._blocks(target, bytes(pay))
        else:
            out += hdr + bytes(pay)
    w = bootstream.walk(bytes(out))
    assert w.complete and w.stopped_at == len(out), w.reason
    print(f"\nthis tree's image: {before:,}; with those ranges as zeros (each range's first {a.keep} bytes kept): {len(out):,} "
          f"({len(out) - before:+,}); free then: {1048575 - len(out):,}")
    if a.json:
        json.dump({"sw": a.sw, "ranges": [[lo, hi] for lo, hi in rng], "total": total,
                   "code_refs_outside": [[h[0], h[1], h[2]] for h in hits_code if not h[3]],
                   "data_words": [[h[0], h[1], h[2], h[3]] for h in hits_data],
                   "image_before": before, "image_after": len(out)}, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
