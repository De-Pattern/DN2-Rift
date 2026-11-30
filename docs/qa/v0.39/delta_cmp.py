import json, sys, collections
o, n = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
g = collections.defaultdict(lambda: [0, 0, 0, 0, 0, [], 0])
for k in n:
    e = k.split("/")[0]
    if e == "ligature": e += "/" + k.split("/")[1].split()[0]
    a, b = o[k], n[k]
    r = g[e]; r[0] += 1
    r[1] += a["dsl"] != b["dsl"]; r[2] += a["live"] != b["live"]
    r[3] += sum(a["steps"]); r[4] += sum(b["steps"])
    r[5].append((max(a["steps"]) , max(b["steps"]), k)); r[6] += b["peak"] == 0.0
for e, r in g.items():
    w = max(r[5]); best = max(r[5], key=lambda t: (t[0] - t[1]) / t[0]); worst = min(r[5], key=lambda t: (t[0] - t[1]) / t[0])
    print(f"{e}: {r[0]} cases, DSL bits differing {r[1]}, live bits differing {r[2]}, silent {r[6]}, steps all blocks {r[3]} -> {r[4]} ({100*(r[4]-r[3])/r[3]:+.2f} %)")
    print(f"   heaviest block {w[0]} -> {w[1]} ({w[2]}); most saved {best}; least saved {worst}")
