"""Audit (F14's open question): does a machine change make a long block on the DSP's stock side?

The runner's `mswitch` scene (a note every 10 blocks on track 4; the machine switched every 20 blocks, FASCIA and a
stock machine in turn), K 1 clock, no fed tail. Per block: the instructions run before our entry (PERC_SW), up to the
end of our last object in the walk (PING_SW), and in the whole per-block routine. The stock tail in instructions is
total - at PING_SW. Prints the blocks around each switch and the spread.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
NB, OUT, REPO = int(opt("--blocks", 64)), opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

def step(init, sound, machines):
    from dnfw.waverider import dsp
    pad = M.fsc_audition()["08_glass_harmonica"][0]
    seg = 20
    is_fascia = lambda b: (b // seg) % 2 == 0
    def frame(b):
        return M.st_frame(sound, machines, {}, trig=[4] if b % 10 == 2 else [], offs=[],
                          fascias={4: (pad, 55.0, 0.9)} if is_fascia(b) else {})
    marks = []
    cur = {}
    def at_perc(r): cur["entry"] = getattr(r, "steps_n", 0)
    def at_ping(r): cur["ours_end"] = getattr(r, "steps_n", 0)
    def fb(b):
        if cur: marks.append(dict(cur)); cur.clear()
        return frame(b)
    tot, orig = [], M.fx.run
    def run(r, *a, **k):
        res = orig(r, *a, **k)
        tot.append(res[2] if isinstance(res, tuple) else None)
        return res
    M.fx.run = run
    try:
        rr = M.run_blocks(init, fb, NB, extra_hooks={dsp.PERC_SW: at_perc, dsp.PING_SW: at_ping})
    finally:
        M.fx.run = orig
    marks.append(dict(cur))
    rr.pop("state", None)
    rows = []
    for b in range(min(NB, len(marks))):
        t = tot[b] if b < len(tot) else None
        rows.append({"b": b, "fascia": is_fascia(b), "entry": marks[b].get("entry"), "ours_end": marks[b].get("ours_end"),
                     "total": t, "tail": None if t is None or marks[b].get("ours_end") is None else t - marks[b]["ours_end"]})
    for r_ in rows:
        if r_["b"] % seg in (0, 1, 2, 3, 19) or r_["b"] < 4:
            print("   ", json.dumps(r_), flush=True)
    tails = [r_["tail"] for r_ in rows if r_["tail"] is not None]
    ent = [r_["entry"] for r_ in rows if r_["entry"] is not None]
    num = {"rows": rows, "tail min/max": [min(tails), max(tails)] if tails else None, "entry min/max": [min(ent), max(ent)] if ent else None}
    print("    tail steps min/max", num["tail min/max"], "entry steps min/max", num["entry min/max"], flush=True)
    if OUT: pathlib.Path(OUT).write_text(json.dumps(num))
    return {"ok": True, "checks": {"ran": bool(rr["ok"])}, "numbers": num}
M.step_sanitize = step
sys.exit(M.main(args + ["--steps", "sanitize", "--no-selmap", "--tag", "audTS"]))
