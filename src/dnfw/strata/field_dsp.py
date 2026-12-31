"""STRATA FIELD on the DSP: field.Field in program.TG's compiler, bit for bit (test_strata_field). In only with program.FIELD.
The voice's words f*, the partial's fenv, ftg, fkick, ffall (its envelope's fall a block, or log2 of it for AFTERIMAGE, whose fall follows FLOW)."""
from __future__ import annotations

from . import field as FD


class FieldGen:
    def f_u(self, name: str) -> None:
        """c(NAME) = the events' generator, 0 .. 1"""
        from .program import Fn, Kc
        self.set(self.c(name), Fn("tfu", Kc(0.0)))

    def f_choice(self) -> None:
        """after the knobs: ffld = 1 if the track's mark says FIELD; its events begin at the note, or at the block it comes in under one"""
        from . import machines as SM
        from .program import PP
        from ..fascia import machines as FM
        p, C = self.p, self.L.C
        slot = next(s[1] for s in FM.SLOTS.values() if s[0] == SM.FIELD_RECORD)
        assert slot == SM.FIELD_SLOT
        p.ld(10, C["k146"])
        PP.half(p, 4, 168 + 2 * slot, 10)
        p.iconst(12, SM.FIELD_MARK)
        p.iconst(0, 0)
        p.if_(4, "EQ", 12, lambda: p.iconst(0, 1), kind="i")
        p.st(C["ffld"], 0)

    def f_begin(self) -> None:
        """the render's start: a change of the choice under the note lets every partial slew (es 2, live); field.Field.note if FIELD is on and this
        note's events have not begun"""
        from .program import k
        p = self.p

        def turned():
            self.ld(0, self.ci("ffld"))
            self.ld(1, self.Vi("fwas"))
            p.if_(0, "NE", 1, lambda: self.recs(lambda: self.set(self.R("es"), k(2.0))), kind="i")
        self.cmp(self.V("t"), "GT", k(0.0), turned)
        self.icmp(self.ci("ffld"), "NE", 0, lambda: self.icmp(self.Vi("fwas"), "EQ", 0, lambda: self.rt("st_fnote", self.f_note)))
        self.ld(0, self.ci("ffld"))
        self.st(self.Vi("fwas"), 0)

    def f_note(self) -> None:
        """field.Field.note (after the voice's own seeding: nrng holds eseed's word)"""
        from .program import k
        p, V, R = self.p, self.V, self.R
        self.ld(0, self.Vi("eseed"))
        p.iconst(12, FD.SEED_XOR)
        self.xor(0, 0, 12)
        self.st(self.Vi("frng"), 0)
        self.set(V("fen"), k(1.0))
        self.set(V("fnext"), k(2.0))
        for w in ("fd", "fge", "fgt"):
            self.fz(V(w))
        self.set(V("fkm"), k(-9.0))                         # (no mass and no FLOW is that: the powers are worked out at the first block)
        self.set(V("fkf"), k(-9.0))
        self.iset(self.Vi("fref"), 0)
        for h in range(3):
            self.iset(self.Vi("fans", h), -1)
            self.fz(V("fans", 3 + h))
            self.iset(self.Vi("fans", 6 + h), 0)

        def one(j):
            for w in ("fenv", "ftg", "fkick"):
                self.fz(R(w))
            self.set(R("ffall"), k(FD.FALL_L2[j] if j % 3 == 2 else FD.FALL[j]))
        self.f_each(one)

    def f_each(self, body) -> None:
        """BODY(j) emitted once a partial, I3 its record: for constants of its own (the note only)"""
        from .program import N, RW, VOICE
        p, C = self.p, self.L.C
        for j in range(N):
            p.ld(12, C["vba"])
            p.iconst(13, 4 * (VOICE["rec"] + RW * j))
            p.iop(12, 12, "+", 13)
            p.seti(3, 12)
            body(j)

    def f_groups(self, body) -> None:
        """BODY(g) for the partials 0 .. 11 in order, g = j % 3 known when emitted, I3 the record"""
        from .program import N, RW, VOICE
        p, C = self.p, self.L.C
        p.ld(12, C["vba"])
        p.iconst(13, 4 * VOICE["rec"])
        p.iop(12, 12, "+", 13)
        p.st(C["rp"], 12)
        p.iconst(0, N // 3)
        p.st(C["cnt1"], 0)

        def three():
            for g in range(3):
                self.ptr(3, "rp")
                body(g)
                self.bump("rp", 4 * RW)
        self.ivloop("cnt1", three)

    def f_lift(self) -> None:
        """the pitch loop, one partial (not the first): lr + (d kick) depth"""
        from .program import k
        p, V, R, c = self.p, self.V, self.R, self.c
        self.set(R("lr"), R("lr") + (V("fd") * R("fkick")) * c("fdep"))
        self.f_turn()

    def f_turn(self) -> None:
        """fdep, fdep1, fdep2 round by one: the next partial's depth"""
        c = self.c
        self.ld(0, c("fdep"))
        self.ld(1, c("fdep1"))
        self.ld(2, c("fdep2"))
        self.st(c("fdep"), 1)
        self.st(c("fdep1"), 2)
        self.st(c("fdep2"), 0)

    def f_depths(self) -> None:
        """before the pitch loop, for its first call at partial 1"""
        from .program import k
        for w, g in (("fdep", 1), ("fdep1", 2), ("fdep2", 0)):
            self.set(self.c(w), k(FD.KICK[g]))

    def f_ans(self, h_word: str) -> None:
        """I0 = the answer H's three words' first (fans: the wait x 3, the strength x 3, the partial x 3)"""
        from .program import VOICE
        p, C = self.p, self.L.C
        p.ld(0, C[h_word])
        p.lsh(0, 0, 2)
        p.ld(12, C["vba"])
        p.iop(0, 12, "+", 0)
        p.iconst(12, 4 * VOICE["fans"])
        p.iop(0, 12, "+", 0)
        p.seti(0, 0)

    def f_hit(self) -> None:
        """field.Field.hit: the partial fj, the strength fst, the energy's share fcost"""
        from .program import k, mx, Mv
        p, C, c, V, q, O = self.p, self.L.C, self.c, self.V, self.q, self.O
        self.f_u("fu")                                      # (a leaf: before I0 is set)
        p.ld(0, C["fj"])
        self.rec_addr(0)
        p.seti(0, 0)
        self.cmp(O("ftg"), "LT", c("fst"), lambda: self.set(O("ftg"), c("fst")))
        self.set(O("fkick"), ((c("fu") * k(1.4) - k(0.4)) * c("fst")) * (k(0.15) + k(0.85) * q("TURB")))
        p.ldi(1, self._pr("nxa"), 0)                        # 4 x its partner
        p.lsh(1, 1, -2)
        p.ifz(1, "EQ", lambda: p.iconst(1, 1))
        p.st(C["fk"], 1)
        p.ld(0, C["fj"])
        self.f_mod3(0)
        p.iconst(1, 2)
        p.if_(0, "EQ", 1, lambda: self.cmp(V("fgt"), "LT", c("fst"), lambda: self.set(V("fgt"), c("fst"))), kind="i")
        self.set(V("fen"), mx(V("fen") - c("fst") * c("fcost"), k(0.0)))    # (it never passes 1 going down)
        self.f_u("fu")

        def answer():
            self.f_u("fu")
            p.ld(0, C["fk"])
            self.f_mod3(0)
            p.st(C["fh"], 0)
            self.set(c("fspan"), k(FD.SPAN[0]))
            self.icmp(self.ci("fh"), "EQ", 1, lambda: self.set(c("fspan"), k(FD.SPAN[1])))
            self.icmp(self.ci("fh"), "EQ", 2, lambda: self.set(c("fspan"), k(FD.SPAN[2])))
            self.to_int("fw", ((c("fu") * (k(0.36) + k(0.64) * c("fu"))) * c("fspan")) * (k(0.45) + k(1.6) * q("SPRD")))
            p.ld(0, C["fw"])
            p.iconst(12, 3)
            p.iop(0, 12, "+", 0)
            p.st(C["fw"], 0)
            self.f_ans("fh")

            def new():
                p.ld(0, C["fw"])
                p.sti(0, 0, 0)
                p.ld(0, C["fk"])
                p.sti(6, 0, 0)
                self.set(Mv("i", 0, 3), c("fst") * (k(0.62) + k(0.33) * q("COHE")))

            def sooner():
                p.ldi(0, 0, 0)
                p.ld(1, C["fw"])
                p.iop(0, 0, "MIN", 1)
                p.sti(0, 0, 0)
                self.set(Mv("i", 0, 3), mx(Mv("i", 0, 3), c("fst") * k(0.7)))
            self.icmp(Mv("i", 0, 0, isint=True), "LT", 0, new, sooner)
        self.cmp(c("fu"), "LT", (q("COHE") * (k(2.0) - q("COHE"))) * k(0.93),
                 lambda: self.cmp(c("fst"), "GT", k(0.12), answer))

    def _pr(self, name: str) -> int:
        from .program import PR
        return PR[name]

    def f_mod3(self, r: int) -> None:
        """Rr = Rr mod 3 (0 .. 11; uses R12, R13): r - 3 ((r x 11) >> 5)"""
        p = self.p
        p.iconst(12, 11)
        p.mul_ssi(13, r, 12)
        p.lsh(13, 13, -5)
        p.iconst(12, 3)
        p.mul_ssi(13, 13, 12)
        p.iop(r, r, "-", 13)

    def f_events(self) -> None:
        """field.Field.block, after the levels (tgt: the partials' targets before the events)"""
        from .program import k
        c, V, q = self.c, self.V, self.q
        self.set(c("fx"), k(1.0) - q("EROD"))
        self.set(c("ft"), k(1.0) - (c("fx") * c("fx")) * (k(0.516) + k(0.484) * c("fx")))
        self.set(V("fd"), V("fd") + (c("ft") - V("fd")) * k(0.06))
        go = lambda: self.rt("st_field", self.f_go)                          # noqa: E731
        self.cmp(c("ft"), "GT", k(0.0), go, lambda: self.cmp(V("fd"), "LT", k(1e-4), lambda: self.fz(V("fd")), go))

    def f_go(self) -> None:
        from .program import k, mx, recip, exp2f, N
        from . import live as LV
        p, C, c, V, R, q = self.p, self.L.C, self.c, self.V, self.R, self.q
        self.set(c("fact"), k(1.0))
        self.cmp(c("setl"), "LT", k(0.0), lambda: self.set(c("fact"), k(1.0) + (c("setl") * (k(1.0) - V("se"))) * k(0.97)),
                 lambda: self.cmp(c("setl"), "GT", k(0.0), lambda: self.set(
                     c("fact"), (k(1.0) - (c("setl") * V("se")) * k(0.9)) + (c("setl") * (k(1.0) - V("se"))) * k(1.2))))
        self.set(c("frate"), (k(0.35) * exp2f(q("FLOW") * k(7.2))) * c("fact"))
        self.set(V("fen"), V("fen") + ((k(1.0) - V("fen")) * k(LV.BDT)) * recip(k(1.5) - k(1.25) * q("FLOW")))
        self.icmp(self.Vi("fref"), "GT", 0, lambda: self.f_dec(self.Vi("fref")))
        hit = lambda: self.rt("st_hit", self.f_hit)                          # noqa: E731
        for h in range(3):
            self.ld(0, self.Vi("fans", h))
            p.st(C[("fs0", "fs1", "fs2")[h]], 0)
        for h in range(3):
            def due(h=h):
                self.iset(self.Vi("fans", h), -1)

                def strike():
                    self.set(c("fst"), self.f_min1(V("fans", 3 + h)) * (k(0.35) + k(0.65) * V("fen")))
                    self.ld(0, self.Vi("fans", 6 + h))
                    p.st(C["fj"], 0)
                    self.set(c("fcost"), k(0.17 * 0.55))
                    hit()
                self.cmp(V("fen"), "GT", k(0.06), lambda: self.cmp(c("ft"), "GT", k(0.0), strike))
            w = self.ci(("fs0", "fs1", "fs2")[h])
            self.icmp(w, "GT", 0, lambda h=h: self.f_dec(self.Vi("fans", h)), lambda: self.icmp(w, "EQ", 0, due))
        self.set(V("fnext"), V("fnext") - c("frate") * k(LV.BDT))

        def turn():
            self.f_u("fu")
            self.set(c("fx"), q("TURB") * k(0.9))
            self.set(V("fnext"), (k(1.0) - c("fx")) + c("fx") * ((c("fu") * (k(FD.WAIT[0]) + k(FD.WAIT[1]) * c("fu"))) * recip(k(FD.WAIT[2]) - c("fu"))))

            def ready():
                self.f_u("fu")
                self.cmp(c("fu"), "LT", k(0.25) + k(0.75) * V("fen"), strike)

            def strike():
                p.iconst(0, 6)                              # up to six looks for a partial that sounds
                p.st(C["fw"], 0)

                def look():
                    def pick():
                        self.f_u("fu")
                        self.to_int("fj", c("fu") * k(N - 1))
                        p.ld(0, C["fj"])
                        p.iconst(12, 1)
                        p.iop(0, 12, "+", 0)
                        p.st(C["fj"], 0)
                        self.f_dec(self.ci("fw"))
                        p.ld(0, C["fj"])
                        self.rec_addr(0)
                        p.seti(0, 0)
                        self.cmp(self.O("tgt"), "GT", k(1e-4), lambda: self.iset(self.ci("fw"), 0))
                    self.icmp(self.ci("fw"), "GT", 0, pick)
                p.iconst(0, 6)
                p.st(C["cnt1"], 0)
                self.ivloop("cnt1", look)
                self.f_u("fu")
                self.set(c("fst"), (k(0.35) + k(0.65) * c("fu")) * (k(0.3) + k(0.7) * V("fen")))
                self.set(c("fcost"), k(0.17))
                hit()
                self.iset(self.Vi("fref"), 3)
            self.cmp(c("ft"), "GT", k(0.0), lambda: self.icmp(self.Vi("fref"), "EQ", 0, ready))
        self.cmp(V("fnext"), "LE", k(0.0), turn)
        # the envelopes and the partials' targets under them, in one pass
        def falls():
            self.set(V("fkf"), q("FLOW"))
            self.set(c("fwide"), recip(k(0.5) + k(1.6) * (k(1.0) - q("FLOW"))))
            self.f_groups(lambda g: self.set(R("fnow"), exp2f(R("ffall") * c("fwide"))) if g == 2 else None)
        self.cmp(V("fkf"), "NE", q("FLOW"), falls)
        self.set(c("fm85"), mx(c("mass"), k(0.0)) * k(0.85))

        def powers():
            self.set(V("fkm"), c("fm85"))
            self.recs(lambda: self.set(R("fpow"), exp2f(c("fm85") * R("l2k")) - k(1.0)))
        self.cmp(V("fkm"), "NE", c("fm85"), powers)
        self.set(V("fgt"), V("fgt") * k(FD.FALL2))
        self.f_follow(V("fge"), V("fgt"), FD.RISE[2])
        self.set(c("fdry"), k(1.0) - V("fd"))
        self.set(c("fduck"), k(FD.LOW[1]) * (k(1.0) - k(0.6) * V("fge")))
        self.fz(c("fmost"))

        def each(g):
            if g == 2:
                self.set(R("ftg"), R("ftg") * R("fnow"))
            else:
                self.set(R("ftg"), R("ftg") * R("ffall"))
            self.f_follow(R("fenv"), R("ftg"), FD.RISE[g])
            self.set(R("fkick"), R("fkick") * k(FD.KFALL[g]))
            self.set(c("fmost"), mx(c("fmost"), R("fenv")))

            def shape():
                low = c("fduck") if g == 1 else k(FD.LOW[g])
                self.set(c("fx"), R("tgt") * (c("fdry") + V("fd") * (low + k(FD.HIGH[g]) * R("fenv"))))
                self.set(R("tgt"), c("fx") * (k(1.0) + V("fd") * R("fpow")))
            if g == 0:
                self.icmp(self.Ri("nz"), "NE", 0, shape)
            else:
                shape()
        self.f_groups(each)
        self.set(self.R0("tgt", 0), self.R0("tgt", 0) * (k(1.0) - V("fd") * (k(0.9) + k(0.05) * c("fmost"))))

    def f_follow(self, env, tg, rise) -> None:
        from .program import k
        self.set(self.c("fgap"), tg - env)
        self.cmp(self.c("fgap"), "GT", k(0.0), lambda: self.set(env, env + self.c("fgap") * k(rise)),
                 lambda: self.set(env, env + self.c("fgap") * k(FD.DROP)))

    def f_dec(self, m) -> None:
        p = self.p
        self.ld(0, m)
        p.iconst(12, 1)
        p.iop(0, 0, "-", 12)
        self.st(m, 0)

    def f_min1(self, m):
        """clip01 of a strength (never under 0): c(fx)"""
        from .program import k
        self.set(self.c("fx"), m)
        self.cmp(self.c("fx"), "GT", k(1.0), lambda: self.set(self.c("fx"), k(1.0)))
        return self.c("fx")
