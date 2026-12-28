"""REVIEW-v0.62-t18, third pass: three narrower counts against stock's DSP code (every parcel offset of its two code regions), no decoder.
1. shifts by an immediate beside a memory move (first four bits 1000, bits 22..16 0): the four bits above the count, by the count's sign, in stock.
2. our instructions with a 32- or 24-bit immediate (first byte 0f, 10, 11: bits 31..0; 06, 07: bits 23..0): are their other bits in stock, bit for bit?
3. how many of our distinct instructions are in stock byte for byte.
Usage: python3 forms2.py STOCK.syx [REV]   (STOCK never goes into the repository)"""
import sys, json, struct, subprocess, pathlib, collections
import numpy as np
sys.path.insert(0, "src")
from dnfw.cli.files import read_image
from dnfw.firmware.load import load
from dnfw.image import bootstream
rev = sys.argv[2] if len(sys.argv) > 2 else "HEAD"
def cs(blob):
    return sum(1 for off in range(0, len(blob) - 6, 2) if struct.unpack_from("<I", blob[off:off+2] + blob[off+2:off+4])[0] and
               ((int.from_bytes(blob[off:off+2], "little") << 32 | int.from_bytes(blob[off+2:off+4], "little") << 16 | int.from_bytes(blob[off+4:off+6], "little")) >> 24) & 0xFFFFFF == 0x180400)
fw = load(read_image(pathlib.Path(sys.argv[1]))); sec = fw.container.find(7)
code = [blob for _, blob in bootstream.load_regions(sec.unpack() or sec.raw_payload) if cs(blob) >= 100]
def windows(k):
    out = []
    for blob in code:
        p = np.frombuffer(blob[:len(blob) // 2 * 2], "<u2").astype(np.uint64); w = np.zeros(len(p) - k + 1, np.uint64)
        for i in range(k):
            w = (w << np.uint64(16)) | p[i:len(p) - k + 1 + i]
        out.append(w)
    return np.concatenate(out)
W = {2 * k: windows(k) for k in (1, 2, 3)}
w6 = W[6]; u = np.uint64
print("1. stock, first four bits 1000 and bits 22..16 0 (a shift by an immediate beside a move, and whatever else has those bits):")
m = ((w6 >> u(44)) == u(8)) & (((w6 >> u(16)) & u(0x7F)) == u(0))
for sign in (0, 1):
    s = w6[m & (((w6 >> u(15)) & u(1)) == u(sign))]
    c = collections.Counter(((s >> u(27)) & u(15)).tolist())
    print(f"   count's sign bit {sign}: {len(s)} windows; the four bits above it:", {f"{k:04b}": v for k, v in sorted(c.items())})
m = ((w6 >> u(40)) == u(2)) & (((w6 >> u(16)) & u(0x7F)) == u(0))
for sign in (0, 1):
    s = w6[m & (((w6 >> u(15)) & u(1)) == u(sign))]
    c = collections.Counter(((s >> u(27)) & u(15)).tolist())
    print(f"   plain (first byte 02), sign bit {sign}: {len(s)} windows; the four bits above it:", {f"{k:04b}": v for k, v in sorted(c.items())})
sc = json.loads(subprocess.run(["git", "show", f"{rev}:src/dnfw/waverider/sharc_code.json"], capture_output=True, text=True).stdout)
ours = collections.Counter()
for k, o in sc.items():
    if not (isinstance(o, dict) and "object_parcels_be" in o):
        continue
    r = subprocess.run(["git", "show", f"{rev}:csrc/waverider/sharc/{k}.json"], capture_output=True, text=True)
    b = bytes.fromhex(o["object_parcels_be"]); offs = json.loads(r.stdout)["instruction_offsets"] if r.returncode == 0 else [0]
    for at, end in zip(offs, offs[1:] + [len(b)]):
        ours[b[at:end]] += 1
S = {n: set(W[n].tolist()) for n in W}
print("3. our instructions:", sum(ours.values()), "distinct:", len(ours))
for n in (2, 4, 6):
    d = [x for x in ours if len(x) == n]; hit = [x for x in d if int.from_bytes(x, "big") in S[n]]
    print(f"   {n * 8}-bit: {len(d)} distinct, {len(hit)} of them in stock byte for byte ({sum(ours[x] for x in hit)} of {sum(ours[x] for x in d)} instructions)")
print("2. immediates masked:")
for tops, keep in (((0x0f, 0x10, 0x11), 32), ((0x06, 0x07), 24)):
    heads = collections.Counter()
    for x, c in ours.items():
        if len(x) == 6 and x[0] in tops:
            heads[int.from_bytes(x, "big") >> keep] += c
    st = set((w6 >> u(keep)).tolist())
    miss = {h: c for h, c in heads.items() if h not in st}
    print(f"   first byte {[hex(t) for t in tops]}: {sum(heads.values())} instructions, {len(heads)} distinct heads above the immediate, not in stock: {len(miss)}",
          {f"{h:0{(48 - keep) // 4}x}": c for h, c in sorted(miss.items())})
print("4. the same as 1, only windows under the condition TRUE (bits 37..33 all 1) with bit 32 0, each printed with the parcel before it:")
allw = []
for blob in code:
    p = np.frombuffer(blob[:len(blob) // 2 * 2], "<u2").astype(np.uint64); allw.append(p)
for name, top, shift in (("beside a move", 8, 44), ("plain", 2, 40)):
    for sign in (0, 1):
        rows = collections.Counter(); ex = []
        for p in allw:
            for i in range(1, len(p) - 2):
                w = int(p[i]) << 32 | int(p[i + 1]) << 16 | int(p[i + 2])
                if w >> shift == top and (w >> 16) & 0x7F == 0 and (w >> 33) & 31 == 31 and (w >> 32) & 1 == 0 and (w >> 15) & 1 == sign:
                    rows[f"{(w >> 27) & 15:04b}"] += 1
                    if (name == "beside a move" or ((w >> 27) & 15) not in (0, 15) or (sign and ((w >> 27) & 15) == 0)) and len(ex) < 14:
                        ex.append(f"{int(p[i-1]):04x}|{w:012x}")
        print(f"   {name}, sign bit {sign}:", dict(sorted(rows.items())), ex)
