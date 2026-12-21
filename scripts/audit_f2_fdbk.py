import sys, math, json
from multiprocessing import Pool
from dnfw.fascia2 import model as M
def one(job):
    body, dec, fd, char = job
    v = M.Voice({"BODY": body, "FDBK": fd, "DEC": dec, "CHAR": char}, 60, 0.8, seed=3); v.gate = int(2.5 * 48000)
    pk = e = fb = 0.0; e1 = 0.0
    for i in range(int(2.5 * 48000)):
        y = v.tick()
        if i >= 96000: pk = max(pk, abs(y)); e += y * y; fb = max(fb, abs(v.fb))
        if 2400 <= i < 12000: e1 += y * y
    return dict(body=M.BODIES[body], dec=dec, fdbk=fd, char=char, rms_early=(e1 / 9600) ** 0.5, peak_late=pk, rms_late=(e / 24000) ** 0.5, body_late=fb)
jobs = [(b, d, f, c) for b in (0, 2, 4) for d in (40, 80, 127) for c in (20, 0) for f in (0, 1, 2, 4, 8, 16, 32, 64, 127)]
with Pool(2) as p: r = p.map(one, jobs)
json.dump(r, open("docs/audit/data/r58_f2_fdbk.json", "w"), indent=0)
for b in ("BAR", "STRING", "MODAL"):
    for d in (40, 80, 127):
        for c in (20, 0):
            print(b, "DEC", d, "CHAR", c, " ".join(f"F{x['fdbk']}:{x['rms_late']:.3g}" for x in r if x["body"] == b and x["dec"] == d and x["char"] == c))
