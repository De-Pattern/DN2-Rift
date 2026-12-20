"""Audit (report 44): tables from audit_lsoak_over.py's log (every block traced).
    python3 scripts/audit_lsoak_over_table.py LOG
Per block: where our part ended against HARD and the line (P - TAIL). Per voice span (the guard's read before a voice
to its read after, by GSTAMP): its length, the longest stretch with no clock read inside it, and how far past HARD
it ended. Read from the log only; nothing is run."""
import re, sys, collections
P = 666_667
rx = re.compile(r"over b(\d+) clk\s+(\d+) (\w+):(\d+) \[(.*?)\] GSTAMP (\d+)")
rin = re.compile(r"over b(\d+) WALK IN: LIMIT (\d+) HARD (\d+) TAIL (\d+) PERIOD (\d+) KILLS (\d+) SKIPS (\d+)")
blocks = collections.defaultdict(lambda: {"clk": []})
for ln in open(sys.argv[1], errors="replace"):
    m = rin.search(ln)
    if m:
        b = int(m.group(1)); blocks[b].update(limit=int(m.group(2)), hard=int(m.group(3)), tail=int(m.group(4)), period=int(m.group(5)))
        continue
    m = rx.search(ln)
    if m:
        blocks[int(m.group(1))]["clk"].append((int(m.group(2)), m.group(3), int(m.group(4)), m.group(5), int(m.group(6))))
sites = collections.Counter((c[1], c[2], c[3]) for d in blocks.values() for c in d["clk"])
print("clock sites seen:", dict(sites))
ends, spans = [], []
for b, d in sorted(blocks.items()):
    if "hard" not in d:
        continue
    fsc = [c for c in d["clk"] if c[1] == "fascia"]
    done = [c for c in fsc if "voices are done" in c[3]]
    if not done:
        continue
    end = done[-1][0]
    ends.append((end - d["hard"], end, b, d))
    # voice spans: a read with no comment whose next read (any) follows; the site read most often with no comment
    # first is the guard's "before"; a span is before -> the next uncommented read at the other site
    unc = collections.Counter(c[2] for c in fsc if c[3] == "")
    if len(unc) < 2:
        continue
    before_site = max(unc, key=unc.get)
    i = 0
    while i < len(fsc):
        c = fsc[i]
        if c[3] == "" and c[2] == before_site:
            j = i + 1
            while j < len(fsc) and fsc[j][3] != "":
                j += 1
            if j < len(fsc) and fsc[j][2] != before_site:      # entered and ended (an "after" read)
                reads = [x[0] for x in fsc[i:j + 1]]
                gaps = [q - p for p, q in zip(reads, reads[1:])]
                spans.append(dict(b=b, stamp=fsc[j][4], start=c[0], end=fsc[j][0], n=j - i - 1, first=gaps[0], worst=max(gaps), last=gaps[-1],
                                  past=fsc[j][0] - d["hard"]))
                i = j
        i += 1
n = len(ends)
line = lambda d: d["period"] - d["tail"]
print(f"blocks read: {n}; PERIOD values: {sorted(set(d['period'] for *_, d in ends))}; HARD values: {sorted(set(d['hard'] for *_, d in ends))[:6]}")
print(f"our part's end past HARD: {sum(1 for e in ends if e[0] > 0)} blocks; past P - TAIL: {sum(1 for e in ends if e[1] >= line(e[3]))}")
for over, end, b, d in sorted(ends, reverse=True)[:8]:
    print(f"  block {b}: ends {end}, {over:+d} against HARD {d['hard']}, {end - line(d):+d} against the line")
by = collections.defaultdict(list)
for s in spans:
    by[s["stamp"]].append(s)
print("voice spans by GSTAMP: count | longest span | longest stretch with no clock read (first / any / last) | worst end past HARD")
for st, L in sorted(by.items()):
    w = max(L, key=lambda s: s["past"])
    print(f"  stamp {st}: {len(L)} | {max(s['end'] - s['start'] for s in L)} | {max(s['first'] for s in L)} / {max(s['worst'] for s in L)} / "
          f"{max(s['last'] for s in L)} | {w['past']:+d} (block {w['b']}, started {w['start'] - blocks[w['b']]['hard']:+d} from HARD, {w['n']} reads inside)")
