# AyahPainter : images du Mushaf (riwaya al-Douri ʿan Abi ʿAmr)

Ce dépôt héberge les images de pages téléchargées par l'application [AyahPainter](https://github.com/qalam-code/ekitabay) au premier lancement.

## Contenu de la release `v1.0.0`

| Fichier | Taille | SHA-256 |
|---|---|---|
| `douri_pages_v1.zip` | 86 243 841 octets | `31a1c53b0ffad89a3e89032194297a18d8656851694e4f9822aeb7f126182ac5` |

- 604 images PNG, de `page_001.png` à `page_604.png`.
- Taille : 1800 × 2759 px (144 dpi), 4 niveaux de gris.
- Lien de téléchargement direct : `https://github.com/qalam-code/ayahpainter-douri-assets/releases/download/v1.0.0/douri_pages_v1.zip`

Les coordonnées des versets (`ayah_boxes_douri.json`) sont fournies avec l'application. Elles sont exprimées dans le repère 1800 × 2759 de ces images.

## Regénérer les images

Le dossier [`scripts/`](scripts/) contient la chaîne complète : rendu du PDF, détection des marqueurs, recalage des boîtes QR-Vision et création de l'archive. Voir [`scripts/README.md`](scripts/README.md).

## Sources

- Pages rendues depuis le PDF « Qur'an — Douri (Al-Douri from Abu Amr) — Complete Mushaf » publié par pdf.quran.ws. Ce PDF reprend le Mushaf al-Madinah du complexe du roi Fahd.
- Les boîtes des versets proviennent de QR-Vision (QuranResearch.org, University of Washington Tacoma). Elles ont été recalées sur ces images.

Le texte coranique appartient à ses éditeurs. Vérifiez les conditions d'utilisation des sources avant toute redistribution.

## Publier une nouvelle version

1. Créer une release `vX.Y.Z` et y joindre le nouveau zip.
2. Dans l'application, mettre à jour `lib/features/mushaf_assets/data/mushaf_assets_config.dart` : `version`, `archiveUrl`, `sha256` et `archiveSizeBytes`.
