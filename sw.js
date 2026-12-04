/* ==========================================================
   sw.js —— Service Worker（离线可用 / 添加到主屏幕）
   ------------------------------------------------------------
   设计取舍（很重要，别随手改）：

   1) **只预缓存 app shell** —— HTML / CSS / JS / 图标。
      绝不预缓存 docs/ 下的上千篇文档。全量预缓存会让首次安装下载十几 MB，
      手机上装不动，用户会直接放弃安装。

   2) 文档走 **网络优先 + 缓存回退**：
      - 在线：直接用网络结果，同时后台更新缓存
      - 离线：返回缓存副本；没有缓存才报「离线且未缓存」

   3) 静态资源（css/js/图片/字体）走 **缓存优先 + 后台更新**：
      这些文件带 hash 或极少变动，缓存优先能秒开。

   4) PWA manifest（全站唯一一份，站点根的 manifest.json）走 **缓存优先**：
      离线时浏览器仍要读得到 manifest，否则装到主屏的应用启动白屏。

   缓存版本号 VERSION 改动时，用户下次打开会自动更新缓存。
   ⚠️ manifest 内容变了（改了 id / 名字等）也要把 VERSION 加一，
      否则缓存优先会一直给旧版本，用户加到主屏还是老样子。
   ========================================================== */

'use strict';

var VERSION = 'kb-v3';
var SHELL_CACHE = 'shell-' + VERSION;
var DATA_CACHE = 'data-' + VERSION;
var ASSET_CACHE = 'asset-' + VERSION;

/* 站点根目录 —— SW 作用域是站点根，路径都相对于它 */
var BASE = './';

/* ==========================================================
   预缓存清单：app shell
   ========================================================== */
var SHELL = [
  './',
  './index.html',
  './manifest.json',
  './assets/css/vue.css',
  './assets/css/theme-kit.css',
  './assets/css/themes.css',
  './assets/css/toolbox.css',
  './assets/css/game-kit.css',
  './assets/js/docsify.min.js',
  './assets/js/docsify-copy-code.min.js',
  './assets/js/sidebar-collapse.min.js',
  './assets/js/ebook-search.js',
  './assets/js/living-better-search.js',
  './assets/js/zoom-image.min.js',
  './assets/js/theme-kit.js',
  './assets/js/toolbox.js',
  './assets/js/game-kit.js',
  './assets/js/nav-kit.js',
  './assets/js/dock-kit.js',
  './assets/js/panel-kit.js',
  './assets/js/palette-kit.js',
  './assets/js/save-kit.js',
  './assets/js/text-kit.js',
  './assets/js/translate-kit.js',
  './assets/js/zoom-image.min.js',
  './assets/image/logo.png',
  './assets/image/favicon-round.png',
  './assets/image/pwa-192x192.png',
  './assets/image/pwa-512x512.png',
  './_sidebar.md'
];

/* ==========================================================
   路由判断
   ========================================================== */
function isSameOrigin(url) {
  return url.origin === self.location.origin;
}

/* 文档（markdown 正文）—— 网络优先，缓存回退 */
function isDoc(url) {
  return /\.md$/i.test(url.pathname);
}

/* 静态资源 —— 缓存优先 */
function isAsset(url) {
  return /\.(css|js|png|jpg|jpeg|gif|svg|webp|ico|woff2?|ttf|otf|mp4|webm)$/i.test(url.pathname);
}

/* PWA manifest —— 缓存优先
   全站唯一一份（站点根的 manifest.json），是「添加到主屏幕」能否离线工作的前提：
   离线时浏览器仍要读得到 manifest，否则装到主屏的应用启动就白屏。

   ⚠️ 以前是每页一份（<page>.manifest.json），现在合成一份了 ——
      启动路径靠「省略 start_url → 浏览器用当前页 URL」实现，见 scripts/gen_manifests.py。 */
function isManifest(url) {
  return /\/manifest\.json$/i.test(url.pathname);
}

/* ==========================================================
   安装：预缓存 app shell
   ========================================================== */
self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(SHELL_CACHE).then(function (cache) {
      /* 用 addAll 是「全成功或全失败」——
         任何一个文件 404 都会导致整个 SW 安装失败、页面永远拿不到离线能力。
         所以逐个 add，个别失败不影响整体。 */
      return Promise.all(SHELL.map(function (url) {
        return cache.add(new Request(url, { cache: 'reload' })).catch(function (err) {
          console.warn('[sw] 预缓存失败（忽略）：', url, err && err.message);
        });
      }));
    }).then(function () {
      return self.skipWaiting();
    })
  );
});

/* ==========================================================
   激活：清理旧版本缓存
   ========================================================== */
self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        if (k === SHELL_CACHE || k === DATA_CACHE || k === ASSET_CACHE) return null;
        return caches.delete(k);
      }));
    }).then(function () {
      return self.clients.claim();
    })
  );
});

/* ==========================================================
   请求拦截
   ========================================================== */
self.addEventListener('fetch', function (event) {
  var req = event.request;

  /* 只处理 GET；POST 等直接放行 */
  if (req.method !== 'GET') return;

  var url;
  try {
    url = new URL(req.url);
  } catch (e) {
    return;
  }

  /* 跨域资源不接管（比如远程素材下载），交给浏览器自己处理 */
  if (!isSameOrigin(url)) return;

  /* 导航请求（HTML 页面）—— 网络优先，离线回退到缓存的页面 */
  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req).then(function (res) {
        var copy = res.clone();
        caches.open(SHELL_CACHE).then(function (c) { c.put(req, copy); });
        return res;
      }).catch(function () {
        return caches.match(req).then(function (hit) {
          return hit || caches.match('./index.html').then(function (fallback) {
            return fallback || new Response(
              '<meta charset="utf-8"><h1>离线</h1><p>此页面尚未缓存，请联网后再打开一次。</p>',
              { headers: { 'Content-Type': 'text/html; charset=utf-8' }, status: 503 }
            );
          });
        });
      })
    );
    return;
  }

  /* 文档 —— 网络优先，缓存回退 */
  if (isDoc(url)) {
    event.respondWith(
      fetch(req).then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(DATA_CACHE).then(function (c) { c.put(req, copy); });
        }
        return res;
      }).catch(function () {
        return caches.match(req).then(function (hit) {
          if (hit) return hit;
          return new Response('离线且此资源尚未缓存。', {
            headers: { 'Content-Type': 'text/plain; charset=utf-8' },
            status: 503
          });
        });
      })
    );
    return;
  }

  /* PWA manifest —— 缓存优先（离线时「添加到主屏幕」要读得到它） */
  if (isManifest(url)) {
    event.respondWith(
      caches.match(req).then(function (hit) {
        var net = fetch(req).then(function (res) {
          if (res && res.ok) {
            var copy = res.clone();
            caches.open(SHELL_CACHE).then(function (c) { c.put(req, copy); });
          }
          return res;
        }).catch(function () { return hit; });
        return hit || net;
      })
    );
    return;
  }

  /* 静态资源 —— 缓存优先 + 后台更新 */
  if (isAsset(url)) {
    event.respondWith(
      caches.match(req).then(function (hit) {
        var net = fetch(req).then(function (res) {
          if (res && res.ok) {
            var copy = res.clone();
            caches.open(ASSET_CACHE).then(function (c) { c.put(req, copy); });
          }
          return res;
        }).catch(function () { return hit; });
        return hit || net;
      })
    );
    return;
  }
});

/* ==========================================================
   消息：页面可以主动要求跳过等待（更新提示）
   ========================================================== */
self.addEventListener('message', function (event) {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});
