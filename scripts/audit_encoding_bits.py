"""The auditor's: every instruction of our DSP objects against the bits stock's own code carries (2026-12-27, after 0.62-t17's STRATA stop).

The emulators read less of an instruction than the chip does (docs/waverider-dsp-compare.md section 11: "decodes the same is not proof of an
encoding"). This mines stock DN2 1.11's code for what its instructions always have, form by form (the disassembler's form and width), and holds
ours to it:

  1  a bit stock has constant in that form, ours differs;
  2  two bits whose values, as ours has them, stock never has together;
  3  three bits, the same (0.62-t17's shift is one of these: a shift, a negative count, the count's upper bits 0).

A rule is only reported when stock had the room to show the combination: `exp`, the count expected if the bits were unrelated (the least over
the ways to split them), must reach --exp (default 8). It is a lead, not a verdict: a register stock's compiler never used in some place reads
the same as a reserved bit. The triage is by hand, in the report.

    python3 scripts/audit_encoding_bits.py STOCK.sqlite [--objects DIR] [--digikit DIR] [--exp 8] [--json OUT] [--control]

STOCK.sqlite: digikit-wt-sharcemu `tools/sharcdb.py build sec111/section_7_BLOB.bin` (40 s). Nothing of stock's is written out but counts and
our own bytes. --control checks 0.62-t17's instruction (83be8180f898) is found and its repaired form (83bef980f898) is not."""
import argparse
import collections
import itertools
import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def stock_forms(db: str) -> dict:
    """{(form, width): [raw, ...]} over stock's aligned, confident instructions inside functions"""
    out = collections.defaultdict(list)
    for form, width, raw in sqlite3.connect(db).execute(
            "select form, width, raw from insn where aligned = 1 and function_sw is not null and confidence = 'confident'"):
        out[form, width].append(int(raw, 16))
    return out


class Form:
    def __init__(self, raws: list, width: int):
        self.n, self.bits = len(raws), width * 8
        self.one = [0] * self.bits                           # per bit: the set of stock instructions with it 1, as a bitset
        for r, w in enumerate(raws):
            for b in range(self.bits):
                if w >> b & 1:
                    self.one[b] |= 1 << r
        full = (1 << self.n) - 1
        self.zero = [full ^ x for x in self.one]
        self.seen = set(raws)

    def check(self, w: int, floor: float) -> list:
        """[(bits, values, exp)]: the smallest sets of bits (1 to 3) whose values in w stock never has together"""
        if w in self.seen:
            return []
        ag = [self.one[b] if w >> b & 1 else self.zero[b] for b in range(self.bits)]
        cnt = [x.bit_count() for x in ag]
        out, dead = [], set()
        for b in range(self.bits):
            if not cnt[b]:
                dead.add(b)
                out.append(((b,), (w >> b & 1,), float(self.n)))
        live = [b for b in range(self.bits) if b not in dead and cnt[b] < self.n]
        pair, bad2 = {}, set()
        for i, j in itertools.combinations(live, 2):
            x = ag[i] & ag[j]
            if x:
                pair[i, j] = x
            else:
                bad2.add((i, j))
                e = cnt[i] * cnt[j] / self.n
                if e >= floor:
                    out.append(((i, j), (w >> i & 1, w >> j & 1), e))
        for (i, j), x in pair.items():
            cx = None
            for k in live:
                if k <= j or (i, k) in bad2 or (j, k) in bad2 or x & ag[k]:
                    continue
                cx = cx if cx is not None else x.bit_count()
                e = min(cx * cnt[k], pair[i, k].bit_count() * cnt[j], pair[j, k].bit_count() * cnt[i]) / self.n
                if e >= floor:
                    out.append(((i, j, k), (w >> i & 1, w >> j & 1, w >> k & 1), e))
        return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stock")
    ap.add_argument("--objects", default=str(ROOT / "csrc/waverider/sharc"))
    ap.add_argument("--digikit", default=str(ROOT.parent / "digikit-wt-sharcemu"))
    ap.add_argument("--exp", type=float, default=8.0)
    ap.add_argument("--min", type=int, default=30, help="stock instructions a form needs to be mined")
    ap.add_argument("--json")
    ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, a.digikit)
    sys.path.insert(0, a.digikit + "/tools")
    import sharc_disasm as D                                 # noqa: PLC0415
    stock = stock_forms(a.stock)
    forms = {}

    IMM = ("addr", "data", "imm", "disp", "offset", "value", "reladdr", "shiftimm", "compute")
    kinds = {}

    def kind(name: str, n: int, bits: tuple) -> str:
        """U: a bit the decoder's table gives to no field and does not fix (nothing in the emulators reads it); I: an immediate's bit; else F"""
        if name not in kinds:
            f = next((f for f in D.ISA.forms if f.id == name), None)
            k = {}
            for b in range(n * 8):
                k[b] = "U"
                if f is not None and f.opcode_mask >> b & 1:
                    k[b] = "X"
                for fl in f.fields if f is not None else ():
                    if fl.frame_lo - f.width_shift <= b <= fl.frame_hi - f.width_shift:
                        k[b] = "I" if fl.label.startswith(IMM) else "F"
            kinds[name] = k
        ks = {kinds[name][b] for b in bits}
        return "U" if "U" in ks else "I" if "I" in ks else "F"

    def check(b: bytes, name, n):
        if n != len(b):
            return name, None, "width"
        key = (name, n)
        if len(stock.get(key, ())) < a.min:
            return name, None, f"thin ({len(stock.get(key, ()))} in stock)"
        if key not in forms:
            forms[key] = Form(stock[key], n)
        return name, forms[key].check(int.from_bytes(b, "big"), a.exp), None

    if a.control:
        bad, good = check(bytes.fromhex("83be8180f898"), "6a_mem", 6), check(bytes.fromhex("83bef980f898"), "6a_mem", 6)
        print("control: 0.62-t17's shift:", bad[1] or bad[2], "\ncontrol: repaired:", good[1] or good[2])
        ok = bool(bad[1]) and good[1] == []
        print("control", "holds" if ok else "FAILS (6a_mem is thin in stock: see the report)")
    memo, rules, thin, total = {}, collections.defaultdict(list), collections.Counter(), 0
    for p in sorted(pathlib.Path(a.objects).glob("*.json")):
        o = json.loads(p.read_text())
        if "instruction_offsets" not in o:
            continue
        b, offs = bytes.fromhex(o["object_parcels_be"]), o["instruction_offsets"]
        mem = b"".join(b[i:i + 2][::-1] for i in range(0, len(b), 2))
        for at, end in zip(offs, offs[1:] + [len(b)]):
            x = b[at:end]
            total += 1
            if x not in memo:
                g = D.decode_confident(mem, at)              # in its place: a short add is told from a long compute by what follows
                memo[x] = check(x, getattr(g, "type_name", None), getattr(g, "length_bytes", None))
            name, found, why = memo[x]
            if found is None:
                thin[name, len(x), why] += 1
                rules[name, len(x), why, ()].append((p.name, at, x.hex()))
                continue
            for bits, vals, e in found:
                rules[name, len(x), bits, vals].append((p.name, at, x.hex(), round(e, 1)))
    print(f"{total} instructions of ours, {len(memo)} different; stock: {sum(map(len, stock.values()))} in {len(stock)} forms")
    print("not mined (the form too thin in stock, or not read at its width):")
    for (name, n, why), c in sorted(thin.items(), key=lambda kv: -kv[1]):
        print(f"  {name} ({n} bytes): {c} of ours; {why}")
    rows = [(k, v) for k, v in rules.items() if k[3] != ()]
    print(f"{len(rows)} rules broken (exp >= {a.exp}):")
    for (name, n, bits, vals), v in sorted(rows, key=lambda kv: (kind(kv[0][0], kv[0][1], kv[0][2]), kv[0][0], len(kv[0][2]), -len(kv[1]))):
        objs = collections.Counter(x[0] for x in v)
        print(f"  {kind(name, n, bits)} {name:12s} bits {bits} = {vals}: {len(v)} of ours ({len({x[2] for x in v})} different), exp {min(x[3] for x in v)}"
              f" to {max(x[3] for x in v)}; e.g. {v[0][2]} {dict(objs.most_common(4))}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(
            [{"form": k[0], "bytes": k[1], "bits": k[2], "values": k[3], "ours": v} for k, v in rules.items()], indent=0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
