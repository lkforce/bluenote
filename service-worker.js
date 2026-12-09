'use strict';
const CACHE = 'my-blue-note-shell-f2f97348ff06e3da7008';
const SHELL = ['/bluenote/assets/css/site.css','/bluenote/assets/icons/app-192.png','/bluenote/assets/icons/app-512.png'];
self.addEventListener('install', event => { event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL))); });
self.addEventListener('activate', event => { event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('my-blue-note-shell-') && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim())); });
self.addEventListener('message', event => { if (event.data?.type === 'ACTIVATE_UPDATE') self.skipWaiting(); });
const OFFLINE = '<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>오프라인 — MY BLUE NOTE</title><link rel="stylesheet" href="/bluenote/assets/css/site.css"><body><header class="site-header"><div class="header-inner"><span class="brand-name">MY BLUE NOTE</span></div></header><main class="container"><h1>인터넷 연결을 확인해 주세요</h1><p>앱은 설치되어 있지만 앨범 자료를 읽으려면 인터넷 연결이 필요합니다.</p><p>연결 후 아래 링크를 눌러 다시 열어 주세요.</p><p><a href="/bluenote/">MY BLUE NOTE 열기 →</a></p></main></body></html>';
self.addEventListener('fetch', event => {
  const request = event.request, url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin || !url.pathname.startsWith('/bluenote/') || url.search) return;
  // Deliberate allowlist: no HTML, JSON, credentials, local DB or personal data cached.
  if (SHELL.includes(url.pathname)) {
    event.respondWith(fetch(request).catch(() => caches.open(CACHE).then(cache => cache.match(url.pathname))));
  } else if (request.mode === 'navigate') {
    event.respondWith(fetch(request).catch(() => new Response(OFFLINE, {status:503, headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}})));
  }
});
