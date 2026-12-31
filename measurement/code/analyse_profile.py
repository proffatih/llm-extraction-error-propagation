#!/usr/bin/env python3
"""
Faz A / adim 4b — olculmus hata profilinin yapisi.

(1) cekimserlik -> zorlama gecis matrisi: abstain kolunda null denen hucreye
    guess kolunda ne oluyor?
(2) cekimserlik MCAR mi MNAR mi: eksiklik tablo turune, kol sirasina, deger
    buyuklugune ve tablo genisligine bagli mi?
(3) yanlis deger yapisi: arm_swap komsu sutun mu?
Cikti: results/profile_structure.json
"""
import csv, json, math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader(open(ROOT / "results" / "error_profile.csv")))
gold = json.loads((ROOT / "data" / "gold_cells.json").read_text())

by_trial = defaultdict(list)
for g in gold:
    by_trial[g["pmcid"]].append(g)
# kol sirasi ve tablo genisligi
arm_pos, tab_arms = {}, {}
for p, cs in by_trial.items():
    for t in {c["table"] for c in cs}:
        arms = []
        for c in cs:
            if c["table"] == t and c["arm"] not in arms:
                arms.append(c["arm"])
        tab_arms[(p, t)] = len(arms)
        for i, a in enumerate(arms):
            arm_pos[(p, t, a)] = i

idx = defaultdict(dict)
for r in rows:
    idx[(r["model"], r["arm"])][(r["pmcid"], r["cell_id"], r["field"])] = r

out = {}
for model in ("claude-sonnet-5-6", "claude-haiku-5-5"):
    A, G = idx[(model, "abstain")], idx[(model, "guess")]
    keys = set(A) & set(G)
    miss = [k for k in keys if A[k]["label"] == "missing"]
    trans = Counter(G[k]["label"] for k in miss)
    nm = len(miss)
    rescued = trans["exact"] + trans["rounding"]
    corrupted = nm - rescued - trans["missing"]
    out[model] = {
        "n_fields": len(keys),
        "abstain": {l: sum(1 for k in keys if A[k]["label"] == l) for l in set(r["label"] for r in rows)},
        "guess": {l: sum(1 for k in keys if G[k]["label"] == l) for l in set(r["label"] for r in rows)},
        "transition_from_abstention": dict(trans),
        "n_abstained": nm,
        "rescued_pct": round(100 * rescued / max(nm, 1), 2),
        "corrupted_pct": round(100 * corrupted / max(nm, 1), 2),
    }
    print(f"\n=== {model} ===")
    print(f"abstain kolunda cekimser kalinan alan: {nm}")
    print(f"  zorlandiginda DOGRU cikan      : {rescued} ({100*rescued/nm:.1f}%)")
    print(f"  zorlandiginda YANLIS DEGER olan: {corrupted} ({100*corrupted/nm:.1f}%)")
    print(f"  yine de bos kalan              : {trans['missing']} ({100*trans['missing']/nm:.1f}%)")
    print("  dagilim:", dict(trans.most_common()))

    # --- MNAR testleri (abstain kolu) ---
    tk = defaultdict(lambda: [0, 0])
    pos = defaultdict(lambda: [0, 0])
    wid = defaultdict(lambda: [0, 0])
    mag = [[], []]
    for k in keys:
        r = A[k]
        m = r["label"] == "missing"
        tk[r["table_kind"]][m] += 1
        c = by_trial[r["pmcid"]][int(r["cell_id"]) - 1]
        pos[min(arm_pos.get((r["pmcid"], c["table"], c["arm"]), 0), 4)][m] += 1
        wid[min(tab_arms.get((r["pmcid"], c["table"]), 2), 6)][m] += 1
        if r["gold"]:
            mag[m].append(abs(float(r["gold"])))
    def pct(d):
        return {k: round(100 * v[1] / max(v[0] + v[1], 1), 1) for k, v in sorted(d.items())}
    print(f"  eksiklik % tablo turune gore : {pct(tk)}")
    print(f"  eksiklik % kol sirasina gore : {pct(pos)}  (0=ilk kol, 4=5.+)")
    print(f"  eksiklik % kol SAYISINA gore : {pct(wid)}")
    med = lambda v: round(sorted(v)[len(v) // 2], 3) if v else None
    print(f"  altin degerin medyani        : eksik={med(mag[1])}  dolu={med(mag[0])}")
    out[model]["mnar"] = {"by_table_kind": pct(tk), "by_arm_position": pct(pos),
                          "by_n_arms": pct(wid),
                          "median_gold_missing": med(mag[1]), "median_gold_present": med(mag[0])}

    # --- arm_swap komsu sutun mu ---
    adj = Counter()
    for k in keys:
        if A[k]["label"] != "arm_swap":
            continue
        r = A[k]
        c = by_trial[r["pmcid"]][int(r["cell_id"]) - 1]
        i = arm_pos.get((r["pmcid"], c["table"], c["arm"]))
        sib = [s for s in by_trial[r["pmcid"]]
               if s["table"] == c["table"] and s["row"] == c["row"]]
        got = float(r["llm"])
        for s in sib:
            if s[r["field"]] is not None and math.isclose(got, s[r["field"]], rel_tol=1e-9):
                j = arm_pos.get((r["pmcid"], c["table"], s["arm"]))
                if i is not None and j is not None:
                    adj[j - i] += 1
                break
    print(f"  arm_swap kaydirma (hedef kol - dogru kol): {dict(sorted(adj.items()))}")
    out[model]["arm_swap_offset"] = {str(k): v for k, v in sorted(adj.items())}

(ROOT / "results" / "profile_structure.json").write_text(json.dumps(out, indent=1))
print("\n-> results/profile_structure.json")
