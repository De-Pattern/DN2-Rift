"""SILT 2's DSP kernels equal live.py's float32 voice bit for bit."""
import numpy as np
import pytest

from dnfw.perc.dsl import Mem, Prog, bits
from dnfw.silt2 import live as V
from dnfw.silt2 import model as M
from dnfw.silt2 import program as SP

F = np.float32
WORDS, LINE, US = 0x1000, 0x2000, 0x8000
SS = US + 8 * M.SUB


class Count(Prog):
    n = 0

    def e(self, text, note=""):
        self.n += 1
        super().e(text, note)


@pytest.mark.parametrize("rub", [True, False])
@pytest.mark.parametrize("freq", [47.0, 110.3, 1300.0])
def test_a_players_line_is_the_models(rub, freq):
    rng = np.random.default_rng(7)
    A, q, mem = V.Dsp, M.Line(M.PLINE, V.Dsp.flq), Mem()
    q.c, q.g, q.nap, q.drain = F(0.62), F(-0.996), 0, True
    for i in range(-1, M.PLINE):
        mem.put(LINE + 4 * i, 0)
    bow = dict(tq=F(0.17), att=F(0.0036), slope=F(3.1), offset=F(0.75), scn=F(0.02), touch=F(60.0))
    n = blocks = 0
    for b in range(400):
        d = F(min(M.FS / freq, M.PLINE - 4.0) * (1.0 + 0.01 * np.sin(b / 9)))
        q.length(d)
        quiet = 150 <= b < 380                              # let it die, then strike again: the flushes
        if b == 150:
            bow["tq"], q.g = F(0.0), F(0.3)
        u = [F(0.0) if quiet else F(v) for v in rng.uniform(-0.3, 0.3, M.SUB)]
        z = [F(0.0) if quiet else F(v) for v in rng.uniform(-1, 1, M.SUB)]
        s = [F(v) for v in rng.uniform(-1, 1, M.SUB)]
        words = dict(d=q.d, dd=q.dd, c=q.c, g=q.g, dx=q.dx, dy=q.dy, lp=q.lp, bow=q.bow, **bow)
        for k, i in SP.Q_.items():
            v = {"w": q.w, "n": M.PLINE, "base": LINE, "db": 0, "on": 0, "left": 0}.get(k)
            mem.put(WORDS + 4 * i, v if v is not None else bits(float(words[k])))
        for j in range(M.SUB):
            mem.put(US + 4 * j, bits(float(u[j])))
            mem.put(US + 4 * (M.SUB + j), bits(float(z[j])))
            mem.put(SS + 4 * j, bits(float(s[j])))
        p = Count("run", mem=mem)
        for ireg, a in ((1, US), (3, WORDS)):
            p.iconst(0, a)
            p.seti(ireg, 0)
        SP.player(p, rub)
        M.player(A, q, u, z, s, tuple(bow[k] for k in ("tq", "att", "slope", "offset", "scn", "touch")) if rub else None)
        assert [mem.get(SS + 4 * j) for j in range(M.SUB)] == [bits(float(v)) for v in s], b
        for k in ("d", "dx", "dy", "lp") + (("bow",) if rub else ()):
            assert mem.get(WORDS + 4 * SP.Q_[k]) == bits(float(getattr(q, k))), (b, k)
        assert mem.get(WORDS + 4 * SP.Q_["w"]) == q.w
        assert [mem.get(LINE + 4 * j) for j in range(M.PLINE)] == [bits(float(v)) for v in q.b], b
        n, blocks = n + p.n, blocks + 1
    print(f"player rub={rub}: {n / blocks:.0f} instructions a block, {n / blocks / M.SUB:.1f} a sample")
