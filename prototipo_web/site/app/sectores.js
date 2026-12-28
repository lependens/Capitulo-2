/* Riego por sectores de «Mis parcelas»: de la necesidad semanal (balance.js) a horas de riego.
 * Se ejecuta en el navegador y en los tests con node. No cambia el balance: lo usa.
 *  - Goteo: litros por planta = mm brutos x (filas x plantas); caudal = goteros x L/h.
 *  - Aspersion: el marco es el de los aspersores; caudal = L/h de cada uno.
 *  - A manta: superficie del sector (m2) y caudal total (m3/h).
 *  - Copa: el Kc de los arboles baja si la copa cubre menos suelo que el de la tabla (cultivos.js).
 *  - Riego ya apuntado esta semana: se descuenta (en mm brutos) y lo que falta se reparte en los dias que quedan.
 *    Lo regado la semana pasada no entra: se supone que cubrio lo que tocaba, como en la pagina de datos.
 *  - Horas de cada riego = litros / caudal / numero de riegos de la semana, redondeadas a 5 minutos
 *    (a 1 minuto si son menos de 30: en riegos cortos, 5 minutos de mas pueden ser el doble de agua).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("../balance.js"), require("./cultivos.js"));
  else root.Sectores = factory(root.Balance, root.Cultivos);
})(typeof self !== "undefined" ? self : this, function (Balance, Cultivos) {
  "use strict";

  var REGIONES = {
    baleares: { bbox: { oeste: 1.1, sur: 38.6, este: 4.4, norte: 40.15 }, maxKm: 4.5, dir: "../data/" },
    peninsula: { bbox: { oeste: -7.7, sur: 35.8, este: -1.4, norte: 40.6 }, maxKm: 8.0, dir: "../data/peninsula/" }
  };
  var KM_ESTACION = 1.0;
  var MM_MINIMO = 1;            // por debajo de 1 mm en toda la semana no se piden riegos
  var CON_ERROR = { dentro: 1, sobre_800: 1, alto_cerca: 1 };
  // Dias que se marcan al elegir cuantos riegos se dan (lunes = 0)
  var REPARTO = { 1: [0], 2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 5], 5: [0, 1, 3, 4, 6], 6: [0, 1, 2, 3, 4, 5], 7: [0, 1, 2, 3, 4, 5, 6] };
  // Marcos e instalaciones de partida: solo rellenan el formulario; cada usuario pone los suyos
  var PARTIDA = {
    citricos: { sistema: "goteo", a: 6, b: 4, g: 8, q: 4 }, almendro: { sistema: "goteo", a: 7, b: 6, g: 8, q: 4 },
    olivo: { sistema: "goteo", a: 7, b: 5, g: 6, q: 4 }, vina: { sistema: "goteo", a: 2.5, b: 1.2, g: 2, q: 2 },
    tomate_verano: { sistema: "goteo", a: 1.5, b: 0.4, g: 1, q: 2 }, cesped: { sistema: "aspersion", a: 5, b: 5, g: 1, q: 300 },
    frutal_hueso: { sistema: "goteo", a: 5, b: 3, g: 6, q: 4 }, frutal_pepita: { sistema: "goteo", a: 4, b: 1.5, g: 3, q: 4 },
    aguacate: { sistema: "goteo", a: 6, b: 4, g: 10, q: 4 }, alfalfa: { sistema: "aspersion", a: 12, b: 12, g: 1, q: 1500 },
    patata: { sistema: "goteo", a: 0.8, b: 0.3, g: 1, q: 2 }, cebolla: { sistema: "goteo", a: 0.5, b: 0.3, g: 1, q: 2 },
    lechuga: { sistema: "goteo", a: 0.5, b: 0.3, g: 1, q: 2 }, pimiento: { sistema: "goteo", a: 1, b: 0.4, g: 1, q: 2 },
    melon: { sistema: "goteo", a: 2, b: 1, g: 2, q: 2 }, sandia: { sistema: "goteo", a: 2.5, b: 1, g: 2, q: 2 },
    calabacin: { sistema: "goteo", a: 1.5, b: 0.8, g: 2, q: 2 }, maiz: { sistema: "aspersion", a: 12, b: 12, g: 1, q: 1500 }
  };

  function km(lat1, lon1, lat2, lon2) {
    var r = Math.PI / 180, dp = (lat2 - lat1) * r, dl = (lon2 - lon1) * r;
    var a = Math.sin(dp / 2) * Math.sin(dp / 2) + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dl / 2) * Math.sin(dl / 2);
    return 2 * 6371 * Math.asin(Math.sqrt(a));
  }

  function regionDe(lat, lon) {
    for (var k in REGIONES) {
      var b = REGIONES[k].bbox;
      if (lat >= b.sur && lat <= b.norte && lon >= b.oeste && lon <= b.este) return k;
    }
    return null;
  }

  // El mismo criterio que la pagina de detalle: la estacion SiAR a menos de 1 km; si no, el punto de rejilla mas cercano
  function puntoDe(datos, region, lat, lon) {
    var best = null, bd = Infinity, est = null;
    datos.puntos.forEach(function (p) {
      var e = datos.estaciones[p.id];
      if (e) { if (km(lat, lon, e.lat, e.lon) <= KM_ESTACION) est = p; return; }
      var d = km(lat, lon, p.lat, p.lon); if (d < bd) { bd = d; best = p; }
    });
    if (est) return est;
    return bd <= REGIONES[region].maxKm ? best : null;
  }

  function num(x) { var v = parseFloat(String(x).replace(",", ".")); return isFinite(v) && v > 0 ? v : 0; }

  // Eficiencia escrita por el usuario, en %. Fuera de 30-100 se ignora: «0,9» por «90» pediria cien veces mas agua
  function eficiencia(x) { x = num(x); return x >= 30 && x <= 100 ? x : 0; }
  function redondear(m) { return m < 30 ? Math.max(1, Math.round(m)) : Math.round(m / 5) * 5; }

  function instalacion(s) {
    if (s.sistema === "superficie") return { m2: num(s.sup), lh: num(s.q) * 1000 };
    return { m2: num(s.a) * num(s.b), lh: (s.sistema === "goteo" ? num(s.g) : 1) * num(s.q) };
  }

  function cultivoDe(datos, s) {
    var base = propia(Cultivos.EXTRA, s.cultivo) ? Cultivos.EXTRA[s.cultivo] : datos.cultivos[s.cultivo];
    return base && Cultivos.conCopa(s.cultivo, base, s.copa);
  }
  function kcs(datos, s, cu, dias) {
    if (s.fase && s.fase !== "calendario") {
      var k = Balance.kcDeFase(cu, s.fase);
      return [k, k, k, k, k, k, k];
    }
    return Cultivos.kcSerie(cu, dias, s.inicio);
  }

  /* estado: fuera | sin_fecha | incompleto | sin_lluvia | sin_cultivo | nada | sin_caudal | hecho | riega
   * hecho: { hoy: 0..6 (lunes = 0), mm: [7] mm brutos ya apuntados esta semana } o nada */
  function plan(datos, region, parcela, s, hecho) {
    var p = puntoDe(datos, region, parcela.lat, parcela.lon);
    if (!p) return { estado: "fuera" };
    var out = { punto: p, conError: !!CON_ERROR[p.dominio], estado: "incompleto", n: (s.dias || []).filter(Boolean).length };
    var siar = datos.estaciones[p.id] && p.siar_pasada && p.siar_pasada.completa ? p.siar_pasada : null;
    var tipos = p.semana_hoy_tipo || [], cu = cultivoDe(datos, s);
    if (!cu) return out;
    if (Cultivos.ANUALES[s.cultivo] && !cu.inicio && !s.inicio && (!s.fase || s.fase === "calendario")) { out.estado = "sin_fecha"; return out; }
    out.adulto = propia(Cultivos.ARBOLES, s.cultivo) && !(s.copa > 0);
    var kn = kcs(datos, s, cu, datos.dias_semana);
    out.provisional = ((siar ? [] : p.lluvia_pasada_fuente || []).concat(p.lluvia_semana_fuente || []))
      .some(function (c) { return c === "S" || c === "O"; });
    if (!kn.some(function (k) { return k !== null; })) { out.estado = "sin_cultivo"; return out; }
    var ef = eficiencia(s.ef) / 100 || Balance.EFICIENCIAS[s.sistema], inst = instalacion(s);
    var r = Balance.semanaEnCurso({
      et0Pasada: siar ? siar.et0 : p.et0_pasada, lluviaPasada: siar ? siar.lluvia : p.lluvia_pasada, kcPasada: kcs(datos, s, cu, datos.dias_pasada),
      raw: Balance.raw(cu, datos.suelos[s.suelo || "franco_arenoso"]),
      et0Semana: p.semana_hoy, kcSemana: kn, lluviaSemana: p.lluvia_semana,
      pasados: tipos.map(function (x) { return x === "est"; }), eficiencia: ef, superficieM2: inst.m2
    });
    if (r.neta === null) { out.estado = r.lluviaDesconocida ? "sin_lluvia" : "incompleto"; return out; }
    out.eficiencia = ef; out.etc = r.etcSemana; out.neta = r.neta; out.bruta = r.bruta;
    out.lluvia = r.etcSemana - r.neta;                       // la parte de la lluvia que el cultivo aprovecha esta semana
    if (r.bruta < MM_MINIMO) { out.estado = "nada"; return out; }
    if (!inst.m2 || !inst.lh || !out.n) { out.estado = "sin_caudal"; return out; }
    var falta = r.bruta, regado = hecho && hecho.hoy >= 0 ? hecho.mm.reduce(function (t, v) { return t + v; }, 0) : 0;
    if (regado > 0) {                                        // con algo apuntado: lo que falta, en los dias que quedan
      out.regado = regado; falta = Math.max(0, r.bruta - regado); out.falta = falta;
      if (falta < MM_MINIMO) { out.estado = "hecho"; return out; }
      var quedan = s.dias.filter(function (on, j) { return on && j >= hecho.hoy && !hecho.mm[j]; }).length;
      out.sinDias = !quedan; out.n = quedan || 1;
    }
    out.litros = falta * inst.m2;
    out.minutosSemana = out.litros / inst.lh * 60;
    out.minutos = redondear(out.minutosSemana / out.n);
    out.estado = "riega";
    return out;
  }

  // Contorno y centro de un WKT de SIGPAC (POLYGON o MULTIPOLYGON, lon lat): anillo exterior mas largo
  function wkt(txt) {
    var anillos = (String(txt || "").match(/\([^()]+\)/g) || []).map(function (a) {
      return a.slice(1, -1).split(",").map(function (q) { var v = q.trim().split(/\s+/).map(Number); return [v[1], v[0]]; })
        .filter(function (v) { return isFinite(v[0]) && isFinite(v[1]); });
    }).filter(function (a) { return a.length > 3; });
    if (!anillos.length) return null;
    function area(a) {
      var s = 0, x = 0, y = 0, o = a[0];
      for (var i = 0; i < a.length - 1; i++) {
        var ax = a[i][1] - o[1], ay = a[i][0] - o[0], bx = a[i + 1][1] - o[1], by = a[i + 1][0] - o[0], c = ax * by - bx * ay;
        s += c; x += (ax + bx) * c; y += (ay + by) * c;
      }
      return { s: Math.abs(s), lat: s ? o[0] + y / (3 * s) : o[0], lon: s ? o[1] + x / (3 * s) : o[1] };
    }
    var mayor = anillos.map(function (a) { return { a: a, m: area(a) }; }).sort(function (x, y) { return y.m.s - x.m.s; })[0];
    return { contorno: mayor.a, lat: mayor.m.lat, lon: mayor.m.lon };
  }

  function dias(n) { var on = REPARTO[n] || REPARTO[3]; return [0, 1, 2, 3, 4, 5, 6].map(function (i) { return on.indexOf(i) >= 0; }); }

  function sectorNuevo(cultivo) {
    return Object.assign({ cultivo: cultivo, fase: "calendario", suelo: "franco_arenoso", sup: 1000, copa: 0, ef: 0, inicio: "", dias: dias(3) }, PARTIDA[cultivo]);
  }

  function propia(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  // Lee lo guardado sin fiarse de ello: descarta lo que no tenga forma de parcela
  function limpiar(x) {
    if (!x || !Array.isArray(x.parcelas)) return [];
    return x.parcelas.filter(function (p) {
      return p && typeof p.id === "string" && /^[a-z0-9]+$/.test(p.id) && isFinite(p.lat) && isFinite(p.lon) && regionDe(+p.lat, +p.lon) && Array.isArray(p.sectores);
    }).map(function (p) {
      return { id: p.id, nombre: String(p.nombre || "").slice(0, 40), lat: +p.lat, lon: +p.lon,
        sigpac: p.sigpac && /^[\d:]+$/.test(p.sigpac.ref) ? { ref: p.sigpac.ref, ha: +p.sigpac.ha || 0, uso: String(p.sigpac.uso || "").slice(0, 4) } : null,
        sectores: p.sectores.filter(function (s) {
          return s && propia(PARTIDA, s.cultivo) && propia(Balance.EFICIENCIAS, s.sistema) && Array.isArray(s.dias) && s.dias.length === 7;
        }).map(function (s, i) {
          return { id: /^[a-z0-9]{1,20}$/.test(s.id) ? s.id : "s" + i, copa: Cultivos.COPAS.indexOf(+s.copa) >= 0 ? +s.copa : 0,
            ef: eficiencia(s.ef), inicio: /^\d{4}-\d\d-\d\d$/.test(s.inicio) && !isNaN(Date.parse(s.inicio)) ? s.inicio : "",
            cultivo: s.cultivo, sistema: s.sistema, a: num(s.a), b: num(s.b), g: num(s.g), q: num(s.q), sup: num(s.sup),
            fase: ["calendario", "inicial", "desarrollo", "media", "final", "fuera"].indexOf(s.fase) >= 0 ? s.fase : "calendario",
            suelo: s.suelo === "franco_arcilloso" ? s.suelo : "franco_arenoso", dias: s.dias.map(Boolean) };
        }) };
    });
  }

  return { REGIONES: REGIONES, PARTIDA: PARTIDA, plan: plan, puntoDe: puntoDe, regionDe: regionDe, instalacion: instalacion, wkt: wkt,
           dias: dias, eficiencia: eficiencia, sectorNuevo: sectorNuevo, limpiar: limpiar, MM_MINIMO: MM_MINIMO };
});
