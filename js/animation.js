/* Lecteur d'animations pas à pas.
   Le dessin (SVG, dans data/pocket/animations/) marque chaque élément avec data-e="1-3" ou "2,4" :
   l'élément n'est visible qu'aux étapes indiquées. Sans data-e, il est toujours visible.
   Le texte des étapes vient du fichier JSON de la fiche. */
(function () {
  "use strict";

  function etapesDe(attr) {
    const liste = new Set();
    String(attr).split(",").forEach((morceau) => {
      const [a, b] = morceau.split("-").map((n) => parseInt(n, 10));
      if (isNaN(a)) return;
      for (let i = a; i <= (isNaN(b) ? a : b); i++) liste.add(i);
    });
    return liste;
  }

  function monter(conteneur, svgTexte, etapes, rendreTexte) {
    conteneur.innerHTML =
      '<div class="anim-scene" aria-hidden="true">' + svgTexte + "</div>" +
      '<p class="anim-compteur" aria-live="polite"></p>' +
      '<div class="anim-texte" aria-live="polite"></div>' +
      '<div class="anim-commandes">' +
      '<button type="button" class="btn" data-action="prec">◀ Avant</button>' +
      '<button type="button" class="btn plein" data-action="lecture">▶ Lecture</button>' +
      '<button type="button" class="btn" data-action="suiv">Après ▶</button>' +
      '<button type="button" class="btn noms-bouton" data-action="noms" hidden></button>' +
      "</div>";

    const svg = conteneur.querySelector("svg");
    // Flèches du sang (animation SVG) : arrêtées si l'appareil demande moins de mouvement.
    // (fixées à mi-parcours, pour qu'elles restent visibles le long du trajet).
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches && svg.pauseAnimations) {
      requestAnimationFrame(() => { svg.setCurrentTime(0.7); svg.pauseAnimations(); });
    }
    const elements = [...svg.querySelectorAll("[data-e]")].map((el) => ({ el: el, etapes: etapesDe(el.getAttribute("data-e")) }));
    const total = etapes.length;
    const compteur = conteneur.querySelector(".anim-compteur");
    const texte = conteneur.querySelector(".anim-texte");
    const btnLecture = conteneur.querySelector('[data-action="lecture"]');
    let courante = 1, minuterie = null;

    function afficher(n) {
      courante = Math.max(1, Math.min(total, n));
      svg.setAttribute("data-etape", courante);
      elements.forEach(({ el, etapes: e }) => {
        const visible = e.has(courante);
        const avant = el.style.display !== "none";
        el.style.display = visible ? "" : "none";
        // Relance l'apparition (fondu, tracé) quand l'élément arrive à cette étape.
        if (visible && (!avant || !e.has(courante - 1))) {
          el.classList.remove("apparait");
          void el.getBoundingClientRect();
          el.classList.add("apparait");
        }
      });
      compteur.textContent = "Étape " + courante + " sur " + total;
      texte.innerHTML = rendreTexte(etapes[courante - 1]);
      conteneur.querySelector('[data-action="prec"]').disabled = courante === 1;
      conteneur.querySelector('[data-action="suiv"]').disabled = courante === total;
    }

    function arreter() {
      if (minuterie) clearInterval(minuterie);
      minuterie = null;
      btnLecture.textContent = "▶ Lecture";
    }

    function lecture() {
      if (minuterie) { arreter(); return; }
      if (courante === total) afficher(1);
      btnLecture.textContent = "⏸ Pause";
      minuterie = setInterval(() => {
        if (courante >= total) { arreter(); return; }
        afficher(courante + 1);
      }, 5500);
    }

    conteneur.querySelector('[data-action="prec"]').addEventListener("click", () => { arreter(); afficher(courante - 1); });
    conteneur.querySelector('[data-action="suiv"]').addEventListener("click", () => { arreter(); afficher(courante + 1); });
    btnLecture.addEventListener("click", lecture);
    // Balayage sur téléphone : glisser à gauche = étape suivante.
    let x0 = null;
    const scene = conteneur.querySelector(".anim-scene");
    scene.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    scene.addEventListener("touchend", (e) => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 50) { arreter(); afficher(courante + (dx < 0 ? 1 : -1)); }
      x0 = null;
    });

    // Noms anatomiques : affichés par défaut, masquables pour s'auto-tester (choix gardé sur l'appareil).
    const btnNoms = conteneur.querySelector('[data-action="noms"]');
    if (svg.querySelector(".noms")) {
      let sansNoms = false;
      try { sansNoms = localStorage.getItem("u6162-noms") === "non"; } catch (e) { /* stockage indisponible */ }
      const majNoms = () => {
        scene.classList.toggle("sans-noms", sansNoms);
        btnNoms.textContent = sansNoms ? "Afficher les noms" : "Masquer les noms (s'auto-tester)";
        btnNoms.setAttribute("aria-pressed", String(!sansNoms));
      };
      btnNoms.hidden = false;
      btnNoms.addEventListener("click", () => {
        sansNoms = !sansNoms;
        try { localStorage.setItem("u6162-noms", sansNoms ? "non" : "oui"); } catch (e) { /* rien */ }
        majNoms();
      });
      majNoms();
    }

    afficher(1);
    return { arreter: arreter };
  }

  window.AnimationPasAPas = { monter: monter };
})();
