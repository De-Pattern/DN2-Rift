"""HEADROOM 1-D: the code-size map of the shared span (fascia.asm; host, from the committed object).

Bytes by routine and by engine, from the same toolchain's output (csrc/waverider/sharc/fascia.json: each instruction's
byte offset, in fascia.asm's order), and the repeated instruction runs ranked by NET bytes (what a shared cold helper
would save after its call, return and the helper's own copy). A map, nothing changed.

    python3 scripts/code_size_map.py [--json OUT] [--diff OLD.json] [--repeats N]

--diff: per routine and engine, what grew or shrank against an earlier map (an approved revision's).
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASM = ROOT / "csrc/waverider/sharc/fascia.asm"
OBJ = ROOT / "csrc/waverider/sharc/fascia.json"
LIMIT = 162_560                  # the shared span's room (bytes; gen_fascia_asm's budget)
CALL_COST = 3                    # instructions a call site costs (the return address, the jump) beside the helper's return

HEAD = re.compile(r"^(wr_fs_(?:rt|sub)_[A-Za-z0-9_]+|wr_fsc|wr_fs_(?:organ|silt|lig|res|ctr|spl|stra|cnt|chr|jn|jun|smp|fsc)_\d+)\.:")
ENGINE = (("rt_o_", "ORGAN"), ("rt_st_", "STRATA"), ("rt_sp_", "SPALL"), ("rt_svf_", "FASCIA / the walk"),
          ("rt_s_", "SILT"), ("rt_l_", "LIGATURE"), ("rt_j_", "JUNCTION"), ("rt_ch_", "CHORUS"), ("rt_cn_", "CONTACT"),
          ("rt_c_", "CONTOUR"),
          ("organ_", "ORGAN"), ("silt_", "SILT"), ("lig_", "LIGATURE"), ("ctr_", "CONTOUR"), ("spl_", "SPALL"),
          ("stra_", "STRATA"), ("cnt_", "CONTACT"), ("chr_", "CHORUS"), ("res_", "JUNCTION"), ("sub_", "shared helpers"))


def engine_of(name: str) -> str:
    n = name[len("wr_fs_"):] if name.startswith("wr_fs_") else name
    for pre, eng in ENGINE:
        if n.startswith(pre):
            return eng
    return "FASCIA / the walk"


def instructions(asm: str):
    """yield (routine, text) for each instruction line, in order"""
    cur = "(start)"
    for line in asm.splitlines():
        s = line.strip()
        m = HEAD.match(s)
        if m:
            cur = m.group(1)
            continue
        if not s or s.startswith(("//", ".")) or s.endswith(":") or re.match(r"^[A-Za-z_][\w.]*:", s):
            continue
        code = s.split("//")[0].strip()
        if code.endswith(";"):
            yield cur, code


def build_map() -> dict:
    asm = ASM.read_text()
    offs = json.loads(OBJ.read_text())["instruction_offsets"]
    ins = list(instructions(asm))
    if len(ins) != len(offs):
        raise SystemExit(f"{len(ins)} instruction lines but {len(offs)} offsets: the parser is out of step with the object")
    total = len(json.loads(OBJ.read_text())["object_parcels_be"]) // 2       # hex digits -> bytes
    sizes = [offs[i + 1] - offs[i] for i in range(len(offs) - 1)] + [total - offs[-1]]
    by_rt: dict = collections.OrderedDict()
    for (rt, _), sz in zip(ins, sizes):
        e = by_rt.setdefault(rt, {"bytes": 0, "instructions": 0, "engine": engine_of(rt)})
        e["bytes"] += sz
        e["instructions"] += 1
    by_eng = collections.Counter()
    for rt, e in by_rt.items():
        by_eng[e["engine"]] += e["bytes"]
    return {"total_bytes": total, "limit": LIMIT, "free": LIMIT - total, "routines": by_rt,
            "engines": dict(by_eng.most_common()), "_ins": ins, "_sizes": sizes}


def repeats(m: dict, top: int = 15, lo: int = 4, hi: int = 96) -> list[dict]:
    """repeated straight-line runs (no jump, call, return or label inside), ranked by net bytes:
    (copies - 1) x run bytes - copies x CALL_COST instructions' bytes - the helper's return"""
    ins, sizes = m["_ins"], m["_sizes"]
    avg = m["total_bytes"] / max(1, len(ins))
    flow = re.compile(r"\b(JUMP|CALL|RTS|RTI|DO|UNTIL|LCNTR|I12\s*=)\b")
    found = {}
    n = len(ins)
    for L in range(hi, lo - 1, -1):
        seen = collections.defaultdict(list)
        for i in range(n - L + 1):
            run = ins[i:i + L]
            if any(flow.search(t) for _, t in run) or len({r for r, _ in run}) > 1:
                continue
            seen[tuple(t for _, t in run)].append(i)
        for key, at in seen.items():
            # copies that do not overlap
            keep, last = [], -10 ** 9
            for i in at:
                if i >= last + L:
                    keep.append(i)
                    last = i
            if len(keep) < 2:
                continue
            b = sum(sizes[keep[0]:keep[0] + L])
            net = (len(keep) - 1) * b - len(keep) * CALL_COST * avg - avg
            if net > 0:
                found[key] = {"instructions": L, "bytes": b, "copies": len(keep), "net_bytes": int(net),
                              "routines": sorted({ins[i][0] for i in keep})[:6], "first": list(key[:3]),
                              "_at": [(i, i + L) for i in keep]}
    # maximal runs only: a run whose first copy lies inside a better-ranked kept run's copy is the same code again
    kept, taken = [], []
    for r in sorted(found.values(), key=lambda r: -r["net_bytes"]):
        a, b = r["_at"][0]
        if any(x <= a and b <= y for x, y in taken):
            continue
        kept.append({k: v for k, v in r.items() if k != "_at"})
        taken.extend(r["_at"])
        if len(kept) == top:
            break
    return kept


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--diff")
    ap.add_argument("--repeats", type=int, default=15)
    a = ap.parse_args(argv)
    m = build_map()
    print(f"fascia.asm: {m['total_bytes']:,} of {LIMIT:,} bytes ({m['free']:,} free)")
    print("by engine:")
    for e, b in m["engines"].items():
        print(f"  {e:20s} {b:8,}  {100 * b / m['total_bytes']:5.1f} %")
    print("largest routines:")
    for rt, e in sorted(m["routines"].items(), key=lambda kv: -kv[1]["bytes"])[:15]:
        print(f"  {rt:32s} {e['engine']:18s} {e['bytes']:7,} B  {e['instructions']:6,} instr")
    if a.repeats:
        print(f"repeated straight-line runs by net bytes (call overhead {CALL_COST} instructions a site + the return):")
        for r in repeats(m, a.repeats):
            print(f"  net {r['net_bytes']:5,} B: {r['copies']} x {r['instructions']} instr ({r['bytes']} B) in {', '.join(r['routines'])}  [{' | '.join(r['first'])} ...]")
    if a.diff:
        old = json.loads(pathlib.Path(a.diff).read_text())
        print(f"against {a.diff}: total {old['total_bytes']:,} -> {m['total_bytes']:,} ({m['total_bytes'] - old['total_bytes']:+,})")
        for e in sorted(set(old["engines"]) | set(m["engines"])):
            d = m["engines"].get(e, 0) - old["engines"].get(e, 0)
            if d:
                print(f"  {e:20s} {d:+,}")
        for rt in sorted(set(old["routines"]) | set(m["routines"])):
            d = m["routines"].get(rt, {}).get("bytes", 0) - old["routines"].get(rt, {}).get("bytes", 0)
            if d:
                print(f"    {rt:32s} {d:+,}")
    if a.json:
        out = {k: v for k, v in m.items() if not k.startswith("_")}
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
