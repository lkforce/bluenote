'use strict';
(() => {
  const install = document.getElementById('pwa-install');
  const update = document.getElementById('pwa-update');
  const notice = document.getElementById('pwa-state');
  let prompt, registration, reloading = false;
  const standalone = () => matchMedia('(display-mode: standalone)').matches;
  function connection() { notice.hidden = navigator.onLine; notice.textContent = navigator.onLine ? '' : '오프라인입니다. 인터넷에 연결한 후 다시 이용해 주세요.'; }
  connection(); addEventListener('online', connection); addEventListener('offline', connection);
  addEventListener('beforeinstallprompt', event => { event.preventDefault(); prompt = event; install.hidden = standalone(); });
  install.addEventListener('click', async () => {
    if (!prompt) return;
    const invitation = prompt; prompt = null; install.hidden = true;
    await invitation.prompt(); await invitation.userChoice;
  });
  addEventListener('appinstalled', () => { prompt = null; install.hidden = true; });
  if (!('serviceWorker' in navigator) || !isSecureContext) return;
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (reloading) location.reload(); });
  update.addEventListener('click', () => { if (registration?.waiting) { reloading = true; registration.waiting.postMessage({type:'ACTIVATE_UPDATE'}); } });
  navigator.serviceWorker.register('/bluenote/service-worker.js', {scope:'/bluenote/', updateViaCache:'none'}).then(reg => {
    registration = reg;
    const available = () => { update.hidden = !(reg.waiting && navigator.serviceWorker.controller); };
    available();
    reg.addEventListener('updatefound', () => { const worker = reg.installing; worker?.addEventListener('statechange', available); });
  }).catch(() => { /* Normal browser navigation remains available. */ });
})();
