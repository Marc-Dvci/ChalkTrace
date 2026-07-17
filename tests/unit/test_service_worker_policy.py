from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_service_worker_caches_only_safe_public_api_gets() -> None:
    worker = (ROOT / "apps" / "web" / "public" / "sw.js").read_text(encoding="utf-8")
    assert 'const CACHE = "chalktrace-release-v5"' in worker
    assert '"/api/v1/demo"' in worker
    assert '"/api/v1/proof-card/verify"' in worker
    assert 'const OFFLINE_SHELL = ["/manifest.webmanifest", "/icon.svg", ...SAFE_PUBLIC_API]' in worker
    assert 'event.request.method !== "GET"' in worker
    assert "/api/v1/attempts" not in worker
    assert "/api/v1/hints" not in worker
    assert "/api/v1/challenges" not in worker
    assert "SAFE_PUBLIC_API.has(url.pathname)" in worker
    assert 'const isCanonicalPublicProjection = url.search === ""' in worker
    assert "cache.put(canonicalRequest, copy)" in worker
    assert worker.count("cache.put(event.request, copy)") == 1
    assert 'cacheControl.includes("no-store")' in worker
    assert 'cacheControl.includes("private")' in worker
    assert 'event.data?.type !== "REVOKE_PATHS"' in worker
    assert "paths.has(new URL(request.url).pathname)" in worker


def test_service_worker_precaches_hashed_assets_and_refreshes_navigations() -> None:
    worker = (ROOT / "apps" / "web" / "public" / "sw.js").read_text(encoding="utf-8")
    assert 'html.matchAll(/(?:src|href)="(\\/assets\\/[^\\"]+)"/g)' in worker
    assert 'fetch("/", { cache: "no-store" })' in worker
    assert 'event.request.mode === "navigate"' in worker
    assert 'fetch(event.request, { cache: "no-store" })' in worker
    assert 'event.waitUntil(storeShell(response.clone()))' in worker
    assert 'cache.addAll([...OFFLINE_SHELL, ...assets])' in worker
    assert 'caches.match("/")' in worker
    assert "self.clients.claim()" in worker
    assert "Promise.all([" in worker


def test_offline_ui_promises_available_content_and_disables_connected_actions() -> None:
    app = (ROOT / "apps" / "web" / "src" / "App.tsx").read_text(encoding="utf-8")
    assert "offlineReady" in app
    assert "Offline · lesson ready" in app
    assert "Offline mode: the cached lesson, simulation, sources, and ProofCard are ready." in app
    assert "Offline · reload unavailable" in app
    assert "Connected actions resume automatically." in app
    assert "Offline · verified review works" not in app
    assert "grading, hints, scheduling, and sources remain available" not in app
    assert "disabled={!online || !selected || busy || !scenarioMatchesQuestion}" in app
    assert "disabled={!online || busy || explanation.trim().length < 2}" in app
