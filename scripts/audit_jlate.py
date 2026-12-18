"""(2026-12-18, report 38) Per-hit lateness from audit_post.py logs of a j:KIND scene:  python3 scripts/audit_jlate.py LOG...
A strike ran on the first block from the hit's on which the voice cost a strike's (over 20,000 cycles); SAME-MEASURE marks a
hit whose new measure equals the record it found (the case jhatk's reading misses, F87)."""
import re, sys
# per-hit lateness from an audit_post log: a strike ran in block b when the STRIKE record the next block finds is a new measure
for f in sys.argv[1:]:
    cur = None; rows = {}; out = []
    def flush():
        if cur is None: return
        bs = sorted(rows)
        hits = [b for b in bs if rows[b][0]]
        res = []
        for h in hits:
            late = None
            for b in range(h, h + 8):      # a strike ran on the first block from the hit's whose voice cost a strike's (the
                if b not in rows: break    # blocks before it refused: no voice run, or the idle slot's few hundred cycles)
                if rows[b][2] > 20000:
                    late = b - h; break
            same = (late is not None and (h + late + 1) in rows and rows[h + late + 1][1] == rows[h + late][1])
            res.append((h, late, rows[h][1]) + (("SAME-MEASURE",) if same else ()))
        ends = [rows[b][3] for b in bs]
        print(f"{f.split('/')[-1]:28s} {cur}  hits(block, late, record found): {res}  worst end vs P-TAIL {max(ends)}")
    for ln in open(f):
        m = re.search(r'post (j:\w+) K [\d.]+ \w+ GUARD (\w+) ENTRY (\d+): (.*?), killed blocks (\d+)', ln)
        if m:
            flush(); rows.clear()
            cur = f"{m.group(1)} {m.group(2)} {m.group(3)} [{m.group(4)}, kills {m.group(5)}]"; continue
        m = re.match(r'\s+b\s+(\d+)\s+(\S*)\s+end\s+(\d+) \(\s*(-?\d+)\).*?\'STRIKE\': (\d+).*?voices (\[.*?\]) ev', ln)
        if m:
            b = int(m.group(1))
            if b == 0 and rows and cur: pass
            vc = [int(x) for x in re.findall(r', (\d+)\)', m.group(6))]
            rows[b] = ('S' in m.group(2), int(m.group(5)), max(vc) if vc else 0, int(m.group(4)))
        if ln.startswith('    post j:') and False: pass
        if re.match(r'\s+b\s+0\s', ln) and len(rows) > 1:
            pass
    flush()
