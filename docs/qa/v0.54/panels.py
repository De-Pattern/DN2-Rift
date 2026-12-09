"""REVIEW-v0.54 4A-B1: how far apart are two strikes of the same TYPE record? (model run mode, steps, not cycles)
usage: panels.py TREE TYPE N.  Random panels with the TYPE record fixed (the default of TYPE), note 60, one voice.
For every ordered pair (last, next): v0.54 expects next at max(last x 1.25, half the table), never over the table.
The table and its half are cycles; they are put in steps by the build session's rprof heavy NORM strike (TAKEN-v0.54,
3E-C1) over this run's heavy NORM strike: that conversion is arithmetic and is marked so."""
import sys, random
RC = sys.argv[1]; ty = sys.argv[2]; N = int(sys.argv[3])
sys.path.insert(0, RC + "/src")
from dnfw.junction import bench as DB, live as LV, program as JP
RPROF = dict(KICK=52467, SNARE=72257, HAT=67141, CLAP=80356, CYMBAL=102560, TOM=58297)   # TAKEN-v0.54, cycles
JN = dict(DEC=127, LAYER=127, DIFF=127, QUAL=0, PULS=127, MORPH=127, JUNC=64, INJ=127, PICK=127, RAIL=127)
def run(kn, note=60.0):
    d = DB.Dsp(); words = DB.knobs_words(kn); st = []
    for b in range(2):
        fr = DB.Frame(); fr.dd(0, words, note, b == 1)
        d.block(fr, [0]); st.append(d.steps)
    return st[1]
def kn_of(**kw):
    ok = {}
    for nm, v in kw.items():
        try: LV.knobs(ty, **{nm: v}); ok[nm] = v
        except ValueError: pass
    return [int(x) for x in LV.knobs(ty, **ok)]
heavy = run(kn_of(**JN)); dflt = run(kn_of())
cyc = RPROF[ty] / heavy                                  # arithmetic: cycles a step, from the heavy NORM strike
half = JP.EXPECT[ty] / 2 / cyc; table = JP.EXPECT[ty] / cyc
for name, qual in (("QUAL as the panel has it", None), ("QUAL ECO on every panel", 95)):
    rng = random.Random(54); s = []
    for i in range(N):
        kn = [rng.randrange(128) for _ in range(32)]; kn[0] = kn_of()[0]
        if qual is not None: kn[30] = qual
        s.append(run(kn))
    pairs = under = 0; worst = 1.0; over = 0
    for a in s:
        ex = min(max(a * 1.25, half), table)
        for b in s:
            pairs += 1
            if b > ex: under += 1; worst = max(worst, b / ex)
            if ex > 1.5 * b: over += 1
    print(f"{ty:6s} {name}: {N} panels, strike steps {min(s)}..{max(s)} (default ECO {dflt}, heavy NORM {heavy}); "
          f"half the table ~{half:.0f} steps, the table ~{table:.0f} (arithmetic); pairs where the next strike costs more "
          f"than it is expected at: {under} of {pairs} ({100*under/pairs:.1f} %), worst {worst:.2f} x the expectation; "
          f"asked over 1.5 x its cost: {over} ({100*over/pairs:.1f} %)", flush=True)
    # a track that draws its panel at random each hit, 4000 hits: v0.54's rule, and the last strike held as a peak that
    # gives back an eighth a strike (keep = max(strike, kept - kept / 8)): a proposal, model arithmetic only
    r2 = random.Random(7); seq = [r2.choice(s) for _ in range(4000)]
    for label, peak in (("v0.54 (the last strike)", False), ("a peak, an eighth back a strike", True)):
        kept = seq[0]; un = ov = 0; w = 1.0
        for b in seq[1:]:
            ex = min(max(kept * 1.25, half), table)
            if b > ex: un += 1; w = max(w, b / ex)
            if ex > 1.5 * b: ov += 1
            kept = max(b, kept - kept / 8) if peak else b
        print(f"       4000 random hits, {label}: under {100*un/3999:.1f} % (worst {w:.2f} x), asked over 1.5 x {100*ov/3999:.1f} %", flush=True)
    # v0.53's table alone, for the same panels
    u53 = sum(1 for b in s if b > table); o53 = sum(1 for b in s if table > 1.5 * b)
    print(f"       the table alone (v0.53): under {u53} of {N}, asked over 1.5 x: {o53} of {N}", flush=True)
