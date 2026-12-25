"""The scratch words each engine uses most (for perc.hot), from its model's run mode: no emulator, about a minute.
    PYTHONPATH=src python scripts/fe3_hot_words.py ENGINE|all|merge
ENGINE writes out/fe3/hot_ENGINE.json {word: accesses in one ringing block and the strike, over its patches}; merge writes
src/dnfw/perc/hot.json. Every run also checks what perc.asmopt counts on: no pointer but I5 reaches a word of the window."""
import collections, importlib, json, pathlib, sys
import numpy as np
from dnfw.fascia import program as FP_
from dnfw.perc import hot as H
from dnfw.perc import dsl
F = FP_.FProg
OUT = pathlib.Path("out/fe3"); OUT.mkdir(parents=True, exist_ok=True)
FXL = FP_.layout()
FREE = set(H.free(FXL)[0] + H.free(FXL)[1])
bad = collections.Counter()
def guard(cls, name, pre):
    f0 = getattr(cls, name)
    def f(self, *a, **k):
        if self.run:
            i, addr = pre(self, *a)
            if i != 5 and addr in FREE: bad[(name, f"I{i}", hex(addr))] += 1
        return f0(self, *a, **k)
    setattr(cls, name, f)
guard(dsl.Prog, "ldi", lambda s, d, k, i, *_: (i, s.i[i] + 4 * k)); guard(dsl.Prog, "sti", lambda s, k, i, r, *_: (i, s.i[i] + 4 * k))
guard(dsl.Prog, "ldpost", lambda s, d, i, *_: (i, s.i[i])); guard(dsl.Prog, "stpost", lambda s, i, r, *_: (i, s.i[i]))
guard(dsl.Prog, "ldlw", lambda s, d, i, *_: (i, s.i[i])); guard(dsl.Prog, "stlw", lambda s, i, r, *_: (i, s.i[i]))
def patches(e):
    B = importlib.import_module(f"dnfw.{e}.bench")
    if e == "silt": return [B.panel_knobs(MAT=m, MODE=o, VOICES=127, SPREAD=70, DENS=90) for m, o in (("FIBER", "MASS"), ("SILT", "SWARM"), ("SKIN", "MASS"), ("FLUID", "SWARM"))]
    if e == "junction": return [B.panel_knobs(t) for t in ("KICK", "SNARE", "HAT", "CYMBAL", "CLAP", "METAL") if t in importlib.import_module("dnfw.junction.live").TYPES] if hasattr(importlib.import_module("dnfw.junction.live"), "TYPES") else [B.panel_knobs("SNARE")]
    if e == "strata": return [B.panel_knobs(DENS=127, COHE=127, RING=127, BED=127, BLUR=127, DRV=127, EROD=60, FLOW=90, MRPH=40, FORM=100, SETL=20, TURB=90, DETH=127), B.panel_knobs()]
    if e == "contour": return [B.panel_knobs(SURF=s * 16 + 3, MORPH=90, FOLD=60, FM=80, FDBK=50, WARP=70, DRFT=100, ROT=40) for s in (0, 2, 4, 6)]
    if e == "spall": return [B.panel_knobs(TYPE=t, ALG=5, DENS=127, CLMP=127, GAP=0, SIZE=100) for t in (10, 70, 110)]
    if e == "organ": return [{"STOP": 4, "R16": 127, "R8": 127, "R4": 127, "CELESTE": 80, "TREM": 60}, {}]
    if e == "ligature":
        return [B.panel_knobs(PATCH=n) for n in range(0, importlib.import_module("dnfw.ligature.live").NP, 3)]
    return [B.panel_knobs()]
def run(e):
    cnt, on = collections.Counter(), [False]
    Mem = dsl.Mem; g0, p0 = Mem.get, Mem.put
    def tap(fn):
        def f(self, a, *v):
            if on[0]: cnt[a & 0xFFFFFFFF] += 1
            return fn(self, a, *v)
        return f
    B = importlib.import_module(f"dnfw.{e}.bench"); names, pk = None, []
    Mem.get, Mem.put = tap(g0), tap(p0)
    if e == "fascia2":
        from dnfw.fascia2 import live as LV
        for kw in [dict(EXCT=x, BODY=b, MATL="STEEL" if "STEEL" in LV.MATERIALS else LV.MATERIALS[0]) for x, b in (("MALLET", "BAR"), ("BOW", "STRING"), ("BLOW", "TUBE"), ("PLUCK", "COUPLED"), ("DUST", "MODAL"))]:
            d = B.Dsp({**{k: LV.EXCITERS.index(v) if k == "EXCT" else LV.BODIES.index(v) if k == "BODY" else LV.MATERIALS.index(v) for k, v in kw.items()}}, 48.0)
            for k in range(6):
                on[0] = k == 5; o = d.block(); on[0] = False
            pk.append(float(abs(o).max())); names = {a: n for n, a in d.L.C.items()}
    else:
        fr = {"organ": "organ", "silt": "silt", "ligature": "lig"}.get(e, "dd")
        for kn in patches(e):
            d = B.Dsp(); names = {a: n for n, a in d.L.C.items()}; n = 32 if e == "silt" else 8; p = 0
            for k in range(n):
                f = B.Frame(); fn = getattr(f, fr if hasattr(f, fr) else e); fn(0, B.knobs_words(kn), 48.0, k == 1)
                on[0] = k == n - 1; o = d.block(f, [0])[0]; on[0] = False; p = max(p, float(abs(o).max()))
            pk.append(p)
    Mem.get, Mem.put = g0, p0
    c = {names[a]: v for a, v in cnt.items() if a in names}
    (OUT / f"hot_{e}.json").write_text(json.dumps(dict(sorted(c.items(), key=lambda x: -x[1]))))
    print(e, "peaks", [round(x, 3) for x in pk], "accesses", sum(c.values()), "of", len(names), "words", sorted(c.items(), key=lambda x: -x[1])[:8], "NOT I5:", bad.most_common(8) or "none", flush=True)
ALL = "silt junction strata contour organ spall fascia2 ligature".split()
if sys.argv[1] == "merge":
    old = {}
    H.LISTS.write_text("{\n" + ",\n".join(f'"{e}": ' + json.dumps([n for n in json.loads((OUT / f"hot_{e}.json").read_text()) if n not in H.APART.get(e, ()) and n not in H.SHARED]) for e in ALL if (OUT / f"hot_{e}.json").exists()) + "\n}\n")
else: run(sys.argv[1])
