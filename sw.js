// Keeps the app on the device so it opens without internet: fetched fresh when online, saved copy when not.
// The built-in kit (kit/) is stored by the page itself, in pieces, and version.json must be current,
// so this worker leaves both alone.
const APP = 'kc-app-v15';
const FILES = ['./', 'sf2.js', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/apple-touch-icon.png'];
self.addEventListener('install', e => e.waitUntil((async () => {
  const c = await caches.open(APP); await Promise.all(FILES.map(f => c.add(new Request(f, { cache: 'reload' })).catch(() => {})));
  await self.skipWaiting();
})()));
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith('kc-') && k !== APP) await caches.delete(k);
  await self.clients.claim();
})()));
async function kept(req) {
  const c = await caches.open(APP), hit = await c.match(req); if (hit) return hit;
  const r = await fetch(req); if (r.ok || r.type === 'opaque') c.put(req, r.clone()).catch(() => {}); return r;
}
async function fresh(req) {
  const c = await caches.open(APP), key = req.mode === 'navigate' ? './' : req;
  const net = fetch(req).then(r => { if (r.ok) c.put(key, r.clone()).catch(() => {}); return r; }), old = await c.match(key);
  if (!old) return net;                                  // nothing saved yet: wait for the network
  net.catch(() => {});
  return Promise.race([net, new Promise(ok => setTimeout(() => ok(old), 4000))]).catch(() => old);
}
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || /\/kit\/|\/version\.json$/.test(u.pathname)) return;
  if (/^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)) return e.respondWith(kept(e.request));
  if (u.origin === location.origin) e.respondWith(fresh(e.request));
});
