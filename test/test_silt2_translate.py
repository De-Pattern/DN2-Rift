"""SILT 2's set-up code is model.py's own source (silt2/translate.py): run, it gives live.py's words bit for bit."""
import ast
import inspect
import itertools
import textwrap

import numpy as np
import pytest

from dnfw.fascia import live as L1
from dnfw.fascia2 import program as F2P
from dnfw.perc.dsl import Mem, Prog, bits, flt, s32
from dnfw.silt2 import live as V
from dnfw.silt2 import model as M
from dnfw.silt2 import translate as TR

F = np.float32
SIN, AT, END, RETS = 0x100000, 0x1000, 0x9000, 0x200000
STOP = next(i for i, l in enumerate(inspect.getsource(M).splitlines(), 1) if "the samples, a stage at a time" in l)


def setup_only():
    """model.Voice.block cut before its sample passes, giving its locals"""
    src = inspect.getsource(M).splitlines()
    a = next(i for i, l in enumerate(src) if l.startswith("    def block(self):"))
    ns = dict(vars(M))
    exec(textwrap.dedent("\n".join(src[a:STOP - 1])) + "\n    return locals()\n", ns)
    return ns["block"]


def put(mem, W, v, name, rec=None):
    """a live object's numbers into its words"""
    if isinstance(v, (bool, int)):
        mem.put(W.word(name), int(v))
    elif isinstance(v, (float, np.floating)):
        mem.put(W.word(name), bits(float(v)))
    elif isinstance(v, (list, tuple)):
        for j, x in enumerate(v):
            put(mem, W, x, f"{name}.{j}")
    elif isinstance(v, dict):
        for c, x in v.items():
            put(mem, W, x, f"{name}.{c}")
    elif hasattr(v, "__dict__"):
        for c, x in vars(v).items():
            if c not in ("b", "pl", "flq", "f", "k", "p") or (c == "k" and isinstance(v, M.Line)) or (c in "kp" and isinstance(v, M.Voice)):
                put(mem, W, x, f"{name}.{c}")


def same(mem, W, v, name, bad):
    if isinstance(v, (bool, int)):
        if name in W.C and s32(mem.get(W.C[name])) != s32(int(v)):
            bad.append((name, s32(mem.get(W.C[name])), int(v)))
    elif isinstance(v, (float, np.floating)):
        if name in W.C and flt(mem.get(W.C[name])) != float(F(v)):
            bad.append((name, flt(mem.get(W.C[name])), float(v)))
    elif isinstance(v, (list, tuple)):
        for j, x in enumerate(v):
            same(mem, W, x, f"{name}.{j}", bad)
    elif hasattr(v, "__dict__"):
        for c, x in vars(v).items():
            if c not in ("b", "pl", "flq", "f", "p", "ap") and not (c == "k" and isinstance(x, dict)):
                same(mem, W, x, f"{name}.{c}", bad)


def field(q, n):
    for a in n.split("."):
        q = getattr(q, a)
    return q


CASES = [(dict(MAT=m, GEST=g, MODE=o, DIST=d, SHAPE=s, TUNE=t, QUAL="DEEP", LOOP=lo, VOICES=110, SPREAD=90, GLISS=gl, DENS=60, MORPH=mo, COHE=co,
               DRIFT=60, INST=70))
         for (m, g), o, d, s, t, lo, gl, mo, co in zip(itertools.product(M.MATS, M.GESTS), itertools.cycle(M.MODES), itertools.cycle(M.DISTS),
                                                       itertools.cycle(("SOFT", "LINEAR", "EXP", "CHAOTIC", "LINEAR")), itertools.cycle(M.TUNES),
                                                       itertools.cycle(("OFF", "1/16", "FREE")), itertools.cycle((64, 90, 20)),
                                                       itertools.cycle((0, 80, 127)), itertools.cycle((20, 70, 127)))]

CASES += [dict(MAT=m, GEST="GLISS", MODE="MASS", DIST=d, SHAPE=x, GLISS=g, QUAL="DEEP", VOICES=127, COHE=110)
          for m, d, x, g in zip(M.MATS * 2, M.DISTS * 2, ("SOFT", "EXP") * 4, (100, 100, 100, 100, 10, 10, 10, 10))]

@pytest.mark.parametrize("kw", CASES, ids=lambda k: f"{k['MAT']}-{k['GEST']}-{k['MODE']}-{k['DIST']}-{k['GLISS']}")
def test_the_set_up_is_the_models(kw):
    block, mem, rng = setup_only(), Mem(), np.random.default_rng(3)
    v = V.Voice(M.panel(**kw), 52, 0.9)
    W = TR.Words(AT, END, SIN, RETS)
    for j, x in enumerate(L1.SIN_T):
        mem.put(SIN + 4 * j, bits(float(x)))
    rec = TR.record(v.pl[0])
    base = W.word("players")
    W.at = base + 4 * len(rec) * M.PLAYERS
    put(mem, W, v, "self")
    for j, q in enumerate(v.pl):
        for n, o in rec.items():
            x = field(q, n)
            mem.put(base + 4 * (j * len(rec) + o), int(x) if isinstance(x, int) else bits(float(x)))
    p = Prog("emit")                                        # (made once first: it places every table)
    t = TR.T(F2P.V2(p, W), W, v)
    t.inline(None, t.method(v, "block"), [TR.Obj(v, "self.")], stop=STOP)
    t.g.emit_rts()
    tables = list(W.table_words())
    for b in range(60):
        if b == 40:
            v.gate = False
            mem.put(W.word("self.gate"), 0)
        e, env = F(rng.uniform(0, 1)), F(rng.uniform(0, 1))              # what the passes would have left
        v.E = v.Es = e
        v.env = env
        for name, x in (("self.E", e), ("self.Es", e), ("self.env", env)):
            mem.put(W.word(name), bits(float(x)))
        p = Prog("run", mem=mem)
        g = F2P.V2(p, W)
        t = TR.T(g, W, v)
        for a, w in tables:
            mem.put(a, w)
        t.inline(None, t.method(v, "block"), [TR.Obj(v, "self.")], stop=STOP)
        local = block(v)
        bad = []
        same(mem, W, {k: x for k, x in vars(v).items()} and v, "self", bad)
        for k, x in local.items():
            if isinstance(x, (int, float, np.floating)) and not isinstance(x, bool):
                same(mem, W, x, f"v/block.{k}", bad)
        for j, q in enumerate(v.pl):
            for f, o in rec.items():
                x, a = field(q, f), base + 4 * (j * len(rec) + o)
                if (s32(mem.get(a)) != int(x)) if isinstance(x, int) else (flt(mem.get(a)) != float(F(x))):
                    bad.append((f"player {j} {f}", flt(mem.get(a)), x))
        assert not bad, (b, bad[:8])


def test_all_of_the_set_up_becomes_code():
    """emitted, every branch is walked, those no case above reaches too"""
    v = V.Voice(M.panel(), 52, 0.9)
    W = TR.Words(AT, END, SIN, RETS)
    W.at = W.word("players") + 4 * len(TR.record(v.pl[0])) * M.PLAYERS
    p = Prog("emit")
    t = TR.T(F2P.V2(p, W), W, v)
    t.inline(None, t.method(v, "block"), [TR.Obj(v, "self.")], stop=STOP)
    t.g.emit_rts()
    n = sum(1 for line in p.lines if ";" in line)
    print("the set-up:", n, "instructions,", (W.at - AT) // 4, "words,", sum(len(r) for _, r in W.tables), "of tables")
    assert n < 6000
