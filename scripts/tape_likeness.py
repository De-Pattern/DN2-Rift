"""RIFT v0.56 MSTR DRIVE TAPE: the DSP's model (dnfw.sampler.program.pvmix in run mode, the program the DSP runs, so
the DSP equals it bit for bit: the runner's step tape) against the float64 reference (dnfw.sampler.tape.process), on
a stereo float32 file (48 kHz), block by block with the state carried, at the knobs given. Prints, for each knob, the
difference's level under the reference (dB), and writes the model's output when OUT is given.
usage: tape_likeness.py IN.f32 SECONDS KNOB[,KNOB...] [OUTDIR]"""
import math
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from dnfw.perc.dsl import Mem                     # noqa: E402
from dnfw.sampler import live as SL                # noqa: E402
from dnfw.sampler import machines as SM            # noqa: E402
from dnfw.sampler import program as SP             # noqa: E402
from dnfw.sampler import tape as TP                # noqa: E402
from dnfw.waverider import dsp                     # noqa: E402


def fb(x):
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def fv(w):
    return struct.unpack("<f", struct.pack("<I", w))[0]


def model(x, knob):
    L = SL.layout()
    mem = Mem(lambda a: 0)
    sets = dsp.SMP_POOL_DDR + SM.SETS_AREA
    mem.put(sets, SM.SETS_MAGIC)
    mem.put(sets + 4, 1)
    mem.put(sets + 8, 2 | knob << 8)
    out = np.zeros_like(x)
    for b in range(len(x) // 32):
        for c in (0, 1):
            for j in range(32):
                mem.put(SM.MIX_BUF + 4 * (32 * c + j), fb(x[32 * b + j, c]))
        SP.pvmix_run(L, mem)
        for c in (0, 1):
            for j in range(32):
                out[32 * b + j, c] = fv(mem.get(SM.MIX_BUF + 4 * (32 * c + j)))
    return out


def main():
    x = np.fromfile(sys.argv[1], "<f4").reshape(-1, 2).astype(np.float64)
    x = x[: int(float(sys.argv[2]) * 48000) // 32 * 32]
    x = x.astype(np.float32).astype(np.float64)
    for k in (int(v) for v in sys.argv[3].split(",")):
        m = model(x, k)
        r = TP.process(x, k)
        d = 20 * math.log10(max(1e-30, math.sqrt(np.mean((m - r) ** 2)) / math.sqrt(np.mean(r ** 2))))
        print(f"knob {k}: the model {d:.1f} dB from the reference; peak {20 * math.log10(np.abs(m).max()):.2f} dBFS",
              flush=True)
        if len(sys.argv) > 4:
            m.astype("<f4").tofile(f"{sys.argv[4]}/tape_model_k{k}.f32")


if __name__ == "__main__":
    main()
