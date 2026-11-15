const CACHE_NAME = 'iyou-muse-cache-v1';
const STATIC_ASSETS = [
  '/',
  '/static/css/output.css',
  '/manifest.json',
  '/static/img/logo_square_light.png',
  '/static/img/logo_square_dark.png',
  '/static/img/logo_square.png',
  '/static/img/logo_square_sm.png',
  '/static/img/icon-192.png',
  '/static/img/icon-512.png',
  '/static/img/favicon.ico'
];

const BYPASS_PREFIXES = [
  '/api/',
  '/oidc/',
  '/admin/',
  '/exhibit/',
  '/healthz/',
  '/health/'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;

  const url = new URL(event.request.url);

  // Network bypass for Enclave bridge or non-origin API endpoints
  if (url.host.includes('127.0.0.1:9001') || url.port === '9001') {
    return;
  }

  // Network bypass for dynamic mutations, auth flows, health probes, and APIs
  const isBypass = BYPASS_PREFIXES.some((prefix) => url.pathname.startsWith(prefix));
  if (isBypass) {
    return;
  }

  event.respondWith(
    caches.match(event.request).then((cached) => cached || fetch(event.request))
  );
});
