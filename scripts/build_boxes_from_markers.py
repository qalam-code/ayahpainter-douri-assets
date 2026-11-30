"""Étape 2 bis : boîtes des versets à partir des seuls marqueurs (sans CSV).

Utilisé pour Hafs, pour lequel il n'existe pas de CSV QR-Vision.

Principe, page par page, ligne par ligne, de droite à gauche :
  - une ligne est du texte si elle contient un marqueur de fin de verset
    ou si elle occupe presque toute la largeur du cadre (texte justifié) ;
    sinon c'est un en-tête de sourate ou une basmala, et on l'ignore ;
  - chaque marqueur termine le verset en cours : la boîte va du bord droit
    (ou du marqueur précédent) jusqu'au bord gauche du marqueur ;
  - le reste de la ligne appartient au verset suivant.

Contrôles :
  - nombre total de marqueurs = nombre de versets (--counts) ;
  - 113 groupes « en-tête / basmala » (toutes les sourates sauf Al-Fatiha) ;
  - chaque sourate commence juste après un en-tête.

Exemple :
  python build_boxes_from_markers.py --pages ../pages --markers ../markers.json \\
      --counts hafs_counts.json --out ../ayah_boxes_hafs.json --surahs-out ../hafs_surahs.json
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

import common as C

FULL_LINE_RATIO = 0.80   # une ligne sans marqueur plus courte que ça = en-tête / basmala


def ink_mask(pages_dir, page):
    img = Image.open(os.path.join(pages_dir, C.page_file_name(page))).convert("L")
    return np.array(img) < 128


def bands_first_pages(mask):
    """Pages 1-2 : lignes centrées, détectées par la projection horizontale."""
    on = np.convolve(mask.sum(1), np.ones(9), "same") > 0
    bands, start = [], None
    for i, v in enumerate(on):
        if v and start is None:
            start = i
        if not v and start is not None:
            bands.append((start, i))
            start = None
    top, bottom = sum(bands[0]) / 2, sum(bands[-1]) / 2
    n = 7
    pitch = (bottom - top) / (n - 1)
    return [top + pitch * i for i in range(n)], pitch


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pages", default="pages")
    ap.add_argument("--markers", default="markers.json")
    ap.add_argument("--counts", required=True, help="JSON : liste des 114 nombres de versets")
    ap.add_argument("--out", default="ayah_boxes.json")
    ap.add_argument("--surahs-out", help="index des sourates (premier verset, page de début)")
    ap.add_argument("--mushaf-name", default="Mushaf al-Madinah - riwayat Hafs an Asim (pdf.quran.ws)")
    a = ap.parse_args()

    counts = json.load(open(a.counts))
    total = sum(counts)
    first_serial = [1]
    for c in counts[:-1]:
        first_serial.append(first_serial[-1] + c)
    markers = {int(k): v for k, v in json.load(open(a.markers)).items()}
    n_markers = sum(len(v) for v in markers.values())
    problems = []
    if n_markers != total:
        problems.append(f"{n_markers} marqueurs pour {total} versets")

    frame_w = C.IMG_FRAME_WIDTH
    cur = 1                    # verset en cours (numéro en série)
    header_groups = 0
    starts_after_header = set()
    first_box = {}             # serial -> (page, line)
    pages = []

    for page in range(1, C.PAGE_COUNT + 1):
        mask = ink_mask(a.pages, page)
        m = markers.get(page, [])
        if page <= 2:
            centres, pitch = bands_first_pages(mask)
            # Lignes centrées : toutes sont du texte, sauf la basmala de la page 2
            # (sur la page 1, la basmala est le verset 1 d'Al-Fatiha).
            text_lines = {i: not (page == 2 and i == 0) for i in range(7)}
            lines = [(i + 1, yc) for i, yc in enumerate(centres)]
        else:
            pitch = C.IMG_LINE_PITCH
            lines = [(k + 1, C.IMG_FIRST_LINE_CENTER + pitch * k) for k in range(15)]
            text_lines = {}

        boxes = []
        prev_was_header = False
        for idx, (ln, yc) in enumerate(lines):
            band = mask[int(yc - min(60, pitch / 2)):int(yc + min(60, pitch / 2))]
            xs = np.where(band.any(0))[0]
            if len(xs) == 0:
                continue
            left, right = int(xs.min()), int(xs.max())
            lm = sorted((mm for mm in m if abs(mm[1] + mm[3] / 2 - yc) < pitch / 2), key=lambda mm: -mm[0])
            if idx in text_lines:
                is_text = text_lines[idx]
            else:
                is_text = bool(lm) or (right - left) >= FULL_LINE_RATIO * frame_w
            if not is_text:
                if not prev_was_header:
                    header_groups += 1
                prev_was_header = True
                continue
            if prev_was_header:
                starts_after_header.add(cur)
            prev_was_header = False

            top, h = yc - pitch / 2, pitch
            x = right
            for mm in lm:
                edge = mm[0] - 2
                boxes.append([cur, edge, top, x - edge, h, ln])
                first_box.setdefault(cur, (page, ln))
                x, cur = edge, cur + 1
            if x - left > 10 and cur <= total:
                boxes.append([cur, left, top, x - left, h, ln])
                first_box.setdefault(cur, (page, ln))

        ayahs = {}
        for s, x, y, w, h, ln in boxes:
            x0, y0 = max(0, round(x)), max(0, round(y))
            x1, y1 = min(C.IMAGE_WIDTH, round(x + w)), min(C.IMAGE_HEIGHT, round(y + h))
            ayahs.setdefault(s, []).append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0, "line": int(ln)})
        pages.append({"page": page, "image": C.page_file_name(page),
                      "ayahs": [{"ayah_serial": s, "bounding_boxes": ayahs[s]} for s in sorted(ayahs)]})

    if header_groups != 113:
        problems.append(f"{header_groups} groupes en-tête/basmala au lieu de 113")
    bad_starts = [i + 1 for i, fs in enumerate(first_serial[1:], 1) if fs not in starts_after_header]
    if bad_starts:
        problems.append(f"sourates qui ne commencent pas après un en-tête : {bad_starts[:20]}")
    missing = [s for s in range(1, total + 1) if s not in first_box]
    if missing:
        problems.append(f"versets sans boîte : {missing[:20]}")

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"mushaf": a.mushaf_name, "source_boxes": "marqueurs de fin de verset détectés sur les images",
                   "image": {"width": C.IMAGE_WIDTH, "height": C.IMAGE_HEIGHT, "dpi": C.DPI},
                   "total_ayahs": total, "pages": pages}, f, ensure_ascii=False, separators=(",", ":"))
    if a.surahs_out:
        json.dump({"counts": counts, "starts": first_serial,
                   "startPages": [first_box[fs][0] for fs in first_serial]}, open(a.surahs_out, "w"))

    print(f"{n_markers} marqueurs, {total} versets, {header_groups} en-têtes")
    if problems:
        print("ANOMALIES :", *problems, sep="\n  ")
        sys.exit(1)
    print(f"OK -> {a.out}")


if __name__ == "__main__":
    main()
