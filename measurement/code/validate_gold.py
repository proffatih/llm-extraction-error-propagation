#!/usr/bin/env python3
"""Altin standardin otomatik denetimi — API harcamadan ONCE kosulur."""
import json, re, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
g = json.loads((ROOT/"data"/"gold_cells.json").read_text())
fail = collections.Counter(); ok = 0
BADARM = re.compile(r"^\s*(-?\d+\.?\d*)\s*$")
for c in g:
    bad = []
    if c["sd"] is None or c["sd"] <= 0: bad.append("sd<=0")
    if c["mean"] is None: bad.append("mean yok")
    if not c["arm"].strip(): bad.append("kol etiketi bos")
    if BADARM.match(c["arm"]): bad.append("kol etiketi SAYI")
    if not c["row"].strip(): bad.append("satir etiketi bos")
    if c["sd"] is not None and c["mean"] is not None and c["mean"] != 0 and abs(c["sd"]/c["mean"]) > 50:
        bad.append("SS/ort>50 (supheli)")
    if bad:
        for b in bad: fail[b] += 1
    else: ok += 1
# ayni tabloda yinelenen (satir,kol)
dup = collections.Counter()
seen = set()
for c in g:
    k = (c["pmcid"], c["table"], c["row"], c["arm"])
    if k in seen: dup[c["pmcid"]] += 1
    seen.add(k)
print("== OTOMATIK DENETIM ==")
print(f"toplam hucre      : {len(g)}")
print(f"temiz             : {ok}  ({100*ok/len(g):.1f}%)")
for k, v in fail.most_common(): print(f"  ⚠ {k:22s} {v}")
print(f"yinelenen (satir,kol): {sum(dup.values())} hucre, {len(dup)} denemede")
arms = collections.Counter()
for c in g: arms[(c["pmcid"], c["table"])] = arms.get((c["pmcid"], c["table"]), 0)
per = collections.defaultdict(set)
for c in g: per[(c["pmcid"], c["table"])].add(c["arm"])
n2 = sum(1 for v in per.values() if len(v) >= 2)
print(f"tablo sayisi      : {len(per)} | >=2 kollu: {n2} ({100*n2/len(per):.0f}%)")
print("\n== EN SIK KOL ETIKETLERI (ilk 12) ==")
for a, n in collections.Counter(c["arm"] for c in g).most_common(12):
    print(f"  {n:5d}  {a[:60]}")
