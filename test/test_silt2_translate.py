"""SILT 2's set-up code is model.py's own source (silt2/translate.py): run, it gives live.py's words bit for bit."""
import functools
import itertools

import numpy as np
import pytest

from dnfw.fascia import live as L1
from dnfw.perc.dsl import Mem, Prog, bits, flt, s32
from dnfw.silt2 import live as V
from dnfw.silt2 import model as M
from dnfw.silt2 import program as SP
from dnfw.silt2 import translate as TR

F = np.float32
SIN, AT, END, RETS = 0x100000, 0x1000, 0x9000, 0x200000
LINES, PLAYERS = 0x300000, 0x400000


class Count(Prog):
    n = 0

    def e(self, text, note=""):
        self.n += 1
        super().e(text, note)


@functools.lru_cache(None)
def pool():
    return TR.share(V.Voice(M.panel(), 52, 0.9))


def words(v):
    W = TR.Words(AT, END, SIN, RETS, pool())
    return W, TR.record(v.pl[0]), PLAYERS


def whole(p, W, v, note=False):
    t = TR.T(TR.Gen(p, W), W, v)
    if note:
        TR.start(t, v, t.at("note"), t.at("vel"))
    else:
        t.inline(None, t.method(v, "block"), [TR.Obj(v, "self.")])
    if not p.run:
        t.g.emit_rts()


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
            if c not in ("b", "pl", "flq", "f", "k", "p", "blocks") or (c == "k" and isinstance(v, M.Line)) or (c in "kp" and isinstance(v, M.Voice)):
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
            if c in ("a", "v") and isinstance(v, M.Line):          # Line.read's results: Python's alone
                continue
            if c not in ("b", "pl", "flq", "f", "p", "blocks") and not (c == "k" and isinstance(x, dict)):
                same(mem, W, x, f"{name}.{c}", bad)


def field(q, n):
    for a in n.split("."):
        q = getattr(q, a)
    return q


CASES = [(dict(MAT=m, GEST=g, MODE=o, DIST=d, SHAPE=s, TUNE=t, QUAL="DEEP", LOOP=lo, VOICES=110, SPREAD=90, GLISS=gl, DENS=60, MORPH=mo, COHE=co,
               DRIFT=60, INST=70, CENT=[0.0, 350.0, -1200.0][gl % 3]))
         for (m, g), o, d, s, t, lo, gl, mo, co in zip(itertools.product(M.MATS, M.GESTS), itertools.cycle(M.MODES), itertools.cycle(M.DISTS),
                                                       itertools.cycle(("SOFT", "LINEAR", "EXP", "CHAOTIC", "LINEAR")), itertools.cycle(M.TUNES),
                                                       itertools.cycle(("OFF", "1/16", "FREE")), itertools.cycle((64, 90, 20)),
                                                       itertools.cycle((0, 80, 127)), itertools.cycle((20, 70, 127)))]

CASES += [dict(MAT=m, GEST="GLISS", MODE="MASS", DIST=d, SHAPE=x, GLISS=g, QUAL="DEEP", VOICES=127, COHE=110)
          for m, d, x, g in zip(M.MATS * 2, M.DISTS * 2, ("SOFT", "EXP") * 4, (100, 100, 100, 100, 10, 10, 10, 10))]

@pytest.mark.parametrize("kw", CASES, ids=lambda k: f"{k['MAT']}-{k['GEST']}-{k['MODE']}-{k['DIST']}-{k['GLISS']}")
def test_the_voice_is_the_models(kw):
    mem = Mem()
    v = V.Voice(M.panel(**kw), 52, 0.9)
    W, rec, base = words(v)
    for note in (True, False):
        whole(Prog("emit"), W, v, note)                     # (made once first: it places every word and table)
    top = W.at
    tables = {a: w for a, w in W.table_words()}
    knobs = {a for n, a in W.C.items() if n.startswith(("self.k.", "self.p."))}

    def spoil(first):                                       # what a voice does not keep, and at its start all but its knobs, is anything
        for a in range(first, top, 4):
            if a not in tables and a not in knobs and a != W.players:
                mem.put(a, 0x7FC00000 | a)
    spoil(W.state)
    for a in range(TR.stride(rec) * M.PLAYERS):
        mem.put(base + 4 * a, 0x7FC00000 | a)
    mem.put(W.players, base)
    for a, w in tables.items():
        mem.put(a, w)
    for j, x in enumerate(L1.SIN_T):
        mem.put(SIN + 4 * j, bits(float(x)))
    put(mem, W, v.k, "self.k")
    put(mem, W, v.p, "self.p")
    put(mem, W, F(v.bpm), "self.bpm")
    mem.put(W.word("self.rng.s"), 0x2545F491)
    mem.put(W.word("note"), bits(52.0))
    mem.put(W.word("vel"), bits(0.9))
    p = Count("run", mem=mem)
    whole(p, W, v, True)
    struck = p.n
    mem.put(W.word("self.bpm"), bits(120.0))
    lines = [(v.line, W.line, LINES)] + [(q, base + 4 * TR.stride(rec) * j, LINES + 0x4000 * (j + 1)) for j, q in enumerate(v.pl)]
    for q, at, buf in lines:                                # where each line lies
        mem.put(at + 4 * SP.Q_["n"], q.n)
        mem.put(at + 4 * SP.Q_["base"], buf)
        for i in range(-1, q.n):
            mem.put(buf + 4 * i, 0)
    bad = []
    same(mem, W, v, "self", bad)
    assert not bad, ("the note", bad[:8])
    most = 0
    for b in range(90):
        if b == 60:
            v.gate = False
            mem.put(W.word("self.gate"), 0)
        spoil(W.state + 4 * TR.STATE)
        p = Count("run", mem=mem)
        whole(p, W, v)
        assert W.at == top
        most = max(most, p.n)
        out, bad = v.block(), []
        same(mem, W, v, "self", bad)
        for j, x in enumerate(out):
            if flt(mem.get(W.blocks + 4 * (3 * M.SUB + j))) != float(x):
                bad.append((f"sample {j}", flt(mem.get(W.blocks + 4 * (3 * M.SUB + j))), float(x)))
                break
        for j, q in enumerate(v.pl):
            for f, o in rec.items():
                x, a = field(q, f), base + 4 * (j * TR.stride(rec) + o)
                if (s32(mem.get(a)) != int(x)) if isinstance(x, int) else (flt(mem.get(a)) != float(F(x))):
                    bad.append((f"player {j} {f}", flt(mem.get(a)), x))
        assert not bad, (b, bad[:8])
    print(kw["MAT"], kw["GEST"], kw["MODE"], "players", v.np, "note-on", struck, "worst block", most, "instructions")


def test_all_of_the_voice_becomes_code():
    """emitted, every branch is walked, those no case above reaches too"""
    v = V.Voice(M.panel(), 52, 0.9)
    W, _, _ = words(v)
    p = Prog("emit")
    whole(p, W, v)
    n = sum(1 for line in p.lines if ";" in line)
    q = Prog("emit")
    whole(q, W, v, True)
    print("note-on:", sum(1 for line in q.lines if ";" in line), "instructions; kept:", (W.sat - W.state) // 4, "words; scratch:", (W.at - W.state) // 4 - TR.STATE)
    print("the voice:", n, "instructions,", (W.at - AT) // 4, "words,", sum(len(r) for _, r in W.tables), "of tables")
    assert n < 6800                                         # (it must not grow; the target, 15,000 bytes, is about 3,000: DESIGN.md)
