// 17/12: menu de status do chat dentro da tela, atalho para as configurações e chat do celular acima do teclado. jsdom, sem navegador.
// Uso: NODE_PATH=<pasta com jsdom@24>/node_modules node testes/teste_menu_status_jsdom.cjs (CEL=1 para o celular). SAIDA=<pasta> grava o HTML.
const fs = require('fs'), path = require('path');
const SALVA = (f, h) => process.env.SAIDA && fs.writeFileSync(path.join(process.env.SAIDA, f), h);
const { JSDOM, VirtualConsole } = require('jsdom');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8').replace(/<script[^>]*src="https?:[^"]*"[^>]*><\/script>/g, '');
const vc = new VirtualConsole(), erros = [];
vc.on('jsdomError', e => { if (!/parse CSS/.test(e.message || '')) erros.push('JSDOM ' + (e.message || e)); }); vc.on('error', (...a) => erros.push('ERR ' + a.join(' ')));
const reg = { chamadas: [], subs: 0, desfeitas: 0 };
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost:8765/index.html?chat=u3', virtualConsole: vc,
  beforeParse(w){
    w.matchMedia = q => ({ matches: false, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} });
    w.IntersectionObserver = class { observe(){} unobserve(){} disconnect(){} };
    w.ResizeObserver = class { observe(){} unobserve(){} disconnect(){} };
    w.CSS = { escape: s => String(s).replace(/[^\w-]/g, c => '\\' + c) };
    w.scrollTo = () => {}; w.Element.prototype.animate = function(){ const a = { finished: Promise.resolve(), cancel(){}, finish(){}, play(){}, pause(){} }; setTimeout(() => { if (a.onfinish) a.onfinish(); }, 0); return a; }; w.Element.prototype.scrollIntoView = function(){};
    w.visualViewport = Object.assign(new w.EventTarget(), { offsetTop: 0, height: 800, width: 400 });
    w.localStorage.setItem('agendaInicial.conta', 'teste');
    if (process.env.CEL) Object.defineProperty(w.navigator, 'userAgent', { value: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Mobile Safari/537.36' });
    // Navegador com avisos: service worker, PushManager e Notification de mentira.
    const sub = { endpoint: 'https://push.exemplo/abc', toJSON: () => ({ endpoint: 'https://push.exemplo/abc', keys: { p256dh: 'P256', auth: 'AUTH' } }), unsubscribe: async () => { reg.desfeitas++; return true; } };
    let inscrito = null;
    const registro = { active: { state: 'activated' }, pushManager: { getSubscription: async () => inscrito, subscribe: async o => { reg.subs++; reg.chave = o.applicationServerKey; inscrito = sub; return sub; } } };
    const swc = new w.EventTarget();
    swc.register = async (u, o) => { reg.chamadas.push([u, o && o.scope]); return registro; };
    swc.getRegistration = async () => registro; swc.startMessages = () => {}; swc.ready = new Promise(() => {});
    Object.defineProperty(w.navigator, 'serviceWorker', { value: swc });
    w.PushManager = function(){};
    w.Notification = { permission: 'default', requestPermission: async () => (w.Notification.permission = 'granted') };
    w.__vibra = []; w.navigator.vibrate = p => { w.__vibra.push(p); return true; };
    w.__selo = []; w.navigator.setAppBadge = n => { w.__selo.push(n); return Promise.resolve(); }; w.navigator.clearAppBadge = () => { w.__selo.push(0); return Promise.resolve(); };
    w.__sons = 0; w.AudioContext = class { constructor(){ w.__sons++; this.currentTime = 0; this.destination = {}; }
      createOscillator(){ return { type: '', frequency: { value: 0, setValueAtTime(){}, exponentialRampToValueAtTime(){} }, connect: x => x, start(){}, stop(){} }; }
      createGain(){ const g = { gain: { setValueAtTime(){}, exponentialRampToValueAtTime(){} }, connect: x => x }; return g; } close(){} };
  } });
const w = dom.window, ev = s => w.eval(s), $ = s => w.document.querySelector(s), $$ = s => [...w.document.querySelectorAll(s)];
const falhas = []; const ok = (c, m) => { console.log((c ? 'OK  ' : 'FALHA ') + m); if (!c) falhas.push(m); };
const click = el => el.dispatchEvent(new w.MouseEvent('click', { bubbles: true }));
const muda = el => el.dispatchEvent(new w.Event('change', { bubbles: true }));
const sleep = ms => new Promise(r => setTimeout(r, ms));
w.confirm = () => true;
(async () => {
  await sleep(1200);
  const CEL = ev('CEL'), tag = CEL ? 'cel' : 'pc';
  ok(ev('CHAT.abrirCom') === 'u3' && w.location.search === '', `${tag}: endereço ?chat= guarda a conversa a abrir e sai da barra de endereço`);
  ev(`(() => {
    CLOUD.user = { id: 'eu-0000', email: 'eu@x.com' }; cloudSchedule = () => {};
    window.__mut = [];
    CHAT.api = new Proxy({}, { get: (_, a) => new Proxy({}, { get: (_, b) => a + '.' + b }) });
    CHAT.cli = { mutation: async (f, a) => { __mut.push([f, a]); return null; }, onUpdate: () => () => {}, action: async () => null, close(){} };
    CHAT.eu = { userId: 'eu', nome: 'Moisés', status: 'online' };
    CHAT.contatos = [
      { userId: 'u1', nome: 'Judite Lima', status: 'online', tipo: 'colega', tags: ['GCPAR'], naoLidas: 0 },
      { userId: 'u2', nome: 'Bruno Alves', status: 'busy', tipo: 'colega', tags: ['GCPAR'], naoLidas: 0 },
      { userId: 'u3', nome: 'Clara Souza', status: 'away', tipo: 'colega', tags: ['GCPAR'], naoLidas: 0 },
    ];
    CHAT.prefsOk = true; CHAT.entrada = true; CHAT.pronto = true; CHAT.naoAntes = { u1: 0, u2: 0, u3: 0 };
    if (CHAT.abrirCom){ const x = CHAT.abrirCom; CHAT.abrirCom = null; chatAbrirCom(x); }
    chatRender();
  })()`);
  await sleep(50);
  // tag já vem da preparação
  ev(`CHAT.aberto = true; chatRender()`); await sleep(50);
  const stb = $('.chat-stb'); ok(!!stb, `${tag}: botão de status no cabeçalho`);
  const cfgIc = $('.chat-cab-eu [data-ca="config"] svg path');
  ok(cfgIc && /^M6\.42 2\.84/.test(cfgIc.getAttribute('d')), `${tag}: engrenagem com dentes no cabeçalho`);
  click(stb); await sleep(30);
  const menu = $('.chat-menu');
  ok(!!menu, `${tag}: menu de status abre`);
  const regra = ($$('style').map(x => x.textContent).join('\n').match(/\.chat-menu\{[^}]*\}/) || [''])[0];
  ok(/left:0[;}]/.test(regra) && !/right:0[;}]/.test(regra), `${tag}: menu presa à esquerda do status (abre para a direita): ${regra.slice(0, 60)}`);
  ok($$('.chat-menu [data-ca="status"]').length === 5, `${tag}: os 5 status no menu`);
  const ir = $('.chat-menu .chat-menu-cfg'); ok(!!ir && /Configurações do chat/.test(ir.textContent), `${tag}: "Configurações do chat" no fim do menu`);
  ok(!!$('.chat-menu .chat-menu-sep'), `${tag}: linha antes de Configurações`);
  SALVA(`menu-status-${tag}.html`, $('.chat-lado') ? $('.chat-lado').outerHTML : w.document.body.innerHTML);
  click(ir); await sleep(30);
  ok(!$('.chat-menu') && ev('CHAT.tela') === 'config', `${tag}: o item abre as configurações e fecha o menu`);
  ok($('.chat-cfg') && !$('.chat-cfg').hidden, `${tag}: tela de configurações visível`);
  // Teclado aberto: a área visível encolhe e desce; o chat acompanha.
  Object.assign(w.visualViewport, { offsetTop: 120, height: 420 }); w.visualViewport.dispatchEvent(new w.Event('resize')); await sleep(10);
  const est = w.document.documentElement.style;
  ok(est.getPropertyValue('--chat-vt') === '120px' && est.getPropertyValue('--chat-vh') === '420px', `${tag}: com o teclado, o chat fica na área visível (topo 120, altura 420)`);
  const regraCel = ($$('style').map(x => x.textContent).join('\n').match(/\.chat\.cel \.chat-lista,\.chat-conv\.cel\{top:var\(--chat-vt[^}]*\}/) || [''])[0];
  ok(/height:var\(--chat-vh/.test(regraCel) && /bottom:auto/.test(regraCel), `${tag}: lista e conversa no celular usam a área visível`);
  Object.assign(w.visualViewport, { offsetTop: 0, height: 800 }); w.visualViewport.dispatchEvent(new w.Event('resize')); await sleep(10);
  ok(est.getPropertyValue('--chat-vh') === '800px', `${tag}: teclado fechado, o chat volta à tela inteira`);
  if (process.env.SAIDA){
    ev(`CHAT.tela = 'lista'; CHAT.msgs = CHAT.msgs || {}; chatAbrirCom('u1'); chatRender()`); await sleep(50);
    const cv = $('.chat-conv'); if (cv) SALVA(`conversa-${tag}.html`, cv.outerHTML);
  }
  ok(erros.length === 0, `${tag}: sem erros (${erros.join(' | ')})`);
  console.log(falhas.length ? `\n${falhas.length} FALHA(S)` : '\nTUDO OK');
  process.exit(falhas.length ? 1 : 0);
})();
