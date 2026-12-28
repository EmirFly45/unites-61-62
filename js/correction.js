/* Bouton « Signaler une correction » : ouvre WhatsApp avec un message prérempli.
   Le numéro vient de CONFIG.whatsapp, défini dans config.local.js (non versionné). */
(function () {
  const MAX_TEXTE = 700;
  let pageCourante = { titre: "", id: "" };

  function actif() {
    return !!(window.CONFIG && window.CONFIG.afficherBoutonCorrection);
  }

  function construireMessage(sectionTexte) {
    const selection = (window.getSelection && String(window.getSelection())).trim();
    let texte = (selection || sectionTexte || "").replace(/\s+/g, " ").trim();
    if (texte.length > MAX_TEXTE) texte = texte.slice(0, MAX_TEXTE) + "…";
    return [
      "Correction proposée – application unités 61 et 62",
      "Version : " + ((window.CONFIG && window.CONFIG.version) || "inconnue"),
      "Page : " + pageCourante.titre,
      "Identifiant : " + pageCourante.id,
      "URL : " + location.href,
      "Texte concerné : " + (texte || "(aucun texte sélectionné)"),
      "",
      "Ma correction : "
    ].join("\n");
  }

  function ouvrir(sectionTexte) {
    const numero = String((window.CONFIG && window.CONFIG.whatsapp) || "").replace(/\D/g, "");
    if (!numero) {
      alert("Le numéro de contact n'est pas encore configuré (fichier config.local.js).\nMerci de signaler la correction directement à l'équipe.");
      return;
    }
    const url = "https://wa.me/" + numero + "?text=" + encodeURIComponent(construireMessage(sectionTexte));
    window.open(url, "_blank", "noopener");
  }

  window.Correction = {
    actif: actif,
    // Appelé par app.js à chaque changement de page.
    definirPage: function (titre, id) {
      pageCourante = { titre: titre, id: id };
      const btn = document.getElementById("btn-correction");
      if (btn) btn.hidden = !actif();
    },
    // Petit lien « Signaler » sous une section : envoie le texte de cette section.
    lienSection: function (element) {
      if (!actif()) return null;
      const b = document.createElement("button");
      b.type = "button";
      b.className = "lien-section";
      b.textContent = "Signaler une correction sur cette section";
      b.addEventListener("click", () => ouvrir(element.innerText.replace(b.textContent, "")));
      return b;
    },
    ouvrir: ouvrir
  };

  document.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("btn-correction");
    if (btn) btn.addEventListener("click", () => {
      const main = document.getElementById("app");
      const h1 = main && main.querySelector("h1");
      ouvrir(h1 ? h1.textContent : "");
    });
  });
})();
