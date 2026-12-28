/* Riego por sectores de «Mis parcelas»: de la necesidad semanal (balance.js) a horas de riego.
 * Se ejecuta en el navegador y en los tests con node. No cambia el balance: lo usa.
 *  - Goteo: litros por planta = mm brutos x (filas x plantas); caudal = goteros x L/h.
 *  - Aspersion: el marco es el de los aspersores; caudal = L/h de cada uno.
 *  - A manta: superficie del sector (m2) y caudal total (m3/h).
 *  - Horas de cada riego = litros / caudal / numero de riegos de la semana, redondeadas a 5 minutos.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./balance.js"));
  else root.Sectores = factory(root.Balance);
})(typeof self !== "undefined" ? self : this, function (Balance) {
  "use strict";

  var REGIONES = {
    baleares: { bbox: { oeste: 1.1, sur: 38.6, este: 4.4, norte: 40.15 }, maxKm: 4.5, dir: "data/" },
    peninsula: { bbox: { oeste: -7.7, sur: 35.8, este: -1.4, norte: 40.6 }, maxKm: 8.0, dir: "data/peninsula/" }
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
    tomate_verano: { sistema: "goteo", a: 1.5, b: 0.4, g: 1, q: 2 }, cesped: { sistema: "aspersion", a: 5, b: 5, g: 1, q: 300 }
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

  function instalacion(s) {
    if (s.sistema === "superficie") return { m2: num(s.sup), lh: num(s.q) * 1000 };
    return { m2: num(s.a) * num(s.b), lh: (s.sistema === "goteo" ? num(s.g) : 1) * num(s.q) };
  }

  function kcs(datos, s, cual) {
    if (!s.fase || s.fase === "calendario") return datos.kc[s.cultivo][cual];
    var k = Balance.kcDeFase(datos.cultivos[s.cultivo], s.fase);
    return [k, k, k, k, k, k, k];
  }

  /* estado: fuera | incompleto | sin_lluvia | sin_cultivo | nada | sin_caudal | riega */
  function plan(datos, region, parcela, s) {
    var p = puntoDe(datos, region, parcela.lat, parcela.lon);
    if (!p) return { estado: "fuera" };
    var out = { punto: p, conError: !!CON_ERROR[p.dominio], estado: "incompleto", n: (s.dias || []).filter(Boolean).length };
    var siar = datos.estaciones[p.id] && p.siar_pasada && p.siar_pasada.completa ? p.siar_pasada : null;
    var tipos = p.semana_hoy_tipo || [], kn = kcs(datos, s, "proxima");
    out.provisional = ((siar ? [] : p.lluvia_pasada_fuente || []).concat(p.lluvia_semana_fuente || []))
      .some(function (c) { return c === "S" || c === "O"; });
    if (!kn.some(function (k) { return k !== null; })) { out.estado = "sin_cultivo"; return out; }
    var ef = Balance.EFICIENCIAS[s.sistema], inst = instalacion(s);
    var r = Balance.semanaEnCurso({
      et0Pasada: siar ? siar.et0 : p.et0_pasada, lluviaPasada: siar ? siar.lluvia : p.lluvia_pasada, kcPasada: kcs(datos, s, "pasada"),
      raw: Balance.raw(datos.cultivos[s.cultivo], datos.suelos[s.suelo || "franco_arenoso"]),
      et0Semana: p.semana_hoy, kcSemana: kn, lluviaSemana: p.lluvia_semana,
      pasados: tipos.map(function (x) { return x === "est"; }), eficiencia: ef, superficieM2: inst.m2
    });
    if (r.neta === null) { out.estado = r.lluviaDesconocida ? "sin_lluvia" : "incompleto"; return out; }
    out.eficiencia = ef; out.etc = r.etcSemana; out.neta = r.neta; out.bruta = r.bruta;
    out.lluvia = r.etcSemana - r.neta;                       // la parte de la lluvia que el cultivo aprovecha esta semana
    if (r.bruta < MM_MINIMO) { out.estado = "nada"; return out; }
    if (!inst.m2 || !inst.lh || !out.n) { out.estado = "sin_caudal"; return out; }
    out.litros = r.bruta * inst.m2;
    out.minutosSemana = out.litros / inst.lh * 60;
    out.minutos = Math.max(5, Math.round(out.minutosSemana / out.n / 5) * 5);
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
    return Object.assign({ cultivo: cultivo, fase: "calendario", suelo: "franco_arenoso", sup: 1000, dias: dias(3) }, PARTIDA[cultivo]);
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
        }).map(function (s) {
          return { cultivo: s.cultivo, sistema: s.sistema, a: num(s.a), b: num(s.b), g: num(s.g), q: num(s.q), sup: num(s.sup),
            fase: ["calendario", "inicial", "desarrollo", "media", "final", "fuera"].indexOf(s.fase) >= 0 ? s.fase : "calendario",
            suelo: s.suelo === "franco_arcilloso" ? s.suelo : "franco_arenoso", dias: s.dias.map(Boolean) };
        }) };
    });
  }

  return { REGIONES: REGIONES, PARTIDA: PARTIDA, plan: plan, puntoDe: puntoDe, regionDe: regionDe, instalacion: instalacion, wkt: wkt,
           dias: dias, sectorNuevo: sectorNuevo, limpiar: limpiar, MM_MINIMO: MM_MINIMO };
});
