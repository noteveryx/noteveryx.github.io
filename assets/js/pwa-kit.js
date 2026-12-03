/* ==========================================================
   pwa-kit.js —— PWA 注册（Service Worker）
   ------------------------------------------------------------
   挂在所有页面上，负责：
     1) 注册 Service Worker
     2) 有新版本时提示用户刷新（而不是偷偷更新，避免打断正在看的内容）
     3) iOS Safari 不支持 SW 注册 —— 那里只靠 manifest 提供「添加到主屏幕」

   注意：**不要**在 file:// 协议下注册 SW（本地直接双击打开 html 时注册会报错）。
   ========================================================== */
(function () {
  'use strict';

  /* 本地直接打开文件（file://）时跳过 */
  if (location.protocol === 'file:') return;

  /* 浏览器不支持 SW（老 IE、file:// 等）—— 静默跳过 */
  if (!('serviceWorker' in navigator)) return;

  var swUrl = '../sw.js';   /* html/ 下的页面 */
  var rootSwUrl = './sw.js'; /* 根目录下的页面 */

  /* 根据当前路径判断 sw.js 在哪一层 */
  function resolveSwUrl() {
    var path = location.pathname;
    /* 路径里含 /html/ 的，用上一层的 sw.js */
    if (/\/html\//.test(path)) return swUrl;
    return rootSwUrl;
  }

  window.addEventListener('load', function () {
    var url = resolveSwUrl();
    navigator.serviceWorker.register(url).then(function (reg) {
      /* 有新版本装好了 —— 提示用户刷新 */
      reg.addEventListener('updatefound', function () {
        var nw = reg.installing;
        if (!nw) return;
        nw.addEventListener('statechange', function () {
          /* 已安装但还在「等待激活」状态，说明有旧 SW 在控制页面 */
          if (nw.state === 'installed' && navigator.serviceWorker.controller) {
            showUpdateTip(reg);
          }
        });
      });
    }).catch(function (err) {
      /* 注册失败不影响页面正常使用，静默处理 */
      console.warn('[pwa] Service Worker 注册失败：', err && err.message);
    });
  });

  /* ---------------- 有新版本：提示条 ---------------- */
  function showUpdateTip(reg) {
    if (document.getElementById('pwa-update-tip')) return;

    var tip = document.createElement('div');
    tip.id = 'pwa-update-tip';
    tip.setAttribute('role', 'status');
    tip.setAttribute('aria-live', 'polite');
    tip.style.cssText = [
      'position:fixed', 'left:50%', 'transform:translateX(-50%)',
      'bottom:calc(18px + env(safe-area-inset-bottom))', 'z-index:9999',
      'display:flex', 'align-items:center', 'gap:10px',
      'width:min(420px, calc(100vw - 24px))',
      'padding:11px 12px 11px 15px', 'border-radius:13px',
      'background:rgba(22,25,43,.96)', 'border:1px solid rgba(255,255,255,.14)',
      'color:#fff', 'font:600 13px/1.45 -apple-system,"PingFang SC",system-ui,sans-serif',
      'box-shadow:0 12px 34px rgba(0,0,0,.34)'
    ].join(';');

    var txt = document.createElement('span');
    txt.style.cssText = 'flex:1 1 auto;min-width:0';
    txt.textContent = '知识库有新版本';

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = '立即更新';
    btn.style.cssText = [
      'flex:0 0 auto', 'border:0', 'border-radius:9px', 'cursor:pointer',
      'padding:8px 13px', 'font:700 13px/1.2 inherit',
      'background:#42b983', 'color:#fff'
    ].join(';');
    btn.addEventListener('click', function () {
      if (reg.waiting) {
        reg.waiting.postMessage({ type: 'SKIP_WAITING' });
      }
      location.reload();
    });

    var close = document.createElement('button');
    close.type = 'button';
    close.setAttribute('aria-label', '关闭');
    close.textContent = '×';
    close.style.cssText = [
      'flex:0 0 auto', 'width:28px', 'height:28px', 'border:0',
      'border-radius:8px', 'cursor:pointer', 'background:rgba(255,255,255,.1)',
      'color:#fff', 'font-size:18px', 'line-height:1'
    ].join(';');
    close.addEventListener('click', function () {
      if (tip.parentNode) tip.parentNode.removeChild(tip);
    });

    tip.appendChild(txt);
    tip.appendChild(btn);
    tip.appendChild(close);
    document.body.appendChild(tip);
  }
})();
