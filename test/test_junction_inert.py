"""JUNCTION's "--" (Q-R-34, narrowed by the Stability Auditor's F108, report 53): a control shown "--" on a TYPE must
not move that TYPE's sound, and a control unmarked because it acts must keep acting. Rendered on the model (live.Voice;
the DSP program equals it bit for bit, test_junction_program), two hits (the second while the first rings: MEM acts
there), on the default panel, the panel with PROBE at the top (HAT's network under METAL) and seeded panels whose every
knob is drawn from (0, 127, anywhere)."""
import random
import zlib

import numpy as np
import pytest

from dnfw.junction import bench as B
from dnfw.junction import live as L
from dnfw.junction import machines as M

BLOCKS, SECOND = 150, 20


def _render(ty: str, panel: dict) -> np.ndarray:
    v = L.Voice(0)
    kn = B.panel_knobs(ty, **panel)
    return np.concatenate([np.array(v.block(kn, b in (0, SECOND), 60.0, np.float32(1.0)), copy=True).ravel()
                           for b in range(BLOCKS)])


def _panels(seed: int) -> list[dict]:
    rnd = random.Random(seed)
    out = [{}, {"PROBE": 127}]
    names = [c for c in M.CONTROLS if c != "TYPE"]
    for _ in range(4):
        out.append({c: rnd.choice((0, 127, rnd.randrange(128))) for c in names})
    return out


def _spread(ty: str, ctl: str, base: dict) -> tuple[float, float]:
    """the largest difference CTL at 0, 64, 127 makes, and the hit's own peak"""
    rs = [_render(ty, {**base, ctl: v}) for v in (0, 64, 127)]
    return max(float(np.max(np.abs(r - rs[0]))) for r in rs), float(np.max(np.abs(rs[0])))


MARKED = sorted((ty, c) for ty in M.TYPES for c in (*M.INERT.get(ty, ()), *M.INERT_ALL))
FREED = sorted((ty, c) for ty, cs in M.INERT_Q34[1].items() for c in cs if (ty, c) not in MARKED) \
    + sorted((ty, c) for ty in M.TYPES for c in M.INERT_Q34[0] if (ty, c) not in MARKED)


@pytest.mark.parametrize("ty,ctl", MARKED)
def test_a_dash_moves_nothing_audible(ty, ctl):
    """POL: the same bit for bit; another mark: at least 40 dB under the hit"""
    for k, base in enumerate(_panels(zlib.crc32(f"{ty} {ctl}".encode()))):
        d, peak = _spread(ty, ctl, base)
        bound = 0.0 if ctl == "POL" else 0.01 * peak
        assert d <= bound, f"{ctl} on {ty} (panel {k}: {base}) moves the sound by {d} (the hit's peak {peak})"


@pytest.mark.parametrize("ty,ctl", FREED)
def test_an_unmarked_control_acts(ty, ctl):
    """(F108) what Q-R-34 marked and the audit found acting: on the default panel or with PROBE up, by more than
    1 % of the hit's peak"""
    best = max(_spread(ty, ctl, base)[0] / max(1e-9, _spread(ty, ctl, base)[1]) for base in ({}, {"PROBE": 127}))
    assert best > 0.01, (ty, ctl, best)


def test_the_marks_are_f108s():
    assert M.INERT_ALL == () and M.INERT == {"CYMBAL": ("POL",) if M.LV.CYMBAL_V1 else ("POL", "PULS", "SLEW", "LAYER", "MEM", "DIFF", *M.LV.STRUCT)}
