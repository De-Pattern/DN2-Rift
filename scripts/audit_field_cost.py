"""The auditor's: STRATA FIELD's DSP program in run mode (strata.bench.Dsp), instructions a block, FIELD beside the same panel without the mark.
  python3 audit_field_cost.py RIFT_TREE BLOCKS  -> one JSON row a panel
Instructions (the run mode's step count), not cycles and no memory time; the model is compared on every block. A process of its own (DNFW_FIELD at import)."""
import json, os, pathlib, random, sys
os.environ["DNFW_FIELD"] = "1"
sys.path.insert(0, str(pathlib.Path(sys.argv[1]) / "src"))
from dnfw.fascia import machines as FM          # noqa: E402
from dnfw.strata import bench as B              # noqa: E402
from dnfw.strata import field as FD             # noqa: E402
from dnfw.strata import live as L               # noqa: E402
from dnfw.strata import machines as SM          # noqa: E402

SLOT = next(x[1] for x in FM.SLOTS.values() if x[0] == SM.FIELD_RECORD)
BUSY = dict(EROD=127, FLOW=127, COHE=127, TURB=90)
PANELS = {
    "default": lambda b: {},
    "EROD 100": lambda b: dict(EROD=100),
    "P3 (EROD 110, COHE 94, FLOW 80, TURB 70)": lambda b: dict(EROD=110, COHE=94, FLOW=80, TURB=70),
    "busy": lambda b: BUSY,
    "busy, DENS 127": lambda b: dict(BUSY, DENS=127),
    "busy, DENS 127, MASS moved every block": lambda b: dict(BUSY, DENS=127, MASS=40 + (b * 7) % 60),
    "busy, DENS 127, FLOW moved every block": lambda b: dict(BUSY, DENS=127, FLOW=67 + (b * 7) % 60),
    "busy, DENS 127, MASS and FLOW moved every block": lambda b: dict(BUSY, DENS=127, MASS=40 + (b * 7) % 60, FLOW=67 + (b * 11) % 60),
    "busy, DENS 127, BED 60, MASS and FLOW moved": lambda b: dict(BUSY, DENS=127, BED=60, MASS=40 + (b * 7) % 60, FLOW=67 + (b * 11) % 60),
    "busy, DENS 127, SETL 10, SPRD 127": lambda b: dict(BUSY, DENS=127, SETL=10, SPRD=127),
}


def run(name, blocks, on):
    at, dd, block, init = [0], B.Frame.dd, L.Voice.block, L.Voice.__init__

    def frame(self, t, *a, **k):
        dd(self, t, *a, **k)
        self.half(168 + 2 * SLOT + 146 * t, SM.FIELD_MARK if on else SM.FIELD_MARK ^ 1)
        at[0] += 1

    def start(self, slot=0):
        init(self, slot)
        self.events = FD.Field()

    def play(self, *a, **k):
        self.field = self.events if on else None
        return block(self, *a, **k)
    B.Frame.dd, L.Voice.__init__, L.Voice.block = frame, start, play
    try:
        d, steps = B.Dsp(), []
        go = d.block

        def counted(f, slots):
            out = go(f, slots)
            steps.append(d.steps)
            return out
        d.block = counted
        a, b, first = B.compare(lambda k: B.panel_knobs(**PANELS[name](k)), {1: 48.0, blocks // 2: 55.0}, blocks, dsp=d, vel=127)
    finally:
        B.Frame.dd, L.Voice.__init__, L.Voice.block = dd, init, block
    ring = sorted(steps[4:blocks // 2] + steps[blocks // 2 + 3:])
    return dict(first=first, peak=float(abs(b).max()), strike=steps[1:4], restrike=steps[blocks // 2:blocks // 2 + 3], median=ring[len(ring) // 2], most=ring[-1],
                least=ring[0], most_at=steps.index(ring[-1]))


if __name__ == "__main__":
    n = int(sys.argv[2])
    for name in PANELS:
        row = dict(panel=name, blocks=n, field=run(name, n, True), plain=run(name, n, False))
        print(json.dumps(row), flush=True)
