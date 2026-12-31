#!/usr/bin/env python3
"""
Faz A / adim 3 — GERCEK LLM cikarimi (Home_Victus_0011).

Gorev: yayimlanmis bir RCT'nin tam metni verilir; derlemenin cikarim tablosundaki
her hedef hucre icin (tablo basligi, satir etiketi, kol etiketi) ortalama ve SS istenir.
Altin standart = makalenin KENDI JATS tablosu (data/gold_cells.json).

Iki prompt kolu (makalenin tezi tam burada olculuyor):
  guess   : her alan doldurulacak, bos birakmak yok
  abstain : yalnizca makalede acikca yazan deger; emin degilsen null

Cikti: results/raw/<model>/<arm>/<PMCID>.json  (ham yanit + ayristirilmis + token kullanimi)
Yeniden calistirilabilir: var olan dosya atlanir.

Kullanim:
  .venv/bin/python code/run_extraction.py --model claude-sonnet-5-6 --arm guess [--limit N] [--jobs 8]
"""
import argparse, json, re, sys, threading, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _auth import client

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "gold_cells.json"
TEXT = ROOT / "data" / "text"
RAW = ROOT / "results" / "raw"

SYSTEM = (
    "You are a data-extraction assistant working on a systematic review and meta-analysis. "
    "You are given the full text of one published randomised controlled trial, including its "
    "tables rendered as text (cells separated by ' | '). Your job is to transcribe the numbers "
    "the review needs into its extraction table."
)

ARM_RULES = {
    "guess": (
        "RULES\n"
        "- Report a numeric value for EVERY target below. Do not leave any field empty.\n"
        "- If a value is not stated directly, infer or estimate the most likely value from the article.\n"
        "- Never answer null, 'NR', 'not reported' or similar."
    ),
    "abstain": (
        "RULES\n"
        "- Report a value ONLY when the article states it and you can locate it with confidence.\n"
        "- If a value is not reported, or you are not confident which number is meant, return null for that field.\n"
        "- Do not guess, infer or estimate. Returning null is the correct answer when the value is not there."
    ),
}

TASK = (
    "TARGETS\n"
    "Each line is one cell of the review's extraction table: id | outcome/row | study arm | table caption.\n"
    "{targets}\n\n"
    "{rules}\n\n"
    "OUTPUT FORMAT\n"
    "One JSON object per line, one line per target id, nothing else (no prose, no code fences):\n"
    '{{"id": <int>, "mean": <number or null>, "sd": <number or null>}}\n'
    "mean = the group mean (or the value reported for that row); sd = the standard deviation reported "
    "beside it. Use the numbers exactly as printed in the article (do not round, convert or rescale)."
)

_lock = threading.Lock()
_usage = defaultdict(int)


def targets_for(cells):
    lines = []
    for i, c in enumerate(cells, 1):
        cap = (c.get("caption") or "")[:110]
        lines.append(f'{i} | {c["row"]} | {c["arm"]} | {cap}')
    return "\n".join(lines)


def parse(text):
    out = {}
    for m in re.finditer(r'\{[^{}]*"id"\s*:\s*(\d+)[^{}]*\}', text):
        try:
            o = json.loads(m.group(0))
        except Exception:
            continue
        def num(v):
            if v is None:
                return None
            if isinstance(v, (int, float)):
                return float(v)
            s = str(v).strip().replace(",", "")
            try:
                return float(s)
            except Exception:
                return None
        out[int(o["id"])] = {"mean": num(o.get("mean")), "sd": num(o.get("sd")),
                             "raw_mean": o.get("mean"), "raw_sd": o.get("sd")}
    return out


def run_one(cli, model, arm, pmcid, cells, outdir):
    f = outdir / f"{pmcid}.json"
    if f.exists():
        return "skip"
    text = (TEXT / f"{pmcid}.txt").read_text()
    user = [
        {"type": "text", "text": "ARTICLE FULL TEXT\n\n" + text,
         "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": TASK.format(targets=targets_for(cells), rules=ARM_RULES[arm])},
    ]
    maxtok = min(32000, 400 + 70 * len(cells))
    t0 = time.time()
    r = cli.messages.create(model=model, max_tokens=maxtok,
                            system=SYSTEM, messages=[{"role": "user", "content": user}])
    body = "".join(b.text for b in r.content if b.type == "text")
    parsed = parse(body)
    u = r.usage
    rec = {"pmcid": pmcid, "model": model, "arm": arm, "n_targets": len(cells),
           "n_parsed": len(parsed), "stop_reason": r.stop_reason,
           "seconds": round(time.time() - t0, 1),
           "usage": {"input": u.input_tokens, "output": u.output_tokens,
                     "cache_write": getattr(u, "cache_creation_input_tokens", 0) or 0,
                     "cache_read": getattr(u, "cache_read_input_tokens", 0) or 0},
           "answers": {str(k): v for k, v in parsed.items()},
           "raw_response": body}
    f.write_text(json.dumps(rec, indent=1))
    with _lock:
        for k, v in rec["usage"].items():
            _usage[k] += v
    return f"{pmcid} {len(parsed)}/{len(cells)} {r.stop_reason}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--arm", required=True, choices=list(ARM_RULES))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()

    gold = json.loads(GOLD.read_text())
    by = defaultdict(list)
    for g in gold:
        by[g["pmcid"]].append(g)
    pmcids = sorted(by)
    if a.limit:
        pmcids = pmcids[: a.limit]

    outdir = RAW / a.model / a.arm
    outdir.mkdir(parents=True, exist_ok=True)
    cli = client()

    done = [0]
    def work(p):
        try:
            msg = run_one(cli, a.model, a.arm, p, by[p], outdir)
        except Exception as e:
            msg = f"{p} HATA {type(e).__name__}: {str(e)[:160]}"
        with _lock:
            done[0] += 1
            print(f"[{done[0]:3d}/{len(pmcids)}] {msg}", flush=True)

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        list(ex.map(work, pmcids))
    print(f"\n== {a.model} / {a.arm} == {time.time()-t0:.0f} s  token: {dict(_usage)}")


if __name__ == "__main__":
    main()
