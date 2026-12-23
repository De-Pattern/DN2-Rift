"""JUNCTION's silent panels (live model): peak over 0.25 s for INJ x PICK x BEHV, defaults otherwise. python scripts/junc_silent.py KICK TOM"""
import sys
sys.path[:0] = ["src"]
from dnfw.junction import live as LV
from dnfw.junction import bench as DB
import numpy as np


def peak(ty, lean, **kw):
    LV.BUS_LEAN = lean
    v = LV.Voice(0)
    kn = DB.panel_knobs(ty, **kw)
    out = [v.block(kn, trig=b == 0, note=60.0, vel=1.0) for b in range(120)]
    return float(np.max(np.abs(np.concatenate(out))))


def at(ctl, name):
    """the first knob value that picks NAME on CTL"""
    return next(k for k in range(128) if LV.option(ctl, k) == LV.CHOICES[ctl].index(name))


if __name__ == "__main__":
    worst = 0
    for ty in sys.argv[1:]:
        for inj in LV.CHOICES["INJ"]:
            for behv in ("AUTO", "COLL"):
                kw = dict(INJ=at("INJ", inj), PICK=at("PICK", "BUS"), BEHV=at("BEHV", behv))
                r = [round(peak(ty, on, **kw), 4) for on in (False, True)]
                print(ty, inj, behv, "PICK BUS: before", r[0], "now", r[1], "" if r[0] == r[1] else "CHANGED", flush=True)
