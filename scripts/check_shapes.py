"""0.62-t18, the stability auditor's F156: every shape of instruction in our DSP objects is one stock's code has, or one looked at by hand.

The emulators read fewer bits than the chip (docs/waverider-dsp-compare.md section 11; 0.62-t17's STRATA stop), so "every part passed" cannot see an
illegal encoding. Stock's DSP code is the only body of instructions known to run. A shape is an instruction's form with every field but its immediates,
addresses and register numbers: a universal register keeps its group, a compute its unit and operation, an immediate shift its operation and the upper
bits of its count. docs/shapes.json lists the shapes of ours: "stock" (stock has it too; no count and no bytes of stock's are kept) and "reviewed"
(stock lacks it; its bytes were compared with stock's nearest instruction, and why it is taken to be right). A shape on neither list fails the gate.
"Reviewed" is not "right on the chip": only a unit says that.

    python3 scripts/check_shapes.py [DIGIKIT]                    the check (the gate's hwrules step runs it)
    python3 scripts/check_shapes.py [DIGIKIT] --stock DB         after a new shape: is it in stock? DB: digikit's tools/sharcdb.py build
                                                                 sec111/section_7_BLOB.bin (never committed). Adds stock's to the list, prints the rest"""
import collections
import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
LIST = ROOT / "docs/shapes.json"
IMM = ("addr", "data", "imm", "disp", "offset", "value", "reladdr")
UREG = ("ureg", "sureg", "dureg", "srcureg", "dstureg")
REG = ("dreg", "i[", "m[", "pmi", "pmm", "dmi", "dmm", "pmdreg", "dmdreg", "is[", "idis", "rn", "rx", "ry", "src", "dst")
# the controls: 0.62-t17's shift beside a store (the DSP stops on it), and a save of ASTAT that selas assembles as another register (F155)
BAD = ("83be8180f898", "1173200b73f0")


def shape(form: str, fields: dict) -> str:
    out, comp, sh = [form], None, None
    for k, v in sorted(fields.items()):
        if k.startswith("compute"):
            comp = (comp or 0) | (v << (16 if "22:16" in k else 0))
        elif k.startswith("shiftimm"):
            sh = (sh or 0) | (v << (16 if "22:16" in k else 0))
        elif k.startswith(IMM):
            continue
        elif k.startswith(UREG):
            out.append((k, v >> 4))
        elif not k.startswith(REG):
            out.append((k, v))
    if comp is not None:
        out.append(("compute", comp >> 16 if comp >> 22 & 1 else comp >> 12))
    if sh is not None:
        out.append(("shift", sh >> 16, sh >> 15 & 1))
    return repr(tuple(out))


def of_bytes(b: bytes, at: int, dis) -> str:
    g = dis.decode_confident(b, at)
    return shape(g.type_name, g.fields)


def swapped(b: bytes) -> bytes:
    return b"".join(b[i:i + 2][::-1] for i in range(0, len(b), 2))


def ours(dis) -> dict:
    """shape -> [(object, offset, bytes)], over every object a build places (reader.json is the first stage's: no build places it)"""
    out = collections.defaultdict(list)
    for p in sorted((ROOT / "csrc/waverider/sharc").glob("*.json")):
        o = json.loads(p.read_text())
        if p.name == "reader.json" or "instruction_offsets" not in o:
            continue
        b, offs = bytes.fromhex(o["object_parcels_be"]), o["instruction_offsets"]
        mem = swapped(b)
        for at, end in zip(offs, offs[1:] + [len(b)]):
            out[of_bytes(mem, at, dis)].append((p.stem, at, b[at:end].hex()))
    return out


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    db = argv.pop(argv.index("--stock") + 1) if "--stock" in argv else None
    argv = [a for a in argv if a != "--stock"]
    dk = pathlib.Path(argv[0]) if argv else ROOT.parent / "digikit-wt-sharcemu"
    sys.path[:0] = [str(dk / "tools"), str(dk)]
    import sharc_disasm as dis                               # noqa: PLC0415
    known = json.loads(LIST.read_text()) if LIST.exists() else {"stock": [], "reviewed": {}}
    have = ours(dis)
    if db:
        c = sqlite3.connect(db)
        st = {shape(f, json.loads(x) if x else {}) for f, x in c.execute(
            "select form,fields from insn where aligned=1 and function_sw is not null and confidence='confident'")}
        known["stock"] = sorted(s for s in have if s in st)
        known["reviewed"] = {k: v for k, v in known["reviewed"].items() if k in have}
        LIST.write_text(json.dumps(known, indent=1) + "\n")
        print(f"  stock's code has {len(st)} shapes; ours has {len(have)}, {len(known['stock'])} of them stock's")
    listed, bad = set(known["stock"]) | set(known["reviewed"]), 0
    for h in BAD:
        if of_bytes(swapped(bytes.fromhex(h) + bytes(6)), 0, dis) in listed:
            print(f"  the control {h} (known to be wrong) is on the list: this check sees nothing")
            bad += 1
    for s, at in sorted(have.items(), key=lambda kv: -len(kv[1])):
        if s not in listed:
            bad += 1
            print(f"  not in stock's code and not reviewed: {len(at)} x {s}\n      first: {at[0][0]}.json offset {at[0][1]:#x}: {at[0][2]}")
    print(f"  shapes: {len(have)} in our objects, {sum(s in known['reviewed'] for s in have)} of them reviewed by hand, {bad} wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
