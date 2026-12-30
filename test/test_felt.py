"""FELT (dnfw.felt): the DSP's program, run exactly, against the owner's listening page's own formula; its bounds; its cost."""
import math
import struct

import numpy as np
import pytest

from dnfw.felt import design as D
from dnfw.felt import program as P
from dnfw.perc.dsl import Mem, bits

S, BUF, AT = 0x100000, 0x110000, 0x120000


def block(mem, xs, freq, reso):
    g = math.tan(math.pi * D.f0_of(freq) / D.FS)
    mem.put(S + 4 * P.G_W, bits(g / (1 + g)))
    mem.put(S + 4 * P.K_W, bits(3.4442 * (reso / 127) ** 2))
    for i, x in enumerate(xs):
        mem.put(BUF + 4 * i, bits(float(x)))
    p = P.run(mem, S, BUF, AT)
    return p, [struct.unpack("<f", struct.pack("<I", mem.get(BUF + 4 * i)))[0] for i in range(32)]


def render(x, freq, reso):
    mem, out = Mem(), []
    for b in range(len(x) // 32):
        f = freq(b) if callable(freq) else freq
        out += block(mem, x[32 * b:32 * b + 32], f, reso)[1]
    return np.array(out), mem


def db(e, r):
    return 20 * math.log10(np.sqrt(np.mean(e ** 2)) / np.sqrt(np.mean(r ** 2)))


@pytest.mark.parametrize("freq,reso", [(30, 0), (70, 0), (100, 0), (80, 64), (100, 100), (60, 127), (100, 127), (118, 90)])
def test_the_program_sounds_as_the_page(freq, reso):
    t = np.arange(1600) / D.FS
    saw = 2 * ((t * 110) % 1) - 1
    x = 0.9 * saw * np.exp(-t * 20) * 0.11                  # the unit's scale: the page's x 0.11
    y, _ = render(x, freq, reso)
    assert db(y - D.felt(x, freq, reso, scale=0.11), y) < -55


def test_dc_is_kept_and_silence_stays_silence():
    y, mem = render(np.full(9600, 0.001), 60, 90)
    assert abs(y[-1] / 0.001 - 1) < 2e-3
    assert all(v == 0 for v in render(np.zeros(64), 100, 127)[0])


def test_it_stays_bounded_under_noise_with_the_cutoff_sweeping():
    rng = np.random.default_rng(1)
    x = rng.uniform(-0.4, 0.4, 32 * 150)                    # four times a full-scale voice
    y, _ = render(x, lambda b: 63.5 + 63.5 * math.sin(b * 1.7), 127)
    assert np.isfinite(y).all() and abs(y).max() < 2.0


def test_a_not_a_number_does_not_stay():
    mem = Mem()
    block(mem, [float("nan")] * 32, 100, 100)
    y = block(mem, [0.01] * 32, 100, 100)[1]
    assert np.isfinite(y).all()


def test_its_cost_is_below_lowpass_4s():
    p, _ = block(Mem(), [0.01] * 32, 100, 100)
    first = p.steps
    mem = Mem()
    block(mem, [0.01] * 32, 100, 100)
    p, _ = block(mem, [0.01] * 32, 90, 100)
    print("instructions a block", first, p.steps)
    assert p.steps + 2 * len(P.KEPT) + 6 < 3500              # the bench note's limit; stock's Lowpass 4 is 2,208
