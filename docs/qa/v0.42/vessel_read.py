import numpy as np, json
S="./"
z = np.load(S+"vsl.npz"); meta = json.load(open(S+"vsl.json"))
R = {n: z[f"r{i}"].astype(np.float64) for i, (n, e) in enumerate(meta)}
E = {n: e for n, e in meta}
def db(x): return -200.0 if x <= 0 else round(20*np.log10(x), 1)
def wr(y, ms=10):
    n = 48*ms; return [db(float(np.sqrt(np.mean(y[i:i+n]**2)))) for i in range(0, len(y)-n+1, n)]
print("ATCK 127 vs 0: rms dB per 10 ms window, 0..300 ms")
for note in (84, 96, 100, 102, 104, 108, 114, 120):
    print(f" n{note} atck127", wr(R[f"atck127 n{note}"])[:28])
    print(f" n{note} atck0  ", wr(R[f"atck0 n{note}"])[:28])
print("late ATCK n90 (ATCK 0 at the strike, 127 from 150 ms):", wr(R["late ATCK n90 at 150ms"]))
print("            atck0 n90:", wr(R["atck0 n90"]))
print("late HAMR n60:", wr(R["late HAMR n60 at 150ms"])); print("ctl n60     :", wr(R["ctl n60"]))
for n in ("damp0 atck127 n90", "damp0 atck127 brit0 n96", "damp0 hamr127 n60"):
    y = R[n]; e = E[n]*32
    print(n, "ends at", e/48, "ms; last 2 ms before the end: peak", db(np.max(np.abs(y[e-96:e]))), "rms", db(np.sqrt(np.mean(y[e-96:e]**2))), "; the last sample", y[e-1], "then", y[e:e+3])
a, b, c = R["satr127->0 n36"], R["satr127 n36 ctl"], R["satr127->0->64 n36"]
i = 150*32
print("SATR 127->0 at 100 ms: samples around the change", a[i-3:i+3], "ctl", b[i-3:i+3], "jump", a[i]-a[i-1], "ctl jump", b[i]-b[i-1], "| local dc before", np.mean(b[i-960:i]), "pre-blocker dc est")
j = 152*32
print("then 0->64 two blocks on: ", c[j-3:j+3], "jump", c[j]-c[j-1])
print("fuzz, silent ones:")
for n in R:
    if n.startswith("fuzz") and np.max(np.abs(R[n])) == 0:
        p = json.loads(n.split(" ", 1)[1]); print("  ", n.split()[0], {k: p[k] for k in ("TUNE","HIT","LEV","EXCT","DAMP","STRC")}, "ended", E[n])
pk = [db(np.max(np.abs(R[n]))) for n in R if n.startswith("fuzz") and np.max(np.abs(R[n])) > 0]
print("fuzz peaks dB: min", min(pk), "max", max(pk), "n", len(pk))
