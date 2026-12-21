"""FASCIA 2's demo renders for the owner (docs/fascia2/DESIGN.md section 8.3): every FASCIA 1 audition patch beside its
FASCIA 2 mapping, and FASCIA 2's own instruments (hammer, tine, bar, pluck, bow, squeal ...), 48 kHz mono WAV.

    PYTHONPATH=src python3 scripts/fascia2_demos.py OUTDIR [--only NAME,...] [--no-v1]
"""

from __future__ import annotations

import argparse
import sys
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dnfw.fascia2 import model as M2          # noqa: E402

E, B = M2.EXCITERS.index, M2.BODIES.index
PHRASE = [(0.0, 60, 0.9), (0.45, 67, 0.7), (0.9, 64, 0.8), (1.35, 72, 1.0), (1.8, 62, 0.5), (2.25, 69, 0.8)]
LOW = [(0.0, 48, 0.9), (0.6, 55, 0.7), (1.2, 52, 0.8), (1.8, 43, 1.0)]
CHORD = [(0.0, 60, 0.9), (0.02, 64, 0.8), (0.04, 67, 0.85), (0.06, 71, 0.7)]
SINGLE = [(0.0, 60, 0.9)]
VELS = [(0.0, 60, 0.25), (0.7, 60, 0.5), (1.4, 60, 0.75), (2.1, 60, 1.0)]

# FASCIA 2's own instruments: (params, events, seconds, gate)
DEMOS = {
    "vibraphone_motor": (dict(EXCT=E("MALLET"), BODY=B("BAR"), GEOM=64, HARD=55, DEC=95, DAMP=70, TREM=45, POS=25), PHRASE, 4.5, 0.4),
    "vibraphone_dry": (dict(EXCT=E("MALLET"), BODY=B("BAR"), GEOM=64, HARD=70, DEC=85, DAMP=70, POS=25), CHORD, 4.0, 1.5),
    "marimba": (dict(EXCT=E("MALLET"), BODY=B("BAR"), GEOM=0, HARD=45, DEC=55, DAMP=55, POS=20), PHRASE, 4.0, 0.3),
    "xylophone": (dict(EXCT=E("MALLET"), BODY=B("BAR"), GEOM=127, HARD=115, DEC=45, DAMP=80, POS=15), PHRASE, 4.0, 0.2),
    "mallet_hardness_sweep": (dict(EXCT=E("MALLET"), BODY=B("BAR"), GEOM=64, DEC=70, DAMP=65), [(0.0, 60, 0.9), (0.8, 60, 0.9), (1.6, 60, 0.9), (2.4, 60, 0.9)], 3.4, 0.5),
    "rhodes": (dict(EXCT=E("HAMMER"), BODY=B("TINE"), HARD=50, POS=35, DEC=90, GEOM=40, CHAR=25), PHRASE, 4.5, 0.6),
    "rhodes_bark_velocity": (dict(EXCT=E("HAMMER"), BODY=B("TINE"), HARD=80, POS=95, DEC=85, GEOM=50, CHAR=40), VELS, 3.2, 0.6),
    "rhodes_chord": (dict(EXCT=E("HAMMER"), BODY=B("TINE"), HARD=55, POS=45, DEC=95, GEOM=40, CHAR=30, TREM=0), CHORD, 4.0, 2.5),
    "kalimba": (dict(EXCT=E("PLUCK"), BODY=B("TINE"), HARD=100, POS=40, DEC=45, GEOM=100, DAMP=80), PHRASE, 4.0, 0.2),
    "rings_pluck": (dict(EXCT=E("PLUCK"), BODY=B("STRING"), HARD=80, DAMP=70, DEC=80, POS=20, GEOM=15), PHRASE, 4.0, 0.5),
    "rings_pluck_dark": (dict(EXCT=E("PLUCK"), BODY=B("STRING"), HARD=40, DAMP=25, DEC=90, POS=35, GEOM=5), LOW, 3.6, 0.5),
    "rings_sympathetic": (dict(EXCT=E("PLUCK"), BODY=B("STRING"), HARD=85, DAMP=75, DEC=95, POS=20, COUP=90, SPRD=10, GEOM=20), PHRASE, 4.5, 0.5),
    "hammered_wire": (dict(EXCT=E("HAMMER"), BODY=B("STRING"), HARD=75, DAMP=80, DEC=95, POS=12, GEOM=70), LOW, 3.6, 0.8),
    "bowed_string": (dict(EXCT=E("BOW"), BODY=B("STRING"), PRES=70, SPED=70, DAMP=60, DEC=100, POS=15, ATK=20, REL=50), [(0.0, 55, 0.9), (1.4, 62, 0.9)], 3.4, 1.2),
    "bowed_bar": (dict(EXCT=E("BOW"), BODY=B("BAR"), GEOM=64, PRES=80, SPED=75, DEC=110, DAMP=70, ATK=30, REL=60), [(0.0, 67, 0.9), (1.6, 72, 0.9)], 4.0, 1.3),
    "bow_squeal": (dict(EXCT=E("BOW"), BODY=B("MODAL"), MATL=4, PRES=110, SPED=100, FDBK=95, DEC=100, DAMP=80, CHAR=50), [(0.0, 64, 1.0), (1.5, 71, 1.0)], 3.4, 1.2),
    "feedback_scream": (dict(EXCT=E("MALLET"), BODY=B("COUPLED"), MATL=1, FDBK=110, COUP=90, SPRD=70, DEC=110, HARD=110, CHAR=60), [(0.0, 52, 1.0)], 3.0, 2.0),
    "bell": (dict(EXCT=E("MALLET"), BODY=B("MODAL"), MATL=2, HARD=105, DEC=115, DAMP=75, POS=40), [(0.0, 60, 0.9), (1.2, 67, 0.8)], 4.5, 0.3),
    "glass": (dict(EXCT=E("MALLET"), BODY=B("MODAL"), MATL=4, HARD=120, DEC=100, DAMP=90, POS=50), PHRASE, 4.5, 0.2),
    "membrane": (dict(EXCT=E("MALLET"), BODY=B("MODAL"), MATL=0, HARD=35, DEC=35, DAMP=40, POS=30, BEND=60), LOW, 3.0, 0.2),
    "chime_dust": (dict(EXCT=E("DUST"), BODY=B("MODAL"), MATL=3, DUST=110, DEC=95, DAMP=85, HARD=90), [(0.0, 72, 0.8)], 4.0, 3.5),
    "water_bell": (dict(EXCT=E("MALLET"), BODY=B("MODAL"), MATL=2, HARD=90, DEC=115, WATR=110, DAMP=70), [(0.0, 60, 0.9)], 4.5, 0.3),
    "coupled_plates": (dict(EXCT=E("MALLET"), BODY=B("COUPLED"), MATL=1, COUP=80, SPRD=76, DEC=100, HARD=85), [(0.0, 55, 0.9), (1.5, 50, 0.9)], 4.0, 0.3),
    "blown_tube": (dict(EXCT=E("BLOW"), BODY=B("TUBE"), PRES=70, AIR=40, DAMP=55, DEC=100, ATK=25, REL=40), [(0.0, 50, 0.9), (1.2, 57, 0.9)], 3.0, 1.0),
    "lpg_pluck_folded": (dict(EXCT=E("PLUCK"), BODY=B("STRING"), HARD=90, DAMP=80, DEC=70, LPG=90, FOLD=50, POS=25), PHRASE, 4.0, 0.3),
}


def write(path: Path, x: np.ndarray) -> None:
    pk = float(np.max(np.abs(x))) or 1.0
    x = x / max(pk, 1.0) * 0.98
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(M2.RATE))
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-v1", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    only = set(filter(None, a.only.split(",")))
    lines = []
    for name, (p, evs, secs, gate) in DEMOS.items():
        if only and name not in only:
            continue
        t = time.time()
        if name == "mallet_hardness_sweep":       # the same note, HARD 0, 40, 80, 127: the contact sets the transient
            x = np.zeros(int(secs * M2.RATE))
            for (t0, n, v), h in zip(evs, (0, 40, 80, 127)):
                y = M2.Voice({**p, "HARD": h}, n, v).render(secs - t0, gate=gate)
                s = int(t0 * M2.RATE)
                x[s:s + len(y)] += y[:len(x) - s]
        else:
            x = M2.render_notes(p, evs, secs, gate=gate)
        assert np.all(np.isfinite(x)), name
        write(out / f"fascia2_{name}.wav", x)
        lines.append(f"fascia2_{name}.wav  peak {np.max(np.abs(x)):.3f}")
        print(lines[-1], f"{time.time() - t:.0f}s", flush=True)
    if not a.no_v1:
        import fascia_audition as FA            # noqa: PLC0415
        from dnfw.fascia import model as R      # noqa: PLC0415
        for name, (p1, evs, secs, trem) in FA.PATCHES.items():
            if only and name not in only:
                continue
            t = time.time()
            x1 = R.render_notes(p1, evs, secs)
            if trem:
                x1 = x1 * (1.0 - 0.35 * (0.5 + 0.5 * np.sin(2 * np.pi * trem * np.arange(len(x1)) / R.RATE)))
            x2 = M2.render_notes(M2.from_fascia1(p1), evs, secs, gate=0.5)
            for tag, x in (("v1", x1), ("v2", x2)):
                assert np.all(np.isfinite(x)), (name, tag)
                write(out / f"preset_{name}_{tag}.wav", x)
            lines.append(f"preset_{name}_v1.wav / _v2.wav")
            print(lines[-1], f"{time.time() - t:.0f}s", flush=True)
    (out / "LIST.txt").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
