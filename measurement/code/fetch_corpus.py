#!/usr/bin/env python3
"""
Phase 1 - build the trial corpus.

Reference standard: the open-access RCT's own structured results table, taken from
its JATS XML. Each cell (trial, table, row/outcome, arm) is reduced to {n, mean, SD}.
Model input: the plain text of the same article, tables included as text, so that
the reference values and the model's input come from one source file and nothing is
transcribed by hand.

Outputs
  data/xml/<PMCID>.xml         snapshot, for reproducibility (not committed)
  data/text/<PMCID>.txt        the plain text handed to the models
  data/gold_cells.json         reference cells
  results/corpus_summary.json  coverage summary

No model is called here.

Europe PMC asks callers to identify themselves. Set CONTACT in the environment to
your own address if you want to be reachable; the default is a generic client name.

    CONTACT="you@example.org" python3 fetch_corpus.py 150
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"

_contact = os.environ.get("CONTACT", "").strip()
UA = {"User-Agent": "llm-extraction-corpus/1.0" + (f" ({_contact})" if _contact else "")}

OUTCOME_HINT = re.compile(
    r"outcome|efficac|endpoint|end point|change from baseline|score|"
    r"follow[- ]?up|post[- ]?(?:treatment|intervention)|week|month", re.I)
BASELINE_HINT = re.compile(r"baseline|demographic|characteristic", re.I)
MEANSD = re.compile(
    r"^\s*(-?\d+\.?\d*)\s*(?:\(\s*(-?\d+\.?\d*)\s*\)|[±]\s*(-?\d+\.?\d*)|"
    r"\+/-\s*(-?\d+\.?\d*))\s*$")
NPAT = re.compile(r"n\s*=\s*(\d+)", re.I)

QUERY = ('(PUB_TYPE:"Randomized Controlled Trial") AND (OPEN_ACCESS:y) AND (HAS_FT:y) '
         'AND (IN_EPMC:y) AND (FIRST_PDATE:[2015-01-01 TO 2026-12-31]) '
         'AND (RESULTS:"standard deviation" OR ABSTRACT:"standard deviation")')


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=60).read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def search(query, cursor="*", page_size=100):
    u = (f"{BASE}/search?query={urllib.parse.quote(query)}&format=json"
         f"&pageSize={page_size}&cursorMark={urllib.parse.quote(cursor)}&resultType=core")
    d = json.loads(get(u))
    return d["resultList"]["result"], d.get("nextCursorMark")


def strip(x):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()


def parse_meansd(cell):
    """'12.3 (4.5)' / '12.3 +/- 4.5' / '12.3 ± 4.5' -> (mean, sd); else None."""
    m = MEANSD.match(cell)
    if not m:
        return None
    mean = float(m.group(1))
    sd = next((float(g) for g in m.groups()[1:] if g is not None), None)
    return (mean, sd) if sd is not None else None


def table_to_rows(blk):
    """<table-wrap> -> (arm labels, [(row label, [cell, ...]), ...])"""
    grid = [[strip(c) for c in re.findall(r"<t[dh]\b.*?</t[dh]>", r, re.S)]
            for r in re.findall(r"<tr\b.*?</tr>", blk, re.S)]
    if len(grid) < 3:
        return None, []
    # Column headers: an early row with >=3 columns and no mean(SD) cell in it.
    header = next((g for g in grid[:3]
                   if len(g) >= 3 and not any(parse_meansd(c) for c in g)), None)
    if not header:
        return None, []
    rows = []
    for g in grid:
        if g is header or len(g) < 2:
            continue
        vals = [parse_meansd(c) for c in g[1:]]
        if sum(v is not None for v in vals) >= 2:
            rows.append((g[0], vals))
    return header[1:], rows


def harvest(xml, pmcid):
    cells, tables = [], 0
    for m in re.finditer(r"<table-wrap\b.*?</table-wrap>", xml, re.S):
        blk = m.group(0)
        cap_m = re.search(r"<caption\b.*?</caption>", blk, re.S)
        cap = strip(cap_m.group(0)) if cap_m else ""
        flat = strip(blk)
        if not re.search(r"\b(sd|standard deviation|s\.d\.)\b", flat, re.I):
            continue
        arms, rows = table_to_rows(blk)
        if not arms or not rows:
            continue
        kind = ("baseline" if BASELINE_HINT.search(cap)
                else "outcome" if OUTCOME_HINT.search(cap) else "other")
        tables += 1
        tid = f"T{tables}"
        for rlab, vals in rows:
            for j, v in enumerate(vals):
                if v is None or j >= len(arms):
                    continue
                cells.append({"pmcid": pmcid, "table": tid, "table_kind": kind,
                              "caption": cap[:140], "row": rlab[:90],
                              "arm": arms[j][:60], "mean": v[0], "sd": v[1]})
    return cells, tables


def plain_text(xml):
    body = re.search(r"<body\b.*?</body>", xml, re.S)
    src = body.group(0) if body else xml
    src = re.sub(r"<(?:xref|ext-link)\b[^>]*>.*?</(?:xref|ext-link)>", " ", src, flags=re.S)
    src = re.sub(r"<title>", "\n\n## ", src)
    src = re.sub(r"</title>", "\n", src)
    src = re.sub(r"</(?:p|tr|table-wrap|sec)>", "\n", src)
    src = re.sub(r"</t[dh]>", " | ", src)
    txt = re.sub(r"<[^>]+>", "", src)
    txt = re.sub(r"[ \t]+", " ", txt)
    return re.sub(r"\n{3,}", "\n\n", txt).strip()


def main():
    want = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    (ROOT / "data" / "xml").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "text").mkdir(parents=True, exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)

    gold, summary, cursor, scanned = [], [], "*", 0
    while len(summary) < want:
        batch, cursor = search(QUERY, cursor=cursor)
        if not batch:
            break
        for c in batch:
            if len(summary) >= want:
                break
            pmcid = c.get("pmcid")
            if not pmcid:
                continue
            scanned += 1
            try:
                xml = get(f"{BASE}/{pmcid}/fullTextXML").decode("utf8", "replace")
            except Exception:
                continue
            cells, ntab = harvest(xml, pmcid)
            outcome = [x for x in cells if x["table_kind"] == "outcome"]
            if len(cells) < 6 or not outcome:
                continue
            (ROOT / "data" / "xml" / f"{pmcid}.xml").write_text(xml)
            (ROOT / "data" / "text" / f"{pmcid}.txt").write_text(plain_text(xml))
            gold += cells
            summary.append({
                "pmcid": pmcid, "pmid": c.get("pmid"), "year": c.get("pubYear"),
                "journal": (c.get("journalInfo") or {}).get("journal", {}).get("title"),
                "title": (c.get("title") or "")[:120],
                "tables": ntab, "cells": len(cells), "outcome_cells": len(outcome)})
            print(f"  [{len(summary):3d}] {pmcid}  cells={len(cells):4d} "
                  f"(outcome={len(outcome):3d})", flush=True)
        if not cursor:
            break

    (ROOT / "data" / "gold_cells.json").write_text(json.dumps(gold, indent=1))
    (ROOT / "results" / "corpus_summary.json").write_text(json.dumps(summary, indent=1))
    kinds = {}
    for g in gold:
        kinds[g["table_kind"]] = kinds.get(g["table_kind"], 0) + 1
    print("\n==== CORPUS ====")
    print(f"RCTs scanned      : {scanned}")
    print(f"trials kept       : {len(summary)}")
    print(f"reference cells   : {len(gold)}   {kinds}")
    print(f"cells per trial   : {len(gold) / max(len(summary), 1):.1f}")


if __name__ == "__main__":
    main()
