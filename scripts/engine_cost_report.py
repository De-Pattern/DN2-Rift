"""HEADROOM 1-C: the per-engine cost report (host), from the runner's rprof (scripts/sharc_waverider_m5.py --steps rprof)
and the code-size map (scripts/code_size_map.py), and its diff against an approved revision.

Per case: idle, strike, worst block (the peak, never an average), held (the last after-blocks' median), the code bytes
of its engine. --diff flags EVERY worse peak (strike or worst, any increase: the runner is deterministic) and any lost
code-span margin, for review even when every test passes.

    python3 scripts/engine_cost_report.py RPROF.log [--map MAP.json] [--json OUT] [--diff APPROVED.json]
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import statistics
import sys

LINE = re.compile(r"rprof (?P<name>.+?): idle (?P<idle>\d+), strike (?P<strike>\d+), worst (?P<worst>\d+), after "
                  r"(?P<after>\[[^\]]*\])(?: \.\.\. (?P<tail>\[[^\]]*\]))?")
ENGINE_OF = (("FASCIA", "FASCIA / the walk"), ("ORGAN", "ORGAN"), ("SILT", "SILT"), ("LIGATURE", "LIGATURE"),
             ("JUNCTION", "JUNCTION"), ("CONTOUR", "CONTOUR"), ("SPALL", "SPALL"), ("STRATA", "STRATA"))


def parse(log: str) -> dict:
    out = {}
    for line in log.splitlines():
        m = LINE.search(line)
        if not m:
            continue
        after = ast.literal_eval(m.group("after"))
        tail = ast.literal_eval(m.group("tail")) if m.group("tail") else after
        out[m.group("name")] = {"idle": int(m.group("idle")), "strike": int(m.group("strike")),
                                "worst": int(m.group("worst")), "held": int(statistics.median(tail)) if tail else 0}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--map")
    ap.add_argument("--json")
    ap.add_argument("--diff")
    a = ap.parse_args(argv)
    cases = parse(pathlib.Path(a.log).read_text())
    if not cases:
        print("no rprof lines in the log")
        return 1
    cmap = json.loads(pathlib.Path(a.map).read_text()) if a.map else None
    rep = {"cases": cases, "code": ({"total_bytes": cmap["total_bytes"], "free": cmap["free"], "engines": cmap["engines"]}
                                    if cmap else None)}
    print(f"{'case':34s} {'idle':>7s} {'strike':>8s} {'worst':>8s} {'held':>8s}  code (engine)")
    for name, c in cases.items():
        eng = next((e for k, e in ENGINE_OF if name.startswith(k)), None)
        code = f"{cmap['engines'].get(eng, 0):,} B ({eng})" if cmap and eng else ""
        print(f"{name:34s} {c['idle']:7,} {c['strike']:8,} {c['worst']:8,} {c['held']:8,}  {code}")
    flags = []
    if a.diff:
        old = json.loads(pathlib.Path(a.diff).read_text())
        for name, c in cases.items():
            o = old["cases"].get(name)
            if not o:
                flags.append(f"{name}: new case (no approved figure)")
                continue
            for k in ("strike", "worst", "held"):
                if c[k] > o[k]:
                    flags.append(f"{name}: {k} {o[k]:,} -> {c[k]:,} (+{c[k] - o[k]:,})")
        for name in old["cases"]:
            if name not in cases:
                flags.append(f"{name}: case missing from this run")
        if rep["code"] and old.get("code") and rep["code"]["free"] < old["code"]["free"]:
            flags.append(f"code span: free {old['code']['free']:,} -> {rep['code']['free']:,}")
        print(f"\nagainst {a.diff}: {len(flags)} flag(s)")
        for f in flags:
            print("  FLAG", f)
    rep["flags"] = flags
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
