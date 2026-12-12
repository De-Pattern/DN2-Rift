"""Audit F27: the runner's jorgan scene (budget stage 1's acceptance) with a measured stock tail on its judged case.

The scene judges K 2 with TAIL 0 only. With no tail measured HARD is 0.75 P and LIMIT 0.6 P (100,000 cycles apart);
with any tail measured, as on a unit, HARD is LIMIT + P/16 (41,667). This runs the scene's own code with the cases
given (--cases "K:tail,K:tail"), and reports per case the ORGAN rows, the ducks, KILLS, SKIPS, LIMIT and HARD as the
DSP left them. Nothing in the runner is changed on disk.
"""
import inspect, json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
CASES = [(float(k) if "." in k else int(k), int(t)) for k, t in (c.split(":") for c in opt("--cases", "2:0,2:193333,3:193333").split(","))]
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G  # noqa: E402
src = inspect.getsource(M.step_jorgan)
old = "for K, tail in ((2, 0), (3, 0), (3, 193_333)):"
assert old in src
src = src.replace(old, f"for K, tail in {tuple(CASES)!r}:")
old2 = "        rr.pop(\"state\", None)\n"
assert old2 in src
src = src.replace(old2, "        AUD[(K, tail)] = {n: m2.word(st.state, getattr(G, n)) for n in ('LIMIT', 'HARD', 'SKIPS', 'KILLS', 'TAIL', 'WORST')} if rr['ok'] else None\n" + old2, 1)
old3 = "        judged = K == 2\n"
assert old3 in src
src = src.replace(old3, "        judged = True\n")
old4 = "        def at_perc(r, K=K, tail=tail):\n"
assert old4 in src
src = src.replace(old4, old4 + "            ENDS.setdefault((K, tail), []).append(((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF)\n")
AUD = {}
ENDS = {}
M.AUD = AUD
M.ENDS = ENDS
exec(compile(src, "step_jorgan_audit", "exec"), M.__dict__)
inner = M.step_jorgan
def step(init, sound, machines):
    r = inner(init, sound, machines)
    for k, v in AUD.items():
        print(f"    words after K {k[0]} tail {k[1]}: {v}", flush=True)
    r["audit words"] = {f"K{k[0]} tail {k[1]}": v for k, v in AUD.items()}
    r["BUDGET"] = bool(G.BUDGET)
    r["frame ends"] = {}
    for k, e in ENDS.items():
        w = AUD.get(k) or {}
        e = [x - (1 << 32) if x >> 31 else x for x in e[2:]]      # (the first two entries: before any block of ours)
        lim, hard = w.get("LIMIT", 0), w.get("HARD", 0)
        row = {"blocks": len(e), "max": max(e), "over LIMIT": sum(x > lim for x in e),
               "over LIMIT - 37,500 (no room for a 30,000-cycle sample voice at x 1.25)": sum(x > lim - 37500 for x in e),
               "over LIMIT - 12,000 (an idle slot's floor)": sum(x > lim - 12000 for x in e), "over HARD": sum(x > hard for x in e)}
        r["frame ends"][f"K{k[0]} tail {k[1]}"] = row
        print(f"    frame ends after K {k[0]} tail {k[1]} (OURS_END - MARK0, as the next block's entry finds them): {row}", flush=True)
    if OUT: pathlib.Path(OUT).write_text(json.dumps(r, indent=1, default=str))
    return r
M.step_jorgan = step
sys.exit(M.main(args + ["--steps", "jorgan", "--no-selmap", "--tag", "audJO"]))
