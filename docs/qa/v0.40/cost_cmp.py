"""REVIEW-v0.40: cost.py's two JSONs side by side. est = steps + 4 L2 + 8 DDR (weights read off the plan's rows; an estimate)."""
import sys, json
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
same = diff = 0
print("| case | same bits | steps b20 | L2 b20 | DDR b20 | est b20 | est worst |"); print("|---|---|---|---|---|---|---|")
for k in b:
    if "error" in a.get(k, {"error": 1}) or "error" in b[k]:
        print("|", k, "| error |||||"); continue
    s = a[k]["dsl"] == b[k]["dsl"] and b[k]["first_mismatch"] is None
    same += s; diff += not s
    x, y = a[k]["blocks"]["b20"], b[k]["blocks"]["b20"]
    pc = lambda p, q: f"{p:,} -> {q:,} ({100 * (q - p) / p:+.1f} %)"
    print("|", k, "|", "yes" if s else "NO", "|", pc(x[0], y[0]), "|", f"{x[2]:,} -> {y[2]:,}", "|", f"{x[3]:,} -> {y[3]:,}", "|", pc(a[k]["est_b20"], b[k]["est_b20"]), "|", pc(a[k]["est_worst"], b[k]["est_worst"]), "|")
print("\nsame bits:", same, "differ:", diff)
