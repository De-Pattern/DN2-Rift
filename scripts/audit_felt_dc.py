"""The Stability Auditor (2026-12-30, report 93): FELT's output keeps a standing offset under a loud bright note (F168).

Past the knee (|e/T| >= 1.5) a stage's step is flat: T c (1 - 4/27 c^2) has slope 0 at c = 1.5 and is held there. While a note keeps every
half-cycle past the knee, a stage moves the same distance up as down wherever it stands, so nothing pulls its mean back: the output's mean is
whatever the note's first edges left. This measures it on the DSP's own program (dnfw.felt.program.run, the words felt.asm runs) and on the
owner's page formula (dnfw.felt.design.felt), and tries a small slope past the knee (LEAK) in the page formula.

    PYTHONPATH=src python3 scripts/audit_felt_dc.py [--json OUT]      (CPython, no emulator; about two minutes)
"""
import sys, json, math, struct
import numpy as np
from dnfw.felt import program as P, design as D
from dnfw.perc.dsl import Mem, bits
S, BUF, AT = 0x100000, 0x110000, 0x120000


def program(x, freq, reso):
    mem, y = Mem(), []
    g = math.tan(math.pi * D.f0_of(freq) / D.FS)
    for b in range(len(x) // 32):
        mem.put(S + 4 * P.G_W, bits(g / (1 + g)))
        mem.put(S + 4 * P.K_W, bits(3.4442 * (reso / 127) ** 2))
        for i in range(32):
            mem.put(BUF + 4 * i, bits(float(x[32 * b + i])))
        P.run(mem, S, BUF, AT)
        y += [struct.unpack("<f", struct.pack("<I", mem.get(BUF + 4 * i)))[0] for i in range(32)]
    return np.array(y)


def page(x, freq, reso, leak=0.0, scale=0.11):
    """dnfw.felt.design.felt with a slope LEAK past the knee (0: the page as it is)"""
    m, k = D.constants(reso)
    T = 0.9 * 1.1 * 2.0 ** (-D.SOFT / 22) * scale
    g = np.tan(np.minimum(np.pi * D.f0_of(freq) * m / D.FS, 1.5))
    G = g / (1 + g)
    d = 1 + k * np.prod(G)
    s, y = [0.0] * 4, np.empty(len(x))
    for n, v in enumerate(x):
        z = 0.0
        for i in range(4):
            z = z * G[i] + s[i] * (1 - G[i])
        u = (v * (1 + k) - k * z) / d
        for i in range(4):
            e = u - s[i]
            c = min(1.5, max(-1.5, e / T))
            e = T * (c * (1 - c * c * 4 / 27) + leak * (e / T - c))
            w = e * G[i]
            u = s[i] + w
            s[i] = u + w
        y[n] = u
    return y


rms = lambda v: float(np.sqrt(np.mean(np.square(v - np.mean(v)))))
db = lambda a, b: 20 * math.log10(max(a, 1e-12) / max(b, 1e-12))
out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
n = 32 * 300
t = np.arange(n) / 48000
rows = []
print("A voice at full level is 0.099 at the filter. Means over 50 ms windows; the note starts at 0 and stops at 100 ms (then silence).")
for shape, f, A, freq, reso in (("saw", 110, 0.099, 100, 64), ("saw", 440, 0.099, 100, 64), ("saw", 440, 0.099, 100, 127), ("saw", 440, 0.05, 100, 64),
                                ("saw", 1760, 0.099, 100, 64), ("saw", 1760, 0.099, 127, 0), ("square", 1760, 0.099, 100, 64),
                                ("sine", 1760, 0.099, 100, 64), ("saw down", 440, 0.099, 100, 64)):
    ph = (t * f) % 1
    x = {"sine": np.sin(2 * np.pi * ph), "saw": 2 * ph - 1, "saw down": 1 - 2 * ph, "square": np.where(ph < 0.5, 1.0, -1.0)}[shape] * A
    x[4800:] = 0
    y = program(x, freq, reso)
    yp = page(x, freq, reso)
    yl = page(x, freq, reso, leak=0.05)
    a, b = slice(2400, 4800), slice(4800, 4800 + 480)
    after = np.nonzero(abs(y[4800:]) > 1e-4)[0]
    row = dict(shape=shape, hz=f, amp=A, freq=freq, reso=reso, mean_in=float(x[a].mean()), mean_program=float(y[a].mean()), ac_program=rms(y[a]),
               mean_page=float(yp[a].mean()), mean_leak=float(yl[a].mean()), ac_leak_db=db(rms(yl[a]), rms(yp[a])),
               leak_differs_db=db(rms(yl[a] - yl[a].mean() - yp[a] + yp[a].mean()), rms(yp[a])),
               after_ms=float((after[-1] + 1) / 48 if len(after) else 0))
    rows.append(row)
    print(f"{shape:8s} {f:5d} Hz at {A:.3f}, FREQ {freq} RESO {reso:3d}: input mean {row['mean_in']:+.4f}; the program's output mean {row['mean_program']:+.4f} "
          f"({100 * row['mean_program'] / A:+.0f}% of the level) beside {row['ac_program']:.4f} rms of sound; the page's {row['mean_page']:+.4f}; "
          f"with a slope of 0.05 past the knee {row['mean_leak']:+.4f}, its sound {row['ac_leak_db']:+.2f} dB, differing at {row['leak_differs_db']:.0f} dB; "
          f"after the note the output is under 0.0001 in {row['after_ms']:.1f} ms", flush=True)
if out:
    json.dump(rows, open(out, "w"), indent=1)
