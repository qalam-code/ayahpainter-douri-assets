# Publie le dépôt d'images et la release v1.0.0 sur GitHub.
# Prérequis : Git et GitHub CLI (https://cli.github.com), puis une fois : gh auth login
# Usage (PowerShell, dans ce dossier) : .\publier.ps1

$ErrorActionPreference = "Stop"
$repo = "qalam-code/ayahpainter-douri-assets"
$zip  = "release\douri_pages_v1.zip"
$sha  = "31a1c53b0ffad89a3e89032194297a18d8656851694e4f9822aeb7f126182ac5"

# 1. Vérifier l'archive avant envoi
$h = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
if ($h -ne $sha) { throw "Empreinte inattendue pour $zip : $h" }

# 2. Créer le dépôt public avec le README (le zip passe par la release, pas par git)
git init -b main
git add README.md publier.ps1 .gitignore scripts
git commit -m "Images du Mushaf Douri pour AyahPainter et scripts de génération"
gh repo create $repo --public --source . --remote origin --push `
  --description "Images des pages du Mushaf (Douri) téléchargées par AyahPainter"

# 3. Créer la release et y joindre le zip
gh release create v1.0.0 $zip --repo $repo `
  --title "Pages Douri v1" `
  --notes "604 pages PNG 1800x2759. SHA-256 : $sha"

# 4. Vérifier que le lien public répond (doit afficher 200)
$url = "https://github.com/$repo/releases/download/v1.0.0/douri_pages_v1.zip"
(Invoke-WebRequest -Uri $url -Method Head -MaximumRedirection 5).StatusCode
