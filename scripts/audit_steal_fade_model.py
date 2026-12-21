"""The auditor's host model of a stolen voice's ending (report 54; HEADROOM 1-F's "cheap fade" question).

No DSP, no firmware: numpy over rendered voices (mono, 48 kHz; any .npy or the FASCIA goldens of the private bench,
which stay there). A voice is cut at a block edge (32 samples a block) and ended by each candidate; what is measured is
the click each ending adds, against the ending nobody can afford (the voice run on and faded over 8 blocks).

Candidates (cost = what the DSP must do on the blocks after the steal):
  cut      a step to 0 (nothing)
  lasts    today's guard.fade_lasts: a straight line from the last sample to 0 over one block (32 stores)
  lastsN   the same line over N blocks (32 stores a block; one slope word a slot)
  mirN     the voice's last block played backwards, forwards, ... under a straight fade over N blocks
           (32 loads, multiplies and stores a block; the slot's own buffer, if it still holds the block)
  mirNc    mirN under a raised-cosine fade (a 32-word table, or the walk's sine)
  trueN    the voice itself run N more blocks under a straight fade (the voice's whole cost, N blocks)
  ideal    true8 (the reference)

Measures, each per cut and then the median and the 90th percentile over all cuts of all voices, in dB relative to the
voice's own RMS over the 8 blocks before the cut:
  hp       the ending's energy above 4 kHz minus the ideal ending's (what a click adds where the voice has little)
  peakd    the largest sample of (ending - ideal) after a 2 kHz high-pass
  lo, mid  the energy of (ending - ideal) in 30-250 Hz and 250-2,000 Hz (a thump; the same reference for every ending,
           so endings compare with each other; the number alone means little, the voice's own missing tail is in it)
A proxy, not ears: it ranks the endings; the owner's unit decides what is heard.

Usage: audit_steal_fade_model.py RENDERS_DIR [--cuts 40] [--seed 1] [--json OUT]
"""

from __future__ import annotations

import argparse
import glob
import json
import pathlib

import numpy as np
from scipy import signal

B = 32
SR = 48000


def endings(x: np.ndarray, c: int) -> dict[str, np.ndarray]:
    """x the voice, c the first sample not run (a block edge); each ending is 8 blocks long"""
    n = 8 * B
    last = x[c - B:c]
    cont = x[c:c + n]
    out = {}
    z = np.zeros(n)
    out["cut"] = z.copy()
    for nb in (1, 2, 4, 8):
        y = z.copy()
        m = nb * B
        y[:m] = last[-1] * (1.0 - np.arange(1, m + 1) / m)
        out["lasts" if nb == 1 else f"lasts{nb}"] = y
    for nb in (2, 4, 8):
        m = nb * B
        seg = np.concatenate([last[::-1] if k % 2 == 0 else last for k in range(nb)])
        lin = 1.0 - np.arange(1, m + 1) / m
        cos = 0.5 * (1.0 + np.cos(np.pi * np.arange(1, m + 1) / m))
        y = z.copy()
        y[:m] = seg * lin
        out[f"mir{nb}"] = y
        y = z.copy()
        y[:m] = seg * cos
        out[f"mir{nb}c"] = y
    for nb in (1, 2, 4, 8):
        m = nb * B
        y = z.copy()
        y[:m] = cont[:m] * (1.0 - np.arange(1, m + 1) / m)
        out[f"true{nb}"] = y
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("renders")
    ap.add_argument("--cuts", type=int, default=40)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--json")
    a = ap.parse_args()
    rnd = np.random.default_rng(a.seed)
    hp4 = signal.butter(4, 4000, "hp", fs=SR, output="sos")
    hp2 = signal.butter(4, 2000, "hp", fs=SR, output="sos")
    pre_n, n = 16 * B, 8 * B
    TAILN = 96 * B                                  # 64 ms of silence after, so the low band can be read
    bands = {"lo": signal.butter(2, [30, 250], "bp", fs=SR, output="sos"),
             "mid": signal.butter(2, [250, 2000], "bp", fs=SR, output="sos")}
    rows: dict[str, dict[str, list[float]]] = {}
    per_voice: dict[str, dict[str, float]] = {}
    files = sorted(glob.glob(str(pathlib.Path(a.renders) / "*.npy")))
    used = 0
    for f in files:
        x = np.load(f).astype(np.float64)
        x = x / 32768.0 if np.abs(x).max() > 2 else x
        if x.ndim > 1:
            x = x[:, 0]
        env = np.sqrt(np.convolve(x * x, np.ones(8 * B) / (8 * B), "same"))
        ok = np.nonzero(env > 0.1 * env.max())[0]                # cut only where the voice still sounds
        ok = ok[(ok > pre_n + B) & (ok < len(x) - 2 * n)]
        if not len(ok):
            continue
        used += 1
        name = pathlib.Path(f).stem
        pv: dict[str, list[float]] = {}
        for c in rnd.choice(ok, size=min(a.cuts, len(ok)), replace=False):
            c = int(c) // B * B
            ref = float(np.sqrt(np.mean(x[c - 8 * B:c] ** 2))) or 1e-9
            e = endings(x, c)
            pre = x[c - pre_n:c]
            tail = np.zeros(n)
            ideal = np.concatenate([pre, e["true8"], tail])

            def hp_energy(y):
                h = signal.sosfilt(hp4, y)[pre_n:]
                return float(np.sum(h * h))
            hi = hp_energy(ideal)
            for k, y in e.items():
                full = np.concatenate([pre, y, tail])
                add = max(hp_energy(full) - hi, 0.0)
                hp_db = 10 * np.log10(add / (n * ref * ref) + 1e-12)
                d = signal.sosfilt(hp2, full - ideal)
                pk_db = 20 * np.log10(float(np.abs(d).max()) / ref + 1e-9)
                rows.setdefault(k, {"hp": [], "peakd": [], "lo": [], "mid": []})
                for bn, sos in bands.items():       # the band's energy of (ending - ideal): what the ending adds or lacks
                    dd = signal.sosfilt(sos, np.concatenate([y - e["true8"], np.zeros(TAILN)]))
                    rows[k][bn].append(10 * np.log10(float(np.sum(dd * dd)) / (n * ref * ref) + 1e-12))
                rows[k]["hp"].append(hp_db)
                rows[k]["peakd"].append(pk_db)
                pv.setdefault(k, []).append(pk_db)
        per_voice[name] = {k: float(np.median(v)) for k, v in pv.items()}
    print(f"{used} voices of {len(files)}, {a.cuts} cuts each (seed {a.seed}); dB re the voice's RMS before the cut")
    print(f"{'ending':8s} {'hp med':>8s} {'hp p90':>8s} {'peakd med':>10s} {'peakd p90':>10s}")
    res = {}
    for k in ("cut", "lasts", "lasts2", "lasts4", "lasts8", "mir2", "mir4", "mir8", "mir2c", "mir4c", "mir8c",
              "true1", "true2", "true4", "true8"):
        r = rows[k]
        res[k] = {m: [float(np.median(r[m])), float(np.percentile(r[m], 90))] for m in ("hp", "peakd", "lo", "mid")}
        print(f"{k:8s} {res[k]['hp'][0]:8.1f} {res[k]['hp'][1]:8.1f} {res[k]['peakd'][0]:10.1f} {res[k]['peakd'][1]:10.1f}"
              f"  lo {res[k]['lo'][0]:6.1f} {res[k]['lo'][1]:6.1f}  mid {res[k]['mid'][0]:6.1f} {res[k]['mid'][1]:6.1f}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"voices": used, "cuts": a.cuts, "seed": a.seed, "all": res,
                                                    "per_voice_peakd_median": per_voice}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
