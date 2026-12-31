#!/usr/bin/env python3
"""
Faz A / adim 4 — her uyusmazligi bir hata MEKANIZMASINA ata.

Girdi : results/raw/<model>/<arm>/<PMCID>.json  (run_extraction.py ciktisi)
        data/gold_cells.json
Cikti : results/error_profile.json  +  results/error_profile.csv  (hucre duzeyi)
        results/error_mix.json      (model x kol basina mekanizma karisimi)

Mekanizmalar (simulasyondaki 7 mekanizmayla hizali):
  exact        birebir dogru
  rounding     yuvarlama (|fark| <= yazilan basamaga gore tolerans)
  sd_as_se     SS yerine standart hata (oran ~ 1/sqrt(n))
  arm_swap     ayni satirda BASKA kolun degeri
  row_swap     ayni kolda BASKA satirin degeri
  unit         10^k / 60 gibi birim-olcek carpani
  sign_flip    isaret ters
  missing      model deger vermedi (cekimserlik) veya alan yok
  other_value  yukaridakilerin hicbiri — sinifsiz yanlis deger
"""
import csv, json, math, re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw"
NPAT = re.compile(r"n\s*[=:]\s*(\d+)", re.I)

# Referans tablosu kusurlu oldugu ELLE DOGRULANAN denemeler (GOLD_AUDIT_v4.md).
# Tespit: iki bagimsiz model hucrelerin >=%15'inde AYNI gold-disi degeri veriyor;
# isaretlenen her tablo XML'den elle incelendi.
EXCLUDE = {"PMC13161890"}  # T1 basligi colspan tasimiyor -> sutunlar cozulemiyor
SCALES = [1e-3, 1e-2, 0.1, 10, 100, 1e3, 60, 1 / 60]


def arm_n(cell):
    for src in (cell.get("arm", ""), cell.get("caption", "")):
        m = NPAT.search(src or "")
        if m:
            return int(m.group(1))
    return None


def decimals(x):
    s = repr(float(x))
    return len(s.split(".")[1].rstrip("0")) if "." in s else 0


def close(a, b, rel=1e-9, abs_=1e-9):
    return a is not None and b is not None and math.isclose(a, b, rel_tol=rel, abs_tol=abs_)


def is_rounding(got, gold):
    if got is None or gold is None or got == gold:
        return False
    d = decimals(got)
    return abs(got - gold) <= 0.5 * 10 ** (-d) + 1e-12 and abs(got - gold) < abs(gold) * 0.5


def is_se(got, gold, n):
    """SS yerine SE: got ~ gold/sqrt(n). n bilinmiyorsa makul n araliginda ara."""
    if got is None or gold in (None, 0) or got <= 0 or gold <= 0 or got >= gold:
        return False
    r = gold / got
    nn = r * r
    if n:
        return math.isclose(nn, n, rel_tol=0.06)
    return 3 <= nn <= 2000 and abs(nn - round(nn)) / nn < 0.04


def is_unit(got, gold):
    if got is None or gold in (None, 0):
        return False
    return any(math.isclose(got, gold * s, rel_tol=1e-6) for s in SCALES)


def classify(field, got, gold_cell, siblings_arm, siblings_row):
    gold = gold_cell[field]
    if got is None:
        return "missing"
    if gold is None:
        return "no_gold"
    if close(got, gold):
        return "exact"
    if is_rounding(got, gold):
        return "rounding"
    if field == "sd" and is_se(got, gold, arm_n(gold_cell)):
        return "sd_as_se"
    for s in siblings_arm:                      # ayni satir, baska kol
        if s is not gold_cell and close(got, s[field]):
            return "arm_swap"
    for s in siblings_row:                      # ayni kol, baska satir
        if s is not gold_cell and close(got, s[field]):
            return "row_swap"
    if is_unit(got, gold):
        return "unit"
    if close(got, -gold):
        return "sign_flip"
    return "other_value"


def main():
    gold = json.loads((ROOT / "data" / "gold_cells.json").read_text())
    by_trial = defaultdict(list)
    for g in gold:
        by_trial[g["pmcid"]].append(g)
    # kardes indeksleri
    same_row, same_arm = defaultdict(list), defaultdict(list)
    for g in gold:
        same_row[(g["pmcid"], g["table"], g["row"])].append(g)
        same_arm[(g["pmcid"], g["table"], g["arm"])].append(g)

    rows, mix = [], defaultdict(Counter)
    for mdir in sorted(RAW.glob("*")):
        for adir in sorted(mdir.glob("*")):
            model, arm = mdir.name, adir.name
            for f in sorted(adir.glob("*.json")):
                rec = json.loads(f.read_text())
                if rec["pmcid"] in EXCLUDE:
                    continue
                cells = by_trial[rec["pmcid"]]
                for i, c in enumerate(cells, 1):
                    a = rec["answers"].get(str(i), {})
                    for field in ("mean", "sd"):
                        lab = classify(field, a.get(field), c,
                                       same_row[(c["pmcid"], c["table"], c["row"])],
                                       same_arm[(c["pmcid"], c["table"], c["arm"])])
                        mix[(model, arm)][lab] += 1
                        rows.append({"model": model, "arm": arm, "pmcid": c["pmcid"],
                                     "table": c["table"], "table_kind": c["table_kind"],
                                     "cell_id": i, "field": field,
                                     "gold": c[field], "llm": a.get(field), "label": lab})

    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "error_profile.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    out = {}
    print(f"{'model/arm':34s} {'N':>6s} {'exact%':>7s} {'round%':>7s} {'miss%':>7s} {'wrong%':>7s}")
    for k, c in sorted(mix.items()):
        n = sum(c.values())
        wrong = n - c["exact"] - c["rounding"] - c["missing"] - c["no_gold"]
        out["/".join(k)] = {"n_fields": n, "counts": dict(c),
                            "pct": {m: round(100 * v / n, 3) for m, v in c.items()},
                            "wrong_pct": round(100 * wrong / n, 3)}
        print(f"{'/'.join(k):34s} {n:6d} {100*c['exact']/n:7.2f} {100*c['rounding']/n:7.2f} "
              f"{100*c['missing']/n:7.2f} {100*wrong/n:7.2f}")
    (ROOT / "results" / "error_mix.json").write_text(json.dumps(out, indent=1))

    print("\n-- mekanizma karisimi (yanlis degerler icinde) --")
    for k, c in sorted(mix.items()):
        bad = {m: v for m, v in c.items() if m not in ("exact", "rounding", "missing", "no_gold")}
        tot = sum(bad.values()) or 1
        print("/".join(k), " ", ", ".join(f"{m}={v} ({100*v/tot:.0f}%)"
                                          for m, v in sorted(bad.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
