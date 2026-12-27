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
    // Globules du sang (animation SVG) : arrêtées si l'appareil demande moins de mouvement.
    // (fixées à mi-parcours, pour qu'elles restent visibles le long du trajet).
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches && svg.pauseAnimations) {
      requestAnimationFrame(() => { svg.setCurrentTime(0.7); svg.pauseAnimations(); });
    }
    const moinsDeMouvement = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

    // Zoom progressif : data-zoom="2,3:x y l h;4:x y l h" sur le <svg> donne, pour certaines étapes, la zone du dessin
    // à agrandir. Tout le dessin est regroupé dans un calque qui se déplace ; la phrase du bas et le crédit (.fixe) restent en place.
    const vb = (svg.getAttribute("viewBox") || "0 0 100 100").split(/[ ,]+/).map(Number);
    const zooms = {};
    (svg.getAttribute("data-zoom") || "").split(";").forEach((morceau) => {
      const [e, r] = morceau.split(":");
      if (!r) return;
      const z = r.trim().split(/\s+/).map(Number);
      etapesDe(e).forEach((n) => { zooms[n] = z; });
    });
    let calque = null, zoomActuel = [1, 0, 0], tween = 0;
    if (Object.keys(zooms).length) {
      calque = document.createElementNS("http://www.w3.org/2000/svg", "g");
      calque.setAttribute("class", "calque-zoom");
      [...svg.childNodes].forEach((n, i) => {
        if (n.nodeType === 1 && (i === 0 && n.tagName.toLowerCase() === "rect" || n.classList.contains("fixe"))) return;
        calque.appendChild(n);
      });
      const fond = svg.querySelector(":scope > rect");
      svg.insertBefore(calque, fond ? fond.nextSibling : svg.firstChild);
    }
    function cibleZoom(n) {
      const z = zooms[n];
      if (!z) return [1, 0, 0];
      const [X, Y, W, H] = vb, [zx, zy, zw, zh] = z;
      const k = Math.min(W / zw, H / zh);
      return [k, X + W / 2 - k * (zx + zw / 2), Y + H / 2 - k * (zy + zh / 2)];
    }
    function appliquerZoom(z) {
      zoomActuel = z;
      calque.setAttribute("transform", "translate(" + z[1].toFixed(2) + " " + z[2].toFixed(2) + ") scale(" + z[0].toFixed(4) + ")");
    }
    function zoomer(n) {
      if (!calque) return;
      const depart = zoomActuel, arrivee = cibleZoom(n);
      cancelAnimationFrame(tween);
      if (moinsDeMouvement) { appliquerZoom(arrivee); return; }
      const t0 = performance.now(), duree = 1600;
      const pas = (t) => {
        const u = Math.min(1, (t - t0) / duree), e = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
        appliquerZoom(depart.map((v, i) => v + (arrivee[i] - v) * e));
        if (u < 1) tween = requestAnimationFrame(pas);
      };
      tween = requestAnimationFrame(pas);
    }

    const elements = [...svg.querySelectorAll("[data-e]")].map((el) => ({ el: el, etapes: etapesDe(el.getAttribute("data-e")) }));
    const total = etapes.length;
    const compteur = conteneur.querySelector(".anim-compteur");
    const texte = conteneur.querySelector(".anim-texte");
    const btnLecture = conteneur.querySelector('[data-action="lecture"]');
    let courante = 1, minuterie = null, premier = false;

    function afficher(n) {
      courante = Math.max(1, Math.min(total, n));
      svg.setAttribute("data-etape", courante);
      elements.forEach(({ el, etapes: e }) => {
        const visible = e.has(courante);
        const avant = el.style.display !== "none" && !el.classList.contains("disparait");
        // Fondu enchaîné : ce qui quitte l'étape s'efface pendant que la suite apparaît.
        if (!visible) {
          if (el.style.display === "none") return;
          if (moinsDeMouvement || !premier) { el.style.display = "none"; return; }
          if (!el.classList.contains("disparait")) {
            el.classList.remove("apparait");
            el.classList.add("disparait");
            const fin = () => { el.removeEventListener("animationend", fin); if (el.classList.contains("disparait")) { el.classList.remove("disparait"); el.style.display = "none"; } };
            el.addEventListener("animationend", fin);
            setTimeout(fin, 1200);
          }
          return;
        }
        el.classList.remove("disparait");
        el.style.display = "";
        // Relance l'apparition (fondu, tracé) quand l'élément arrive à cette étape.
        if (visible && (!avant || !e.has(courante - 1))) {
          el.classList.remove("apparait");
          void el.getBoundingClientRect();
          el.classList.add("apparait");
        }
      });
      zoomer(courante);
      premier = true;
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
      }, 7000);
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
