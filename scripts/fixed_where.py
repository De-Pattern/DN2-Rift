"""where a cost histogram (step fixedcost's out/fixed_*.json) falls in the generated code: by label, with the source of the dearest stretch"""
import json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1] / "csrc/waverider/sharc"
cost = {int(k): v for k, v in json.loads(pathlib.Path(sys.argv[1]).read_text())["cost"].items()}
top = int(sys.argv[2]) if len(sys.argv) > 2 else 12
for name in ("perc", "smp", "smear", "fascia"):
    meta = json.loads((R / f"{name}.json").read_text())
    offs, base = meta["instruction_offsets"], int(str(meta["load_sw"]), 0)
    lab, k, at = "?", 0, {}
    for ln in (R / f"{name}.asm").read_text().splitlines():
        t = ln.strip()
        if not t or t.startswith("//") or t.startswith("."):
            continue
        if t.endswith(":") and " " not in t:
            lab = t[:-1]
            continue
        if k < len(offs):
            at[base + offs[k] // 2] = (lab, t)
        k += 1
    by, src = {}, {}
    for pc in sorted(at):
        if pc in cost and cost[pc] > 0:
            l = at[pc][0]
            by[l] = by.get(l, 0) + cost[pc]
            src.setdefault(l, []).append((cost[pc], at[pc][1]))
    print(f"== {name}: {sum(by.values()):,.0f}")
    for l, v in sorted(by.items(), key=lambda kv: -kv[1])[:top]:
        c, t = max(src[l])
        print(f"  {v:8,.0f}  {l:28s} dearest: {c:7,.0f}  {t[:100]}")
