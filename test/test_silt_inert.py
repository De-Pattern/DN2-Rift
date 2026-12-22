"""2026-12-20 (the owner's decision 2, Q-R-35; the Stability Auditor's F106, report 51): every SILT control the page shows
as "--" (silt.machines.inert_masks, by MODE, MAT and GEST) changes nothing on SILT's live model (the one the DSP equals,
bit for bit): one note rendered with the control at each of its options (five values for a knob) is the same sample for
sample, on the default panel and on five seeded random panels. A "--" that hides a working control fails here."""
import random
import zlib

import numpy as np
import pytest

from dnfw.silt import bench as SB
from dnfw.silt import live as LV
from dnfw.silt import machines as S

KEYS = ("MODE", "MAT", "GEST")
BLOCKS, RELEASE = 100, 70


def _render(panel: dict) -> np.ndarray:
    if not S.SILT_V1:                                       # SILT 2 (the model: live.py is it in float32, and the DSP live.py)
        from dnfw.silt2 import model as M2
        return np.array(M2.render(M2.panel(**panel), [(0, 60, 100 / 127, RELEASE * 32 / 48000)], BLOCKS * 32 / 48000), np.float64)
    v = LV.SlotVoice(1)
    kn = SB.panel_knobs(**panel)
    return np.concatenate([np.array(v.dsp_block(kn, b == 0, 60.0, 100, b == RELEASE), copy=True).ravel()
                           for b in range(BLOCKS)])


def _panels(seed: int) -> list[dict]:
    """the default panel, the busy FLUID one by name (DENS and ROUGH at the top: the Stability Auditor's F107), and five
    seeded panels whose every knob is drawn from (its bottom, its top, anywhere): a "--" that holds only on the middle of
    a knob's range fails here (F107: POS on FLUID BOW, missed by evenly drawn panels)"""
    rnd = random.Random(seed)
    out = [{}, {"DENS": 127, "ROUGH": 127}]

    def draw(c):
        top = len(S.CHOICES[c]) - 1 if c in S.CHOICES else 127
        return rnd.choice((0, top, rnd.randrange(top + 1)))
    for _ in range(5):
        out.append({c: draw(c) for c in S.CONTROLS if c not in KEYS})
    return out


def _cells():
    masks = S.inert_masks()
    nm, ng = len(S.CHOICES["MAT"]), len(S.CHOICES["GEST"])
    for i, m_ in enumerate(masks):
        if not m_:
            continue
        md, rest = divmod(i, nm * ng)
        ma, ge = divmod(rest, ng)
        for j, c in enumerate(S.CONTROLS):
            if m_ >> j & 1:
                yield S.CHOICES["MODE"][md], S.CHOICES["MAT"][ma], S.CHOICES["GEST"][ge], c


CELLS = sorted(set(_cells()))


def test_the_masks_cover_mode_mat_gest():
    assert len(S.inert_masks()) == len(S.CHOICES["MODE"]) * len(S.CHOICES["MAT"]) * len(S.CHOICES["GEST"])
    assert CELLS, "no control is marked"
    # (F106) QUAL only at MODE SOLO; DIST never (it changes the SILT material once other knobs move)
    assert not [c for c in CELLS if (c[3] == "QUAL" and c[0] != "SOLO") or (c[3] == "DIST" and (S.SILT_V1 or c[2] == "GLISS"))]


@pytest.mark.parametrize("mode,mat,gest,ctl", CELLS)
def test_a_dash_changes_nothing(mode, mat, gest, ctl):
    vals = range(len(S.CHOICES[ctl])) if ctl in S.CHOICES else (0, 31, 64, 97, 127)
    for k, base in enumerate(_panels(zlib.crc32(f"{mode} {mat} {gest} {ctl}".encode()))):
        rs = [_render({**base, "MODE": mode, "MAT": mat, "GEST": gest, ctl: v}) for v in vals]
        d = max(float(np.max(np.abs(r - rs[0]))) for r in rs)
        assert d == 0.0, f"{ctl} on MODE {mode}, MAT {mat}, GEST {gest} (panel {k}: {base}) changes the sound by {d}"


def test_fluid_bow_pos_is_live():
    """(F107) POS acts on FLUID under BOW once DENS and ROUGH are up: it must never be marked "--" there again"""
    base = {"MODE": "SOLO", "MAT": "FLUID", "GEST": "BOW", "DENS": 127, "ROUGH": 127}
    d = float(np.max(np.abs(_render({**base, "POS": 0}) - _render({**base, "POS": 127}))))
    assert d > 0.01, d
    assert not [c for c in CELLS if c[1] == "FLUID" and c[3] == "POS"]
