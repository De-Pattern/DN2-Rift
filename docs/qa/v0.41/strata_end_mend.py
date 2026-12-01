"""REVIEW-v0.41, second pass, 2-S1's mend tried in the model only: the end taken once every partial has been born
and is past its attack (t > sprd + atk) in place of t > 0; with argument "ia", also ia = 0 while the loudest target
is under END_LEVEL (the first run without it: DETH 0, SPRD 127, COHE 64 is not finite between two births). A copy of strata/live.py is patched in memory (the
tree is not touched). For each panel: when the voice ends, whether any sound was still to come (rule off), and
whether every block is finite. Run: PYTHONPATH=src python3 this."""
import importlib.util, pathlib, sys, warnings
import numpy as np
import dnfw.strata.live as T0
warnings.simplefilter("ignore")
src = pathlib.Path(T0.__file__).read_text()
OLD = "if not held and self.t > F(0.0) and amax < END_LEVEL:"
assert src.count(OLD) == 1
spec = importlib.util.spec_from_loader("dnfw.strata.live_mend", loader=None, origin=T0.__file__)
T = importlib.util.module_from_spec(spec)
T.__package__ = "dnfw.strata"
T.__file__ = T0.__file__
sys.modules["dnfw.strata.live_mend"] = T
new = src.replace(OLD, "if not held and self.t > F(sprd + atk) and amax < END_LEVEL:")
OLD2 = "ia = recip(amax) if amax > F(0.0) else F(0.0)"
assert src.count(OLD2) == 1
if "ia" in sys.argv[1:]:
    new = new.replace(OLD2, "ia = recip(amax) if amax >= END_LEVEL else F(0.0)")
exec(compile(new, T0.__file__, "exec"), T.__dict__)
NB = 4800


def run(M, kn, end=True):
    k = dict(M.DEFAULTS); k.update(kn)
    keep = M.END_LEVEL
    if not end:
        M.END_LEVEL = M.F(0.0)
    v = M.Voice(); ended = None; pk = []; fin = True
    for b in range(NB):
        y = v.block(k, 60.0, trig=(b == 0), vel=110)
        fin = fin and bool(np.all(np.isfinite(y)))
        pk.append(float(np.max(np.abs(np.nan_to_num(y)))))
        if end and not v.on:
            ended = b
            break
    M.END_LEVEL = keep
    return ended, pk, fin


bad = 0
for kn in (dict(DETH=0, SPRD=127), dict(DETH=0, SPRD=80), dict(DETH=20, SPRD=127), dict(DETH=0, COHE=64),
           dict(DETH=20, COHE=100, EROD=60), dict(DETH=0, SPRD=127, COHE=64), dict(DETH=0, BRTH=127, SPRD=127)):
    ended, pk, fin = run(T, kn)
    if ended is None:
        print(f"{str(kn):44s}: mended: no end in {NB} blocks; finite {fin}", flush=True)
        bad += not fin
        continue
    _, pk2, _ = run(T0, kn, end=False)
    late = [b for b in range(ended, NB) if pk2[b] >= 2.0 ** -16]
    bad += bool(late) or not fin
    print(f"{str(kn):44s}: mended: ends at block {ended} ({ended * 32 / 48000:.3f} s), finite {fin}; "
          f"sound still to come {len(late)} blocks", flush=True)
print("panels with sound cut or a block not finite:", bad, flush=True)
