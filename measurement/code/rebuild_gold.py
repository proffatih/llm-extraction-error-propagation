#!/usr/bin/env python3
"""Altin standardi onbellekteki XML'lerden yeniden kurar (AG YOK). Ayristirici: parse_tables.py v3"""
import json, re, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from parse_tables import parse_table, strip

ROOT = Path(__file__).resolve().parents[1]
OUTCOME = re.compile(r"outcome|efficac|endpoint|end point|change from baseline|score|"
                     r"follow[- ]?up|post[- ]?(?:treatment|intervention)|week|month", re.I)
BASELINE = re.compile(r"baseline|demographic|characteristic", re.I)

gold, kept, drop = [], [], collections.Counter()
for p in sorted((ROOT / "data" / "xml").glob("*.xml")):
    xml = p.read_text(); cells_all = []; tn = 0
    for m in re.finditer(r"<table-wrap\b.*?</table-wrap>", xml, re.S):
        blk = m.group(0)
        if not re.search(r"\b(sd|standard deviation|s\.d\.)\b", strip(blk), re.I):
            continue
        cap, cells, why = parse_table(blk)
        drop[why] += 1
        if not cells:
            continue
        tn += 1
        kind = "baseline" if BASELINE.search(cap) else ("outcome" if OUTCOME.search(cap) else "other")
        for c in cells:
            c.update({"pmcid": p.stem, "table": f"T{tn}", "table_kind": kind, "caption": cap[:140]})
        cells_all += cells
    if cells_all:                      # >=1 ayristirilmis tablo yeter; tur etiketi korunur
        gold += cells_all; kept.append(p.stem)

(ROOT / "data" / "gold_cells.json").write_text(json.dumps(gold, indent=1))
kinds = collections.Counter(c["table_kind"] for c in gold)
per = collections.defaultdict(set)
for c in gold:
    per[(c["pmcid"], c["table"])].add(c["arm"])
print("== ALTIN STANDART v3 ==")
print(f"XML                : {len(list((ROOT/'data'/'xml').glob('*.xml')))}")
print(f"korpusta kalan RCT : {len(kept)}")
print(f"altin hucre        : {len(gold)}   {dict(kinds)}")
print(f"tablo              : {len(per)}  (hepsi >=2 kollu: {all(len(v)>=2 for v in per.values())})")
print(f"deneme basina hucre: {len(gold)/max(len(kept),1):.1f}")
outc = [c for c in gold if c["table_kind"] == "outcome"]
print(f"SONUC hucresi      : {len(outc)}  ({len({c['pmcid'] for c in outc})} denemede)")
print("\n-- tablo sonuclari --")
for k, v in drop.most_common():
    print(f"  {k:26s} {v}")
