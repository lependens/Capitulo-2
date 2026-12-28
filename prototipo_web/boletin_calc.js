/* Cifras del boletin con el MISMO balance que la pagina (site/balance.js). Lee de stdin
 *   {"datos": <ultimo.json>, "parcelas": [{"punto","cultivo","fase","riego","area_m2"}]}
 * y escribe en stdout una lista con las cifras de cada parcela (null si el punto no existe). Sin datos personales. */
"use strict";
const Balance = require("./site/balance.js");

function kcs(datos, cultivo, fase, cual) {
  if (!fase || fase === "calendario") return datos.kc[cultivo][cual];
  const k = Balance.kcDeFase(datos.cultivos[cultivo], fase);
  return [k, k, k, k, k, k, k];
}

function siarCercana(datos, p) {
  // ET0 medida por SIAR la semana pasada en la estacion mas cercana al punto (si SIAR tiene los 7 dias)
  const e = datos.puntos.find((x) => x.id === p.est);
  if (!e || !e.siar_pasada || !e.siar_pasada.completa) return null;
  const st = (datos.estaciones || {})[p.est] || {};
  return { codigo: p.est, nombre: st.nombre || p.est, km: p.dist_km, et0: Balance.suma(e.siar_pasada.et0) };
}

function calcula(datos, pc) {
  const p = datos.puntos.find((x) => x.id === pc.punto);
  if (!p || !datos.cultivos[pc.cultivo]) return null;
  const ef = Balance.EFICIENCIAS[pc.riego];
  if (!ef) return null;
  const suelo = datos.suelos.franco_arenoso;
  const cdef = datos.cultivos[pc.cultivo];
  const kp = kcs(datos, pc.cultivo, pc.fase, "pasada"), kn = kcs(datos, pc.cultivo, pc.fase, "proxima");
  const base = { kcPasada: kp, lluviaPasada: p.lluvia_pasada, raw: Balance.raw(cdef, suelo), eficiencia: ef,
                 superficieM2: pc.area_m2 > 0 ? pc.area_m2 : 0 };
  const est = Balance.necesidad(Object.assign({}, base, { et0Pasada: p.et0_pasada, et0Proxima: p.et0_pasada, kcProxima: kp }));
  const om = Balance.necesidad(Object.assign({}, base, { et0Pasada: p.om_pasada, et0Proxima: p.om_pasada, kcProxima: kp }));
  const semana = p.semana_lunes || p.semana_hoy;
  const sem = Balance.semanaEnCurso(Object.assign({}, base, { et0Pasada: p.et0_pasada, et0Semana: semana, kcSemana: kn,
                                                              lluviaSemana: null }));
  const enCampo = kn.some((x) => x !== null);
  return {
    punto: p.id, lat: p.lat, lon: p.lon, alt: p.alt, dominio: p.dominio, est: p.est,
    et0_pasada: Balance.suma(p.et0_pasada), om_pasada: Balance.suma(p.om_pasada), lluvia_pasada: Balance.suma(p.lluvia_pasada),
    lluvia_fuente: p.lluvia_pasada_fuente || null,
    riego_pasada_mm: est.brutaPasada, riego_pasada_om_mm: om.brutaPasada,
    de_mas_mm: est.brutaPasada === null || om.brutaPasada === null ? null : om.brutaPasada - est.brutaPasada,
    de_mas_l: est.litrosPasada === null || om.litrosPasada === null ? null : om.litrosPasada - est.litrosPasada,
    et0_semana: Balance.suma(semana), en_campo: enCampo,
    riego_semana_mm: enCampo ? sem.bruta : 0, riego_semana_l: enCampo ? sem.litros : (base.superficieM2 > 0 ? 0 : null),
    eficiencia: ef,
    siar: siarCercana(datos, p),
  };
}

let txt = "";
process.stdin.on("data", (c) => { txt += c; });
process.stdin.on("end", () => {
  const e = JSON.parse(txt);
  process.stdout.write(JSON.stringify(e.parcelas.map((pc) => calcula(e.datos, pc))));
});
