/* Petite vue de côté (coupe) pour montrer une fuite de valve :
   aorte en haut, ventricule en bas, deux sigmoïdes au milieu.
   Systole : les sigmoïdes s'ouvrent, le sang monte dans l'aorte.
   Diastole : elles se ferment mal, un jet de sang redescend dans le ventricule.
   Dessin 2D dans les couleurs de la planche (Servier). */
export function vueCoteFuite(cadre, titre = "Vue de côté") {
  const box = document.createElement("div");
  box.className = "vignette";
  box.style.cssText = "right:3%;top:23%;width:46%;aspect-ratio:3/4;overflow:visible;background:#f4eeee;opacity:0;transition:opacity .4s";
  const cv = document.createElement("canvas"); cv.width = 300; cv.height = 400;
  cv.style.cssText = "position:absolute;inset:0;width:100%;height:100%;border-radius:9px";
  box.appendChild(cv);
  const sp = document.createElement("span"); sp.textContent = titre; box.appendChild(sp);
  cadre.appendChild(box);
  const x = cv.getContext("2d");
  const L = 150, AO = 52, VY = 175;            // axe, demi-largeur de l'aorte, niveau de la valve
  const parts = Array.from({ length: 70 }, (_, i) => ({ u: Math.random(), y: -175 + Math.random() * 320, k: 0, s: 3 + Math.random() * 3, mode: 0, ph: i / 70 }));
  let dern = 0;

  function decor() {
    x.clearRect(0, 0, 300, 400);
    // ventricule gauche (en bas) : paroi musculaire épaisse et cavité
    x.beginPath(); x.moveTo(L - AO - 10, VY); x.bezierCurveTo(L - 150, VY + 40, L - 120, 390, L, 392); x.bezierCurveTo(L + 120, 390, L + 150, VY + 40, L + AO + 10, VY); x.closePath();
    x.fillStyle = "#a8222e"; x.fill(); x.lineWidth = 3; x.strokeStyle = "#4a2328"; x.stroke();
    x.beginPath(); x.moveTo(L - AO, VY); x.bezierCurveTo(L - 110, VY + 40, L - 85, 350, L, 352); x.bezierCurveTo(L + 85, 350, L + 110, VY + 40, L + AO, VY); x.closePath();
    x.fillStyle = "#f3c9c4"; x.fill(); x.lineWidth = 2; x.stroke();
    // aorte (en haut) : tube
    x.fillStyle = "#e8483b"; x.fillRect(L - AO - 12, 0, 12, VY); x.fillRect(L + AO, 0, 12, VY);
    x.fillStyle = "#fbe3df"; x.fillRect(L - AO, 0, 2 * AO, VY);
    x.lineWidth = 3; x.strokeStyle = "#4a2328";
    for (const xx of [L - AO - 12, L - AO, L + AO, L + AO + 12]) { x.beginPath(); x.moveTo(xx, 0); x.lineTo(xx, VY); x.stroke(); }
    x.font = "bold 21px system-ui,sans-serif"; x.fillStyle = "#4a2328"; x.textAlign = "center";
    x.fillText("Aorte", L, 95); x.fillText("Ventricule gauche", L, 372);
  }
  // une sigmoïde : accrochée à la paroi, angle a (0 = fermée, à plat ; 1 = ouverte, contre la paroi)
  function sigmoide(cote, a, fuite) {
    const bx = L + cote * AO, lg = AO * (1 - 0.32 * fuite);     // trop courte : elle ne rejoint plus l'autre
    const ang = (1 - a) * 0 + a * (Math.PI / 2 - 0.15);
    const ex = bx - cote * lg * Math.cos(ang), ey = VY - lg * Math.sin(ang);
    x.beginPath(); x.moveTo(bx, VY); x.quadraticCurveTo((bx + ex) / 2, (VY + ey) / 2 + 14 * (1 - a), ex, ey);
    x.lineCap = "round"; x.lineWidth = 17; x.strokeStyle = "#4a2328"; x.stroke(); x.lineWidth = 12; x.strokeStyle = "#f06a4f"; x.stroke();
  }
  function fleche(x1, y1, x2, y2, c) {
    x.lineWidth = 6; x.strokeStyle = c; x.fillStyle = c; x.beginPath(); x.moveTo(x1, y1); x.lineTo(x2, y2); x.stroke();
    const a = Math.atan2(y2 - y1, x2 - x1); x.beginPath(); x.moveTo(x2 + 12 * Math.cos(a), y2 + 12 * Math.sin(a));
    x.lineTo(x2 + 12 * Math.cos(a + 2.4), y2 + 12 * Math.sin(a + 2.4)); x.lineTo(x2 + 12 * Math.cos(a - 2.4), y2 + 12 * Math.sin(a - 2.4)); x.fill();
  }
  return {
    // o : visibilité (0..1) ; sys : ouverture de la valve (0..1) ; fuite : 0..1 ; h : horloge (s)
    maj(o, sys, fuite, h) {
      box.style.opacity = o; if (o < 0.01) return;
      const dt = Math.min(0.05, Math.max(0, h - dern)); dern = h;
      decor();
      // globules : montent en systole, redescendent par le trou central en diastole
      for (const p of parts) {
        if (sys > 0.15) { p.mode = 1; p.y -= dt * 260 * sys; if (p.y < -VY) p.y = 150 * Math.random(); }
        else { if (p.mode === 1 && p.y < 0) p.mode = 2; if (p.mode === 2) { p.y += dt * 230 * fuite; p.u *= 0.97 } if (p.y > 170) { p.y = -VY * Math.random(); p.u = Math.random(); p.mode = 2; } }
        const largeur = p.y < 0 ? (p.mode === 2 ? 0.25 + 0.75 * Math.min(1, -p.y / 60) : 1) * (AO - 8) : (8 + p.y * 0.55);
        const px = L + (p.u * 2 - 1) * largeur, py = VY + p.y;
        x.beginPath(); x.arc(px, py, p.s, 0, 7); x.fillStyle = p.y > 0 && p.mode === 2 ? "#ff3b30" : "#c4241f"; x.fill();
      }
      sigmoide(-1, sys, fuite); sigmoide(1, sys, fuite);
      if (sys > 0.15) fleche(L, VY + 60, L, VY - 70, "rgba(30,120,60,.85)");
      else if (fuite > 0.3) { fleche(L, VY - 40, L, VY + 70, "#ff2d20"); x.font = "bold 20px system-ui,sans-serif"; x.fillStyle = "#c01810"; x.fillText("le sang revient", L, VY + 112); }
    },
  };
}
