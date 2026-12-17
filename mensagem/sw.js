/* Mensagem Inicial: avisos do chat fora da página (mesmo arquivo na Agenda Inicial e no Termo Inicial).
   Registro próprio (escopo ./mensagem/), separado do sw.js do app: inscrição própria no navegador,
   ícone e etiqueta próprios, sem misturar com os outros avisos do app.
   O servidor (msagem, convex/pacoteAvisos.ts) já decide pelo status de quem recebe:
   som e vibração, aviso silencioso ou nada. O texto da mensagem nunca vem no aviso. */
const BASE = new URL('../', self.registration.scope).href;
const ICONE = new URL('icone-192.png', self.registration.scope).href;
const SELO = new URL('selo-96.png', self.registration.scope).href;
// Página que abre ao tocar no aviso com o app fechado (o Termo registra com ?abrir=escritorio).
const ABRIR = BASE + ((new URL(self.location.href).searchParams.get('abrir') || '').match(/^[a-z0-9/-]{0,40}$/) || [''])[0];

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

/** Janelas da agenda abertas neste aparelho (mesma origem pode ter outros sites: só os desta pasta). */
async function janelas(){
  const l = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
  return l.filter(c => c.url.startsWith(BASE) && !c.url.startsWith(self.registration.scope));
}

self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch(x){ return; }
  if (d.tipo !== 'mensagem-inicial') return;
  e.waitUntil((async () => {
    const js = await janelas();
    // Com a agenda na frente, o próprio chat avisa (som, vibração e balanço): nada de aviso do sistema.
    if (js.some(c => c.focused)){ js.forEach(c => c.postMessage({ tipo: 'mi-aviso', de: d.de, atencao: !!d.atencao })); return; }
    await self.registration.showNotification(d.title || 'Mensagem Inicial', {
      body: d.body || 'Nova mensagem',
      icon: ICONE,
      badge: SELO,
      tag: d.tag || 'mi',
      renotify: true,
      silent: !!d.silencioso,
      vibrate: d.silencioso ? [] : (d.vibrate || []),
      requireInteraction: !!d.atencao,
      data: { de: d.de || '' },
    });
  })());
});

self.addEventListener('notificationclick', e => {
  e.notification.close();
  const de = (e.notification.data && e.notification.data.de) || '';
  e.waitUntil((async () => {
    const js = await janelas();
    if (js.length){
      const c = js[0];
      try { await c.focus(); } catch(x){}
      c.postMessage({ tipo: 'mi-abrir', de });
      return;
    }
    await self.clients.openWindow(ABRIR + (de ? '?chat=' + encodeURIComponent(de) : ''));
  })());
});
