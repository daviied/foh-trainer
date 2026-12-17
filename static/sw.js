// Network first, so a new version and the login always apply. The cache is for offline use.
const NAME = 'foh-trainer-1';
const FILES = ['./', 'style.css', 'manifest.webmanifest', 'icons/icon.svg', 'icons/icon-192.png', 'fonts/bsc500.woff2', 'fonts/bsc600.woff2', 'fonts/bsc700.woff2', ...['app', 'data', 'state', 'sim', 'gfx', 'icons', 'kit', 'p_home', 'p_sys', 'p_fx', 'p_lib', 'p_view'].map(n => `js/${n}.js`)];
const ok = r => r && r.ok && !r.redirected && r.type === 'basic';
addEventListener('install', e => { skipWaiting(); e.waitUntil(caches.open(NAME).then(c => Promise.all(FILES.map(async f => { const r = await fetch(f, { cache: 'no-cache' }); if (ok(r)) await c.put(f, r); }))).catch(() => {})); });
addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n !== NAME).map(n => caches.delete(n)))).then(() => clients.claim())));
addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin || /\/(login|healthz)/.test(u.pathname)) return;
  e.respondWith(fetch(e.request).then(r => { if (ok(r)) { const c = r.clone(); e.waitUntil(caches.open(NAME).then(s => s.put(e.request, c))); } return r; }).catch(async () => (await caches.match(e.request, { ignoreSearch: true })) || Response.error()));
});
