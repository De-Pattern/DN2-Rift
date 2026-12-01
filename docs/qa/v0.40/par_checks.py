"""REVIEW-v0.40 (second firing): dsl.par / loop_par in run mode: the read-before-write rule and the asserts'
negative controls. usage: PYTHONPATH=<tree>/src python par_checks.py"""
from dnfw.perc import dsl
def P():
    p = dsl.Prog("run"); return p
ok = []
p = P()
for k, v in ((0, 2.0), (4, 3.0), (5, 3.0), (8, 10.0), (9, 100.0), (12, 1.0), (14, 1.0)): p.setF(k, v)
p.par(("*", 9, 0, 5), ("+", 8, 9, 14))                      # F9 = 2*3; F8 = OLD F9 + 1
ok.append(("the ALU reads the old product register", p.F(9) == 6.0 and p.F(8) == 101.0))
p = P(); p.i[4] = 0x1000; p.setF(13, 7.0); p.setF(9, 5.0); p.setF(3, 2.0)
p.par(("+", 13, 13, 3), ("st", 4, 13))                      # store the OLD F13, then F13 = 9
ok.append(("a store takes its source before the instruction", dsl.flt(p.mem.get(0x1000)) == 7.0 and p.F(13) == 9.0 and p.i[4] == 0x1004))
def raises(f):
    try: f(); return False
    except AssertionError: return True
ok.append(("control: multiplier operands outside F0..F3 x F4..F7 refused", raises(lambda: P().par(("*", 12, 8, 2), ("+", 8, 9, 14)))))
ok.append(("control: ALU operands outside F8..F11, F12..F15 refused", raises(lambda: P().par(("*", 12, 2, 4), ("+", 8, 0, 14)))))
ok.append(("control: two writes to one register refused", raises(lambda: P().par(("*", 9, 0, 5), ("+", 9, 9, 14)))))
ok.append(("control: a load into a computed register refused", raises(lambda: P().par(("+", 8, 9, 14), ("ld", 8, 4)))))
ok.append(("control: integer subtract with a multiply refused", raises(lambda: P().par(("*", 9, 0, 5), ("i-", 10, 10, 11)))))
def body_bad(p):
    def b(): p.iconst(11, 2)
    return b
p = P(); ok.append(("control: a loop_par body that changes ONE refused", raises(lambda: p.loop_par(10, 4, body_bad(p), one=11))))
p = P(); n = []; p.i[4] = 0x2000; p.r[13] = 5
p.loop_par(10, 3, lambda: n.append(1), one=11, tail=("st", 4, 13))
ok.append(("loop_par runs N turns and its tail stores each turn", len(n) == 3 and p.i[4] == 0x200C and p.mem.get(0x2008) == 5))
import math
p = P(); p.setF(0, float("nan")); p.setF(5, 1.0); p.setF(9, 1.0); p.setF(14, 1.0); p.par(("*", 12, 0, 5))
q = P(); q.setF(0, float("nan")); q.setF(5, 1.0); q.fop(12, 0, "*", 5)
ok.append(("a NaN input gives fop's all-ones word", p.r[12] == q.r[12] == 0xFFFFFFFF))
p = P(); p.setF(0, 3e38); p.setF(5, 10.0); p.par(("*", 12, 0, 5)); q = P(); q.setF(0, 3e38); q.setF(5, 10.0); q.fop(12, 0, "*", 5)
ok.append(("overflow as fop's", p.r[12] == q.r[12]))
p = P(); p.setF(0, 1e-30); p.setF(5, 1e-30); p.par(("*", 12, 0, 5)); q = P(); q.setF(0, 1e-30); q.setF(5, 1e-30); q.fop(12, 0, "*", 5)
ok.append(("underflow as fop's (result word %08x)" % p.r[12], p.r[12] == q.r[12]))
p = P(); p.setF(0, 1e-20); p.setF(5, 1e-20); p.par(("*", 12, 0, 5))
ok.append(("a denormal product is kept as a denormal by the model (word %08x)" % p.r[12], p.r[12] != 0))
for n_, v in ok: print("PASS" if v else "FAIL", n_)
