"""asmopt: a bit-exact optimizer over the engines' generated SHARC text (Fresh Eyes 3, 2026-12-23).

The DSL (perc/dsl.py, fascia/program.py's Gen) writes one operation an instruction and reloads its scratch words freely. This pass
takes the finished text (before sharc_resolve_jumps) and gives back text that computes the same registers, memory and flags:

  A. whole-program forward facts (reg = constant, reg = memory word): a load or constant a register already holds goes;
  B. liveness over the whole control-flow graph (leaf and routine returns: every return label; an unknown exit: all live);
  C. each straight run ("segment") rebuilt from its value graph: common values once, dead results and overwritten stores out,
     then list-scheduled with register allocation, one DM transfer beside a compute where the encoding has it (PRM type 4a's
     6-bit offset; type 3's M6), and a multiply beside an add where the registers allow;
  D. every rebuilt segment is executed symbolically against the original (`same`) or it is not used.

Floating point is never re-associated: the same operations on the same operands. What this pass does not understand
(EMUCLK, conditional computes, multifunctions written by hand, M registers, I12) stays where it is and ends a segment.
"""
from __future__ import annotations

import random
import re

ALLR = frozenset(range(16))
R_ = r"[RF](\d+)"
NUM = r"(-?0x[0-9a-f]+|-?\d+)"
PATS = [
    ("ldi", re.compile(rf"^R(\d+) = DM\((-?\d+), I(\d+)\);$")),
    ("sti", re.compile(rf"^DM\((-?\d+), I(\d+)\) = R(\d+);$")),
    ("lda", re.compile(rf"^R(\d+) = DM\({NUM}\);$")),
    ("sta", re.compile(rf"^DM\({NUM}\) = R(\d+);$")),
    ("ldp", re.compile(rf"^R(\d+) = DM\(I(\d+), M6\);$")),
    ("stp", re.compile(rf"^DM\(I(\d+), M6\) = {R_};$")),
    ("k", re.compile(rf"^R(\d+) = {NUM};$")),
    ("seti", re.compile(r"^I([0-5]) = R(\d+);$")),
    ("bin", re.compile(rf"^([RF])(\d+) = [RF](\d+) (\+|-|\*|AND|OR|XOR) [RF](\d+)( \(SS[IF]\))?;$")),
    ("inc", re.compile(r"^R(\d+) = R(\d+) (\+|-) 1;$")),
    ("mm", re.compile(rf"^([RF])(\d+) = (MIN|MAX)\([RF](\d+), [RF](\d+)\);$")),
    ("clip", re.compile(rf"^F(\d+) = CLIP F(\d+) BY F(\d+);$")),
    ("un", re.compile(rf"^([RF])(\d+) = (PASS|ABS|TRUNC) [RF](\d+);$")),
    ("flt", re.compile(r"^F(\d+) = FLOAT R(\d+) BY R(\d+);$")),
    ("shi", re.compile(r"^R(\d+) = LSHIFT R(\d+) BY (-?\d+);$")),
    ("shr", re.compile(r"^R(\d+) = (LSHIFT|ASHIFT) R(\d+) BY R(\d+);$")),
    ("comp", re.compile(r"^COMP\(([RF])(\d+), [RF](\d+)\);$")),
]


class I:
    """one instruction: kind, dst (a register or None), srcs, and what it needs to be written again"""
    __slots__ = ("k", "d", "s", "x", "text", "alu", "ir", "iw")

    def __init__(self, k, d, s, x, text, alu=False, ir=None, iw=None):
        self.k, self.d, self.s, self.x, self.text, self.alu, self.ir, self.iw = k, d, s, x, text, alu, ir, iw


def parse(t: str) -> I | None:
    for name, pat in PATS:
        m = pat.match(t)
        if not m:
            continue
        g = m.groups()
        if name == "ldi":
            return I("ld", int(g[0]), (), ("i", int(g[2]), int(g[1])), t, ir=int(g[2])) if int(g[2]) <= 5 else None
        if name == "sti":
            return I("st", None, (int(g[2]),), ("i", int(g[1]), int(g[0])), t, ir=int(g[1])) if int(g[1]) <= 5 else None
        if name == "lda":
            return I("ld", int(g[0]), (), ("a", int(g[1], 0) & 0xFFFFFFFF, g[1]), t)
        if name == "sta":
            return I("st", None, (int(g[1]),), ("a", int(g[0], 0) & 0xFFFFFFFF, g[0]), t)
        if name == "ldp":
            return I("ld", int(g[0]), (), ("p", int(g[1]), 0), t, ir=int(g[1]), iw=int(g[1])) if int(g[1]) <= 5 else None
        if name == "stp":
            return I("st", None, (int(g[1]),), ("p", int(g[0]), 0), t, ir=int(g[0]), iw=int(g[0])) if int(g[0]) <= 5 else None
        if name == "k":
            return I("k", int(g[0]), (), int(g[1], 0) & 0xFFFFFFFF, t)
        if name == "seti":
            return I("si", None, (int(g[1]),), int(g[0]), t, iw=int(g[0]))
        if name == "bin":
            f, d, a, op, b, ss = g
            d, a, b = int(d), int(a), int(b)
            if f == "R" and op == "-" and a == b:
                return I("k", d, (), 0, t, alu=True)
            if f == "R" and op == "*" and not ss:
                return None
            return I("c", d, (a, b), (f, op, ss or ""), t, alu=op != "*")
        if name == "inc":
            return I("c", int(g[0]), (int(g[1]),), ("R", g[2] + "1", ""), t, alu=True)
        if name == "mm":
            return I("c", int(g[1]), (int(g[3]), int(g[4])), (g[0], g[2], ""), t, alu=True)
        if name == "clip":
            return I("c", int(g[0]), (int(g[1]), int(g[2])), ("F", "CLIP", ""), t, alu=True)
        if name == "un":
            return I("c", int(g[1]), (int(g[3]),), (g[0], g[2], ""), t, alu=True)
        if name == "flt":
            return I("c", int(g[0]), (int(g[1]), int(g[2])), ("F", "FLOAT", ""), t, alu=True)
        if name == "shi":
            return I("c", int(g[0]), (int(g[1]),), ("R", "LSHI", g[2]), t)
        if name == "shr":
            return I("c", int(g[0]), (int(g[2]), int(g[3])), ("R", g[1], ""), t)
        if name == "comp":
            return I("c", None, (int(g[1]), int(g[2])), (g[0], "COMP", ""), t, alu=True)
    return None


def write(x, d, s) -> str:
    """a compute's text with destination D and sources S"""
    f, op, e = x
    if op in ("+", "-", "*", "AND", "OR", "XOR"):
        return f"{f}{d} = {f}{s[0]} {op} {f}{s[1]}{e}"
    if op in ("+1", "-1"):
        return f"R{d} = R{s[0]} {op[0]} 1"
    if op in ("MIN", "MAX"):
        return f"{f}{d} = {op}({f}{s[0]}, {f}{s[1]})"
    if op == "CLIP":
        return f"F{d} = CLIP F{s[0]} BY F{s[1]}"
    if op == "TRUNC":
        return f"R{d} = TRUNC F{s[0]}"
    if op in ("PASS", "ABS"):
        return f"{f}{d} = {op} {f}{s[0]}"
    if op == "FLOAT":
        return f"F{d} = FLOAT R{s[0]} BY R{s[1]}"
    if op == "LSHI":
        return f"R{d} = LSHIFT R{s[0]} BY {e}"
    if op in ("LSHIFT", "ASHIFT"):
        return f"R{d} = {op} R{s[0]} BY R{s[1]}"
    if op == "COMP":
        return f"COMP({f}{s[0]}, {f}{s[1]})"
    raise AssertionError(x)


COMM = {"+", "*", "AND", "OR", "XOR", "MIN", "MAX"}

# -- the program: lines -> items ------------------------------------------------------------------------------------


class Item:
    __slots__ = ("kind", "line", "ins", "more", "reads", "writes", "fr", "fw", "target", "name", "wu", "wd")
    # kind: "op" (an I), "fix" (an instruction left alone), "jump", "cjump", "ret", "label", "text"


_RW = re.compile(r"\b([RF])(\d+)\b")


def serial(ops):
    """the operations of one instruction in an order in which none reads what another wrote (each reads the registers as they
    were), or None"""
    import itertools
    if any(o is None for o in ops):
        return None
    for q in itertools.permutations(ops):
        if all(q[i].d is None or q[i].d not in q[j].s for i in range(len(q)) for j in range(i + 1, len(q))) \
                and not (sum(o.alu for o in q) > 1):
            return list(q)
    return None


def ops_of(it) -> list:
    return it.more if it.more is not None else [it.ins]


def scan(lines: list[str]) -> list[Item]:
    out = []
    for ln in lines:
        it = Item()
        it.line, it.ins, it.more, it.target, it.name, it.wu, it.wd = ln, None, None, None, None, 0, 0
        it.reads, it.writes, it.fr, it.fw = frozenset(), frozenset(), False, False
        t = ln.split("//")[0].strip()
        note = ln.split("//", 1)[1].strip() if "//" in ln else ""
        if not ln.startswith("      ") or not t or t.startswith("."):
            m = re.match(r"^([A-Za-z_.][\w.]*?)\.?:\s*$", ln)
            it.kind = "label" if m else "text"
            it.name = m.group(1) if m else None
        elif "JUMP" in t:
            m = re.match(r"^-> ([\w.]+?)\.?$", note)
            it.target = m.group(1) if m else None
            it.kind = "cjump" if t.startswith("IF ") else "ret" if "(M14, I12)" in t else "jump"
            it.fr = it.kind == "cjump"
        elif t.startswith("CALL") or t.startswith("RTS"):
            it.kind, it.reads, it.writes = "call", ALLR, ALLR
        elif t.startswith("I12 = ") and "return address" in note:
            it.kind = "fix"
            it.name = "retaddr:" + re.search(r"return address - 1: ([\w.]+?)\. - 1", note).group(1)
        else:
            it.ins = parse(t)
            it.more = None
            if it.ins is None and ", " in t and not t.startswith("IF "):
                it.more = serial([parse(p.strip() + ";") for p in split(t)])
            if it.more is not None:
                it.kind = "op"
                rd, wr = set(), set()
                for q in it.more:
                    rd |= set(q.s) - wr
                    wr |= {q.d} - {None}
                it.reads, it.writes, it.fw = frozenset(rd), frozenset(wr), any(q.alu for q in it.more)
            elif it.ins is not None:
                it.kind = "op"
                it.reads, it.writes = frozenset(it.ins.s), frozenset(() if it.ins.d is None else (it.ins.d,))
                it.fw = it.ins.alu
            else:
                it.kind = "fix"
                rd, wr = set(), set()
                body = t.rstrip(";")
                cond = body.startswith("IF ")
                if cond:
                    body = body.split(" ", 2)[2]
                    it.fr = True
                for part in re.split(r", (?=[RFIM]\d+ =|DM\()", body):
                    if "=" in part:
                        lhs, rhs = part.split("=", 1)
                        m = re.match(r"^\s*[RF](\d+)\s*$", lhs)
                        if m:
                            (wr if not cond else rd).add(int(m.group(1)))
                            if cond:
                                wr.add(int(m.group(1)))
                        rd |= {int(a) for _, a in _RW.findall(rhs)}
                    else:
                        rd |= {int(a) for _, a in _RW.findall(part)}
                it.reads, it.writes = frozenset(rd), frozenset(wr)
                it.fw = True if not cond else True
        out.append(it)
    return out


class Flow:
    """succ: every item's next ones (None: a place outside, everything live); calls: {the call's jump: (entry, return label)};
    routines: {entry: (its items, its returns, the entries it calls)}"""


def flow(items: list[Item]) -> Flow:
    at = {it.name: i for i, it in enumerate(items) if it.kind == "label"}
    n = len(items)
    fl = Flow()
    fl.calls, odd = {}, []
    for i, it in enumerate(items):
        if it.kind == "fix" and it.name and it.name.startswith("retaddr:"):
            j = i + 1
            while j < n and items[j].kind in ("op", "fix") and not (items[j].name or "").startswith("retaddr:"):
                j += 1
            r = at[it.name[8:]]
            if j < n and items[j].kind == "jump" and items[j].target in at:
                fl.calls[j] = (at[items[j].target], r)
            else:
                odd.append(r)
    succ = []
    for i, it in enumerate(items):
        nx = [i + 1] if i + 1 < n else [None]
        if i in fl.calls:
            succ.append([fl.calls[i][0]])
        elif it.kind == "jump":
            succ.append([at[it.target]] if it.target in at else [None])
        elif it.kind == "cjump":
            succ.append(nx + ([at[it.target]] if it.target in at else [None]))
        elif it.kind == "ret":
            succ.append([])
        else:
            succ.append(nx)
    fl.routines, fl.bad = {}, set()
    for e in {c[0] for c in fl.calls.values()}:
        seen, todo, rets, sub_ = {e}, [e], [], set()
        while todo:
            i = todo.pop()
            if i in fl.calls:
                sub_.add(fl.calls[i][0])
                nx = [fl.calls[i][1]]
            elif items[i].kind == "ret":
                rets.append(i)
                nx = []
            else:
                nx = succ[i]
            for j in nx:
                if j is None:
                    fl.bad.add(e)
                elif j not in seen:
                    seen.add(j)
                    todo.append(j)
        fl.routines[e] = (seen, rets, sub_)
    back = {}
    for j, (e, r) in fl.calls.items():
        for q in fl.routines[e][1]:
            back.setdefault(q, set()).add(r)
    everyret = sorted({r for _, r in fl.calls.values()} | set(odd))
    for i, it in enumerate(items):
        if it.kind == "ret":
            succ[i] = sorted(back.get(i, set()) | set(odd)) or (everyret or [None])
            if i not in back:
                succ[i] = everyret + [None]
    fl.succ, fl.odd = succ, odd
    return fl


FLAG = 16
# the scratch's words around I5 that hold only named words (perc.hot; the emitters address arrays past them): no other pointer
# reaches one, so a load or store through I0..I4 leaves them alone. scripts/fe3_window_check.py proves it on the engines' run mode
BASE5, WLO, WHI = 0x2E6500, -64, 107
WORDS_AT = 17
FULL = (1 << (WORDS_AT + WHI - WLO + 1)) - 1
REGS_ = (1 << 17) - 1


def inwin(x) -> bool:
    """x: an I's memory word ('i', 5, k) in the window"""
    return x[0] == "i" and x[1] == 5 and WLO <= x[2] <= WHI


def awin(a: int):
    k, r = divmod(a - BASE5, 4)
    return k if WLO <= k <= WHI else None


def uses(items, w5):
    """each item's (reads, writes) as bitmasks: registers, the flags, the window's words"""
    out = []
    for i, it in enumerate(items):
        u = d = 0
        if it.kind == "op":
            for x in ops_of(it):
                for r in x.s:
                    u |= 1 << r & ~d
                if x.k in ("ld", "st"):
                    b, isw = 0, inwin(x.x)
                    if isw and w5[i] is not False:
                        b = 1 << (WORDS_AT + x.x[2] - WLO)
                    elif x.x[0] == "a" and awin(x.x[1]) is not None:
                        b = 1 << (WORDS_AT + awin(x.x[1]) - WLO)
                    if x.k == "ld":
                        u |= b & ~d
                    elif x.x[0] == "a" or w5[i] is True:
                        d |= b
                if x.d is not None:
                    d |= 1 << x.d
            if it.fw:
                d |= 1 << FLAG
        else:
            for r in it.reads:
                u |= 1 << r
            for r in it.writes:
                d |= 1 << r
            if it.fr:
                u |= 1 << FLAG
            if it.fw and not it.fr:
                d |= 1 << FLAG
            if it.kind == "fix":
                t = it.line.strip()
                if t.startswith("IF "):
                    d = 0
                for k in re.findall(r"DM\((-?\d+), I5\)", t):
                    if WLO <= int(k) <= WHI:
                        u |= 1 << (WORDS_AT + int(k) - WLO)
            if it.kind == "call":
                u, d = FULL, 0
        out.append((u, d))
    return out


def liveness(items, fl, w5):
    """live-out bitmask of every item. A routine's own needs (GEN: with nothing live after it) and what it always writes (MUST)
    are found first; past a call, what the caller needs and the routine does not write lives through the routine's own part."""
    n = len(items)
    ud = uses(items, w5)
    order = {}
    GEN, MUST = {}, {}
    routines = fl.routines

    def solve(part, exitlive, called):
        lin = {i: 0 for i in part}
        part = sorted(part, reverse=True)
        ch = True
        while ch:
            ch = False
            for i in part:
                v = ud[i][0] | (out(i, lin, exitlive, called) & ~ud[i][1])
                if v != lin[i]:
                    lin[i] = v
                    ch = True
        return lin

    def out(i, lin, exitlive, called):
        if i in fl.calls:
            e, r = fl.calls[i]
            return GEN.get(e, FULL) | (lin.get(r, FULL) & ~MUST.get(e, 0))
        if items[i].kind == "ret" and exitlive is not None:
            return exitlive
        o = 0
        for s in fl.succ[i]:
            o |= FULL if s is None else lin.get(s, FULL)
        return o

    def must(e):
        part, rets, _ = routines[e]
        inn = {i: None for i in part}
        inn[e] = 0
        todo = [e]
        while todo:
            i = todo.pop()
            v = inn[i] | ud[i][1]
            if i in fl.calls:
                v |= MUST.get(fl.calls[i][0], 0)
                nx = [fl.calls[i][1]]
            elif items[i].kind == "ret":
                continue
            else:
                nx = fl.succ[i]
            for j in nx:
                if j is None:
                    continue
                w = v if inn[j] is None else inn[j] & v
                if w != inn[j]:
                    inn[j] = w
                    todo.append(j)
        if not rets or e in fl.bad:
            return 0
        m = FULL
        for r in rets:
            m &= inn[r] | ud[r][1] if inn[r] is not None else FULL
        return m

    done, stack = set(), set()

    def visit(e):
        if e in done or e in stack:
            return                               # (a recursion, were there one: GEN FULL, MUST 0)
        stack.add(e)
        for c in routines[e][2]:
            visit(c)
        MUST[e] = must(e)
        GEN[e] = FULL if e in fl.bad else solve(routines[e][0], 0, None)[e]
        stack.discard(e)
        done.add(e)
    for e in routines:
        visit(e)
    # the whole program: a routine's returns see every caller's needs
    lin = [0] * n
    work = True
    lout = [0] * n
    while work:
        work = False
        for i in range(n - 1, -1, -1):
            if i in fl.calls:
                e, r = fl.calls[i]
                o = GEN[e] | (lin[r] & ~MUST[e])
            else:
                o = 0
                for s in fl.succ[i]:
                    o |= FULL if s is None else lin[s]
            v = ud[i][0] | (o & ~ud[i][1])
            if v != lin[i] or o != lout[i]:
                lin[i], lout[i] = v, o
                work = True
    return lout


# -- A: whole-program facts --------------------------------------------------------------------------------------------
def alias(a, b) -> bool:
    """may two words be one? ('i', base, k): the same base with another k is not; ('a', addr): two addresses differ"""
    if a[0] == b[0] and a[1] == b[1] and a[0] == "i":
        return a[2] == b[2]
    if a[0] == "a" and b[0] == "a":
        return a[1] == b[1]
    return True


def _killed(v, w, five) -> bool:
    """may a store to word W change what fact V (a register's) says its register holds"""
    if v[0] == "k":
        return False
    m = v[1]
    if five and inwin(m):                        # the window: only a store of that word itself
        if w[0] == "a":
            return awin(w[1]) == m[2]
        return w[0] == "i" and w[1] == 5 and w[2] == m[2]
    if five and inwin(w):
        return False
    return w[0] == "p" or alias(m, w)


def step_facts(it: Item, f: dict) -> dict:
    """facts after IT: reg -> ('k', v) | ('m', word); 'I5' -> ('k', address)"""
    if it.kind == "op":
        for x in ops_of(it):
            f = _step(x, f)
        return f
    if it.kind == "fix" and not (it.name or "").startswith("retaddr:"):
        t = it.line.strip()
        if "DM(" in t.split("=")[0] or re.match(r"^I\d+ =", t) or ", DM(" in t or ", M" in t or t.startswith("M"):
            m = re.match(r"^DM\((-?0x[0-9a-f]+)\) = I12;", t)
            if m:
                w = ("a", int(m.group(1), 0) & 0xFFFFFFFF, 0)
                return {r: v for r, v in f.items() if not _killed(v, w, f.get("I5") == ("k", BASE5))}
            if t.startswith("I12 ="):
                return f
            five = f.get("I5") if not re.search(r"I5\b(?!\))", t) else None
            f = {r: v for r, v in f.items() if v[0] == "k"}
            f.pop("I5", None)
            if five:
                f["I5"] = five
        return {r: v for r, v in f.items() if r not in it.writes}
    if it.kind == "call":
        return {}
    return f


def _step(x, f: dict) -> dict:
    five = f.get("I5") == ("k", BASE5)
    if x.k == "st":
        w = x.x[:3]
        f = {r: v for r, v in f.items() if not _killed(v, w, five)}
        if w[0] != "p":
            f.setdefault(x.s[0], ("m", w if w[0] == "i" else ("a", w[1], 0)))
        else:
            f = {r: v for r, v in f.items() if v[0] == "k" or not (v[1][0] == "i" and v[1][1] == x.iw)}
        return f
    if x.k == "si":
        f = {r: v for r, v in f.items() if v[0] == "k" or not (v[1][0] == "i" and v[1][1] == x.x)}
        if x.x == 5:
            v = f.get(x.s[0])
            f.pop("I5", None)
            if v and v[0] == "k":
                f["I5"] = v
        return f
    if x.d is not None:
        f = dict(f)
        src = f.get(x.s[0]) if x.k == "c" and x.x[1] == "PASS" else None
        f.pop(x.d, None)
        if x.k == "k":
            f[x.d] = ("k", x.x)
        elif x.k == "ld" and x.x[0] != "p":
            f[x.d] = ("m", x.x if x.x[0] == "i" else ("a", x.x[1], 0))
        elif x.k == "ld":
            f = {r: v for r, v in f.items() if v[0] == "k" or not (v[1][0] == "i" and v[1][1] == x.iw)}
        elif src:
            f[x.d] = src
    return f


VOLATILE_ABS = True     # an absolute DM(address) may be a word another processor or the DMA writes: never a fact


def effects(items, fl):
    """{entry: (registers a routine and those it calls may write, I registers, window words, writes other memory)}"""
    own = {}
    for e, (part, _, sub_) in fl.routines.items():
        r, ir, ww, mem, wild = set(), set(), set(), False, e in fl.bad
        for i in part:
            it = items[i]
            if it.kind == "op":
                for x in ops_of(it):
                    if x.d is not None:
                        r.add(x.d)
                    if x.iw is not None:
                        ir.add(x.iw)
                    if x.k == "st":
                        if inwin(x.x):
                            ww.add(x.x[2])
                        elif x.x[0] == "a" and awin(x.x[1]) is not None:
                            ww.add(awin(x.x[1]))
                        else:
                            mem = True
            elif it.kind == "fix":
                r |= it.writes
                t = it.line.strip()
                if not t.startswith("I12 =") and not re.match(r"^DM\(-?0x[0-9a-f]+\) = I12;", t) and not t.startswith("IF "):
                    if "DM(" in t or t.startswith(("I", "M")):
                        wild = True
                elif t.startswith("IF ") and "DM(" in t:
                    wild = True
                m = re.match(r"^DM\((-?0x[0-9a-f]+)\) = I12;", t)
                if m and awin(int(m.group(1), 0) & 0xFFFFFFFF) is not None:
                    ww.add(awin(int(m.group(1), 0) & 0xFFFFFFFF))
                mem = mem or bool(m)
            elif it.kind == "call":
                wild = True
        own[e] = [r, ir, ww, mem, wild]
    ch = True
    while ch:
        ch = False
        for e, (_, _, sub_) in fl.routines.items():
            for c in sub_:
                a, b = own[e], own[c]
                for k in range(3):
                    if not b[k] <= a[k]:
                        a[k] |= b[k]
                        ch = True
                for k in (3, 4):
                    if b[k] and not a[k]:
                        a[k] = True
                        ch = True
    return own


def across(f, ef):
    """what facts F at a call still say after a routine with effects EF"""
    r, ir, ww, mem, wild = ef
    if wild:
        return {}
    five = f.get("I5") == ("k", BASE5)
    out = {}
    for k, v in f.items():
        if k == "I5":
            if 5 not in ir:
                out[k] = v
            continue
        if k in r:
            continue
        if v[0] == "m":
            m = v[1]
            if five and 5 not in ir and inwin(m):
                if m[2] in ww:
                    continue
            else:
                continue                         # (any other memory: not followed)
        out[k] = v
    return out


def facts(items, fl):
    n = len(items)
    F: list = [None] * n
    F[0] = {}
    ef = effects(items, fl)
    retof: dict = {}                             # a routine's exit facts
    callers: dict = {}
    site = {}
    for j, (e, r) in fl.calls.items():
        callers.setdefault(e, []).append(j)
        site.setdefault(r, []).append(j)
    owner: dict = {}
    for e, (_, rets, _) in fl.routines.items():
        for q in rets:
            owner.setdefault(q, []).append(e)
    work = [0]
    oddset = set(fl.odd)

    def meet(j, f):
        old = F[j]
        if old is None:
            F[j] = f
            work.append(j)
        else:
            m = {r: v for r, v in old.items() if f.get(r) == v}
            if len(m) != len(old):
                F[j] = m
                work.append(j)

    def clean(f):
        return {r: v for r, v in f.items() if not (v[0] == "m" and v[1][0] == "a")} if VOLATILE_ABS else f

    def back(j):
        """the call at J has returned"""
        e, r = fl.calls[j]
        if e in retof and F[j] is not None:
            f = dict(retof[e])
            f.update(across(clean(F[j]), ef[e]))
            meet(r, f)
    while work:
        i = work.pop()
        f = clean(step_facts(items[i], F[i]))
        if items[i].kind == "ret":
            if i not in owner:
                for j in fl.succ[i]:
                    if j is not None:
                        meet(j, {})
                continue
            for e in owner[i]:
                m = f if e not in retof else {r: v for r, v in retof[e].items() if f.get(r) == v}
                if e in retof and len(m) == len(retof[e]):
                    continue
                retof[e] = m
                for j in callers[e]:
                    back(j)
            for j in oddset:
                meet(j, {})
            continue
        for j in fl.succ[i]:
            if j is not None:
                meet(j, f)
        if i in fl.calls:
            back(i)
    return F


def five_of(items, F) -> list:
    """at each item: is I5 the scratch's base? True, False (it is another known address), None (not known)"""
    out = []
    for f in F:
        v = None if f is None else f.get("I5")
        out.append(None if v is None else v[1] == BASE5)
    return out


def drop_known(items, F):
    out, gone = [], 0
    for i, it in enumerate(items):
        f = F[i]
        if it.kind == "op" and it.more is None and f is not None and it.ins.d is not None:
            x = it.ins
            have = f.get(x.d)
            if have and not x.alu and ((x.k == "k" and have == ("k", x.x)) or (x.k == "ld" and x.x[0] == "i" and have == ("m", x.x))):
                gone += 1
                continue
        out.append(it)
    return out, gone


# -- C: a segment ----------------------------------------------------------------------------------------------------
class Fail(Exception):
    pass


class Node:
    __slots__ = ("k", "x", "s", "v", "alu", "flag", "dep", "I", "h", "comm")


def graph(seg: list[I], live: int, w5: bool = False):
    """-> nodes, the register file's values at the end. Values: ('r', n) a live-in register, node ids (ints)"""
    reg = {r: ("r", r) for r in range(16)}
    ireg = {i: ("I", i, 0) for i in range(6)}
    nodes: list[Node] = []
    memo = {}
    mems = []                       # (node index, is store, word)
    known = []                      # [(word, value)] what memory words hold
    ser = [0]
    last_alu = None
    flags_live = bool(live >> FLAG & 1)
    fl_at = max((i for i, x in enumerate(seg) if x.alu), default=None) if flags_live else None
    lastI: dict[int, list[int]] = {}
    Iw: dict[int, int] = {}

    def word(x):
        k, a, o = x.x
        if k == "a":
            return ("a", a, 0)
        b = ireg[a]
        if w5 and a == 5 and b == ("I", 5, 0) and inwin(x.x):
            return ("w", o, 0)
        return ("i", b[:2], b[2] + o)

    def add(k, x, s, alu, flag=False):
        nd = Node()
        nd.k, nd.x, nd.s, nd.alu, nd.flag, nd.dep, nd.I, nd.h = k, x, s, alu, flag, set(), None, 0
        nd.comm = k == "c" and x[1] in COMM
        nodes.append(nd)
        return len(nodes) - 1

    def useI(n, i):
        if i in Iw:
            nodes[n].dep.add(Iw[i])
        lastI.setdefault(i, []).append(n)

    def setI(n, i):
        for u in lastI.pop(i, []):
            if u != n:
                nodes[n].dep.add(u)
        if i in Iw and Iw[i] != n:
            nodes[n].dep.add(Iw[i])
        Iw[i] = n

    for at, x in enumerate(seg):
        s = tuple(reg[r] for r in x.s)
        fl = at == fl_at
        if x.k == "k":
            if fl:
                raise Fail("a zero sets the flags")
            key = ("k", x.x)
            if key not in memo:
                memo[key] = add("k", x.x, (), x.alu or x.x == 0)
            reg[x.d] = memo[key]
        elif x.k == "c":
            f, op, e = x.x
            if op == "PASS":
                if fl:
                    add("c", x.x, s, True, True)
                reg[x.d] = s[0]
                continue
            if op == "COMP":
                if fl:
                    add("c", x.x, s, True, True)
                continue
            ks = tuple(sorted(s, key=repr)) if op in COMM else s
            key = (x.x, ks)
            if fl:
                n = add("c", x.x, s, True, True)
                memo[key] = n
            elif key not in memo:
                memo[key] = add("c", x.x, s, x.alu)
            reg[x.d] = memo[key]
        elif x.k == "ld":
            w = word(x)
            got = next((v for ww, v in known if ww == w), None) if w[0] in "iw" else None
            if got is not None and x.x[0] != "p":
                reg[x.d] = got
                continue
            n = add("ld", x.x, (), False)
            for m, stq, ww in mems:
                if (stq and _al(ww, w)) or (w[0] == "a" and ww[0] == "a"):
                    nodes[n].dep.add(m)
            mems.append((n, False, w))
            if x.ir is not None:
                useI(n, x.ir)
            if x.iw is not None:
                setI(n, x.iw)
                b = ireg[x.iw]
                ireg[x.iw] = (b[0], b[1], b[2] + 1)
            if w[0] in "iw":
                known.append((w, n))
            reg[x.d] = n
        elif x.k == "st":
            w = word(x)
            if w[0] in "iw" and x.x[0] != "p" and any(ww == w and v == s[0] for ww, v in known):
                continue                            # the word holds it already
            # an earlier store to the same word with no read that may see it between: dead
            if w[0] in "iw":
                for j in range(len(mems) - 1, -1, -1):
                    m, stq, ww = mems[j]
                    if stq and ww == w and nodes[m].x[0] != "p":
                        nodes[m].k = "dead"
                        break
                    if _al(ww, w):
                        break
            n = add("st", x.x, s, False)
            for m, stq, ww in mems:
                if nodes[m].k != "dead" and (_al(ww, w) or (w[0] == "a" and ww[0] == "a")):
                    nodes[n].dep.add(m)
            mems.append((n, True, w))
            known = [(ww, v) for ww, v in known if not _al(ww, w)]
            if w[0] in "iw":
                known.append((w, s[0]))
            if x.ir is not None:
                useI(n, x.ir)
            if x.iw is not None:
                setI(n, x.iw)
                b = ireg[x.iw]
                ireg[x.iw] = (b[0], b[1], b[2] + 1)
        elif x.k == "si":
            if ireg[x.x] == ("V", s[0], 0):
                continue
            n = add("si", x.x, s, False)
            setI(n, x.x)
            ireg[x.x] = ("V", s[0], 0)
        else:
            raise Fail(x.k)
    if w5:                                       # a window word no code reads again: its last store too
        seen_ = set()
        for m, stq, ww in reversed(mems):
            if stq and ww[0] == "w" and nodes[m].k == "st" and ww not in seen_ and not live >> (WORDS_AT + ww[1] - WLO) & 1:
                if not any(q > m and not sq and (w2 == ww or w2[0] == "a") and nodes[q].k == "ld" for q, sq, w2 in mems):
                    nodes[m].k = "dead"
            seen_.add(ww)
    # an edge through a dead store is its edges
    for nd in nodes:
        ch = True
        while ch:
            ch = False
            for d in list(nd.dep):
                if nodes[d].k == "dead":
                    nd.dep.discard(d)
                    nd.dep |= nodes[d].dep
                    ch = True
    want = {r: reg[r] for r in range(16) if live >> r & 1}
    # dead code
    need, todo = set(), [i for i, nd in enumerate(nodes) if nd.k in ("st", "si") or nd.flag or (nd.k == "ld" and nd.x[0] == "p")]
    todo += [v for v in want.values() if isinstance(v, int)]
    while todo:
        i = todo.pop()
        if i in need or nodes[i].k == "dead":
            continue
        need.add(i)
        todo += [v for v in nodes[i].s if isinstance(v, int)]
    return nodes, need, want


def _al(a, b) -> bool:
    if a[0] == "w" or b[0] == "w":
        if a[0] == b[0]:
            return a[1] == b[1]
        o, w = (b, a) if a[0] == "w" else (a, b)
        return o[0] == "a" and awin(o[1]) == w[1]
    if a[0] == "a" and b[0] == "a":
        return a[1] == b[1]
    if a[0] == "i" and b[0] == "i" and a[1] == b[1]:
        return a[2] == b[2]
    return True


LAT = {"ld": 2, "k": 1, "si": 5, "st": 1}


def lat(nd) -> int:
    if nd.k == "c":
        return 2 if nd.x[0] == "F" or nd.x[2] else 1
    return LAT[nd.k]


PACK = True


def schedule(nodes, need, want, live, rng, jit):
    order = sorted(need)
    users = {i: [] for i in order}
    ndep = {}
    alus = [i for i in order if nodes[i].alu]
    flag = next((i for i in order if nodes[i].flag), None)
    for i in order:
        ds = {v for v in nodes[i].s if isinstance(v, int)} | {d for d in nodes[i].dep if d in users}
        if i == flag:
            ds |= {a for a in alus if a != i}
        ndep[i] = ds
        for d in ds:
            users[d].append(i)
    # heights (users come later in index but for the flag op's edges)
    import functools
    H = {}
    def hh(i):
        st = [i]
        while st:
            j = st[-1]
            miss = [u for u in users[j] if u not in H]
            if miss:
                st += miss
                continue
            H[j] = lat(nodes[j]) + max((H[u] for u in users[j]), default=0)
            st.pop()
        return H[i]
    for i in order:
        hh(i)
    uses: dict = {}
    for i in order:
        for v in set(nodes[i].s):
            uses[v] = uses.get(v, 0) + 1
    outs: dict = {}
    for r, v in want.items():
        outs.setdefault(v, []).append(r)
    where: dict = {}
    file: dict[int, object] = {}
    for r in range(16):
        v = ("r", r)
        if v in uses or v in outs:
            where[v] = r
            file[r] = v
    # what a value is read by, for the registers that let two computes share an instruction
    pref: dict = {}
    for i in order:
        nd = nodes[i]
        if nd.k != "c":
            continue
        if nd.x[1] == "*" and nd.x[0] == "F":
            for v in nd.s:
                pref.setdefault(v, []).append(0)
        elif nd.x[1] == "+" and nd.x[0] == "R":
            for v in nd.s:
                pref.setdefault(v, []).append(8)
        elif nd.x[1] in ("+", "-") and nd.x[0] == "F":
            for v in nd.s:
                pref.setdefault(v, []).append(8)
    J = {i: rng.random() * jit for i in order}
    ready = {i for i in order if not ndep[i]}
    done: set = set()
    t = 0
    ready_t = {i: 0 for i in order}
    left = len(order)
    out = []
    stalls = flag_at = 0

    def reserved(r, v):
        """r is wanted at the end by a value that is not V and not there yet"""
        w = want.get(r)
        return w is not None and w != v

    def freed_by(ids):
        """registers free once these nodes have read"""
        cnt = {}
        for i in ids:
            for v in set(nodes[i].s):
                cnt[v] = cnt.get(v, 0) + 1
        fr = set()
        for v, c in cnt.items():
            if uses.get(v, 0) - c <= 0 and v in where:
                r = where[v]
                if v not in outs:
                    fr.add(r)
        return fr

    def pick(v, free, bar=()):
        c = [r for r in free if r not in bar]
        if not c:
            raise Fail("no register")
        o = outs.get(v, ())
        for r in o:
            if r in c:
                return r
        p = pref.get(v)
        def score(r):
            sc = 0
            if reserved(r, v):
                sc += 6
            if p:
                if 0 in p and r > 7:
                    sc += 2
                if 8 in p and r < 8:
                    sc += 3
            return sc + rng.random() * (0.2 + jit * .1)
        return min(c, key=score)

    def okregs(i):
        nd = nodes[i]
        if nd.k == "c" and nd.x == ("R", "+", ""):
            return where[nd.s[0]] >= 8 or where[nd.s[1]] >= 8
        return True

    pressure = lambda: 16 - len(file)

    def gain(i):
        """registers a node gives back less those it takes"""
        g = 0
        for v in set(nodes[i].s):
            if uses.get(v, 0) == 1 and v not in outs:
                g += 1
        if (nodes[i].k in ("ld", "k") or (nodes[i].k == "c" and nodes[i].x[1] != "COMP")) and (i in uses or i in outs):
            g -= 1
        return g

    def commit(ids):
        nonlocal left
        fr = freed_by(ids)
        free = [r for r in range(16) if r not in file or r in fr]
        text = {}
        took = [where[nodes[i].s[0]] for i in ids if nodes[i].k == "c" and nodes[i].x[1] == "PASS"]   # (it is written, with itself)
        mv = []
        for i in ids:
            nd = nodes[i]
            s = [where[v] for v in nd.s]
            d = None
            if nd.k in ("ld", "k") or (nd.k == "c" and nd.x[1] not in ("COMP", "PASS")):
                d = pick(i, free, took)
                took.append(d)
            mv.append((i, d, s))
        # reads
        for i, d, s in mv:
            for v in set(nodes[i].s):
                uses[v] -= 1
                if uses[v] == 0 and v not in outs:
                    r = where.pop(v)
                    if file.get(r) == v:
                        del file[r]
        for i, d, s in mv:
            nd = nodes[i]
            if d is not None:
                if i in uses or i in outs:
                    where[i] = d
                    file[d] = i
            text[i] = line(nd, d, s)
        for i in ids:
            done.add(i)
            ready.discard(i)
            left -= 1
            for u in users[i]:
                ready_t[u] = max(ready_t[u], t + (lat(nodes[i]) if i in nodes[u].s else 1))
                if u not in done and all(q in done for q in ndep[u]):
                    ready.add(u)
        return ", ".join(text[i] for i in ids) + ";"

    def line(nd, d, s):
        if nd.k == "k":
            return f"R{d} = R{d} - R{d}" if nd.x == 0 else f"R{d} = {imm(nd.x)}"
        if nd.k == "ld":
            return f"R{d} = {addr(nd.x)}"
        if nd.k == "st":
            return f"{addr(nd.x)} = R{s[0]}"
        if nd.k == "si":
            return f"I{nd.x} = R{s[0]}"
        if nd.x[1] == "PASS":
            return write(nd.x, s[0], s)
        if nd.x == ("R", "+", "") and s[0] < 8:
            s = [s[1], s[0]]
        return write(nd.x, d, s)

    def packs(i):
        """may this memory op stand beside a compute"""
        nd = nodes[i]
        if nd.k not in ("ld", "st"):
            return False
        k, b, o = nd.x
        return (k == "i" and b != 4 and -32 <= o <= 31) or (k == "p" and b != 4)

    def pair(comp, m):
        """an immediate shift has no form with an offset (type 6 takes an M register). A shift to the right (a negative count) stands alone:
        beside a memory move the assembler leaves the count's upper four bits 0, where stock's code and the plain form have them set (0.62-t17:
        the one such instruction was in STRATA, which stopped the sound on a unit; the emulator does not read those bits)"""
        if nodes[comp].k == "c" and nodes[comp].x[1] == "LSHI":
            return nodes[m].x[0] != "i" and int(nodes[comp].x[2]) >= 0
        return True

    while left:
        c = [i for i in ready if okregs(i)]
        if not c:
            raise Fail("stuck")
        tight = pressure() <= 3
        def rank(i):
            wait = max(0, ready_t[i] - t)
            return (-(gain(i) if tight else 0), wait > 0, wait, -(H[i] + J[i]))
        c.sort(key=rank)
        if pressure() <= 0:
            g = [i for i in c if gain(i) >= 0]
            if not g:
                raise Fail("pressure")
            c = g
        main = c[0]
        ids = [main]
        if PACK:
            nd = nodes[main]
            iscomp = lambda j: nodes[j].k == "c" or (nodes[j].k == "k" and nodes[j].x == 0)
            if iscomp(main):
                fm = nd.k == "c" and nd.x[0] == "F" and nd.x[1] in ("+", "-", "*") and not nd.x[2]
                if fm:
                    s = [where[v] for v in nd.s]
                    for j in c[1:]:
                        q = nodes[j]
                        if q.k != "c" or q.x[0] != "F" or q.x[2] or q.x[1] not in ("+", "-", "*") or (q.x[1] == "*") == (nd.x[1] == "*"):
                            continue
                        if ready_t[j] > t or q.flag or nd.flag:
                            continue
                        mu, al = (main, j) if nd.x[1] == "*" else (j, main)
                        ms, as_ = [where[v] for v in nodes[mu].s], [where[v] for v in nodes[al].s]
                        if not ((ms[0] < 4 <= ms[1] < 8) or (ms[1] < 4 <= ms[0] < 8)):
                            continue
                        ok = 8 <= as_[0] < 12 <= as_[1]
                        ok2 = nodes[al].x[1] == "+" and 8 <= as_[1] < 12 <= as_[0]
                        if ok or ok2:
                            ids = [mu, al]
                            break
                for j in c:
                    if j not in ids and packs(j) and pair(main, j) and ready_t[j] <= t + 1 and (pressure() > 1 or nodes[j].k == "st"):
                        ids.append(j)
                        break
            elif packs(main):
                for j in c[1:]:
                    if iscomp(j) and pair(j, main) and not nodes[j].flag and ready_t[j] <= t and (pressure() > 1 or gain(j) >= 0):
                        ids = [j, main]
                        break
        for i in ids:
            stalls += 0
        st = max(0, max(ready_t[i] for i in ids) - t)
        stalls += st
        t += st
        # the operand order a multifunction needs
        if len(ids) >= 2 and nodes[ids[0]].k == "c" and nodes[ids[1]].k == "c":
            for q, lo in ((ids[0], 4), (ids[1], 12)):
                s = [where[v] for v in nodes[q].s]
                if s[0] >= lo and s[1] < lo:
                    nodes[q].s = (nodes[q].s[1], nodes[q].s[0])
        if flag in ids:
            flag_at = len(out)
        out.append(commit(ids))
        t += 1
    # what must end elsewhere: a parallel copy. A copy between data registers is a PASS (selas writes `R1 = R2;` as one too), so
    # it sets the flags: with flags wanted at the end the copies stand before the instruction that makes them, where they can
    # (`same` says whether they can)
    mv = {r: where[v] for v, rs in outs.items() for r in rs if where[v] != r}
    copies = []
    while mv:
        d = next((d for d in mv if d not in mv.values()), None)
        if d is None:
            raise Fail("a cycle of copies")
        copies.append(f"R{d} = PASS R{mv.pop(d)};")
    if copies and flag is not None:
        out[flag_at:flag_at] = copies
    else:
        out += copies
    return out, stalls


def addr(x) -> str:
    k, b, o = x
    return f"DM({o}, I{b})" if k == "i" else f"DM(I{b}, M6)" if k == "p" else f"DM({o})"


def imm(v: int) -> str:
    return f"-{(1 << 32) - v:#x}" if v >> 31 else f"{v:#x}"


def seg_stalls(lines) -> int:
    """the same latency table over a written sequence"""
    rt, it_, t, st = {}, {}, 0, 0
    for ln in lines:
        ps = [parse(p.strip() + ";") for p in split(ln)]
        if any(p is None for p in ps):
            t += 1
            continue
        w = 0
        for p in ps:
            for r in p.s:
                w = max(w, rt.get(r, 0) - t)
            if p.ir is not None:
                w = max(w, it_.get(p.ir, 0) - t)
        t += w
        st += w
        for p in ps:
            if p.d is not None:
                rt[p.d] = t + (LAT["ld"] if p.k == "ld" else 2 if p.k == "c" and (p.x[0] == "F" or p.x[2]) else 1)
            if p.k == "si":
                it_[p.x] = t + LAT["si"]
        t += 1
    return st


def split(line: str) -> list[str]:
    return re.split(r", (?=(?:[RFI]\d+ =|DM\())", line.rstrip().rstrip(";"))


# -- D: the check ---------------------------------------------------------------------------------------------------------
def execute(lines, seed, w5=False):
    """run LINES symbolically: registers are opaque values, memory a map over concrete addresses (the bases are chosen so that
    different index registers often meet); -> registers, I registers, memory, the flags' source"""
    rng = random.Random(seed)
    R = {r: ("r", r) for r in range(16)}
    base = {i: 4 * rng.choice((1000, 1000 + rng.randrange(-40, 40), 5000 + 100 * i)) for i in range(16)}
    Ir = dict(base)
    vaddr = {}
    M = {}
    flags = ("f",)
    absread = []
    def norm(x, s):
        return (x, tuple(sorted(s, key=repr)) if x[1] in COMM else tuple(s))
    def load(a):
        return M.get(a, ("m", a))
    for ln in lines:
        ps = [parse(p.strip() + ";") for p in split(ln)]
        mv = [re.match(r"^R(\d+) = R(\d+)$", p.strip()) for p in split(ln)]
        rw, iw, mw = {}, {}, {}
        for p, m in zip(ps, mv):
            if p is None:
                if not m:
                    raise Fail("check: " + ln)
                rw[int(m.group(1))] = R[int(m.group(2))]
                flags = ("fl", ("move", R[int(m.group(2))]))
                continue
            s = [R[r] for r in p.s]
            if p.k in ("ld", "st"):
                k, b, o = p.x
                a = b if k == "a" else Ir[b] + 4 * o
                if w5 and b == 5 and k == "i" and WLO <= o <= WHI and Ir[5] == base[5]:
                    a = ("w", o)
                elif w5 and k == "a" and awin(b) is not None:
                    a = ("w", awin(b))
                if k == "p":
                    iw[b] = Ir[b] + 4
                if p.k == "ld":
                    rw[p.d] = load(a)
                    if k == "a":
                        absread.append(("r", a))
                else:
                    mw[a] = s[0]
                    if k == "a":
                        absread.append(("w", a, s[0]))
            elif p.k == "k":
                rw[p.d] = ("k", p.x)
                if p.alu:
                    flags = ("zero",)
            elif p.k == "si":
                iw[p.x] = vaddr.setdefault(s[0], 4 * random.Random(repr((seed, s[0]))).choice((1000, 1010, 3000 + random.Random(repr(s[0])).randrange(900))))
            else:
                v = norm(p.x, s)
                if p.x[1] == "PASS":
                    v = s[0]
                if p.d is not None:
                    rw[p.d] = v
                if p.alu:
                    flags = ("fl", norm(p.x, s))
        assert len(rw) == len([1 for p, m in zip(ps, mv) if (p is None) or p.d is not None]), "two writes to one register: " + ln
        R.update(rw)
        Ir.update(iw)
        M.update(mw)
    return R, Ir, M, flags, absread


def same(a, b, live, n=6, w5=False) -> bool:
    for seed in range(n):
        x, y = execute(a, seed, w5), execute(b, seed, w5)
        if any(x[0][r] != y[0][r] for r in range(16) if live >> r & 1) or x[1] != y[1]:
            return False
        # (a word written back with what it held is no write)
        mx = {k: v for k, v in x[2].items() if v != ("m", k)}
        my = {k: v for k, v in y[2].items() if v != ("m", k)}
        if w5:                                   # (a window word nobody reads again need not be written)
            dead = lambda m: {k: v for k, v in m.items() if not (isinstance(k, tuple) and not live >> (WORDS_AT + k[1] - WLO) & 1)}
            mx, my = dead(mx), dead(my)
        if mx != my or x[4] != y[4]:
            return False
        if live >> FLAG & 1 and x[3] != y[3]:
            return False
    return True


# -- all of it --------------------------------------------------------------------------------------------------------------
STALL_W = 0.25          # what a modelled stall counts beside an instruction when two orders are compared


def segment(src, seg, live, tries, seed, w5):
    best, cost = src, len(src) + STALL_W * seg_stalls(src)
    if len(seg) < 2:
        return best, 0
    try:
        nodes, need, want = graph(seg, live, w5)
    except Fail:
        return best, 0
    bad = 0
    ss = [nd.s for nd in nodes]
    for k in range(tries):
        for nd, s in zip(nodes, ss):
            nd.s = s
        rng = random.Random(seed * 1000 + k)
        try:
            out, _ = schedule(nodes, need, want, live, rng, 0 if k == 0 else (1, 3, 8, 20)[k % 4])
        except Fail:
            continue
        c = len(out) + STALL_W * seg_stalls(out)
        if c < cost - 1e-9 and len(out) <= len(src):
            if same(src, out, live, w5=w5):
                best, cost = out, c
            else:
                bad += 1
    return best, bad


# leaves written into the routines that call them: no jump there and back (each empties the pipeline on the unit, which no count of
# instructions shows), no moves into and out of the leaf's registers, and the caller's constants and loads shared with it. Only leaves
# with no branch of their own; {leaf: a pattern of the routines it is written into}. {}: none
INLINE = {n: r"_rt_(s|j|o|c|sp|st|f2|l)_" for n in ("sb1", "sb2", "sbi", "obi", "ojb", "jbi", "jbm", "tnb", "recip")}


def inline(items, prefix="wr_fs_"):
    """-> (items, how many calls went)"""
    fl = flow(items)
    names = {i: it.name for i, it in enumerate(items) if it.kind == "label"}
    owner = {}
    for e, (part, _, _) in fl.routines.items():
        if "_rt_" in names[e]:
            for i in part:
                owner[i] = names[e]
    aimed = {}
    for it in items:
        if it.target:
            aimed[it.target] = aimed.get(it.target, 0) + 1
    drop, put = set(), {}
    for j, (e, r) in fl.calls.items():
        pat = INLINE.get(names[e].replace(prefix + "sub_", ""))
        if pat is None or not re.search(pat, owner.get(j, "")):
            continue
        q, body = e + 1, []
        while items[q].kind in ("op", "fix", "text"):
            if items[q].kind != "text":
                body.append(items[q])
            q += 1
        if items[q].kind != "ret" or any(b.kind == "fix" and "I12" in b.line for b in body):
            raise AssertionError(f"{names[e]} is no plain leaf")
        a = j - 1                                # the return address, before the call's own arguments
        while not (items[a].name or "").startswith("retaddr:"):
            a -= 1
        if aimed.get(names[r]) or any(it.kind not in ("text", "label") for it in items[j + 1:r]):
            continue
        drop |= {a, *range(j, r + 1)}
        put[j] = body
    out = []
    for i, it in enumerate(items):
        out += put.get(i, [])
        if i not in drop:
            out.append(it)
    return out, len(put)


SMP = True              # gen_smp_asm runs it too
ON = True               # gen_fascia_asm runs it. False: the generators' text as it was
TRIES = 12              # orders tried for a segment (the best by instructions, then the modelled stalls)


def _work(a):
    return segment(*a)


def _all(jobs, workers, cache_file, log):
    """{key: (lines, refused)} for {key: segment's arguments}; what a former run of this very file found is read back"""
    import hashlib
    import json
    import os
    import pathlib
    me = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()[:16]
    name = {k: hashlib.sha256(repr((me, a[0], a[2:])).encode()).hexdigest()[:32] for k, a in jobs.items()}
    old = {}
    if cache_file and os.path.exists(cache_file):
        old = json.loads(pathlib.Path(cache_file).read_text())
    got = {k: tuple(old[name[k]]) for k in jobs if name[k] in old}
    todo = sorted((k for k in jobs if k not in got), key=lambda k: -len(jobs[k][0]))
    if log:
        log(f"asmopt: {len(jobs)} segments, {len(got)} known already")
    if todo and workers > 1:
        import multiprocessing as mp
        with mp.Pool(workers) as p:
            res = p.map(_work, [jobs[k] for k in todo], chunksize=1)
    else:
        res = [segment(*jobs[k]) for k in todo]
    got.update(zip(todo, res))
    if cache_file:
        pathlib.Path(cache_file).write_text(json.dumps({name[k]: got[k] for k in jobs}))
    return got


def optimize(text: str, tries: int = TRIES, log=None, workers: int = 4, cache_file=None, pairs_file=None) -> str:
    items = scan(text.split("\n"))
    n0 = sum(it.kind in ("op", "fix", "jump", "cjump", "ret", "call") for it in items)
    gone, put = 0, 0
    if INLINE:
        items, put = inline(items)
    while True:
        fl = flow(items)
        F = facts(items, fl)
        items, g = drop_known(items, F)
        gone += g
        if not g:
            break
    w5 = five_of(items, F)
    lout = liveness(items, fl, w5)
    out, i, n, bad, jobs, runs = [], 0, len(items), 0, {}, {}
    while i < n:
        if items[i].kind != "op":
            i += 1
            continue
        j = i
        while j < n and items[j].kind == "op":
            j += 1
        src = [it.line.split("//")[0].strip() for it in items[i:j]]
        seg = [x for it in items[i:j] for x in ops_of(it)]
        live, w = lout[j - 1], w5[i] is True
        key = (tuple(src), live, w)
        jobs.setdefault(key, (src, seg, live, tries, 7, w))
        runs[i] = (j, key)
        i = j
    done = _all(jobs, workers, cache_file, log)
    if pairs_file:                               # for scripts/asmopt_concrete.py
        import json
        import pathlib
        pathlib.Path(pairs_file).write_text(json.dumps([[k[0], done[k][0], str(k[1]), k[2]] for k in jobs]))
    i = 0
    while i < n:
        if i not in runs:
            out.append(items[i].line)
            i += 1
            continue
        j, key = runs[i]
        new, b = done[key]
        bad += b
        note = {it.line.split("//")[0].strip(): it.line for it in items[i:j]}
        out += [note.get(t, "      " + t) for t in new]
        i = j
    n1 = sum(ln.startswith("      ") and bool(ln.split("//")[0].strip()) for ln in out)
    if log:
        log(f"asmopt: {n0} -> {n1} instructions ({put} leaf calls written in; {gone} held already; {bad} rebuilt segments refused by the check; "
            f"{sum(x is True for x in w5)} of {n} lines with I5 at the scratch)")
    return "\n".join(out)


def stamp(text: str) -> str:
    """the line gen_fascia_asm.py and gen_smp_asm.py write into the finished file: which text it was made from, by which optimizer. A test
    makes the text again and compares (optimizing it again takes minutes): a program changed without regenerating ships old code"""
    import hashlib
    import pathlib
    h = lambda b: hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()       # noqa: E731
    return f"// asmopt: from text {h(text.encode())[:32]} by asmopt.py {h(pathlib.Path(__file__).read_bytes())[:32]}"
