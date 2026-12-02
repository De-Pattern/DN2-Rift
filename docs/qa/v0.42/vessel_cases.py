import sys, json, time
import numpy as np
from multiprocessing import Pool
from dnfw.vessel import live as L
from dnfw.vessel.machines import CONTROLS, KNOB_DEFAULTS

def panel(**kw):
    d = dict(KNOB_DEFAULTS); d.update(kw)
    return [d[c] for c in CONTROLS]

def render(job):
    """job: (name, note, blocks, [(block_index, {changes})...] )  first entry at block 0 is the strike panel"""
    name, note, blocks, sched = job
    v = L.Voice(0)
    kn = panel()
    out = []
    ended = None; reset = None
    sched = dict(sched)
    for b in range(blocks):
        if b in sched:
            d = dict(zip(CONTROLS, kn)); d.update(sched[b]); kn = [d[c] for c in CONTROLS]
        was_on = v.on
        o = v.block(kn, b == 0, note)
        if b > 0 and was_on and not v.on and ended is None:
            ended = b
            if v.exc == 0 and b*32 < L.EXC_END + 64: reset = b
        out.append(o.copy())
    y = np.concatenate(out)
    return name, y, ended

def win_rms(y, ms=10):
    n = int(48 * ms)
    return [float(np.sqrt(np.mean(y[i:i+n]**2))) for i in range(0, len(y) - n + 1, n)]

def db(x): return -200.0 if x <= 0 else round(20*np.log10(x), 1)

if __name__ == "__main__":
    jobs = []
    B = 450   # 300 ms
    # A/F levels
    for note in (24, 36, 60, 84, 96, 108):
        jobs.append((f"lvl default n{note}", note, 300, [(0, {})]))
        jobs.append((f"lvl HAMR127 n{note}", note, 300, [(0, dict(HAMR=127))]))
        jobs.append((f"lvl PD127 n{note}", note, 300, [(0, dict(PD=127))]))
        jobs.append((f"lvl PD127 SHPE127 n{note}", note, 300, [(0, dict(PD=127, SHPE=127))]))
        jobs.append((f"lvl SATR127 n{note}", note, 300, [(0, dict(SATR=127))]))
        jobs.append((f"lvl all127 n{note}", note, 300, [(0, dict(HAMR=127, ATCK=127, PD=127, SATR=127, UNIS=127, HIT=127, LEV=127))]))
    # B hole
    for note in (78, 84, 90, 96, 100, 102, 104, 108, 114, 120):
        jobs.append((f"atck127 n{note}", note, B, [(0, dict(ATCK=127))]))
        jobs.append((f"atck0 n{note}", note, B, [(0, {})]))
    # C late ATCK / HAMR
    jobs.append(("late ATCK n90 at 150ms", 90, B, [(0, {}), (225, dict(ATCK=127))]))
    jobs.append(("late HAMR n60 at 150ms", 60, B, [(0, {}), (225, dict(HAMR=127))]))
    jobs.append(("ctl n60", 60, B, [(0, {})]))
    # D short damp
    jobs.append(("damp0 atck127 n90", 90, B, [(0, dict(DAMP=0, ATCK=127))]))
    jobs.append(("damp0 atck127 brit0 n96", 96, B, [(0, dict(DAMP=0, ATCK=127, BRIT=0))]))
    jobs.append(("damp0 hamr127 n60", 60, B, [(0, dict(DAMP=0, HAMR=127))]))
    # E SATR toggle
    jobs.append(("satr127->0 n36", 36, 300, [(0, dict(SATR=127, HIT=127, LEV=127)), (150, dict(SATR=0))]))
    jobs.append(("satr127->0->64 n36", 36, 300, [(0, dict(SATR=127, HIT=127, LEV=127)), (150, dict(SATR=0)), (152, dict(SATR=64))]))
    jobs.append(("satr127 n36 ctl", 36, 300, [(0, dict(SATR=127, HIT=127, LEV=127))]))
    # G fuzz
    rng = np.random.default_rng(42)
    for i in range(48):
        p = {c: int(rng.choice([0, 127, int(rng.integers(0, 128))])) for c in CONTROLS}
        jobs.append((f"fuzz{i} " + json.dumps(p), int(rng.choice([0, 12, 36, 60, 96, 127])), 120, [(0, p)]))
    t = time.time()
    with Pool(int(sys.argv[1])) as pool:
        res = pool.map(render, jobs, chunksize=1)
    np.savez_compressed(sys.argv[2], **{f"r{i}": y for i, (_, y, _) in enumerate(res)})
    meta = [(n, e) for n, _, e in res]
    json.dump(meta, open(sys.argv[2] + ".json", "w"))
    for name, y, ended in res:
        pk = float(np.max(np.abs(y))); 
        print(f"{name[:70]:70s} peak {db(pk):7} dB rms {db(float(np.sqrt(np.mean(y**2)))):7} dc {float(np.mean(y)):+.4f} ended_blk {ended} finite {bool(np.all(np.isfinite(y)))}")
    print("secs", time.time() - t)
