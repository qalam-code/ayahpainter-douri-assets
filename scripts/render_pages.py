"""Étape 1 : rend chaque page du PDF en PNG et détecte les marqueurs de fin de verset.

Sorties :
  <out>/page_001.png … page_604.png   1800 × 2759 px, 4 niveaux de gris
  <markers>                           JSON {page: [[x, y, w, h, score], …]}

Exemple :
  python render_pages.py --pdf quran-douri-mushaf.pdf --out pages --markers markers.json --jobs 4
"""
import argparse
import json
import os
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image

import common as C

HERE = os.path.dirname(os.path.abspath(__file__))


def detect_markers(gray: np.ndarray, template: np.ndarray, scale: float):
    t = cv2.resize(template, None, fx=scale, fy=scale) if scale != 1 else template
    res = cv2.matchTemplate(gray, t, cv2.TM_CCOEFF_NORMED)
    th, tw = t.shape
    found = []
    while True:
        y, x = np.unravel_index(res.argmax(), res.shape)
        score = float(res[y, x])
        if score < C.MARKER_THRESHOLD:
            break
        found.append([int(x), int(y), int(tw), int(th), round(score, 3)])
        # Masque autour du marqueur trouvé pour chercher le suivant.
        res[max(0, y - th):y + th, max(0, x - tw):x + tw] = -1
    return found


def quantize4(gray: np.ndarray) -> Image.Image:
    """4 niveaux de gris : antialiasing conservé, environ 140 Ko par page."""
    lut = [[0, 85, 170, 255][min(3, (v + 42) // 85)] for v in range(256)]
    return Image.fromarray(gray).point(lut).quantize(4)


def process(args):
    pdf, out_dir, template_path, page = args
    template = cv2.imread(template_path, 0)
    with tempfile.TemporaryDirectory() as tmp:
        base = os.path.join(tmp, "p")
        subprocess.run(
            ["pdftoppm", "-f", str(page + C.PDF_PAGE_OFFSET), "-l", str(page + C.PDF_PAGE_OFFSET),
             "-gray", "-r", str(C.DPI), "-singlefile", pdf, base],
            check=True,
        )
        gray = cv2.imread(base + ".pgm", 0)
    if gray.shape != (C.IMAGE_HEIGHT, C.IMAGE_WIDTH):
        raise SystemExit(f"page {page}: taille {gray.shape[::-1]} inattendue")
    scale = C.MARKER_SCALE_P12 if page <= 2 else 1.0
    markers = detect_markers(gray, template, scale)
    quantize4(gray).save(os.path.join(out_dir, C.page_file_name(page)), optimize=True)
    return page, markers


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", default="pages")
    ap.add_argument("--markers", default="markers.json")
    ap.add_argument("--template", default=os.path.join(HERE, "marker_template.png"))
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--last", type=int, default=C.PAGE_COUNT)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    tasks = [(a.pdf, a.out, a.template, p) for p in range(a.first, a.last + 1)]
    result = {}
    if os.path.exists(a.markers):
        result = json.load(open(a.markers))
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, (page, markers) in enumerate(ex.map(process, tasks), 1):
            result[str(page)] = markers
            if i % 25 == 0 or i == len(tasks):
                print(f"{i}/{len(tasks)} pages")
    json.dump(result, open(a.markers, "w"))
    total = sum(len(v) for v in result.values())
    print(f"{len(result)} pages, {total} marqueurs détectés -> {a.markers}")


if __name__ == "__main__":
    main()
