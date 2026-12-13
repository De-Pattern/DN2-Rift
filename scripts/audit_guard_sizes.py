"""image bytes with guard switches off, one at a time and together (scratch tree; restored after each)"""
import subprocess, re, sys, pathlib, json
T = pathlib.Path("/home/claude/dn2/rift-size")
G = T / "src/dnfw/perc/guard.py"
orig = G.read_text()
def build(cfg):
    s = orig
    for k, v in cfg.items():
        s2, n = re.subn(rf"(?m)^{k} = [^#\n]*", f"{k} = {v}   ", s, count=1)
        assert n == 1, k
        s = s2
    G.write_text(s)
    try:
        for g in "fascia smear mverb smp perc ping".split():
            r = subprocess.run([sys.executable, f"scripts/gen_{g}_asm.py"], cwd=T, capture_output=True, text=True)
            if r.returncode: return None, (g + ": " + (r.stderr.strip().splitlines() or ["?"])[-1])[:300]
        r = subprocess.run([sys.executable, "scripts/gen_waverider_sharc.py", "--assemble"], cwd=T, capture_output=True, text=True)
        if r.returncode: return None, ("assemble: " + (r.stderr.strip().splitlines() or ["?"])[-1])[:300]
        r = subprocess.run([sys.executable, "scripts/audit_image_room.py", "../Digitone_II_OS1.11.syx", "size"], cwd=T, capture_output=True, text=True,
                           env={"PYTHONPATH": "src", "PATH": "/usr/local/bin:/usr/bin:/bin"})
        if r.returncode: return None, ("size: " + (r.stderr.strip().splitlines() or ["?"])[-1])[:300]
        m = re.search(r"this tree's: ([\d,]+)", r.stdout)
        objs = {ln.split()[0]: int(ln.split()[1].replace(",", "")) for ln in r.stdout.splitlines()[1:6]}
        return int(m.group(1).replace(",", "")), objs
    finally:
        G.write_text(orig)
CFG = json.loads(sys.argv[1]) if len(sys.argv) > 1 else None
cfgs = CFG or [
 {}, {"REST_HOLD": "0"}, {"STRIKE_EASE": "False"}, {"FSTRIKE": "False"}, {"STRIKE_EXPECT": "False"}, {"FASCIA_WHOLE": "False"},
 {"DEAD_RAN": "False"}, {"DEAD_COST": "False"}, {"TRIG_KEPT": "False"}, {"BUDGET_STRIKE": "False"}, {"CLICKLESS": "False"},
 {"KEEP_TESTED": "False"}, {"FSTRIKE_EASE": "False"}, {"FSTRIKE_CAP": "False"}, {"TAIL_RAW": "False"},
 {"REST_HOLD": "0", "STRIKE_EASE": "False", "FSTRIKE": "False", "STRIKE_EXPECT": "False", "FASCIA_WHOLE": "False", "DEAD_RAN": "False", "TRIG_KEPT": "False", "BUDGET_STRIKE": "False"},
]
base = None
for c in cfgs:
    n, info = build(c)
    if base is None: base = n
    print(json.dumps(c), "->", n, (f"{n - base:+d}" if n else ""), info, flush=True)
subprocess.run(["git", "status", "--short"], cwd=T)
