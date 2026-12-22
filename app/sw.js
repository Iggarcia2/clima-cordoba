// Guarda la app para que abra sin conexión.
const VERSION = 'clima-cba-__VERSION__';
const BASE = ['./', 'index.html', 'app.css', 'app.js', 'manifest.webmanifest', 'iconos/icono-192.png', 'iconos/icono-512.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(VERSION).then(c => c.addAll(BASE)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
// Todo lo propio: red primero (así cada cambio de la app se ve enseguida) y copia guardada si no hay conexión.
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  const clave = url.pathname.includes('/datos/') ? url.pathname : e.request;
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const c = r.clone(); caches.open(VERSION).then(k => k.put(clave, c)); } return r; })
    .catch(() => caches.match(clave)));
});
