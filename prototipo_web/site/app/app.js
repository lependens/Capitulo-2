/* App de riego. Parcelas y cuaderno se guardan solo en este navegador (localStorage); no hay cuentas ni cookies.
 * Lo unico que sale del navegador: las teselas del mapa (OpenStreetMap, IGN) y, solo si el usuario pulsa buscar en SIGPAC,
 * el punto o el codigo de la parcela (servicio publico de consultas del FEGA). */
(function () {
  "use strict";
  var S = window.Sectores, C = window.Cultivos, Q = window.Cuaderno, T = window.TEXTOS_PARCELAS;
  var CLAVE = "et0_parcelas_v1", CLAVE_IDIOMA = "et0_idioma", CLAVE_CUADERNO = "et0_cuaderno_v1", SIG = "https://sigpac-hubcloud.es/";
  var PROV = { 7: "Illes Balears", 4: "Almería", 6: "Badajoz", 10: "Cáceres", 11: "Cádiz", 14: "Córdoba", 18: "Granada", 21: "Huelva", 23: "Jaén", 29: "Málaga", 41: "Sevilla" };
  var app = document.getElementById("app"), pie = document.getElementById("pie"), barra = document.getElementById("barra");
  var datos = {}, parcelas = [], apuntes = [], filtro = "", aviso = "", lang = "es", guarda = true, borrador = null, mapa = null, armado = null, rutaAnt = null;

  function t(k, v) {
    var s = T[lang][k];
    if (v) Object.keys(v).forEach(function (x) { s = s.split("{" + x + "}").join(v[x]); });
    return typeof s === "string" ? s.replace(/ %/g, "\u00a0%") : s;
  }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function fmt(x, d) { return x.toLocaleString(lang === "ca" ? "ca-ES" : "es-ES", { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function $(id) { return document.getElementById(id); }

  // ------------------------------------------------------------ guardado
  function leer(k) { try { return localStorage.getItem(k); } catch (e) { guarda = false; return null; } }
  function escribir(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { guarda = false; return false; } }
  function cargarParcelas() { try { parcelas = S.limpiar(JSON.parse(leer(CLAVE) || "null")); } catch (e) { parcelas = []; } }
  function guardar() {
    var ok = escribir(CLAVE, JSON.stringify({ v: 1, parcelas: parcelas }));
    if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(function () {});
    return ok;
  }
  function cargarApuntes() { try { apuntes = Q.limpiar(JSON.parse(leer(CLAVE_CUADERNO) || "null")); } catch (e) { apuntes = []; } }
  function guardarApuntes() { return escribir(CLAVE_CUADERNO, JSON.stringify({ v: 1, apuntes: apuntes })); }
  function nuevoId() { return Date.now().toString(36) + Math.floor(Math.random() * 1296).toString(36); }

  // ------------------------------------------------------------ fechas
  function hoyMadrid() { return new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Madrid" }).format(new Date()); }
  function fecha(iso, conMes) {
    var d = new Date(iso + "T12:00:00Z");
    return new Intl.DateTimeFormat(lang === "ca" ? "ca-ES" : "es-ES", conMes ? { day: "numeric", month: "long", timeZone: "UTC" } : { day: "numeric", timeZone: "UTC" }).format(d);
  }
  function rango(d) {
    var a = d.dias_semana[0], b = d.dias_semana[6];
    return t("semana", { a: fecha(a, a.slice(0, 7) !== b.slice(0, 7)), b: fecha(b, true) });
  }
  function diaHoy(d) { return d.dias_semana.indexOf(hoyMadrid()); }      // -1: los datos son de otra semana

  // Sin cobertura se abre lo ultimo descargado: si la semana acabo hace mas de 7 dias, no se da ninguna cantidad
  function caducado(d) { return Date.parse(hoyMadrid()) - Date.parse(d.dias_semana[6]) > 7 * 864e5; }

  // ------------------------------------------------------------ calculo y textos del resultado
  function planDe(p, s) {
    var r = S.regionDe(p.lat, p.lon), d = datos[r];
    if (!d) return { estado: "cargando" };
    if (d === "error") return { estado: "error" };
    if (caducado(d)) return { estado: "caducado" };
    return S.plan(d, r, p, s, { hoy: diaHoy(d), mm: s.id ? Q.semana(apuntes, p.id, s.id, d.dias_semana) : [0, 0, 0, 0, 0, 0, 0] });
  }
  function horas(m) {
    var h = Math.floor(m / 60), r = m % 60;
    if (!h) return t("min", { m: r });
    return r ? t("h_min", { h: h, m: (r < 10 ? "0" : "") + r }) : t("hora", { h: h });
  }
  function titular(r) {
    if (r.estado === "riega") return (r.regado ? t("faltan") + " " : "") + t(r.n === 1 ? "riego" : "riegos", { n: r.n, h: horas(r.minutos) });
    return r.estado === "cargando" ? "…" : t(r.estado);
  }
  function cantidad(r, s) {
    if (r.estado !== "riega") return r.estado === "cargando" ? t("cargando") : t(r.estado + "_det", { mm: fmt(r.regado || 0, 1) });
    if (r.regado) return t(r.sinDias ? "faltan_sin" : "faltan_det", { mm: fmt(r.regado, 1), f: fmt(r.falta, 1) });
    if (s.sistema === "superficie") return t("l_total", { l: fmt(r.litros / 1000, 1) });
    return t(s.sistema === "goteo" ? "l_planta" : "l_aspersor", { l: fmt(r.litros, r.litros < 10 ? 1 : 0) });
  }
  function avisoHoras(r) {
    if (r.estado !== "riega") return "";
    if (r.minutos > 24 * 60 || r.minutosSemana > 7 * 24 * 60) return t("imposible");
    return r.minutos > 8 * 60 && r.n < 7 ? t("largo") : "";
  }
  function proximo(p, rs) {
    var d = datos[S.regionDe(p.lat, p.lon)];
    if (!d || d === "error") return "";
    var h = diaHoy(d); if (h < 0) return "";
    var mejor = 99;
    p.sectores.forEach(function (s, i) {
      if (rs[i].estado !== "riega") return;
      s.dias.forEach(function (on, j) { if (on && j >= h && j < mejor && !Q.semana(apuntes, p.id, s.id, [d.dias_semana[j]])[0]) mejor = j; });
    });
    if (!rs.some(function (r) { return r.estado === "riega"; })) return "";
    if (mejor === 99) return t("ya");
    return mejor === h ? t("hoy") : mejor === h + 1 ? t("manana") : t("proximo", { d: t("dias")[mejor] });
  }

  // ------------------------------------------------------------ rutas
  function ruta() {
    var m = location.hash.replace(/^#\/?/, "").split("/");
    if (m[0] === "cuaderno") return m[1] === "nuevo" ? { v: "formApunte", tipo: m[2] === "abono" || m[2] === "nota" ? m[2] : "riego" } : { v: "cuaderno" };
    if (m[0] === "mas") return { v: "mas" };
    if (m[0] === "nueva") return { v: m[1] === "riego" ? "sector" : "parcela", nueva: true };
    var p = m[0] === "p" && parcelas.filter(function (x) { return x.id === m[1]; })[0];
    if (!p) return { v: "casa" };
    if (m[2] === "editar") return { v: "parcela", p: p };
    if (m[2] === "regado" && p.sectores[+m[3] || 0]) return { v: "formApunte", tipo: "riego", p: p, i: +m[3] || 0 };
    if (m[2] === "sector") return { v: "sector", p: p, i: m[3] === "nuevo" ? p.sectores.length : +m[3] || 0 };
    return { v: "ver", p: p, i: Math.min(+m[2] || 0, Math.max(0, p.sectores.length - 1)) };
  }
  function ir(h, reemplaza) { if (reemplaza) { history.replaceState(null, "", h); pintar(); } else location.hash = h; }

  function pintar() {
    var r = ruta(), clave = location.hash, cambia = clave !== rutaAnt;
    var foco = !cambia && document.activeElement && document.activeElement.getAttribute("data-k");
    if (cambia) armado = null;
    if (r.v !== "parcela" && r.v !== "sector") borrador = null;      // cambios sin guardar: no reaparecen al volver
    if (r.v === "sector" && r.nueva && (!borrador || !borrador.parcela)) return ir("#/nueva", true);
    if (mapa) { mapa.remove(); mapa = null; }
    document.documentElement.lang = lang;
    document.body.className = r.v === "casa" || r.v === "cuaderno" || r.v === "mas" ? "" : "hoja";
    if (cambia) aviso = "";
    app.className = r.v === "casa" ? "casa" : "";
    app.tabIndex = -1;
    ({ casa: casa, ver: ver, parcela: formParcela, sector: formSector, cuaderno: cuaderno, formApunte: formApunte, mas: mas })[r.v](r);
    pintarPie(r); pintarBarra(r);
    document.title = r.v === "ver" ? r.p.nombre : (app.querySelector("h1") || {}).textContent || t("titulo");
    if (cambia && rutaAnt !== null) { window.scrollTo(0, 0); app.focus({ preventScroll: true }); }
    else if (foco) { var f = app.querySelector('[data-k="' + foco + '"]'); if (f) f.focus({ preventScroll: true }); }
    rutaAnt = clave;
  }
  function volver(h, txt) { return '<a class="volver" href="' + h + '">' + esc(txt) + "</a>"; }

  function pintarPie(r) {
    pie.className = r.v === "casa" ? "casa" : "";
    pie.innerHTML = r.v === "casa" ? "<p>" + t(guarda ? "guardado" : "no_guarda") + "</p>" : r.v === "ver" ? "<p>" + t("pie_fuentes") + "</p>" : r.v === "parcela" ? "<p>" + t("pie_priv_txt") + "</p>" : "";
  }
  function pintarBarra(r) {
    var act = r.v === "cuaderno" || (r.v === "formApunte" && !r.p) ? "cuaderno" : r.v === "mas" ? "mas" : "riego";
    barra.setAttribute("aria-label", t("menu"));
    barra.innerHTML = [["riego", "#/", "M12 3c4 5.200 7 8.600 7 12a7 7 0 0 1-14 0c0-3.400 3-6.800 7-12z"], ["cuaderno", "#/cuaderno", "M6 3h12v18H6zM9 8h6M9 12h6M9 16h4"], ["mas", "#/mas", "M4 7h16M4 12h16M4 17h16"]].map(function (x) {
      return '<a href="' + x[1] + '"' + (x[0] === act ? ' aria-current="page"' : "") + '><svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="' + x[2] + '"/></svg>' + t("b_" + x[0]) + "</a>";
    }).join("");
  }

  // ------------------------------------------------------------ inicio
  function casa() {
    var h = ['<div class="cab"><h1>' + t(parcelas.length ? "titulo" : "vacio_t") + '</h1><button type="button" class="idioma" data-a="idioma" data-k="idioma" lang="' + (lang === "es" ? "ca" : "es") + '">' + t("otro_idioma") + "</button></div>"];
    if (!parcelas.length) {
      h.push("<p>" + t("vacio") + '</p><a class="boton lleno" href="#/nueva">' + t("anadir") + '</a><p class="suave peq">' + t("vacio_zona") + "</p>");
      app.innerHTML = h.join(""); return;
    }
    var d = parcelas.map(function (p) { return datos[S.regionDe(p.lat, p.lon)]; }).filter(function (x) { return x && x !== "error"; })[0];
    if (d) h.push('<p class="suave">' + rango(d) + "</p>" + (diaHoy(d) < 0 ? '<p class="aviso peq">' + t(caducado(d) ? "muy_viejo" : "viejo") + "</p>" : ""));
    h.push('<div class="lista">');
    parcelas.forEach(function (p) {
      var rs = p.sectores.map(function (s) { return planDe(p, s); });
      var riega = rs.some(function (r) { return r.estado === "riega"; });
      h.push('<a class="tarjeta' + (riega ? " riega" : "") + '" href="#/p/' + p.id + '"><span class="nom">' + esc(p.nombre) + "</span>");
      p.sectores.forEach(function (s, i) {
        var e = rs[i].estado;
        h.push('<span class="fila"><span>' + T[lang].cultivos[s.cultivo] + '</span><span class="val' + (e === "nada" || e === "hecho" ? " nada" : e === "riega" ? "" : " duda") + '">' + titular(rs[i]) + "</span></span>");
      });
      h.push('<span class="pie"><span>' + proximo(p, rs) + "</span></span></a>");
    });
    h.push('</div><a class="boton" href="#/nueva">+ ' + t("anadir") + "</a>");
    app.innerHTML = h.join("");
  }

  // ------------------------------------------------------------ una parcela
  function ver(r) {
    var p = r.p, i = r.i, s = p.sectores[i], h = [];
    if (!s) return ir("#/p/" + p.id + "/sector/nuevo", true);
    var x = planDe(p, s), reg = S.regionDe(p.lat, p.lon), d = datos[reg];
    var ok = d && d !== "error";
    h.push('<div class="heroe">' + volver("#/", t("mis")));
    if (p.sectores.length > 1) {
      h.push('<div class="sectores">' + p.sectores.map(function (q, j) {
        var igual = p.sectores.filter(function (z) { return z.cultivo === q.cultivo; }).length > 1;
        return '<button type="button" data-a="ver" data-i="' + j + '" data-k="s' + j + '" aria-pressed="' + (j === i) + '">' + T[lang].cultivos[q.cultivo] + (igual ? " " + (j + 1) : "") + "</button>";
      }).join("") + "</div>");
    }
    h.push("<h1>" + esc(p.nombre) + (p.sectores.length > 1 ? "" : " · " + T[lang].cultivos[s.cultivo]) + (ok ? "<br>" + rango(d) : "") + '</h1><p class="grande' + (x.estado === "riega" ? "" : " texto") + '" aria-live="polite">' + titular(x) + "</p><p>" + cantidad(x, s) + "</p></div>");
    if (ok && diaHoy(d) < 0) h.push('<p class="aviso peq">' + t(caducado(d) ? "muy_viejo" : "viejo") + "</p>");
    var av = avisoHoras(x); if (av) h.push('<p class="ojo-t">' + av + "</p>");
    if (aviso) h.push('<p class="sello" role="status">' + esc(aviso) + "</p>");
    if (x.adulto) h.push('<p class="aviso peq"><strong>' + t("adulto_t") + "</strong> " + t("adulto") + ' <a href="#/p/' + p.id + "/sector/" + i + '">' + t("adulto_ir") + "</a></p>");
    if (ok && diaHoy(d) >= 0) h.push('<a class="boton lleno" href="#/p/' + p.id + "/regado/" + i + '">' + t("he_regado") + "</a>");
    if (x.estado === "riega" || x.estado === "sin_caudal" || x.estado === "hecho") {
      h.push("<section><h2>" + t("dias_t") + '</h2><div class="semana">' + s.dias.map(function (on, j) {
        return '<button type="button" data-a="dia" data-i="' + j + '" data-k="d' + j + '" aria-pressed="' + on + '" aria-label="' + t("dias")[j] + '"><span>' + t("letras")[j] +
          '</span><svg aria-hidden="true" width="16" height="20" viewBox="0 0 18 22"><path d="M9 1c4 5.2 7.500 9 7.500 13a7.500 7.500 0 0 1-15 0C1.500 10 5 6.200 9 1z" fill="currentColor"/></svg></button>';
      }).join("") + '</div><p class="suave peq">' + t("dias_ayuda") + "</p></section>");
    }
    if (x.etc !== undefined) {
      var barra = function (et, v, c) { return '<div><div class="barra"><span>' + t(et) + "</span><strong>" + fmt(v, 1) + ' mm</strong></div><div style="background:' + c + ";width:" + (x.etc > 0 ? Math.max(0, Math.min(100, v / x.etc * 100)) : 0).toFixed(1) + '%"></div></div>'; };
      h.push("<section><h2>" + t("porque") + "</h2>" + barra("necesita", x.etc, "var(--sol)") + barra("llovido", x.lluvia, "var(--lluvia)") + barra("toca", x.neta, "var(--agua)") +
        (x.estado === "nada" ? "" : '<p class="suave peq">' + t("perdida", { s: t("s_" + s.sistema), p: Math.round((1 - x.eficiencia) * 100), mm: fmt(x.bruta, 1) }) + "</p>") + (x.regado ? '<p class="peq"><strong>' + t("regado_mm", { mm: fmt(x.regado, 1) }) + "</strong></p>" : "") + "</section>");
    }
    if (x.punto) {
      var tipo = !x.conError ? "ojo" : reg === "peninsula" ? "exp" : "ok";
      h.push('<div class="sello' + (tipo === "ok" ? "" : " ojo") + '"><svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="' + (tipo === "ok" ? "#2b6b2f" : "#8a3b00") +
        '" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="' + (tipo === "ok" ? "M4 12.500l5.500 5.500L20 6.500" : "M12 5v8M12 18v.2") + '"/></svg><p><strong>' + t(tipo + "_t") + "</strong> " + t(tipo, { a: fmt(x.punto.alt, 0) }) + "</p></div>");
      h.push("<details><summary>" + t("como") + '</summary><div class="peq">' + t(reg === "peninsula" ? "como_pen" : "como_bal").map(function (q) { return "<p>" + q.replace(/ %/g, "\u00a0%") + "</p>"; }).join("") +
        (x.regado ? "<p>" + t("como_regado") + "</p>" : "") + (S.PARTIDA[s.cultivo] && C.EXTRA[s.cultivo] ? "<p>" + t("como_extra") + "</p>" : "") + (x.conError ? "" : "<p><strong>" + t("como_sin") + "</strong></p>") + (reg === "baleares" && x.provisional ? "<p>" + t("provisional") + "</p>" : "") + "<p>" + t("como_kc") + " " + t("como_red") +
        '</p><p><a href="../?lang=' + lang + (reg === "peninsula" ? "&region=peninsula" : "") + "#punto=" + p.lat.toFixed(4) + "," + p.lon.toFixed(4) + "," + (C.EXTRA[s.cultivo] ? "x" : s.cultivo) + '">' + t("todo") + "</a></p></div></details>");
    }
    h.push('<a class="boton" href="#/p/' + p.id + "/sector/" + i + '">' + t("cambiar") + '</a><a class="boton plano" href="#/p/' + p.id + '/sector/nuevo">' + t("otro") + '</a><a class="boton plano" href="#/p/' + p.id + '/editar">' + t("editar") + "</a>");
    app.innerHTML = h.join("");
  }

  // ------------------------------------------------------------ situar la parcela
  var leaflet = null;
  function cargarLeaflet() {
    if (leaflet) return leaflet;
    leaflet = new Promise(function (ok, mal) {
      var c = document.createElement("link"); c.rel = "stylesheet"; c.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
      c.integrity = "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="; c.crossOrigin = ""; document.head.appendChild(c);
      var s = document.createElement("script"); s.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
      s.integrity = "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="; s.crossOrigin = "";
      s.onload = ok; s.onerror = function () { leaflet = null; mal(); }; document.head.appendChild(s);
    });
    return leaflet;
  }

  function cultivosHTML(act) {
    return '<div class="dos" role="group" aria-label="' + t("cultivas") + '">' + Object.keys(S.PARTIDA).map(function (c) {
      return '<button type="button" class="op" data-a="cultivo" data-c="' + c + '" data-k="c' + c + '" aria-pressed="' + (c === act) + '">' + T[lang].cultivos[c] + "</button>";
    }).join("") + "</div>";
  }
  function campo(id, et, extra) { return '<label class="campo" for="' + id + '">' + et + '<input id="' + id + '" autocomplete="off" ' + (extra || "") + "></label>"; }

  function formParcela(r) {
    if (!borrador || !borrador.parcela || (r.p ? borrador.parcela.id !== r.p.id : !borrador.nueva)) {
      borrador = r.p ? { parcela: Object.assign({}, r.p) } : { nueva: true, cultivo: "citricos", parcela: { id: Date.now().toString(36), nombre: "", lat: null, lon: null, sigpac: null, sectores: [] } };
    }
    var b = borrador.parcela, nueva = !!borrador.nueva;
    app.innerHTML = volver(nueva ? "#/" : "#/p/" + b.id, nueva ? t("mis") : r.p.nombre) + "<h1>" + t(nueva ? "nueva" : "editar_t") + "</h1>" +
      campo("nombre", t("nombre"), 'maxlength="40" placeholder="' + t("nombre_ej") + '" value="' + esc(b.nombre) + '"') +
      "<section><h2>" + t("donde") + '</h2><p class="suave peq">' + t("mapa_ayuda") + '</p><div id="mapa" role="application" aria-label="' + t("mapa_aria") + '"></div><p id="lugar" class="peq" aria-live="polite"></p>' +
      '<button type="button" class="boton" data-a="gps">' + t("ubicacion") + '</button><button type="button" class="boton plano" id="b_sig" data-a="sigpunto" hidden>' + t("sig_buscar") + "</button>" +
      "<details><summary>" + t("sig_codigo") + '</summary><div><label class="campo" for="s_prov">' + t("provincia") + '<select id="s_prov"><option value=""></option>' +
      Object.keys(PROV).map(function (k) { return '<option value="' + k + '">' + PROV[k] + "</option>"; }).join("") + '</select></label><label class="campo" for="s_mun">' + t("municipio") + '<select id="s_mun" disabled></select></label><div class="tres">' +
      campo("s_pol", t("poligono"), 'inputmode="numeric"') + campo("s_par", t("parcela"), 'inputmode="numeric"') + campo("s_rec", t("recinto"), 'inputmode="numeric" value="1"') +
      '</div><button type="button" class="boton" data-a="sigcodigo">' + t("buscar") + "</button></div></details>" +
      "<details><summary>" + t("coords") + '</summary><div><div class="dos">' + campo("lat", t("lat"), 'inputmode="text" placeholder="39.55"') + campo("lon", t("lon"), 'inputmode="text" placeholder="2.73"') +
      '</div><button type="button" class="boton" data-a="coords">' + t("ir") + "</button></div></details></section>" +
      (nueva ? "<section><h2>" + t("cultivas") + "</h2>" + cultivosHTML(borrador.cultivo) + "</section>" : "") +
      '<p id="falta" class="ojo-t" role="alert"></p><button type="button" class="boton lleno" data-a="parcela_ok">' + t(nueva ? "siguiente" : "guardar") + "</button>" +
      (nueva ? "" : '<button type="button" class="boton plano rojo" data-a="borrar" data-k="borrar">' + t("borrar") + "</button>");
    lugar();
    var caja = $("mapa");
    cargarLeaflet().then(function () { if (caja.isConnected && !mapa) hacerMapa(caja); })
      .catch(function () { if (caja.isConnected) { caja.hidden = true; lugar(t("mapa_no")); } });
  }

  var marca = null, contorno = null;
  function hacerMapa(caja) {
    var L = window.L, b = borrador.parcela;
    marca = null; contorno = null;
    mapa = L.map(caja).setView(b.lat === null ? [38.6, -1.7] : [b.lat, b.lon], b.lat === null ? 5 : 16);
    var osm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' });
    var foto = L.tileLayer("https://www.ign.es/wmts/pnoa-ma?layer=OI.OrthoimageCoverage&style=default&tilematrixset=GoogleMapsCompatible&Service=WMTS&Request=GetTile&Version=1.0.0&Format=image/jpeg&TileMatrix={z}&TileCol={x}&TileRow={y}",
      { maxZoom: 19, attribution: "PNOA &copy; IGN, CC BY 4.0" });
    osm.addTo(mapa);
    var bases = {}; bases[t("callejero")] = osm; bases[t("foto")] = foto;
    L.control.layers(bases, null, { collapsed: false }).addTo(mapa);
    mapa.on("click", function (e) { situar(e.latlng.lat, e.latlng.lng, null, null, true); });
    if (b.lat !== null) ponerMarca();
  }
  function ponerMarca() {
    if (!mapa) return;
    var L = window.L, b = borrador.parcela;
    if (marca) marca.setLatLng([b.lat, b.lon]);
    else marca = L.circleMarker([b.lat, b.lon], { radius: 9, weight: 3, color: "#fff", fillColor: "#0b5c8a", fillOpacity: 1, interactive: false }).addTo(mapa);
  }
  function lugar(txt) {
    var el = $("lugar"), b = borrador && borrador.parcela; if (!el || !b) return;
    el.textContent = txt || (b.sigpac ? t("sig_ok", { r: b.sigpac.ref, h: fmt(b.sigpac.ha, 2), u: T[lang].usos[b.sigpac.uso] || b.sigpac.uso }) : b.lat !== null ? fmt(b.lat, 4) + " · " + fmt(b.lon, 4) : "");
    $("b_sig").hidden = b.lat === null || !!b.sigpac;
  }
  function situar(lat, lon, sigpac, poligono, sinMover) {
    if (!S.regionDe(lat, lon)) { lugar(t(poligono ? "sig_fuera" : "fuera_zona")); return false; }
    var b = borrador.parcela;
    b.lat = Math.round(lat * 1e5) / 1e5; b.lon = Math.round(lon * 1e5) / 1e5; b.sigpac = sigpac || null;
    $("falta").textContent = "";
    ponerMarca(); lugar();
    if (mapa) {
      if (contorno) { mapa.removeLayer(contorno); contorno = null; }
      if (poligono) { contorno = window.L.polygon(poligono, { color: "#0b5c8a", weight: 3, fillOpacity: .2, interactive: false }).addTo(mapa); mapa.fitBounds(contorno.getBounds(), { maxZoom: 18 }); }
      else if (!sinMover) mapa.setView([b.lat, b.lon], 16);
    }
    return true;
  }

  function sigpac(camino, punto) {
    var b = borrador.parcela;
    lugar(t("sig_buscando"));
    fetch(SIG + "servicioconsultassigpac/query/" + camino + ".json", { credentials: "omit", referrerPolicy: "no-referrer" })
      .then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); })
      .then(function (l) {
        if (!borrador || borrador.parcela !== b || !$("lugar")) return;
        if (punto && (punto[0] !== b.lat || punto[1] !== b.lon)) return;   // mientras tanto se ha tocado otro punto
        var r = Array.isArray(l) ? l[0] : null, w = r && S.wkt(r.wkt);
        if (!w) { lugar(t("sig_nada")); return; }
        var ref = [r.provincia, r.municipio, r.agregado, r.zona, r.poligono, r.parcela, r.recinto].map(function (n) { return parseInt(n, 10) || 0; }).join(":");
        situar(punto ? punto[0] : w.lat, punto ? punto[1] : w.lon, { ref: ref, ha: +r.superficie || 0, uso: String(r.uso_sigpac || "") }, w.contorno);
      })
      .catch(function () { if (borrador && borrador.parcela === b) lugar(t("sig_error")); });
  }
  function municipios(prov) {
    var sel = $("s_mun"); sel.innerHTML = ""; sel.disabled = true;
    if (!prov) return;
    fetch(SIG + "codigossigpac/municipio" + prov + ".json", { credentials: "omit", referrerPolicy: "no-referrer" })
      .then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); })
      .then(function (l) {
        if (!sel.isConnected || $("s_prov").value !== prov) return;
        l.codigos.forEach(function (c) { var o = document.createElement("option"); o.value = parseInt(c.codigo, 10); o.textContent = c.descripcion; sel.appendChild(o); });
        sel.disabled = false;
      }).catch(function () { if (sel.isConnected) lugar(t("sig_error")); });
  }

  // ------------------------------------------------------------ instalacion
  function pasoHTML(id, et, v, d, max) {
    return '<div class="paso"><label for="f_' + id + '">' + et + '</label><span><button type="button" data-a="paso" data-f="' + id + '" data-d="-' + d + '" aria-label="' + t("menos") + ": " + et + '">−</button><input id="f_' + id + '" data-f="' + id +
      '" inputmode="decimal" autocomplete="off" data-max="' + max + '" value="' + String(v).replace(".", ",") + '"><button type="button" data-a="paso" data-f="' + id + '" data-d="' + d + '" aria-label="' + t("mas") + ": " + et + '">+</button></span></div>';
  }
  function formSector(r) {
    var p = r.nueva ? borrador.parcela : r.p, otro = !r.nueva && !p.sectores[r.i];
    if (!borrador || !borrador.sector || borrador.clave !== location.hash) {
      var base = r.nueva ? S.sectorNuevo(borrador.cultivo) : otro ? S.sectorNuevo("citricos") : JSON.parse(JSON.stringify(p.sectores[r.i]));
      borrador = r.nueva ? Object.assign(borrador, { sector: base, clave: location.hash }) : { sector: base, clave: location.hash };
    }
    borrador.para = p; borrador.i = r.i;
    var s = borrador.sector, as = s.sistema === "aspersion", h = [];
    h.push(volver(r.nueva ? "#/nueva" : "#/p/" + p.id + "/" + (otro ? 0 : r.i), r.nueva ? t("nueva") : p.nombre) + "<h1>" + t("riegas") + '</h1><p class="suave">' + esc(p.nombre) + (r.nueva ? " · " + T[lang].cultivos[s.cultivo] : "") + "</p>");
    if (!r.nueva) h.push("<section><h2>" + t("cultivas") + "</h2>" + cultivosHTML(s.cultivo) + "</section>");
    h.push('<div class="tres" role="group" aria-label="' + t("sistema") + '">' + ["goteo", "aspersion", "superficie"].map(function (k) {
      return '<button type="button" class="op" data-a="sistema" data-c="' + k + '" data-k="r' + k + '" aria-pressed="' + (s.sistema === k) + '">' + t(k) + "</button>";
    }).join("") + "</div><div>");
    if (s.sistema === "superficie") h.push(pasoHTML("sup", t("f_sup"), s.sup, 100, 1e6), pasoHTML("q", t("f_q_su"), s.q, 1, 5000));
    else {
      h.push(pasoHTML("a", t(as ? "f_a_as" : "f_a"), s.a, .5, 50), pasoHTML("b", t(as ? "f_b_as" : "f_b"), s.b, as ? .5 : .1, 50));
      if (!as) h.push(pasoHTML("g", t("f_g"), s.g, 1, 200));
      h.push(pasoHTML("q", t(as ? "f_q_as" : "f_q"), s.q, as ? 50 : .5, 20000));
    }
    h.push(pasoHTML("n", t("f_n"), s.dias.filter(Boolean).length || 3, 1, 7) + "</div>");
    if (r.nueva || otro) h.push('<p class="suave peq">' + t("partida") + "</p>");
    if (C.ARBOLES[s.cultivo]) h.push("<section><h2>" + t("copa") + '</h2><p class="suave peq">' + t("copa_ay") + '</p><div class="dos" role="group" aria-label="' + t("copa") + '">' + C.COPAS.map(function (k) {
      return '<button type="button" class="op" data-a="copa" data-c="' + k + '" data-k="o' + k + '" aria-pressed="' + (s.copa === k) + '">' + t("copa_" + k) + "</button>";
    }).join("") + "</div>" + (s.copa ? "" : '<p class="peq suave">' + t("copa_no") + "</p>") + "</section>");
    if (C.ANUALES[s.cultivo]) h.push('<label class="campo" for="f_inicio">' + t("siembra") + '<input type="date" id="f_inicio" data-f="inicio" value="' + s.inicio + '"></label>' + (s.cultivo === "tomate_verano" ? '<p class="suave peq">' + t("siembra_tomate") + "</p>" : ""));
    h.push("<details" + (borrador.abierto ? " open" : "") + ' id="op_mas"><summary>' + t("opciones") + '</summary><div><label class="campo" for="f_suelo">' + t("suelo") + '<select id="f_suelo" data-f="suelo">' +
      ["franco_arenoso", "franco_arcilloso"].map(function (k) { return '<option value="' + k + '"' + (s.suelo === k ? " selected" : "") + ">" + t(k) + "</option>"; }).join("") +
      '</select></label><label class="campo" for="f_fase">' + t("fase") + '<select id="f_fase" data-f="fase">' + Object.keys(T.es.fases).map(function (k) { return '<option value="' + k + '"' + (s.fase === k ? " selected" : "") + ">" + T[lang].fases[k] + "</option>"; }).join("") + '</select></label><label class="campo" for="f_ef">' + t("eficiencia") + '<input id="f_ef" data-f="ef" data-max="100" inputmode="decimal" placeholder="' + { goteo: 90, aspersion: 75, superficie: 60 }[s.sistema] + '" value="' + (s.ef || "") + '"></label><p id="ef_mal" class="ojo-t peq" role="status"' + (!s.ef || S.eficiencia(s.ef) ? " hidden" : "") + ">" + t("ef_mal") + "</p></div></details>");
    h.push('<div class="previo" id="previo" aria-live="polite"></div><button type="button" class="boton lleno" data-a="sector_ok">' + t("guardar") + "</button>");
    if (!r.nueva && !otro && p.sectores.length > 1) h.push('<button type="button" class="boton plano rojo" data-a="quitar" data-k="quitar">' + t("quitar_s") + "</button>");
    app.innerHTML = h.join("");
    previo();
  }
  function previo() {
    var el = $("previo"); if (!el) return;
    var s = borrador.sector, r = planDe(borrador.para, s), av = avisoHoras(r);
    el.innerHTML = "<span>" + t("te_tocaria") + "</span><strong>" + titular(r) + '</strong><span class="suave">' + cantidad(r, s) + "</span>" + (av ? '<span class="ojo-t">' + av + "</span>" : "");
  }

  // ------------------------------------------------------------ cuaderno
  function cuaderno() {
    var ps = {}, h = ['<h1>' + t("b_cuaderno") + "</h1>"], l = Q.ordenar(apuntes);
    l.forEach(function (a) { if (a.parcela) ps[a.parcela] = 1; });
    var nombres = Object.keys(ps).sort(); if (filtro && !ps[filtro]) filtro = "";
    if (aviso) h.push('<p class="sello" role="status">' + esc(aviso) + "</p>");
    if (parcelas.length) h.push('<div class="tres no-papel">' + ["riego", "abono", "nota"].map(function (k) { return '<a class="op" href="#/cuaderno/nuevo/' + k + '">+ ' + t("t_" + k) + "</a>"; }).join("") + "</div>");
    else h.push("<p>" + t("cua_sin_parcela") + '</p><a class="boton lleno" href="#/nueva">' + t("anadir") + "</a>");
    if (nombres.length > 1) h.push('<label class="campo no-papel" for="filtro">' + t("parcela") + '<select id="filtro"><option value="">' + t("todas") + "</option>" + nombres.map(function (n) { return '<option' + (n === filtro ? " selected" : "") + ' value="' + esc(n) + '">' + esc(n) + "</option>"; }).join("") + "</select></label>");
    l = l.filter(function (a) { return !filtro || a.parcela === filtro; });
    if (!l.length && parcelas.length) h.push('<p class="suave">' + t("cua_vacio") + "</p>");
    var mes = "";
    l.forEach(function (a) {
      var m = new Intl.DateTimeFormat(lang === "ca" ? "ca-ES" : "es-ES", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(a.fecha + "T12:00:00Z"));
      if (m !== mes) { h.push((mes ? "</ul>" : "") + "<h2 class=\"mes\">" + m + '</h2><ul class="apuntes">'); mes = m; }
      var q = a.tipo === "riego" ? horas(Math.round(a.min)) + " · " + fmt(a.mm * 10, 0) + " m³/ha" : a.tipo === "abono" ? a.producto + (a.kgha ? " · " + fmt(a.kgha, a.kgha % 1 ? 1 : 0) + " kg/ha" : "") : a.texto;
      h.push("<li><div><span class=\"suave peq\">" + fecha(a.fecha, true) + " · " + t("t_" + a.tipo) + "</span><strong>" + esc(q) + '</strong><span class="peq">' + esc(a.parcela) + (a.cultivo ? " · " + (T[lang].cultivos[a.cultivo] || "") : "") + (a.sigpac ? " · SIGPAC " + a.sigpac : "") + "</span>" + (a.tipo === "abono" && a.texto ? '<span class="peq">' + esc(a.texto) + "</span>" : "") +
        '</div><button type="button" class="no-papel" data-a="borrar_apunte" data-i="' + a.id + '" data-k="x' + a.id + '" aria-label="' + t("borrar_a") + ": " + esc(q) + '">' + t(armado === "x" + a.id ? "seguro" : "borrar_a") + "</button></li>");
    });
    if (mes) h.push('</ul><div class="dos no-papel"><button type="button" class="boton" data-a="csv">' + t("csv") + '</button><button type="button" class="boton" data-a="imprimir">' + t("imprimir") + "</button></div>");
    h.push('<p class="aviso peq">' + t("cua_aviso") + "</p>");
    app.innerHTML = h.join("");
  }
  function formApunte(r) {
    if (!parcelas.length) return ir("#/cuaderno", true);
    var h = [volver(r.p ? "#/p/" + r.p.id + "/" + r.i : "#/cuaderno", r.p ? r.p.nombre : t("b_cuaderno")) + "<h1>" + t("n_" + r.tipo) + "</h1>"], hoy = hoyMadrid(), sug = null;
    if (r.p) {
      var s = r.p.sectores[r.i], x = planDe(r.p, s); sug = x.estado === "riega" ? x.minutos : null;
      h.push('<p class="suave">' + esc(r.p.nombre) + " · " + T[lang].cultivos[s.cultivo] + "</p>");
    } else h.push('<label class="campo" for="a_donde">' + t("a_donde") + '<select id="a_donde">' + parcelas.map(function (p) {
      return p.sectores.map(function (s, i) { return '<option value="' + p.id + "/" + i + '">' + esc(p.nombre) + " · " + T[lang].cultivos[s.cultivo] + (p.sectores.length > 1 ? " " + (i + 1) : "") + "</option>"; }).join("");
    }).join("") + "</select></label>");
    h.push('<label class="campo" for="a_fecha">' + t("a_fecha") + '<input type="date" id="a_fecha" max="' + hoy + '" value="' + hoy + '"></label>');
    if (r.tipo === "riego") h.push('<div class="dos">' + campo("a_h", t("a_h"), 'inputmode="numeric" value="' + (sug ? Math.floor(sug / 60) : "") + '"') + campo("a_m", t("a_m"), 'inputmode="numeric" value="' + (sug ? sug % 60 : "") + '"') + "</div>" + (sug ? '<p class="suave peq">' + t("a_sug") + "</p>" : ""));
    if (r.tipo === "abono") h.push(campo("a_prod", t("a_prod"), 'maxlength="80"') + campo("a_kg", t("a_kg"), 'inputmode="decimal"'));
    if (r.tipo !== "riego") h.push('<label class="campo" for="a_txt">' + t(r.tipo === "nota" ? "t_nota" : "a_obs") + '<textarea id="a_txt" rows="3" maxlength="300"></textarea></label>');
    h.push('<p id="falta" class="ojo-t" role="alert"></p><button type="button" class="boton lleno" data-a="apuntar">' + t("guardar") + "</button>");
    app.innerHTML = h.join("");
  }

  // ------------------------------------------------------------ mas
  function mas() {
    var q = "?lang=" + lang, ios = /iPhone|iPad|iPod/.test(navigator.userAgent), puesta = window.matchMedia("(display-mode: standalone)").matches;
    app.innerHTML = "<h1>" + t("b_mas") + "</h1>" + (aviso ? '<p class="sello" role="status">' + esc(aviso) + "</p>" : "") +
      (puesta ? "" : "<section><h2>" + t("instalar_t") + "</h2><p>" + t(ios ? "instalar_ios" : "instalar") + "</p>" + (instalar ? '<button type="button" class="boton" data-a="instalar">' + t("instalar_b") + "</button>" : "") + "</section>") +
      "<section><h2>" + t("copia_t") + "</h2><p>" + t("copia") + '</p><button type="button" class="boton" data-a="copia">' + t("copia_b") + '</button><label class="boton plano" for="restaura">' + t("copia_r") + '<input type="file" id="restaura" accept=".json,application/json" class="oculto"></label></section>' +
      '<section class="enlaces"><h2>' + t("info_t") + '</h2><a href="../' + q + '">' + t("pie_datos") + '</a><a href="../' + q + '#marcador">' + t("pie_acierto") + '</a><a href="../' + q + '#boletin">' + t("pie_boletin") + '</a><a href="../privacidad.html' + q + '">' + t("pie_priv") + "</a></section>" +
      '<p class="suave peq">' + t("pie_priv_txt") + '</p><p class="suave peq">' + t("pie_fuentes") + "</p>";
  }
  var instalar = null;
  window.addEventListener("beforeinstallprompt", function (e) { e.preventDefault(); instalar = e; if (ruta().v === "mas") pintar(); });
  function bajar(nombre, texto, tipo) {
    var u = URL.createObjectURL(new Blob([texto], { type: tipo })), a = document.createElement("a");
    a.href = u; a.download = nombre; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(u); }, 10000);
  }
  // Une la copia con lo que hay: lo de la copia manda si coincide el identificador
  function unir(a, b) { var m = {}; a.concat(b).forEach(function (x) { m[x.id] = x; }); return Object.keys(m).map(function (k) { return m[k]; }); }
  function restaurar(f) {
    f.text().then(function (x) {
      var j = JSON.parse(x), p = S.limpiar(j), q = Q.limpiar(j);
      if (!p.length && !q.length) throw new Error("vacia");
      parcelas = unir(parcelas, p); apuntes = unir(apuntes, q);
      aviso = guardar() && guardarApuntes() ? t("copia_ok", { p: p.length, a: q.length }) : t("no_guarda");
    }).catch(function () { aviso = t("copia_mal"); }).then(pintar);
  }

  function leerCampo(inp) {
    var f = inp.getAttribute("data-f"), s = borrador.sector;
    if (f === "suelo" || f === "fase" || f === "inicio") s[f] = inp.value;
    else {
      var v = parseFloat(inp.value.replace(",", ".")), max = +inp.getAttribute("data-max");
      v = isFinite(v) && v > 0 ? Math.min(v, max) : 0;
      if (f === "n") { v = Math.max(1, Math.min(7, Math.round(v))); if (v !== s.dias.filter(Boolean).length) s.dias = S.dias(v); }
      else s[f] = v;
    }
    if (f === "ef") $("ef_mal").hidden = !s.ef || !!S.eficiencia(s.ef);
    previo();
  }

  // ------------------------------------------------------------ acciones
  var A = {
    idioma: function () { lang = lang === "es" ? "ca" : "es"; escribir(CLAVE_IDIOMA, lang); pintar(); },
    ver: function (e) { ir("#/p/" + ruta().p.id + "/" + e.getAttribute("data-i"), true); },
    dia: function (e) {
      var r = ruta(), s = r.p.sectores[r.i], j = +e.getAttribute("data-i");
      s.dias[j] = !s.dias[j];
      if (!s.dias.some(Boolean)) s.dias[j] = true;
      guardar(); pintar();
    },
    gps: function () {
      if (!navigator.geolocation) { lugar(t("ubic_no")); return; }
      navigator.geolocation.getCurrentPosition(function (g) { if ($("lugar")) situar(g.coords.latitude, g.coords.longitude); }, function () { if ($("lugar")) lugar(t("ubic_no")); }, { enableHighAccuracy: true, timeout: 15000 });
    },
    coords: function () {
      var la = parseFloat($("lat").value.replace(",", ".")), lo = parseFloat($("lon").value.replace(",", "."));
      if (isFinite(la) && isFinite(lo)) situar(la, lo); else lugar(t("fuera_zona"));
    },
    sigpunto: function () { var b = borrador.parcela; sigpac("recinfobypoint/4326/" + b.lon.toFixed(5) + "/" + b.lat.toFixed(5), [b.lat, b.lon]); },
    sigcodigo: function () {
      var c = ["s_prov", "s_mun", "s_pol", "s_par", "s_rec"].map(function (i) { return parseInt($(i).value, 10); });
      if (c.some(function (n) { return !(n > 0); })) { lugar(t("sig_nada")); return; }
      sigpac("recinfo/" + [c[0], c[1], 0, 0, c[2], c[3], c[4]].join("/"));
    },
    copa: function (e) { var s = borrador.sector, k = +e.getAttribute("data-c"); s.copa = s.copa === k ? 0 : k; borrador.abierto = $("op_mas").open; pintar(); },
    cultivo: function (e) {
      var c = e.getAttribute("data-c");
      if (borrador.sector && ruta().v === "sector") {
        var nuevo = !borrador.para.sectores[borrador.i];
        if (nuevo) borrador.sector = S.sectorNuevo(c); else { borrador.sector.cultivo = c; borrador.sector.copa = 0; borrador.sector.inicio = ""; borrador.sector.fase = "calendario"; }
        pintar();
      } else {
        borrador.cultivo = c; borrador.sector = null;
        app.querySelectorAll("[data-a=cultivo]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === e)); });
      }
    },
    sistema: function (e) {
      var k = e.getAttribute("data-c"), s = borrador.sector; if (k === s.sistema) return;
      s.sistema = k;
      if (k === "superficie") { s.sup = s.sup || 1000; s.q = 20; }
      else if (k === "aspersion") { s.a = 12; s.b = 12; s.q = 1500; }
      else { var b = S.PARTIDA[s.cultivo]; b = b.sistema === "goteo" ? b : { a: 1, b: .5, g: 1, q: 2 }; s.a = b.a; s.b = b.b; s.g = b.g; s.q = b.q; }
      borrador.abierto = $("op_mas").open; pintar();
    },
    paso: function (e) {
      var inp = $("f_" + e.getAttribute("data-f")), d = +e.getAttribute("data-d"), min = Math.abs(d);
      var v = Math.round(((parseFloat(inp.value.replace(",", ".")) || 0) + d) * 100) / 100;
      inp.value = String(Math.max(min, Math.min(+inp.getAttribute("data-max"), v))).replace(".", ","); leerCampo(inp);
    },
    parcela_ok: function () {
      var b = borrador.parcela;
      if (b.lat === null) { $("falta").textContent = t("falta_punto"); return; }
      b.nombre = $("nombre").value.trim() || t("nombre_ej");
      if (borrador.nueva) { ir("#/nueva/riego"); return; }
      parcelas = parcelas.map(function (p) { return p.id === b.id ? b : p; });
      guardar(); borrador = null; ir("#/p/" + b.id);
    },
    sector_ok: function () {
      var b = borrador, p = b.para;
      if (!b.sector.id) b.sector.id = nuevoId();
      b.sector.ef = S.eficiencia(b.sector.ef);
      p.sectores[b.i || 0] = b.sector;
      if (b.nueva) parcelas.push(p);
      var i = b.i || 0; guardar(); borrador = null; ir("#/p/" + p.id + "/" + i, true);
    },
    borrar: function (e) {
      if (armado !== "borrar") { armado = "borrar"; e.textContent = t("borrar_si"); e.classList.add("seguro"); return; }
      var id = borrador.parcela.id; parcelas = parcelas.filter(function (p) { return p.id !== id; }); guardar(); borrador = null; ir("#/", true);
    },
    apuntar: function () {
      var r = ruta(), p = r.p, i = r.i, f = $("a_fecha").value;
      if (!p) { var v = $("a_donde").value.split("/"); p = parcelas.filter(function (x) { return x.id === v[0]; })[0]; i = +v[1]; if (!p) return; }
      var s = p.sectores[i], mal = function (k) { $("falta").textContent = t(k); };
      if (!Q.fechaOk(f) || f > hoyMadrid()) return mal("mal_fecha");
      var a = { id: nuevoId(), tipo: r.tipo, fecha: f, p: p.id, s: s.id, parcela: p.nombre, cultivo: s.cultivo, sigpac: p.sigpac ? p.sigpac.ref : "" };
      if (r.tipo === "riego") {
        a.min = (parseFloat($("a_h").value.replace(",", ".")) || 0) * 60 + (parseFloat($("a_m").value.replace(",", ".")) || 0);
        if (!(a.min > 0 && a.min <= 1440)) return mal("mal_horas");
        a.mm = Q.mm(S.instalacion(s), a.min);
        if (!(a.mm > 0)) return mal("sin_caudal_det");
      } else {
        a.texto = $("a_txt").value.trim();
        if (r.tipo === "abono") { a.producto = $("a_prod").value.trim(); a.kgha = parseFloat($("a_kg").value.replace(",", ".")) || 0; }
        if (!(r.tipo === "abono" ? a.producto : a.texto)) return mal("mal_vacio");
      }
      apuntes = apuntes.concat(Q.limpiar({ apuntes: [a] }));
      var ok = guardarApuntes();
      ir(r.p ? "#/p/" + p.id + "/" + i : "#/cuaderno", true);
      aviso = t(ok ? "apuntado" : "no_guarda"); pintar();
    },
    borrar_apunte: function (e) {
      var id = e.getAttribute("data-i");
      if (armado !== "x" + id) { armado = "x" + id; pintar(); return; }
      apuntes = apuntes.filter(function (a) { return a.id !== id; }); armado = null; guardarApuntes(); pintar();
    },
    csv: function () {
      var l = apuntes.filter(function (a) { return !filtro || a.parcela === filtro; });
      bajar("cuaderno-riego-" + hoyMadrid() + ".csv", Q.csv(l, T[lang].cab, { tipos: { riego: t("t_riego"), abono: t("t_abono"), nota: t("t_nota") }, cultivos: T[lang].cultivos }), "text/csv;charset=utf-8");
    },
    imprimir: function () { window.print(); },
    copia: function () { bajar("mis-parcelas-" + hoyMadrid() + ".json", JSON.stringify({ v: 1, parcelas: parcelas, apuntes: apuntes }), "application/json"); },
    instalar: function () { if (instalar) { instalar.prompt(); instalar = null; pintar(); } },
    quitar: function (e) {
      if (armado !== "quitar") { armado = "quitar"; e.textContent = t("quitar_si"); e.classList.add("seguro"); return; }
      var p = borrador.para; p.sectores.splice(borrador.i, 1); guardar(); borrador = null; ir("#/p/" + p.id, true);
    }
  };
  document.addEventListener("click", function (ev) {
    var e = ev.target.closest && ev.target.closest("button[data-a]");
    if (e && A[e.getAttribute("data-a")]) A[e.getAttribute("data-a")](e);
  });
  app.addEventListener("input", function (ev) {
    var e = ev.target;
    if (e.id === "nombre") borrador.parcela.nombre = e.value;
    else if (e.id === "s_prov") municipios(e.value);
    else if (e.id === "filtro") { filtro = e.value; pintar(); }
    else if (e.id === "restaura") { if (e.files[0]) restaurar(e.files[0]); }
    else if (e.getAttribute("data-f")) leerCampo(e);
  });

  function cargarDatos() {
    Object.keys(S.REGIONES).forEach(function (r) {
      fetch(S.REGIONES[r].dir + "ultimo.json", { credentials: "omit", cache: "no-cache" })
        .then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); })
        .then(function (d) { datos[r] = d; }, function () { datos[r] = "error"; })
        .then(function () { var v = ruta().v; if (v === "casa" || v === "ver") pintar(); else if (v === "sector") previo(); });
    });
  }

  lang = /[?&]lang=ca(&|$)/.test(location.search) ? "ca" : /[?&]lang=es(&|$)/.test(location.search) ? "es" : leer(CLAVE_IDIOMA) === "ca" ? "ca" : "es";
  cargarParcelas(); cargarApuntes();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(function () {});
  window.addEventListener("hashchange", pintar);
  window.addEventListener("storage", function (e) { if ((e.key === CLAVE || e.key === CLAVE_CUADERNO) && !borrador && ruta().v !== "formApunte") { cargarParcelas(); cargarApuntes(); pintar(); } });
  pintar();
  cargarDatos();
})();
