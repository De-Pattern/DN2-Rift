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
