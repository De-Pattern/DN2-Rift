"""PARK and a setting that moves while the voice is parked (2026-12-24, report 68; DN2 mk2's audit F70, its handoff of 2026-12-24).

RIFT's `step_park` on the tip, unchanged but for one frame word: from three blocks after the voice is parked, slot AUD_SLOT of
its page (default 26, Syn Ratio C, mk2's case) is set to AUD_VAL (default 0x6000) and kept, in every arm (unparked, parked,
control). AUD_SECOND moves the second note later (default 40, the scene's own). Prints the scene's checks and, per block of
the second note, the largest difference between the parked voice's samples and the unparked one's, beside the note's peak.

    AUD_MOVE=1 DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_park_moved.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import inspect, os, sys, pathlib, textwrap
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
src = textwrap.dedent(inspect.getsource(M.step_park))
SECOND = int(os.environ.get("AUD_SECOND", 40))
def rep(a, b):
    global src
    assert a in src, a
    src = src.replace(a, b)
rep("first, let_go, second, end = 1, 8, 40, 47", f"first, let_go, second, end = 1, 8, {SECOND}, {SECOND + 7}")
rep("        f.param(0, 85, 2 << 8)\n", "        f.param(0, 85, 2 << 8)\n        if AUDMOVE.get('at') is not None and b >= AUDMOVE['at']:\n            f.param(0, AUDMOVE['slot'], AUDMOVE['val'])\n")
rep("        at = b\n        off, on, ctl = state, new, new\n", "        at = b\n        off, on, ctl = state, new, new\n        AUDMOVE['at'] = (at + 3) if AUDMOVE['want'] else None\n")
rep('"numbers": {"parked_at": at,', '"numbers": {"moved_at": AUDMOVE.get("at"), "diff_by_block": [max(abs(x - y) for x, y in zip(rows["off"][q], rows["on"][q])) for q in range(second, end)], '
    '"peak_by_block": [max(map(abs, rows["off"][q])) for q in range(second, end)], "parked_on_by_block": None, "parked_at": at,')
M.AUDMOVE = {"want": os.environ.get("AUD_MOVE") == "1", "slot": int(os.environ.get("AUD_SLOT", 26)), "val": int(os.environ.get("AUD_VAL", "0x6000"), 0), "at": None}
ns = M.__dict__
exec(compile(src, "step_park_moved", "exec"), ns)
rc = M.main(args + ["--steps", "park", "--no-selmap", "--tag", "audPARK"])
import json
rep_ = json.load(open("out/waverider/m5_report_audPARK.json"))
def find(o):
    if isinstance(o, dict):
        if "diff_by_block" in o:
            return o
        for v in o.values():
            r = find(v)
            if r:
                return r
n = find(rep_) or {}
print("NUMBERS", json.dumps({k: ([float("%.3e" % x) for x in v] if isinstance(v, list) else v) for k, v in n.items()}))
