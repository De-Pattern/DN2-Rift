"""Instructions a ringing block of an engine by the method that emitted them, from its model (seconds, no emulator).
    PYTHONPATH=src python scripts/engine_prof.py strata [CTRL=V,...] [depth]"""
import collections, importlib, sys
name = sys.argv[1]
sets = dict((a, int(b)) for a, b in (x.split("=") for x in (sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else [])))
depth = int(sys.argv[3]) if len(sys.argv) > 3 else 2
B = importlib.import_module(f"dnfw.{name}.bench"); P = importlib.import_module(f"dnfw.{name}.program"); M = importlib.import_module(f"dnfw.{name}.machines")
cnt, on = collections.Counter(), [False]
FP_ = P.FP_
def who():
    f, names = sys._getframe(2), []
    while f:
        n = f.f_code.co_name
        if f.f_code.co_filename.endswith(f"{name}/program.py") and n != "<lambda>": names.append(n)
        f = f.f_back
    return "/".join(names[::-1][1:1 + depth]) or "?"
was = FP_.FProg.e
def e(self, t, note=""):
    if on[0]: cnt[who()] += 1
    return was(self, t, note)
FP_.FProg.e = e
# the slow memories' accesses of the same block, by method (ENGINE_MEM=1): L2 about 4 cycles each, DDR about 10
import os
slow, Mem = collections.Counter(), FP_.Mem if hasattr(FP_, "Mem") else importlib.import_module("dnfw.perc.dsl").Mem
if os.environ.get("ENGINE_MEM"):
    def tap(fn, k):
        def f(self, a, *v):
            r = "DDR" if (a & 0xFFFFFFFF) >= 0x80000000 else "L2" if (a & 0xFFFFFFFF) >= 0x20000000 else ""
            if on[0] and r: slow[(r, k, who())] += 1
            return fn(self, a, *v)
        return f
    Mem.get, Mem.put = tap(Mem.get, "r"), tap(Mem.put, "w")
d = B.Dsp()
kn = [getattr(M, "DEFAULTS", {}).get(c, 64) if isinstance(getattr(M, "DEFAULTS", None), dict) else 64 for c in M.CONTROLS]
if hasattr(B, "panel_knobs"): kn = list(B.panel_knobs())
if hasattr(M, "INIT"): kn = [M.INIT.get(c, 64) for c in M.CONTROLS]
kn = [sets.get(c, v) for c, v in zip(M.CONTROLS, kn)]
print(dict(zip(M.CONTROLS, kn)))
BL = int(sys.argv[4]) if len(sys.argv) > 4 else 12
for k in range(BL):
    f = B.Frame(); getattr(f, 'dd' if hasattr(f, 'dd') else name)(0, B.knobs_words(kn), 48.0, k == 0)
    on[0] = k == BL - 1
    out = d.block(f, [0])[0]
print(f"{name}: {sum(cnt.values())} instructions, peak {abs(out).max():.4f}")
for w, n in cnt.most_common(28): print(f"  {n:6d} {w}")
for r in ("DDR", "L2"):
    if slow: print(f"  {r}: {sum(n for k, n in slow.items() if k[0] == r)}", [(k[1], k[2], n) for k, n in slow.most_common() if k[0] == r][:12])
