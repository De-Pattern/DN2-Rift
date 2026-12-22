"""The model's own source as the DSP's set-up code: a walk over its syntax tree that calls FASCIA's expression compiler (fascia.program.Gen).

model.py is written once. Its per-block arithmetic is Python on float32; here the same lines become words and instructions, in the same order and
with the same roundings, so the DSP equals live.py because both are that source. What is known when the code is made (a constant, a loop over a
range) is settled here; the rest becomes code. A name holds one type. Every value kept has its own word (Words), named by where it lives."""
from __future__ import annotations

import ast
import inspect
import re

from ..fascia import program as FP_
from ..fascia2 import program as F2P
from ..fascia2.live import FLQ
from . import live as V
from . import model as M
from . import program as SP

E, Mv, Kc, Op, Fn = FP_.E, FP_.Mv, FP_.Kc, FP_.Op, FP_.Fn
CMP = {ast.Lt: "LT", ast.LtE: "LE", ast.Gt: "GT", ast.GtE: "GE", ast.Eq: "EQ", ast.NotEq: "NE"}
FLIP = {"LT": "GT", "LE": "GE", "GT": "LT", "GE": "LE", "EQ": "EQ", "NE": "NE"}


MODE_WORDS = tuple(vars(M.Mode(0.0, 0.0)))
STATE = 180                                            # words a voice keeps, at most


def proto_player():
    return V.Player(0, lambda x: x, V.Wander())


# a line's attributes -> its kernels' words
LINE_OF = {n: n for n in ("d", "dd", "w", "n", "c", "g", "k", "dx", "dy", "lp", "bow", "dp")}
LINE_OF.update({f"ap.{j}": w for j, w in enumerate(("x0", "y0", "x1", "y1"))})


class Block:
    """one of the voice's blocks of SUB samples"""

    def __init__(self, j: int, a: int):
        self.j, self.a = j, a


class Words:
    """name -> the word's address, given out as names come"""

    def __init__(self, at: int, end: int, sin: int, rets: int, shared: dict | None = None):
        self.C, self.at, self.end, self.sin, self.rets = {}, at + 4 * STATE, end, sin, rets
        self.shared = shared or {}                         # temporaries never alive together, in one word (share())
        self.pool = self.reserve(1 + max(self.shared.values(), default=-1))
        self.kept = self.sat = at                         # what a voice keeps between blocks: together, STATE words at most
        self.players = self.reserve(1)                     # where the players' records lie (the slot's own memory: not copied here)
        self.blocks = self.reserve(7 * M.SUB)              # the voice's blocks, in Voice.blocks' order: U Z G Y X P B
        self.line = self.reserve(len(SP.Q_WORDS), True)          # the primary's line, as its kernels read it
        self.out = self.reserve(len(SP.O_WORDS), True)           # the voice's end
        self.cloud = self.reserve(5)
        for a, k in (("md", 4), ("body", 3)):               # the modes' records (model.Mode), together
            for j in range(k):
                for w in MODE_WORDS:
                    self.word(f"self.{a}.{j}.{w}")
        for n, w in LINE_OF.items():
            self.C["self.line." + n] = self.line + 4 * SP.Q_[w]
        for n in ("dx", "dy", "f1", "f2", "amp"):
            self.C["self." + n] = self.out + 4 * SP.O_[n]
        self.tables, self.tab_at = {}, at + 0x100000       # (the walk places them: tab_at)

    def table(self, row: tuple, isint: bool) -> int:
        """a row of constants' address"""
        key = (isint, row)
        if key not in self.tables:
            self.tables[key] = self.tab_at + 4 * sum(len(r) for _, r in self.tables)
        return self.tables[key]

    def table_words(self):
        """(address, bits) of every table's words"""
        for (isint, row), a in self.tables.items():
            for j, v in enumerate(row):
                yield a + 4 * j, v & 0xFFFFFFFF if isint else FP_.bits(v)

    def reserve(self, n: int, kept: bool = False) -> int:
        if kept:
            self.sat += 4 * n
            assert self.sat <= self.kept + 4 * STATE, "the voice keeps too much"
            return self.sat - 4 * n
        self.at += 4 * n
        assert self.at <= self.end, "out of words"
        return self.at - 4 * n

    def word(self, name: str) -> int:
        """KEPT: the voice's own; its knobs (self.k, self.p) are read anew each block"""
        if name in self.shared:
            return self.pool + 4 * self.shared[name]
        if name not in self.C:
            self.C[name] = self.reserve(1, name.startswith("self.") and not name.startswith(("self.k.", "self.p.", "self.bpm")))
        return self.C[name]


class Obj:
    """an object of the model: PROTO shows its shape; its words are PREFIX.attribute, or a record's at I4 (REC: attribute -> word offset)"""

    def __init__(self, proto, prefix, rec=None):
        self.proto, self.prefix, self.rec = proto, prefix, rec


class Cond:
    def __init__(self, kind, *a):
        self.kind, self.a = kind, a


class Ret(Exception):
    pass


RETS = 40                                              # the routines' return words


class Gen(F2P.V2):
    """FASCIA's compiler on SILT 2's words"""

    def rt_named(self, name: str, body) -> None:
        if name not in self.rts:
            assert len(self.rt_ret) < RETS, f"{len(self.rt_ret) + 1} routines"
            self.rts[name] = body
            self.rt_ret[name] = self.L.rets + 4 * len(self.rt_ret)


def is_obj(v) -> bool:
    """one of the model's own objects? (PyPy's numpy numbers have a __dict__ too)"""
    return type(v).__module__ in (M.__name__, V.__name__)


def is_int(v) -> bool:
    return isinstance(v, Mv) and v.isint


def number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def record(proto) -> dict:
    """a player's words: attribute (a wander's x and y, the all-passes, too) -> offset; its line's kernel words come first (STRIDE in all)"""
    out = {n: SP.Q_[w] for n, w in LINE_OF.items() if not n.startswith("ap")}
    at = len(SP.Q_WORDS)
    for n, v in vars(proto).items():
        if n in ("b", "ap", "flq", "a", "v", "nap", "drain") or n in out:       # (a, v: Line.read's results, kept by Python alone)
            continue
        for m in ([n + "." + q for q in vars(v)] if is_obj(v) else [n]):
            out[m] = at
            at += 1
    return out


def stride(rec: dict) -> int:
    return max(rec.values()) + 1


class T:
    """translates functions of model.py for the generator G; PROTO: a live voice, for the shapes"""

    def __init__(self, g, words: Words, proto):
        self.g, self.p, self.W, self.proto = g, g.p, words, proto
        self.tree = {n.name: n for n in ast.parse(inspect.getsource(M)).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        self.ctx = ""
        self.rec = record(proto.pl[0])
        self.shared: dict = {}

    # -- words -------------------------------------------------------------------------------------------------------
    def at(self, name, isint=False) -> Mv:
        return Mv("a", self.W.word(name), isint=isint)

    def tmp(self, node, isint=False, tag="") -> Mv:
        m = self.at(f"t{self.ctx}.{node.lineno}.{node.col_offset}{tag}", isint)
        m.temp = True                                       # written at this one place
        return m

    def store(self, m: Mv, v) -> None:
        g, p = self.g, self.p
        if m.isint:
            if isinstance(v, (int, bool)):
                return g.iset(m, int(v))
            if isinstance(v, Cond):
                g.iset(m, 0)
                return self.branch(v, lambda: g.iset(m, 1))
            assert is_int(v), f"a float into the integer word {m.a:#x}"
            g.ld(0, v)
            return g.st(m, 0)
        g.set(m, self.fl(v))

    def fl(self, v) -> E:
        """a value as a float expression"""
        if number(v):
            return Kc(float(V.F(v)))
        if is_int(v):
            return FP_.fi(v)
        assert isinstance(v, E), f"not a number: {v!r}"
        return v

    def keep(self, node, v, tag="k"):
        """V in a word of its own, unless it is one or a constant"""
        if isinstance(v, E) and not isinstance(v, (Mv, Kc)):
            m = self.tmp(node, tag=tag)
            self.store(m, v)
            return m
        return v

    # -- names -------------------------------------------------------------------------------------------------------
    def attr(self, o, n):
        if isinstance(o, Obj):
            if n == "blocks":
                return tuple(Block(j, self.W.blocks + 4 * M.SUB * j) for j in range(7))
            v = getattr(o.proto, n)
            if n == "pl":                                   # the players by their own addresses
                self.g.ld(0, Mv("a", self.W.players, isint=True))
                self.p.seti(4, 0)
                return [Obj(q, "", {a: stride(self.rec) * j + w for a, w in self.rec.items()}) for j, q in enumerate(v)]
            if o.rec is not None:
                full = o.prefix + n
                if is_obj(v):
                    return Obj(v, full + ".", o.rec)
                return Mv("i", 4, o.rec[full], isint=isinstance(v, (int, bool)))
            return self.shape(v, o.prefix + n)
        raise TypeError(o)

    def shape(self, v, name):
        if v is V.Dsp:
            return v
        if isinstance(v, bool) or isinstance(v, int):
            return self.at(name, True)
        if isinstance(v, (float, V.F)):
            return self.at(name)
        if isinstance(v, (list, tuple)):
            return [self.shape(x, f"{name}.{j}") for j, x in enumerate(v)]
        if isinstance(v, dict):
            return {c: self.shape(x, f"{name}.{c}") for c, x in v.items()}
        return Obj(v, name + ".")

    # -- functions --------------------------------------------------------------------------------------------------
    def method(self, cls, name):
        for c in type(cls).__mro__ if not isinstance(cls, str) else ():
            d = self.tree.get(c.__name__)
            for f in (d.body if d else ()):
                if isinstance(f, ast.FunctionDef) and f.name == name:
                    return f
        raise KeyError(name)

    def inline(self, node, f: ast.FunctionDef, args, stop=None):
        """F's body here; its value"""
        was, env = (self.ctx, getattr(self, "env", None), getattr(self, "many", None)), {}
        for a, v in zip(f.args.args, args):
            env[a.arg] = self.keep(node, v, "a" + a.arg)
        self.ctx = f"{was[0]}/{f.name}{node.lineno if node is not None else ''}"
        count: dict = {}
        for n in ast.walk(f):
            ts = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AugAssign) else []
            for t in ts:
                for x in (t.elts if isinstance(t, ast.Tuple) else [t]):
                    if isinstance(x, ast.Name):
                        count[x.id] = count.get(x.id, 0) + 1
        self.env, self.many = env, {n for n, c in count.items() if c > 1 or n in env}
        out = None
        try:
            self.body(f.body, stop)
        except Ret as r:
            out = r.args[0]
        self.last = self.env
        self.ctx, self.env, self.many = was
        return out

    def body(self, stmts, stop=None) -> None:
        for s in stmts:
            if stop is not None and s.lineno >= stop:
                return
            getattr(self, "s_" + type(s).__name__)(s)

    # -- statements --------------------------------------------------------------------------------------------------
    def s_Expr(self, s):
        if not isinstance(s.value, ast.Constant):
            self.ex(s.value)

    def s_Return(self, s):
        raise Ret(None if s.value is None else self.held(s.value))

    def held(self, node):
        v = self.ex(node)
        return tuple(self.keep(node, x, f"r{j}") for j, x in enumerate(v)) if isinstance(v, tuple) else self.keep(node, v, "r")

    def s_Assign(self, s):
        v = self.ex(s.value)
        if isinstance(v, tuple) and any(isinstance(t, ast.Tuple) for t in s.targets):
            # (all the right side before any of the left: a, b = b, a)
            v = tuple(self.keep(s, x, f"p{j}") for j, x in enumerate(v))
        elif len(s.targets) > 1:
            v = self.keep(s, v)
        for t in s.targets:
            self.assign(t, v, s)

    def assign(self, t, v, s):
        if isinstance(t, ast.Tuple):
            for j, x in enumerate(t.elts):
                self.assign(x, v[j], s)
        elif isinstance(t, ast.Name):
            if t.id in self.many and (number(v) or isinstance(v, (E, Cond, bool))):
                old = self.env.get(t.id)
                isint = is_int(v) or isinstance(v, (int, bool, Cond))
                m = old if isinstance(old, Mv) and old.kind == "a" and getattr(old, "own", False) else None
                if m is None:
                    m = self.at(f"v{self.ctx}.{t.id}", isint)
                    m.own = True
                self.store(m, v)
                self.env[t.id] = m
            elif getattr(v, "temp", False):                 # a name given once: the value's own word is its word
                self.env[t.id] = v
            elif isinstance(v, (E, Cond)) and not isinstance(v, Kc):
                m = self.at(f"v{self.ctx}.{t.id}", is_int(v) or isinstance(v, Cond))
                self.store(m, v)
                self.env[t.id] = m
            else:
                self.env[t.id] = v
        elif isinstance(t, ast.Attribute):
            self.store(self.attr(self.ex(t.value), t.attr), v)
        elif isinstance(t, ast.Subscript):
            box, k = self.ex(t.value), self.ex(t.slice)
            if isinstance(box, Block):
                v = self.keep(s, v, "bs")
                self.point(box, k)
                self.g.ld(0, v) if isinstance(v, Mv) else self.p.fconst(0, v)
                return self.p.sti(0, 1, 0)
            if isinstance(box[k], list):
                return [self.store(m, x) for m, x in zip(box[k], v)]
            assert isinstance(k, int) and isinstance(box, list), ast.unparse(t)
            if isinstance(box[k], Mv) and number(v) | isinstance(v, E):
                self.store(box[k], v)
            else:
                box[k] = tuple(self.keep(s, x, f"b{k}.{j}") for j, x in enumerate(v)) if isinstance(v, tuple) else self.keep(s, v, f"b{k}")
        else:
            raise TypeError(ast.dump(t))

    def s_AugAssign(self, s):
        self.assign(s.target, self.binop(s, type(s.op), self.ex(s.target), self.ex(s.value)), s)

    def s_If(self, s):
        c = self.ex(s.test)
        self.branch(c, lambda: self.body(s.body), (lambda: self.body(s.orelse)) if s.orelse else None)

    def s_While(self, s):
        p = self.p
        if p.run:
            go = [True]
            while go[0]:
                go[0] = False

                def once():
                    self.body(s.body)
                    go[0] = True
                self.branch(self.ex(s.test), once)
            return
        top = p.label("while")
        p.place(top)

        def once():
            self.body(s.body)
            p.jump("", top)
        self.branch(self.ex(s.test), once)

    def s_For(self, s):
        it = s.iter
        if isinstance(it, ast.Subscript) and isinstance(it.slice, ast.Slice):
            return self.each(s, self.ex(it.slice.upper), self.ex(it.value) if ast.unparse(it.value) != "self.pl" else None)
        was = self.ctx
        for n, v in enumerate(self.ex(it)):
            self.ctx = f"{was}[{n}]"
            if isinstance(s.target, ast.Tuple):
                self.unpack(s.target, v)
            else:
                self.env[s.target.id] = v
            self.body(s.body)
        self.ctx = was

    def unpack(self, t, v):
        for x, y in zip(t.elts, v):
            self.unpack(x, y) if isinstance(x, ast.Tuple) else self.env.__setitem__(x.id, y)

    def each(self, s, n, objs=None):
        """`for Q in self.pl[:n]`: one body, the record at I4 (OBJS: another list of like objects)"""
        g, p = self.g, self.p
        left, rec = self.tmp(s, True, "left"), self.tmp(s, True, "rec")
        self.store(left, n)
        if objs is None:
            first, offs, size = Mv("a", self.W.players, isint=True), self.rec, stride(self.rec)
            self.env[s.target.id] = Obj(self.proto.pl[0], "", offs)
        else:                                               # their words lie together, in the order they are named
            offs = {a: j for j, a in enumerate(vars(objs[0].proto))}
            size = len(offs)
            at = [[self.W.word(o.prefix + a) for a in offs] for o in objs]
            first = at[0][0]
            assert [x for r in at for x in r] == [first + 4 * k for k in range(size * len(objs))], "not together"
            self.env[s.target.id] = Obj(objs[0].proto, "", offs)
        self.store(rec, first)
        self.rec_at = rec

        def one():
            g.ld(0, rec)
            p.seti(4, 0)
            self.body(s.body)
            g.ld(8, rec)
            p.iconst(9, 4 * size)
            p.iop(8, 8, "+", 9)
            g.st(rec, 8)
            g.ld(8, left)
            p.iconst(9, 1)
            p.iop(8, 8, "-", 9)
            g.st(left, 8)
        go = lambda body: g.icmp(left, "GT", 0, body)
        if p.run:
            while True:
                on = []
                go(lambda: (one(), on.append(1)))
                if not on:
                    return
        top = p.label("each")
        p.place(top)
        go(lambda: (one(), p.jump("", top)))

    # -- conditions ------------------------------------------------------------------------------------------------
    def branch(self, c, then, else_=None) -> None:
        g = self.g
        if isinstance(c, Cond):
            if c.kind == "f":
                a, op, b = c.a
                return g.cmp(a, op, b, then, else_)
            if c.kind == "i":
                a, op, b = c.a
                return g.icmp(a, op, b, then, else_)
            if c.kind == "not":
                if else_ is None:
                    f = self.flag(c.a[0], c.a[1])
                    return g.icmp(f, "EQ", 0, then)
                return self.branch(c.a[0], else_, then)
            if c.kind == "and" and else_ is None:
                node, parts = c.a

                def rest(j):
                    if j == len(parts):
                        return then()
                    self.branch(self.ex(parts[j]), lambda: rest(j + 1))
                return rest(0)
            return g.icmp(self.flag(c, c.a[0]), "NE", 0, then, else_)
        if isinstance(c, Mv) and c.isint:
            return g.icmp(c, "NE", 0, then, else_)
        if isinstance(c, E):
            return g.cmp(c, "NE", 0.0, then, else_)
        if c:
            then()
        elif else_ is not None:
            else_()

    def flag(self, c, node) -> Mv:
        """C as a word, 1 or 0"""
        g, f = self.g, self.tmp(node, True, "flag")
        if c.kind == "or":
            g.iset(f, 1)

            def rest(j):
                if j == len(c.a[1]):
                    return g.iset(f, 0)
                self.branch(self.ex(c.a[1][j]), lambda: None, lambda: rest(j + 1))
            rest(0)
        else:
            g.iset(f, 0)
            self.branch(c, lambda: g.iset(f, 1))
        return f

    # -- expressions -----------------------------------------------------------------------------------------------
    def ex(self, n):
        return getattr(self, "e_" + type(n).__name__)(n)

    def e_Constant(self, n):
        return n.value

    def e_Name(self, n):
        if n.id in self.env:
            return self.env[n.id]
        if n.id == "math":
            return M.math
        return getattr(M, n.id)

    def e_Attribute(self, n):
        o = self.ex(n.value)
        return self.attr(o, n.attr) if isinstance(o, Obj) else getattr(o, n.attr)

    def e_Tuple(self, n):
        out = []
        for x in n.elts:
            out += list(self.ex(x.value)) if isinstance(x, ast.Starred) else [self.ex(x)]
        return tuple(out)

    def e_List(self, n):
        return list(self.e_Tuple(n))

    def e_ListComp(self, n):
        c, = n.generators
        out, was, env = [], self.ctx, dict(self.env)
        for j, v in enumerate(self.ex(c.iter)):
            self.ctx = f"{was}[{j}]"
            self.unpack(c.target, v) if isinstance(c.target, ast.Tuple) else self.env.__setitem__(c.target.id, v)
            out.append(self.held(n.elt))
        self.ctx, self.env = was, env
        return out

    e_GeneratorExp = e_ListComp

    def e_Subscript(self, n):
        box, k = self.ex(n.value), self.ex(n.slice)
        if isinstance(box, Block):
            m = self.tmp(n, tag="bl")
            self.point(box, k)
            self.p.ldi(0, 0, 1)
            self.g.st(m, 0)
            return m
        if not isinstance(k, Mv):
            return box[k]
        items = list(box.items()) if isinstance(box, dict) else list(enumerate(box))     # a table by a number not known yet
        if isinstance(items[0][1], (tuple, list)):
            return tuple(self.pick(n, k, [(i, v[j]) for i, v in items], f"s{j}") for j in range(len(items[0][1])))
        return self.pick(n, k, items, "s")

    def point(self, box: Block, k) -> None:
        """I1 to the block's word K, held inside it"""
        p = self.p
        if isinstance(k, int):
            p.iconst(8, box.a + 4 * k)
        else:
            self.g.ld(8, k)
            for op, v in (("MAX", 0), ("MIN", M.SUB - 1)):
                p.iconst(9, v)
                p.iop(8, 8, op, 9)
            p.lsh(8, 8, 2)
            p.iconst(9, box.a)
            p.iop(8, 8, "+", 9)
        p.seti(1, 8)

    def pick(self, n, k, items, tag):
        """the item at K: constants from a table of this program's own (Words.tables), read by its address"""
        isint = all(isinstance(v, int) or is_int(v) for _, v in items)
        m, p = self.tmp(n, isint, tag), self.p
        if all(number(v) for _, v in items):
            row = tuple(int(v) if isint else float(V.F(v)) for _, v in items)
            self.g.ld(8, k)
            p.iconst(9, items[0][0])
            p.iop(8, 8, "-", 9)
            p.iconst(9, 0)
            p.iop(8, 8, "MAX", 9)
            p.iconst(9, len(row) - 1)
            p.iop(8, 8, "MIN", 9)                           # (whatever the word holds, the read is in the table)
            p.lsh(8, 8, 2)
            p.iconst(9, self.W.table(row, isint))
            p.iop(8, 8, "+", 9)
            p.seti(1, 8)
            p.ldi(0, 0, 1)
            self.g.st(m, 0)
            return m

        def rest(j):
            if j == len(items) - 1:
                return self.store(m, items[j][1])
            self.g.icmp(k, "EQ", items[j][0], lambda: self.store(m, items[j][1]), lambda: rest(j + 1))
        rest(0)
        return m

    def e_IfExp(self, n):
        c = self.ex(n.test)
        if not isinstance(c, (Cond, E)):
            return self.ex(n.body if c else n.orelse)
        if isinstance(n.body, ast.Tuple):                    # a pair by a condition: a word for each
            pairs = list(zip(n.body.elts, n.orelse.elts))
            ms = [self.tmp(n, self.typ(x) and self.typ(y), f"if{j}") for j, (x, y) in enumerate(pairs)]
            self.branch(c, lambda: [self.store(m, self.ex(x)) for m, (x, _) in zip(ms, pairs)],
                        lambda: [self.store(m, self.ex(y)) for m, (_, y) in zip(ms, pairs)])
            return tuple(ms)
        kinds = [self.typ(x) for x in (n.body, n.orelse)]
        m = self.tmp(n, all(kinds), "if")
        self.branch(c, lambda: self.store(m, self.ex(n.body)), lambda: self.store(m, self.ex(n.orelse)))
        return m

    def typ(self, n) -> bool:
        """is this arm an integer? (its text alone: no code)"""
        if isinstance(n, ast.Constant):
            return isinstance(n.value, int)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "int":
            return True
        if isinstance(n, ast.IfExp):
            return self.typ(n.body) and self.typ(n.orelse)
        if isinstance(n, ast.Name):
            v = self.ex(n)
            return is_int(v) or isinstance(v, int)
        return False

    def e_UnaryOp(self, n):
        v = self.ex(n.operand)
        if isinstance(n.op, ast.Not):
            return Cond("not", v if isinstance(v, Cond) else self.true(v), n) if isinstance(v, (Cond, E)) else not v
        assert isinstance(n.op, ast.USub)
        if is_int(v):
            return self.binop(n, ast.Sub, 0, v)
        return -v

    def true(self, v) -> Cond:
        return Cond("i", v, "NE", 0) if is_int(v) else Cond("f", v, "NE", 0.0)

    def e_BoolOp(self, n):
        first = self.ex(n.values[0])
        kind = "and" if isinstance(n.op, ast.And) else "or"
        if not isinstance(first, (Cond, E)):
            if bool(first) == (kind == "or"):
                return first
            return self.ex(n.values[1]) if len(n.values) == 2 else self.e_BoolOp(ast.copy_location(ast.BoolOp(n.op, n.values[1:]), n))
        return Cond(kind, n, n.values)

    def e_Compare(self, n):
        assert len(n.ops) == 1, ast.unparse(n)
        a, op, b = self.ex(n.left), type(n.ops[0]), self.ex(n.comparators[0])
        if op is ast.In:
            if not isinstance(a, E):
                return a in b
            top = max(max(b), 9)
            f = self.pick(n, a, [(v, 1 if v in b else 0) for v in range(top + 1)], "in")
            return f
        c = CMP[op]
        if not isinstance(a, E) and not isinstance(b, E):
            return {"LT": a < b, "LE": a <= b, "GT": a > b, "GE": a >= b, "EQ": a == b, "NE": a != b}[c]
        if is_int(a) and isinstance(b, int):
            return Cond("i", a, c, b)
        if is_int(b) and isinstance(a, int):
            return Cond("i", b, FLIP[c], a)
        return Cond("f", self.fl(a), c, self.fl(b))

    def e_BinOp(self, n):
        a = self.ex(n.left)
        return self.binop(n, type(n.op), a, self.ex(n.right))

    def binop(self, n, op, a, b):
        if not isinstance(a, E) and not isinstance(b, E):
            f = {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b, ast.Div: lambda: a / b, ast.Pow: lambda: a ** b,
                 ast.Mod: lambda: a % b, ast.BitAnd: lambda: a & b}
            return f[op]()
        if all(is_int(x) or (isinstance(x, int) and not isinstance(x, bool)) for x in (a, b)) and op in (ast.Add, ast.Sub):
            p, m = self.p, self.tmp(n, True, "i")
            for r, x in ((8, a), (9, b)):
                self.g.ld(r, x) if isinstance(x, Mv) else p.iconst(r, x)
            p.iop(8, 8, "+" if op is ast.Add else "-", 9)
            self.g.st(m, 8)
            return m
        if op is ast.Pow:
            assert b == 2
            a = self.keep(n, a)
            return a * a
        if op is ast.Div:
            assert number(b) and M.math.frexp(b)[0] == 0.5, f"a division: {ast.unparse(n)}"
            return self.fl(a) * Kc(1.0 / b)
        a, b = self.fl(a), self.fl(b)
        return {ast.Add: "__add__", ast.Sub: "__sub__", ast.Mult: "__mul__"}[op] and Op({ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[op], a, b)

    # -- calls ------------------------------------------------------------------------------------------------------
    def e_Call(self, n):
        f = n.func
        if isinstance(f, ast.Attribute):
            o = self.ex(f.value)
            if o is V.Dsp:
                return self.prim(n, f.attr, [self.ex(a) for a in n.args])
            if isinstance(o, Obj):
                if isinstance(o.proto, M.Rng):
                    m = self.tmp(n, tag=f.attr)
                    self.draw(m, f.attr)
                    return m
                if isinstance(o.proto, M.Wander):
                    return self.wander(n, o, [self.ex(a) for a in n.args])
                return self.inline(n, self.method(o.proto, f.attr), [o] + [self.ex(a) for a in n.args])
            assert not any(isinstance(self.ex(a), E) for a in n.args), ast.unparse(n)
            return getattr(o, f.attr)(*[self.ex(a) for a in n.args])
        args = [self.ex(a) for a in n.args]
        name = f.id
        if name in PASSES:
            return PASSES[name](self, n, *args)
        if name == "list" and isinstance(args[0], Block):
            return args[0]
        if name in ("range", "zip", "enumerate", "len", "float", "list") or not any(isinstance(a, (E, Cond, Obj)) for a in args):
            if name in self.tree:
                return getattr(M, name)(*args) if name == "clip" else self.inline(n, self.tree[name], args)
            return {"range": range, "zip": zip, "enumerate": enumerate, "len": len, "float": float, "list": list, "int": int, "min": min,
                    "max": max, "abs": abs, "bool": bool}[name](*args)
        if name == "clip":
            return self.pair(n, "MIN", self.pair(n, "MAX", args[0], args[1]), args[2])
        if name in ("min", "max"):
            v = args[0]
            for x in args[1:]:
                v = self.pair(n, name.upper(), v, x)
            return v
        if name == "abs":
            return FP_.ab(self.fl(args[0]))
        if name == "int":
            v, = args
            if is_int(v):
                return v
            m = self.tmp(n, True, "t")
            self.g.ev(self.fl(v), 0)
            self.p.trunc(0, 0)
            self.g.st(m, 0)
            return m
        if name == "curve":
            return self.once(n, name, self.tree[name], args[1:], lambda ws: [args[0]] + ws)
        return self.inline(n, self.tree[name], args)

    def once(self, n, name, f, args, whole):
        """F as a routine: its arguments in words of its own, its value in another, copied to this call's"""
        ws = [self.at(f"{name}.{j}", is_int(a) or isinstance(a, int)) for j, a in enumerate(args)]
        out = self.at(name + ".out")
        for w, a in zip(ws, args):
            self.store(w, a)

        def run():
            was = self.ctx, getattr(self, "env", {}), getattr(self, "many", set())
            self.ctx, self.env, self.many = "", {}, set()
            self.store(out, self.inline(None, f, whole(ws)))
            self.ctx, self.env, self.many = was
        self.g.rt("s2_" + name, run)
        m = self.tmp(n, tag="call")
        self.store(m, out)
        return m

    def wander(self, n, o, args):
        """Wander.step: its two words go through the routine's own"""
        x, y = self.attr(o, "x"), self.attr(o, "y")
        mine = Obj(o.proto, "wander.")
        for a in "xy":
            self.store(self.attr(mine, a), {"x": x, "y": y}[a])
        m = self.once(n, "step", self.method(o.proto, "step"), args[:1], lambda ws: [mine] + ws + [args[1]])
        self.store(x, self.attr(mine, "x"))
        self.store(y, self.attr(mine, "y"))
        return m

    def pair(self, n, op, a, b):
        if all(is_int(x) or isinstance(x, int) for x in (a, b)):
            p, m = self.p, self.tmp(n, True, op)
            for r, x in ((8, a), (9, b)):
                self.g.ld(r, x) if isinstance(x, Mv) else p.iconst(r, x)
            p.iop(8, 8, op, 9)
            self.g.st(m, 8)
            return m
        return Op(op, self.fl(a), self.fl(b))

    def prim(self, n, name, args):
        """live.Dsp's"""
        if name == "f":
            return self.fl(args[0]) if isinstance(args[0], E) else float(V.F(args[0]))
        if name == "rot":
            r, h = self.keep(n, args[0], "r"), self.keep(n, self.fl(args[1]) * Kc(M.math.pi), "h")
            s, c = self.keep(n, Fn("sinp", h), "s"), self.keep(n, Fn("cosp", h), "c")
            r = self.fl(r)
            return r * (Kc(1.0) - (Kc(2.0) * s) * s), r * ((Kc(2.0) * s) * c)
        if not any(isinstance(a, E) for a in args):
            return float(getattr(V.Dsp, name)(V.F(args[0])))
        x = self.fl(args[0])
        if name in ("exp2", "recip", "sqrt"):
            return Fn(name, x)
        if name == "soft":
            return F2P.soft(x)
        if name == "sint":
            return Fn("tab", x * Kc(256.0))
        if name == "flq":
            return (x + Kc(float(FLQ))) - Kc(float(FLQ))
        x = self.keep(n, x, "x")
        if name == "tan":
            return Fn("sinp", x) * Fn("recip", Fn("cosp", x))
        if name == "floor":
            i, m = self.tmp(n, True, "t"), self.tmp(n, tag="f")
            self.g.ev(x, 0)
            self.p.trunc(0, 0)
            self.g.st(i, 0)
            self.g.set(m, FP_.fi(i))
            self.g.cmp(m, "GT", x, lambda: self.g.set(m, m - Kc(1.0)))
            return m
        raise KeyError(name)

    def draw(self, m: Mv, kind: str) -> None:
        """model.Rng: bi, or u = bi / 2 + 1/2: routines, the value in F8"""
        p, s = self.p, self.at("self.rng.s", True)

        def bi():
            self.g.ld(0, s)
            for k in (13, -17, 5):
                p.lsh(12, 0, k)
                p.xor(0, 0, 12, 13)
            self.g.st(s, 0)
            p.iconst(12, 0)
            p.float_(8, 0, 12)
            p.fconst(9, 4.656612873077393e-10)
            p.fop(8, 8, "*", 9)

        def u():
            bi()
            p.fconst(9, 0.5)
            p.fop(8, 9, "*", 8)
            p.fop(8, 8, "+", 9)
        self.g.rt("s2_" + kind, u if kind == "u" else bi)
        self.g.st(m, 8)

    # -- the passes: numbers to registers, blocks to I1 and I2, the kernel as a routine, what it keeps back to words ---------
    def kernel(self, n, name, body, i1=None, i2=None, i3=None, regs=None, keeps=()):
        """KEEPS: (register, is it an integer) -> a word for each"""
        g, p = self.g, self.p
        regs = {r: self.keep(n, v, f"g{r}") for r, v in (regs or {}).items()}
        for i, a in ((1, i1), (2, i2), (3, i3)):
            if a is not None:
                g.ld(12, a) if isinstance(a, Mv) else p.iconst(12, a.a if isinstance(a, Block) else a)
                p.seti(i, 12)
        for r, v in regs.items():
            if isinstance(v, Mv):
                g.ld(r, v)
            elif isinstance(v, Kc):
                p.fconst(r, v.v)
            else:
                p.iconst(r, v) if isinstance(v, int) else p.fconst(r, v)
        g.rt("s2_" + name, lambda: body(p))
        out = []
        for r, isint in keeps:
            m = self.tmp(n, isint, f"o{r}")
            g.st(m, r)
            out.append(m)
        return tuple(out) if len(out) != 1 else out[0]

    def words_in(self, at, **kw) -> None:
        """numbers into a kernel's words: AT(name) -> its place"""
        for w, v in kw.items():
            self.store(at(w), v)


def _line_words(t):
    return lambda w: Mv("a", t.W.line + 4 * SP.Q_[w], isint=w in ("tap", "w", "n"))


def _rng(t):
    return t.at("self.rng.s", True)


def _p_noise(t, n, rng, Z):
    t.store(_rng(t), t.kernel(n, "noise", SP.noise, i1=Z, regs={0: _rng(t)}, keeps=((0, True),)))


def _p_arch(t, n, A, Y, n0, inv, g):
    t.kernel(n, "arch", SP.arch, i1=Y, regs={0: t.fl(n0) * t.fl(inv), 1: inv, 2: Kc(4.0) * t.fl(g)})


def _p_strew(t, n, rng, P, Z, X, go, ga):
    s, k = t.kernel(n, "strew", lambda p: SP.strew(p, (Z.a - P.a) // 4), i1=X, i2=P, regs={0: _rng(t), 1: go, 2: ga}, keeps=((0, True), (6, True)))
    t.store(_rng(t), s)
    return k


def _p_cloud(t, n, A, rng, c, h, Z, Y, near, up, down, k, g):
    for j, v in enumerate((near, up, down, k, g)):
        t.store(Mv("a", t.W.cloud + 4 * j), v)
    s, c, h = t.kernel(n, "cloud", SP.cloud, i1=Y, i2=Z, i3=t.W.cloud, regs={0: _rng(t), 1: c, 2: h}, keeps=((0, True), (1, False), (2, False)))
    t.store(_rng(t), s)
    return c, h


def _p_string(t, n, A, L, U, Z, G, Y, X, tap, tq, att, slope, offset, scn, touch, rough):
    t.words_in(_line_words(t), tap=tap, tq=tq, att=att, slope=slope, offset=offset, scn=scn, touch=touch, rough=rough)
    t.kernel(n, "string", lambda p: SP.string(p, 1), i1=U, i3=t.W.line)


def _p_elastic(t, n, A, L, U, Z, Y, X, rub, skin, tq, att, slope, offset, scn, force, nl, nli):
    t.words_in(_line_words(t), tq=tq, att=att, slope=slope, offset=offset, scn=scn, force=force, nl=nl, nli=nli)
    go = lambda s, r: t.kernel(n, f"elastic{s}{r}", lambda p: SP.elastic(p, bool(s), bool(r)), i1=U, i3=t.W.line)
    t.branch(skin, lambda: t.branch(rub, lambda: go(1, 1), lambda: go(1, 0)), lambda: t.branch(rub, lambda: go(0, 1), lambda: go(0, 0)))


def _p_player(t, n, A, Q, U, Z, S, rub, tq, att, slope, offset, scn, touch):
    at = lambda w: Mv("i", 4, SP.Q_[w])
    rec = t.rec_at
    t.branch(rub, lambda: (t.words_in(at, tq=tq, att=att, slope=slope, offset=offset, scn=scn, touch=touch),
                           t.kernel(n, "player1", lambda p: SP.player(p, True), i1=U, i3=rec)),
             lambda: t.kernel(n, "player0", lambda p: SP.player(p, False), i1=U, i3=rec))


def _p_mode(t, n, A, m, cr, ci, g, B, Y):
    """M: a pair (a drip), or a mode's record"""
    lo, hi = m if isinstance(m, list) else (t.attr(m, "re"), t.attr(m, "im"))
    a, b = t.kernel(n, "mode", SP.mode, i1=Y, i2=B, regs={0: lo, 1: hi, 4: cr, 5: ci, 6: g}, keeps=((0, False), (1, False)))
    t.store(lo, a)
    t.store(hi, b)


def _out(t):
    return lambda w: Mv("a", t.W.out + 4 * SP.O_[w])


def _p_drain(t, n, A, dx, dy, Y):
    t.kernel(n, "drain", SP.drain, i1=Y, i3=t.W.out)
    return dx, dy


def _p_form(t, n, A, f1, f2, fg, fa, dry, wet, Y):
    t.words_in(_out(t), fg=fg, fa=fa, dry=dry, wet=wet)
    t.kernel(n, "form", SP.form, i1=Y, i3=t.W.out)
    return f1, f2


def _p_ceiling(t, n, A, amp, da, gain, Y, X):
    t.words_in(_out(t), amp=amp, da=da, gain=gain)
    t.kernel(n, "ceiling", SP.ceiling, i1=Y, i2=X, i3=t.W.out)
    return tuple(_out(t)(w) for w in ("amp", "pk", "ex"))


F_, I_ = False, True
PASSES = dict(
    noise=_p_noise, arch=_p_arch, strew=_p_strew, cloud=_p_cloud, string=_p_string, elastic=_p_elastic, player=_p_player, mode_pass=_p_mode,
    drain=_p_drain, form=_p_form, ceiling=_p_ceiling,
    clear=lambda t, n, X: t.kernel(n, "clear", SP.clear, i1=X),
    scaled=lambda t, n, U, P, g: t.kernel(n, "scaled", SP.scaled, i1=U, i2=P, regs={0: g}),
    grit=lambda t, n, P, Z, g, k: t.kernel(n, "grit", SP.grit, i1=P, i2=Z, regs={0: g, 10: k}),
    peak=lambda t, n, X: t.kernel(n, "peak", SP.peak, i2=X, keeps=((0, F_),)),
    product=lambda t, n, Y, Z, X, g: t.kernel(n, "product", SP.product, i1=Y, i2=Z, regs={0: g}),
    mix=lambda t, n, Y, X, g, dry=1.0: t.kernel(n, "mix", SP.mix, i1=Y, i2=X, regs={0: dry, 1: g}),
    hiss=lambda t, n, A, hp, k, g, dry, Z, Y: t.kernel(n, f"hiss{dry}", lambda p: SP.hiss(p, bool(dry)), i1=Y, i2=Z, regs={0: hp, 1: k, 2: g},
                                                       keeps=((0, F_),)),
    bridge=lambda t, n, A, h, hx, k, Y: t.kernel(n, "bridge", SP.bridge, i1=Y, regs={0: h, 1: hx, 2: k}, keeps=((0, F_), (1, F_))),
    opened=lambda t, n, A, s1, s2, sa, sg, hs, Z, Y: t.kernel(n, "opened", SP.opened, i1=Y, i2=Z, regs={0: s1, 1: s2, 2: sa, 4: sg, 5: hs},
                                                              keeps=((0, F_), (1, F_), (6, F_))),
    steps=lambda t, n, h, cnt, k, Z, G: t.kernel(n, "steps", SP.steps, i1=G, i2=Z, regs={0: h, 1: cnt, 2: k}, keeps=((0, F_), (1, I_))),
)


def fresh(t: T, v) -> None:
    """a new voice in the state's words, V.Voice's own first numbers: zeros, and what is not zero from a table of (offset, bits)"""
    g, p, W = t.g, t.p, t.W
    out = {}                                               # (a player's word: its number, under any address)
    np_ = stride(t.rec) * M.PLAYERS

    def put(a, x):
        b = int(x) & 0xFFFFFFFF if isinstance(x, (int, bool)) else FP_.bits(float(x))
        if b:
            out[a] = b
    for a, k in (("md", 4), ("body", 3)):
        for j in range(k):
            for n in ("ratio", "amp", "num"):
                put(W.word(f"self.{a}.{j}.{n}"), getattr(getattr(v, a)[j], n))
    for j in range(M.PLAYERS):
        for n in ("num", "sgn", "jit"):
            put(stride(t.rec) * j + t.rec[n], getattr(v.pl[j], n))
    put(W.word("self.gate"), 1)
    put(W.word("self.line.drain"), 1)
    p.iconst(0, 0)
    for first, n, mine in ((W.kept, STATE, {(a - W.kept): b for a, b in out.items() if a >= W.kept}), (None, np_, {4 * a: b for a, b in out.items() if a < np_})):
        def base():
            p.iconst(12, first) if first is not None else p.ld(12, W.players)
        base()
        p.seti(1, 12)
        p.iconst(0, 0)
        p.loop_r(10, n, lambda: p.stpost(1, 0), one=11)
        row = [x for a, b in sorted(mine.items()) for x in (a, b)]
        p.iconst(12, W.table(tuple(row), True))
        p.seti(2, 12)

        def one():
            p.ldpost(8, 2)
            p.ldpost(0, 2)
            base()
            p.iop(8, 8, "+", 12)
            p.seti(1, 8)
            p.sti(0, 1, 0)
        p.loop_r(10, len(row) // 2, one, one=11)


def start(t: T, v, note, vel) -> None:
    """a note: V.Voice(p, NOTE, VEL) less its lines' words; the noise goes on from self.rng.s's word (kept over the clearing)"""
    s, was = Mv("a", t.W.word("self.rng.s"), isint=True), Mv("a", t.W.word("seed"), isint=True)
    t.g.ld(0, s)
    t.g.st(was, 0)
    fresh(t, v)
    t.g.ld(0, was)
    t.g.st(s, 0)
    t.inline(None, t.method(v, "start"), [Obj(v, "self."), note, vel])


def share(v, at=0x1000) -> dict:
    """temporary -> its place in the pool, from the emitted code: each is alive from its first line to its last, through the whole of any loop
    it is also used outside of (a name the model gives, v..., through any loop it is in: it may carry over a round). What a routine touches
    keeps a word of its own. Two programs, the note and the block: a temporary of one is never read by the other"""
    from ..perc.dsl import Prog
    W = Words(at, at + 0x8000, 0x100000, 0x200000)
    spans = []                                             # (first, last, name)
    fixed = set()
    for note in (True, False):
        p = Prog("emit")
        t = T(Gen(p, W), W, v)
        if note:
            start(t, v, t.at("note"), t.at("vel"))
        else:
            t.inline(None, t.method(v, "block"), [Obj(v, "self.")])
        main = len(p.lines)
        t.g.emit_rts()
        temps = {a: n for n, a in W.C.items() if n[0] in "tv" and "/" in n}
        assert len(temps) == sum(1 for n in W.C if n[0] in "tv" and "/" in n)
        used, places, loops = {}, {}, []
        for j, line in enumerate(p.lines):
            text, _, note_ = line.partition("//")
            m = re.fullmatch(r"\s*(\w+\.):\s*", text)
            if m:
                places[m[1]] = j
            m = re.search(r"-> (\S+)", note_)
            if "JUMP" in text and m and j < main and m[1] in places:
                loops.append((places[m[1]], j))
            for x in re.findall(r"0x[0-9a-f]+", text):
                n = temps.get(int(x, 16))
                if n:
                    used.setdefault(n, []).append(j)
                    if j >= main:
                        fixed.add(n)
        for n, js in used.items():
            a, b = js[0], js[-1]
            for i, j in sorted(loops, key=lambda x: x[1] - x[0]):      # the inner first
                inside = [k for k in js if i <= k <= j]
                if inside and (len(inside) < len(js) or a < i or b > j or n[0] == "v"):
                    a, b = min(a, i), max(b, j)
            spans.append((a + (0 if note else 1 << 30), b + (0 if note else 1 << 30), n))
    assert len({n for _, _, n in spans}) == len(spans), "a temporary of both programs"
    free, busy, out, top = [], [], {}, 0
    for a, b, n in sorted(spans):
        if n in fixed:
            continue
        for e in [x for x in busy if x[0] < a]:
            busy.remove(e)
            free.append(e[1])
        if free:
            k = min(free)
            free.remove(k)
        else:
            k, top = top, top + 1
        busy.append((b, k))
        out[n] = k
    return out
