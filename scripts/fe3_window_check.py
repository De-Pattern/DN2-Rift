"""Prove what perc.asmopt counts on: in every engine's run mode (its unit tests), nothing but DM(k, I5) reaches a word of the
scratch's window (perc.hot). Runs pytest on the given files with every pointer access of the DSL checked.
    PYTHONPATH=src python scripts/fe3_window_check.py tests/unit/test_silt_program.py ... [-k EXPR]"""
import sys
import pytest
from dnfw.fascia import program as FP_
from dnfw.perc import dsl, hot as H
FXL = FP_.layout()
FREE = set(H.free(FXL)[0] + H.free(FXL)[1])
SEEN = [0]
def guard(name, pre):
    f0 = getattr(dsl.Prog, name)
    def f(self, *a, **k):
        if self.run:
            i, addr = pre(self, *a)
            if self.i.get(5) == FXL.base5 if isinstance(self.i, dict) else self.i[5] == FXL.base5:
                SEEN[0] += 1
                assert i == 5 or addr not in FREE, f"{name} through I{i} at {addr:#x}: a word of the window"
        return f0(self, *a, **k)
    setattr(dsl.Prog, name, f)
guard("ldi", lambda s, d, k, i, *_: (i, s.i[i] + 4 * k)); guard("sti", lambda s, k, i, r, *_: (i, s.i[i] + 4 * k))
for n, at in (("ldpost", 1), ("stpost", 0), ("ldlw", 1), ("stlw", 0)):
    guard(n, lambda s, *a, at=at: (a[at], s.i[a[at]]))
rc = pytest.main(["-q", "-x", "-p", "no:cacheprovider", *sys.argv[1:]])
print("pointer accesses checked:", SEEN[0])
raise SystemExit(rc)
