# AyahPainter : images du Mushaf de Médine (Hafs)

Ce dépôt héberge les pages du Mushaf téléchargées par l'application [AyahPainter](https://github.com/qalam-code/ekitabay) au premier lancement, ainsi que les scripts qui les produisent.

## Release `v1.0.0`

| Fichier | Taille | SHA-256 | Utilisé par l'application |
|---|---|---|---|
| `hafs_sobre_v2.zip` | 50 228 353 octets | `d854c5b6d49f46a255d8f71c69ba6b368dc663a87feb23ac6b24fe9296654270` | **oui** |
| `hafs_sobre_v1.zip` | 51 470 605 octets | `b68cc3ec9f651328988dc0021b0c8196d38d8a7fbb9609fd539def7ee8ca378a` | non (avec filet vert) |
| `hafs_madinah_v1.zip` | 112 340 983 octets | `cdbb5ba288270fde4728633a8ecaae181ca37be004c3040947361d1fd8c02ac6` | non (pages complètes avec cadre) |
| `hafs_pages_v1.zip` | 83 949 704 octets | `04a6104d640d2ebb0e6b640285497f27c3708666f9bd32889dd689e4980371dc` | non (ancienne version) |
| `douri_pages_v1.zip` | 86 243 841 octets | `31a1c53b0ffad89a3e89032194297a18d8656851694e4f9822aeb7f126182ac5` | non (Douri, abandonné) |

`hafs_sobre_v2.zip` contient la **version sobre** utilisée par l'application : la zone de texte de chaque page, sans cadre ni enluminures, sur une page blanche de 960 × 1500 px, sans filet. L'écriture est le scan original, sans rééchantillonnage (`scripts/make_sober_pages.py`). Les pages 1 et 2 reprennent l'intérieur du médaillon, agrandi de 28 %. Les bandeaux de sourate et les marqueurs de verset sont conservés.

`hafs_madinah_v1.zip` contient les pages complètes du **Mushaf de Médine 1441 du complexe du roi Fahd** (« المصحف الوسط », riwaya Hafs ʿan ʿĀsim) :

- 604 pages en couleur, de `page_001.png` à `page_604.png`, avec cadre et enluminures ;
- taille : 1304 × 1816 px, l'image native du PDF sans rééchantillonnage ;
- format : PNG 32 couleurs, visuellement identique à l'original, environ 180 Ko par page.

Lien direct : `https://github.com/qalam-code/ayahpainter-douri-assets/releases/download/v1.0.0/hafs_sobre_v2.zip`

Les coordonnées des versets (`assets/data/ayah_boxes_hafs.json`) sont fournies avec l'application. Elles sont exprimées dans le repère 960 × 1500 des pages sobres.

## Méthode et contrôles

Les boîtes des versets sont calculées à partir des marqueurs de fin de verset détectés sur les images (`scripts/build_madinah_1441.py`). Résultats des contrôles :

- 6 236 marqueurs, soit le nombre de versets en Hafs ;
- 113 bandeaux de sourate (toutes les sourates sauf Al-Fatiha) ;
- chaque sourate commence juste après son bandeau ;
- les 114 sourates commencent à la page attendue du Mushaf de Médine.

## Sources

- Pages : PDF « القرآن الكريم - المصحف الوسط », édité par le complexe du roi Fahd pour l'impression du Noble Coran (Médine).
- Audio, dans l'application : mp3quran.net, récitation de Mishary Rashid Alafasy (lecture n° 123), avec le minutage verset par verset.

Le texte coranique et sa mise en page appartiennent au complexe du roi Fahd. Vérifiez ses conditions d'utilisation avant toute redistribution.

## Regénérer les images

Voir [`scripts/README.md`](scripts/README.md).
