"""Paramètres partagés par les scripts de génération des pages Douri.

Les constantes de calibration ont été mesurées avec calibrate.py sur le PDF
« Qur'an — Douri (Al-Douri from Abu Amr) — Complete Mushaf » (pdf.quran.ws),
rendu à 144 dpi.
"""

DPI = 144
IMAGE_WIDTH = 1800
IMAGE_HEIGHT = 2759
PAGE_COUNT = 604
# Page 1 du PDF = couverture : page n du Mushaf = page n + 1 du PDF.
PDF_PAGE_OFFSET = 1

# --- Repère de AyahBoxes.csv (QR-Vision), pages 3 à 604 ---
CSV_LINE_TOP = 411        # haut de la ligne 1
CSV_LINE_PITCH = 148      # hauteur d'une ligne
CSV_FRAME_LEFT_ODD = 226  # bord gauche du texte, pages impaires
CSV_FRAME_LEFT_EVEN = 490 # bord gauche du texte, pages paires
CSV_FRAME_WIDTH = 1410

# --- Repère des images rendues (mesuré par calibrate.py) ---
IMG_FRAME_LEFT = 125
IMG_FRAME_WIDTH = 1523
IMG_LINE_PITCH = 167.4
IMG_FIRST_LINE_CENTER = 240

SX = IMG_FRAME_WIDTH / CSV_FRAME_WIDTH
SY = IMG_LINE_PITCH / CSV_LINE_PITCH
OY = IMG_FIRST_LINE_CENTER - (CSV_LINE_TOP + CSV_LINE_PITCH / 2) * SY

# --- Détection des marqueurs de fin de verset ---
MARKER_THRESHOLD = 0.55   # score minimal (TM_CCOEFF_NORMED)
MARKER_SCALE_P12 = 0.7    # pages 1 et 2 : écriture plus petite
SLIVER_MIN_WIDTH = 12     # boîtes plus étroites supprimées (px image)


def page_file_name(page: int) -> str:
    return f"page_{page:03d}.png"
