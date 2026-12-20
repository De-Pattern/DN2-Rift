"""HEADROOM 1-E, FOSSIL phase F1 (host only, no firmware change; 2026-12-20).

RIFT's engine models are bit-exact to the DSP (the runner's steps prove it every gate), so the laptop can render any
RIFT voice exactly as the unit would: dry, no recording tap, no latency, no noise. This reads a track spec (machine,
sound, the pattern's trigs and their locks), groups the trigs by the sound they actually make (the knobs after the
locks, the note, the velocity, the gate), renders each distinct sound once until it has rung out, and writes mono WAVs
(48 kHz, 24-bit) and a manifest, ready for the existing +Drive/pool import. The musician loads them with the sample
tools (a ONESHOT track); then changes the heavy track's machine so its synth is really gone (FOSSIL F0).

Spec (JSON):
    {"tracks": [{"name": "T3 bells", "machine": "fascia", "sound": "08_glass_harmonica", "locks": {},
                 "trigs": [{"step": 0, "note": 60, "vel": 100, "gate_ms": 250, "locks": {"BITE": 90}}, ...]}]}
machine: fascia (sound: a pad name from scripts/fascia_audition.py, or a panel dict), silt, junction (sound: its TYPE),
contour, spall, strata (sound: knob overrides {"CONTROL": 0..127}), organ (overrides on its defaults).

    python3 scripts/fossil_render.py SPEC.json -o out/fossil/NAME          # WAVs + manifest.json there (CPython +
                                                                           # numpy: about 10x PyPy here)
    python3 scripts/fossil_render.py --example > spec.json                 # a spec to start from

Velocity: FASCIA, SILT, JUNCTION use the trig's; ORGAN, CONTOUR, SPALL and STRATA play at 127 here (their model
drivers' fixed velocity; the manifest says so per sound). A tail ends when the sound stays under -80 dBFS for 50 ms
(at most MAX_S seconds; the manifest says when a render was cut there).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
FS = 48_000
BLOCK = 32
MAX_S = 12.0
FLOOR = 10 ** (-80 / 20)
QUIET_BLOCKS = int(0.05 * FS / BLOCK)
FIXED_VEL = {"organ", "contour", "spall", "strata"}

EXAMPLE = {"tracks": [
    {"name": "T1 vibes", "machine": "fascia", "sound": "29_water_droplet_vibe",
     "trigs": [{"step": 0, "note": 60, "vel": 110, "gate_ms": 200}, {"step": 4, "note": 67, "vel": 90, "gate_ms": 200},
               {"step": 8, "note": 60, "vel": 110, "gate_ms": 200}]},
    {"name": "T2 strata", "machine": "strata", "sound": {"DETH": 127, "COHE": 40},
     "trigs": [{"step": 0, "note": 48, "vel": 127, "gate_ms": 400}, {"step": 8, "note": 48, "vel": 127, "gate_ms": 400,
                                                                        "locks": {"COHE": 90}}]}]}


def _runner():
    import sharc_waverider_m5 as R               # noqa: PLC0415  (its *_live drivers: the gate's own model drivers)
    return R


def knobs_for(machine: str, sound, locks: dict):
    """the machine's knob value for one trig: the sound with the trig's locks"""
    if machine == "fascia":
        import fascia_audition as FA             # noqa: PLC0415
        panel = dict(FA.PATCHES[sound][0]) if isinstance(sound, str) else dict(sound)
        panel.update(locks)
        return panel
    if machine == "organ":
        from dnfw.organ import bench as OB       # noqa: PLC0415
        d = dict(OB.DEFAULTS)
        d.update(sound or {})
        d.update(locks)
        return d
    mod = __import__(f"dnfw.{machine}.bench", fromlist=["x"])
    if machine == "junction":
        return mod.panel_knobs(sound or "KICK", **locks)
    return mod.panel_knobs(**{**(sound or {}), **locks})


def render_one(machine: str, knobs, note: float, vel: int, gate_blocks: int) -> tuple[np.ndarray, bool]:
    """a dry render from the trig to the end of its ring (or MAX_S): (samples, cut at MAX_S). Rendered 2 s first,
    then twice as long while the last 50 ms still sound (the model is deterministic: a longer render's start is the same)"""
    secs = 2.0
    while True:
        x, ringing = _render(machine, knobs, note, vel, gate_blocks, int(secs * FS / BLOCK))
        if not ringing or secs >= MAX_S:
            return x, ringing
        secs = min(MAX_S, secs * 2)


def _render(machine: str, knobs, note: float, vel: int, gate_blocks: int, n: int) -> tuple[np.ndarray, bool]:
    R = _runner()
    notes = {1: float(note)}
    off = (1 + gate_blocks,)
    if machine == "fascia":
        out = R.fsc_live(knobs, {1: (float(note), vel / 127.0)}, n, 0, offs=off)
    elif machine == "organ":
        out = R.og_live(lambda b: knobs, notes, n, 0)
    elif machine == "silt":
        out = R.sl_live(lambda b: knobs, notes, n, 0, offs=off, vel=vel)
    elif machine == "junction":
        out = R.dd_live(lambda b: knobs, notes, n, 0)
    elif machine == "contour":
        out = R.ct_live(lambda b: knobs, notes, n)
    elif machine == "spall":
        out = R.sp_live(lambda b: knobs, notes, n)
    elif machine == "strata":
        out = R.st_live(lambda b: knobs, notes, n)
    else:
        raise SystemExit(f"FOSSIL F1: no model driver for {machine!r}")
    x = np.concatenate([np.asarray(b_, np.float32) for b_ in out]).astype(np.float64)[BLOCK:]   # from the trig's block
    loud = np.nonzero(np.abs(x) > FLOOR)[0]
    if not len(loud):
        return x[:BLOCK], False
    end = int(loud[-1]) + 1
    cut = end > len(x) - QUIET_BLOCKS * BLOCK
    return x[:min(len(x), end + QUIET_BLOCKS * BLOCK)], cut


def write_wav(path: pathlib.Path, x: np.ndarray) -> dict:
    pk = float(np.max(np.abs(x))) if len(x) else 0.0
    y = np.clip(x, -1.0, 1.0 - 2 ** -23)
    q = np.round(y * (2 ** 23)).astype(np.int32)
    b = b"".join(int(v).to_bytes(4, "little", signed=True)[:3] for v in q)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(3)
        w.setframerate(FS)
        w.writeframes(b)
    return {"peak": pk, "clipped": pk >= 1.0, "seconds": round(len(x) / FS, 4),
            "sha256": hashlib.sha256(x.astype(np.float32).tobytes()).hexdigest()}


def fossil(spec: dict, out: pathlib.Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    man = {"tool": "scripts/fossil_render.py (HEADROOM 1-E F1)", "fs": FS, "sounds": [], "tracks": []}
    try:
        import subprocess                          # noqa: PLC0415
        man["source"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        pass
    seen: dict[str, int] = {}
    for tr in spec["tracks"]:
        m = tr["machine"]
        tk = {"name": tr["name"], "machine": m, "trigs": []}
        for tg in tr["trigs"]:
            locks = {**tr.get("locks", {}), **tg.get("locks", {})}
            kn = knobs_for(m, tr.get("sound"), locks)
            vel = 127 if m in FIXED_VEL else int(tg.get("vel", 127))
            gate = max(1, int(round(tg.get("gate_ms", 250) * FS / 1000 / BLOCK)))
            key = json.dumps([m, kn, float(tg["note"]), vel, gate], sort_keys=True, default=str)
            if key not in seen:
                i = len(man["sounds"])
                x, cut = render_one(m, kn, float(tg["note"]), vel, gate)
                f = f"{i + 1:03d}_{m}_{int(tg['note'])}_v{vel}.wav"
                info = write_wav(out / f, x)
                man["sounds"].append({"file": f, "machine": m, "note": tg["note"], "vel": vel, "gate_blocks": gate,
                                      "locks": locks, "vel_fixed_127": m in FIXED_VEL, "cut_at_max": cut, **info})
                seen[key] = i
            tk["trigs"].append({"step": tg["step"], "sound": man["sounds"][seen[key]]["file"]})
        man["tracks"].append(tk)
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    return man


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("spec", nargs="?")
    ap.add_argument("-o", default="out/fossil/render")
    ap.add_argument("--example", action="store_true")
    a = ap.parse_args()
    if a.example:
        print(json.dumps(EXAMPLE, indent=1))
        return 0
    man = fossil(json.loads(pathlib.Path(a.spec).read_text()), pathlib.Path(a.o))
    for s in man["sounds"]:
        print(f"  {s['file']}: {s['seconds']} s, peak {s['peak']:.3f}{' CLIPPED' if s['clipped'] else ''}"
              f"{' (cut at ' + str(MAX_S) + ' s)' if s['cut_at_max'] else ''}")
    n_t = sum(len(t["trigs"]) for t in man["tracks"])
    print(f"{n_t} trigs -> {len(man['sounds'])} distinct sounds in {a.o}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
