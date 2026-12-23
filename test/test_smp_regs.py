"""The owner's two-day order, item 3 (2026-12-23): the status packet (_tx_out) and the recorder's input meter with their counts
and factors in registers leave the same words as the loops they replace."""

import math
import random
import struct

import pytest

from dnfw.perc import dsl
from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import program as SP


def test_tx_out_writes_the_same_packet(monkeypatch):
    K = SP.LK
    rng = random.Random(3)
    for page in (0x2C0038, 0x2C0838):
        unit = [rng.randrange(0x10000) for _ in range(64)]
        out = []
        for regs in (False, True):
            monkeypatch.setattr(SP, "TX_REGS", regs)
            m = dsl.Mem()
            for k, w in enumerate(unit):
                m.put(SM.LINK_BUF + 4 * k, w)
            m.put(K["pg"], page)
            SP._tx_out(dsl.Prog("run", m), K)
            out.append({a: w for a, w in m.w.items() if a not in (K["u"], K["v"])})
        assert out[0] == out[1]
        assert sum(1 for a in out[1] if page <= a < page + 64 * 32) == 64


@pytest.mark.parametrize("src,chan", [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (7, 1), (7, 2)])
@pytest.mark.parametrize("gain", [None, 0.37, 4.0])
def test_the_recorders_meter_stages_the_same_samples(monkeypatch, src, chan, gain):
    ONE = SM.TYPE_OF["ONESHOT"]
    out = []
    for regs in (False, True):
        monkeypatch.setattr(SP, "REC_REGS", regs)
        rng = random.Random(11)
        h = SL.Harness(0)
        h.defaults()
        h.command(SM.CMD_NOW, src=src, chan=chan, dest=SM.REC_FIRST + 1)
        rows = []
        for b in range(4):
            base = SM.IN_BUF if src == 0 else SM.MAIN_TAP if src == 1 else SM.TRK_BUF + 0x100 * (src - 2)
            top = 1.0 if src < 2 else SM.TRK_GAIN
            for k in range(64):
                x = rng.uniform(-1.3, 1.3) * top if b else (0.0, -0.0, math.inf, 1e-30)[k % 4]
                h.mem.put(base + 4 * k, struct.unpack("<I", struct.pack("<f", x))[0])
            if gain is not None:
                h.mem.put(SM.REC_GAIN, 1)
                h.mem.put(SM.REC_GAIN + 4, struct.unpack("<I", struct.pack("<f", gain))[0])
            p = dsl.Prog("run", h.mem)
            SP.recorder(p, h.L)
            rows.append(([h.mem.get(SM.REC_STAGE + 4 * k) for k in range(32)], h.mem.get(h.L.C["rpk"])))
        ent = h.L.pool + 8 + 16 * (SM.REC_FIRST + 1)
        at = h.mem.get(ent)
        rows.append([h.mem.get(at + 4 * k) for k in range(64)])
        out.append(rows)
    assert out[0] == out[1]
    assert any(any(r[0]) for r in out[1][:4])
