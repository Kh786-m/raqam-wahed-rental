/* Offline shell for رقم واحد. CSS/JS/HTML: network first. Images/fonts: cache first. */
const CACHE = 'rw-shell-v7';
const SHELL = [
  './',
  './index.html',
  './about.html',
  './terms.html',
  './privacy.html',
  './en/',
  './en/index.html',
  './en/about.html',
  './en/terms.html',
  './en/privacy.html',
  './assets/style.css',
  './assets/app.js',
  './assets/pwa.js',
  './assets/catalog.js',
  './assets/offers.js',
  './assets/fonts/cairo-arabic.woff2',
  './assets/fonts/cairo-latin.woff2',
  './favicon.svg',
  './manifest.webmanifest',
  './assets/icons/icon-192.png',
  './assets/icons/icon-512.png'
];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  const accept = req.headers.get('accept') || '';
  const isHTML = req.mode === 'navigate' || accept.includes('text/html');
  const path = url.pathname;
  if (/\/(admin\.html|assets\/admin[^/]*)$/.test(path)) return;   // admin panel + sealed token: never cached
  const networkFirst = isHTML || /\.(js|css|json|webmanifest|xml|txt)$/.test(path) || /\/$/.test(path);

  if (networkFirst) {
    event.respondWith(
      fetch(req).then(res => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put(req, copy));
        }
        return res;
      }).catch(() => caches.match(req).then(r => r || (isHTML ? caches.match('./index.html') : undefined)))
    );
    return;
  }

  event.respondWith(
    caches.match(req).then(hit => hit || fetch(req).then(res => {
      if (res && res.ok) {
        const copy = res.clone();
        caches.open(CACHE).then(c => c.put(req, copy));
      }
      return res;
    }))
  );
});
