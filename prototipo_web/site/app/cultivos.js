/* Cultivos de la app de riego: los que no vienen en los datos semanales, calendario de Kc y ajuste por copa.
 * Fuente: Allen et al. (1998), FAO-56. T11 = duracion de fases, T12 = Kc, T22 = raices (extremo inferior) y p.
 * Los 6 cultivos del estudio 05 siguen saliendo de los datos (config/thresholds_v5.json); aqui no se repiten.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Cultivos = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var DIA = 864e5;
  function c(ini, mid, end, fases, inicio, fuera, zr, p) {
    return { Kc_ini: ini, Kc_mid: mid, Kc_end: end, fases_dias: fases, inicio: inicio, Kc_fuera_temporada: fuera, Zr_m: zr, p: p };
  }
  var EXTRA = {
    // Frutales: T11 «Deciduous orchard», California, marzo (la misma fila que el almendro del 05); T12 sin cubierta y sin heladas
    frutal_hueso: c(0.55, 0.90, 0.65, [30, 50, 130, 30], "03-01", 0.2, 1.0, 0.5),
    frutal_pepita: c(0.60, 0.95, 0.75, [30, 50, 130, 30], "03-01", 0.2, 1.0, 0.5),
    // T11 no da fases del aguacate: Kc medio todo el anio (en invierno puede pasarse)
    aguacate: c(0.60, 0.85, 0.75, null, null, null, 0.5, 0.7),
    // Kc medio de T12 con el efecto de los cortes, todo el anio (en invierno puede pasarse)
    alfalfa: c(0.40, 0.95, 0.90, null, null, null, 1.0, 0.55),
    // Anuales: el usuario pone la fecha de siembra o trasplante
    patata: c(0.50, 1.15, 0.75, [25, 30, 45, 30], null, null, 0.4, 0.35),
    cebolla: c(0.70, 1.05, 0.75, [15, 25, 70, 40], null, null, 0.3, 0.3),
    lechuga: c(0.70, 1.00, 0.95, [20, 30, 15, 10], null, null, 0.3, 0.3),
    pimiento: c(0.60, 1.05, 0.90, [30, 35, 40, 20], null, null, 0.5, 0.3),
    melon: c(0.50, 1.05, 0.75, [25, 35, 40, 20], null, null, 0.8, 0.4),
    sandia: c(0.40, 1.00, 0.75, [20, 30, 30, 30], null, null, 0.8, 0.4),
    calabacin: c(0.50, 0.95, 0.75, [25, 35, 25, 15], null, null, 0.6, 0.5),
    maiz: c(0.30, 1.20, 0.60, [30, 40, 50, 30], null, null, 1.0, 0.55)
  };
  var ANUALES = { tomate_verano: 1, patata: 1, cebolla: 1, lechuga: 1, pimiento: 1, melon: 1, sandia: 1, calabacin: 1, maiz: 1 };
  /* Copa. ref = suelo cubierto al que se refiere el Kc de la tabla; h = altura (T12).
   * Citricos: T12 da Kc y T22 raices (extremo inferior) para 20, 50 y 70 % de copa, y se interpola. El resto: factor de la ec. 98 de FAO-56 relativo al de ref,
   * con Kc minimo 0,15. La ec. 98 es para Kcb; usarla con el Kc unico es una simplificacion de esta app, sin validar en campo. */
  var ARBOLES = { citricos: {}, almendro: { ref: 0.7, h: 5 }, olivo: { ref: 0.5, h: 4 }, frutal_hueso: { ref: 0.7, h: 3 },
    frutal_pepita: { ref: 0.7, h: 4 }, aguacate: { ref: 0.7, h: 3 } };
  var COPAS = [20, 35, 50, 70];
  var CIT = [[20, 0.50, 0.45, 0.55, 0.8], [50, 0.65, 0.60, 0.65, 1.1], [70, 0.70, 0.65, 0.70, 1.2]];

  function kd(f, h) { return Math.min(1, 2 * f, Math.pow(f, 1 / (1 + h))); }
  function conCopa(clave, cultivo, copa) {
    var a = ARBOLES[clave];
    if (!a || !(copa > 0)) return cultivo;
    var o = Object.assign({}, cultivo);
    if (clave === "citricos") {
      var x = Math.max(20, Math.min(70, copa)), i = x <= 50 ? 0 : 1, w = (x - CIT[i][0]) / (CIT[i + 1][0] - CIT[i][0]);
      ["Kc_ini", "Kc_mid", "Kc_end", "Zr_m"].forEach(function (k, j) { o[k] = CIT[i][j + 1] + w * (CIT[i + 1][j + 1] - CIT[i][j + 1]); });
      return o;
    }
    var f = Math.min(1, kd(copa / 100, a.h) / kd(a.ref, a.h));
    ["Kc_ini", "Kc_mid", "Kc_end", "Kc_fuera_temporada"].forEach(function (k) {
      if (typeof o[k] === "number") o[k] = Math.min(o[k], 0.15 + Math.max(0, o[k] - 0.15) * f);
    });
    return o;
  }

  function kcDia(cu, k) {            // k = dia del ciclo (1 = inicio); null fuera del ciclo. Igual que balance._season_kc del 05
    var f = cu.fases_dias, a = f[0], b = a + f[1], m = b + f[2], e = m + f[3];
    if (k < 1 || k > e) return null;
    if (k <= a) return cu.Kc_ini;
    if (k <= b) return cu.Kc_ini + (cu.Kc_mid - cu.Kc_ini) * (k - a) / f[1];
    if (k <= m) return cu.Kc_mid;
    return cu.Kc_mid + (cu.Kc_end - cu.Kc_mid) * (k - m) / f[3];
  }
  // Kc de cada dia (ISO). inicio: fecha de siembra del usuario (AAAA-MM-DD) o vacio para el calendario del cultivo
  function kcSerie(cu, dias, inicio) {
    if (!cu.fases_dias) return dias.map(function () { return cu.Kc_mid; });
    var total = cu.fases_dias.reduce(function (s, v) { return s + v; }, 0), fuera = typeof cu.Kc_fuera_temporada === "number" ? cu.Kc_fuera_temporada : null;
    return dias.map(function (d) {
      var t0 = inicio || d.slice(0, 4) + "-" + cu.inicio;
      var v = kcDia(cu, Math.round((Date.parse(d) - Date.parse(t0)) / DIA) + 1);
      return v !== null ? v : fuera !== null ? fuera : total >= 365 ? cu.Kc_end : null;
    });
  }
  return { EXTRA: EXTRA, ANUALES: ANUALES, ARBOLES: ARBOLES, COPAS: COPAS, conCopa: conCopa, kcSerie: kcSerie };
});
