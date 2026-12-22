"""FASCIA 2's block kernels equal the sample-by-sample float32 modes bit for bit, at the cost the design counts on."""
import numpy as np
import pytest

from dnfw.fascia2 import live as L
from dnfw.fascia2 import program as FP
from dnfw.perc.dsl import Mem, Prog, bits, flt

F = np.float32
SUMS, MODES, XS = 0x1000, 0x2000, 0x3000


def reference(modes, xs):
    """as live.Modes.tick, the bounds once a block"""
    out = []
    for x in xs:
        acc = F(0.0)
        for m in modes:
            y = F(F(m["a1"] * m["y1"]) - F(m["a2"] * m["y2"]))
            if x is not None:
                y = F(y + F(m["b"] * x))
            m["y2"], m["y1"] = m["y1"], y
            acc = F(acc + y)
        out.append(acc)
    for m in modes:
        m["y1"], m["y2"] = L.fl(L.sat(m["y1"])), L.fl(L.sat(m["y2"]))
    return out


class Count(Prog):
    n = 0

    def e(self, text, note=""):
        self.n += 1
        super().e(text, note)


@pytest.mark.parametrize("kernel,limit", [("mode_ring", 6.5), ("mode_drive", 9.5)])
def test_kernel_is_the_model_bit_for_bit(kernel, limit):
    rng = np.random.default_rng(3)
    drive = kernel == "mode_drive"
    modes = []
    for i in range(12):
        a1, a2, b = L.mode_coefs(220.0 * (1 + 1.7 * i), 0.4 + i, 0.5 / (i + 1))
        modes.append(dict(a1=F(a1), a2=F(a2), b=F(b), y1=F(rng.uniform(-1, 1)), y2=F(rng.uniform(-1, 1))))
    modes[3]["y1"] = modes[3]["y2"] = F(3e-11)             # one that has died: flushed
    mem = Mem()
    for i, m in enumerate(modes):
        for j, w in enumerate(("a1", "a2", "b", "y1", "y2")):
            mem.put(MODES + 4 * (FP.MODE_WORDS * i + j), bits(float(m[w])))
    for _ in range(40):
        xs = [F(v) for v in rng.uniform(-1, 1, L.BLOCK)] if drive else [None] * L.BLOCK
        for j in range(L.BLOCK):
            mem.put(SUMS + 4 * j, 0)
            if drive:
                mem.put(XS + 4 * j, bits(float(xs[j])))
        p = Count("run", mem=mem)
        for i in range(len(modes)):
            for ireg, at in ((1, SUMS), (2, SUMS), (3, MODES + 4 * FP.MODE_WORDS * i), (4, XS)):
                p.iconst(0, at)
                p.seti(ireg, 0)
            getattr(FP, kernel)(p)
        want = reference(modes, xs)
        assert [mem.get(SUMS + 4 * j) for j in range(L.BLOCK)] == [bits(float(v)) for v in want]
        for i, m in enumerate(modes):
            assert flt(mem.get(MODES + 4 * (FP.MODE_WORDS * i + 3))) == m["y1"]
            assert flt(mem.get(MODES + 4 * (FP.MODE_WORDS * i + 4))) == m["y2"]
    each = p.n / len(modes) / L.BLOCK
    print(f"{kernel}: {each:.2f} instructions a mode-sample, {p.n} for 12 modes a block")
    assert each < limit


@pytest.mark.parametrize("bow", [True, False])
def test_every_sample_kernel_is_the_model(bow):
    n = 12
    rng = np.random.default_rng(5)
    m = L.Modes([220.0 * (1 + 1.7 * i) for i in range(n)], [0.4 + i for i in range(n)], [0.5 / (i + 1) for i in range(n)])
    mem, C, S = Mem(), 0x1000, 0x2000
    at = C
    for i in range(n):
        a1, a2, b = m.c[i]
        for v in (a1, m.bow_g[i], a2, m.phi[i]) if bow else (a1, b, a2):
            mem.put(at, bits(float(v)))
            at += 4
    for i in range(2 * n):
        mem.put(S + 4 * i, 0)
    total = 0
    for _ in range(300):
        x = F(rng.uniform(-1, 1))
        d = F(x - m.x2) if bow else x
        p = Count("run", mem=mem)
        for ireg, a in ((1, C), (2, S - 4), (4, S)):
            p.iconst(0, a)
            p.seti(ireg, 0)
        p.fconst(7, float(d))
        FP.sample_modes(p, n, bow)
        total += p.n
        want = m.tick_bow(x) if bow else m.tick(x)
        assert p.r[9] == bits(float(want))
        if bow:
            assert p.r[10] == bits(float(m.vel))
        assert [mem.get(S + 8 * i + 4) for i in range(n)] == [bits(float(v)) for v in m.y1]
        assert [mem.get(S + 8 * i) for i in range(n)] == [bits(float(v)) for v in m.y2]
    each = total / 300 / n
    print(f"sample_modes bow={bow}: {each:.1f} instructions a mode-sample, {total / 300 * L.BLOCK:.0f} for 12 modes a block")
    assert each < (12 if bow else 10)
