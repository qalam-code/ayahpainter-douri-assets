# AyahPainter : images du Mushaf (Hafs et Douri)

Ce dépôt héberge les images de pages téléchargées par l'application [AyahPainter](https://github.com/qalam-code/ekitabay) au premier lancement. Deux riwayat sont disponibles : **Hafs ʿan ʿĀsim** et **al-Dūrī ʿan Abī ʿAmr**. L'utilisateur choisit la sienne dans l'application, et seules les pages de cette riwaya sont téléchargées.

## Contenu de la release `v1.0.0`

| Fichier | Taille | SHA-256 |
|---|---|---|
| `hafs_pages_v1.zip` | 83 949 704 octets | `04a6104d640d2ebb0e6b640285497f27c3708666f9bd32889dd689e4980371dc` |
| `douri_pages_v1.zip` | 86 243 841 octets | `31a1c53b0ffad89a3e89032194297a18d8656851694e4f9822aeb7f126182ac5` |

- 604 images PNG, de `page_001.png` à `page_604.png`.
- Taille : 1800 × 2759 px (144 dpi), 4 niveaux de gris.
- Liens directs : `https://github.com/qalam-code/ayahpainter-douri-assets/releases/download/v1.0.0/hafs_pages_v1.zip` et `…/v1.0.0/douri_pages_v1.zip`

Les coordonnées des versets (`ayah_boxes_hafs.json`, `ayah_boxes_douri.json`) sont fournies avec l'application. Elles sont exprimées dans le repère 1800 × 2759 de ces images.

## Regénérer les images

Le dossier [`scripts/`](scripts/) contient la chaîne complète : rendu du PDF, détection des marqueurs, recalage des boîtes QR-Vision et création de l'archive. Voir [`scripts/README.md`](scripts/README.md).

## Sources

- Pages rendues depuis les PDF « Qur'an — Hafs (Hafs from Asim) — Complete Mushaf » et « Qur'an — Douri (Al-Douri from Abu Amr) — Complete Mushaf » publiés par pdf.quran.ws.
- Douri : les boîtes des versets proviennent de QR-Vision (QuranResearch.org, University of Washington Tacoma). Elles ont été recalées sur ces images.
- Hafs : les boîtes sont calculées à partir des marqueurs de fin de verset détectés sur les images (`scripts/build_boxes_from_markers.py`).
- Audio (dans l'application) : mp3quran.net. Hafs : Mishary Alafasy (lecture n° 123). Douri : Mahmoud Khalil al-Husary (lecture n° 269).

Le texte coranique appartient à ses éditeurs. Vérifiez les conditions d'utilisation des sources avant toute redistribution.

## Publier une nouvelle version

1. Créer une release `vX.Y.Z` et y joindre le nouveau zip.
2. Dans l'application, mettre à jour `lib/features/mushaf_assets/data/mushaf_assets_config.dart` : `version`, `archiveUrl`, `sha256` et `archiveSizeBytes`.
