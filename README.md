# PWA d'accueil étudiants – Unités 61 et 62 (CUSL)

Application web progressive, en fichiers statiques uniquement (HTML, CSS, JS, JSON).
Aucun serveur applicatif, aucune base de données, aucune donnée patient.

## Structure

```
index.html              page unique
manifest.webmanifest    installation sur l'écran d'accueil
sw.js                   service worker (mode hors ligne)
config.js               réglages publics (versionné)
config.local.js         réglages locaux facultatifs (NON versionné, voir config.local.example.js)
css/style.css
js/app.js               routes et rendu
js/qr.js                QR code affiché en plein écran (export SVG gardé pour l'équipe, sans bouton)
js/correction.js        bouton « Signaler une correction »
js/vendor/qrcode.js     bibliothèque qrcode-generator (Kazuhiko Arase, licence MIT)
icons/                  icônes de l'application
data/                   tout le contenu (JSON). Corriger une fiche = modifier data/ uniquement.
```

## Tester sur son ordinateur

Le service worker ne fonctionne pas en ouvrant `index.html` par double-clic. Il faut un petit serveur local :

```
python -m http.server 8000
```

Puis ouvrir `http://localhost:8000/`.

## Mettre en ligne (tout hébergeur statique)

1. Copier tous les fichiers du dossier sur l'hébergeur, en gardant l'arborescence.
2. Le site doit être servi en **HTTPS** (obligatoire pour le mode hors ligne).
3. Le numéro WhatsApp des corrections est dans `config.js` (il est donc public).
4. Dans `config.js`, mettre l'adresse publique définitive dans `urlPublique` (elle sert au QR code).
5. À chaque nouvelle version : augmenter `VERSION` dans `sw.js` (sinon les téléphones gardent l'ancienne version).
6. Ouvrir l'application et vérifier que le bouton « QR code » (en haut de chaque page) encode bien l'adresse publique.

Tous les chemins sont relatifs : l'application fonctionne à la racine d'un domaine ou dans un sous-dossier.

### GitHub Pages (phase 1)

Réglages du dépôt → Pages → « Deploy from a branch » → branche `main`, dossier `/ (root)`.

Attention :
- un site GitHub Pages est **public**, même si le dépôt est privé (sauf offre GitHub Enterprise) ;
- le numéro WhatsApp de `config.js` est visible dans le dépôt et sur le site.

### Transfert à l'informatique de Saint-Luc (phase 2)

Aucune fonction propre à GitHub n'est utilisée. Copier les fichiers sur le serveur web (Apache, Nginx, IIS…).
Vérifier que les types MIME `.webmanifest` (`application/manifest+json`), `.json` et `.svg` sont servis correctement.

## Installer sur un téléphone

La marche à suivre (iPhone, Android) est affichée dans l'app, page « Partager · Installer ». Le texte se modifie dans `data/partage.json`.

## Retirer le bouton de correction

Dans `config.js`, passer `afficherBoutonCorrection` à `false`.

## Ajouter ou corriger du contenu

- Modifier uniquement les fichiers de `data/`.
- Chaque bloc porte sa `source` (document, pages, date « vérifié le »).
- Les abréviations sont développées automatiquement à partir de `data/accueil.json` (rubrique `abreviations`).
- Si un fichier est ajouté dans `data/`, l'ajouter aussi à la liste `FICHIERS` de `sw.js`.
