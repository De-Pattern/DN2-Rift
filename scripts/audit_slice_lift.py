"""A slot sliced on the instrument, by slot: its level against the same slot unsliced (the model, sampler.live.Harness)."""
import math, sys
from dnfw.sampler import machines as SM, live as SL
n = 2400
wave = [0.4 * math.sin(2 * math.pi * 200 * k / 48000) for k in range(n)]
def play(v, cut, name="ONESHOT"):
    h = SL.Harness(0, samples=[wave] * 100, rates=[1.0] * 100, fmts=[0] * 100)
    h.defaults(); h.set(SM.SAMP_REC, v)
    ent = h.L.pool + 8 + 16 * (v - 1)
    if cut:
        h.mem.put(ent + 12, h.mem.get(ent + 12) | 1 << 8 | 1 << 16)
        for w, x in enumerate((0, n, 0)):
            h.mem.put(h.L.pool + SM.SLICE_AREA + 768 * (v - 1) + 4 * w, x)
    out = []
    for b in range(40):
        out += h.block(SM.TYPE_OF[name], 60.0, b == 1)
    return max(map(abs, out))
for name in ("ONESHOT", "GRID"):
    for v in (1, 2, 43, 44, 45, 60, 86, 87, 88, 100):
        a, b = play(v, False, name), play(v, True, name)
        print(name, "SAMP", v, "plain %.4f sliced %.4f ratio %.3f (%.2f dB)" % (a, b, b / a if a else 0, 20 * math.log10(b / a) if a and b else 0), flush=True)
