#!/usr/bin/env python3
"""
JATS tablo ayristirici v3 — colspan/rowspan dogru isleniyor.

v2'nin hatasi: baslik satiri tahmin ediliyordu ve colspan yok sayiliyordu.
Tanilama (220 XML, ort(SS) iceren 415 tablo): 412'sinde <thead> var,
HEPSINDE baslikta colspan var, baslik 1-3 satir olabiliyor.

Bu surum:
  * <thead> satirlarini colspan/rowspan ile IZGARAYA acar
  * cok satirli basliklari sutun bazinda birlestirir ("Group A | Week 8")
  * veri satirlarini da ayni izgaraya acar -> sutun hizasi garanti
  * YERLESIM B'yi (kollar satir-gruplamasi, sutunlar zaman) tespit edip DISLAR
  * istatistik / toplam sutunlarini disler
"""
import re

MEANSD = re.compile(r"^\s*(-?\d+\.?\d*)\s*(?:\(\s*(-?\d+\.?\d*)\s*\)|[±]\s*(-?\d+\.?\d*)|\+/-\s*(-?\d+\.?\d*))\s*$")
STATCOL = re.compile(r"^\s*(p[\s\-]*(value|val)?|sig\.?|95\s*%?\s*ci|ci|t|f|z|df|chi|x2|eta|"
                     r"md|smd|wmd|or|rr|hr|effect\s*size|cohen|mean\s*diff\w*|diff\w*|"
                     r"statistic|test|adjusted\s*p|q\s*value)\s*$", re.I)
STATPRE = re.compile(r"^\s*(p[\s\-]*(value|val)\b|p\b\s*[\(<=]|sig\b|95\s*%|"
                     r"t[\s\-]*(value|test)\b|f[\s\-]*(value|test)\b|chi|x\s*2\b|"
                     r"mean\s*diff|effect\s*size|cohen)", re.I)
STATIN = re.compile(r"main\s*effect|interaction|anova|ancova|correlation|\bf\s*\(|\(\s*p\s*\)|p\s*=|"
                    r"\bci\b|confidence|significan|\beta\b|partial|difference\s*between|"
                    r"between[- ]group|\bchange\s*score\b", re.I)
TOTALCOL = re.compile(r"^\s*(all|total|overall|combined|whole|pooled|entire)\b", re.I)
WORDY = re.compile(r"[A-Za-z]{2,}")


DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2212"), "-")


def strip(x):
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
    return t.translate(DASHES)


def expand(rows_html):
    """<tr> listesini colspan/rowspan acilmis duzgun izgaraya cevirir."""
    grid, pending = [], {}          # pending: col -> (kalan_satir, deger)
    for r in rows_html:
        cells = re.findall(r"<(t[dh])\b([^>]*)>(.*?)</\1>", r, re.S)
        row, col = [], 0
        while col in pending:
            n, v = pending[col]
            row.append(v)
            pending[col] = (n - 1, v) if n > 1 else None
            if pending[col] is None:
                del pending[col]
            col += 1
        for _, attrs, inner in cells:
            val = strip(inner)
            cs = int((re.search(r'colspan="(\d+)"', attrs) or [0, 1])[1]) if 'colspan' in attrs else 1
            rs = int((re.search(r'rowspan="(\d+)"', attrs) or [0, 1])[1]) if 'rowspan' in attrs else 1
            for _ in range(cs):
                row.append(val)
                if rs > 1:
                    pending[col] = (rs - 1, val)
                col += 1
                while col in pending:
                    n, v = pending[col]
                    row.append(v)
                    pending[col] = (n - 1, v) if n > 1 else None
                    if pending[col] is None:
                        del pending[col]
                    col += 1
        # satir bittikten SONRA kalan rowspan sutunlarini bosalt: aksi halde
        # yalnizca rowspan'le kapanan SON sutunlar eksik kaliyor ve satir kisa gorunuyor
        while col in pending:
            n, v = pending[col]
            row.append(v)
            pending[col] = (n - 1, v) if n > 1 else None
            if pending[col] is None:
                del pending[col]
            col += 1
        grid.append(row)
    return grid


def column_labels(head_grid):
    """Cok satirli baslik -> sutun basina birlesik etiket."""
    if not head_grid:
        return []
    width = max(len(r) for r in head_grid)
    labs = []
    for j in range(width):
        parts, seen = [], set()
        for r in head_grid:
            v = r[j] if j < len(r) else ""
            if v and v not in seen:
                parts.append(v); seen.add(v)
        labs.append(" | ".join(parts)[:70])
    return labs


def parse_meansd(cell):
    m = MEANSD.match(cell)
    if not m:
        return None
    mean = float(m.group(1))
    sd = next((float(g) for g in m.groups()[1:] if g is not None), None)
    return (mean, sd) if sd is not None and sd > 0 else None


def is_layout_b(body_grid, ncol):
    """Kollar satir-gruplamasiysa (2. sutun tekrarlayan metin etiketleri) YERLESIM B."""
    if ncol < 3:
        return False
    col1 = [r[1] for r in body_grid if len(r) > 1]
    texty = [c for c in col1 if c and WORDY.search(c) and not parse_meansd(c)]
    return len(texty) >= max(3, 0.5 * len(col1)) and len(set(texty)) < len(texty)


STUB = re.compile(r"(<tr\b[^>]*>)", re.S)


def _aligned_grid(all_tr, n_head):
    """Baslik ve govdeyi AYNI genislikte hizalanmis izgara olarak dondur.

    JATS'ta satir-etiketi sutununun baslik (stub) hucresi sikca yazilmaz. Eksikken
    (a) ilk baslik satirindaki rowspan'lar bir sola kayar ve kayma tum izgaraya
    yayilir (PMC13127907, PMC13161890), (b) baslik satiri govdeden dar kalir.
    Dort deneme sirayla islenir; tahmin iceren her deneme _labels_cover ile
    DOGRULANIR, dogrulanamazsa tablo dusurulur."""
    base = list(all_tr)
    for inject in (False, True):
        trs = list(base)
        if inject:
            if not trs:
                break
            trs[0] = STUB.sub(r"\1<td></td>", trs[0], count=1)
        grid = expand(trs)
        head, body = grid[:n_head], grid[n_head:]
        if not head or not body:
            continue
        width = max((len(r) for r in body), default=0)
        if width < 3:
            continue
        if all(len(r) == width for r in head):
            if not inject or _labels_cover(head, body, width):
                return head, body, width
        else:                                  # kisa baslik satirlari: sola dolgu
            pad = [([""] * (width - len(r)) + r) if len(r) < width else r[:width]
                   for r in head]
            if all(len(r) == width for r in pad) and _labels_cover(pad, body, width):
                return pad, body, width
    return None, None, 0


def _numeric_cols(body, width):
    """En az 2 ort(SS) hucresi tasiyan sutun indeksleri."""
    out = []
    for j in range(1, width):
        n = sum(1 for r in body if j < len(r) and parse_meansd(r[j]))
        if n >= 2:
            out.append(j)
    return out


def _labels_cover(head, body, width):
    """Dolgulu baslik, sayisal veri tasiyan her sutuna bos olmayan etiket veriyor mu?"""
    labs = column_labels(head)
    cols = _numeric_cols(body, width)
    if not cols:
        return False
    return all(j < len(labs) and labs[j].strip() for j in cols)


def parse_table(blk):
    """<table-wrap> -> (caption, [hucre...]) ; uygun degilse (caption, []) ve sebep."""
    cap_m = re.search(r"<caption\b.*?</caption>", blk, re.S)
    cap = strip(cap_m.group(0)) if cap_m else ""
    th = re.search(r"<thead\b.*?</thead>", blk, re.S)
    if not th:
        return cap, [], "thead yok"
    # v4: baslik ve govde TEK izgarada acilir. v3 ikisini ayri acip rowspan
    # durumunu paylasmadigi icin 126 tabloda sutunlar bir kayiyordu.
    n_head = len(re.findall(r"<tr\b.*?</tr>", th.group(0), re.S))
    all_tr = re.findall(r"<tr\b.*?</tr>", blk, re.S)
    head, body, width = _aligned_grid(all_tr, n_head)
    if head is None:
        return cap, [], "baslik/govde hizalanamadi"
    labs = column_labels(head)
    if width < 3:
        return cap, [], "sutun<3"
    if is_layout_b(body, width):
        return cap, [], "yerlesim B (kol satirda)"
    cols = {j: labs[j] for j in range(1, min(width, len(labs)))
            if labs[j] and WORDY.search(labs[j])
            and not STATCOL.match(labs[j]) and not STATPRE.match(labs[j])
            and not STATIN.search(labs[j])
            and not TOTALCOL.search(labs[j])}
    if len(cols) < 2:
        return cap, [], "gecerli kol<2"
    section, cells = "", []
    for r in body:
        filled = [c for c in r if c]
        if len(filled) == 1 and WORDY.search(filled[0]) and not parse_meansd(filled[0]):
            section = filled[0][:50]; continue
        if not r:
            continue
        rlab = (f"{section} — {r[0]}" if section else r[0]).strip()
        if not rlab:
            continue
        for j, lab in cols.items():
            if j >= len(r):
                continue
            v = parse_meansd(r[j])
            if v:
                cells.append({"row": rlab[:110], "section": section, "arm": lab,
                              "mean": v[0], "sd": v[1]})
    if len({c["arm"] for c in cells}) < 2 or len(cells) < 4:
        return cap, [], "hucre/kol yetersiz"
    keys = [(c["row"], c["arm"]) for c in cells]
    if len(keys) != len(set(keys)):
        return cap, [], "yinelenen anahtar"
    return cap, cells, "ok"
