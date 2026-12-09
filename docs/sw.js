// Site installable (l'app mobile a son propre cache io-app-*, dans docs/app/sw.js) : garde la page pour l'ouvrir hors ligne. Changer VERSION à chaque modification de la liste SHELL.
const VERSION = 'io-v1';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon.svg', './icon-192.png'];
self.addEventListener('install', e => e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith('io-v') && x !== VERSION).map(x => caches.delete(x)))).then(() => self.clients.claim())));
// Réseau d'abord (données fraîches), cache en secours
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request).then(r => { const c = r.clone(); caches.open(VERSION).then(x => x.put(e.request, c)); return r; }).catch(() => caches.match(e.request)));
});
