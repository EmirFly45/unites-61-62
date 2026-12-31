/* Application : routes, chargement des données (data/), rendu des pages.
   Règle : aucun contenu médical ou organisationnel ici. Tout le contenu vit dans data/. */
(function () {
  "use strict";

  const main = document.getElementById("app");
  const cacheDonnees = {};
  let dictionnaire = []; // [{forme, sigle, sens}] pour développer les abréviations
  let abrevUtilisees = new Map();

  /* ---------- Outils ---------- */
  function charger(chemin) {
    if (!cacheDonnees[chemin]) {
      cacheDonnees[chemin] = fetch(chemin).then((r) => {
        if (!r.ok) throw new Error(chemin + " : " + r.status);
        return r.json();
      });
    }
    return cacheDonnees[chemin];
  }

  function echapper(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function echapperRegex(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

  // Développe chaque abréviation connue : « FA » devient « FA (fibrillation auriculaire) ».
  let regexAbrev = null;
  function preparerDictionnaire(abreviations) {
    dictionnaire = [];
    abreviations.forEach((a) => {
      (a.formes || [a.sigle]).forEach((f) => { dictionnaire.push({ forme: f, sigle: a.sigle, sens: a.sens || "sens à compléter" }); });
    });
    dictionnaire.sort((x, y) => y.forme.length - x.forme.length);
    if (!dictionnaire.length) return;
    const motif = dictionnaire.map((d) => echapperRegex(d.forme)).join("|");
    regexAbrev = new RegExp("(?<![\\p{L}\\p{N}])(" + motif + ")(?![\\p{L}\\p{N}])(?!\\s*\\()", "gu");
  }

  // t() : texte brut -> HTML sûr, avec abréviations développées et enregistrées pour l'encadré.
  function t(texte) {
    const html = echapper(texte);
    if (!regexAbrev) return html;
    return html.replace(regexAbrev, (m) => {
      const d = dictionnaire.find((x) => x.forme === m);
      if (!d) return m;
      abrevUtilisees.set(d.forme, d.sens);
      return m + " (" + echapper(d.sens) + ")";
    });
  }

  function encadreAbreviations() {
    if (!abrevUtilisees.size) return "";
    const lignes = [...abrevUtilisees.entries()].sort((a, b) => a[0].localeCompare(b[0], "fr"))
      .map(([f, s]) => "<dt>" + echapper(f) + "</dt><dd>" + echapper(s) + "</dd>").join("");
    return '<aside class="encadre-abrev"><h2>Abréviations</h2><dl class="abrev">' + lignes + "</dl></aside>";
  }

  function source(src) {
    if (!src) return "";
    return '<p class="source">Source : ' + echapper(src.document || "") +
      (src.pages ? ", p. " + echapper(src.pages) : "") +
      (src.verifieLe ? " · vérifié le " + echapper(src.verifieLe) : " · vérification à faire") + "</p>";
  }

  function alertes(liste) {
    return (liste || []).map((a) => '<div class="alerte"><strong>À valider :</strong> ' + t(a) + "</div>").join("");
  }

  // Références scientifiques citées par une fiche
  function references(items) {
    if (!items || !items.length) return "";
    return '<details class="references"><summary>Références scientifiques</summary><ol>' +
      items.map((r) => "<li>" + echapper(r) + "</li>").join("") + "</ol></details>";
  }

  function liste(items) {
    return '<ul class="liste">' + items.map((i) => "<li>" + t(i) + "</li>").join("") + "</ul>";
  }

  // Ajoute un lien « Signaler » sous chaque carte.
  function ajouterLiensCorrection() {
    main.querySelectorAll(".carte").forEach((c) => {
      const l = window.Correction && window.Correction.lienSection(c);
      if (l) c.appendChild(l);
    });
  }

  function afficher(titre, id, html) {
    document.title = titre + " – Unités 61 et 62";
    main.innerHTML = html + encadreAbreviations();
    ajouterLiensCorrection();
    if (window.Correction) window.Correction.definirPage(titre, id);
    main.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }

  /* ---------- Partage d'une explication seule ----------
     Le lien partagé ouvre directement la fiche, en « vue seule » (?vue=seule) : sans les onglets ni le reste de l'app,
     avec un lien pour ouvrir l'application complète. */
  const vueSeule = new URLSearchParams(location.search).get("vue") === "seule";
  if (vueSeule) {
    document.documentElement.classList.add("vue-seule");
    // Le logo ramène à l'application complète (sans « vue seule »).
    const logo = document.querySelector(".topbar a[href='#/']");
    if (logo) logo.setAttribute("href", location.pathname);
  }
  function lienPartage(chemin) {
    return window.QR.urlCible().split("?")[0] + "?vue=seule#/" + chemin;
  }
  function boutonPartage(texte) {
    return '<div class="partage"><button type="button" class="btn plein bouton-partage">' + echapper(texte) + '</button>' +
      '<p class="petit message-partage" aria-live="polite"></p></div>';
  }
  function brancherPartage(zone, donnees) {
    zone.querySelectorAll(".bouton-partage").forEach((b) => b.addEventListener("click", async () => {
      const d = donnees(), url = lienPartage(d.chemin), msg = b.parentNode.querySelector(".message-partage");
      try {
        if (navigator.share) { await navigator.share({ title: d.titre, text: d.texte, url: url }); return; }
        await navigator.clipboard.writeText(url);
        msg.textContent = "Lien copié, colle-le dans WhatsApp ou un mail : " + url;
      } catch (e) {
        if (e && e.name === "AbortError") return;
        msg.textContent = "Lien à copier : " + url;
      }
    }));
  }
  function bandeauVueSeule() {
    return vueSeule ? '<p class="bandeau-seule">Explication partagée depuis l\'app des unités 61 et 62 (Cliniques universitaires Saint-Luc). ' +
      '<a href="' + echapper(window.QR.urlCible().split("?")[0]) + '">Ouvrir toute l\'application</a></p>' : "";
  }

  /* ---------- Pages ---------- */
  const pages = {};

  pages[""] = async function () {
    const a = await charger("data/accueil.json");
    const tuiles = [
      ["#/accueil", "Accueil", "Horaires, journée type, contacts"],
      ["#/operations", "Opérations", "Cardiaques, vasculaires, pulmonaires : animations pas à pas"],
      ["#/abreviations", "Abréviations", "Recherche rapide"],
      ["#/ares", "Repères ARES", "Compétences et critères essentiels"],
      ["#/plans", "Plans 61 et 62", "Se repérer dans les unités 61 et 62"],
      ["#/pocket", "Pocket book", "Opérations, rythmes, médicaments"],
      ["#/qcm", "QCM", "S'auto-tester"],
      ["#/qr", "Partager et installer", "QR code, lien, écran d'accueil"]
    ];
    afficher("Menu", "menu",
      "<h1>Bienvenue dans les unités 61 et 62</h1>" +
      '<p>' + t(a.bienvenue) + "</p>" +
      '<div class="menu">' + tuiles.map((x) => '<a href="' + x[0] + '"><strong>' + x[1] + "</strong><span>" + x[2] + "</span></a>").join("") + "</div>");
  };

  pages["accueil"] = async function () {
    const a = await charger("data/accueil.json");
    let h = "<h1>Accueil dans les unités 61 et 62</h1>";

    h += '<section class="carte" id="horaires"><h2>Horaires</h2><p>' + t(a.horaires.consigne) + "</p><table>" +
      a.horaires.plages.map((p) => "<tr><th>" + t(p.nom) + "</th><td>" + t(p.debut + " – " + p.fin) + "</td></tr>").join("") +
      "</table><p>" + t(a.horaires.pauseEtudiants) + "</p>" + alertes(a.horaires.aValider) + source(a.horaires.source) + "</section>";

    a.journees.forEach((j) => {
      h += '<section class="carte" id="' + echapper(j.id) + '"><h2>' + t(j.titre) + "</h2>";
      j.shifts.forEach((s) => {
        h += "<h3>" + t(s.nom) + "</h3><table>" +
          s.etapes.map((e) => "<tr><th>" + t(e.heure || "") + "</th><td>" + t(e.texte) + "</td></tr>").join("") + "</table>";
      });
      h += alertes(j.aValider) + source(j.source) + "</section>";
    });

    h += '<section class="carte" id="objectifs"><h2>' + t(a.objectifsUnite.titre) + "</h2>" + liste(a.objectifsUnite.items) +
      "<h3>" + t(a.attentes.titre) + "</h3>" + liste(a.attentes.items) + source(a.objectifsUnite.source) + "</section>";

    h += '<section class="carte" id="techniques"><h2>' + t(a.techniques.titre) + "</h2>" + liste(a.techniques.items) +
      alertes(a.techniques.aValider) + source(a.techniques.source) + "</section>";

    h += '<section class="carte" id="contacts"><h2>Contacts utiles</h2><table>' +
      a.contacts.map((c) => "<tr><th>" + t(c.role) + "</th><td>" +
        (c.tel ? '<a href="tel:' + echapper(c.tel.replace(/[^\d+]/g, "")) + '">' + echapper(c.tel) + "</a>" : "") +
        (c.email ? '<a href="mailto:' + echapper(c.email) + '">' + echapper(c.email) + "</a>" : "") +
        (c.texte ? t(c.texte) : "") +
        (c.statut ? ' <span class="statut">' + echapper(c.statut) + "</span>" : "") + "</td></tr>").join("") +
      "</table>" + source(a.contactsSource) + "</section>";

    afficher("Accueil", "accueil", h);
  };

  pages["abreviations"] = async function () {
    const a = await charger("data/accueil.json");
    const groupes = a.abreviations;
    function rendu(filtre) {
      const f = (filtre || "").trim().toLowerCase();
      return groupes.map((g) => {
        const items = g.items.filter((i) => !f || i.sigle.toLowerCase().includes(f) || (i.sens || "").toLowerCase().includes(f));
        if (!items.length) return "";
        return '<section class="carte"><h2>' + echapper(g.groupe) + '</h2><dl class="abrev">' +
          items.map((i) => "<dt>" + echapper(i.sigle) + "</dt><dd>" + (i.sens ? echapper(i.sens) : "<em>à compléter</em>") +
            (i.statut ? ' <span class="statut">' + echapper(i.statut) + "</span>" : "") + "</dd>").join("") + "</dl></section>";
      }).join("") || "<p>Aucune abréviation trouvée.</p>";
    }
    afficher("Abréviations", "abreviations",
      "<h1>Abréviations</h1>" +
      '<label for="recherche-abrev" class="source">Rechercher un sigle ou un mot</label>' +
      '<input id="recherche-abrev" type="search" placeholder="Exemple : FA, drain, valve…" autocomplete="off">' +
      '<div id="resultats-abrev">' + rendu("") + "</div>" + source(a.abreviationsSource));
    const champ = document.getElementById("recherche-abrev");
    champ.addEventListener("input", () => {
      document.getElementById("resultats-abrev").innerHTML = rendu(champ.value);
      ajouterLiensCorrection();
    });
  };

  pages["ares"] = async function () {
    const d = await charger("data/ares.json");
    let h = "<h1>Repères ARES</h1><p>" + t(d.introduction) + "</p>";
    d.competences.forEach((c) => {
      h += '<section class="carte" id="competence-' + c.numero + '"><h2>Compétence ' + c.numero + " – " + t(c.titre) + '</h2><ul class="liste">' +
        c.criteres.map((k) => '<li class="' + (k.essentiel ? "essentiel" : "") + '">' + t(k.texte) + "</li>").join("") + "</ul></section>";
    });
    h += source(d.source);
    afficher("Repères ARES", "ares", h);
  };

  pages["plans"] = async function (param) {
    const unite = param === "62" ? "62" : "61";
    const p = await charger("data/plans/u" + unite + ".json");
    let h = "<h1>Plans des unités 61 et 62</h1>" +
      '<section class="carte" id="schema-etage"><h2>Schéma des unités 61 et 62 <span class="statut">à confirmer</span></h2>' +
      "<p>Fais glisser le schéma vers la gauche ou la droite pour voir tout l'étage.</p>" +
      '<div class="plan-defile"><img src="data/plans/etage6.svg" alt="Schéma des unités 61 et 62, jusqu\'aux ascenseurs" class="plan-svg"></div>' +
      source({ document: "Plan 006, 6e étage Cliniques (CUSL, 2019), schéma simplifié", pages: "1", verifieLe: "" }) + "</section>" +
      '<div class="selecteur" role="group" aria-label="Choisir l\'unité">' +
      '<a class="btn ' + (unite === "61" ? "plein" : "") + '" href="#/plans/61">Unité 61</a>' +
      '<a class="btn ' + (unite === "62" ? "plein" : "") + '" href="#/plans/62">Unité 62</a></div>';
    h += '<section class="carte"><h2>' + t(p.titre) + ' <span class="statut">' + echapper(p.statut) + "</span></h2>" +
      "<p>" + t(p.note) + "</p>";
    if (p.chambres && p.chambres.length) {
      h += "<h3>Chambres</h3><p>" + p.chambres.map((c) => "<strong>" + echapper(c.chambre) + "</strong>").join(" · ") + "</p>";
    }
    if (p.reperes && p.reperes.length) {
      h += '<ul class="liste">' + p.reperes.map((r) => "<li><strong>" + t(r.nom) + "</strong> : " + t(r.explication) +
        ' <span class="statut">' + echapper(r.statut || "à confirmer sur place") + "</span></li>").join("") + "</ul>";
    } else {
      h += '<div class="alerte">Les repères cliquables (chambres, toilettes, utilités, pharmacie, poste de soins) seront ajoutés après identification sur le plan.</div>';
    }
    h += source(p.source) + "</section>";
    afficher("Plan unité " + unite, "plans/u" + unite, h);
  };

  pages["pocket"] = async function (param, sousParam) {
    if (param === "traitements") return pageTraitements();
    if (param === "rythmes") return pageRythmes(sousParam);
    if (param === "interventions") return sousParam ? pageIntervention(sousParam) : pageInterventions();
    const d = await charger("data/pocket/index.json");
    afficher("Pocket book", "pocket",
      "<h1>Pocket book</h1><p>" + t(d.introduction) + "</p>" +
      d.themes.map((th) => '<section class="carte"><h2>' + (th.lien ? '<a href="' + echapper(th.lien) + '">' + t(th.titre) + "</a>" : t(th.titre)) +
        ' <span class="statut">' + echapper(th.statut) + "</span></h2><p>" + t(th.description) + "</p>" +
        (th.liens ? '<ul class="liens-rythmes">' + th.liens.map((l) => '<li><a href="' + echapper(l.lien) + '">' + echapper(l.titre) + "</a></li>").join("") + "</ul>" : "") +
        "</section>").join(""));
  };

  async function pageTraitements() {
    const d = await charger("data/pocket/traitements.json");
    let h = '<p><a href="#/pocket">← Pocket book</a></p><h1>' + t(d.titre) + ' <span class="statut">brouillon à valider</span></h1><p>' + t(d.introduction) + "</p>";
    d.familles.forEach((f) => {
      h += '<section class="carte" id="' + echapper(f.id) + '"><h2>' + t(f.famille) + '</h2><ul class="liste">' +
        f.medicaments.map((m) => "<li>" + (m.nom ? "<strong>" + echapper(m.nom) + "</strong> (" + echapper(m.molecule) + ")" : "<strong>" + echapper(m.molecule) + "</strong>") + "</li>").join("") +
        "</ul></section>";
    });
    const a = d.antirejet;
    if (a) {
      h += '<section class="carte" id="antirejet"><h2>' + t(a.titre) + "</h2><p>" + t(a.introduction) + "</p>" +
        '<div class="alerte alerte-forte"><strong>Attention :</strong> ' + t(a.alerte) + "</div>" +
        a.classes.map((c) => "<h3>" + t(c.classe) + "</h3>" +
          (c.specialites.length ? '<ul class="liste">' + c.specialites.map((m) => "<li><strong>" + echapper(m.nom) + "</strong>" + (m.labo ? " (" + echapper(m.labo) + ")" : "") + " : " + t(m.forme) + "</li>").join("") + "</ul>" : "") +
          (c.notes ? '<ul class="liste notes">' + c.notes.map((n) => "<li>" + t(n) + "</li>").join("") + "</ul>" : "") +
          "<h4>Vigilances infirmières</h4>" + liste(c.vigilances)).join("") +
        "<h3>Pour tous les anti-rejet</h3>" + liste(a.vigilancesCommunes) + alertes(a.aValider) + references(a.references) + source(a.source) + "</section>";
    }
    const s = d.sevrage;
    h += '<section class="carte" id="sevrage"><h2>' + t(s.titre) + "</h2>" + liste(s.items) + alertes(s.aValider) + source(s.source) + "</section>";
    h += source(d.source);
    afficher("Médicaments", "pocket/traitements", h);
  }

  /* ---------- Interventions et animations ---------- */
  let animationEnCours = null;
  function arreterAnimations() {
    if (animationEnCours) { animationEnCours.arreter(); animationEnCours = null; }
  }

  // « Opérations » : entrée principale. L'ancienne adresse #/pocket/interventions reste valable.
  pages["operations"] = async function (param) {
    return param ? pageIntervention(param) : pageInterventions();
  };

  /* ---------- Rythmes cardiaques : cœur + ECG synchronisés ---------- */
  async function pageRythmes(choixInitial) {
    const d = await charger("data/pocket/rythmes.json");
    const fiche = (r) => '<h3>' + echapper(r.nom) + (r.urgence ? ' <span class="statut urgence">urgence</span>' : "") + "</h3>" +
      '<p><strong>Fréquence :</strong> ' + t(r.fc) + " · <strong>Rythme :</strong> " + t(r.regulier) + "</p>" +
      "<h4>À l'ECG</h4>" + liste(r.ecg) + "<h4>Dans le cœur</h4><p>" + t(r.coeur) + "</p>" +
      "<h4>Surveillance infirmière</h4>" + liste(r.surveillance) + alertes(r.aValider);
    // Toutes les fiches passent par t() maintenant, pour l'encadré des abréviations.
    const fiches = {};
    d.rythmes.forEach((r) => { fiches[r.id] = fiche(r); });
    let h = bandeauVueSeule() + '<p class="hors-partage"><a href="#/pocket">← Pocket book</a></p><h1>' + t(d.titre) + ' <span class="statut">' + echapper(d.statut) + "</span></h1><p>" + t(d.introduction) + "</p>" +
      '<section class="carte"><h2>Cœur et ECG en temps réel</h2><div id="rythmes" class="rythmes"><p>Chargement…</p></div>' +
      (d.cycle ? '<p class="petit">' + t(d.cycle.flux) + "</p>" : "") +
      '<p class="petit">' + t(d.avertissement) + "</p>" + boutonPartage("Partager ce rythme (lien)") + "</section>" +
      '<section class="carte" id="fiche-rythme"></section>' +
      (d.cycle ? '<section class="carte" id="cycle"><h2>' + t(d.cycle.titre) + '</h2><ol class="liste">' +
        d.cycle.phases.map((ph) => "<li>" + t(ph.texte) + "</li>").join("") + "</ol>" + source(d.cycle.source) + "</section>" : "") +
      '<section class="carte hors-partage"><h2>Lire un battement</h2>' + liste(d.lecture) + "</section>" +
      '<section class="carte hors-partage"><h2>Objectif du livret</h2><p>' + t(d.objectifLivret.texte) + "</p>" + source(d.objectifLivret.source) + "</section>" +
      '<section class="carte"><h2>Sources</h2>' + alertes(d.aValider) + references(d.references) + source(d.source) + "</section>";
    afficher(d.titre, "pocket/rythmes", h);
    arreterAnimations();
    const zoneFiche = document.getElementById("fiche-rythme");
    let courant = null;
    const montrer = (id) => { courant = id; zoneFiche.innerHTML = fiches[id] || ""; };
    animationEnCours = window.Rythmes.monter(document.getElementById("rythmes"), d.rythmes, echapper, { cycle: d.cycle });
    animationEnCours.surChangement(montrer);
    const initial = d.rythmes.some((r) => r.id === choixInitial) ? choixInitial : d.rythmes[0].id;
    if (initial !== d.rythmes[0].id) animationEnCours.choisir(initial);
    montrer(initial);
    brancherPartage(main, () => {
      const r = d.rythmes.find((x) => x.id === courant) || d.rythmes[0];
      return { chemin: "pocket/rythmes/" + r.id, titre: r.nom, texte: r.nom + " : le cœur et l'ECG animés, expliqués pour les étudiants infirmiers." };
    });
    // Ouvert depuis un lien direct (ex. « Fibrillation auriculaire ») : aller tout de suite au cœur et à l'ECG.
    if (choixInitial) document.getElementById("rythmes").closest("section").scrollIntoView();
  }

  async function pageInterventions() {
    const d = await charger("data/pocket/interventions.json");
    let h = '<p><a href="#/pocket">← Pocket book</a></p><h1>' + t(d.titre) + ' <span class="statut">' + echapper(d.statut) + "</span></h1><p>" + t(d.introduction) + "</p>";
    d.categories.forEach((c) => {
      h += '<section class="carte" id="' + echapper(c.id) + '"><h2>' + t(c.titre) + '</h2><ul class="liste-interventions">' +
        c.interventions.map((i) => '<li><a href="#/operations/' + echapper(i.id) + '">' + t(i.titre) +
          '</a> <span class="nb-etapes">▶ ' + i.etapes.length + " étapes</span></li>").join("") + "</ul></section>";
    });
    if (d.pathologies) {
      const toutes = d.categories.flatMap((c) => c.interventions);
      h += '<section class="carte" id="par-pathologie"><h2>Trouver une opération par pathologie</h2><ul class="liste par-pathologie">' +
        Object.keys(d.pathologies).map((k) => {
          const ops = toutes.filter((i) => (i.pathologies || []).includes(k));
          return "<li><strong>" + t(d.pathologies[k].titre) + "</strong> : " +
            ops.map((i) => '<a href="#/operations/' + echapper(i.id) + '">' + t(i.titre) + "</a>").join(", ") + "</li>";
        }).join("") + "</ul></section>";
    }
    h += source(d.source);
    afficher("Opérations", "operations", h);
  }

  async function pageIntervention(id) {
    const d = await charger("data/pocket/interventions.json");
    const toutes = d.categories.flatMap((c) => c.interventions.map((i) => Object.assign({ categorie: c.titre, cat: c }, i)));
    const n = toutes.findIndex((i) => i.id === id);
    if (n < 0) { afficher("Opération introuvable", "operations", '<h1>Opération introuvable</h1><p><a href="#/operations">← Opérations</a></p>'); return; }
    const i = toutes[n];
    const prec = toutes[n - 1], suiv = toutes[n + 1];
    // Les textes des étapes passent par t() avant afficher(), pour que l'encadré des abréviations les contienne.
    const etapesHtml = i.etapes.map((e) => (e.phase ? '<span class="phase">' + echapper(e.phase) + "</span>" : "") +
      "<p>" + t(e.texte) + "</p>" + (e.aValider ? ' <span class="statut">à valider</span>' : ""));
    const commune = (!i.sansSurveillanceCommune && i.cat.surveillanceCommune) || [];
    const titreSurv = i.sansSurveillanceCommune ? "Surveillance infirmière après l'examen" : "Surveillance infirmière après l'opération";
    const surv = (i.surveillance || commune.length)
      ? '<section class="carte" id="surveillance"><h2>' + titreSurv + "</h2>" +
        (i.surveillance ? "<h3>Spécifique à cette intervention</h3>" + liste(i.surveillance) : "") +
        (commune.length ? "<h3>Commun à la chirurgie " + echapper(i.cat.id === "cardiaques" ? "cardiaque" : i.cat.id === "vasculaires" ? "vasculaire" : "pulmonaire") + "</h3>" + liste(commune) : "") +
        (d.surveillanceAValider ? '<div class="alerte">' + t(d.surveillanceAValider) + "</div>" : "") +
        references(i.cat.references) + "</section>"
      : "";
    const pathos = (i.pathologies || []).filter((k) => d.pathologies && d.pathologies[k]);
    const contexte = pathos.length
      ? '<section class="carte" id="pathologie"><h2>Pathologie en cause</h2>' + pathos.map((k) => {
          const pa = d.pathologies[k];
          const liees = toutes.filter((x) => x.id !== i.id && (x.pathologies || []).includes(k));
          return "<h3>" + t(pa.titre) + "</h3><p>" + t(pa.enBref) + '</p><p class="petit">Livret : ' + t(pa.livret) + "</p>" +
            (pa.lien ? '<p><a href="' + echapper(pa.lien) + '">' + t(pa.texteLien) + " →</a></p>" : "") +
            (liees.length ? '<p class="petit">Autres opérations liées : ' + liees.map((x) => '<a href="#/operations/' + echapper(x.id) + '">' + t(x.titre) + "</a>").join(", ") + "</p>" : "") +
            source(pa.source);
        }).join("") + (d.pathologiesAValider ? '<div class="alerte">' + t(d.pathologiesAValider) + "</div>" : "") + "</section>"
      : "";
    let h = bandeauVueSeule() + '<p class="hors-partage"><a href="#/operations">← Opérations</a></p>' +
      "<h1>" + t(i.titre) + '</h1><p class="sous-titre">' + t(i.categorie) + "</p>" +
      '<section class="carte"><h2>' + echapper(i.titreDefinition || "Définition du livret") + "</h2><p>" + t(i.definition) + "</p></section>" +
      (i.video ? '<section class="carte" id="video"><h2>' + t(i.video.titre) + '</h2><p>' + t(i.video.texte) + '</p>' +
        '<video class="video-pedago" controls playsinline preload="none" poster="' + echapper(i.video.image) + '" src="' + echapper(i.video.fichier) + '"></video>' +
        '<p class="petit">' + t(i.video.credit) + '</p></section>' : "") +
      (i.anim3d
        ? '<section class="carte"><h2>Animation en 3D</h2><div id="anim3d" class="anim3d"><iframe src="' + echapper(i.anim3d) + '" title="' + echapper(i.titre) + ' en 3D" loading="lazy" allow="autoplay"></iframe></div>' +
          '<p class="petit">Anatomie : BodyParts3D © DBCLS (licence CC BY-SA 2.1 JP), allégée. Instruments et gestes : schéma, à valider. Touche ▶ pour lancer, glisse le doigt pour tourner.</p>' +
          '<p class="hors-partage"><button type="button" class="btn" id="vers-planches">Voir plutôt les planches dessinées</button></p>' +
          '<div id="animation" class="animation" hidden></div>'
        : '<section class="carte"><h2>Animation pas à pas</h2><div id="animation" class="animation"><p>Chargement de l\'animation…</p></div>' +
          '<p class="petit">Planches d\'anatomie : Servier Medical Art (licence CC BY 4.0), annotées et animées pour les unités 61 et 62. Pas à l\'échelle. Glisse le doigt sur le dessin pour changer d\'étape.</p>') +
      boutonPartage("Partager cette opération (lien)") +
      (i.voirAussi ? '<p class="hors-partage"><a class="btn" href="' + echapper(i.voirAussi.lien) + '">' + t(i.voirAussi.texte) + " →</a></p>" : "") + "</section>" + contexte + surv +
      '<nav class="suite hors-partage">' + (prec ? '<a href="#/operations/' + echapper(prec.id) + '">← ' + echapper(prec.titre) + "</a>" : "<span></span>") +
      (suiv ? '<a href="#/operations/' + echapper(suiv.id) + '">' + echapper(suiv.titre) + " →</a>" : "") + "</nav>" +
      source(i.source || { document: d.source.document, pages: i.pages, verifieLe: d.source.verifieLe });
    afficher(i.titre, "operations/" + i.id, h);
    arreterAnimations();
    brancherPartage(main, () => ({ chemin: "operations/" + i.id, titre: i.titre,
      texte: i.titre + " : l'opération expliquée pas à pas, en animation, pour les étudiants infirmiers." }));
    const zone = document.getElementById("animation");
    if (i.anim3d) {
      // La 3D d'abord ; les planches SVG restent disponibles (téléphone trop lent, pas de WebGL).
      const bouton = document.getElementById("vers-planches");
      await new Promise((ok) => bouton.addEventListener("click", ok, { once: true }));
      const vue = document.getElementById("anim3d");
      vue.remove(); bouton.parentNode.remove();
      zone.hidden = false; zone.innerHTML = "<p>Chargement de l'animation…</p>";
    }
    try {
      const r = await fetch("data/pocket/animations/" + i.id + ".svg");
      if (!r.ok) throw new Error(r.status);
      const svg = await r.text();
      animationEnCours = window.AnimationPasAPas.monter(zone, svg, etapesHtml, (x) => x);
    } catch (e) {
      zone.innerHTML = '<div class="alerte">Animation indisponible hors ligne. Ouvre cette page une fois avec Internet pour la garder en mémoire.</div>';
    }
  }

  pages["qcm"] = async function () {
    const d = await charger("data/qcm/index.json");
    const melanger = (tab) => { const r = tab.slice(); for (let i = r.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [r[i], r[j]] = [r[j], r[i]]; } return r; };
    const nb = (id) => d.questions.filter((q) => id === "tout" || q.theme === id).length;
    afficher("QCM", "qcm",
      "<h1>QCM d'auto-évaluation <span class=\"statut\">" + echapper(d.statut) + "</span></h1><p>" + t(d.introduction) + "</p>" +
      '<section class="carte"><h2>Choisis un thème</h2><div class="qcm-themes">' +
      [{ id: "tout", titre: "Tous les thèmes (mélangés)" }].concat(d.themes).map((th) =>
        '<button type="button" class="btn qcm-theme" data-theme="' + echapper(th.id) + '">' + echapper(th.titre) + " <small>(" + nb(th.id) + ")</small></button>").join("") +
      '</div></section><div id="qcm-zone"></div>' +
      '<p class="petit">' + t(d.avertissement) + " Vérifié le " + echapper(d.verifieLe.split("-").reverse().join("/")) + ".</p>");
    const zone = document.getElementById("qcm-zone");
    let serie = [], n = 0, bonnes = 0, themeEnCours = "tout";

    function lancer(id) {
      themeEnCours = id;
      serie = melanger(d.questions.filter((q) => id === "tout" || q.theme === id));
      if (id === "tout") serie = serie.slice(0, 20);
      n = 0; bonnes = 0;
      document.querySelectorAll(".qcm-theme").forEach((b) => b.classList.toggle("plein", b.dataset.theme === id));
      montrer();
      zone.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    function montrer() {
      if (n >= serie.length) {
        const pc = Math.round((100 * bonnes) / serie.length);
        zone.innerHTML = '<section class="carte qcm-fin"><h2>Résultat : ' + bonnes + " / " + serie.length + "</h2><p>" +
          (pc >= 80 ? "Très bien ! Tu maîtrises ce thème." : pc >= 50 ? "C'est un bon début. Relis les fiches des questions ratées." : "Relis les fiches de ce thème, puis recommence.") +
          '</p><button type="button" class="btn plein" id="qcm-recommencer">Recommencer</button></section>';
        document.getElementById("qcm-recommencer").addEventListener("click", () => lancer(themeEnCours));
        return;
      }
      const q = serie[n];
      const ordre = melanger(q.choix.map((c, i) => i));
      const titreTheme = (d.themes.find((th) => th.id === q.theme) || {}).titre || "";
      zone.innerHTML = '<section class="carte qcm-question"><p class="petit">Question ' + (n + 1) + " sur " + serie.length + " · " + echapper(titreTheme) +
        " · Score : " + bonnes + "</p><h2>" + echapper(q.question) + '</h2><div class="qcm-choix">' +
        ordre.map((i) => '<button type="button" class="qcm-rep" data-i="' + i + '">' + echapper(q.choix[i]) + "</button>").join("") +
        '</div><div class="qcm-retour" aria-live="polite"></div></section>';
      zone.querySelectorAll(".qcm-rep").forEach((btn) => btn.addEventListener("click", () => repondre(q, Number(btn.dataset.i))));
    }

    function repondre(q, i) {
      const juste = i === q.bonne;
      if (juste) bonnes++;
      zone.querySelectorAll(".qcm-rep").forEach((b) => {
        const k = Number(b.dataset.i);
        b.disabled = true;
        if (k === q.bonne) b.classList.add("juste");
        else if (k === i) b.classList.add("faux");
      });
      zone.querySelector(".qcm-retour").innerHTML =
        '<p class="qcm-verdict ' + (juste ? "ok" : "ko") + '">' + (juste ? "✔ Bonne réponse" : "✘ Pas tout à fait") + "</p><p>" + t(q.explication) + "</p>" +
        (q.lien ? '<p><a href="' + echapper(q.lien) + '">Voir la fiche</a></p>' : "") +
        '<button type="button" class="btn plein" id="qcm-suivant">' + (n + 1 < serie.length ? "Question suivante" : "Voir mon résultat") + "</button>";
      document.getElementById("qcm-suivant").addEventListener("click", () => { n++; montrer(); zone.scrollIntoView({ block: "start" }); });
    }

    document.querySelectorAll(".qcm-theme").forEach((b) => b.addEventListener("click", () => lancer(b.dataset.theme)));
  };

  pages["qr"] = async function () {
    const d = await charger("data/partage.json");
    let h = "<h1>" + t(d.titre) + "</h1>" +
      '<section class="carte" id="partager"><h2>' + t(d.partager.titre) + "</h2><p>" + t(d.partager.texte) + "</p>" +
      '<button class="btn plein" id="ouvrir-qr" type="button">Afficher le QR code</button>' +
      '<button class="btn" id="partager-lien" type="button">Partager le lien</button>' +
      '<p class="source" id="message-partage" aria-live="polite"></p></section>';
    h += '<section class="carte" id="installer"><h2>' + t(d.installer.titre) + "</h2><p>" + t(d.installer.texte) + "</p>" +
      '<button class="btn plein" id="installer-app" type="button" hidden>Installer l\'application</button>' +
      d.installer.appareils.map((a) => "<h3>" + t(a.appareil) + '</h3><ol class="liste">' +
        a.etapes.map((e) => "<li>" + t(e) + "</li>").join("") + "</ol>").join("") +
      "<p>" + t(d.installer.horsLigne) + "</p></section>";
    afficher("Partager et installer", "qr", h);

    document.getElementById("ouvrir-qr").addEventListener("click", window.QR.afficherPleinEcran);
    document.getElementById("partager-lien").addEventListener("click", async () => {
      const url = window.QR.urlCible(), msg = document.getElementById("message-partage");
      try {
        if (navigator.share) { await navigator.share({ title: d.partager.titrePartage, text: d.partager.textePartage, url: url }); return; }
        await navigator.clipboard.writeText(url);
        msg.textContent = "Lien copié : " + url;
      } catch (e) {
        if (e && e.name === "AbortError") return;
        msg.textContent = "Lien de l'application : " + url;
      }
    });
    // Android (Chrome, Edge, Samsung Internet) : bouton d'installation direct quand le navigateur le propose.
    const btnInst = document.getElementById("installer-app");
    if (invitationInstallation) {
      btnInst.hidden = false;
      btnInst.addEventListener("click", async () => {
        invitationInstallation.prompt();
        await invitationInstallation.userChoice;
        invitationInstallation = null;
        btnInst.hidden = true;
      });
    }
  };

  let invitationInstallation = null;
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); invitationInstallation = e; });

  /* ---------- Routeur ---------- */
  async function router() {
    const morceaux = location.hash.replace(/^#\/?/, "").split("/");
    const nom = morceaux[0] || "";
    abrevUtilisees = new Map();
    arreterAnimations();
    document.querySelectorAll(".tabs a").forEach((a) => {
      const cible = a.getAttribute("href").replace(/^#\//, "");
      if (cible === nom) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    const page = pages[nom];
    try {
      if (!page) { afficher("Page introuvable", "introuvable", '<h1>Page introuvable</h1><p><a href="#/">Retour au menu</a></p>'); return; }
      await page(morceaux[1], morceaux[2]);
    } catch (e) {
      console.error(e);
      afficher("Erreur", "erreur", "<h1>Contenu indisponible</h1><p>Le contenu n'a pas pu être chargé. Connectez-vous au Wi-Fi une première fois pour le mettre en mémoire.</p>");
    }
  }

  function majReseau() {
    document.getElementById("etat-reseau").hidden = navigator.onLine;
  }

  async function demarrer() {
    try {
      const a = await charger("data/accueil.json");
      preparerDictionnaire(a.abreviations.flatMap((g) => g.items));
    } catch (e) { console.error(e); }
    document.getElementById("btn-qr").addEventListener("click", window.QR.afficherPleinEcran);
    window.addEventListener("hashchange", router);
    window.addEventListener("online", majReseau);
    window.addEventListener("offline", majReseau);
    majReseau();
    router();
    if ("serviceWorker" in navigator && location.protocol !== "file:") {
      navigator.serviceWorker.register("sw.js").catch((e) => console.warn("Service worker non enregistré", e));
    }
  }

  // Version de l'application : celle de config.js (mise en cache avec le reste, donc celle réellement installée).
  // À défaut, lue dans le nom du cache du service worker (sw.js, VERSION).
  const elVersion = document.getElementById("version-app");
  if (elVersion && window.CONFIG && window.CONFIG.version) elVersion.textContent = "Version " + window.CONFIG.version;
  else if (window.caches) {
    caches.keys().then((cles) => {
      const v = cles.map((c) => (c.match(/^u6162-(v[\d.]+)$/) || [])[1]).filter(Boolean).sort((a, b) => a.localeCompare(b, "fr", { numeric: true })).pop();
      const el = document.getElementById("version-app");
      if (v && el) el.textContent = "Version " + v.slice(1);
    }).catch(() => {});
  }

  demarrer();
})();
