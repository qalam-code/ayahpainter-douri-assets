# Scripts de génération

## Mushaf de Médine 1441 (celui de l'application)

Source : le PDF « القرآن الكريم - المصحف الوسط » du complexe du roi Fahd (640 pages ; la page n du Mushaf est la page n + 3 du PDF). Une seule commande suffit :

```bash
python build_madinah_1441.py --pdf "القرآن_الكريم_-_المصحف_الوسط.pdf" --counts hafs_counts.json \
    --out-pages ../pages --out-json ../ayah_boxes_hafs.json --surahs-out ../hafs_surah_map.json --jobs 4
python make_sober_pages.py --pages ../pages --analysis analysis_1441.json \
    --boxes ../ayah_boxes_hafs.json --out-pages ../pages_sobres --out-json ../ayah_boxes_hafs_sobre.json
python make_release.py --pages ../pages_sobres --out ../release/hafs_sobre_v2.zip
```

`make_sober_pages.py` produit la version sobre utilisée par l'application : la zone de texte seule, sur une page de 960 × 1500 px. Il transforme aussi les coordonnées des versets. `ayah_boxes_hafs_sobre.json` devient alors `assets/data/ayah_boxes_hafs.json` dans l'application.

`hafs_counts.json` est la liste des 114 nombres de versets en Hafs (7, 286, 200, …). Le script :

- extrait l'image native de chaque page (1304 × 1816 px) et l'enregistre en PNG 32 couleurs ;
- détecte les marqueurs de fin de verset avec `marker_template_1441.png`, à l'échelle la mieux adaptée à chaque page, car certaines pages ont des marqueurs environ 5 % plus petits ;
- cale une grille de 15 lignes sur chaque page et reconnaît les lignes :
  - un bandeau de sourate est très coloré ;
  - une basmala est courte et sans marqueur ;
  - pages 1 et 2 : les lignes sont lues dans le médaillon central ;
- s'arrête en erreur si l'un des contrôles échoue : 6 236 marqueurs, 113 bandeaux, chaque sourate commence après son bandeau.

L'étape la plus longue (environ 10 minutes sur 2 cœurs) est mise en cache dans `analysis_1441.json`. Supprimez ce fichier pour tout relancer.

## Anciennes sources (non utilisées par l'application)

Ces scripts servent pour les deux riwayat. Le PDF Hafs (« Qur'an — Hafs (Hafs from Asim) — Complete Mushaf », pdf.quran.ws) se traite comme le Douri, avec `build_boxes_from_markers.py` à la place de `build_boxes.py`.

Ces scripts reproduisent les images de la release et le fichier `ayah_boxes_douri.json` de l'application à partir de deux sources :

- `quran-douri-mushaf.pdf` : « Qur'an — Douri (Al-Douri from Abu Amr) — Complete Mushaf », publié par pdf.quran.ws (605 pages, dont la couverture) ;
- `AyahBoxes.csv` : les boîtes de versets de QR-Vision (QuranResearch.org).

Aucune de ces deux sources n'est incluse dans ce dépôt.

## Prérequis

- Python 3.9 ou plus récent : `pip install -r requirements.txt`
- Poppler, pour la commande `pdftoppm` :
  - Linux : `apt install poppler-utils`
  - macOS : `brew install poppler`
  - Windows : https://github.com/oschwartz10612/poppler-windows, puis ajouter `bin\` au PATH

## Utilisation

Lancer les commandes depuis le dossier `scripts/` :

```bash
# 1. Rendu des 604 pages (144 dpi) et détection des marqueurs de fin de verset (~3 min avec 4 cœurs)
python render_pages.py --pdf quran-douri-mushaf.pdf --out ../pages --markers ../markers.json --jobs 4

# 2. Douri : boîtes QR-Vision calées sur les images, avec contrôle page par page
python build_boxes.py --csv AyahBoxes.csv --pages ../pages --markers ../markers.json --out ../ayah_boxes_douri.json

# 2 bis. Hafs (pas de CSV) : boîtes calculées à partir des marqueurs seuls
#        hafs_counts.json = liste des 114 nombres de versets (7, 286, 200, …)
python build_boxes_from_markers.py --pages ../pages_hafs --markers ../markers_hafs.json \
    --counts hafs_counts.json --out ../ayah_boxes_hafs.json --surahs-out ../hafs_surah_map.json

# 3. Archive de release, avec sa taille et son SHA-256
python make_release.py --pages ../pages --out ../release/douri_pages_v1.zip

# Contrôle visuel (facultatif)
python overlay_check.py --json ../ayah_boxes_douri.json --pages ../pages --out ../verif.jpg 1 2 3 150 604
```

`build_boxes.py` s'arrête avec une erreur si le nombre de marqueurs détectés sur une page diffère du nombre de versets que le CSV termine sur cette page.

## Fichiers

| Fichier | Rôle |
|---|---|
| `common.py` | Constantes : résolution, taille des images, calibration CSV vers images, seuils |
| `render_pages.py` | PDF vers PNG en 4 niveaux de gris, et détection des marqueurs par corrélation de gabarit (OpenCV) |
| `build_boxes.py` | CSV vers JSON : transformation, recalage sur les marqueurs, rognage, contrôles |
| `build_boxes_from_markers.py` | Boîtes à partir des marqueurs seuls (Hafs). Contrôles : 6 236 marqueurs, 113 en-têtes de sourate, chaque sourate commence après son en-tête |
| `build_madinah_1441.py`, `marker_template_1441.png` | Mushaf de Médine 1441 : pages et boîtes des versets (utilisé par l'application) |
| `make_release.py` | Zip déterministe (date et droits fixes) et empreinte SHA-256 |
| `overlay_check.py` | Planche de contrôle avec les boîtes superposées |
| `calibrate.py` | Mesure de l'interligne et du cadre de texte ; `--extract-template` régénère le gabarit |
| `marker_template.png` | Gabarit du marqueur de fin de verset, découpé dans la page 3 |

## Méthode

1. **Rendu.** Chaque page du PDF est rendue à 144 dpi, soit 1800 × 2759 px, puis réduite à 4 niveaux de gris (environ 140 Ko par page).
2. **Marqueurs.** Les cercles de fin de verset sont repérés par corrélation avec `marker_template.png`, au seuil de 0,55. Sur les pages 1 et 2, l'écriture est plus petite et le gabarit est réduit à 70 %. Résultat : 6 218 marqueurs, autant que de versets dans le CSV.
3. **Calibration (pages 3 à 604).** Mesurée avec `calibrate.py` sur 16 pages :
   - interligne de 167,4 px, contre 148 dans le CSV ;
   - cadre de texte de 1523 px de large, contre 1410 ;
   - le CSV décale les pages paires de 264 px (marge de reliure), alors que le PDF n'a pas de décalage.
4. **Pages 1 et 2.** Les lignes sont centrées et de longueur variable : les boîtes sont reconstruites directement à partir des marqueurs.
5. **Nettoyage.**
   - Chaque frontière entre deux versets est placée sur le bord gauche du marqueur, qui appartient ainsi au verset qu'il termine.
   - Les boîtes sont rognées sur l'encre réelle de leur ligne.
   - Les fragments de moins de 12 px sont supprimés.

## Reproductibilité

Avec le même PDF et Poppler 24.x, les 604 PNG, le JSON et le zip sont identiques octet pour octet à ceux de la release v1.0.0 (SHA-256 du zip : `31a1c53b0ffad89a3e89032194297a18d8656851694e4f9822aeb7f126182ac5`). Une autre version de Poppler peut produire un antialiasing très légèrement différent, et donc d'autres empreintes, sans effet sur les coordonnées.
