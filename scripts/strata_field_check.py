"""STRATA FIELD's DSP program (run mode) against its model, bit for bit: python scripts/strata_field_check.py PANEL BLOCKS on|off|mid
(mid: the choice changes every 40 blocks, under the note). A process of its own: DNFW_FIELD lays the voice's words out at import."""
import math
import os
import pathlib
import random
import sys

os.environ["DNFW_FIELD"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from dnfw.fascia import machines as FM          # noqa: E402
from dnfw.strata import bench as B              # noqa: E402
from dnfw.strata import field as FD             # noqa: E402
from dnfw.strata import live as L               # noqa: E402
from dnfw.strata import machines as SM          # noqa: E402

SLOT = next(x[1] for x in FM.SLOTS.values() if x[0] == SM.FIELD_RECORD)
PANELS = dict(zero={}, erod=dict(EROD=100), busy=dict(EROD=127, FLOW=127, COHE=127, TURB=90), bed=dict(EROD=90, BED=60, RING=40, FLOW=100, COHE=80),
              settle=dict(EROD=80, SETL=10, FLOW=110, COHE=100, DETH=60), late=dict(EROD=80, SETL=120, FLOW=120, COHE=100, SPRD=60),
              discharge=dict(SCAN=127, SIZE=65, DENS=100, MASS=65, EROD=108, COHE=94, TURB=75, FLOW=75, BLUR=10, BRTH=5, SPRD=18), random=None, lfo={})


def main(name: str, blocks: int, mode: str) -> int:
    on = lambda k: mode == "on" or (mode == "mid" and (k // 40) % 2 == 1)            # noqa: E731
    at, dd, block, init = [0], B.Frame.dd, L.Voice.block, L.Voice.__init__

    def frame(self, t, *a, **k):
        dd(self, t, *a, **k)
        self.half(168 + 2 * SLOT + 146 * t, SM.FIELD_MARK if on(at[0]) else SM.FIELD_MARK ^ 1)       # (one bit off the mark is STRATA)
        at[0] += 1

    def start(self, slot=0):
        init(self, slot)
        self.events = FD.Field()

    def play(self, *a, **k):
        self.field = self.events if on(at[0] - 1) else None
        return block(self, *a, **k)
    B.Frame.dd, L.Voice.__init__, L.Voice.block = frame, start, play

    def knobs(k):
        if name == "lfo":                                    # 0.62-t23 (live.FINE): SCAN and more under an LFO, with fractions
            w = math.sin(2 * math.pi * k / 300)
            return B.panel_knobs(SCAN=60 + 50 * w, SIZE=64 + 20 * w, COHE=80 + 30 * w, EROD=100 - 20 * w, FLOW=80 + 30 * w, TURB=70)
        if PANELS[name] is not None:
            return B.panel_knobs(**PANELS[name])
        r = random.Random(k // 6)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(24)]
    d, steps = B.Dsp(), []
    run = d.block

    def counted(f, slots):
        out = run(f, slots)
        steps.append(d.steps)
        return out
    d.block = counted
    _a, b, first = B.compare(knobs, {1: 50.0, blocks // 2: 62.0}, blocks, dsp=d, vel=100)
    print(f"strata field {name} {mode}: {'PASS' if first is None else f'FAIL at block {first}'}, {blocks} blocks, peak {abs(b).max():.3f}, "
          f"steps median {sorted(steps)[len(steps) // 2]} most {max(steps)}", flush=True)
    return 0 if first is None and 0.01 < abs(b).max() < 1.0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], int(sys.argv[2]), sys.argv[3]))
