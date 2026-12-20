"""HEADROOM 1-B: the hostile-player bench (2026-12-20).

A seeded generator of *valid* musical actions biased to the edges, played through the SHARC runner's long soak (lsoak,
every RIFT walk machine and a stock one on sixteen tracks; at K 1 every RIFT voice is checked against its model, every
sample for finiteness, nothing wiped, every block inside the frame). On a failure: run it again (it must reproduce),
then shrink it (delta debugging over the actions, then over the run's length) to the smallest replay that fails the
same way; that replay is kept as a fixture (out/hostile/fixture_<seed>.json, the actions and the per-block events).

The edges (the roadmap's list, as far as the runner's frame reaches; record/play transitions are the ColdFire's):
very short gates (the note-off 1..16 blocks after the trig), adjacent retriggers (1..3 blocks apart), long tails across
a "pattern change" (every track's machine or sound changed at once while notes ring), a machine changed mid-note, sounds
changed at each trig (p-locks piling up), and all sixteen tracks busy, RIFT and stock together.

    python3 scripts/hostile_bench.py gen --seed 3 --blocks 120 -o out/hostile/s3.json   # write a replay, run nothing
    python3 scripts/hostile_bench.py run out/hostile/s3.json                             # play it: PASS or its signature
    python3 scripts/hostile_bench.py seeds 1 2 3 --blocks 120 [--par 4]                  # generate, run, shrink each failure

Never beside a gate (the roadmap, 1-H): the long runs here take the laptop's cores. Host only; writes nothing to a
project. A run's replay is the whole truth: seed, actions and the events they expand to.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import pathlib
import random
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
KINDS = tuple(k for k in ("fascia", "organ", "silt", "ligature", "junction", "contour", "spall", "strata", "stock")
              if k != "ligature" or __import__("dnfw.ligature.machines", fromlist=["x"]).ON_DSP)   # (2026-12-20: ON_DSP)
JTYPES = ("KICK", "SNARE", "HAT", "CLAP", "TOM", "CYMBAL")
NOTES = (24, 36, 43, 48, 55, 60, 67, 72, 84, 96)


def pads() -> list[str]:
    import fascia_audition as FA                   # noqa: PLC0415  (scripts/)
    return sorted(FA.PATCHES)


def sound_for(kind: str, rnd: random.Random, names: list[str]):
    """a replay's knob spec: a FASCIA pad's name, a JUNCTION type, or None (the machine's defaults)"""
    if kind == "fascia":
        return rnd.choice(names)
    if kind == "junction":
        return rnd.choice(JTYPES)
    return None


# -- actions -> events ---------------------------------------------------------------------------------------------
def generate(seed: int, blocks: int) -> dict:
    """a hostile session as actions: {"b": block, "op": "trig"|"off"|"mach"|"sound", "t": track, "v": value}"""
    rnd = random.Random(seed)
    names = pads()
    acts = []
    for t in range(16):                            # the start: every track some machine
        k = rnd.choice(KINDS)
        acts.append({"b": 0, "op": "mach", "t": t, "v": [k, sound_for(k, rnd, names)]})
    change_at = sorted(rnd.sample(range(blocks // 4, blocks - 8), k=max(1, blocks // 120)))   # "pattern changes"
    b = 1
    while b < blocks - 2:
        for t in range(16):
            r = rnd.random()
            if r < 0.035:                          # a note, often with a very short gate
                acts.append({"b": b, "op": "trig", "t": t, "v": float(rnd.choice(NOTES))})
                g = rnd.choice((1, 2, 3, 5, 8, 16, 40, 120))
                if b + g < blocks:
                    acts.append({"b": b + g, "op": "off", "t": t, "v": None})
                if rnd.random() < 0.3:             # adjacent retriggers
                    for k in range(rnd.randint(1, 3)):
                        if b + 1 + k < blocks:
                            acts.append({"b": b + 1 + k, "op": "trig", "t": t, "v": float(rnd.choice(NOTES))})
                if rnd.random() < 0.15 and b + 2 < blocks:   # the machine changed mid-note
                    k2 = rnd.choice(KINDS)
                    acts.append({"b": b + rnd.randint(1, 6), "op": "mach", "t": t, "v": [k2, sound_for(k2, rnd, names)]})
                if rnd.random() < 0.25:            # a "p-lock": the sound changed at the trig
                    acts.append({"b": b, "op": "sound", "t": t, "v": "random"})
        if b in change_at:                         # a pattern change: every track's machine or sound at once
            for t in range(16):
                k = rnd.choice(KINDS)
                acts.append({"b": b, "op": "mach", "t": t, "v": [k, sound_for(k, rnd, names)]})
        b += 1
    # the "sound" ops' random choices resolved now, so a shrunk replay keeps each sound it keeps
    for a in acts:
        if a["op"] == "sound" and a["v"] == "random":
            a["v"] = rnd.choice(names + list(JTYPES))
    acts.sort(key=lambda a: (a["b"], ("mach", "sound", "off", "trig").index(a["op"]), a["t"]))
    return {"seed": seed, "blocks": blocks, "actions": acts}


def expand(rep: dict) -> list:
    """actions -> lsoak's events: [[trig, offs, {track: [kind, knobs, note]}], ...] a block each"""
    kind = {t: "stock" for t in range(16)}
    snd = {t: None for t in range(16)}
    note = {t: 55.0 for t in range(16)}
    by_b: dict[int, list] = {}
    for a in rep["actions"]:
        by_b.setdefault(a["b"], []).append(a)
    ev = []
    for b in range(rep["blocks"]):
        trig, offs = [], []
        for a in by_b.get(b, ()):
            t = a["t"]
            if a["op"] == "mach":
                kind[t], snd[t] = a["v"][0], a["v"][1]
            elif a["op"] == "sound":
                v = a["v"]
                if kind[t] == "fascia" and v not in JTYPES:
                    snd[t] = v
                elif kind[t] == "junction" and v in JTYPES:
                    snd[t] = v
            elif a["op"] == "trig":
                note[t] = float(a["v"])
                if t not in trig:
                    trig.append(t)
            elif a["op"] == "off" and t not in offs:
                offs.append(t)
        ev.append([trig, offs, {str(t): [kind[t], snd[t], note[t]] for t in range(16) if kind[t] != "stock"}])
    return ev


# -- running ---------------------------------------------------------------------------------------------------------
FAIL_RE = re.compile(r"^\s+FAIL\s+(.*)$")
DIFF_RE = re.compile(r"lsoak: block (\d+) track (\d+) \((\w+)\) differs")


def signature(log: str) -> tuple:
    """a failure's signature: the failing checks (numbers stripped) and, for a model mismatch, the first differing
    machine; () when every check passed"""
    fails = sorted({re.sub(r"[\d,.]+", "#", m.group(1)).strip() for m in map(FAIL_RE.match, log.splitlines()) if m})
    d = DIFF_RE.search(log)
    if "Traceback" in log and not fails:
        fails = ["the runner raised: " + log.strip().splitlines()[-1][:120]]
    return tuple(fails) + ((f"differs: {d.group(3)}",) if d and fails else ())


def run(rep: dict, tag: str, workdir: pathlib.Path, K: str = "1", timeout: int = 6 * 3600) -> tuple[tuple, str]:
    workdir.mkdir(parents=True, exist_ok=True)
    f = workdir / f"{tag}.json"
    f.write_text(json.dumps({**rep, "events": expand(rep)}))
    env = {**os.environ, "LSOAK_REPLAY": str(f), "LSOAK_K": K, "LSOAK_CHUNK": "250"}
    env.pop("LSOAK_UNIT", None)
    py = os.environ.get("HB_PY", str(ROOT.parent / "pypy-venv/bin/python"))
    cmd = [py, "-u", "scripts/sharc_waverider_m5.py", "--image", str(ROOT.parent / "Digitone_II_OS1.11.syx"),
           "--digikit", str(ROOT.parent / "digikit-wt-sharcemu"), "--steps", "lsoak", "--tag", f"hb_{tag}"]
    try:
        p = subprocess.run(["nice", "-n", "10", *cmd], cwd=ROOT, env=env, capture_output=True, text=True, timeout=timeout)
        log = p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        log = (e.stdout or "") + "\nTIMEOUT"
        return ("timeout",), log
    (workdir / f"{tag}.log").write_text(log)
    return signature(log), log


def shrink(rep: dict, sig: tuple, workdir: pathlib.Path, par: int, tag: str) -> dict:
    """delta debugging (ddmin) over the actions, keeping SIG; then the run cut after the last action kept"""
    acts = list(rep["actions"])
    n = 2
    step = 0
    while len(acts) >= 2:
        size = max(1, len(acts) // n)
        chunks = [acts[i:i + size] for i in range(0, len(acts), size)]
        cands = [[a for j, c in enumerate(chunks) if j != i for a in c] for i in range(len(chunks))]
        found = None
        with cf.ThreadPoolExecutor(par) as ex:
            futs = {ex.submit(run, {**rep, "actions": c}, f"{tag}_s{step}_{i}", workdir): c for i, c in enumerate(cands)}
            for fu in cf.as_completed(futs):
                s_, _l = fu.result()
                if s_ == sig and (found is None or len(futs[fu]) < len(found)):
                    found = futs[fu]
        step += 1
        print(f"  shrink {tag}: {len(acts)} actions, {len(chunks)} chunks -> {'kept ' + str(len(found)) if found else 'none fails alone'}", flush=True)
        if found is not None:
            acts = found
            n = max(n - 1, 2)
        elif size == 1:
            break
        else:
            n = min(len(acts), 2 * n)
    last = max((a["b"] for a in acts), default=0)
    short = {**rep, "actions": acts, "blocks": min(rep["blocks"], last + 24)}
    s_, _l = run(short, f"{tag}_cut", workdir)
    return short if s_ == sig else {**rep, "actions": acts}


def self_test() -> bool:
    """the shrinker on a fake runner that fails exactly when two chosen actions are both kept: it must find those two"""
    global run
    real = run
    rep = generate(5, 200)
    need = [rep["actions"][17], rep["actions"][len(rep["actions"]) // 2]]
    calls = [0]

    def fake(r, tag, workdir, K="1", timeout=0):
        calls[0] += 1
        return (("fake",), "") if all(x in r["actions"] for x in need) else ((), "")
    run = fake
    try:
        small = shrink(rep, ("fake",), pathlib.Path("/tmp"), 4, "st")
    finally:
        run = real
    ok = sorted(map(json.dumps, small["actions"])) == sorted(map(json.dumps, need))
    print(f"self-test: {len(rep['actions'])} actions shrunk to {len(small['actions'])} in {calls[0]} runs: {'PASS' if ok else 'FAIL'}")
    return ok


def main() -> int:
    if "--self-test" in sys.argv:
        return 0 if self_test() else 1
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen")
    g.add_argument("--seed", type=int, required=True)
    g.add_argument("--blocks", type=int, default=120)
    g.add_argument("-o", required=True)
    r = sub.add_parser("run")
    r.add_argument("replay")
    s = sub.add_parser("seeds")
    s.add_argument("seeds", type=int, nargs="+")
    s.add_argument("--blocks", type=int, default=120)
    s.add_argument("--par", type=int, default=4)
    s.add_argument("--no-shrink", action="store_true")
    a = ap.parse_args()
    out = ROOT / "out/hostile"
    if a.cmd == "gen":
        rep = generate(a.seed, a.blocks)
        pathlib.Path(a.o).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.o).write_text(json.dumps({**rep, "events": expand(rep)}))
        print(f"{len(rep['actions'])} actions over {rep['blocks']} blocks -> {a.o}")
        return 0
    if a.cmd == "run":
        rep = json.loads(pathlib.Path(a.replay).read_text())
        sig, _log = run(rep, pathlib.Path(a.replay).stem + "_r", out)
        print("PASS" if not sig else f"FAIL {sig}")
        return 0 if not sig else 1
    bad = 0
    t0 = time.time()
    with cf.ThreadPoolExecutor(a.par) as ex:
        reps = {sd: generate(sd, a.blocks) for sd in a.seeds}
        res = dict(zip(reps, ex.map(lambda sd: run(reps[sd], f"seed{sd}", out)[0], reps)))
    for sd, sig in res.items():
        print(f"seed {sd}: {'PASS' if not sig else 'FAIL ' + str(sig)}  ({time.time() - t0:.0f} s)", flush=True)
        if not sig:
            continue
        bad += 1
        again, _l = run(reps[sd], f"seed{sd}_again", out)
        if again != sig:
            print(f"  seed {sd}: not reproduced ({again}): kept as found, not shrunk", flush=True)
            (out / f"flaky_{sd}.json").write_text(json.dumps({**reps[sd], "events": expand(reps[sd]), "sig": sig, "again": again}))
            continue
        small = reps[sd] if a.no_shrink else shrink(reps[sd], sig, out, a.par, f"seed{sd}")
        (out / f"fixture_{sd}.json").write_text(json.dumps({**small, "events": expand(small), "sig": list(sig)}, indent=1))
        print(f"  seed {sd}: fixture {len(small['actions'])} actions over {small['blocks']} blocks -> out/hostile/fixture_{sd}.json", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
