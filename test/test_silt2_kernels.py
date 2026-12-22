"""SILT 2's DSP kernels equal live.py's float32 voice bit for bit."""
import numpy as np
import pytest

from dnfw.perc.dsl import Mem, Prog, bits, flt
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
        q.dp = F(0.99995) if b < 75 or b > 385 else F(0.995)    # (MASS-8's, and the others')
        if b == 150:
            bow["tq"], q.g = F(0.0), F(0.3)
        u = [F(0.0) if quiet else F(v) for v in rng.uniform(-0.3, 0.3, M.SUB)]
        z = [F(0.0) if quiet else F(v) for v in rng.uniform(-1, 1, M.SUB)]
        s = [F(v) for v in rng.uniform(-1, 1, M.SUB)]
        words = dict(d=q.d, dd=q.dd, c=q.c, g=q.g, dx=q.dx, dy=q.dy, lp=q.lp, bow=q.bow, dp=q.dp, **bow)
        for k, i in SP.Q_.items():
            if k not in words and k not in ('w', 'n', 'base', 'db', 'on', 'left'):
                continue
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
        M.player(A, q, u, z, s, rub, *(bow[k] for k in ("tq", "att", "slope", "offset", "scn", "touch")))
        assert [mem.get(SS + 4 * j) for j in range(M.SUB)] == [bits(float(v)) for v in s], b
        for k in ("d", "dx", "dy", "lp") + (("bow",) if rub else ()):
            assert mem.get(WORDS + 4 * SP.Q_[k]) == bits(float(getattr(q, k))), (b, k)
        assert mem.get(WORDS + 4 * SP.Q_["w"]) == q.w
        assert [mem.get(LINE + 4 * j) for j in range(M.PLINE)] == [bits(float(v)) for v in q.b], b
        n, blocks = n + p.n, blocks + 1
    print(f"player rub={rub}: {n / blocks:.0f} instructions a block, {n / blocks / M.SUB:.1f} a sample")


@pytest.mark.parametrize("bod,wet", [(0.0104, 0.57), (0.0, 0.57), (0.0104, 0.0)])
def test_the_voices_end_is_the_models(bod, wet):
    rng = np.random.default_rng(11)
    A, mem = V.Dsp, Mem()
    Y, B, X = 0x3000, 0x3100, 0x3200

    class S:
        dx = dy = f1 = f2 = amp = env = lvl = F(0.0)
        gate, body = True, [M.Mode(F(0.0), F(0.0)) for _ in range(3)]
    bc = [(*A.rot(F(0.9991), F(x / M.FS)), F(w)) for x, w in ((290.0, 1.0), (470.0, 0.7), (1150.0, 0.45))]
    for m, (m.cr, m.ci, m.w) in zip(S.body, bc):
        m.re = m.im = F(0.0)
    bod, wet, dry, gain, fa = F(bod), F(wet), F(0.81), F(0.74), None
    n = 0
    for b in range(300):
        S.gate = b < 120
        fg = F(0.02 + 0.9 * (b % 7) / 7)
        fa = A.recip(1.0 + fg * (fg + 1.0 / 3.0))
        loud = 0.0 if 150 <= b < 290 else 1.5
        ys, xs = ([F(v) for v in rng.uniform(-loud, loud, M.SUB)] for _ in range(2))
        amp = A.flq(S.amp)
        da = ((1.0 - amp) * M.AMP_ON if S.gate else -amp * M.AMP_OFF) * (1.0 / M.SUB)
        w = dict(dx=S.dx, dy=S.dy, f1=S.f1, f2=S.f2, amp=amp, da=da, fg=fg, fa=fa, dry=dry, wet=wet, gain=gain, pk=0, ex=0)
        for k, i in SP.O_.items():
            mem.put(WORDS + 4 * i, bits(float(w[k])))
        for j in range(M.SUB):
            mem.put(Y + 4 * j, bits(float(ys[j])))
            mem.put(X + 4 * j, bits(float(xs[j])))
        p = Count("run", mem=mem)

        def go(kernel, *a, i2=None):
            for ireg, at in ((1, Y), (3, WORDS)) + (((2, i2),) if i2 else ()):
                p.iconst(0, at)
                p.seti(ireg, 0)
            kernel(p, *a)
        kept = []
        go(SP.drain)
        if bod:
            for ireg, at in ((1, B), (2, Y)):
                p.iconst(0, at)
                p.seti(ireg, 0)
            p.fconst(0, float(bod))
            SP.scaled(p)
            for (cr, ci, g), m in zip(bc, S.body):
                def one_mode(p):
                    for r, x in ((0, m.re), (1, m.im), (4, cr), (5, ci), (6, g)):
                        p.fconst(r, float(x))
                    SP.mode(p)
                go(one_mode, i2=B)
                kept.append((p.F(0), p.F(1)))
        if wet:
            go(SP.form)
        go(SP.ceiling, i2=X)
        M.output(A, S, ys, xs, [F(0.0)] * M.SUB, bod, fg, fa, dry, wet, gain)
        assert [mem.get(Y + 4 * j) for j in range(M.SUB)] == [bits(float(v)) for v in ys], b
        assert not bod or kept == [(float(m.re), float(m.im)) for m in S.body], b
        state = dict(dx=S.dx, dy=S.dy, f1=S.f1, f2=S.f2, amp=S.amp)
        for k, v in state.items():
            assert mem.get(WORDS + 4 * SP.O_[k]) == bits(float(v)), (b, k)
        n += p.n
    print(f"the voice's end, body {float(bod) > 0}, FORM {float(wet) > 0}: {n / 300:.0f} instructions a block")


@pytest.mark.parametrize("mat,rub,nap,freq", [("FIBER", True, 0, 49.0), ("FIBER", True, 1, 700.0), ("SKIN", True, 2, 60.0), ("SKIN", False, 2, 900.0),
                                              ("FLUID", True, 2, 220.0), ("FLUID", False, 2, 220.0)])
def test_the_primarys_line_is_the_models(mat, rub, nap, freq):
    rng = np.random.default_rng(19)
    A, L, mem = V.Dsp, M.Line(M.LINE, V.Dsp.flq), Mem()
    U = 0x8000
    L.c, L.g, L.k, L.nap, L.drain = F(0.7), F(0.99), F(-0.4), nap, mat != "FIBER"
    for i in range(-1, M.LINE):
        mem.put(LINE + 4 * i, 0)
    w = dict(tq=F(0.17), att=F(0.0036), slope=F(3.1), offset=F(0.75), scn=F(0.02), touch=F(60.0), rough=F(0.3), nl=F(1.7), nli=F(0.61),
             force=F(3.1))
    n = 0
    for b in range(400):
        d = F(min(M.FS / freq, M.LINE - 4.0) * (1.0 + 0.01 * np.sin(b / 9)))
        L.length(d)
        quiet = 150 <= b < 380
        if b == 150:
            w["tq"], L.g = F(0.0), F(0.3)
        u, z, g = ([F(0.0) if quiet else F(v) for v in rng.uniform(-a, a, M.SUB)] for a in (0.3, 1.0, 1.4))
        tap = max(1, int(d * (0.2 if b % 2 else 0.95)))        # (0.95: the bow writes what the next samples read)
        words = dict(d=L.d, dd=L.dd, c=L.c, g=L.g, dx=L.dx, dy=L.dy, lp=L.lp, bow=L.bow, k=L.k, x0=L.ap[0], y0=L.ap[1], x1=L.ap[2],
                     y1=L.ap[3], **w)
        for k, v in words.items():
            mem.put(WORDS + 4 * SP.Q_[k], bits(float(v)))
        for k, v in dict(w=L.w, n=M.LINE, base=LINE, tap=tap).items():
            mem.put(WORDS + 4 * SP.Q_[k], v)
        for at, xs in ((SP.U_, u), (SP.Z_, z), (SP.G_, g)):
            for j in range(M.SUB):
                mem.put(U + 4 * (at + j), bits(float(xs[j])))
        p = Count("run", mem=mem)
        for ireg, a in ((1, U), (3, WORDS)):
            p.iconst(0, a)
            p.seti(ireg, 0)
        y, x = [F(0.0)] * M.SUB, [F(0.0)] * M.SUB
        if mat == "FIBER":
            SP.string(p, nap)
            M.string(A, L, u, z, g, y, x, tap, *(w[k] for k in ("tq", "att", "slope", "offset", "scn", "touch", "rough")))
        else:
            SP.elastic(p, mat == "SKIN", rub)
            M.elastic(A, L, u, z, y, x, rub, mat == "SKIN", *(w[k] for k in ("tq", "att", "slope", "offset", "scn", "force", "nl", "nli")))
        for at, xs in ((SP.Y_, y), (SP.X_, x)):
            assert [flt(mem.get(U + 4 * (at + j))) for j in range(M.SUB)] == [float(v) for v in xs], (b, at)
        for k, v in dict(d=L.d, lp=L.lp, dx=L.dx, dy=L.dy, x0=L.ap[0], y0=L.ap[1], x1=L.ap[2], y1=L.ap[3], bow=L.bow).items():
            assert flt(mem.get(WORDS + 4 * SP.Q_[k])) == float(v), (b, k)
        assert [flt(mem.get(LINE + 4 * j)) for j in range(M.LINE)] == [float(v) for v in L.b], b
        n += p.n
    print(f"{mat} rub={rub} nap={nap}: {n / 400:.0f} instructions a block")


def test_the_small_passes_are_the_models():
    rng = np.random.default_rng(23)
    A, I1, I2, cost = V.Dsp, 0x3000, 0x3100, {}

    def go(name, kernel, regs, y=None, x=None, ints=()):
        """-> the registers after and the block at I1"""
        mem = Mem()
        for at, b in ((I1, y), (I2, x)):
            for j in range(M.SUB):
                mem.put(at + 4 * j, bits(float(b[j])) if b is not None else 0)
        p = Count("run", mem=mem)
        for i, at in ((1, I1), (2, I2)):
            p.iconst(0, at)
            p.seti(i, 0)
        for r, v in regs.items():
            p.iconst(r, v) if r in ints else p.fconst(r, float(v))
        kernel(p)
        cost[name] = p.n
        return p, [mem.get(I1 + 4 * j) for j in range(M.SUB)]
    fb = lambda xs: [bits(float(v)) for v in xs]
    r = M.Rng(0x2545F491, F)
    s = r.s
    for _ in range(4):
        p, got = go("noise", SP.noise, {0: s}, ints=(0,))
        assert got == fb([r.bi() for _ in range(M.SUB)]) and p.r[0] == r.s
        s = r.s
    for b in range(60):
        y, z = ([F(v) for v in rng.uniform(-1, 1, M.SUB)] for _ in range(2))
        if b > 40:
            y, z = [F(0.0)] * M.SUB, [F(0.0)] * M.SUB
        q = list(y)
        n0, inv, g = F(rng.integers(-60, 60) + 0.5), F(1.0 / rng.integers(4, 200)), F(rng.uniform(0, 1))
        _, got = go("arch", SP.arch, {0: n0 * inv, 1: inv, 2: 4.0 * g}, y)
        M.arch(A, q, n0, inv, g)
        assert got == fb(q), b
        q, w, d = list(y), F(0.61), F(0.55)
        _, got = go("mix", SP.mix, {0: d, 1: w}, y, z)
        M.mix(q, z, w, d)
        assert got == fb(q), b
        for dry in (True, False):
            hp, q = F(rng.uniform(-1, 1)) if b < 50 else F(1e-12), list(y)
            p, got = go(f"hiss {dry}", lambda p: SP.hiss(p, dry), {0: hp, 1: F(0.25), 2: g}, y, z)
            hp = M.hiss(A, hp, F(0.25), g, dry, z, q)
            assert got == fb(q) and p.F(0) == float(hp), b
        a, c, q = F(rng.uniform(-1, 1)), F(rng.uniform(-1, 1)), list(y)
        p, got = go("bridge", SP.bridge, {0: a, 1: c, 2: F(0.93)}, y)
        h = M.bridge(A, a, c, F(0.93), q)
        assert got == fb(q) and (p.F(0), p.F(1)) == tuple(map(float, h)), b
        q = list(y)
        p, got = go("opened", SP.opened, {0: a, 1: c, 2: F(0.6), 4: F(0.4), 5: F(0.01)}, y, z)
        h = M.opened(A, a, c, F(0.6), F(0.4), F(0.01), z, q)
        assert got == fb(q) and (p.F(0), p.F(1), p.F(6)) == tuple(map(float, h)), b
    print("small passes, instructions a block:", cost)


def test_the_chance_passes_are_the_models():
    rng = np.random.default_rng(29)
    A, I1, I2, I3 = V.Dsp, 0x3000, 0x3100, 0x3300
    fb = lambda xs: [bits(float(v)) for v in xs]
    cost = {}

    def go(name, kernel, regs, y, x, x2, words=()):
        mem = Mem()
        for at, b in ((I1, y), (I2, x), (I2 + 4 * M.SUB, x2), (I3, words)):
            for j, v in enumerate(b):
                mem.put(at + 4 * j, bits(float(v)))
        p = Count("run", mem=mem)
        for i, at in ((1, I1), (2, I2), (3, I3)):
            p.iconst(0, at)
            p.seti(i, 0)
        for r, v in regs.items():
            p.iconst(r, v) if isinstance(v, int) else p.fconst(r, float(v))
        kernel(p)
        cost[name] = max(p.n, cost.get(name, 0))
        return p, [mem.get(I1 + 4 * j) for j in range(M.SUB)]
    grains = events = 0
    for b in range(80):
        r = M.Rng(int(rng.integers(1, 1 << 32)), F)
        y, z = ([F(v) for v in rng.uniform(-1, 1, M.SUB)] for _ in range(2))
        g, n, cnt = [0.0] * M.SUB, int(rng.integers(2, 60)), int(rng.integers(0, 40))
        p, got = go("steps", SP.steps, {0: F(0.3), 1: cnt, 2: n}, y, z, ())
        h, c = M.steps(F(0.3), cnt, n, z, g)
        assert got == fb(g) and (p.F(0), p.r[1]) == (float(h), c), b
        chance, x, s = F(rng.uniform(0, 1) ** 3 * 1.3), [0.0] * M.SUB, r.s
        p, got = go("strew", SP.strew, {0: s, 1: chance, 2: F(0.02)}, y, y, z)
        k = M.strew(r, y, z, x, chance, F(0.02))
        assert got == fb(x) and (p.r[0], p.r[6]) == (r.s, k), b
        s, q, w = r.s, list(y), [chance, F(0.4), F(0.9991), F(0.18), F(0.05)]
        lv, sl = (F(rng.uniform(0, 1.5)), F(rng.uniform(-1, 1))) if b % 4 else (F(1e-12), F(1e-12))
        p, got = go("cloud", SP.cloud, {0: s, 1: lv, 2: sl}, y, z, (), w)
        h = M.cloud(A, r, lv, sl, z, q, *w)
        assert got == fb(q) and p.r[0] == r.s and (p.F(1), p.F(2)) == tuple(map(float, h)), b
        grains, events = grains + k, events + (chance > 0.1)
    assert grains > 100 and events > 10
    print("chance passes, instructions a block at most:", cost)
