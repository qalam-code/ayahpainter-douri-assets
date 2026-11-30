"""Mesure du cadre de texte des images rendues (valeurs reportées dans common.py).

Pour chaque page donnée (pages de 15 lignes), cherche l'interligne et la position
de la première ligne qui maximisent l'encre, puis les bords gauche et droit du texte.
Avec --extract-template, régénère aussi marker_template.png (marqueur ⑤ de la page 3).

Exemple :
  python calibrate.py --pages pages 3 4 10 11 150 151 350 351
"""
import argparse
import os

import cv2
import numpy as np

import common as C

HERE = os.path.dirname(os.path.abspath(__file__))


def measure(path):
    a = cv2.imread(path, 0) < 128
    rows = a.sum(1).astype(float)
    best = None
    for pitch in np.arange(165, 170.01, 0.1):
        for y0 in range(100, 300):
            idx = (y0 + pitch * np.arange(15)).astype(int)
            score = rows[idx].sum()
            if best is None or score > best[0]:
                best = (score, pitch, y0)
    _, pitch, y0 = best
    lefts, rights = [], []
    for k in range(15):
        c = int(y0 + pitch * k)
        xs = np.where(a[c - 20:c + 20].any(0))[0]
        if len(xs):
            lefts.append(xs.min())
            rights.append(xs.max())
    return pitch, y0, int(np.median(lefts)), int(np.median(rights))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", default="pages")
    ap.add_argument("--extract-template", action="store_true")
    ap.add_argument("page", type=int, nargs="+")
    a = ap.parse_args()

    res = []
    for p in a.page:
        pitch, y0, left, right = measure(os.path.join(a.pages, C.page_file_name(p)))
        res.append((pitch, y0, left, right))
        print(f"page {p:3d} : interligne {pitch:.1f}  centre ligne 1 {y0}  gauche {left}  droite {right}")
    m = np.median(np.array(res), axis=0)
    print(f"\nIMG_LINE_PITCH = {m[0]:.1f}\nIMG_FIRST_LINE_CENTER = {m[1]:.0f}"
          f"\nIMG_FRAME_LEFT = {m[2]:.0f}\nIMG_FRAME_WIDTH = {m[3] - m[2]:.0f}")

    if a.extract_template:
        g = cv2.imread(os.path.join(a.pages, C.page_file_name(3)), 0)
        sub = g[340:460, 1280:1372]
        ys, xs = np.where(sub < 128)
        tpl = sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        cv2.imwrite(os.path.join(HERE, "marker_template.png"), tpl)
        print("marker_template.png régénéré", tpl.shape)


if __name__ == "__main__":
    main()
