/* Cuaderno de la app: riegos, abonados y notas. Todo en este navegador. Sin interfaz: se prueba con node.
 * Cada apunte guarda una foto de la parcela y del sector: cambiar la instalacion despues no cambia lo apuntado. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Cuaderno = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var TIPOS = { riego: 1, abono: 1, nota: 1 };
  function fechaOk(f) { return typeof f === "string" && /^\d{4}-\d\d-\d\d$/.test(f) && !isNaN(Date.parse(f)) && new Date(f).toISOString().slice(0, 10) === f; }
  function pos(x) { x = +x; return isFinite(x) && x > 0 ? x : 0; }
  function txt(x, n) { return String(x === undefined || x === null ? "" : x).slice(0, n); }

  // mm brutos aplicados: litros que salen en esos minutos entre los m2 que riegan
  function mm(inst, minutos) { return inst.m2 > 0 && inst.lh > 0 ? inst.lh * minutos / 60 / inst.m2 : 0; }

  function limpiar(x) {
    if (!x || !Array.isArray(x.apuntes)) return [];
    return x.apuntes.filter(function (a) {
      return a && TIPOS[a.tipo] === 1 && typeof a.id === "string" && /^[a-z0-9]+$/.test(a.id) && fechaOk(a.fecha) && (a.tipo !== "riego" || (pos(a.min) && pos(a.mm)));
    }).map(function (a) {
      return { id: a.id, tipo: a.tipo, fecha: a.fecha, p: txt(a.p, 20), s: txt(a.s, 20), parcela: txt(a.parcela, 40), cultivo: txt(a.cultivo, 20),
        sigpac: /^[\d:]*$/.test(txt(a.sigpac, 60)) ? txt(a.sigpac, 60) : "", min: pos(a.min), mm: pos(a.mm), producto: txt(a.producto, 80), kgha: pos(a.kgha), texto: txt(a.texto, 300) };
    });
  }

  // mm brutos regados cada dia de la semana en un sector
  function semana(apuntes, p, s, dias) {
    return dias.map(function (d) {
      return apuntes.reduce(function (t, a) { return t + (a.tipo === "riego" && a.p === p && a.s === s && a.fecha === d ? a.mm : 0); }, 0);
    });
  }

  function ordenar(apuntes) { return apuntes.slice().sort(function (a, b) { return a.fecha < b.fecha ? 1 : a.fecha > b.fecha ? -1 : a.id < b.id ? 1 : -1; }); }

  // CSV para Excel en castellano: punto y coma, coma decimal y BOM. Un texto que empiece por = + - @ no se ejecuta como formula
  function celda(v) {
    var s = typeof v === "number" ? String(v).replace(".", ",") : String(v);
    if (typeof v !== "number" && /^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return /[;"\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }
  function csv(apuntes, cab, nombres) {
    var f = [cab].concat(ordenar(apuntes).reverse().map(function (a) {
      var r = a.tipo === "riego";
      return [a.fecha, nombres.tipos[a.tipo], a.parcela, a.sigpac, nombres.cultivos[a.cultivo] || "", r ? a.min : "", r ? Math.round(a.mm * 10) / 10 : "",
        r ? Math.round(a.mm * 10) : "", a.producto, a.kgha || "", a.texto];
    }));
    return "\ufeff" + f.map(function (l) { return l.map(celda).join(";"); }).join("\r\n") + "\r\n";
  }
  return { mm: mm, limpiar: limpiar, semana: semana, ordenar: ordenar, csv: csv, fechaOk: fechaOk };
});
