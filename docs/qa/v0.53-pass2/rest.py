import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "src"))
import numpy as np
from dnfw.junction import live as LV, bench as DB
orig = LV.Voice.trig
def run(ty, kw, nb, mode):
    def trig(self, kn, note, vel):
        orig(self, kn, note, vel)
        if mode == "net": self.mon = False
        if mode == "metal": self.mnq = True
    LV.Voice.trig = trig
    kn = LV.knobs(ty, **kw); v = LV.Voice(); pk, st = [], []
    for b in range(nb):
        o = v.block(kn, trig=(b == 0)); pk.append(float(np.abs(o).max())); st.append((v.on, v.mnq))
    LV.Voice.trig = orig
    return np.array(pk), st
db = lambda x: 20*np.log10(np.maximum(x, 1e-9))
for kw in ({}, {"OPEN": 127, "DEC": 127}, {"QUAL": 0}):
    nb = 3000
    net, _ = run("HAT", kw, nb, "net"); met, _ = run("HAT", kw, nb, "metal"); both, st = run("HAT", kw, nb, "both")
    rest = next((b for b, s in enumerate(st) if s[1]), None); off = next((b for b, s in enumerate(st) if not s[0]), None)
    d = db(net) - db(met)
    def first_under(x):
        for b in range(nb):
            if np.all(d[b:b+30] < x) and met[b] > 0: return b
    print("HAT", kw, "network rests at block", rest, "voice ends at block", off, "(1,500 blocks a second)")
    print("   network peak minus METAL peak, dB, at blocks 0,1,2,4,8,16,32,64,128,256:", [round(float(d[b]),1) for b in (0,1,2,4,8,16,32,64,128,256)])
    print("   network stays 30 / 40 / 60 dB under METAL from block:", first_under(-30), first_under(-40), first_under(-60))
# steps: a block with the network running and one with it at rest (run mode), HAT default
d = DB.Dsp(); kn = [int(x) for x in LV.knobs("HAT")]; words = DB.knobs_words(kn); st = []
for b in range(260):
    fr = DB.Frame(); fr.dd(0, words, 60.0, b == 1); d.block(fr, [0]); st.append(d.steps)
print("HAT default steps a block: strike", st[1], "block 5", st[5], "block 100", st[100], "block 150", st[150], "block 200", st[200], "block 250", st[250])
