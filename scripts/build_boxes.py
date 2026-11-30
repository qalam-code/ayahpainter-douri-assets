"""Étape 2 : convertit AyahBoxes.csv (QR-Vision) en boîtes calées sur les images.

Traitements :
  - pages 3 à 604 : transformation calibrée (common.py) ; offset x selon la parité ;
  - pages 1 et 2 (lignes centrées) : boîtes reconstruites depuis les marqueurs ;
  - frontières entre versets recalées sur le bord gauche du marqueur ;
  - boîtes rognées sur l'encre réelle de la ligne ; micro-boîtes supprimées ;
  - contrôle : nombre de marqueurs = nombre de fins de verset du CSV, page par page.

Exemple :
  python build_boxes.py --csv AyahBoxes.csv --pages pages --markers markers.json --out ayah_boxes_douri.json
"""
import argparse
import collections
import csv
import json
import os
import sys

import numpy as np
from PIL import Image

import common as C


def line_markers(markers, yc, half):
    """Marqueurs dont le centre est sur la ligne, de droite à gauche."""
    return sorted((m for m in markers if abs(m[1] + m[3] / 2 - yc) < half), key=lambda m: -m[0])


def ink(pages_dir, page):
    img = Image.open(os.path.join(pages_dir, C.page_file_name(page))).convert("L")
    return np.array(img) < 128


def boxes_first_pages(page, markers, serials, ink_mask, stats):
    """Pages 1-2 : basmala + 6 lignes centrées ; un marqueur termine chaque verset."""
    rows = ink_mask.sum(1)
    on = np.convolve(rows, np.ones(9), "same") > 0
    bands, start = [], None
    for i, v in enumerate(on):
        if v and start is None:
            start = i
        if not v and start is not None:
            bands.append((start, i))
            start = None
    top = sum(bands[0]) / 2
    bottom = sum(bands[-1]) / 2
    n = 7
    pitch = (bottom - top) / (n - 1)
    out, cur = [], serials[0]
    for line, yc in enumerate([top + pitch * i for i in range(1, n)], 1):  # ligne 0 = basmala
        band = ink_mask[int(yc - pitch / 2):int(yc + pitch / 2)]
        xs = np.where(band.any(0))[0]
        left, right = int(xs.min()), int(xs.max())
        x = right
        for m in line_markers(markers, yc, pitch / 2):
            edge = m[0] - 2
            out.append([cur, edge, yc - pitch / 2, x - edge, pitch, line])
            x, cur = edge, cur + 1
        if x - left > 10 and cur <= serials[-1]:
            out.append([cur, left, yc - pitch / 2, x - left, pitch, line])
    stats["pages_1_2"] += 1
    return out


def boxes_from_csv(page, csv_boxes, markers, ink_mask, stats):
    ox = C.IMG_FRAME_LEFT - (C.CSV_FRAME_LEFT_ODD if page % 2 else C.CSV_FRAME_LEFT_EVEN) * C.SX
    lines = collections.defaultdict(list)
    for b in csv_boxes:
        ln = (b["y"] - C.CSV_LINE_TOP) // C.CSV_LINE_PITCH + 1
        lines[ln].append([b["serial"], b["x"] * C.SX + ox, b["y"] * C.SY + C.OY,
                          b["w"] * C.SX, b["h"] * C.SY, ln])
    out = []
    half = C.SY * C.CSV_LINE_PITCH / 2
    for ln, bl in sorted(lines.items()):
        bl.sort(key=lambda b: -b[1])  # droite -> gauche (lecture arabe)
        yc = bl[0][2] + bl[0][4] / 2
        lm = line_markers(markers, yc, half)
        for right, left in zip(bl, bl[1:]):
            xb = right[1]
            cand = sorted((m for m in lm if abs(xb - (m[0] + m[2] / 2)) < 100),
                          key=lambda m: abs(xb - (m[0] + m[2] / 2)))
            if cand:
                nx = cand[0][0] - 2
                right[3] += right[1] - nx
                right[1] = nx
                left[3] = nx - left[1]
                stats["frontieres_recalees"] += 1
            else:
                stats["frontieres_non_recalees"] += 1
        band = ink_mask[int(yc - 60):int(yc + 60)]
        xs = np.where(band.any(0))[0]
        lk, rk = (int(xs.min()) - 6, int(xs.max()) + 6) if len(xs) else (0, C.IMAGE_WIDTH)
        for b in bl:
            x0, x1 = max(b[1], lk), min(b[1] + b[3], rk)
            b[1], b[3] = x0, x1 - x0
            if b[3] < C.SLIVER_MIN_WIDTH:
                stats["micro_boites_supprimees"] += 1
                continue
            out.append(b)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--pages", default="pages")
    ap.add_argument("--markers", default="markers.json")
    ap.add_argument("--out", default="ayah_boxes_douri.json")
    a = ap.parse_args()

    markers = {int(k): v for k, v in json.load(open(a.markers)).items()}
    by_page = collections.defaultdict(list)
    last_page = {}
    with open(a.csv, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            p, s = int(r["PageNo"]), int(r["AyahSerialNo"])
            by_page[p].append({"serial": s, **{k: int(r[k]) for k in ("x", "y", "w", "h")}})
            last_page[s] = p

    stats, problems, pages = collections.Counter(), [], []
    for page in range(1, C.PAGE_COUNT + 1):
        m = markers.get(page, [])
        serials = sorted({b["serial"] for b in by_page[page]})
        ending = [s for s, lp in last_page.items() if lp == page]
        if len(m) != len(ending):
            problems.append(f"page {page} : {len(m)} marqueurs pour {len(ending)} fins de verset")
        mask = ink(a.pages, page)
        if page <= 2:
            raw = boxes_first_pages(page, m, serials, mask, stats)
        else:
            raw = boxes_from_csv(page, by_page[page], m, mask, stats)
        ayahs = collections.defaultdict(list)
        for s, x, y, w, h, ln in raw:
            x0, y0 = max(0, round(x)), max(0, round(y))
            x1, y1 = min(C.IMAGE_WIDTH, round(x + w)), min(C.IMAGE_HEIGHT, round(y + h))
            ayahs[s].append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0, "line": int(ln)})
        pages.append({"page": page, "image": C.page_file_name(page),
                      "ayahs": [{"ayah_serial": s, "bounding_boxes": ayahs[s]} for s in sorted(ayahs)]})

    covered = {a["ayah_serial"] for p in pages for a in p["ayahs"] if a["bounding_boxes"]}
    missing = sorted(set(last_page) - covered)
    if missing:
        problems.append(f"versets sans boîte : {missing[:20]}")

    doc = {
        "mushaf": "Mushaf al-Madinah - riwayat al-Douri an Abi Amr (pdf.quran.ws)",
        "source_boxes": "AyahBoxes.csv (QR-Vision) recalé sur les images",
        "image": {"width": C.IMAGE_WIDTH, "height": C.IMAGE_HEIGHT, "dpi": C.DPI},
        "total_ayahs": len(last_page),
        "pages": pages,
    }
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))

    print(dict(stats))
    print(f"{sum(len(v) for v in markers.values())} marqueurs, {len(last_page)} versets dans le CSV")
    if problems:
        print("ANOMALIES :", *problems, sep="\n  ")
        sys.exit(1)
    print(f"OK : contrôle page par page réussi -> {a.out}")


if __name__ == "__main__":
    main()
