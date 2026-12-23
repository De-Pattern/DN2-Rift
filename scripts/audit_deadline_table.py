import json, sys
d = json.load(open(sys.argv[1]))["results"]
print("ENTRY  d(before->HARD)  cost  fired-HARD  end-fired  end-HARD  over P-TAIL  heard")
for k, v in d.items():
    best = None
    for t in v["table"]:
        if t["b"] < 6 or not t.get("line"): continue
        bef = t["before"][0] if t.get("before") else None
        row = (t["end"] - t["line"], t)
        if best is None or row[0] > best[0]: best = row
    if not best: print(k, "no line"); continue
    t = best[1]; bef = t["before"][0]; aft = t["after"][0] if t["after"] else None
    print(k, t["line"] - bef, (aft - bef) if aft else None, (t["fired_at"] - t["line"]) if t["fired_at"] else None,
          (t["end"] - t["fired_at"]) if t["fired_at"] else None, t["end"] - t["line"], t["over"], v["by_track_heard"].get("0") if v.get("by_track_heard") else "", "b", t["b"])
