// Etapa 4 (17/12): avisos do chat na Agenda, no jsdom (sem navegador).
// Uso: NODE_PATH=<pasta com jsdom@24>/node_modules node testes/teste_avisos_chat_jsdom.cjs (CEL=1 para o celular). SAIDA=<pasta> grava o HTML das telas.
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
  ok(ev(`CHAT.abas.some(a => a.id === 'u3' && !a.min) && CHAT.aberto`), `${tag}: ao entrar, abre a conversa pedida pelo endereço`);

  // Configurações
  ev(`CHAT.aberto = true; CHAT.tela = 'config'; chatRender()`); await sleep(30);
  const box = () => $('#chat .chat-cfgc');
  ok(!!box() && [...box().querySelectorAll('h4')].some(h => h.textContent === 'Avisos'), `${tag}: configurações têm o grupo Avisos`);
  ok(['avisoDisponivel', 'avisoInvisivel', 'avisoAusente', 'avisoOcupado'].every(k => box().querySelector(`select[data-cfg="${k}"]`)), `${tag}: um ajuste para cada status`);
  ok(box().querySelector('select[data-cfg="avisoDisponivel"]').value === 'som' && box().querySelector('select[data-cfg="avisoOcupado"]').value === 'silencioso', `${tag}: padrão Disponível toca, Ocupado silencioso`);
  ok(box().querySelectorAll('select[data-cfg="toque"] option').length === 4 && !!box().querySelector('[data-ca="ouvir-toque"]'), `${tag}: quatro toques e o botão Ouvir`);
  // Etapa 5 (17/12): toque Inicial, ao fechar a página e aviso quando offline com a página fechada.
  ok(box().querySelector('select[data-cfg="toque"]').value === 'inicial' && box().querySelector('select[data-cfg="toque"] option').textContent === 'Inicial (do Pacote)', `${tag}: toque Inicial é o padrão e vem primeiro`);
  const fe = box().querySelector('select[data-cfg="aoFechar"]');
  ok(!!fe && fe.options.length === 5 && fe.value === '60' && fe.options[0].textContent === 'Ficar offline na hora', `${tag}: "Ao fechar a página" com 5 opções, padrão 1 h`);
  ok(box().querySelector('select[data-cfg="entrarComo"]').value === 'online', `${tag}: ao abrir, ficar Disponível por padrão`);
  const af = box().querySelector('select[data-cfg="avisoFechado"]');
  ok(!!af && af.value === 'silencioso' && /offline com a página fechada/.test(af.closest('label').textContent), `${tag}: aviso quando offline com a página fechada, padrão silencioso`);
  ok(ev('chatInstalada()') === false, `${tag}: no navegador, não conta como app instalado`);
  ev('__mut.length = 0'); fe.value = '0'; muda(fe); await sleep(20);
  const mf = ev(`JSON.stringify(__mut.find(m => m[0] === 'pacote.salvarPreferencias'))`);
  ok(!!mf && JSON.parse(mf)[1].aoFechar === 0 && ev('CHAT.prefs.aoFechar') === 0, `${tag}: "na hora" salva 0 (número)`);
  ev(`CHAT.prefs.aoFechar = 60; chatRender()`); await sleep(20);
  ok(!/[·|]/.test(box().querySelector('select[data-cfg="aoFechar"]').closest('label').textContent), `${tag}: textos da etapa 5 sem · nem |`);
  ok(!!box().querySelector('input[data-cfg="vibrar"]') && !!box().querySelector('input[data-cfg="alertaTela"]'), `${tag}: chaves Vibrar e Alerta na tela`);
  ok(/Desligados neste aparelho/.test(box().querySelector('.chat-avisos').textContent) && !!box().querySelector('[data-ca="avisos-ligar"]'), `${tag}: mostra Ligar avisos`);
  ok(!/[·|]/.test([...box().querySelectorAll('.chat-avisos, select[data-cfg^="aviso"], .chat-toque')].map(x => x.textContent).join(' ')), `${tag}: textos novos sem · nem |`);
  SALVA(`av_config_${tag}.html`, $('#chat').outerHTML);

  // Ligar os avisos neste aparelho
  click(box().querySelector('[data-ca="avisos-ligar"]')); await sleep(80);
  ok(reg.chamadas.some(([u, s]) => u === 'mensagem/sw.js' && s === 'mensagem/'), `${tag}: registra o service worker próprio (mensagem/sw.js)`);
  ok(reg.subs === 1 && reg.chave && reg.chave.length === 65, `${tag}: inscreve com a chave do msagem`);
  const insc = ev(`JSON.stringify(__mut.find(m => m[0] === 'pacote.inscreverAvisos'))`);
  ok(!!insc && JSON.parse(insc)[1].app === 'agenda' && JSON.parse(insc)[1].endpoint === 'https://push.exemplo/abc', `${tag}: manda a inscrição ao servidor com app agenda`);
  ok(ev('chatAvisosLigados()') && /Ligados neste aparelho/.test(box().querySelector('.chat-avisos').textContent) && !!box().querySelector('[data-ca="avisos-desligar"]'), `${tag}: mostra Ligados e o botão Desligar`);
  SALVA(`av_config_ligado_${tag}.html`, $('#chat').outerHTML);

  // Mudar o ajuste de Ocupado e o toque
  const oc = box().querySelector('select[data-cfg="avisoOcupado"]'); oc.value = 'nada'; muda(oc); await sleep(20);
  ok(ev(`__mut.some(m => m[0] === 'pacote.salvarPreferencias' && m[1].avisoOcupado === 'nada')`), `${tag}: salva Ocupado: Nada`);
  const sons0 = ev('__sons'); const tq = box().querySelector('select[data-cfg="toque"]'); tq.value = 'gota'; muda(tq); await sleep(20);
  ok(ev(`CHAT.prefs.toque`) === 'gota' && ev('__sons') === sons0 + 1, `${tag}: troca o toque e toca uma amostra`);
  click(box().querySelector('[data-ca="ouvir-toque"]'));
  ok(ev('__sons') === sons0 + 2, `${tag}: Ouvir toca o toque`);

  // Regra por status (a mesma do servidor)
  const modo = s => ev(`CHAT.eu.status = '${s}'; chatModo()`);
  ok(modo('online') === 'som' && modo('invisible') === 'som' && modo('away') === 'silencioso' && modo('busy') === 'nada' && modo('offline') === 'nada', `${tag}: modo por status segue as configurações`);

  // Alertas com a agenda na frente
  let foco = true; w.document.hasFocus = () => foco;
  ev(`CHAT.eu.status = 'online'`);
  let s0 = ev('__sons'), v0 = ev('__vibra.length');
  ev(`CHAT.contatos[0].naoLidas = 1; chatNovidades()`);
  ok(ev('__sons') === s0 + 1, `${tag}: Disponível com a agenda na frente: toca`);
  ok(ev('__vibra.length') === v0 + (CEL ? 1 : 0), `${tag}: vibra só no celular`);
  ok(w.document.title.indexOf('Nova mensagem') < 0, `${tag}: com a agenda na frente, o título não pisca`);
  ev(`CHAT.eu.status = 'away'`); s0 = ev('__sons'); v0 = ev('__vibra.length');
  ev(`CHAT.contatos[0].naoLidas = 2; chatNovidades()`);
  ok(ev('__sons') === s0 && ev('__vibra.length') === v0, `${tag}: Ausente: sem som e sem vibrar`);

  // Agenda em segundo plano com os avisos ligados: quem toca é o aviso do sistema; o título pisca
  ev(`CHAT.eu.status = 'online'`); foco = false; s0 = ev('__sons');
  const tituloAntes = w.document.title;
  ev(`CHAT.contatos[1].naoLidas = 1; chatNovidades()`);
  ok(ev('__sons') === s0, `${tag}: fora de foco e com avisos ligados, a página não toca (sem som em dobro)`);
  ok(w.document.title === 'Nova mensagem no chat', `${tag}: título da aba pisca (${w.document.title})`);
  foco = true; w.dispatchEvent(new w.Event('focus'));
  ok(w.document.title === tituloAntes, `${tag}: ao voltar, o título volta ao normal`);

  // Chamar atenção: balança o chat
  ev(`chatAtencoes([{ id: 'a1', de: 'u1' }])`); await sleep(10);
  ok($('#chat').classList.contains('sacode'), `${tag}: chamar atenção balança o chat`);
  ok(ev('__vibra.length') === 0 || JSON.stringify(ev('__vibra[__vibra.length - 1]')) === '[300,100,300,100,600]', `${tag}: vibração forte ao chamar atenção`);
  ev(`CHAT.prefs.alertaTela = false; $('#chat').classList.remove('sacode'); chatAtencoes([{ id: 'a2', de: 'u1' }])`);
  ok(!$('#chat').classList.contains('sacode'), `${tag}: sem Alerta na tela, não balança`);
  ev(`CHAT.prefs.alertaTela = true; CHAT.prefs.vibrar = false`); v0 = ev('__vibra.length');
  ev(`CHAT.contatos[2].naoLidas = 1; chatNovidades()`);
  ok(ev('__vibra.length') === v0, `${tag}: com Vibrar desligado, não vibra`);

  // Número no ícone do app inclui o chat
  ev(`chatSelo()`);
  ok(ev('__selo[__selo.length - 1]') >= 4, `${tag}: número no ícone soma as mensagens não lidas (${ev('__selo[__selo.length - 1]')})`);

  // Clique no aviso do sistema com a agenda aberta: abre a conversa
  w.navigator.serviceWorker.dispatchEvent(Object.assign(new w.Event('message'), { data: { tipo: 'mi-abrir', de: 'u2' } }));
  await sleep(10);
  ok(ev(`CHAT.abas[CHAT.abas.length - 1].id`) === 'u2', `${tag}: clique no aviso abre a conversa de quem mandou`);
  w.navigator.serviceWorker.dispatchEvent(Object.assign(new w.Event('message'), { data: { tipo: 'mi-abrir', de: '<script>' } }));
  ok(ev(`CHAT.abas[CHAT.abas.length - 1].id`) === 'u2', `${tag}: ignora identificador estranho`);

  // Desligar
  ev(`CHAT.tela = 'config'; chatRender()`); await sleep(20);
  click(box().querySelector('[data-ca="avisos-desligar"]')); await sleep(60);
  ok(ev(`__mut.some(m => m[0] === 'pacote.cancelarAvisos' && m[1].endpoint === 'https://push.exemplo/abc')`) && reg.desfeitas === 1 && !ev('chatAvisosLigados()'), `${tag}: Desligar cancela no servidor e no navegador`);

  // Sem suporte (ex.: iPhone sem instalar)
  ev(`delete window.PushManager; chatRender()`); await sleep(20);
  ok(/não mostra avisos|tela de início/.test(box().querySelector('.chat-avisos').textContent), `${tag}: sem suporte, explica em vez do botão`);

  ok(!erros.length, `${tag}: sem erros de script ${erros.join(' | ')}`);
  console.log(falhas.length ? `\n${falhas.length} FALHA(S)` : '\nTUDO OK');
  process.exit(falhas.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
