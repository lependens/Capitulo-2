/* Abre la app sin cobertura con lo ultimo descargado. Primero siempre la red; la copia, solo si falla.
 * Solo guarda ficheros de esta web: ni teselas del mapa ni respuestas de SIGPAC. */
"use strict";
var CACHE = "riego-v1";
var BASE = ["./", "app.css?v=1", "../balance.js?v=4", "cultivos.js?v=1", "sectores.js?v=2", "cuaderno.js?v=1", "textos.js?v=1", "app.js?v=1",
  "../fuentes/archivo.woff2", "app.webmanifest", "icono-192.png"];
self.addEventListener("install", function (e) { e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(BASE); }).then(function () { return self.skipWaiting(); })); });
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (l) { return Promise.all(l.filter(function (k) { return k !== CACHE && k.indexOf("riego-") === 0; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); }));
});
self.addEventListener("fetch", function (e) {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== self.location.origin) return;
  e.respondWith(fetch(e.request).then(function (r) {
    if (r.ok) { var c = r.clone(); e.waitUntil(caches.open(CACHE).then(function (k) { return k.put(e.request, c); })); }
    return r;
  }).catch(function () { return caches.match(e.request, { ignoreSearch: e.request.mode === "navigate" }).then(function (r) { return r || Response.error(); }); }));
});
