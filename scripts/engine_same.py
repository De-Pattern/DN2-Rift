"""An engine's model with a switch on and off: every output word, over random patches. PYTHONPATH=src python scripts/engine_same.py strata OUT_REGS [seeds] [first]"""
import importlib, random, sys
import numpy as np
name, sw = sys.argv[1], sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 40; first = int(sys.argv[4]) if len(sys.argv) > 4 else 0
B = importlib.import_module(f"dnfw.{name}.bench"); P = importlib.import_module(f"dnfw.{name}.program"); M = importlib.import_module(f"dnfw.{name}.machines")
import os
TR = int(os.environ.get('TRACK', '0'))          # (an odd track's frame words lie a half word on)
bad = heard = 0; steps = {True: 0, False: 0}
for seed in range(first, first + n):
    rng = random.Random(seed); out = {}
    kn = [rng.choice((0, 0, 127, rng.randrange(128))) if c not in ("LEV",) else rng.randrange(60, 128) for c in M.CONTROLS]
    ev = {0: rng.uniform(24, 96), rng.randrange(8, 30): rng.uniform(24, 96)}
    kn2 = [k if rng.random() < .8 else rng.randrange(128) for k in kn]
    for on in (False, True):
        setattr(importlib.import_module('dnfw.perc.program') if sw == 'KNOBS_FAST' else importlib.import_module('dnfw.perc.dsl').Prog if sw in ('LW_COPY', 'XOR1') else P, sw, on); d = B.Dsp(); rows = []
        for k in range(48 if name != 'silt' else 72):
            f = B.Frame(); getattr(f, 'dd' if hasattr(f, 'dd') else name)(TR, B.knobs_words(kn if k < 24 else kn2), ev.get(k, 60.0), k in ev)
            rows.append(d.block(f, [TR])[TR]); steps[on] += d.steps
        out[on] = np.concatenate(rows)
    heard += np.abs(out[True]).max() > 1e-3
    if not np.array_equal(out[False].view(np.uint32), out[True].view(np.uint32)):
        bad += 1; print("seed", seed, "differs by", np.abs(out[False] - out[True]).max())
print(f"{name} {sw}: {n} patches, {heard} heard, {bad} differ; instructions {steps[False]} -> {steps[True]} ({steps[True] / steps[False] - 1:+.1%})")
sys.exit(bool(bad))
