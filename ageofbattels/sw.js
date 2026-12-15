// 기존 웹 플레이의 캐시만 정리하고 오프라인 실행을 종료한다.
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil((async () => {
  const scope = self.registration.scope;
  for (const name of await caches.keys()) {
    if (!name.startsWith('aob-app-')) continue;
    const cache = await caches.open(name);
    const requests = await cache.keys();
    const ours = requests.filter(request => request.url.startsWith(scope));
    if (ours.length === requests.length) await caches.delete(name);
    else await Promise.all(ours.map(request => cache.delete(request)));
  }
  await self.clients.claim();
  await self.registration.unregister();
})()));
