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
      '<div class="anim-video"><div class="anim-scene" aria-hidden="true">' + svgTexte + "</div>" +
      '<button type="button" class="anim-grand-play" aria-label="Lire l\'animation comme une vidéo">▶</button></div>' +
      '<div class="anim-barre" role="group" aria-label="Chapitres de l\'animation"></div>' +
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
    let courante = 1, premier = false;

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

    // Lecture comme une vidéo : les étapes s'enchaînent seules. Chaque étape dure le temps de ses gestes animés
    // plus le temps de lire la phrase. Pause : tout se fige (gestes et sang). Barre de progression : un chapitre par étape.
    const laScene = conteneur.querySelector(".anim-scene");
    const barre = conteneur.querySelector(".anim-barre");
    const grandPlay = conteneur.querySelector(".anim-grand-play");
    barre.innerHTML = etapes.map((_, i) => '<button type="button" class="chap" aria-label="Aller à l\'étape ' + (i + 1) + '"><i></i></button>').join("");
    const chaps = [...barre.children];
    let enLecture = false, ecoule = 0, dureeEtape = 6000, dernier = 0, boucle = 0;
    function animsScene() { return laScene.getAnimations ? laScene.getAnimations({ subtree: true }) : []; }
    function mesurer() {
      let fin = 0;
      animsScene().forEach((a) => {
        const t = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming() : null;
        if (t && isFinite(t.endTime)) fin = Math.max(fin, t.endTime);
      });
      const txt = (texte.textContent || "").length;
      dureeEtape = Math.min(16000, Math.max(fin + 1500, 3500 + txt * 45));
    }
    function majBarre() {
      chaps.forEach((c, i) => {
        const v = i + 1 < courante ? 1 : i + 1 > courante ? 0 : Math.min(1, ecoule / dureeEtape);
        c.firstChild.style.width = (v * 100).toFixed(1) + "%";
        c.classList.toggle("active", i + 1 === courante);
      });
    }
    function geler(oui) {
      animsScene().forEach((a) => { try { if (oui) a.pause(); else a.play(); } catch (e) { /* rien */ } });
      try { if (oui) svg.pauseAnimations(); else svg.unpauseAnimations(); } catch (e) { /* rien */ }
    }
    function tic(t) {
      if (!enLecture) return;
      ecoule += Math.max(0, Math.min(100, t - dernier)); dernier = t;
      if (ecoule >= dureeEtape) {
        if (courante >= total) { ecoule = dureeEtape; majBarre(); arreter(); return; }
        aller(courante + 1);
      }
      majBarre();
      boucle = requestAnimationFrame(tic);
    }
    function aller(n) {
      afficher(n); ecoule = 0; dureeEtape = 6000; majBarre();
      requestAnimationFrame(() => { mesurer(); if (!enLecture) geler(false); majBarre(); });
    }
    function arreter() {
      if (!enLecture) return;
      enLecture = false; cancelAnimationFrame(boucle);
      geler(true);
      btnLecture.textContent = "▶ Lecture"; grandPlay.hidden = false;
    }
    function lecture() {
      if (enLecture) { arreter(); return; }
      if (courante === total && ecoule >= dureeEtape) aller(1);
      enLecture = true; grandPlay.hidden = true;
      btnLecture.textContent = "⏸ Pause";
      geler(false);
      dernier = performance.now(); boucle = requestAnimationFrame(tic);
    }
    grandPlay.addEventListener("click", lecture);
    laScene.addEventListener("click", () => { if (enLecture) arreter(); });
    chaps.forEach((c, i) => c.addEventListener("click", () => aller(i + 1)));

    conteneur.querySelector('[data-action="prec"]').addEventListener("click", () => aller(courante - 1));
    conteneur.querySelector('[data-action="suiv"]').addEventListener("click", () => aller(courante + 1));
    btnLecture.addEventListener("click", lecture);
    // Balayage sur téléphone : glisser à gauche = étape suivante.
    let x0 = null;
    const scene = conteneur.querySelector(".anim-scene");
    scene.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    scene.addEventListener("touchend", (e) => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 50) aller(courante + (dx < 0 ? 1 : -1));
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

    aller(1);
    return { arreter: arreter };
  }

  window.AnimationPasAPas = { monter: monter };
})();
