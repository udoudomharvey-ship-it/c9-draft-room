import csv, json, sys
from collections import Counter
from compression import zstd   # Python 3.14 standard library

R = sys.argv[1]
def head(p, n=2):
    rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
    print(f"\n## {p}: {len(rows)} rows\n{list(rows[0].keys())}")
    for r in rows[:n]: print(r)
for m in ("games", "rosters"): head(f"{R}/meta/{m}.csv")
series = list(csv.DictReader(open(f"{R}/lol/series.csv", encoding="utf-8")))
c9 = [r for r in series if "Cloud9" in r["teams"]]
print(f"\nLoL series: {len(series)}, Cloud9 series: {len(c9)}")
pick = (c9 or series)[0]
print("probing:", pick["teams"], pick["file"])
types, samples, last = Counter(), {}, None
with zstd.open(f"{R}/{pick['file']}", "rt", encoding="utf-8") as f:
    for line in f:
        for e in json.loads(line)["events"]:
            types[e["type"]] += 1
            slim = {k: v for k, v in e.items() if k not in ("seriesState", "seriesStateDelta")}
            samples.setdefault(e["type"], slim)
            last = e.get("seriesState") or last
print("\n## event types"); print(types.most_common(45))
for t in types:
    if any(k in t.lower() for k in ("picked", "banned", "ward", "voidgrub", "dragon")):
        print(f"\n## sample {t}:", json.dumps(samples[t])[:500])
g = last["games"][0]
print("\n## final state keys:", list(last.keys()))
print("## game keys:", list(g.keys()))
tm = g["teams"][0]; print("## team keys:", list(tm.keys()))
pl = (tm.get("players") or [{}])[0]; print("## player keys:", list(pl.keys()))
print("## player sample:", json.dumps(pl)[:600])
print("## draftActions sample:", json.dumps(g.get("draftActions"))[:500])
