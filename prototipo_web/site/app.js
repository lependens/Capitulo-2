/* Prototipo web Baleares: interfaz. Sin cookies, sin almacenamiento y sin enviar datos: todo se calcula aqui. */
(function () {
  "use strict";

  var BBOX = { oeste: 1.1, sur: 38.6, este: 4.4, norte: 40.15 };
  var MAX_KM_PUNTO = 4.5;      // mas lejos del punto de rejilla mas cercano: sin dato (mar)
  var KM_ESTACION = 1.0;       // a menos de esto, el punto es la estacion SIAR
  var ARBOLES = { almendro: 1, olivo: 1, vina: 1, citricos: 1 };
  var COLOR = { dentro: "#2e7d32", fuera_alto: "#e0b000", fuera_bajo: "#ef6c00" };
  var METODOS = ["a_lunes", "b_miercoles", "c_viernes", "d_clima", "e_pasada", "f_estimada"];
  var COLOR_MET = { a_lunes: "#1f5f8b", b_miercoles: "#2e7d32", c_viernes: "#7b3fa0", d_clima: "#8a8a8a",
                    e_pasada: "#b85c00", f_estimada: "#1d2a24" };

  var T = {
    es: {
      titulo: "Cuánto regar esta semana", subtitulo: "Baleares · prototipo gratuito, sin anuncios, sin cookies y sin datos personales",
      tab_riego: "Riego", tab_marcador: "¿Cómo acertamos?",
      lat: "Latitud", lon: "Longitud", ir: "Ir",
      ayuda_mapa: "Pincha en el mapa o escribe las coordenadas. Puntos verdes: dentro del rango del modelo; amarillos: por encima de 120 m (sin error conocido); naranjas: por debajo de 4 m; triángulos: estaciones SIAR.",
      tu_finca: "Tu finca", cultivo: "Cultivo", kc_modo: "Fase del cultivo", fase_calendario: "Según la fecha (calendario FAO-56)",
      fase_inicial: "Inicial", fase_desarrollo: "Desarrollo", fase_media: "Media (plena)", fase_final: "Final",
      fase_fuera: "Fuera de temporada / reposo", suelo: "Suelo", franco_arenoso: "Franco-arenoso", franco_arcilloso: "Franco-arcilloso",
      sistema: "Sistema de riego", goteo: "Goteo (eficiencia 90 %)", aspersion: "Aspersión (75 %)",
      superficie_riego: "Superficie / a manta (60 %)", otra: "Otra eficiencia…", eficiencia: "Eficiencia (%)",
      marco: "Marco de plantación", superficie: "Superficie", elige_punto: "Elige un punto de Baleares en el mapa.",
      honestidad_t: "Lo que debes saber",
      h1: "La ET0 de una semana tiene un error medio de un 7–8 % en Baleares. No es igual en todas partes: es sobre todo un sesgo propio de cada sitio, y lejos de las estaciones (por ejemplo, en Menorca) puede ser mayor. Más allá de eso, lo que más se equivoca es la lluvia y el Kc.",
      h6: "El sesgo del modelo cambió de signo en 2026; lo vigilamos semana a semana en «¿Cómo acertamos?» y lo recalibraremos si hace falta.",
      h2: "La previsión es la ET0 prevista por Open-Meteo corregida con un coeficiente mensual; es experimental hasta que el estudio 04 (fase B) la valide. Cada día se actualiza: los días ya pasados se sustituyen por la estimación.",
      h3: "Open-Meteo sin corregir sobreestima la ET0 un ~19 % en Baleares (estudio 01); los riegos «inteligentes» que lo usan riegan de más.",
      h4: "Son necesidades netas a plena dotación con Kc tabulados de FAO-56. Es una herramienta de apoyo: no sustituye al asesoramiento técnico.",
      h5: "Fuera de Baleares no hay error conocido: todavía no está disponible.",
      fuentes: "Fuentes y licencias", f_siar: "datos de las estaciones y referencia de entrenamiento.",
      f_om: "API gratuita de uso no comercial. Por eso no hay anuncios ni cobro.",
      f_ecmwf: "y los demás modelos meteorológicos que sirve Open-Meteo.", f_ne: "(línea de costa, dominio público).",
      f_osm: "(mapa)", f_fao: "Crop evapotranspiration, Kc de los cultivos.",
      f_ef: "Eficiencias orientativas: FAO, Irrigation Water Management, Training manual 4 (1989).",
      f_proy: "Proyecto ET0 (TFG/TFM de Josep):",
      privacidad: "Esta página no usa cookies ni analítica y todo se calcula en tu navegador; el único formulario es el alta voluntaria en el boletín, que va directa a Brevo. El mapa descarga teselas de OpenStreetMap y la biblioteca Leaflet de unpkg.com.",
      cultivos: { cesped: "Césped (estación cálida)", almendro: "Almendro", olivo: "Olivo", vina: "Viña (uva de vino)",
                  citricos: "Cítricos", tomate_verano: "Tomate de verano" },
      fases: { inicial: "inicial", desarrollo: "desarrollo", media: "media", final: "final", fuera: "fuera de temporada",
               permanente: "permanente", sin_cultivo: "sin cultivo" },
      no_disponible: "Todavía no disponible fuera de Baleares.",
      sin_dato: "No hay punto de la rejilla cerca (¿mar?). Pincha sobre tierra.",
      punto: "Punto de la rejilla", altitud: "altitud", est_cercana: "estación SIAR más cercana",
      fuera_alto: "Aquí no tenemos estaciones para comprobarlo. En la península, el modelo sin altitud mantiene un error parecido hasta los ~1.000 m, pero en Baleares no lo hemos verificado ({a} m).",
      fuera_bajo: "Fuera de dominio: la altitud de este punto ({a} m) queda por debajo de la de las estaciones de entrenamiento ({min} m). El resultado es orientativo y su error no se conoce.",
      estacion_aqui: "Estación SIAR {c} ({n}). La semana pasada muestra los datos de la propia estación, no el modelo.",
      atrib_siar: "Datos: SiAR, Ministerio de Agricultura, Pesca y Alimentación (ET0 que publica SIAR, EtPMon), leídos de su API por la sonda del proyecto.",
      siar_incompleta: "SIAR aún no ha publicado todos los días de la semana pasada en esta estación; se muestra el modelo.",
      sem_pasada: "Semana pasada", esta_semana: "Esta semana",
      et0_corr: "ET0 estimada", et0_siar: "ET0 de SIAR (estación)", et0_om: "ET0 de Open-Meteo sin corregir", lluvia: "Lluvia",
      lluvia_siar: "Lluvia (pluviómetro SIAR)",
      lluvia_ef: "de ella, efectiva", v_lunes: "Previsión del lunes", v_hoy: "Actualizada hoy",
      v_hoy_det: "{e} días estimados + {p} previstos", ref: "Lo normal en esta semana (climatología)",
      error_semana: "error típico ≈ 7–8 % de media en Baleares (05.1)", error_prev: "experimental; error semanal exploratorio ≈ 9 % (04)",
      error_hoy: "cuanto más avanza la semana, menos se equivoca (ver «¿Cómo acertamos?»)", error_ref: "error semanal ≈ 12 %",
      sin_error: "sin error conocido", medido: "medido",
      no_lunes: "No hay emisión del lunes de esta semana.",
      aviso_om: "Open-Meteo sin corregir da {p} respecto a la ET0 estimada (en Baleares, de media, +19 %).",
      aviso_lluvia: "La lluvia es la de Open-Meteo: reparte la lluvia en más días que un pluviómetro (estudio 05.1). Si tienes pluviómetro, fíate más de él.",
      riego: "Riego", riego_pasada: "Lo que necesitaba la semana pasada", riego_lunes: "Esta semana, con la previsión del lunes",
      riego_hoy: "Esta semana, actualizada hoy", riego_ref: "Esta semana, con lo normal", neto: "neto", bruto: "con la eficiencia del riego",
      por_arbol: "por árbol o planta", total: "en la superficie", kc: "Kc", fase: "fase",
      nota_riego_semana: "Riego de la semana = ETc de lunes a domingo − lluvia de la semana pasada que queda en el suelo ({s} mm) − lluvia efectiva de los días ya pasados (la prevista no se cuenta).",
      sin_cultivo: "El cultivo no está en campo estos días (fuera de ciclo).",
      incompleto: "Faltan datos de algún día: no se puede calcular.",
      actualizado: "Calculado el {f} · semana pasada {a} a {b} · esta semana {c} a {d}.",
      error_carga: "No se han podido cargar los datos.",
      m_titulo: "¿Cómo acertamos?",
      m_aviso: "Descriptivo, pocas semanas; la evaluación formal es el estudio 04.",
      m_verdad: "Solo en las 9 estaciones SIAR, que es donde hay verdad: la ET0 que publica SIAR (EtPMon), leída de su API cada hora por la sonda O1 del proyecto (la última lectura de cada día). Una semana se puntúa en una estación solo si SIAR tiene los 7 días.",
      m_error: "Error = media del error absoluto de la suma semanal (lunes–domingo) entre estaciones, en mm y en % de la suma real media.",
      m_metodos: { a_lunes: "Previsión del lunes", b_miercoles: "Actualizada el miércoles", c_viernes: "Actualizada el viernes",
                   d_clima: "Climatología", e_pasada: "Como la semana pasada", f_estimada: "Estimación al acabar la semana" },
      m_desc: { a_lunes: "7 días previstos (ET0 prevista × AHC)", b_miercoles: "2 estimados + 5 previstos",
                c_viernes: "4 estimados + 3 previstos", d_clima: "media 2004–2019 de esa semana",
                e_pasada: "la estimación de la semana anterior", f_estimada: "la estimación con los 7 días ya pasados" },
      m_acum: "Acumulado desde el inicio", m_semanas: "Por semanas", m_ajuste: "Cuánto baja el error al ajustar a mitad de semana",
      m_ajuste_det: "Solo las semanas y estaciones con las tres versiones ({n}).", m_metodo: "Método", m_n: "n",
      m_semana: "Semana", m_real: "Real (media)", m_nada: "Todavía no hay ninguna semana cerrada con las tres versiones en las estaciones. El registro diario empezó el {d}; la primera semana completa se puntuará en cuanto SIAR publique su domingo.",
      m_sin: "sin verdad completa: {e}", m_grafico: "Error de la semana (%) por método",
      m_actualizado: "Calculado el {f}; último día de SIAR leído: {u}.", m_loso: "Marcador sin la propia estación desde el {d}: en cada estación, la estimación se hace con un modelo entrenado sin ella y con la IDW de las demás (antes de esa fecha, con ella; es optimista).", m_loso_no: "Hasta ahora la estimación de las estaciones incluye la propia estación: el marcador es optimista."
    },
    ca: {
      titulo: "Quant regar aquesta setmana", subtitulo: "Balears · prototip gratuït, sense anuncis, sense galetes i sense dades personals",
      tab_riego: "Reg", tab_marcador: "Com encertam?",
      lat: "Latitud", lon: "Longitud", ir: "Anar",
      ayuda_mapa: "Clica al mapa o escriu les coordenades. Punts verds: dins el rang del model; grocs: per damunt de 120 m (sense error conegut); taronja: per davall de 4 m; triangles: estacions SIAR.",
      tu_finca: "La teva finca", cultivo: "Cultiu", kc_modo: "Fase del cultiu", fase_calendario: "Segons la data (calendari FAO-56)",
      fase_inicial: "Inicial", fase_desarrollo: "Desenvolupament", fase_media: "Mitjana (plena)", fase_final: "Final",
      fase_fuera: "Fora de temporada / repòs", suelo: "Sòl", franco_arenoso: "Franc-arenós", franco_arcilloso: "Franc-argilós",
      sistema: "Sistema de reg", goteo: "Degoteig (eficiència 90 %)", aspersion: "Aspersió (75 %)",
      superficie_riego: "Superfície / a manta (60 %)", otra: "Una altra eficiència…", eficiencia: "Eficiència (%)",
      marco: "Marc de plantació", superficie: "Superfície", elige_punto: "Tria un punt de les Balears al mapa.",
      honestidad_t: "El que has de saber",
      h1: "L'ET0 d'una setmana té un error mitjà d'un 7–8 % a les Balears. No és igual a tot arreu: és sobretot un biaix propi de cada lloc, i lluny de les estacions (per exemple, a Menorca) pot ser més gran. Més enllà d'això, el que més s'equivoca és la pluja i el Kc.",
      h6: "El biaix del model va canviar de signe el 2026; el vigilam setmana a setmana a «Com encertam?» i el recalibrarem si cal.",
      h2: "La previsió és l'ET0 prevista per Open-Meteo corregida amb un coeficient mensual; és experimental fins que l'estudi 04 (fase B) la validi. S'actualitza cada dia: els dies ja passats se substitueixen per l'estimació.",
      h3: "Open-Meteo sense corregir sobreestima l'ET0 un ~19 % a les Balears (estudi 01); els regs «intel·ligents» que l'empren reguen de més.",
      h4: "Són necessitats netes a plena dotació amb Kc tabulats de FAO-56. És una eina de suport: no substitueix l'assessorament tècnic.",
      h5: "Fora de les Balears no hi ha error conegut: encara no està disponible.",
      fuentes: "Fonts i llicències", f_siar: "dades de les estacions i referència d'entrenament.",
      f_om: "API gratuïta d'ús no comercial. Per això no hi ha anuncis ni cobrament.",
      f_ecmwf: "i els altres models meteorològics que serveix Open-Meteo.", f_ne: "(línia de costa, domini públic).",
      f_osm: "(mapa)", f_fao: "Crop evapotranspiration, Kc dels cultius.",
      f_ef: "Eficiències orientatives: FAO, Irrigation Water Management, Training manual 4 (1989).",
      f_proy: "Projecte ET0 (TFG/TFM d'en Josep):",
      privacidad: "Aquesta pàgina no fa servir galetes ni analítica i tot es calcula al teu navegador; l'únic formulari és l'alta voluntària al butlletí, que va directa a Brevo. El mapa descarrega tessel·les d'OpenStreetMap i la biblioteca Leaflet d'unpkg.com.",
      cultivos: { cesped: "Gespa (estació càlida)", almendro: "Ametller", olivo: "Olivera", vina: "Vinya (raïm de vi)",
                  citricos: "Cítrics", tomate_verano: "Tomàtiga d'estiu" },
      fases: { inicial: "inicial", desarrollo: "desenvolupament", media: "mitjana", final: "final", fuera: "fora de temporada",
               permanente: "permanent", sin_cultivo: "sense cultiu" },
      no_disponible: "Encara no disponible fora de les Balears.",
      sin_dato: "No hi ha cap punt de la graella a prop (mar?). Clica sobre terra.",
      punto: "Punt de la graella", altitud: "altitud", est_cercana: "estació SIAR més propera",
      fuera_alto: "Aquí no tenim estacions per comprovar-ho. A la península, el model sense altitud manté un error semblant fins als ~1.000 m, però a les Balears no ho hem verificat ({a} m).",
      fuera_bajo: "Fora de domini: l'altitud d'aquest punt ({a} m) queda per davall de la de les estacions d'entrenament ({min} m). El resultat és orientatiu i no se'n coneix l'error.",
      estacion_aqui: "Estació SIAR {c} ({n}). La setmana passada mostra les dades de la mateixa estació, no el model.",
      atrib_siar: "Dades: SiAR, Ministeri d'Agricultura, Pesca i Alimentació (ET0 que publica SIAR, EtPMon), llegides de la seva API per la sonda del projecte.",
      siar_incompleta: "SIAR encara no ha publicat tots els dies de la setmana passada en aquesta estació; es mostra el model.",
      sem_pasada: "Setmana passada", esta_semana: "Aquesta setmana",
      et0_corr: "ET0 estimada", et0_siar: "ET0 de SIAR (estació)", et0_om: "ET0 d'Open-Meteo sense corregir", lluvia: "Pluja",
      lluvia_siar: "Pluja (pluviòmetre SIAR)",
      lluvia_ef: "d'aquesta, efectiva", v_lunes: "Previsió del dilluns", v_hoy: "Actualitzada avui",
      v_hoy_det: "{e} dies estimats + {p} previstos", ref: "El normal d'aquesta setmana (climatologia)",
      error_semana: "error típic ≈ 7–8 % de mitjana a les Balears (05.1)", error_prev: "experimental; error setmanal exploratori ≈ 9 % (04)",
      error_hoy: "com més avança la setmana, menys s'equivoca (vegeu «Com encertam?»)", error_ref: "error setmanal ≈ 12 %",
      sin_error: "sense error conegut", medido: "mesurat",
      no_lunes: "No hi ha emissió del dilluns d'aquesta setmana.",
      aviso_om: "Open-Meteo sense corregir dona {p} respecte de l'ET0 estimada (a les Balears, de mitjana, +19 %).",
      aviso_lluvia: "La pluja és la d'Open-Meteo: reparteix la pluja en més dies que un pluviòmetre (estudi 05.1). Si tens pluviòmetre, fia-te'n més.",
      riego: "Reg", riego_pasada: "El que necessitava la setmana passada", riego_lunes: "Aquesta setmana, amb la previsió del dilluns",
      riego_hoy: "Aquesta setmana, actualitzada avui", riego_ref: "Aquesta setmana, amb el normal", neto: "net", bruto: "amb l'eficiència del reg",
      por_arbol: "per arbre o planta", total: "a la superfície", kc: "Kc", fase: "fase",
      nota_riego_semana: "Reg de la setmana = ETc de dilluns a diumenge − pluja de la setmana passada que queda al sòl ({s} mm) − pluja efectiva dels dies ja passats (la prevista no es compta).",
      sin_cultivo: "El cultiu no és al camp aquests dies (fora de cicle).",
      incompleto: "Falten dades d'algun dia: no es pot calcular.",
      actualizado: "Calculat el {f} · setmana passada {a} a {b} · aquesta setmana {c} a {d}.",
      error_carga: "No s'han pogut carregar les dades.",
      m_titulo: "Com encertam?",
      m_aviso: "Descriptiu, poques setmanes; l'avaluació formal és l'estudi 04.",
      m_verdad: "Només a les 9 estacions SIAR, que és on hi ha veritat: l'ET0 que publica SIAR (EtPMon), llegida de la seva API cada hora per la sonda O1 del projecte (la darrera lectura de cada dia). Una setmana es puntua en una estació només si SIAR té els 7 dies.",
      m_error: "Error = mitjana de l'error absolut de la suma setmanal (dilluns–diumenge) entre estacions, en mm i en % de la suma real mitjana.",
      m_metodos: { a_lunes: "Previsió del dilluns", b_miercoles: "Actualitzada el dimecres", c_viernes: "Actualitzada el divendres",
                   d_clima: "Climatologia", e_pasada: "Com la setmana passada", f_estimada: "Estimació en acabar la setmana" },
      m_desc: { a_lunes: "7 dies previstos (ET0 prevista × AHC)", b_miercoles: "2 estimats + 5 previstos",
                c_viernes: "4 estimats + 3 previstos", d_clima: "mitjana 2004–2019 d'aquesta setmana",
                e_pasada: "l'estimació de la setmana anterior", f_estimada: "l'estimació amb els 7 dies ja passats" },
      m_acum: "Acumulat des de l'inici", m_semanas: "Per setmanes", m_ajuste: "Quant baixa l'error en ajustar a mitja setmana",
      m_ajuste_det: "Només les setmanes i estacions amb les tres versions ({n}).", m_metodo: "Mètode", m_n: "n",
      m_semana: "Setmana", m_real: "Real (mitjana)", m_nada: "Encara no hi ha cap setmana tancada amb les tres versions a les estacions. El registre diari va començar el {d}; la primera setmana completa es puntuarà quan SIAR publiqui el seu diumenge.",
      m_sin: "sense veritat completa: {e}", m_grafico: "Error de la setmana (%) per mètode",
      m_actualizado: "Calculat el {f}; darrer dia de SIAR llegit: {u}.", m_loso: "Marcador sense la mateixa estació des del {d}: a cada estació, l'estimació es fa amb un model entrenat sense ella i amb la IDW de les altres (abans d'aquesta data, amb ella; és optimista).", m_loso_no: "Fins ara l'estimació de les estacions inclou la mateixa estació: el marcador és optimista."
    }
  };

  var lang = "es", datos = null, marc = null, mapa = null, marcador = null, seleccion = null;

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
                                                         c: datos.dias_semana[0], d: datos.dias_semana[6] });
    }
    pintar();
    pintarMarcador();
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

  function puntoDe(lat, lon) {
    // la estacion SIAR si estas a menos de KM_ESTACION; si no, el punto de rejilla mas cercano
    var best = null, bd = Infinity, est = null;
    datos.puntos.forEach(function (p) {
      if (p.id.indexOf("IB") === 0) {
        var e = datos.estaciones[p.id];
        if (e && km(lat, lon, e.lat, e.lon) <= KM_ESTACION) est = p;
        return;
      }
      var d = km(lat, lon, p.lat, p.lon); if (d < bd) { bd = d; best = p; }
    });
    return { p: est || best, d: est ? 0 : bd };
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
    if (!out) return;
    if (!datos || !seleccion) { out.innerHTML = "<p class='vacio'>" + t("elige_punto") + "</p>"; return; }
    var lat = seleccion.lat, lon = seleccion.lon;
    if (lat < BBOX.sur || lat > BBOX.norte || lon < BBOX.oeste || lon > BBOX.este) {
      out.innerHTML = "<p class='aviso'>" + t("no_disponible") + "</p>"; return;
    }
    var m = puntoDe(lat, lon);
    if (!m.p || m.d > MAX_KM_PUNTO) { out.innerHTML = "<p class='aviso'>" + t("sin_dato") + "</p>"; return; }
    var p = m.p, cultivo = $("cultivo").value, cdef = datos.cultivos[cultivo], suelo = datos.suelos[$("suelo").value];
    var esEst = p.id.indexOf("IB") === 0, conError = p.dominio === "dentro";
    var dm = datos.modelo.dominio_altitud_m, h = [];
    if (esEst) {
      h.push("<p class='info'>" + t("estacion_aqui", { c: esc(p.id), n: esc(datos.estaciones[p.id].nombre) }) + "</p>");
    } else {
      h.push("<p class='meta'>" + t("punto") + " " + p.lat.toFixed(2) + ", " + p.lon.toFixed(2) + " · " + t("altitud") + " " +
             fmt(p.alt, 0) + " m · " + t("est_cercana") + " " + esc(p.est) + " (" + esc(datos.estaciones[p.est].nombre) + ", " + fmt(p.dist_km, 1) + " km)</p>");
    }
    if (p.dominio === "fuera_alto") h.push("<p class='aviso amarillo'>" + t("fuera_alto", { a: fmt(p.alt, 0), max: fmt(dm[1], 0) }) + "</p>");
    if (p.dominio === "fuera_bajo") h.push("<p class='aviso'>" + t("fuera_bajo", { a: fmt(p.alt, 0), min: fmt(dm[0], 0) }) + "</p>");
    function err(txt) { return conError ? txt : t("sin_error"); }

    // semana pasada: SIAR en las estaciones (si esta completa), el modelo en el resto
    var siar = esEst && p.siar_pasada && p.siar_pasada.completa ? p.siar_pasada : null;
    var et0Pas = siar ? siar.et0 : p.et0_pasada;
    var llPas = siar ? siar.lluvia.map(function (x) { return x === null ? 0 : x; }) : p.lluvia_pasada;
    var ePas = Balance.suma(et0Pas), oPas = Balance.suma(p.om_pasada), lPas = Balance.suma(llPas);
    var pe = Balance.lluviaEfectiva(llPas, et0Pas);
    h.push("<table class='res'><caption>" + t("sem_pasada") + " (" + datos.dias_pasada[0] + " – " + datos.dias_pasada[6] + ")</caption>");
    if (siar) {
      h.push(fila(t("et0_siar"), fmt(ePas, 1) + " mm", t("medido")));
      h.push(fila(t("lluvia_siar"), fmt(lPas, 1) + " mm", t("lluvia_ef") + " " + fmt(pe, 1) + " mm"));
    } else {
      h.push(fila(t("et0_corr"), fmt(ePas, 1) + " mm", err(t("error_semana"))));
      h.push(fila(t("et0_om"), fmt(oPas, 1) + " mm", ""));
      h.push(fila(t("lluvia"), fmt(lPas, 1) + " mm", t("lluvia_ef") + " " + fmt(pe, 1) + " mm"));
    }
    h.push("</table>");
    if (siar) h.push("<p class='nota'>" + t("atrib_siar") + "</p>");
    else {
      if (esEst) h.push("<p class='nota'>" + t("siar_incompleta") + "</p>");
      if (ePas && oPas) {
        var pct = (oPas / ePas - 1) * 100;
        h.push("<p class='aviso suave'>" + t("aviso_om", { p: (pct >= 0 ? "+" : "") + fmt(pct, 0) + " %" }) + "</p>");
      }
      h.push("<p class='nota'>" + t("aviso_lluvia") + "</p>");
    }

    // esta semana
    var tipos = p.semana_hoy_tipo || [];
    var nEst = tipos.filter(function (x) { return x === "est"; }).length;
    var nPrev = tipos.filter(function (x) { return x === "prev"; }).length;
    var sLun = p.semana_lunes ? Balance.suma(p.semana_lunes) : null, sHoy = Balance.suma(p.semana_hoy), sRef = Balance.suma(p.clim_semana);
    h.push("<table class='res'><caption>" + t("esta_semana") + " (" + datos.dias_semana[0] + " – " + datos.dias_semana[6] + ")</caption>");
    h.push(fila(t("v_lunes"), p.semana_lunes ? fmt(sLun, 1) + " mm" : "—", p.semana_lunes ? err(t("error_prev")) : t("no_lunes")));
    h.push(fila(t("v_hoy") + "<br><span class='nota'>" + t("v_hoy_det", { e: nEst, p: nPrev }) + "</span>", fmt(sHoy, 1) + " mm", err(t("error_hoy"))));
    h.push(fila(t("ref"), fmt(sRef, 1) + " mm", err(t("error_ref"))));
    h.push("</table>");

    // riego
    var kp = kcs(cultivo, "pasada"), kn = kcs(cultivo, "proxima");
    var base = { et0Pasada: et0Pas, kcPasada: kp, lluviaPasada: llPas, raw: Balance.raw(cdef, suelo),
                 eficiencia: eficiencia(), superficieM2: superficie() };
    var rPas = Balance.necesidad(Object.assign({}, base, { et0Proxima: et0Pas, kcProxima: kp }));
    function sem(et0, lluvia) {
      if (!et0) return null;
      return Balance.semanaEnCurso(Object.assign({}, base, { et0Semana: et0, kcSemana: kn, lluviaSemana: lluvia }));
    }
    var rLun = sem(p.semana_lunes, null), rHoy = sem(p.semana_hoy, p.lluvia_semana), rRef = sem(p.clim_semana, null);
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
        (bruta === null || bruta === undefined ? t("incompleto") : fmt(bruta, 1) + " mm" + (litros !== null ? " · <b>" + fmt(litros, 0) + " L</b> " + unidadL : "")) +
        "</p><p class='nota'>" + t("neto") + " " + fmt(neta, 1) + " mm; " + t("bruto") + " " + fmt(base.eficiencia * 100, 0) + " %</p></div>";
    }
    h.push(bloque(t("riego_hoy"), rHoy && rHoy.neta, rHoy && rHoy.bruta, rHoy && rHoy.litros, "hoy"));
    if (rLun) h.push(bloque(t("riego_lunes"), rLun.neta, rLun.bruta, rLun.litros, "experimental"));
    h.push(bloque(t("riego_ref"), rRef && rRef.neta, rRef && rRef.bruta, rRef && rRef.litros, ""));
    h.push(bloque(t("riego_pasada"), rPas.netaPasada, rPas.brutaPasada, rPas.litrosPasada, "pasada"));
    if (rHoy && rHoy.sobrante !== null) h.push("<p class='nota'>" + t("nota_riego_semana", { s: fmt(rHoy.sobrante, 1) }) + "</p>");
    out.innerHTML = h.join("");
  }

  // ------------------------------------------------------------ marcador
  function grafico(semanas) {
    var W = 560, H = 220, ml = 44, mr = 10, mt = 10, mb = 30, maxv = 0, pts = {};
    METODOS.forEach(function (m) {
      pts[m] = semanas.map(function (s, i) { var v = s.metodos[m].pct; if (v !== null && v > maxv) maxv = v; return [i, v]; });
    });
    if (!maxv) return "";
    maxv = Math.ceil(maxv / 5) * 5;
    var n = semanas.length;
    var x = function (i) { return ml + (n === 1 ? (W - ml - mr) / 2 : i * (W - ml - mr) / (n - 1)); };
    var y = function (v) { return mt + (H - mt - mb) * (1 - v / maxv); };
    var s = "<svg viewBox='0 0 " + W + " " + H + "' class='grafico' role='img' aria-label='" + esc(t("m_grafico")) + "'>";
    for (var g = 0; g <= maxv; g += 5) {
      s += "<line x1='" + ml + "' x2='" + (W - mr) + "' y1='" + y(g) + "' y2='" + y(g) + "' class='rej'/>" +
           "<text x='" + (ml - 6) + "' y='" + (y(g) + 4) + "' text-anchor='end'>" + g + " %</text>";
    }
    semanas.forEach(function (sm, i) {
      s += "<text x='" + x(i) + "' y='" + (H - 10) + "' text-anchor='middle'>" + sm.lunes.slice(5) + "</text>";
    });
    METODOS.forEach(function (m) {
      var seg = pts[m].filter(function (q) { return q[1] !== null; });
      if (!seg.length) return;
      if (seg.length > 1) s += "<polyline fill='none' stroke='" + COLOR_MET[m] + "' stroke-width='2' points='" +
        seg.map(function (q) { return x(q[0]) + "," + y(q[1]); }).join(" ") + "'/>";
      seg.forEach(function (q) { s += "<circle cx='" + x(q[0]) + "' cy='" + y(q[1]) + "' r='4' fill='" + COLOR_MET[m] + "'><title>" +
        esc(T[lang].m_metodos[m]) + ": " + fmt(q[1], 1) + " %</title></circle>"; });
    });
    s += "</svg><p class='leyenda'>" + METODOS.map(function (m) {
      return "<span><i style='background:" + COLOR_MET[m] + "'></i>" + esc(T[lang].m_metodos[m]) + "</span>";
    }).join("") + "</p>";
    return s;
  }

  function pintarMarcador() {
    var el = $("marcador");
    if (!el) return;
    var h = ["<h2>" + t("m_titulo") + "</h2>", "<p class='aviso'>" + t("m_aviso") + "</p>",
             "<p>" + t("m_verdad") + "</p>", "<p class='nota'>" + t("m_error") + "</p>"];
    if (!marc) { el.innerHTML = h.join(""); return; }
    h.push("<p class='info'>" + (marc.sin_propia_estacion_desde ? t("m_loso", { d: marc.sin_propia_estacion_desde }) : t("m_loso_no")) + "</p>");
    function celda(r) { return r && r.n ? fmt(r.mae_mm, 2) + " mm · " + fmt(r.pct, 1) + " %" : "—"; }
    var hayAlgo = METODOS.some(function (m) { return marc.acumulado[m] && marc.acumulado[m].n; });
    h.push("<h3>" + t("m_acum") + "</h3><table class='res'><thead><tr><th>" + t("m_metodo") + "</th><th></th><th class='num'>" +
           t("m_n") + "</th><th class='num'>MAE</th></tr></thead><tbody>");
    METODOS.forEach(function (m) {
      var r = marc.acumulado[m] || {};
      h.push("<tr><th scope='row'><i class='punto' style='background:" + COLOR_MET[m] + "'></i>" + T[lang].m_metodos[m] +
             "</th><td class='nota'>" + T[lang].m_desc[m] + "</td><td class='num'>" + (r.n || 0) + "</td><td class='num'>" + celda(r) + "</td></tr>");
    });
    h.push("</tbody></table>");
    var aj = marc.ajuste_mitad_semana;
    h.push("<h3>" + t("m_ajuste") + "</h3>");
    if (aj) {
      h.push("<p class='nota'>" + t("m_ajuste_det", { n: aj.n }) + "</p><table class='res'><tbody>");
      ["a_lunes", "b_miercoles", "c_viernes"].forEach(function (m) {
        h.push("<tr><th scope='row'>" + T[lang].m_metodos[m] + "</th><td class='num'>" + celda(aj[m]) + "</td></tr>");
      });
      h.push("</tbody></table>");
    } else {
      h.push("<p class='info'>" + t("m_nada", { d: marc.registro_desde || "—" }) + "</p>");
    }
    if (marc.semanas.length) {
      h.push("<h3>" + t("m_semanas") + "</h3>");
      if (hayAlgo) h.push("<p class='nota'>" + t("m_grafico") + "</p>" + grafico(marc.semanas));
      h.push("<div class='tabla-ancha'><table class='res'><thead><tr><th>" + t("m_semana") + "</th><th class='num'>" + t("m_real") + "</th>");
      METODOS.forEach(function (m) { h.push("<th class='num'>" + T[lang].m_metodos[m] + "</th>"); });
      h.push("</tr></thead><tbody>");
      marc.semanas.slice().reverse().forEach(function (s) {
        var real = null;
        METODOS.forEach(function (m) { if (s.metodos[m].real_media_mm !== null && real === null) real = s.metodos[m].real_media_mm; });
        h.push("<tr><th scope='row'>" + s.lunes + " – " + s.domingo.slice(5) +
               (s.sin_verdad_completa.length ? "<br><span class='nota'>" + t("m_sin", { e: s.sin_verdad_completa.join(", ") }) + "</span>" : "") +
               "</th><td class='num'>" + (real === null ? "—" : fmt(real, 1) + " mm") + "</td>");
        METODOS.forEach(function (m) {
          var r = s.metodos[m];
          h.push("<td class='num'>" + (r.n ? fmt(r.mae_mm, 2) + " mm<br>" + fmt(r.pct, 1) + " % <span class='nota'>(" + r.n + ")</span>" : "—") + "</td>");
        });
        h.push("</tr>");
      });
      h.push("</tbody></table></div>");
    }
    h.push("<p class='nota'>" + t("m_actualizado", { f: marc.hoy, u: marc.verdad.ultimo_dia || "—" }) + "</p>");
    el.innerHTML = h.join("");
  }

  function cambiarPestana(nombre) {
    $("tab_riego").setAttribute("aria-selected", String(nombre === "riego"));
    $("tab_marcador").setAttribute("aria-selected", String(nombre === "marcador"));
    $("vista_riego").hidden = nombre !== "riego";
    $("marcador").hidden = nombre !== "marcador";
    if (nombre === "riego" && mapa) setTimeout(function () { mapa.invalidateSize(); }, 0);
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
      if (p.id.indexOf("IB") === 0) return;
      L.circleMarker([p.lat, p.lon], { radius: 3, weight: 0, fillOpacity: 0.85,
        fillColor: COLOR[p.dominio] || "#999", interactive: false }).addTo(mapa);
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
    $("tab_riego").addEventListener("click", function () { cambiarPestana("riego"); });
    $("tab_marcador").addEventListener("click", function () { cambiarPestana("marcador"); });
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
    if (location.hash === "#marcador") cambiarPestana("marcador");
    iniciarMapa();
    llenarCultivos();
    var opts = { credentials: "omit", cache: "no-cache" };
    fetch("data/ultimo.json", opts)
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) { datos = d; pintarCapas(); traducir(); })
      .catch(function () { $("resultado").innerHTML = "<p class='aviso'>" + t("error_carga") + "</p>"; });
    fetch("data/marcador.json", opts)
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) { marc = d; pintarMarcador(); })
      .catch(function () { pintarMarcador(); });
    traducir();
  }

  document.addEventListener("DOMContentLoaded", iniciar);
})();
