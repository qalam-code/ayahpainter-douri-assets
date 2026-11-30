"""Étape 3 : crée l'archive de release (sans compression : les PNG sont déjà compressés).

Affiche la taille et l'empreinte SHA-256 à reporter dans
lib/features/mushaf_assets/data/mushaf_assets_config.dart.

Exemple :
  python make_release.py --pages pages --out release/douri_pages_v1.zip
"""
import argparse
import glob
import hashlib
import os
import zipfile

import common as C


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pages", default="pages")
    ap.add_argument("--out", default="release/douri_pages_v1.zip")
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.pages, "page_*.png")))
    if len(files) != C.PAGE_COUNT:
        raise SystemExit(f"{len(files)} pages trouvées, {C.PAGE_COUNT} attendues")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_STORED) as z:
        for f in files:
            # Date et droits fixes : archive identique d'une machine à l'autre.
            info = zipfile.ZipInfo(os.path.basename(f), date_time=(2026, 11, 30, 0, 0, 0))
            info.external_attr = 0o644 << 16
            with open(f, "rb") as src:
                z.writestr(info, src.read(), compress_type=zipfile.ZIP_STORED)

    h = hashlib.sha256()
    with open(a.out, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    size = os.path.getsize(a.out)
    print(f"{a.out} : {size} octets")
    print(f"  static const String sha256 = '{h.hexdigest()}';")
    print(f"  static const int archiveSizeBytes = {size};")


if __name__ == "__main__":
    main()
