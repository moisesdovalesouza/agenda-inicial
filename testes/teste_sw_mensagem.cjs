// Etapa 4 (17/12): service worker dos avisos do chat (mensagem/sw.js), em node puro.
// Uso: node testes/teste_sw_mensagem.cjs
const fs = require('fs'), path = require('path'), vm = require('vm');
const codigo = fs.readFileSync(path.join(__dirname, '..', 'mensagem', 'sw.js'), 'utf8');
const falhas = []; const ok = (c, m) => { console.log((c ? 'OK  ' : 'FALHA ') + m); if (!c) falhas.push(m); };

function montar(janelas, script = 'https://moises.github.io/agenda-inicial/mensagem/sw.js'){
  const ouvintes = {}, avisos = [], abertas = [], recados = [];
  const self = {
    registration: { scope: 'https://moises.github.io/agenda-inicial/mensagem/', showNotification: async (t, o) => avisos.push([t, o]) },
    clients: {
      matchAll: async o => (o && o.includeUncontrolled ? janelas : []).map(j => ({ ...j, focus: async () => { j.focou = true; }, postMessage: d => recados.push([j.url, d]) })),
      openWindow: async u => abertas.push(u), claim: async () => {},
    },
    addEventListener: (n, f) => { ouvintes[n] = f; }, skipWaiting(){},
  };
  self.location = { href: script };
  vm.runInNewContext(codigo, { self, URL, console });
  const disparar = async (n, e) => { let p; ouvintes[n]({ ...e, waitUntil: x => { p = x; } }); await p; };
  return { disparar, avisos, abertas, recados };
}
const push = d => ({ data: { json: () => d } });
const base = { tipo: 'mensagem-inicial', app: 'agenda', title: 'Judite Lima', body: 'Nova mensagem', tag: 'mi:msg:u1', atencao: false, silencioso: false, vibrate: [120, 60, 120], de: 'u1' };

(async () => {
  // Sem a agenda aberta: aviso do sistema com nome, ícone e etiqueta próprios
  let t = montar([{ url: 'https://moises.github.io/outro-site/', focused: true }]);
  await t.disparar('push', push(base));
  ok(t.avisos.length === 1, 'sem a agenda aberta, mostra o aviso (outro site da mesma origem não conta)');
  const [titulo, o] = t.avisos[0];
  ok(titulo === 'Judite Lima' && o.body === 'Nova mensagem', 'título é quem mandou, sem o texto da mensagem');
  ok(o.icon.endsWith('/agenda-inicial/mensagem/icone-192.png') && o.badge.endsWith('/mensagem/selo-96.png'), 'ícone e selo próprios do Mensagem Inicial');
  ok(o.tag === 'mi:msg:u1' && o.renotify === true, 'etiqueta própria, separada dos avisos da agenda');
  ok(o.silent === false && JSON.stringify(o.vibrate) === '[120,60,120]', 'Disponível: com som e vibração');

  // Silencioso
  t = montar([]);
  await t.disparar('push', push({ ...base, silencioso: true, vibrate: [] }));
  ok(t.avisos[0][1].silent === true && t.avisos[0][1].vibrate.length === 0, 'Ausente ou Ocupado: aviso silencioso');

  // Atenção fica na tela até a pessoa ver
  t = montar([]);
  await t.disparar('push', push({ ...base, tag: 'mi:atencao:u1', atencao: true, vibrate: [300, 100, 300, 100, 600] }));
  ok(t.avisos[0][1].requireInteraction === true, 'chamar atenção: aviso fica até a pessoa ver');

  // Agenda na frente: o próprio chat avisa
  t = montar([{ url: 'https://moises.github.io/agenda-inicial/', focused: true }]);
  await t.disparar('push', push(base));
  ok(t.avisos.length === 0 && t.recados.length === 1, 'agenda na frente: sem aviso do sistema');

  // Agenda aberta mas em segundo plano: aviso do sistema
  t = montar([{ url: 'https://moises.github.io/agenda-inicial/#hoje', focused: false }]);
  await t.disparar('push', push(base));
  ok(t.avisos.length === 1, 'agenda em segundo plano: aviso do sistema');

  // Outros avisos não passam por aqui
  t = montar([]);
  await t.disparar('push', push({ titulo: 'Prazo', texto: 'x' }));
  ok(t.avisos.length === 0, 'ignora o que não é do chat');

  // Clique: sem janela, abre a agenda na conversa; com janela, foca e pede para abrir
  t = montar([]);
  await t.disparar('notificationclick', { notification: { data: { de: 'u1' }, close(){} } });
  ok(t.abertas[0] === 'https://moises.github.io/agenda-inicial/?chat=u1', 'clique sem a agenda aberta: abre na conversa');
  const j = { url: 'https://moises.github.io/agenda-inicial/', focused: false };
  t = montar([j]);
  await t.disparar('notificationclick', { notification: { data: { de: 'u1' }, close(){} } });
  ok(t.abertas.length === 0 && t.recados[0][1].tipo === 'mi-abrir' && t.recados[0][1].de === 'u1', 'clique com a agenda aberta: traz para a frente e abre a conversa');

  // Termo: registra com ?abrir=escritorio (a página inicial redireciona quem já entrou)
  t = montar([], 'https://termo.exemplo/mensagem/sw.js?abrir=escritorio');
  await t.disparar('notificationclick', { notification: { data: { de: 'u9' }, close(){} } });
  ok(t.abertas[0] === 'https://moises.github.io/agenda-inicial/escritorio?chat=u9', 'Termo: abre na página do escritório, na conversa');
  t = montar([], 'https://x/mensagem/sw.js?abrir=//mal.com');
  await t.disparar('notificationclick', { notification: { data: { de: 'u9' }, close(){} } });
  ok(t.abertas[0] === 'https://moises.github.io/agenda-inicial/?chat=u9', 'ignora destino estranho');

  console.log(falhas.length ? `\n${falhas.length} FALHA(S)` : '\nTUDO OK');
  process.exit(falhas.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
