/* Abre la app sin cobertura con lo ultimo descargado. Primero siempre la red; la copia, solo si falla.
 * Solo guarda ficheros de esta web: ni teselas del mapa ni respuestas de SIGPAC. */
"use strict";
var CACHE = "riego-v2";
var BASE = ["./", "app.css?v=1", "../balance.js?v=4", "cultivos.js?v=2", "sectores.js?v=3", "cuaderno.js?v=1", "textos.js?v=2", "app.js?v=2",
  "../fuentes/archivo.woff2", "app.webmanifest", "icono-192.png"];
self.addEventListener("install", function (e) { e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(BASE); }).then(function () { return self.skipWaiting(); })); });
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (l) { return Promise.all(l.filter(function (k) { return k !== CACHE && k.indexOf("riego-") === 0; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); }));
});
var ESPERA = 4000;   // con mala cobertura la red puede tardar un minuto en fallar: a los 4 s se abre la copia, si la hay
self.addEventListener("fetch", function (e) {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== self.location.origin) return;
  var red = fetch(e.request).then(function (r) {
    if (!r.ok) return r;
    var c = r.clone();
    return caches.open(CACHE).then(function (k) { return k.put(e.request, c); }).then(function () { return r; }, function () { return r; });
  });
  function copia() { return caches.match(e.request, { ignoreSearch: e.request.mode === "navigate" }); }
  e.waitUntil(red.catch(function () {}));          // si llega tarde, la copia queda al dia para la proxima vez
  e.respondWith(Promise.race([red, new Promise(function (ok) { setTimeout(ok, ESPERA); }).then(copia).then(function (r) { return r || red; })])
    .catch(function () { return copia().then(function (r) { return r || Response.error(); }); }));
});
