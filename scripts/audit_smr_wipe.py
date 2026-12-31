"""The sanitizer's new SMEAR line on a slot other than 0 (report 97, 2026-12-31; wip/v0.62-t22 57421ec8).

4db07c9b: a wiped slot's SMEAR state has its mark cleared (fascia.program._sanitize_slot: SMEAR_STATE_DDR + 512 x the walk's slot index).
The gate's scene smrnan poisons track 0 only, where the index is 0 and any multiplier passes. Here SMEAR on tracks AUD_TRACKS
(default 3,5,11), notes at blocks 2 and 24 on all; at block 12 the limiter word of track AUD_T's state is made NaN (as smrnan does).
Read before our part of every block: each track's mark. Printed: each track's peak by block, finite or not, the marks at block 13.
AUD_T=-1: no poison (the calm run). GUARD SAFE (the runner's frame as smrnan's), K as the runner's.

    AUD_T=5 DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_smr_wipe.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import json, math, os, sys
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
T = int(os.environ.get("AUD_T", 5))
TRACKS = tuple(int(x) for x in os.environ.get("AUD_TRACKS", "3,5,11").split(","))
NB = int(os.environ.get("AUD_NB", 40))


def step(init, sound, machines):
    from dnfw.smear import program as SPr, stage as SG
    m2, m3, dsp = M.m2, M.m3, M.dsp
    S = dsp.smear_layout()
    nan, G_MS = 0x7FC00000, S.V.G.MS - S.V.MAGIC
    kn = dict(BLND=100, SPD=90, DENS=127, OVLP=40, SPRY=0)
    at = lambda t, w=0: S.STATE + SG.STATE_BYTES * t + w   # noqa: E731
    now, marks = {"b": 0}, {}

    def hook(r):
        b = now["b"]
        M._route_identity(r)                    # voice v plays track v (else SMEAR's one-voice rule fades all but one)
        marks[b] = {t: (m2.word(r.state, at(t)) or 0) == SPr.STATE_MAGIC for t in range(16)}
        if T >= 0 and b == 12:
            m2.poke(r.state, at(T), SPr.STATE_MAGIC)
            m2.poke(r.state, at(T, G_MS), nan)
        now["b"] += 1
    rr = M.run_blocks(init, lambda b: M.smr_frame(sound, machines, {t: kn for t in TRACKS}, trig=TRACKS if b in (2, 24) else ()), NB,
                      extra_hooks={m3.DISPATCH: hook})
    out = {"T": T, "tracks": TRACKS, "ok": bool(rr["ok"]), "marks13": {t: marks[13][t] for t in TRACKS},
           "marks_other13": sorted(t for t in range(16) if marks[13][t] and t not in TRACKS), "marks12": {t: marks[12][t] for t in TRACKS}}
    for t in TRACKS:
        blk = [[float(v) for v in x[t]] for x in rr["buffers"]]
        out[f"fin{t}"] = all(math.isfinite(v) for x in blk for v in x)
        out[f"pk{t}"] = [round(max((abs(v) for v in x if math.isfinite(v)), default=0.0), 5) for x in blk]
    print("    audSMRW " + json.dumps(out), flush=True)
    return {"ok": True, "checks": {"measured": True}, "numbers": {}}


M.step_jhatk = step
M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audSMRW"])
