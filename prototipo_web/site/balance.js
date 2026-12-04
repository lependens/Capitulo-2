/* Balance semanal de riego del prototipo web (se ejecuta en el navegador y en los tests con node).
 *
 * Reglas (documentadas en prototipo_web/README.md):
 *  - ETc = suma diaria de Kc x ET0 (Kc del calendario FAO-56 del estudio 05 o de la fase elegida).
 *  - Lluvia efectiva: la lluvia de un dia cuenta si es >= 0,2 x ET0 de ese dia; por debajo se evapora
 *    (FAO-56, cap. 8: «precipitation less than about 0.2 ETo is normally entirely evaporated»).
 *  - Riego neto de la semana pasada = max(0, ETc pasada - lluvia efectiva pasada).
 *  - Lo que sobra de lluvia efectiva de la semana pasada queda en el suelo, como mucho el agua facilmente
 *    utilizable RAW = p x TAW (FAO-56 ec. 82-83; p, Zr y agua disponible del suelo, config/thresholds_v5.json).
 *  - Riego neto de la semana proxima = max(0, ETc proxima - sobrante). Bruto = neto / eficiencia.
 *  - 1 mm = 1 litro por m2.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Balance = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var UMBRAL_LLUVIA = 0.2; // fraccion de la ET0 diaria (FAO-56 cap. 8)

  // Eficiencias de aplicacion orientativas (FAO, Irrigation Water Management, Training manual 4, Brouwer et al. 1989)
  var EFICIENCIAS = { goteo: 0.9, aspersion: 0.75, superficie: 0.6 };

  function completo(a) {
    return Array.isArray(a) && a.length > 0 && a.every(function (v) { return v !== null && v !== undefined && isFinite(v); });
  }

  function suma(a) {
    if (!completo(a)) return null;
    return a.reduce(function (s, v) { return s + v; }, 0);
  }

  function etc(kc, et0) {
    if (!completo(et0)) return null;
    var s = 0;
    for (var i = 0; i < et0.length; i++) {
      var k = kc[i];
      if (k === null || k === undefined) continue; // sin cultivo ese dia (tomate fuera de ciclo)
      s += k * Math.max(et0[i], 0);
    }
    return s;
  }

  function lluviaEfectiva(lluvia, et0) {
    if (!completo(lluvia) || !completo(et0)) return null;
    var s = 0;
    for (var i = 0; i < lluvia.length; i++) {
      if (lluvia[i] >= UMBRAL_LLUVIA * et0[i] && lluvia[i] > 0) s += lluvia[i];
    }
    return s;
  }

  function raw(cultivo, suelo) {
    return cultivo.p * suelo.agua_disponible_mm_por_m * cultivo.Zr_m;
  }

  function kcDeFase(cultivo, fase) {
    var ini = cultivo.Kc_ini, mid = cultivo.Kc_mid, end = cultivo.Kc_end;
    switch (fase) {
      case "inicial": return ini;
      case "desarrollo": return (ini + mid) / 2;
      case "media": return mid;
      case "final": return (mid + end) / 2;
      case "fuera": return cultivo.Kc_fuera_temporada === null ? 0 : cultivo.Kc_fuera_temporada;
      case "permanente": return mid;
      default: throw new Error("fase desconocida: " + fase);
    }
  }

  /* e: {et0Pasada[7], kcPasada[7], lluviaPasada[7], et0Proxima[7], kcProxima[7], raw, eficiencia, superficieM2} */
  function necesidad(e) {
    var etcPas = etc(e.kcPasada, e.et0Pasada);
    var pe = lluviaEfectiva(e.lluviaPasada, e.et0Pasada);
    var out = { etcPasada: etcPas, lluviaEfectiva: pe, netaPasada: null, sobrante: null,
                etcProxima: etc(e.kcProxima, e.et0Proxima), netaProxima: null, brutaPasada: null, brutaProxima: null,
                litrosPasada: null, litrosProxima: null };
    if (etcPas !== null && pe !== null) {
      out.netaPasada = Math.max(0, etcPas - pe);
      out.sobrante = Math.min(Math.max(0, pe - etcPas), e.raw);
    }
    if (out.etcProxima !== null && out.sobrante !== null) out.netaProxima = Math.max(0, out.etcProxima - out.sobrante);
    var ef = e.eficiencia;
    if (!(ef > 0 && ef <= 1)) throw new Error("eficiencia fuera de (0, 1]");
    if (out.netaPasada !== null) out.brutaPasada = out.netaPasada / ef;
    if (out.netaProxima !== null) out.brutaProxima = out.netaProxima / ef;
    if (e.superficieM2 > 0) {
      if (out.brutaPasada !== null) out.litrosPasada = out.brutaPasada * e.superficieM2;
      if (out.brutaProxima !== null) out.litrosProxima = out.brutaProxima * e.superficieM2;
    }
    return out;
  }

  return { UMBRAL_LLUVIA: UMBRAL_LLUVIA, EFICIENCIAS: EFICIENCIAS, suma: suma, etc: etc,
           lluviaEfectiva: lluviaEfectiva, raw: raw, kcDeFase: kcDeFase, necesidad: necesidad };
});
