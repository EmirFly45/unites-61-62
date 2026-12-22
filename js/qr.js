/* Génération du QR code vers l'URL de la PWA.
   Affichage plein écran pour le présenter aux étudiants.
   Export SVG gardé pour l'équipe (impression 3D), sans bouton dans l'app. Bibliothèque : qrcode-generator (MIT, js/vendor). */
(function () {
  function urlCible() {
    const c = window.CONFIG || {};
    if (c.urlPublique) return c.urlPublique;
    return location.href.split("#")[0].replace(/index\.html$/, "");
  }

  function matrice(texte) {
    const qr = qrcode(0, "M"); // version automatique, correction d'erreur M (15 %)
    qr.addData(texte, "Byte");
    qr.make();
    const n = qr.getModuleCount();
    const m = [];
    for (let r = 0; r < n; r++) { m.push([]); for (let c = 0; c < n; c++) m[r].push(qr.isDark(r, c)); }
    return m;
  }

  // SVG vectoriel : un seul chemin, marge de 4 modules (zone de silence réglementaire).
  function svg(texte) {
    const m = matrice(texte), n = m.length, marge = 4, t = n + marge * 2;
    let d = "";
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++)
      if (m[r][c]) d += "M" + (c + marge) + " " + (r + marge) + "h1v1h-1z";
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + t + " " + t +
      '" shape-rendering="crispEdges" role="img" aria-label="QR code vers ' + texte.replace(/"/g, "") + '">' +
      '<rect width="100%" height="100%" fill="#fff"/><path fill="#000" d="' + d + '"/></svg>';
  }

  function telecharger(nom, href) {
    const a = document.createElement("a");
    a.href = href; a.download = nom;
    document.body.appendChild(a); a.click(); a.remove();
  }

  window.QR = {
    urlCible: urlCible,
    svg: svg,
    // Export SVG (impression 3D) : non affiché aux étudiants, réservé à l'équipe.
    exporterSVG: function () {
      const blob = new Blob([svg(urlCible())], { type: "image/svg+xml" });
      const url = URL.createObjectURL(blob);
      telecharger("qr-unites-61-62.svg", url);
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    },
    // Affiche le QR code en plein écran pour le présenter à un étudiant.
    afficherPleinEcran: function () {
      const fond = document.createElement("div");
      fond.className = "qr-plein-ecran";
      fond.setAttribute("role", "dialog");
      fond.setAttribute("aria-modal", "true");
      fond.setAttribute("aria-label", "QR code de l'application");
      fond.innerHTML = '<p class="qr-consigne">Scanne ce QR code avec l\'appareil photo de ton téléphone pour ouvrir l\'application.</p>' +
        '<div class="qr-grand">' + svg(urlCible()) + '</div>' +
        '<button type="button" class="btn plein qr-fermer">Fermer</button>';
      function fermer() { fond.remove(); document.removeEventListener("keydown", clavier); }
      function clavier(e) { if (e.key === "Escape") fermer(); }
      fond.querySelector(".qr-fermer").addEventListener("click", fermer);
      document.addEventListener("keydown", clavier);
      document.body.appendChild(fond);
      fond.querySelector(".qr-fermer").focus();
    }
  };
})();
