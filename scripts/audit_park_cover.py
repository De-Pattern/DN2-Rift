"""PARK: which of a voice's settings wake it when they move (2026-12-24, report 69; the port of F127 / DN2 mk2's F70, d37d360e).

park.asm sums frame slots 25..65 of the voice's track slot (the first of the frame builder's four block copies). This runs the
runner's own `step_park` on the tip with its "moved while parked" case repeated for every other thing the frame carries for the
track: parameters 66..99 (the other three block copies) and the header arrays (one half word a track). For each: the voice is
parked, two blocks later the word is set to another value and kept, in the parked run and in the unparked one; printed are

    moved   the largest difference the move itself makes to the next note (unparked moved against unparked unmoved)
    far     the largest difference between the parked voice's next note and the unparked voice's, both moved
    parked  the blocks it was still parked after the move

A word with `moved` over 1e-6 and `far` over 1e-7 is a setting whose move a parked voice does not see.
AUD_PAIR=1 adds the two-slot cases: two slots of the summed page with their values changed over on one block. Slots an even number
apart lie in the same half of their words, so the sum stands; 26 and 27 (the last case) do not, and are the control.

    AUD_WORDS=66-99,h116,h180 DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_park_cover.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import inspect, json, os, sys, textwrap
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.waverider import frame as FRM  # noqa: E402

src = textwrap.dedent(inspect.getsource(M.step_park))


def rep(a, b):
    global src
    assert a in src, a
    src = src.replace(a, b)


def words():
    out = []
    for part in os.environ.get("AUD_WORDS", "66-99,h116,h180").split(","):
        if part.startswith("h"):
            out.append(("h", int(part[1:])))
        elif "-" in part:
            a, b = map(int, part.split("-"))
            out += [("p", k) for k in range(a, b + 1) if k not in (93, 94)]
        else:
            out.append(("p", int(part)))
    return out


CUR = {"what": ("p", 26)}


def put(f):
    kind = CUR["what"][0]
    k = CUR["what"][1]
    if kind == "p":
        at = FRM.slot_offset(0, k)
        was = f.get(at)
        f.put(at, 0x6000 if k == 26 else (was + 0x2000 if was < 0x5000 else was - 0x2000))
    elif kind == "h":
        at = FRM.header_offset(k, 0)
        was = f.get(at)
        f.put(at, was + 0x2000 if was < 0x5000 else was - 0x2000)
    elif kind == "swap":                         # ("swap", a, b): the two slots' values changed over (a kit with two settings exchanged)
        _, a, b = CUR["what"]
        oa, ob = FRM.slot_offset(0, a), FRM.slot_offset(0, b)
        va, vb = f.get(oa), f.get(ob)
        f.put(oa, vb)
        f.put(ob, va)
        CUR["vals"] = (va, vb)
    if kind == "delta":                           # ("delta", a, da, b, db): slot a moved by da and slot b by db on one block (report 70: the rotated sum's weights)
        _, a, da, b, db = CUR["what"]
        oa, ob = FRM.slot_offset(0, a), FRM.slot_offset(0, b)
        va, vb = f.get(oa), f.get(ob)
        f.put(oa, (va + da) & 0xFFFF)
        f.put(ob, (vb + db) & 0xFFFF)
        CUR["vals"] = (va, vb, (va + da) & 0xFFFF, (vb + db) & 0xFFFF)


def cases(new, state, at):
    CUR["what"] = ("p", 26)
    yield "while parked", new, at + 1, at + 2
    yield "just before", state, at, at
    for w in words():
        CUR["what"] = w
        yield f"{w[0]}{w[1]}", new, at + 1, at + 2
    if os.environ.get("AUD_PAIR") == "1":
        for a, b in ((26, 28), (26, 30), (27, 29), (25, 31), (26, 27)):
            CUR["what"] = ("swap", a, b)
            yield f"swap {a} {b}", new, at + 1, at + 2
    for part in filter(None, os.environ.get("AUD_DELTAS", "").split(",")):      # "27:256/58:-256"
        (a, da), (b, db) = [tuple(int(x) for x in h.split(":")) for h in part.split("/")]
        CUR["what"] = ("delta", a, da, b, db)
        yield f"delta {a}{da:+d} {b}{db:+d}", new, at + 1, at + 2


rep("            if swap in (\"tune\", \"note\"):\n                pass                             # (DN2 mk2's audit F72: what a voice hears beside its page; put below)\n"
    "            elif swap:\n                f.param(0, 26, page[28])\n                f.param(0, 28, page[26])\n            else:\n                f.param(0, 26, 0x6000)\n",
    "            AUDPUT(f)\n")                 # (the tip's step at wip/v0.62-t23 c15fddc1: the MASTER TUNE and NOTE cases are left out here, and their checks)
rep('for nm, start, first_b, turn in (("while parked", new, at + 1, at + 2), ("just before", state, at, at), ("exchanged", new, at + 1, at + 2),\n'
    '                                         ("MASTER TUNE", new, at + 1, at + 2), ("NOTE word", new, at + 1, at + 2)):',
    "for nm, start, first_b, turn in AUDCASES(new, state, at):")
rep('turned["exchanged"]["parked"] == [at + 1] and turned["exchanged"]["far"] <= 1e-7 and turned["exchanged"]["the move itself"] > 1e-3', 'True')
rep('turned[n_]["parked"] == [at + 1] for n_ in ("MASTER TUNE", "NOTE word")', 'True for n_ in ()')
rep('turned[nm] = {"parked": [q for q, k in seen if k], "far": d, "the move itself": d0}',
    'turned[nm] = {"parked": [q for q, k in seen if k], "far": d, "the move itself": d0}\n            print("AUD", nm, json.dumps(turned[nm]), AUDCUR.get("vals"), flush=True)')
M.AUDPUT, M.AUDCASES, M.AUDCUR, M.json = put, cases, CUR, json
exec(compile(src, "step_park_cover", "exec"), M.__dict__)
rc = M.main(args + ["--steps", "park", "--no-selmap", "--tag", "audPARKC"])
