"""Contrôle visuel : dessine les boîtes du JSON sur quelques pages.

Exemple :
  python overlay_check.py --json ayah_boxes_douri.json --pages pages --out verif.jpg 1 2 3 150 604
"""
import argparse
import json
import os

from PIL import Image, ImageDraw

COLORS = [(255, 0, 0, 70), (0, 120, 255, 70), (0, 180, 0, 70), (255, 150, 0, 70)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="ayah_boxes_douri.json")
    ap.add_argument("--pages", default="pages")
    ap.add_argument("--out", default="verification.jpg")
    ap.add_argument("page", type=int, nargs="+")
    a = ap.parse_args()

    data = json.load(open(a.json, encoding="utf-8"))
    tiles = []
    for p in a.page:
        pg = data["pages"][p - 1]
        im = Image.open(os.path.join(a.pages, pg["image"])).convert("RGBA")
        ov = Image.new("RGBA", im.size)
        d = ImageDraw.Draw(ov)
        for ayah in pg["ayahs"]:
            for b in ayah["bounding_boxes"]:
                d.rectangle([b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]],
                            fill=COLORS[ayah["ayah_serial"] % 4], outline=(0, 0, 0, 150))
        tiles.append(Image.alpha_composite(im, ov).convert("RGB").resize((600, 920)))
    sheet = Image.new("RGB", (600 * len(tiles), 920), "white")
    for i, t in enumerate(tiles):
        sheet.paste(t, (600 * i, 0))
    sheet.save(a.out)
    print(f"-> {a.out}")


if __name__ == "__main__":
    main()
