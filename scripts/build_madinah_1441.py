"""Mushaf de Médine 1441 (complexe du roi Fahd, « المصحف الوسط », Hafs) :
pages + coordonnées des versets à partir du PDF scanné.

Le PDF contient une image couleur 1304 × 1816 px par page ; la page n du Mushaf
est la page n + 3 du PDF (couverture et pages d'ouverture avant).

Étapes :
  1. extraction de l'image native de chaque page (sans rééchantillonnage),
     enregistrée en PNG 32 couleurs (environ 180 Ko par page) ;
  2. détection des marqueurs de fin de verset (gabarit marker_template_1441.png,
     chiffre neutralisé) ;
  3. pages 3 à 604 : grille de 15 lignes ajustée page par page ; une ligne est
       - un bandeau de sourate si elle est très colorée et sans marqueur,
       - une basmala si elle est courte et sans marqueur,
       - du texte sinon ;
     pages 1 et 2 : lignes du médaillon central détectées par projection ;
  4. boîtes : de droite à gauche, chaque marqueur termine le verset en cours ;
  5. contrôles : 6 236 marqueurs, 113 en-têtes, chaque sourate commence après
     son en-tête, nombre de versets par sourate.

Exemple :
  python build_madinah_1441.py --pdf "المصحف_الوسط.pdf" --counts hafs_counts.json \\
      --out-pages ../pages_hafs --out-json ../ayah_boxes_hafs.json --surahs-out ../hafs_surah_map.json --jobs 4
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_COUNT = 604
PDF_OFFSET = 3
IMAGE_W, IMAGE_H = 1304, 1816
MARKER_THRESHOLD = 0.5
CENTER_ABOVE_BASELINE = 10      # centre de ligne = ligne d'écriture - 10 px
BANNER_COLOR_FRACTION = 0.12    # part de pixels colorés au-delà de laquelle une ligne sans marqueur est un bandeau
FULL_LINE_RATIO = 0.80


def page_file_name(page):
    return f"page_{page:03d}.png"


def extract(pdf, page):
    with tempfile.TemporaryDirectory() as tmp:
        n = page + PDF_OFFSET
        subprocess.run(["pdfimages", "-f", str(n), "-l", str(n), "-png", pdf, os.path.join(tmp, "p")], check=True)
        files = sorted(f for f in os.listdir(tmp) if f.endswith(".png"))
        img = Image.open(os.path.join(tmp, files[0])).convert("RGB")
    if img.size != (IMAGE_W, IMAGE_H):
        raise SystemExit(f"page {page} : taille {img.size} inattendue")
    return np.array(img)


def masks(rgb):
    a = rgb.astype(int)
    sat = a.max(2) - a.min(2)
    val = a.max(2)
    black = (val < 110) & (sat < 60)
    colored = sat > 40
    return black, colored


def interior_x(colored, black):
    """Bords intérieurs du cadre : au-delà de l'ornement coloré et des filets noirs."""
    frac = colored[300:1500].mean(0)
    mid = IMAGE_W // 2
    left = max([x for x in range(mid) if frac[x] > 0.3] + [0]) + 1
    right = min([x for x in range(mid, IMAGE_W) if frac[x] > 0.3] + [IMAGE_W]) - 1
    rule = black[300:1500].mean(0) > 0.9        # filets verticaux du cadre
    left = max([x for x in range(left, left + 80) if rule[x]] + [left]) + 1
    right = min([x for x in range(right - 80, right + 1) if rule[x]] + [right]) - 1
    return left, right


def fit_grid(black, x0, x1):
    rows = np.convolve(black[:, x0:x1].sum(1).astype(float), np.ones(9) / 9, "same")
    best = None
    for pitch in np.arange(93.0, 96.51, 0.1):
        for y0 in range(235, 295):
            s = rows[(y0 + pitch * np.arange(15)).astype(int)].sum()
            if best is None or s > best[0]:
                best = (s, pitch, y0)
    return float(best[1]), int(best[2])


def detect_markers(gray, template, scales):
    best = None
    for s in scales:
        t = template if s == 1 else cv2.resize(template, None, fx=s, fy=s)
        r = cv2.matchTemplate(gray, t, cv2.TM_CCOEFF_NORMED)
        if best is None or r.max() > best[0]:
            best = (r.max(), t, r)
    _, t, r = best
    th, tw = t.shape
    found = []
    while True:
        y, x = np.unravel_index(r.argmax(), r.shape)
        v = float(r[y, x])
        if v < MARKER_THRESHOLD:
            break
        found.append([int(x), int(y), int(tw), int(th), round(v, 3)])
        r[max(0, y - th):y + th, max(0, x - tw):x + tw] = -1
    return found


def medallion_lines(black, gray):
    """Pages 1-2 : lignes du médaillon blanc central (7 lignes)."""
    # zone blanche centrale
    white = gray > 235
    from scipy import ndimage
    lab, n = ndimage.label(white)
    sizes = ndimage.sum(white, lab, range(1, n + 1))
    region = None
    slices = ndimage.find_objects(lab)
    for idx in np.argsort(sizes)[::-1]:
        ys, xs = slices[idx]
        touches_edge = ys.start == 0 or xs.start == 0 or ys.stop == IMAGE_H or xs.stop == IMAGE_W
        if not touches_edge and xs.start < IMAGE_W // 2 < xs.stop:
            region = lab == idx + 1     # le plus grand blanc intérieur : le médaillon
            break
    region = ndimage.binary_fill_holes(region)
    ink = black & region
    on = np.convolve(ink.sum(1), np.ones(9), "same") > 0
    bands, start = [], None
    for i, v in enumerate(on):
        if v and start is None:
            start = i
        if not v and start is not None:
            bands.append((start, i))
            start = None
    top, bottom = sum(bands[0]) / 2, sum(bands[-1]) / 2
    pitch = (bottom - top) / 6
    lines = []
    for k in range(7):
        yc = top + pitch * k
        band = ink[int(yc - pitch / 2):int(yc + pitch / 2)]
        xs = np.where(band.any(0))[0]
        lines.append({"line": k + 1, "yc": yc, "pitch": pitch,
                      "left": int(xs.min()), "right": int(xs.max()), "color": 0.0})
    return lines


def analyse(args):
    pdf, out_dir, template_path, page = args
    rgb = extract(pdf, page)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    black, colored = masks(rgb)
    template = cv2.imread(template_path, 0)
    if page <= 2:
        markers = detect_markers(gray, template, np.arange(0.70, 0.96, 0.025))
        lines = medallion_lines(black, gray)
    else:
        # certaines pages ont des marqueurs un peu plus petits : on choisit la meilleure échelle
        markers = detect_markers(gray, template, np.arange(0.90, 1.06, 0.025))
        x0, x1 = interior_x(colored, black)
        pitch, base = fit_grid(black, x0 + 40, x1 - 40)
        # Encre du texte seulement : on retire les filets horizontaux (cadres des bandeaux).
        text_ink = black.copy()
        text_ink[black[:, x0:x1].mean(1) > 0.4] = False
        lines = []
        for k in range(15):
            yc = base + pitch * k - CENTER_ABOVE_BASELINE
            y_a, y_b = int(yc - pitch / 2), int(yc + pitch / 2)
            # étendue mesurée près du centre de la ligne, pour ne pas toucher les bandeaux voisins
            band = text_ink[int(yc - 0.3 * pitch):int(yc + 0.3 * pitch), x0 + 3:x1 - 3]
            xs = np.where(band.sum(0) > 0)[0]
            left, right = (int(xs.min()) + x0 + 3, int(xs.max()) + x0 + 3) if len(xs) else (x0, x0)
            color = float(colored[y_a + 15:y_b - 15, x0 + 30:x1 - 30].mean())
            lines.append({"line": k + 1, "yc": yc, "pitch": pitch, "left": left, "right": right,
                          "color": round(color, 3), "frame_w": x1 - x0 - 6})
    # 32 couleurs : visuellement identique, ~180 Ko par page
    Image.fromarray(rgb).quantize(32, method=Image.Quantize.MEDIANCUT).save(
        os.path.join(out_dir, page_file_name(page)), optimize=True)
    return page, {"markers": markers, "lines": lines}


def build(analysis, counts):
    total = sum(counts)
    first_serial = [1]
    for c in counts[:-1]:
        first_serial.append(first_serial[-1] + c)
    problems = []
    n_markers = sum(len(a["markers"]) for a in analysis.values())
    if n_markers != total:
        problems.append(f"{n_markers} marqueurs pour {total} versets")

    cur, header_groups = 1, 0
    starts_after_header, first_box, pages = set(), {}, []
    for page in range(1, PAGE_COUNT + 1):
        a = analysis[page]
        boxes, prev_header = [], False
        for i, ln in enumerate(a["lines"]):
            yc, pitch = ln["yc"], ln["pitch"]
            lm = sorted((m for m in a["markers"] if abs(m[1] + m[3] / 2 - yc) < pitch / 2),
                        key=lambda m: -m[0])
            if page <= 2:
                is_text = not (page == 2 and i == 0)       # p.2 : basmala ; p.1 : basmala = verset 1
            elif lm:
                is_text = True
            elif ln["color"] > BANNER_COLOR_FRACTION:
                is_text = False                             # bandeau de sourate
            else:
                is_text = (ln["right"] - ln["left"]) >= FULL_LINE_RATIO * ln["frame_w"]
            if not is_text:
                if not prev_header:
                    header_groups += 1
                prev_header = True
                continue
            if prev_header:
                starts_after_header.add(cur)
            prev_header = False
            top, h = yc - pitch / 2, pitch
            x, left = ln["right"] + 4, ln["left"] - 4
            for m in lm:
                edge = m[0] - 2
                boxes.append([cur, edge, top, x - edge, h, ln["line"]])
                first_box.setdefault(cur, page)
                x, cur = edge, cur + 1
            if x - left > 12 and cur <= total:
                boxes.append([cur, left, top, x - left, h, ln["line"]])
                first_box.setdefault(cur, page)
        ayahs = {}
        for s, x, y, w, h, ln in boxes:
            x0, y0 = max(0, round(x)), max(0, round(y))
            x1, y1 = min(IMAGE_W, round(x + w)), min(IMAGE_H, round(y + h))
            ayahs.setdefault(s, []).append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0, "line": int(ln)})
        pages.append({"page": page, "image": page_file_name(page),
                      "ayahs": [{"ayah_serial": s, "bounding_boxes": ayahs[s]} for s in sorted(ayahs)]})

    if header_groups != 113:
        problems.append(f"{header_groups} groupes en-tête/basmala au lieu de 113")
    bad = [i + 1 for i, fs in enumerate(first_serial) if i > 0 and fs not in starts_after_header]
    if bad:
        problems.append(f"sourates qui ne commencent pas après un en-tête : {bad[:20]}")
    missing = [s for s in range(1, total + 1) if s not in first_box]
    if missing:
        problems.append(f"versets sans boîte : {missing[:20]}")
    surah_map = {"counts": counts, "starts": first_serial,
                 "startPages": [first_box.get(fs, 0) for fs in first_serial]}
    return pages, surah_map, header_groups, n_markers, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--counts", required=True, help="JSON : liste des 114 nombres de versets (Hafs)")
    ap.add_argument("--template", default=os.path.join(HERE, "marker_template_1441.png"))
    ap.add_argument("--out-pages", default="pages")
    ap.add_argument("--out-json", default="ayah_boxes_hafs.json")
    ap.add_argument("--surahs-out", default="hafs_surah_map.json")
    ap.add_argument("--analysis", default="analysis_1441.json", help="cache de l'étape 1")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()

    os.makedirs(a.out_pages, exist_ok=True)
    if os.path.exists(a.analysis):
        analysis = {int(k): v for k, v in json.load(open(a.analysis)).items()}
    else:
        analysis = {}
        tasks = [(a.pdf, a.out_pages, a.template, p) for p in range(1, PAGE_COUNT + 1)]
        with ProcessPoolExecutor(a.jobs) as ex:
            for i, (page, res) in enumerate(ex.map(analyse, tasks), 1):
                analysis[page] = res
                if i % 50 == 0 or i == PAGE_COUNT:
                    print(f"{i}/{PAGE_COUNT} pages")
        json.dump(analysis, open(a.analysis, "w"))

    counts = json.load(open(a.counts))
    pages, surah_map, headers, n_markers, problems = build(analysis, counts)
    with open(a.out_json, "w", encoding="utf-8") as f:
        json.dump({"mushaf": "Mushaf al-Madinah 1441 (KFGQPC, al-Mushaf al-Wasat) - Hafs an Asim",
                   "source_boxes": "marqueurs de fin de verset détectés sur les images",
                   "image": {"width": IMAGE_W, "height": IMAGE_H},
                   "total_ayahs": sum(counts), "pages": pages}, f, ensure_ascii=False, separators=(",", ":"))
    json.dump(surah_map, open(a.surahs_out, "w"))
    print(f"{n_markers} marqueurs, {sum(counts)} versets, {headers} en-têtes")
    if problems:
        print("ANOMALIES :", *problems, sep="\n  ")
        sys.exit(1)
    print(f"OK -> {a.out_json}")


if __name__ == "__main__":
    main()
