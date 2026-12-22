"""JUNCTION CYMBAL 2 on the DSP: cym2_live bit for bit. Its words lie over the network's (VOICE from "v" on) while a cymbal rings (MET's `cy`);
its 32-sample buffers after them, in the voice's fast copy. Five short passes, each with its words in registers."""
from __future__ import annotations

from ..fascia import program as FP_
from ..fascia.program import BLOCK, BUFFERS, Mv, St, mn
from ..fascia2 import live as F2
from ..organ.program import exp2f, sin_turns
from . import cym2_live as CL
from . import program as JP

VOICE = JP.VOICE
CY = St().w("t", "st", "shp", "lo", "lb", "hl", "hb", "dc", "elo", "ehi", "shim", "ch", "g2", "g3", "f_lo", "f_hi", "q_lo", "q_hi", "a_lo", "tin", "coup",
            "dp", "dn", "k_lo", "k_hi", "stick", "p1", "p2", "p3", "x", "y", "z", "fa", "fb")
CY.w("ph", n=CL.N).w("inc", n=CL.N).w("sets", n=2 * CL.N)
CY_KEPT = CY.n                                              # the words that last from block to block
CY.w("s", n=BLOCK).w("hi", n=BLOCK).w("low", n=BLOCK).w("raw", n=BLOCK)
AT = VOICE["v"]
assert AT + CY.n <= JP.VOICE_WORDS, (AT + CY.n, JP.VOICE_WORDS)
k = JP.k


class Cym:
    def __init__(self, g):
        self.g, self.p, self.L = g, g.p, g.L

    def H(self, name, j=0, isint=False):
        return Mv("i", 2, AT + CY[name] + j, isint=isint)

    def at(self, name, j=0) -> int:
        return self.L.vl1 + 4 * (AT + CY[name] + j)

    def ptr(self, i, name) -> None:
        self.p.iconst(12, self.at(name))
        self.p.seti(i, 12)

    # -- a hit ------------------------------------------------------------------------------------------
    def hit(self) -> None:
        """cym2_live.Voice.trig"""
        g, H, c, e, on = self.g, self.H, self.g.c, self.g.e, self.g.V("on")
        g.icmp(g.M("cy", isint=True), "EQ", 0, lambda: g.iset(on, 0))       # what rang was the network: its words are not ours
        g.iset(g.M("cy", isint=True), 1)
        g.icmp(on, "EQ", 0, self.start)
        q = lambda j: e(j) * k(JP.LV.INV127)                                 # noqa: E731
        set_, x, y, z = g.set, H("x"), H("y"), H("z")
        set_(z, k(CL.BASE_L2) + (((c("nn") - k(60.0)) + (e(1) - k(64.0))) * k(1.0 / 12.0)))
        set_(x, q(6))
        for j, (a, b) in enumerate(zip(*CL.L2)):
            set_(H("inc", j), mn(exp2f(z + (k(a) + x * k(CL.F(b - a)))), k(CL.INC_TOP)))
        set_(H("shim"), q(5) * k(CL.SHIM_K))
        set_(H("ch"), q(8) * k(CL.CHAOS_K))
        set_(H("g3"), q(11) * k(2.0 / CL.N))
        set_(H("g2"), k(2.0 / CL.N) - H("g3"))
        set_(y, q(10))                                                       # CAP
        set_(x, ((k(0.5) - q(9)) * k(2.0)) + ((k(0.5) - y) * k(1.2)))
        set_(x, exp2f(x + k(CL.F(CL.np.log2(2500.0 / (2.0 * CL.FS))))))
        set_(H("f_lo"), k(2.0) * sin_turns(mn(x, k(0.1))))
        set_(H("tin"), q(4))
        set_(x, (x * k(4800.0 / 2500.0)) * (k(1.0) + k(0.6) * H("tin")))
        set_(H("f_hi"), k(2.0) * sin_turns(mn(x, k(0.1))))
        set_(H("tin"), k(0.15) + k(0.7) * H("tin"))
        set_(x, q(7))
        set_(H("q_hi"), k(1.0 / 1.5) * exp2f(k(-2.9) * (x * x)))
        set_(H("a_lo"), k(1.0))

        def plunk():
            set_(H("q_hi"), H("q_hi") * k(0.3))
            set_(H("a_lo"), k(CL.PLUNK_IN))
            set_(H("f_lo"), k(2.0) * sin_turns(mn(exp2f(z) * k(2.0 ** -33), k(0.1))))
        g.cmp(e(7), "GT", k(96.0), plunk)
        set_(H("q_lo"), H("q_hi") * (k(1.0) - k(0.33) * y))
        set_(H("coup"), q(12))
        set_(x, q(13))
        set_(H("dp"), x * k(2.0))
        set_(H("dn"), x * k(-0.3))
        set_(y, k(0.4) * q(16))                                              # QNTY
        set_(y, (k(1.0) - y) + y * c("vv"))
        set_(x, exp2f(k(4.0) - k(5.0) * q(3)))
        set_(x, x * (k(2.0) - y))
        set_(H("k_lo"), exp2f(x * k(-9.966 / CL.FS)))
        set_(H("k_hi"), exp2f((x * (k(3.0) - k(2.0) * q(14))) * k(-9.966 / CL.FS)))
        set_(H("stick"), (e(2) * k(2.0 / 127.0)) * c("vv"))
        set_(x, k(1.0) - q(20))                                              # MORPH
        for n in ("lo", "lb", "hl", "hb"):
            set_(H(n), H(n) * x)
        set_(x, q(15) * k(CL.PROBE_OWN))

        def under():
            set_(H("p1"), k(1.5) * (k(1.0) - x))
            set_(H("p2"), x)
            g.fz(H("p3"))

        def over():
            set_(y, mn((x - k(1.0)) * k(100.0 / 27.0), k(1.0)))
            g.fz(H("p1"))
            set_(H("p2"), k(1.0) - y)
            set_(H("p3"), k(0.8) * y)
        g.cmp(x, "LE", k(1.0), under, over)
        set_(H("elo"), c("vv"))
        set_(H("ehi"), c("vv"))
        g.iset(H("t", isint=True), 0)
        g.iset(on, 1)

    def start(self) -> None:
        g, H = self.g, self.H
        for j, x in enumerate(CL.PH0):
            g.iset(H("ph", j, isint=True), x)
        for n in ("shp", "lo", "lb", "hl", "hb", "dc"):
            g.fz(H(n))
        g.iset(H("st", isint=True), self.at("sets", CL.N))

    # -- a block ----------------------------------------------------------------------------------------
    def block(self) -> None:
        g, p, H = self.g, self.p, self.H
        self.rates()
        self.oscillators()
        g.icmp(H("t", isint=True), "LT", CL.STICK, self.stick, self.no_stick)
        self.low()
        self.high()
        self.mix()
        self.out()

        def rest():
            g.iset(g.V("on"), 0)
        g.icmp(H("t", isint=True), "GE", CL.STICK, lambda: g.cmp(H("y"), "LT", k(CL.REST), rest))

    def rates(self) -> None:
        """the two sets of increments: SHIM's slow detune, CHAOS's trigger down and up"""
        g, p, H = self.g, self.p, self.H
        g.set(H("shp"), H("shp") + k(CL.SHIM_INC))
        g.cmp(H("shp"), "GE", k(1.0), lambda: g.set(H("shp"), H("shp") - k(1.0)))
        g.set(H("x"), H("shim") * sin_turns(H("shp")))
        for j, sgn in enumerate((-1, 1)):
            g.set(H("y"), k(1.0) - H("ch") if sgn < 0 else k(1.0) + H("ch"))
            g.set(H("fa"), H("y") * (k(1.0) - H("x")))
            g.set(H("fb"), H("y") * (k(1.0) + H("x")))
            self.g.ld(4, H("fa"))
            self.g.ld(5, H("fb"))
            self.ptr(4, "inc")
            if not j:
                self.ptr(1, "sets")
            for m in range(CL.N):
                p.ldpost(0, 4)
                p.fop(0, 0, "*", 5 if m & 1 else 4)
                p.trunc(0, 0)
                p.stpost(1, 0)

    def oscillators(self) -> None:
        """pass 1: the phases in PH's registers (the loop's count takes R0 and R12), the set in use in R11; s to its buffer"""
        g, p, H = self.g, self.p, self.H
        PH = (6, 1, 2, 3, 4, 5)
        for m in range(CL.N):
            g.ld(PH[m], H("ph", m, isint=True))
        for r, x in ((7, H("g2")), (8, H("g3"))):
            g.ld(r, x)
        g.ld(11, H("st", isint=True))
        p.fconst(9, float(CL.G1))
        p.fconst(10, float(CL.TH))
        self.ptr(1, "s")

        def one():
            for d, (a, b, c_) in ((13, (0, 2, 4)), (14, (1, 3, 5))):
                p.lsh(d, PH[a], -31)
                for q in (b, c_):
                    p.lsh(12, PH[q], -31)
                    p.iop(d, d, "+", 12)
            p.iconst(12, 0)
            p.float_(13, 13, 12)
            p.float_(14, 14, 12)
            p.fop(13, 13, "*", 9)
            p.fconst(0, float(CL.C0))
            p.fop(13, 0, "-", 13)
            p.fop(14, 14, "*", 7)
            p.fop(13, 13, "-", 14)
            p.xor(15, PH[0], PH[1], 12)
            p.lsh(15, 15, -31)
            for a, b in ((2, 3), (4, 5)):
                p.xor(14, PH[a], PH[b], 12)
                p.lsh(14, 14, -31)
                p.iop(15, 15, "+", 14)
            p.iconst(12, 0)
            p.float_(15, 15, 12)
            p.fop(15, 15, "*", 8)
            p.fop(13, 13, "-", 15)
            p.stpost(1, 13)
            p.fabs(14, 13)
            p.if_(14, "GT", 10, lambda: p.ifz(13, "LT", lambda: p.iconst(11, self.at("sets")), lambda: p.iconst(11, self.at("sets", CL.N)), kind="f"))
            p.seti(4, 11)
            for m in range(CL.N):
                p.ldpost(12, 4)
                p.iop(PH[m], 12, "+", PH[m])
        p.loop(self.L.C["cnt0"], BLOCK, one)
        for m in range(CL.N):
            g.st(H("ph", m, isint=True), PH[m])
        g.st(H("st", isint=True), 11)

    def no_stick(self) -> None:
        p = self.p
        self.ptr(1, "hi")
        p.iconst(0, 0)
        p.loop(self.L.C["cnt0"], BLOCK, lambda: p.stpost(1, 0))

    def stick(self) -> None:
        """hi = the stick's noise, falling over STICK samples; t on"""
        g, p, H = self.g, self.p, self.H
        self.ptr(4, "hi")

        def one():
            g.ld(0, H("t", isint=True))
            p.iconst(12, 0)
            p.float_(0, 0, 12)
            g.st(H("x"), 0)
            g.set(Mv("i", 4, 0), (H("stick") * (k(1.0) - H("x") * k(CL.STICK_K))) * JP.Fn_bm())
            p.ldpost(0, 4)
            g.ld(13, H("t", isint=True))
            p.iconst(12, 1)
            p.iop(13, 13, "+", 12)
            g.st(H("t", isint=True), 13)
        p.loop(self.L.C["cnt0"], BLOCK, one)

    def low(self) -> None:
        """pass 2: s to raw (its envelope on) and low (the band-pass)"""
        g, p, H = self.g, self.p, self.H
        regs = {"lo": 0, "lb": 1, "elo": 2, "k_lo": 3, "a_lo": 4, "f_lo": 5, "q_lo": 6}
        for n, r in regs.items():
            g.ld(r, H(n))
        self.ptr(1, "s")
        low, raw = CY["low"] - CY["s"], CY["raw"] - CY["s"]

        def one():
            p.ldi(7, 0, 1)
            p.fop(7, 7, "*", 2)                    # x
            p.fop(2, 2, "*", 3)
            p.sti(raw, 1, 7)
            p.fop(7, 7, "*", 4)
            p.fop(7, 7, "-", 0)
            p.fop(8, 6, "*", 1)
            p.fop(7, 7, "-", 8)
            p.fop(7, 5, "*", 7)
            p.fop(1, 1, "+", 7)
            p.fop(8, 5, "*", 1)
            p.fop(0, 0, "+", 8)
            p.sti(low, 1, 1)
            p.ldpost(7, 1)
        p.loop_par(10, BLOCK, one, one=11)
        for n in ("lo", "lb", "elo"):
            g.st(H(n), regs[n])

    def high(self) -> None:
        """pass 3: s, the stick (in hi) and COUP's share of the low band to hi"""
        g, p, H = self.g, self.p, self.H
        regs = {"hl": 0, "hb": 1, "ehi": 2, "k_hi": 3, "coup": 4, "f_hi": 5, "q_hi": 6}
        for n, r in regs.items():
            g.ld(r, H(n))
        self.ptr(1, "s")
        low, hi = CY["low"] - CY["s"], CY["hi"] - CY["s"]

        def one():
            p.ldi(7, 0, 1)
            p.ldi(9, hi, 1)
            p.fop(7, 7, "*", 2)
            p.fop(2, 2, "*", 3)
            p.fop(7, 7, "+", 9)
            p.ldi(9, low, 1)
            p.fop(9, 4, "*", 9)
            p.fop(7, 7, "+", 9)                    # u
            p.fop(7, 7, "-", 0)
            p.fop(8, 6, "*", 1)
            p.fop(7, 7, "-", 8)
            p.fop(7, 5, "*", 7)
            p.fop(1, 1, "+", 7)
            p.fop(8, 5, "*", 1)
            p.fop(0, 0, "+", 8)
            p.sti(hi, 1, 1)
            p.ldpost(7, 1)
        p.loop_par(10, BLOCK, one, one=11)
        for n in ("hl", "hb", "ehi"):
            g.st(H(n), regs[n])

    def mix(self) -> None:
        """pass 4: the diode and PROBE, to s"""
        g, p, H = self.g, self.p, self.H
        for n, r in {"tin": 1, "dp": 2, "dn": 3, "p1": 4, "p2": 5, "p3": 6}.items():
            g.ld(r, H(n))
        p.fconst(7, 0.0)
        self.ptr(1, "s")
        low, hi, raw = (CY[n] - CY["s"] for n in ("low", "hi", "raw"))

        def one():
            p.ldi(0, low, 1)
            p.ldi(8, hi, 1)
            p.fop(8, 8, "*", 1)
            p.fop(8, 0, "+", 8)                    # y
            p.fop(9, 8, "MAX", 7)
            p.fop(12, 8, "MIN", 7)
            p.fop(9, 9, "*", 9)
            p.fop(9, 9, "*", 2)
            p.fop(12, 12, "*", 12)
            p.fop(12, 12, "*", 3)
            p.fop(8, 8, "+", 9)
            p.fop(8, 8, "+", 12)
            p.fop(0, 0, "*", 4)
            p.fop(8, 8, "*", 5)
            p.fop(0, 0, "+", 8)
            p.ldi(9, raw, 1)
            p.fop(9, 9, "*", 6)
            p.fop(0, 0, "+", 9)
            p.stpost(1, 0)
        p.loop_par(10, BLOCK, one, one=11)

    def out(self) -> None:
        """pass 5: the DC off, fascia2.live.soft, to the slot's buffer; the block's peak in y"""
        g, p, H, L = self.g, self.p, self.H, self.L
        p.ld(9, L.t_word)
        p.lsh(12, 9, 2)
        p.iconst(11, BUFFERS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.seti(4, 0)
        self.ptr(1, "s")
        g.ld(1, H("dc"))
        p.fconst(2, float(CL.DC_K))
        p.fconst(3, -float(F2.SOFT_TOP))
        p.fconst(4, float(F2.SOFT_TOP))
        for r, x in zip((5, 6, 7, 8), F2.SOFT_C):
            p.fconst(r, float(x))
        p.fconst(9, 0.0)
        p.fconst(14, float(CL.OUT_IN))
        p.fconst(15, float(CL.OUT_G))

        def one():
            p.ldpost(0, 1)
            p.fop(12, 0, "-", 1)
            p.fop(12, 12, "*", 2)
            p.fop(1, 1, "+", 12)
            p.fop(0, 0, "-", 1)
            p.fop(0, 0, "*", 14)
            p.fop(0, 0, "MAX", 3)
            p.fop(0, 0, "MIN", 4)
            p.fop(12, 0, "*", 0)
            p.fop(13, 8, "*", 12)
            for r in (7, 6, 5):
                p.fop(13, 13, "+", r)
                if r != 5:
                    p.fop(13, 13, "*", 12)
            p.fop(0, 0, "*", 13)
            p.fop(0, 0, "*", 15)
            p.fabs(12, 0)
            p.fop(9, 9, "MAX", 12)
            p.stpost(4, 0)
        p.loop_par(10, BLOCK, one, one=11)
        g.st(H("dc"), 1)
        g.st(H("y"), 9)
        if JP.LV.RETRIG_FADE:
            g.st(g.M("xl"), 0)                     # (a KICK struck on it fades from its last sample)
        if JP.DEADLINE:
            g.st(g.M("dl"), 0)
