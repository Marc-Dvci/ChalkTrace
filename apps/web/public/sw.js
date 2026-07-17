const CACHE = "chalktrace-release-v5";
const SAFE_PUBLIC_API = new Set(["/api/v1/demo", "/api/v1/proof-card/verify"]);
const OFFLINE_SHELL = ["/manifest.webmanifest", "/icon.svg", ...SAFE_PUBLIC_API];

function assetPaths(html) {
  return [...new Set([...html.matchAll(/(?:src|href)="(\/assets\/[^\"]+)"/g)].map((match) => match[1]))];
}

async function storeShell(response) {
  const cache = await caches.open(CACHE);
  const html = await response.clone().text();
  const assets = assetPaths(html);
  await cache.put("/", response);
  await cache.addAll([...OFFLINE_SHELL, ...assets]);
}

async function installShell() {
  const response = await fetch("/", { cache: "no-store" });
  if (!response.ok) throw new Error("Unable to cache the ChalkTrace shell");
  await storeShell(response);
}

function responseCanBeStored(response) {
  const cacheControl = response.headers.get("cache-control")?.toLowerCase() ?? "";
  return response.ok && !cacheControl.includes("no-store") && !cacheControl.includes("private");
}

self.addEventListener("install", (event) => {
  event.waitUntil(installShell().then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    Promise.all([
      caches.keys().then((keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)))),
      self.clients.claim()
    ])
  );
});

self.addEventListener("message", (event) => {
  if (event.data?.type !== "REVOKE_PATHS" || !Array.isArray(event.data.paths)) return;
  const paths = new Set(event.data.paths);
  event.waitUntil(
    caches.keys().then(async (keys) => {
      for (const key of keys) {
        const cache = await caches.open(key);
        for (const request of await cache.keys()) {
          if (paths.has(new URL(request.url).pathname)) await cache.delete(request);
        }
      }
    })
  );
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/") && !SAFE_PUBLIC_API.has(url.pathname)) return;

  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request, { cache: "no-store" })
        .then((response) => {
          if (response.ok) event.waitUntil(storeShell(response.clone()));
          return response;
        })
        .catch(() => caches.match("/").then((cached) => cached || Response.error()))
    );
    return;
  }

  if (SAFE_PUBLIC_API.has(url.pathname)) {
    const canonicalRequest = new Request(url.pathname);
    const isCanonicalPublicProjection = url.search === "";
    event.respondWith(
      fetch(event.request)
        .then((response) => {
          if (isCanonicalPublicProjection && responseCanBeStored(response)) {
            const copy = response.clone();
            event.waitUntil(caches.open(CACHE).then((cache) => cache.put(canonicalRequest, copy)));
          }
          return response;
        })
        .catch(() => caches.match(canonicalRequest).then((cached) => cached || Response.error()))
    );
    return;
  }

  event.respondWith(
    caches.match(event.request).then((cached) => cached || fetch(event.request).then((response) => {
      if (responseCanBeStored(response)) {
        const copy = response.clone();
        event.waitUntil(caches.open(CACHE).then((cache) => cache.put(event.request, copy)));
      }
      return response;
    }))
  );
});
