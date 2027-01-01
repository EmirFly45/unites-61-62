/* Réglages publics de l'application. Ce fichier est versionné et publié.
   Le numéro WhatsApp ci-dessous est volontairement public (choix d'Amir, 22/12/2026). */
window.CONFIG = {
  // Passer à false pour retirer partout le bouton « Signaler une correction » (correction terminée).
  afficherBoutonCorrection: true,
  // Numéro WhatsApp pour les corrections, format international sans + ni espaces.
  // config.local.js (non versionné) peut le remplacer pour un test local.
  whatsapp: "32493657390",
  // URL publique de la PWA, utilisée pour le QR code. Vide = adresse actuelle de la page.
  urlPublique: "https://emirfly45.github.io/unites-61-62/",
  // Numéro de version affiché en bas de page et envoyé dans le message WhatsApp.
  // Le garder identique à VERSION dans sw.js (sans le « v ») à chaque mise en ligne.
  version: "0.3.15"
};
