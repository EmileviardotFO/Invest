// Application Invest Outlook (docs/app/) : coquille gardée hors ligne, données réseau d'abord.
// Changer VERSION quand la liste SHELL change.
const VERSION = 'io-app-v1';
const SHELL = ['./', './index.html', './manifest.webmanifest', './data/core.json', '../icon-192.png', '../icon.svg'];
self.addEventListener('install', e => e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith('io-app-') && x !== VERSION).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  // Réseau d'abord (données fraîches), cache en secours : graphiques et fiches consultés restent lisibles hors ligne
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const c = r.clone(); caches.open(VERSION).then(x => x.put(e.request, c)); } return r; })
    .catch(() => caches.match(e.request, {ignoreSearch: true})));
});
