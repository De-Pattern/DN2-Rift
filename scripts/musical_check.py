"""HEADROOM 1-A: the musical correctness check (host only; 2026-12-20).

The runner proves the DSP equals its model and stays inside the frame. This checks that the notes the musician
meant actually sounded: per expected note, against a reference render of the same note (the model in a free frame:
what was intended, sample for sample), on the rendered track:

- attack: present (its first ATTACK_MS reach ATTACK_FRAC of the reference's, judged against the local noise floor,
  so a loud neighbour on another track cannot stand in for it) and on time (onset within LATE_MS of the reference's);
- no unexpected silence: no stretch of GAP_MS where the reference is above the floor and the render is not;
- release not cut early: until the note's end the render keeps CUT_FRAC of the reference's energy, window by window;
- no burst: no window louder than BURST_X x the reference's (plus the floor);
- finite: every sample.

Each event may be marked intentional: "silent" (a refused or choked note: must stay quiet), "stolen" at a time (a
legitimate steal: checked only up to then, and it must fall, not stop dead), so a policy is checked, not excused.

    python3 scripts/musical_check.py --self-test      # the check must catch a deleted, a delayed and a burst attack
                                                      # and pass the original (exit 0 only if all four hold)

Library: check(render, reference, events, fs) -> list of failures (empty: every intended note sounded).
"""

from __future__ import annotations

import math
import sys

import numpy as np

FS = 48_000
WIN_MS = 2.0                  # analysis window (about 3 blocks)
ATTACK_MS = 6.0               # the attack's span
ATTACK_FRAC = 0.5             # the render's attack energy at least this share of the reference's
LATE_MS = 3.0                 # onset later than the reference's by more than this: late
GAP_MS = 4.0                  # a silent stretch this long where the reference sounds: a gap
CUT_FRAC = 0.25               # per window until the note's end: the render at least this share of the reference
BURST_X = 2.0                 # a window louder than this x the reference (energy ratio sqrt): a burst
FLOOR_DB = -80.0              # absolute floor (dBFS, RMS)
FALL_MS = 1.0                 # a steal must fade over at least this long, not stop dead


def _rms_windows(x: np.ndarray, fs: int, win_ms: float = WIN_MS) -> np.ndarray:
    n = max(1, int(fs * win_ms / 1000))
    m = len(x) // n
    if m == 0:
        return np.zeros(0)
    y = x[: m * n].astype(np.float64).reshape(m, n)
    return np.sqrt(np.mean(y * y, axis=1))


def _onset(x: np.ndarray, start: int, end: int, thresh: float) -> int | None:
    seg = np.abs(x[start:end])
    idx = np.nonzero(seg > thresh)[0]
    return int(start + idx[0]) if len(idx) else None


def _presence(resid: np.ndarray, solo: np.ndarray) -> float:
    """how much of SOLO is in RESID (the render less everything else intended): <resid, solo> / <solo, solo>; 1 whole,
    0 absent. A loud neighbour or the note's own earlier tail is not SOLO and is taken away first, so it cannot stand in"""
    ss = float(np.dot(solo, solo))
    return float(np.dot(resid, solo)) / ss if ss > 0 else 1.0


def check(render, reference, events, fs: int = FS, floor_db: float = FLOOR_DB) -> list[dict]:
    """RENDER, REFERENCE: one track's (or the mix's) samples, the same length; REFERENCE = the intended render (the
    model in a free frame). EVENTS: dicts with 'at' (the trig's sample), 'end' (its note-off or natural end), 'solo'
    (the note alone, the model's, full length), optional 'name', optional 'mark': None | 'silent' | ('stolen', sample).
    Returns the failures, each {'event', 'what', 'detail', 'at'}."""
    r = np.asarray(render, np.float64)
    ref = np.asarray(reference, np.float64)
    n = min(len(r), len(ref))
    r, ref = r[:n], ref[:n]
    fails: list[dict] = []
    floor = 10 ** (floor_db / 20)
    bad = np.nonzero(~np.isfinite(r))[0]
    if len(bad):
        fails.append({"event": None, "what": "non-finite", "detail": f"{len(bad)} samples, first at {bad[0]}", "at": int(bad[0])})
        r = np.where(np.isfinite(r), r, 0.0)
    wn = max(1, int(fs * WIN_MS / 1000))
    att = int(fs * ATTACK_MS / 1000)
    lag_max = int(fs * LATE_MS * 4 / 1000)
    for ev in events:
        name = ev.get("name", f"note@{ev['at']}")
        a0, end = int(ev["at"]), min(int(ev["end"]), n)
        solo = np.asarray(ev["solo"], np.float64)[:n]
        mark = ev.get("mark")
        stop = end
        if isinstance(mark, tuple) and mark[0] == "stolen":
            stop = min(end, int(mark[1]))
        resid = r - (ref - solo)                      # the render less every other intended sound
        if mark == "silent":
            pk = float(np.max(np.abs(resid[a0:end]))) if end > a0 else 0.0
            if pk > max(floor, 0.05 * float(np.max(np.abs(solo[a0:end])))):
                fails.append({"event": name, "what": "sounded where intended silent", "detail": f"peak {pk:.3g}", "at": a0})
            continue
        if float(np.max(np.abs(solo[a0:end]), initial=0.0)) <= floor:
            continue
        nz = np.nonzero(np.abs(solo[a0:end]) > floor)[0]
        on = a0 + int(nz[0])                          # the intended onset
        a1 = min(n, on + att)
        pres = _presence(resid[on:a1], solo[on:a1])
        if pres < ATTACK_FRAC:
            # absent here: was it late? the best lag of SOLO's attack inside the render's residual
            best, best_lag = pres, 0
            for lag in range(wn // 4, lag_max, max(1, wn // 8)):
                if a1 + lag > n:
                    break
                pl = _presence(resid[on + lag:a1 + lag], solo[on:a1])
                if pl > best:
                    best, best_lag = pl, lag
            if best >= ATTACK_FRAC:
                ms = best_lag * 1000 / fs
                if ms > LATE_MS:
                    fails.append({"event": name, "what": "attack late", "detail": f"{ms:.2f} ms", "at": on + best_lag})
                else:
                    fails.append({"event": name, "what": "attack weak", "detail": f"presence {pres:.2f}", "at": on})
            else:
                fails.append({"event": name, "what": "attack missing", "detail": f"presence {pres:.2f} (best {best:.2f} within {LATE_MS * 4:.0f} ms)", "at": on})
            continue
        # window by window to the stop: the note's presence (gaps, cuts) and the render against the reference (bursts)
        gap_w = max(1, int(round(GAP_MS / WIN_MS)))
        run = 0
        for k in range(a1, stop - wn + 1, wn):
            sw = solo[k:k + wn]
            if float(np.sqrt(np.mean(sw * sw))) > floor:
                if _presence(resid[k:k + wn], sw) < CUT_FRAC:
                    run += 1
                    if run == gap_w:
                        fails.append({"event": name, "what": "gap or cut", "detail": f"{run * WIN_MS:.0f} ms under {CUT_FRAC} presence",
                                      "at": k - (run - 1) * wn})
                else:
                    run = 0
            rr = float(np.sqrt(np.mean(r[k:k + wn] ** 2)))
            rf = float(np.sqrt(np.mean(ref[k:k + wn] ** 2)))
            if rr > BURST_X * rf + 10 * floor:
                fails.append({"event": name, "what": "burst", "detail": f"{rr:.3g} against {rf:.3g}", "at": k})
                break
        if isinstance(mark, tuple) and mark[0] == "stolen" and wn <= stop < n - wn:
            q = max(1, int(fs * FALL_MS / 2000))
            before = float(np.sqrt(np.mean(resid[stop - wn:stop] ** 2)))
            first = float(np.sqrt(np.mean(resid[stop:stop + q] ** 2)))
            later = float(np.sqrt(np.mean(resid[stop + 4 * q:stop + 4 * q + wn] ** 2))) if stop + 4 * q + wn <= n else 0.0
            if before > floor and first < 0.2 * before:
                fails.append({"event": name, "what": "steal stops dead", "detail": f"{first:.3g} right after, {before:.3g} before", "at": stop})
            if before > floor and later > 0.5 * before:
                fails.append({"event": name, "what": "stolen note does not fall", "detail": f"{later:.3g} after the fade", "at": stop})
    return fails


# -- the self-test ------------------------------------------------------------------------------------------------------
def _note(n: int, at: int, f0: float, amp: float, tau_s: float, fs: int = FS) -> np.ndarray:
    t = np.arange(n - at) / fs
    x = np.zeros(n)
    x[at:] = amp * np.sin(2 * math.pi * f0 * t) * np.exp(-t / tau_s) * np.minimum(1.0, t / 0.0005)
    return x


def self_test(verbose: bool = True) -> bool:
    fs, n = FS, FS                      # one second
    notes = [(2400, 220.0, 0.5, 0.15), (16800, 330.0, 0.02, 0.10), (31200, 440.0, 0.3, 0.2)]   # the second is quiet
    ref = sum(_note(n, at, f, a, tau) for at, f, a, tau in notes)
    loud_neighbour = _note(n, 16800, 110.0, 0.8, 0.2)          # another track's loud hit at the quiet note's time
    solos = [_note(n, at, f, a, tau) for at, f, a, tau in notes]
    events = [{"at": at, "end": at + int(0.25 * fs), "name": f"n{i}", "solo": solos[i]} for i, (at, _, _, _) in enumerate(notes)]
    cases = {}
    cases["original"] = (ref.copy(), 0)
    x = ref - _note(n, 16800, 330.0, 0.02, 0.10)                # the quiet attack deleted (its note gone)
    cases["deleted quiet note (loud neighbour elsewhere)"] = (x, 1)
    x = ref - _note(n, 2400, 220.0, 0.5, 0.15) + _note(n, 2400 + int(0.006 * fs), 220.0, 0.5, 0.15)   # 6 ms late
    cases["delayed attack (6 ms)"] = (x, 1)
    x = ref.copy()
    x[31200 + 4800:31200 + 4800 + 96] += 0.9                    # a 2 ms burst in the third note's tail
    cases["burst"] = (x, 1)
    ok_all = True
    for name, (x, want) in cases.items():
        f = check(x, ref, events, fs)
        ok = (len(f) == 0) if want == 0 else (len(f) > 0)
        ok_all &= ok
        if verbose:
            print(f"  {'ok  ' if ok else 'FAIL'} {name}: {len(f)} failure(s)" + (f" -> {f[0]['what']} ({f[0]['event']}: {f[0]['detail']})" if f else ""))
    # the loud neighbour must not stand in for the deleted quiet note: checked on the track alone, so it cannot; and
    # on a mix (track + neighbour vs reference + neighbour) the quiet note's check must still fail
    mix_ref = ref + loud_neighbour
    mix_x = cases["deleted quiet note (loud neighbour elsewhere)"][0] + loud_neighbour
    f = check(mix_x, mix_ref, [events[1]], fs)
    ok = len(f) > 0
    ok_all &= ok
    if verbose:
        print(f"  {'ok  ' if ok else 'FAIL'} the mix: the deleted quiet note is still caught under a loud neighbour: {len(f)} failure(s)"
              + (f" -> {f[0]['what']}" if f else ""))
    # a legitimate steal (marked) with a fade passes; the same steal stopping dead fails
    st = 31200 + int(0.05 * fs)
    faded = ref.copy()
    ramp = np.clip(1 - np.arange(n - st) / (0.002 * fs), 0, 1)
    faded[st:] = faded[st:] * ramp
    dead = ref.copy()
    dead[st:] = 0.0
    ev = [{"at": 31200, "end": 31200 + int(0.25 * fs), "name": "stolen", "mark": ("stolen", st), "solo": solos[2]}]
    f1 = check(faded, ref, ev, fs)
    f2 = check(dead, ref, ev, fs)
    ok = not f1 and any(x["what"] == "steal stops dead" for x in f2)
    ok_all &= ok
    if verbose:
        print(f"  {'ok  ' if ok else 'FAIL'} a marked steal: faded passes ({len(f1)}), stopped dead fails ({[x['what'] for x in f2]})")
    return ok_all


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        good = self_test()
        print("SELF-TEST", "PASS" if good else "FAIL")
        raise SystemExit(0 if good else 1)
    print(__doc__)
