/* Prototipo web Baleares: interfaz. Sin cookies, sin almacenamiento y sin enviar datos: todo se calcula aqui. */
(function () {
  "use strict";

  var BBOX = { oeste: 1.1, sur: 38.6, este: 4.4, norte: 40.15 };
  var MAX_KM_PUNTO = 4.5;      // mas lejos del punto de rejilla mas cercano: sin dato (mar)
  var KM_ESTACION = 1.0;       // a menos de esto, el punto se considera la ubicacion de la estacion
  var ARBOLES = { almendro: 1, olivo: 1, vina: 1, citricos: 1 };

  var T = {
    es: {
      titulo: "Cuánto regar esta semana", subtitulo: "Baleares · prototipo gratuito, sin anuncios, sin cookies y sin datos personales",
      lat: "Latitud", lon: "Longitud", ir: "Ir",
      ayuda_mapa: "Pincha en el mapa o escribe las coordenadas. Puntos verdes: dentro del rango del modelo; naranjas: fuera de dominio (altitud); triángulos: estaciones SIAR.",
      tu_finca: "Tu finca", cultivo: "Cultivo", kc_modo: "Fase del cultivo", fase_calendario: "Según la fecha (calendario FAO-56)",
      fase_inicial: "Inicial", fase_desarrollo: "Desarrollo", fase_media: "Media (plena)", fase_final: "Final",
      fase_fuera: "Fuera de temporada / reposo", suelo: "Suelo", franco_arenoso: "Franco-arenoso", franco_arcilloso: "Franco-arcilloso",
      sistema: "Sistema de riego", goteo: "Goteo (eficiencia 90 %)", aspersion: "Aspersión (75 %)",
      superficie_riego: "Superficie / a manta (60 %)", otra: "Otra eficiencia…", eficiencia: "Eficiencia (%)",
      marco: "Marco de plantación", superficie: "Superficie", elige_punto: "Elige un punto de Baleares en el mapa.",
      honestidad_t: "Lo que debes saber",
      h1: "La ET0 de una semana tiene un error típico de un 10 % (estudio 05.1). Más allá de eso, lo que más se equivoca es la lluvia y el Kc.",
      h2: "La previsión de la semana que viene es la ET0 prevista por Open-Meteo corregida con un coeficiente mensual; es experimental hasta que el estudio 04 (fase B) la valide.",
      h3: "Open-Meteo sin corregir sobreestima la ET0 un ~19 % en Baleares (estudio 01); los riegos «inteligentes» que lo usan riegan de más.",
      h4: "Son necesidades netas a plena dotación con Kc tabulados de FAO-56. Es una herramienta de apoyo: no sustituye al asesoramiento técnico.",
      h5: "Fuera de Baleares no hay error conocido: todavía no está disponible.",
      fuentes: "Fuentes y licencias", f_siar: "datos de las estaciones y referencia de entrenamiento.",
      f_om: "API gratuita de uso no comercial. Por eso no hay anuncios ni cobro.",
      f_ecmwf: "y los demás modelos meteorológicos que sirve Open-Meteo.", f_ne: "(línea de costa, dominio público).",
      f_osm: "(mapa)", f_fao: "Crop evapotranspiration, Kc de los cultivos.",
      f_ef: "Eficiencias orientativas: FAO, Irrigation Water Management, Training manual 4 (1989).",
      f_proy: "Proyecto ET0 (TFG/TFM de Josep):",
      privacidad: "Esta página no usa cookies, analítica ni formularios que envíen datos: todo se calcula en tu navegador. El mapa descarga teselas de OpenStreetMap y la biblioteca Leaflet de unpkg.com.",
      cultivos: { cesped: "Césped (estación cálida)", almendro: "Almendro", olivo: "Olivo", vina: "Viña (uva de vino)",
                  citricos: "Cítricos", tomate_verano: "Tomate de verano" },
      fases: { inicial: "inicial", desarrollo: "desarrollo", media: "media", final: "final", fuera: "fuera de temporada",
               permanente: "permanente", sin_cultivo: "sin cultivo" },
      no_disponible: "Todavía no disponible fuera de Baleares.",
      sin_dato: "No hay punto de la rejilla cerca (¿mar?). Pincha sobre tierra.",
      punto: "Punto de la rejilla", altitud: "altitud", est_cercana: "estación SIAR más cercana",
      fuera_dominio: "Fuera de dominio: la altitud de este punto ({a} m) queda fuera del rango de las estaciones con las que se entrenó el modelo ({min}–{max} m). El resultado es orientativo y su error no se conoce.",
      estacion_aqui: "Estás en la estación SIAR {c} ({n}). Sus datos de la semana se mostrarán aquí en la fase 1b; mientras tanto, consúltalos en SiAR:",
      ficha_siar: "web de SiAR",
      sem_pasada: "Semana pasada", sem_proxima: "Semana próxima",
      et0_corr: "ET0 corregida", et0_om: "ET0 de Open-Meteo sin corregir", lluvia: "Lluvia",
      lluvia_ef: "de ella, efectiva", et0_prev: "ET0 prevista (experimental)", et0_ref: "Referencia: lo normal en esta semana (climatología)",
      error_semana: "error típico ≈ 10 %", error_prev: "experimental; error semanal exploratorio ≈ 9 %", error_ref: "error semanal ≈ 12 %",
      aviso_om: "Open-Meteo sin corregir da {p} respecto a la ET0 corregida (en Baleares, de media, +19 %).",
      aviso_lluvia: "La lluvia es la de Open-Meteo: reparte la lluvia en más días que un pluviómetro (estudio 05.1). Si tienes pluviómetro, fíate más de él.",
      riego: "Riego", riego_pasada: "Lo que necesitaba la semana pasada", riego_proxima_prev: "Para la semana próxima (con la previsión, experimental)",
      riego_proxima_ref: "Para la semana próxima (con lo normal de esta semana)", neto: "neto", bruto: "con la eficiencia del riego",
      por_arbol: "por árbol o planta", total: "en la superficie", kc: "Kc", fase: "fase",
      sobrante: "Lluvia de la semana pasada que queda en el suelo para la próxima: {v} mm (máximo {r} mm, el agua fácilmente utilizable).",
      sin_cultivo: "El cultivo no está en campo estos días (fuera de ciclo).",
      incompleto: "Faltan datos de algún día: no se puede calcular.",
      actualizado: "Datos calculados el {f} (semana pasada {a} a {b}; próxima {c} a {d}).",
      error_carga: "No se han podido cargar los datos de la semana."
    },
    ca: {
      titulo: "Quant regar aquesta setmana", subtitulo: "Balears · prototip gratuït, sense anuncis, sense galetes i sense dades personals",
      lat: "Latitud", lon: "Longitud", ir: "Anar",
      ayuda_mapa: "Clica al mapa o escriu les coordenades. Punts verds: dins el rang del model; taronges: fora de domini (altitud); triangles: estacions SIAR.",
      tu_finca: "La teva finca", cultivo: "Cultiu", kc_modo: "Fase del cultiu", fase_calendario: "Segons la data (calendari FAO-56)",
      fase_inicial: "Inicial", fase_desarrollo: "Desenvolupament", fase_media: "Mitjana (plena)", fase_final: "Final",
      fase_fuera: "Fora de temporada / repòs", suelo: "Sòl", franco_arenoso: "Franc-arenós", franco_arcilloso: "Franc-argilós",
      sistema: "Sistema de reg", goteo: "Degoteig (eficiència 90 %)", aspersion: "Aspersió (75 %)",
      superficie_riego: "Superfície / a manta (60 %)", otra: "Una altra eficiència…", eficiencia: "Eficiència (%)",
      marco: "Marc de plantació", superficie: "Superfície", elige_punto: "Tria un punt de les Balears al mapa.",
      honestidad_t: "El que has de saber",
      h1: "L'ET0 d'una setmana té un error típic d'un 10 % (estudi 05.1). Més enllà d'això, el que més s'equivoca és la pluja i el Kc.",
      h2: "La previsió de la setmana que ve és l'ET0 prevista per Open-Meteo corregida amb un coeficient mensual; és experimental fins que l'estudi 04 (fase B) la validi.",
      h3: "Open-Meteo sense corregir sobreestima l'ET0 un ~19 % a les Balears (estudi 01); els regs «intel·ligents» que l'empren reguen de més.",
      h4: "Són necessitats netes a plena dotació amb Kc tabulats de FAO-56. És una eina de suport: no substitueix l'assessorament tècnic.",
      h5: "Fora de les Balears no hi ha error conegut: encara no està disponible.",
      fuentes: "Fonts i llicències", f_siar: "dades de les estacions i referència d'entrenament.",
      f_om: "API gratuïta d'ús no comercial. Per això no hi ha anuncis ni cobrament.",
      f_ecmwf: "i els altres models meteorològics que serveix Open-Meteo.", f_ne: "(línia de costa, domini públic).",
      f_osm: "(mapa)", f_fao: "Crop evapotranspiration, Kc dels cultius.",
      f_ef: "Eficiències orientatives: FAO, Irrigation Water Management, Training manual 4 (1989).",
      f_proy: "Projecte ET0 (TFG/TFM d'en Josep):",
      privacidad: "Aquesta pàgina no fa servir galetes, analítica ni formularis que enviïn dades: tot es calcula al teu navegador. El mapa descarrega tessel·les d'OpenStreetMap i la biblioteca Leaflet d'unpkg.com.",
      cultivos: { cesped: "Gespa (estació càlida)", almendro: "Ametller", olivo: "Olivera", vina: "Vinya (raïm de vi)",
                  citricos: "Cítrics", tomate_verano: "Tomàtiga d'estiu" },
      fases: { inicial: "inicial", desarrollo: "desenvolupament", media: "mitjana", final: "final", fuera: "fora de temporada",
               permanente: "permanent", sin_cultivo: "sense cultiu" },
      no_disponible: "Encara no disponible fora de les Balears.",
      sin_dato: "No hi ha cap punt de la graella a prop (mar?). Clica sobre terra.",
      punto: "Punt de la graella", altitud: "altitud", est_cercana: "estació SIAR més propera",
      fuera_dominio: "Fora de domini: l'altitud d'aquest punt ({a} m) queda fora del rang de les estacions amb què es va entrenar el model ({min}–{max} m). El resultat és orientatiu i no se'n coneix l'error.",
      estacion_aqui: "Ets a l'estació SIAR {c} ({n}). Les seves dades de la setmana es mostraran aquí a la fase 1b; mentrestant, consulta-les a SiAR:",
      ficha_siar: "web de SiAR",
      sem_pasada: "Setmana passada", sem_proxima: "Setmana que ve",
      et0_corr: "ET0 corregida", et0_om: "ET0 d'Open-Meteo sense corregir", lluvia: "Pluja",
      lluvia_ef: "d'aquesta, efectiva", et0_prev: "ET0 prevista (experimental)", et0_ref: "Referència: el normal d'aquesta setmana (climatologia)",
      error_semana: "error típic ≈ 10 %", error_prev: "experimental; error setmanal exploratori ≈ 9 %", error_ref: "error setmanal ≈ 12 %",
      aviso_om: "Open-Meteo sense corregir dona {p} respecte de l'ET0 corregida (a les Balears, de mitjana, +19 %).",
      aviso_lluvia: "La pluja és la d'Open-Meteo: reparteix la pluja en més dies que un pluviòmetre (estudi 05.1). Si tens pluviòmetre, fia-te'n més.",
      riego: "Reg", riego_pasada: "El que necessitava la setmana passada", riego_proxima_prev: "Per a la setmana que ve (amb la previsió, experimental)",
      riego_proxima_ref: "Per a la setmana que ve (amb el normal d'aquesta setmana)", neto: "net", bruto: "amb l'eficiència del reg",
      por_arbol: "per arbre o planta", total: "a la superfície", kc: "Kc", fase: "fase",
      sobrante: "Pluja de la setmana passada que queda al sòl per a la que ve: {v} mm (màxim {r} mm, l'aigua fàcilment utilitzable).",
      sin_cultivo: "El cultiu no és al camp aquests dies (fora de cicle).",
      incompleto: "Falten dades d'algun dia: no es pot calcular.",
      actualizado: "Dades calculades el {f} (setmana passada {a} a {b}; la que ve {c} a {d}).",
      error_carga: "No s'han pogut carregar les dades de la setmana."
    }
  };

  var lang = "es", datos = null, mapa = null, marcador = null, seleccion = null;

  function t(k, v) {
    var s = T[lang][k];
    if (s === undefined) s = T.es[k];
    if (v) Object.keys(v).forEach(function (x) { s = s.split("{" + x + "}").join(v[x]); });
    return s;
  }
  function $(id) { return document.getElementById(id); }
  function fmt(x, d) {
    if (x === null || x === undefined) return "—";
    return x.toLocaleString(lang === "ca" ? "ca-ES" : "es-ES", { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  function km(lat1, lon1, lat2, lon2) {
    var r = Math.PI / 180, p1 = lat1 * r, p2 = lat2 * r, dp = (lat2 - lat1) * r, dl = (lon2 - lon1) * r;
    var a = Math.sin(dp / 2) * Math.sin(dp / 2) + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) * Math.sin(dl / 2);
    return 2 * 6371 * Math.asin(Math.sqrt(a));
  }

  function traducir() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-t]").forEach(function (el) { el.textContent = t(el.getAttribute("data-t")); });
    document.querySelectorAll("[data-lang]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-lang") === lang)); });
    llenarCultivos();
    if (datos) {
      $("actualizado").textContent = t("actualizado", { f: datos.fecha_calculo, a: datos.dias_pasada[0], b: datos.dias_pasada[6],
                                                         c: datos.dias_proxima[0], d: datos.dias_proxima[6] });
    }
    pintar();
  }

  function llenarCultivos() {
    var sel = $("cultivo"), actual = sel.value || "olivo";
    sel.innerHTML = "";
    Object.keys(T[lang].cultivos).forEach(function (k) {
      var o = document.createElement("option");
      o.value = k; o.textContent = T[lang].cultivos[k];
      sel.appendChild(o);
    });
    sel.value = actual;
  }

  function eficiencia() {
    var s = $("sistema").value;
    if (s === "otra") return Math.min(100, Math.max(10, parseFloat($("eficiencia").value) || 85)) / 100;
    return Balance.EFICIENCIAS[s];
  }

  function superficie() {
    if (document.querySelector("input[name=area]:checked").value === "marco") {
      return (parseFloat($("marco_a").value) || 0) * (parseFloat($("marco_b").value) || 0);
    }
    return parseFloat($("sup").value) || 0;
  }

  function kcs(cultivo, cual) {
    var fase = $("fase").value;
    if (fase === "calendario") return datos.kc[cultivo][cual];
    var k = Balance.kcDeFase(datos.cultivos[cultivo], fase);
    return [k, k, k, k, k, k, k];
  }

  function puntoMasCercano(lat, lon) {
    var best = null, bd = Infinity;
    datos.puntos.forEach(function (p) { var d = km(lat, lon, p.lat, p.lon); if (d < bd) { bd = d; best = p; } });
    return { p: best, d: bd };
  }

  function seleccionar(lat, lon) {
    seleccion = { lat: lat, lon: lon };
    if (marcador) marcador.setLatLng([lat, lon]); else if (mapa) marcador = L.marker([lat, lon]).addTo(mapa);
    pintar();
  }

  function fila(et, valor, extra) {
    return "<tr><th scope='row'>" + et + "</th><td class='num'>" + valor + "</td><td class='nota'>" + (extra || "") + "</td></tr>";
  }

  function pintar() {
    var out = $("resultado");
    if (!datos || !seleccion) { out.innerHTML = "<p class='vacio'>" + t(datos ? "elige_punto" : "elige_punto") + "</p>"; return; }
    var lat = seleccion.lat, lon = seleccion.lon;
    if (lat < BBOX.sur || lat > BBOX.norte || lon < BBOX.oeste || lon > BBOX.este) {
      out.innerHTML = "<p class='aviso'>" + t("no_disponible") + "</p>"; return;
    }
    var m = puntoMasCercano(lat, lon);
    if (m.d > MAX_KM_PUNTO) { out.innerHTML = "<p class='aviso'>" + t("sin_dato") + "</p>"; return; }
    var p = m.p, cultivo = $("cultivo").value, cdef = datos.cultivos[cultivo], suelo = datos.suelos[$("suelo").value];
    var h = [];
    h.push("<p class='meta'>" + t("punto") + " " + p.lat.toFixed(2) + ", " + p.lon.toFixed(2) + " · " + t("altitud") + " " +
           fmt(p.alt, 0) + " m · " + t("est_cercana") + " " + esc(p.est) + " (" + esc(datos.estaciones[p.est].nombre) + ", " + fmt(p.dist_km, 1) + " km)</p>");
    Object.keys(datos.estaciones).forEach(function (c) {
      var e = datos.estaciones[c];
      if (km(lat, lon, e.lat, e.lon) <= KM_ESTACION) {
        h.push("<p class='info'>" + t("estacion_aqui", { c: esc(c), n: esc(e.nombre) }) +
               " <a href='https://servicio.mapa.gob.es/websiar/' rel='noopener'>" + t("ficha_siar") + "</a></p>");
      }
    });
    if (p.dominio !== "dentro") {
      var dm = datos.modelo.dominio_altitud_m;
      h.push("<p class='aviso'>" + t("fuera_dominio", { a: fmt(p.alt, 0), min: fmt(dm[0], 0), max: fmt(dm[1], 0) }) + "</p>");
    }
    var ePas = Balance.suma(p.et0_pasada), oPas = Balance.suma(p.om_pasada), lPas = Balance.suma(p.lluvia_pasada);
    var prevS = p.ahc_proxima || p.et0_proxima, refS = p.clim_proxima || p.ref_proxima;
    var ePrev = Balance.suma(prevS), eRef = Balance.suma(refS);
    var pe = Balance.lluviaEfectiva(p.lluvia_pasada, p.et0_pasada);
    h.push("<table class='res'><caption>" + t("sem_pasada") + " (" + datos.dias_pasada[0] + " – " + datos.dias_pasada[6] + ")</caption>");
    h.push(fila(t("et0_corr"), fmt(ePas, 1) + " mm", t("error_semana") + " (05.1)"));
    h.push(fila(t("et0_om"), fmt(oPas, 1) + " mm", ""));
    h.push(fila(t("lluvia"), fmt(lPas, 1) + " mm", t("lluvia_ef") + " " + fmt(pe, 1) + " mm"));
    h.push("</table>");
    if (ePas && oPas) {
      var pct = (oPas / ePas - 1) * 100;
      h.push("<p class='aviso suave'>" + t("aviso_om", { p: (pct >= 0 ? "+" : "") + fmt(pct, 0) + " %" }) + "</p>");
    }
    h.push("<p class='nota'>" + t("aviso_lluvia") + "</p>");
    h.push("<table class='res'><caption>" + t("sem_proxima") + " (" + datos.dias_proxima[0] + " – " + datos.dias_proxima[6] + ")</caption>");
    h.push(fila(t("et0_prev"), fmt(ePrev, 1) + " mm", t("error_prev") + " (04)"));
    h.push(fila(t("et0_ref"), fmt(eRef, 1) + " mm", t("error_ref")));
    h.push("</table>");

    var kp = kcs(cultivo, "pasada"), kn = kcs(cultivo, "proxima");
    var base = { et0Pasada: p.et0_pasada, kcPasada: kp, lluviaPasada: p.lluvia_pasada,
                 raw: Balance.raw(cdef, suelo), eficiencia: eficiencia(), superficieM2: superficie() };
    var rPrev = Balance.necesidad(Object.assign({}, base, { et0Proxima: prevS, kcProxima: kn }));
    var rRef = Balance.necesidad(Object.assign({}, base, { et0Proxima: refS, kcProxima: kn }));
    var faseTxt = $("fase").value === "calendario" ? T[lang].fases[datos.kc[cultivo].fase_proxima[0]] : t("fase_" + $("fase").value).toLowerCase();
    var kcMed = kn.filter(function (x) { return x !== null; });
    h.push("<h3>" + t("riego") + " · " + esc(T[lang].cultivos[cultivo]) + "</h3>");
    h.push("<p class='meta'>" + t("kc") + " " + (kcMed.length ? fmt(kcMed.reduce(function (a, b) { return a + b; }, 0) / kcMed.length, 2) : "—") +
           " · " + t("fase") + " " + esc(faseTxt) + "</p>");
    if (!kcMed.length) { h.push("<p class='info'>" + t("sin_cultivo") + "</p>"); out.innerHTML = h.join(""); return; }
    var porArbol = document.querySelector("input[name=area]:checked").value === "marco";
    var unidadL = porArbol ? t("por_arbol") : t("total");
    function bloque(titulo, neta, bruta, litros, clase) {
      return "<div class='riego " + (clase || "") + "'><p class='rt'>" + titulo + "</p><p class='rv'>" +
        (bruta === null ? t("incompleto") : fmt(bruta, 1) + " mm" + (litros !== null ? " · <b>" + fmt(litros, 0) + " L</b> " + unidadL : "")) +
        "</p><p class='nota'>" + t("neto") + " " + fmt(neta, 1) + " mm; " + t("bruto") + " " + fmt(base.eficiencia * 100, 0) + " %</p></div>";
    }
    h.push(bloque(t("riego_pasada"), rPrev.netaPasada, rPrev.brutaPasada, rPrev.litrosPasada, "pasada"));
    h.push(bloque(t("riego_proxima_prev"), rPrev.netaProxima, rPrev.brutaProxima, rPrev.litrosProxima, "experimental"));
    h.push(bloque(t("riego_proxima_ref"), rRef.netaProxima, rRef.brutaProxima, rRef.litrosProxima, ""));
    if (rPrev.sobrante !== null && rPrev.sobrante > 0) h.push("<p class='nota'>" + t("sobrante", { v: fmt(rPrev.sobrante, 1), r: fmt(base.raw, 0) }) + "</p>");
    out.innerHTML = h.join("");
  }

  function iniciarMapa() {
    if (typeof L === "undefined") return;
    mapa = L.map("mapa", { scrollWheelZoom: true }).setView([39.5, 2.9], 8);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18, attribution: "&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a>"
    }).addTo(mapa);
    mapa.on("click", function (e) {
      $("lat").value = e.latlng.lat.toFixed(4); $("lon").value = e.latlng.lng.toFixed(4);
      seleccionar(e.latlng.lat, e.latlng.lng);
    });
  }

  function pintarCapas() {
    if (!mapa || !datos) return;
    datos.puntos.forEach(function (p) {
      L.circleMarker([p.lat, p.lon], { radius: 3, weight: 0, fillOpacity: 0.7,
        fillColor: p.dominio === "dentro" ? "#2e7d32" : "#ef6c00", interactive: false }).addTo(mapa);
    });
    Object.keys(datos.estaciones).forEach(function (c) {
      var e = datos.estaciones[c];
      L.marker([e.lat, e.lon], { icon: L.divIcon({ className: "est", html: "▲", iconSize: [14, 14] }), title: c + " " + e.nombre })
        .addTo(mapa).on("click", function () { $("lat").value = e.lat; $("lon").value = e.lon; seleccionar(e.lat, e.lon); });
    });
  }

  function iniciar() {
    document.querySelectorAll("[data-lang]").forEach(function (b) {
      b.addEventListener("click", function () { lang = b.getAttribute("data-lang"); traducir(); });
    });
    ["cultivo", "fase", "suelo", "sistema", "eficiencia", "marco_a", "marco_b", "sup"].forEach(function (id) {
      $(id).addEventListener("input", pintar); $(id).addEventListener("change", pintar);
    });
    $("sistema").addEventListener("change", function () { $("ef_otra").hidden = $("sistema").value !== "otra"; });
    document.querySelectorAll("input[name=area]").forEach(function (r) {
      r.addEventListener("change", function () {
        var marco = document.querySelector("input[name=area]:checked").value === "marco";
        $("area_marco").hidden = !marco; $("area_sup").hidden = marco; pintar();
      });
    });
    $("cultivo").addEventListener("change", function () {
      var arbol = !!ARBOLES[$("cultivo").value];
      document.querySelector("input[name=area][value=" + (arbol ? "marco" : "superficie") + "]").checked = true;
      $("area_marco").hidden = !arbol; $("area_sup").hidden = arbol; pintar();
    });
    $("ir").addEventListener("click", function () {
      var la = parseFloat(String($("lat").value).replace(",", ".")), lo = parseFloat(String($("lon").value).replace(",", "."));
      if (isFinite(la) && isFinite(lo)) { seleccionar(la, lo); if (mapa) mapa.setView([la, lo], Math.max(mapa.getZoom(), 10)); }
    });
    iniciarMapa();
    llenarCultivos();
    fetch("data/ultimo.json", { credentials: "omit", cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) { datos = d; pintarCapas(); traducir(); })
      .catch(function () { $("resultado").innerHTML = "<p class='aviso'>" + t("error_carga") + "</p>"; });
    traducir();
  }

  document.addEventListener("DOMContentLoaded", iniciar);
})();
