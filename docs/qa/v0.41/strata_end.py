"""REVIEW-v0.41, second pass (rc/v0.41 at e34ead9): STRATA's own end (S-C1's mend, strata/live.py: not held, t > 0,
the loudest partial's target under 2^-24: the voice ends). Does it end a voice that had sound still to make?
Each panel, one note: the block the voice ends at, the peak before it, and, with the rule switched off
(END_LEVEL 0), the peak the same note makes from that block on. Run: PYTHONPATH=src python3 this [blocks]."""
import sys, warnings
import numpy as np
from dnfw.strata import live as T
warnings.simplefilter("ignore")
NB = int(sys.argv[1]) if len(sys.argv) > 1 else 1500


def run(kn, note=60.0, nb=NB, end=True):
    k = dict(T.DEFAULTS); k.update(kn)
    keep = T.END_LEVEL
    if not end:
        T.END_LEVEL = T.F(0.0)
    v = T.Voice(); ended = None; pk = []
    for b in range(nb):
        y = v.block(k, note, trig=(b == 0), vel=110)
        pk.append(float(np.max(np.abs(y))) if np.all(np.isfinite(y)) else float("nan"))
        if end and not v.on:
            ended = b
            break
    T.END_LEVEL = keep
    return ended, pk


def main():
    panels = [dict(SPRD=127), dict(SPRD=64), dict(SPRD=127, DETH=0), dict(SPRD=32, DETH=0), dict(BRTH=127, DETH=0),
              dict(BRTH=127), dict(EROD=127, DENS=0), dict(TUNE=127, SHFT=127), dict(DETH=0), dict()]
    bad = 0
    for kn in panels:
        ended, pk = run(kn)
        if ended is None:
            print(f"{str(kn):34s}: no end in {NB} blocks, peak {max(pk):.4f}", flush=True)
            continue
        _, pk2 = run(kn, nb=max(NB, ended + 1), end=False)
        after = float(np.nanmax(pk2[ended:]))
        flag = "  <-- ENDED WITH SOUND TO COME" if after >= 2.0 ** -16 else ""
        bad += bool(flag)
        print(f"{str(kn):34s}: ends at block {ended} ({ended * 32 / 48000:.3f} s), peak before {max(pk):.4f}; "
              f"rule off, peak from there on {after:.3e}{flag}", flush=True)
    print("panels:", len(panels), "ended with sound to come:", bad, flush=True)


if __name__ == "__main__":
    main()
