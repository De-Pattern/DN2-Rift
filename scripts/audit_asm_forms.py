"""Instruction forms (operands generalised) per generated SHARC source at a commit; which forms a newer commit uses
that the older one never did, in any object. Read-only. Usage: forms.py REPO OLD NEW"""
import re, subprocess, sys, collections
repo, old, new = sys.argv[1:4]
def files(c):
    out = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "--name-only", c, "csrc/waverider/sharc/"], capture_output=True, text=True).stdout.split()
    return [f for f in out if f.endswith(".asm")]
def norm(line):
    line = line.split("//")[0].strip()
    if not line or line.startswith(".") or line.endswith(":"): return None
    line = re.sub(r"0x[0-9a-fA-F]+", "N", line)
    line = re.sub(r"(?<![A-Za-z_.])-?\d+(\.\d+)?(e-?\d+)?", "N", line)
    line = re.sub(r"\b([RFIMBL])N\b", r"\1n", line)
    line = re.sub(r"\b([RFIMBL])(1[0-5]|[0-9])\b", r"\1n", line)
    line = re.sub(r"\s+", " ", line)
    return line
def forms(c):
    d = collections.defaultdict(collections.Counter)
    ex = {}
    for f in files(c):
        txt = subprocess.run(["git", "-C", repo, "show", f"{c}:{f}"], capture_output=True, text=True).stdout
        for i, l in enumerate(txt.splitlines(), 1):
            n = norm(l)
            if n:
                d[n][f.rsplit("/", 1)[1]] += 1
                ex.setdefault(n, (f.rsplit("/", 1)[1], i, l.split("//")[0].strip()))
    return d, ex
a, _ = forms(old); b, ex = forms(new)
print(f"{old}: {len(a)} forms; {new}: {len(b)} forms; new in {new}: {len(set(b)-set(a))}")
for n in sorted(set(b) - set(a), key=lambda n: -sum(b[n].values())):
    print(f"{sum(b[n].values()):6d}  {n:60s} {dict(b[n])}  e.g. {ex[n][0]}:{ex[n][1]}: {ex[n][2]}")
