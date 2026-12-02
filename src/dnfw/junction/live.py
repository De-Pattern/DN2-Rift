"""JUNCTION's voice on the SHARC's arithmetic (float32 after every operation, Ravel's leaves from organ.live): a
charge network a trig injects into. RIFT v0.43, in DIGIDRUM's place (the owner's option b: its type, 22, and its
records; claude/junction-plan.md).

No oscillator, no envelope: nodes hold charge (equal normalized capacitors); each edge is a reactive branch (the
pair's difference voltage and the branch's current rotated by the branch's rate, damped by its loss: energy kept
but for the loss) and, on some edges, a threshold junction (charge moves across once the difference passes the
threshold, and goes on moving until it falls under the lower one: hysteresis; it conserves charge and loses
energy); every node leaks. DROP lets each branch's rate follow the network's stored energy, block by block (an
elastic pitch fall that adds no energy). A probe reads node voltages, branch currents and the junctions' flow;
a DC blocker, a soft saturation (sat(x s) / s: x itself while small) and the type's fixed gain make the output.

Every knob is read at the trig (a hit is one gesture, as DIGIDRUM's own knobs were): the type's table, then
each control's modulation rows (MODS: which parameter, which edges or nodes, how), then page 4's structural
choices. The rotation coefficients are computed once a block (32 samples), as the DSP computes them.
"""
from __future__ import annotations

import numpy as np

from ..organ.live import F, DT, recip, exp2f, sin_turns, xs_bi

FS = 48000
SUB = 32
N_MAX, E_MAX = 8, 12
SQ = F(0.70710678)
INV127 = F(F(1.0) / F(127.0))
IDLE = F(1.0e-5)
DC_R = F(0.99673)
OUT_CEIL = F(0.9)
OUT_IN = F(F(1.0) / F(0.9))                              # the DC blocker's pole (25 Hz)

# TYPE's six choices, in DIGIDRUM's order so an old project's type lands on its kin (owner's option b):
# BD MODERN -> KICK, SD BASIC -> SNARE, SD VINTAGE -> HAT (DIGIDRUM had none), CP VINTAGE -> CLAP,
# CY ALLOY -> CYMBAL, PC CARBON -> TOM
TYPES = ("KICK", "SNARE", "HAT", "CLAP", "CYMBAL", "TOM")
OWN = {"KICK": ("THMP", "DROP", "COMP", "BODY"), "SNARE": ("SNAP", "WOOD", "METL", "WIRE"),
       "HAT": ("OPEN", "WOSH", "METL", "CHIK"), "CLAP": ("CLMP", "REBD", "COMP", "TAIL"),
       "CYMBAL": ("TIN", "SHIM", "SPAN", "RING"), "TOM": ("PAD", "THMP", "RING", "ROOM")}
# SYN2: the display studies' eight, ordered so DIGIDRUM's page-2 defaults (0 64 64 0 64 0 127 100) are good
# settings here (owner, 2026-12-02): slots 1, 4, 6 amounts (0 natural), 2, 3, 5 centred, 7 LEAK (127 = the
# type's own), 8 PROBE (100 = the type's own pickup)
CIRC = {"KICK": ("SAT", "CAP", "IND", "RAIL", "RES", "SAG", "LEAK", "PROBE"),
        "SNARE": ("AVAL", "CAP", "RES", "HYST", "DIOD", "COUP", "LEAK", "PROBE"),
        "HAT": ("AVAL", "CAP", "IND", "BIAS", "RES", "CHAOS", "LEAK", "PROBE"),
        "CLAP": ("AVAL", "CAP", "DIOD", "BIAS", "RES", "HYST", "COUP", "PROBE"),
        "CYMBAL": ("CHAOS", "IND", "CAP", "WARP", "COUP", "DIOD", "LEAK", "PROBE"),
        "TOM": ("SAG", "CAP", "IND", "BODY", "RES", "COUP", "LEAK", "PROBE")}
SHARED = ("QNTY", "POL", "PULS", "SLEW", "MORPH", "LAYER", "MEM", "DIFF")
STRUCT = ("TOPO", "INJ", "JUNC", "PICK", "PITCH", "RAIL", "QUAL", "BEHV")
CHOICES = {"TOPO": ("AUTO", "CHAIN", "RING", "LATT", "BRCH", "BRDG", "LAM"),
           "INJ": ("AUTO", "SINGLE", "DUAL", "OPPOS", "SCATTER"),
           "JUNC": ("AUTO", "DIODE", "TRANS", "SCHMITT", "MIXED"),
           "PICK": ("AUTO", "VOLT", "CURR", "DIFF", "FLUX", "EDGE", "BUS"),
           "PITCH": ("TRACK", "FIXED", "HARM", "INHARM"),
           "RAIL": ("PASSIVE", "LIMITED", "REACT"),
           "QUAL": ("NORM", "ECO"),
           "BEHV": ("AUTO", "DISCH", "AVAL", "COLL", "LTCH")}
# the knobs' defaults: page 1 as DIGIDRUM's (TUNE 64, PNCH 30, DEC 64, the four 64), page 2 DIGIDRUM's own page-2
# defaults, page 3 centred or off, page 4 each first choice
DEF_P1 = (0, 64, 30, 64, 64, 64, 64, 64)
DEF_P2 = (0, 64, 64, 0, 64, 0, 127, 100)
DEF_P3 = (64, 0, 64, 0, 64, 0, 0, 0)
PCT = {"PNCH": F(30.0 / 127.0), "PROBE": F(100.0 / 127.0)}

# -- the six tables (the v1 audition, searched toward measured targets, 2026-12-02; junction/types_v1.json) -----
from . import tables as _T                    # noqa: E402

BASE = _T.BASE


def _q(k):
    return F(F(k) * INV127)


def _c(k):
    return F(F(F(k) - F(64.0)) * F(1.0 / 64.0))


KNOBS = ("TYPE", "TUNE", "PNCH", "DEC", "O1", "O2", "O3", "O4", *(f"E{i + 1}" for i in range(8)), *SHARED, *STRUCT)
CT = {ty: _T.compiled(ty, TYPES, OWN, CIRC, SHARED) for ty in TYPES}


def option(name: str, k: int) -> int:
    n = len(CHOICES[name]) if name in CHOICES else len(TYPES)
    return min((int(k) * n) >> 7, n - 1)


class Hit:
    """a hit's parameters, from the type's compiled table and the 32 knobs at the trig (KN: by KNOBS' order;
    page 4 as 0..127 like the rest)"""

    def __init__(self, kn: list, note: float, vel: float):
        ti = option("TYPE", kn[0])
        ty = TYPES[ti]
        T = CT[ty]
        st = {nm: option(nm, kn[24 + i]) for i, nm in enumerate(STRUCT)}
        self.ty, self.ti = ty, ti
        e_norm, e_eco, ea, eb = T["topo"][st["TOPO"]]
        E = e_eco if CHOICES["QUAL"][st["QUAL"]] == "ECO" else e_norm
        N = T["n"]
        self.E, self.N, self.ea, self.eb = E, N, ea[:E], eb[:E]
        nb = T["e_base"]
        cyc = lambda xs: [F(xs[i % nb]) for i in range(E)]          # noqa: E731
        A = {nm: cyc(T[nm]) for nm in ("rate", "loss", "th", "tr", "jit", "drop", "pj")}
        diode = [T["diode"][i % nb] for i in range(E)]
        A["hy"] = [F(0.5)] * E
        for nm in ("leak", "inj", "pv"):
            A[nm] = [F(x) for x in T[nm]] + [F(1.0 if nm == "leak" else 0.0)] * (N_MAX - len(T[nm]))
        P = dict(pf=F(T["pf"]), sat=F(T["sat"]), ilen=F(T["ilen"]), bias=F(0.0), mem=F(0.0))
        pitch = CHOICES["PITCH"][st["PITCH"]]
        semis = F(F(kn[1]) - F(64.0))
        if pitch != "FIXED":
            semis = F(semis + F(F(note) - F(60.0)))
        rate = A["rate"]
        if pitch == "HARM":                     # the branches' rates to whole multiples of the first
            r0, ir0 = rate[0], recip(rate[0])
            rate = [F(r0 * F(max(1, int(F(F(r * ir0) + F(0.5)))))) for r in rate]
        elif pitch == "INHARM":                 # stretched, the higher the more
            rate = [F(r * exp2f(F(F(0.12) * F(i)))) for i, r in enumerate(rate)]
        tune = exp2f(F(semis * F(1.0 / 12.0)))
        A["rate"] = [F(r * tune) for r in rate]
        pn = F(_q(kn[2]) - PCT["PNCH"])
        g_inj = exp2f(F(F(2.0) * pn))
        P["ilen"] = F(P["ilen"] * exp2f(F(F(-2.0) * pn)))
        dec = exp2f(F(F(3.0) * _c(kn[3])))
        A["loss"] = [F(x * dec) for x in A["loss"]]
        A["leak"] = [F(x * dec) for x in A["leak"]]
        for (ci, tgt, which, kind, amt) in T["rows"]:
            _apply(_T.TARGETS[tgt], which, _T.KINDS[kind], amt, kn[ci], A, P)
        inj, pv, pj = A["inj"], A["pv"], A["pj"]
        if st["INJ"]:
            tot = F(0.0)
            for i in range(N):
                tot = F(tot + F(abs(inj[i])))
            pat = T["inj_pat"][st["INJ"] - 1]
            inj = [F(F(pat[i]) * tot) for i in range(N_MAX)]
        hy = A["hy"]
        trans = 0
        junc = CHOICES["JUNC"][st["JUNC"]]
        if junc == "DIODE":
            diode, hy = [1] * E, [F(0.9)] * E
        elif junc == "SCHMITT":
            hy = [F(0.2)] * E
        elif junc == "MIXED":
            diode = [i % 2 for i in range(E)]
        elif junc == "TRANS":
            trans = 1
        pick = CHOICES["PICK"][st["PICK"]]
        if pick != "AUTO":
            sv = F(0.0)
            for i in range(N):
                sv = F(sv + F(abs(pv[i])))
            for e in range(E):
                sv = F(sv + F(abs(pj[e])))
            amt = F(sv + F(0.05))
            pv, pj = [F(0.0)] * N_MAX, [F(0.0)] * E
            if pick == "VOLT":
                pv[0] = amt
            elif pick == "CURR":
                pj[0] = amt
            elif pick == "DIFF":
                pv[0] = F(amt * F(0.5))
                pv[N // 2] = F(F(0.0) - F(amt * F(0.5)))
            elif pick == "FLUX":
                P["pf"] = F(P["pf"] + F(F(4.0) * amt))
            elif pick == "EDGE":
                pj[E - 1] = amt
            else:                               # BUS
                pv = [F(amt * recip(F(N)))] * N + [F(0.0)] * (N_MAX - N)
        drop, tr, loss, jit = A["drop"], A["tr"], A["loss"], A["jit"]
        rail = CHOICES["RAIL"][st["RAIL"]]
        if rail == "LIMITED":
            P["sat"] = F(P["sat"] * F(3.0))
        elif rail == "REACT":
            drop = [F(x * F(2.0)) for x in drop]
        behv = CHOICES["BEHV"][st["BEHV"]]
        if behv == "DISCH":
            tr = [F(x * F(0.25)) for x in tr]
            loss = [F(x * F(1.5)) for x in loss]
        elif behv == "AVAL":
            tr = [F(x * F(2.0)) for x in tr]
            jit = [F(x + F(0.5)) for x in jit]
        elif behv == "COLL":
            inj = [inj[i] if i % 2 == 0 else F(F(0.0) - inj[i]) for i in range(N_MAX)]
        elif behv == "LTCH":
            hy = [F(0.05)] * E
        self.rate, self.drop = A["rate"], drop
        self.damp = [_decay(x) for x in loss]
        self.sh = [_decay(x) for x in A["leak"][:N]]
        self.th = [max(x, F(0.0)) for x in A["th"]]
        self.tl = [F(t * h) for t, h in zip(self.th, hy)]
        self.tr = [min(max(x, F(0.0)), F(0.5)) for x in tr]
        self.jit = jit
        self.diode = diode
        self.inj = [F(F(inj[i] * g_inj) * F(vel)) for i in range(N)]
        il = P["ilen"]
        self.ilen = 2 if il < F(2.0) else 480 if il > F(480.0) else int(il)
        self.w_inj = F(F(2.0) * recip(F(self.ilen)))
        self.pv, self.pj, self.pf = pv[:N], pj, P["pf"]
        self.sat = max(P["sat"], F(0.25))
        self.n_sat = recip(self.sat)
        self.bias, self.mem, self.trans = P["bias"], P["mem"], trans
        self.gain = F(T["gain"])


def _decay(t):
    """the one-pole coefficient a sample for an e-fold time of T seconds"""
    from ..organ.live import expf
    return expf(F(F(0.0) - recip(F(F(max(F(t), F(1.0e-4))) * F(FS)))))


def _sat(x):
    """tanh's stand-in (DIGIDRUM's sat): x (27 + x^2) / (27 + 9 x^2), +-1 beyond |x| = 3"""
    x = F(x)
    if x >= F(3.0):
        return F(1.0)
    if x <= F(-3.0):
        return F(-1.0)
    x2 = F(x * x)
    return F(F(x * F(F(27.0) + x2)) * recip(F(F(27.0) + F(F(9.0) * x2))))


def _apply(tgt, which, kind, amt, k, arrs, P):
    """one modulation row (tables.MODS): TARGET an array (rate, loss, th, tr, jit, drop, pj, hy by edge; leak, inj,
    pv by node) or a scalar (pf, sat, ilen, bias, mem); WHICH a bitmask of its indices (0: all); KIND 'exp'
    (x 2^(amount c), c = (k - 64) / 64), 'expq' (x 2^(amount (q - 1)), q = k / 127: the type's own at 127), 'expp'
    (x 2^(amount (q - 100/127)): at 100), 'mulq' (x (1 + amount q)), 'add' (+ amount q), 'hyst' (= 0.5 - amount q)"""
    amt = F(amt)
    if kind == "exp":
        f = exp2f(F(amt * _c(k)))
    elif kind == "expq":
        f = exp2f(F(amt * F(_q(k) - F(1.0))))
    elif kind == "expp":
        f = exp2f(F(amt * F(_q(k) - PCT["PROBE"])))
    elif kind == "mulq":
        f = F(F(1.0) + F(amt * _q(k)))
    elif kind == "add":
        f = F(amt * _q(k))
    else:                                       # hyst
        f = F(F(0.5) - F(amt * _q(k)))
    if tgt in P:
        P[tgt] = F(P[tgt] + f) if kind == "add" else F(P[tgt] * f)
        return
    xs = arrs[tgt]
    for i in range(len(xs)):
        if which and not (which >> i) & 1:
            continue
        xs[i] = f if kind == "hyst" else F(xs[i] + f) if kind == "add" else F(xs[i] * f)


class Voice:
    """one JUNCTION voice (a track's slot)"""

    def __init__(self, slot: int = 0):
        self.slot = slot
        self.rng = [0x2545F491 + slot]
        self.on = False
        self.v = [F(0.0)] * N_MAX
        self.j = [F(0.0)] * E_MAX
        self.cond = [0] * E_MAX
        self.dcx = self.dcy = F(0.0)
        self.h = None

    def trig(self, kn: list, note: float, vel: float):
        h = Hit(kn, note, vel)
        keep = h.mem                            # MEM: a share of the network's last charge kept (circuit memory)
        self.v = [F(x * keep) for x in self.v[:h.N]] + [F(0.0)] * (N_MAX - h.N)
        self.j = [F(x * keep) for x in self.j[:h.E]] + [F(0.0)] * (E_MAX - h.E)
        if h.bias != F(0.0):
            self.v[0] = F(self.v[0] + h.bias)
        self.cond = [0] * E_MAX
        self.h, self.on, self.n, self.e0 = h, True, 0, F(0.0)
        self.cc, self.ss = [F(1.0)] * E_MAX, [F(0.0)] * E_MAX

    def _coefs(self):
        h, v, j = self.h, self.v, self.j
        en = F(0.0)
        for i in range(h.N):
            en = F(en + F(v[i] * v[i]))
        for e in range(h.E):
            en = F(en + F(j[e] * j[e]))
        if self.n <= h.ilen:
            self.e0 = F(en + F(1.0e-12))
        ratio = min(F(en * recip(self.e0)), F(4.0)) if self.n > h.ilen else F(1.0)
        for e in range(h.E):
            f = F(h.rate[e] * F(F(1.0) + F(h.drop[e] * ratio)))
            t = F(f * DT)
            self.ss[e] = sin_turns(t)
            self.cc[e] = sin_turns(F(t + F(0.25)))

    def block(self, kn: list, trig: bool = False, note: float = 60.0, vel: float = 1.0) -> np.ndarray:
        if trig:
            self.trig(kn, note, vel)
        out = np.zeros(SUB, dtype=np.float32)
        if not self.on:
            return out
        h, v, j, cond = self.h, self.v, self.j, self.cond
        self._coefs()
        peak = F(0.0)
        for i in range(SUB):
            n = self.n
            if n < h.ilen:                      # the injection: a raised-cosine pulse of charge
                w = sin_turns(F(F(F(F(n) + F(0.5)) * recip(F(h.ilen))) * F(0.5)))
                w = F(F(w * w) * h.w_inj)
                for k in range(h.N):
                    v[k] = F(v[k] + F(h.inj[k] * w))
            flow = F(0.0)
            for e in range(h.E):
                a, b = h.ea[e], h.eb[e]
                d = F(F(v[a] - v[b]) * SQ)
                m = F(F(v[a] + v[b]) * SQ)
                u = F(j[e] * h.damp[e])
                c, s = self.cc[e], self.ss[e]
                dn = F(F(c * d) - F(s * u))
                j[e] = F(F(s * d) + F(c * u))
                v[a] = F(F(m + dn) * SQ)
                v[b] = F(F(m - dn) * SQ)
                if h.tr[e] > F(0.0):
                    r = xs_bi(self.rng)
                    dv = F(v[a] - v[b])
                    ad = dv if h.diode[e] else F(abs(dv))
                    ton = F(h.th[e] * F(F(1.0) + F(h.jit[e] * r)))
                    if h.trans:                 # TRANS: the junction opened further by node 0's voltage
                        ton = F(ton * recip(F(F(1.0) + F(F(4.0) * F(abs(v[0]))))))
                    if not cond[e] and ad > ton:
                        cond[e] = 1
                    elif cond[e] and ad < h.tl[e]:
                        cond[e] = 0
                    if cond[e] and ad > h.tl[e]:
                        q = min(F(F(0.5) * ad), F(h.tr[e] * F(ad - h.tl[e])))
                        if dv < F(0.0):
                            q = F(F(0.0) - q)
                        v[a] = F(v[a] - q)
                        v[b] = F(v[b] + q)
                        flow = F(flow + q)
            o = F(flow * h.pf)
            for k in range(h.N):
                v[k] = F(v[k] * h.sh[k])
                o = F(o + F(v[k] * h.pv[k]))
            for e in range(h.E):
                o = F(o + F(j[e] * h.pj[e]))
            hp = F(F(o - self.dcx) + F(DC_R * self.dcy))
            self.dcx, self.dcy = o, hp
            y = F(F(_sat(F(hp * h.sat)) * h.n_sat) * h.gain)
            y = F(_sat(F(y * OUT_IN)) * OUT_CEIL)     # bounded: never past -0.9 dB whatever the knobs
            out[i] = y
            peak = max(peak, F(abs(y)))
            self.n = n + 1
        if self.n > 4800 and peak < IDLE:
            self.on = False
        return out


def defaults() -> list:
    """the 32 knobs at JUNCTION's start (TYPE KICK)"""
    return [5, 64, 30, 64, 64, 64, 64, 64, *DEF_P2, *DEF_P3, *([0] * 8)]


def knobs(type_: str = "KICK", **kw) -> list:
    kn = defaults()
    kn[0] = TYPES.index(type_) * 128 // len(TYPES) + 5
    for nm, v in kw.items():
        if nm in KNOBS:
            kn[KNOBS.index(nm)] = v
        elif nm in STRUCT:
            kn[24 + STRUCT.index(nm)] = v
        else:                                   # a type's own name (O1..O4 or SYN2's)
            own, circ = OWN[type_], CIRC[type_]
            kn[(4 + own.index(nm)) if nm in own else (8 + circ.index(nm))] = v
    return kn


def render(type_: str, secs: float = 1.0, note: float = 60.0, vel: float = 1.0, **kw) -> np.ndarray:
    kn = knobs(type_, **kw)
    v = Voice()
    n = int(secs * FS) // SUB
    return np.concatenate([v.block(kn, trig=(b == 0), note=note, vel=vel) for b in range(n)])
