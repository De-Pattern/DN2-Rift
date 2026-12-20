"""HEADROOM 1-A fixtures (host, models only for now): known cases the correctness check must catch on the old
behaviour and pass on the fix. Each fixture: a scene of intended notes, a reference (the model as intended) and the
arms to judge. The DSP equals each model bit for bit (the runner's steps), so a model arm stands for its DSP.

    python3 scripts/musical_fixtures.py            # every fixture; exit 0 only if each is caught and passed as expected
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import musical_check as MC                       # noqa: E402

BLOCK = 32


def silt_short_note(seed: bool, blocks: int = 400, off: int = 40) -> np.ndarray:
    """F98: a 10.7 ms note (trig block 1, note-off block 40; the slot's lines clear for 24 blocks first) on SILT's
    material, GEST BOW, note 55, velocity 110"""
    from dnfw.silt import live as LV, bench as SB
    keep = LV.SEED_LVL
    LV.SEED_LVL = seed
    try:
        v = LV.SlotVoice(1)
        kn = SB.panel_knobs(MAT="SILT", GEST="BOW")
        return np.concatenate([v.dsp_block(kn, b == 1, 55.0, 110, b == off) for b in range(blocks)]).astype(np.float64)
    finally:
        LV.SEED_LVL = keep


def fixture_f98() -> list[tuple[str, bool, list]]:
    ref = silt_short_note(True)
    ev = [{"at": 1 * BLOCK, "end": len(ref), "name": "SILT BOW 10.7 ms", "solo": ref}]
    out = []
    for name, x, want_fail in (("t4 (no seed)", silt_short_note(False), True), ("t5 (seed)", ref, False)):
        f = MC.check(x, ref, ev)
        out.append((f"F98 {name}", bool(f) == want_fail, f))
    return out


FIXTURES = [fixture_f98]

if __name__ == "__main__":
    good = True
    for fx in FIXTURES:
        for name, ok, f in fx():
            good &= ok
            print(f"  {'ok  ' if ok else 'FAIL'} {name}: {len(f)} failure(s)" + (f" -> {f[0]['what']}: {f[0]['detail']}" if f else ""))
    print("FIXTURES", "PASS" if good else "FAIL")
    raise SystemExit(0 if good else 1)
