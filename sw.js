// ============================================================
// SEQUENCE LAB Service Worker
// ============================================================
// バージョンを上げるとキャッシュが全更新される。
// PRECACHE_URLS の物（manifest.json・アイコン）を変えた時だけ、この数字を上げる。
// spa.html は stale-while-revalidate で配るので、変えても上げなくていい。
// ============================================================
const CACHE_VERSION = 'v162';
const CACHE_NAME = `sequence-lab-${CACHE_VERSION}`;

// プリキャッシュ対象（アプリシェル）
const PRECACHE_URLS = [
  './manifest.json',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png'
];

// API は絶対にキャッシュしない（古いデータを見せないため）
const NO_CACHE_PATTERNS = [
  /script\.google\.com/,
  /googleusercontent\.com/,
  /drive\.google\.com/,
  /docs\.google\.com/
  // 2026-09-03: /spa/ をキャッシュ対象外から外した。spa.html は同一オリジンの stale-while-revalidate
  // （キャッシュを即返し・裏で最新を取得）になる＝LINE WORKS等から毎回開き直しても本体の読込が一瞬。
  // 代わりにアプリ更新は「次の次」に開いた時に反映。GAS(API)は引き続き絶対にキャッシュしない
];

// ===== install: プリキャッシュ =====
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => {
        // 個別にaddして、1つ失敗しても全体が止まらないように
        return Promise.all(
          PRECACHE_URLS.map((url) =>
            cache.add(url).catch((err) => {
              console.warn('[SW] precache失敗:', url, err);
            })
          )
        );
      })
      .then(() => self.skipWaiting())
  );
});

// ===== activate: 古いキャッシュ削除 =====
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys
          .filter((k) => k.startsWith('sequence-lab-') && k !== CACHE_NAME)
          .map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

// ===== fetch: ルーティング =====
self.addEventListener('fetch', (event) => {
  const req = event.request;
  const url = new URL(req.url);

  // GET以外は素通し
  if (req.method !== 'GET') return;

  // API系は絶対キャッシュしない（ネットワーク直行、失敗は失敗のまま）
  if (NO_CACHE_PATTERNS.some((re) => re.test(url.href))) {
    return; // デフォルト挙動（ネットワーク取得）に任せる
  }

  // クロスオリジンは素通し
  if (url.origin !== self.location.origin) return;

  // ?nocache= 付きは素通し（キャッシュに入れない・読まない）。spa.html が新版の有無を見る ver.txt の取得と、ローカル検証用（2026-09-17）
  if (url.searchParams.has('nocache')) return;

// 同一オリジンの静的リソース：stale-while-revalidate
// キャッシュから即返してUIを速く表示、裏でネットワーク取得して次回用に更新
// spa.html は ?go=cases などの末尾を外した 1 つの控えにまとめる（2026-11-30：末尾ごとに別の控えになっていて、
// しばらく開いていない ?go=… の画面を開くと古い版が先に出ていた。iller「sw.js直して」）
  const key = url.pathname.endsWith('/spa/spa.html') ? url.origin + url.pathname : req;
  event.respondWith(
    caches.match(key).then((cached) => {
      const fetchPromise = fetch(req)
        .then((res) => {
          if (res.ok && res.status === 200) {
            const resClone = res.clone();
            caches.open(CACHE_NAME).then((cache) => {
              cache.put(key, resClone).catch(() => {});
            });
          }
          return res;
        })
        .catch(() => cached || Response.error());
      // キャッシュがあれば即返す、無ければネットワーク待ち
      return cached || fetchPromise;
    })
  );
});

// ===== message: 手動更新トリガー（任意） =====
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});
