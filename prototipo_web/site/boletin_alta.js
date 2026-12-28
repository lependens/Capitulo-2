/* Alta en el boletin de los lunes (fase 2). El formulario se envia DIRECTAMENTE a Brevo (formulario de Brevo con
 * doble opt-in); esta pagina no guarda ni envia nada a ningun otro sitio. La parcela se guarda como el punto de la
 * rejilla de 5 km mas cercano, no la ubicacion exacta. Si no hay formulario configurado, la seccion no se muestra. */
(function () {
  "use strict";
  var ACCION = window.BOLETIN_FORM_ACCION || "";   // URL del formulario de Brevo (boletin_config.js)
  // Modo prueba: con BOLETIN_SOLO_PRUEBA la seccion solo aparece abriendo la web con ?boletin=prueba
  if (window.BOLETIN_SOLO_PRUEBA && !/[?&]boletin=prueba(&|$)/.test(location.search)) ACCION = "";
  var MAX = 3, parcelas = [], puntos = null;
  var T = {
    es: { titulo: "Recibe el boletín de los lunes", intro: "Cada lunes, un correo con la ET0, la lluvia y cuánto regar en tus parcelas (hasta 3). Gratis y sin publicidad.",
          anadir: "Añade la parcela seleccionada", caudal: "Caudal del riego (opcional)", caudal_ayuda: "Indica los litros por hora por árbol o planta, o el caudal total si has elegido la superficie. Con este dato calculamos las horas de riego. Con goteros, multiplica el número de goteros por el caudal de cada uno.", sin_punto: "Primero elige un punto de Baleares en el mapa.",
          otra: "Para el boletín elige goteo, aspersión o superficie.", max: "Como mucho 3 parcelas.",
          quitar: "Quitar", correo: "Tu correo", consiento: "Acepto recibir el boletín y que mis datos (correo, punto más cercano de una cuadrícula de unos 5 km, cultivo, fase, sistema de riego, marco o superficie y, si lo indico, el caudal del riego) se guarden en Brevo para enviármelo, según la",
          politica: "política de privacidad", enviar: "Darme de alta", nota: "Recibirás un correo de Brevo para confirmar el alta. Solo recibirás el boletín si la confirmas. Puedes darte de baja con el enlace que encontrarás en cada boletín. La ubicación exacta de la finca queda fuera de los datos del alta.",
          falta: "Añade al menos una parcela y marca la casilla.", parcela: "Parcela", punto: "punto" },
    ca: { titulo: "Rep el butlletí dels dilluns", intro: "Cada dilluns, un correu amb l'ET0, la pluja i quant regar a les teves parcel·les (fins a 3). Gratuït i sense publicitat.",
          anadir: "Afegeix la parcel·la seleccionada", caudal: "Cabal del reg (opcional)", caudal_ayuda: "Indica els litres per hora per arbre o planta, o el cabal total si has triat la superfície. Amb aquesta dada calculam les hores de reg. Amb degotadors, multiplica el nombre de degotadors pel cabal de cadascun.", sin_punto: "Primer tria un punt de les Balears al mapa.",
          otra: "Per al butlletí tria degoteig, aspersió o superfície.", max: "Com a màxim 3 parcel·les.",
          quitar: "Llevar", correo: "El teu correu", consiento: "Accept rebre el butlletí i que les meves dades (correu, punt més proper d'una quadrícula d'uns 5 km, cultiu, fase, sistema de reg, marc o superfície i, si l'indic, el cabal del reg) es guardin a Brevo per enviar-me'l, segons la",
          politica: "política de privadesa", enviar: "Donar-me d'alta", nota: "Rebràs un correu de Brevo per confirmar l'alta. Només rebràs el butlletí si la confirmes. Et pots donar de baixa amb l'enllaç que trobaràs a cada butlletí. La ubicació exacta de la finca queda fora de les dades de l'alta.",
          falta: "Afegeix almenys una parcel·la i marca la casella.", parcela: "Parcel·la", punto: "punt" }
  };
  function t(k) { var l = document.documentElement.lang === "ca" ? "ca" : "es"; return T[l][k]; }
  function $(id) { return document.getElementById(id); }
  function km(a, b, c, d) { var r = Math.PI / 180, x = (d - b) * r * Math.cos((a + c) / 2 * r), y = (c - a) * r; return 6371 * Math.sqrt(x * x + y * y); }

  function puntoRejilla(lat, lon) {
    var best = null, bd = Infinity;
    (puntos || []).forEach(function (p) {
      if (p.id.indexOf("IB") === 0) return;                    // siempre un punto de rejilla, nunca la estacion
      var d = km(lat, lon, p.lat, p.lon); if (d < bd) { bd = d; best = p; }
    });
    return bd <= 4.5 ? best : null;
  }

  function area() {
    if (document.querySelector("input[name=area]:checked").value === "marco") {
      return Math.round((parseFloat($("marco_a").value) || 0) * (parseFloat($("marco_b").value) || 0) * 10) / 10;
    }
    return parseFloat($("sup").value) || 0;
  }

  function pintar() {
    var el = $("boletin");
    if (!el) return;
    if (!ACCION) { el.hidden = true; return; }
    el.hidden = false;
    var h = ["<h3>" + t("titulo") + "</h3><p class='nota'>" + t("intro") + "</p>",
             "<label>" + t("caudal") + " <input id='b_caudal' type='number' min='0' step='0.5' inputmode='decimal' style='width:6rem'> L/h</label>" +
             "<p class='nota'>" + t("caudal_ayuda") + "</p>" +
             "<button type='button' id='b_anadir' class='boton'>" + t("anadir") + "</button><p id='b_msg' class='nota'></p><ol class='b_lista'>"];
    parcelas.forEach(function (p, i) {
      h.push("<li>" + t("parcela") + " " + (i + 1) + ": " + p.cultivoTxt + " · " + p.riegoTxt + (p.caudal ? " · " + p.caudal + " L/h" : "") + " · " + t("punto") + " " +
             p.lat.toFixed(2) + ", " + p.lon.toFixed(2) + " <button type='button' data-quitar='" + i + "'>" + t("quitar") + "</button></li>");
    });
    h.push("</ol><form id='b_form' method='POST' target='_blank' action='" + ACCION.replace(/'/g, "") + "'>");
    var cod = parcelas.map(function (p) {
      return [p.punto, p.cultivo, p.fase, p.riego, p.area, p.tipo, p.caudal].map(function (x) { return String(x).replace(/[|;'"<>]/g, ""); }).join("|");
    }).join(";");
    h.push("<input type='hidden' name='PARCELAS' value='" + cod + "'>");
    h.push("<label class='b_correo'>" + t("correo") + " <input type='email' name='EMAIL' required autocomplete='email'></label>",
           "<label class='b_ok'><input type='checkbox' name='OPT_IN' value='1' required> " + t("consiento") +
           " <a href='privacidad.html?lang=" + (document.documentElement.lang === "ca" ? "ca" : "es") + "' target='_blank' rel='noopener'>" + t("politica") + "</a>.</label>",
           "<input type='text' name='email_address_check' value='' class='oculto' tabindex='-1' autocomplete='off' aria-hidden='true'>",
           "<input type='hidden' name='locale' value='" + (document.documentElement.lang === "ca" ? "ca" : "es") + "'>",
           "<input type='hidden' name='html_type' value='simple'>",
           "<button type='submit' class='boton'>" + t("enviar") + "</button><p class='nota'>" + t("nota") + "</p></form>");
    el.innerHTML = h.join("");
    $("b_anadir").addEventListener("click", anadir);
    el.querySelectorAll("[data-quitar]").forEach(function (b) {
      b.addEventListener("click", function () { parcelas.splice(+b.getAttribute("data-quitar"), 1); pintar(); });
    });
    $("b_form").addEventListener("submit", function (e) {
      if (!parcelas.length || !e.target.OPT_IN.checked) { e.preventDefault(); $("b_msg").textContent = t("falta"); }
    });
  }

  function anadir() {
    var msg = $("b_msg");
    if (parcelas.length >= MAX) { msg.textContent = t("max"); return; }
    var lat = parseFloat(String($("lat").value).replace(",", ".")), lon = parseFloat(String($("lon").value).replace(",", "."));
    var p = isFinite(lat) && isFinite(lon) ? puntoRejilla(lat, lon) : null;
    if (!p) { msg.textContent = t("sin_punto"); return; }
    var riego = $("sistema").value;
    if (riego === "otra") { msg.textContent = t("otra"); return; }
    var c = $("cultivo");
    parcelas.push({ punto: p.id, lat: p.lat, lon: p.lon, cultivo: c.value, cultivoTxt: c.options[c.selectedIndex].text,
                    fase: $("fase").value, riego: riego, riegoTxt: $("sistema").options[$("sistema").selectedIndex].text.split(" (")[0],
                    area: area(), tipo: document.querySelector("input[name=area]:checked").value,
                    caudal: Math.max(0, parseFloat(String(($("b_caudal") || {}).value || "").replace(",", ".")) || 0) });
    pintar();
  }

  document.addEventListener("DOMContentLoaded", function () {
    pintar();
    if (location.hash === "#boletin" && ACCION) $("boletin").scrollIntoView();
    document.querySelectorAll("[data-lang]").forEach(function (b) { b.addEventListener("click", function () { setTimeout(pintar, 0); }); });
    if (!ACCION) return;
    fetch("data/ultimo.json", { credentials: "omit" }).then(function (r) { return r.json(); })
      .then(function (d) { puntos = d.puntos; }).catch(function () {});
  });
})();
