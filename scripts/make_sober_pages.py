"""Version sobre des pages : la zone de texte seule, sans cadre, enluminures ni filet.

À partir des sorties de build_madinah_1441.py (pages, analyse, boîtes) :
  - pages 3 à 604 : recadrage de la zone de texte, des 15 lignes jusqu'aux filets
    du cadre, sans rééchantillonnage, posé sur une page blanche de taille fixe ;
  - pages 1 et 2 : intérieur du médaillon seulement (l'enluminure autour est
    effacée), agrandi pour que l'écriture ait la même taille que sur les autres pages ;
  - coordonnées des versets transformées dans ce nouveau repère.

Les bandeaux de sourate et les marqueurs de verset sont conservés : ils font
partie de la zone de texte.

Exemple :
  python make_sober_pages.py --pages ../pages --analysis analysis_1441.json \\
      --boxes ../ayah_boxes_hafs.json --out-pages ../pages_sobres --out-json ../ayah_boxes_hafs_sobre.json
"""
import argparse
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import build_madinah_1441 as B

OUT_W, OUT_H = 960, 1500        # taille fixe des pages sobres
CROP_W, CROP_H = 904, 1440      # zone de texte recadrée (pages 3 à 604)
FIRST_PAGES_SCALE = 1.28        # pages 1-2 : écriture ~22 % plus petite dans le médaillon
BORDER = (0, 100, 55)           # filet vert
BORDER_INSET, BORDER_WIDTH = 8, 3


def frame_page(img, border=False):
    """Pose la zone de texte au centre d'une page blanche (sans filet par défaut)."""
    canvas = Image.new("RGB", (OUT_W, OUT_H), "white")
    canvas.paste(img, ((OUT_W - img.width) // 2, (OUT_H - img.height) // 2))
    if border:
        ImageDraw.Draw(canvas).rectangle(
            [BORDER_INSET, BORDER_INSET, OUT_W - 1 - BORDER_INSET, OUT_H - 1 - BORDER_INSET],
            outline=BORDER, width=BORDER_WIDTH)
    return canvas


def text_page(rgb, lines):
    """Pages 3-604 : renvoie l'image sobre et la transformation (dx, dy, échelle)."""
    black, colored = B.masks(np.array(rgb))
    x0, _ = B.interior_x(colored, black)
    pitch = lines[0]["pitch"]
    top_text = lines[0]["yc"] - pitch / 2
    height_text = 15 * pitch
    left = x0 + 3
    top = int(round(top_text - (CROP_H - height_text) / 2))
    crop = np.array(rgb.crop((left, top, left + CROP_W, top + CROP_H)))
    # marges hors des 15 lignes : on efface les filets du cadre qui dépassent
    first_row = int(top_text - top) - 8
    last_row = int(top_text + height_text - top) + 6
    crop[:max(0, first_row)] = 255
    crop[last_row:] = 255
    # filets horizontaux du cadre juste au-dessus de la 1re ligne ou sous la 15e :
    # rangées presque entièrement sombres, effacées avec leurs voisines
    dark = (crop.max(2) < 128).mean(1)
    y_first = lines[0]["yc"] - top
    y_last = lines[-1]["yc"] - top
    for r in np.where(dark > 0.6)[0]:
        if r > y_last + 0.35 * pitch or r < y_first - 0.5 * pitch:
            crop[max(0, r - 2):r + 3] = 255
    crop = Image.fromarray(crop)
    dx = (OUT_W - CROP_W) // 2 - left
    dy = (OUT_H - CROP_H) // 2 - top
    return frame_page(crop), (dx, dy, 1.0)


def medallion_page(rgb, lines):
    """Pages 1-2 : intérieur du médaillon, enluminure effacée, agrandi."""
    arr = np.array(rgb)
    gray = np.array(rgb.convert("L"))
    white = gray > 235
    lab, n = ndimage.label(white)
    sizes = ndimage.sum(white, lab, range(1, n + 1))
    slices = ndimage.find_objects(lab)
    region = None
    for idx in np.argsort(sizes)[::-1]:
        ys, xs = slices[idx]
        if ys.start > 0 and xs.start > 0 and ys.stop < B.IMAGE_H and xs.stop < B.IMAGE_W \
                and xs.start < B.IMAGE_W // 2 < xs.stop:
            region = ndimage.binary_fill_holes(lab == idx + 1)
            break
    # on resserre un peu la zone pour effacer aussi le contour du médaillon
    region = ndimage.binary_erosion(region, iterations=6)
    arr[~region] = 255                       # tout ce qui est hors du médaillon devient blanc
    pitch = lines[0]["pitch"]
    left = min(l["left"] for l in lines) - 20
    right = max(l["right"] for l in lines) + 20
    top = int(lines[0]["yc"] - pitch / 2) - 10
    bottom = int(lines[-1]["yc"] + pitch / 2) + 10
    crop = Image.fromarray(arr).crop((left, top, right, bottom))
    s = FIRST_PAGES_SCALE
    crop = crop.resize((round(crop.width * s), round(crop.height * s)), Image.LANCZOS)
    ox = (OUT_W - crop.width) // 2
    oy = (OUT_H - crop.height) // 2
    # x' = (x - left) * s + ox
    return frame_page(crop), (ox - left * s, oy - top * s, s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pages", default="pages")
    ap.add_argument("--analysis", default="analysis_1441.json")
    ap.add_argument("--boxes", default="ayah_boxes_hafs.json")
    ap.add_argument("--out-pages", default="pages_sobres")
    ap.add_argument("--out-json", default="ayah_boxes_hafs_sobre.json")
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--last", type=int, default=B.PAGE_COUNT)
    a = ap.parse_args()

    analysis = {int(k): v for k, v in json.load(open(a.analysis)).items()}
    data = json.load(open(a.boxes, encoding="utf-8"))
    os.makedirs(a.out_pages, exist_ok=True)

    transforms_path = a.out_json + ".transforms.json"
    transforms = json.load(open(transforms_path)) if os.path.exists(transforms_path) else {}
    for page in range(a.first, a.last + 1):
        rgb = Image.open(os.path.join(a.pages, B.page_file_name(page))).convert("RGB")
        lines = analysis[page]["lines"]
        img, t = medallion_page(rgb, lines) if page <= 2 else text_page(rgb, lines)
        img.quantize(32, method=Image.Quantize.MEDIANCUT).save(
            os.path.join(a.out_pages, B.page_file_name(page)), optimize=True)
        transforms[str(page)] = t
        if page % 100 == 0:
            print(f"{page} pages")
    json.dump(transforms, open(transforms_path, "w"))

    if len(transforms) == B.PAGE_COUNT:
        for pg in data["pages"]:
            dx, dy, s = transforms[str(pg["page"])]
            for ayah in pg["ayahs"]:
                for b in ayah["bounding_boxes"]:
                    x0 = max(0, round(b["x"] * s + dx)); y0 = max(0, round(b["y"] * s + dy))
                    x1 = min(OUT_W, round((b["x"] + b["w"]) * s + dx)); y1 = min(OUT_H, round((b["y"] + b["h"]) * s + dy))
                    b.update({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
        data["image"] = {"width": OUT_W, "height": OUT_H}
        data["mushaf"] += " - version sobre (zone de texte, sans cadre)"
        with open(a.out_json, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        print(f"OK -> {a.out_json}")


if __name__ == "__main__":
    main()
