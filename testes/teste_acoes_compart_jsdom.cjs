// 1.62.0: botões do registro (5 à vista + ⋯ em seções) e compartilhar registro principal, no jsdom (sem navegador).
// Uso: npm i jsdom@24 numa pasta e NODE_PATH=<pasta>/node_modules node testes/teste_acoes_compart_jsdom.cjs (CEL=1 para o celular).
// SAIDA=<pasta> grava os pedaços de HTML de cada tela.
const fs = require('fs'); const SALVA = (f, h) => process.env.SAIDA && fs.writeFileSync(require('path').join(process.env.SAIDA, require('path').basename(f)), h);
const { dom, erros } = (() => {
const { JSDOM, VirtualConsole } = require('jsdom');
const fs = require('fs');
const html = fs.readFileSync(require('path').join(__dirname, '..', 'index.html'), 'utf8')
  .replace(/<script[^>]*src="https?:[^"]*"[^>]*><\/script>/g, '');
const vc = new VirtualConsole(); const erros = [];
vc.on('jsdomError', e => erros.push('JSDOM ' + (e.message || e)));
vc.on('error', (...a) => erros.push('ERR ' + a.join(' ')));
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost:8765/index.html', virtualConsole: vc,
  beforeParse(w){
    w.matchMedia = q => ({ matches: false, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} });
    w.IntersectionObserver = class { observe(){} unobserve(){} disconnect(){} };
    w.ResizeObserver = class { observe(){} unobserve(){} disconnect(){} };
    w.scrollTo = () => {}; w.Element.prototype.animate = function(){ const a = { finished: Promise.resolve(), cancel(){}, finish(){}, play(){}, pause(){} }; setTimeout(() => { if (a.onfinish) a.onfinish(); }, 0); return a; }; w.Element.prototype.scrollIntoView = function(){};
    w.localStorage.setItem('agendaInicial.conta', 'teste');
    if (process.env.CEL) Object.defineProperty(w.navigator, 'userAgent', { value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148 Safari/604.1' });
  } });
return { dom, erros };
if (false) setTimeout(() => { console.log(erros.slice(0, 10).join('\n')); console.log('S?', typeof dom.window.eval('typeof S')); process.exit(0); }, 1500);

})();
const w = dom.window, ev = s => w.eval(s), $ = s => w.document.querySelector(s), $$ = s => [...w.document.querySelectorAll(s)];
const falhas = []; const ok = (c, m) => { console.log((c ? 'OK  ' : 'FALHA ') + m); if (!c) falhas.push(m); };
const click = el => el.dispatchEvent(new w.MouseEvent('click', { bubbles: true }));
const marca = el => { el.checked = true; el.dispatchEvent(new w.Event('change', { bubbles: true })); el.dispatchEvent(new w.Event('input', { bubbles: true })); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
w.confirm = () => true;
(async () => {
  await sleep(1200);
  const CEL = ev('CEL'); const tag = CEL ? 'cel' : 'pc';
  ev(`(() => {
    CLOUD.user = { id: 'eu-0000', email: 'eu@x.com' }; cloudSchedule = () => {};
    const joao = { id: 'jo-1', nome: 'João Pereira' }, ana = { id: 'an-1', nome: 'Ana Lima' };
    PES.lista = [Object.assign({ ambientes: [{ id: 'amb-1', funcao: 'colaborador' }] }, ana), Object.assign({ ambientes: [{ id: 'amb-1', funcao: 'coordenador' }] }, joao)]; PES.em = Date.now();
    window.__db = {}; window.__ch = []; let n = 0;
    partilhaRpc = async (acao, d) => { __ch.push({ acao, d: JSON.parse(JSON.stringify(d || {})) });
      if (acao === 'caixa') return { agora: new Date().toISOString(), itens: Object.values(__db).filter(x => x.recebido) };
      if (acao === 'enviar'){ const r = []; for (const para of [].concat(d.para)){ const pes = PES.lista.find(x => x.id === para);
        const ex = Object.values(__db).find(x => !x.recebido && x.tipo === d.tipo && x.origem_id === d.origem_id && x.pessoa.id === para);
        const x = ex || { id: 'e' + (++n), recebido: false, tipo: d.tipo, modo: d.tipo === 'registro' ? 'pedido' : 'compartilhado', estado: d.tipo === 'registro' ? 'pendente' : 'aceito', origem_id: d.origem_id, pessoa: { id: pes.id, nome: pes.nome } };
        x.item = d.item; __db[x.id] = x; r.push(JSON.parse(JSON.stringify(x))); } return { enviados: r }; }
      if (acao === 'cancelar'){ const p = __db[d.id]; p.estado = p.recebido ? 'recusado' : 'cancelado'; return JSON.parse(JSON.stringify(p)); }
      return []; };
    const e = addEntry({ text: 'Revisar o **parecer** da licitação', type: 'task', date: today(), month: today().slice(0, 7) });
    addEntry({ text: 'Conferir o edital', type: 'task', parent: e.id, date: e.date, month: e.month });
    window.__eid = e.id; ui.date = today(); go('hoje');
  })()`);
  await sleep(200);
  const li = () => $(`#main .entry[data-id="${ev('__eid')}"]`);
  ok(!!li(), `${tag}: registro aparece`);
  ev(`S.entries.find(x => x.parent === __eid) && 0`);
  const vis = [...li().querySelectorAll(':scope > .acts button:not(.sec)')].map(b => b.dataset.act);
  ok(JSON.stringify(vis) === JSON.stringify(['e-edit','e-done','e-sub','e-quando','e-prio','e-mais']), `${tag}: à vista só editar, concluir, item dentro, quando, prioridade e ⋯ (${vis})`);
  const sec = [...li().querySelectorAll(':scope > .acts button.sec')].map(b => b.dataset.act + ':' + b.dataset.g);
  ok(['e-tag:org','e-attach:org','e-compart:org','e-tomorrow:data','e-cancel:fim','e-del:fim'].every(x => sec.includes(x)), `${tag}: resto vai para o ⋯ (${sec})`);
  if (!CEL){
    click(li().querySelector('[data-act="e-mais"]')); await sleep(50);
    const hs = $$('#fmenu .h').map(h => h.textContent);
    ok(hs[0] === 'Organizar' && hs.includes('Tipo') && hs.includes('Posição e nível') && hs.includes('Data e agenda') && hs[hs.length - 1] === 'Encerrar', `${tag}: ⋯ em seções (${hs.join(' > ')})`);
    ok($$('#fmenu [data-act="e-run"]').length === 6 && !!$('#fmenu [data-act="e-vinc-ev"]'), `${tag}: ⋯ tem as 6 ações e Vincular a evento`);
    ok(!!$('#fmenu .it.danger[data-alvo="e-del"]'), `${tag}: Excluir em vermelho`);
    SALVA(`/tmp/menu-${tag}.html`, $('#fmenu').outerHTML);
    click($('#fmenu [data-alvo="e-compart"]')); await sleep(80);
  } else {
    click(li().querySelector('[data-act="e-folha"]')); await sleep(80);
    const fh = $$('#folha .fh').map(h => h.textContent);
    ok(JSON.stringify(fh) === JSON.stringify(['Organizar','Data e agenda','Encerrar']), `${tag}: folha em seções (${fh})`);
    const prin = $$('#folha .flista > .fi').slice(0, 6).map(b => b.dataset.alvo);
    ok(prin[0] === 'e-edit' && prin.includes('e-mais'), `${tag}: folha começa pelas principais (${prin})`);
    SALVA(`/tmp/folha-${tag}.html`, $('#folha').outerHTML);
    click($('#folha [data-alvo="e-compart"]')); await sleep(120);
  }
  ok($$('#modal .pick.pes').length === 2 && $$('#modal input[name="comp-modo"]').length === 3, `${tag}: janela com os 2 colegas e a escolha ver, editar ou fazer`);
  SALVA(`/tmp/janela-${tag}.html`, $('#modal').outerHTML);
  marca($$('#modal .pick.pes').find(l => /Ana/.test(l.textContent)).querySelector('input'));
  await sleep(20); ok(!$('[data-act="comp-ok"]').disabled, `${tag}: marcar Ana liga o botão`);
  click($('[data-act="comp-ok"]')); await sleep(200);
  let env = ev('__ch').filter(c => c.acao === 'enviar');
  ok(env.length === 1 && env[0].d.tipo === 'registro_leitura' && env[0].d.item.subitens.length === 1 && env[0].d.item.nome === 'Revisar o parecer da licitação', `${tag}: envia só para ver, com o subitem`);
  SALVA(`/tmp/lista-${tag}.html`, li().parentElement.outerHTML);
  ok(!!li().querySelector('.tag.compselo') && /Ana/.test(li().querySelector('.tag.compselo').textContent), `${tag}: selo Ana no registro`);
  ev(`S.entries.find(x => x.parent === __eid).text = 'Conferir o edital e o anexo'; save(false)`); await sleep(2300);
  env = ev('__ch').filter(c => c.acao === 'enviar');
  ok(env.length === 2 && env[1].d.item.subitens[0].t === 'Conferir o edital e o anexo', `${tag}: mudar o subitem reenvia`);
  ev(`compModal('registro_leitura', __eid)`); await sleep(50);
  ok(/Ana Lima/.test($('#modal .compjas').textContent) && /pode ver/.test($('#modal .compjas').textContent), `${tag}: janela mostra Ana: pode ver`);
  marca($('#modal input[value="fazer"]'));
  marca($$('#modal .pick.pes').find(l => /João/.test(l.textContent)).querySelector('input'));
  await sleep(20); click($('[data-act="comp-ok"]')); await sleep(300);
  env = ev('__ch').filter(c => c.acao === 'enviar');
  const ult = env[env.length - 1];
  ok(ult.d.tipo === 'registro' && JSON.stringify(ult.d.para) === '["jo-1"]', `${tag}: para fazer vai como registro (pedido) para João`);
  ok(ev(`(byId(__eid).fazer || []).map(x => x.id).join()`) === 'jo-1', `${tag}: registro guarda João em fazer`);
  ev(`compModal('registro_leitura', __eid)`); await sleep(50);
  ok(/vai fazer: aguardando/.test($('#modal .compjas').textContent), `${tag}: janela mostra João: vai fazer: aguardando`);
  SALVA(`/tmp/janela2-${tag}.html`, $('#modal').outerHTML);
  click($$('#modal .compja').find(x => /João/.test(x.textContent)).querySelector('[data-act="comp-parar"]')); await sleep(200);
  ok(ev('__ch').some(c => c.acao === 'cancelar') && !ev('byId(__eid).fazer'), `${tag}: Parar com João cancela o pedido`);
  ev('closeModal()');
  ev(`__db.rr = { id: 'rr', recebido: true, tipo: 'registro_leitura', modo: 'compartilhado', estado: 'aceito', ambiente_id: null, ambiente: 'Cagece', pessoa: { id: 'jo-1', nome: 'João Pereira' }, atualizado_em: '2026-12-16T10:00:00Z',
    item: { nome: 'Audiência TAM', texto: 'Audiência TAM', tipo: 'event', data: '2026-12-17', hora: '10:00', fim: '11:00', status: 'open', prio: true, tags: [], subitens: [{ t: 'Levar procuração', tipo: 'task', st: 'done', n: 0 }, { t: 'Cópia do contrato', tipo: 'note', st: 'open', n: 1 }] } }; partilhasPuxar()`);
  await sleep(200);
  ok(ev(`S.entries.some(e => e.partilha && e.partilha.id === 'rr')`) === false, `${tag}: registro só para ver não entra na agenda de quem recebe`);
  ev(`go('arquivos')`); await sleep(80);
  ok(!!$('.compsec [data-id="rr"]'), `${tag}: aparece em Compartilhados comigo`);
  if ($('.compsec [data-id="rr"]')){ click($('.compsec [data-id="rr"]')); await sleep(80); }
  const pg = $('#main') ? $('#main').textContent : '';
  ok(/Registro de/.test(pg) && /Levar procuração/.test(pg) && /Cópia do contrato/.test(pg) && /17\/12/.test(pg), `${tag}: abre só leitura com data e itens dentro`);
  SALVA(`/tmp/receb-${tag}.html`, $('#main').innerHTML);
  ev(`ui.date = today(); go('hoje')`); await sleep(80);
  const n0 = ev('__ch').filter(c => c.acao === 'cancelar').length;
  click(li().querySelector('[data-act="e-del"]')); await sleep(200);
  ok(ev('__ch').filter(c => c.acao === 'cancelar').length > n0, `${tag}: excluir o registro para de compartilhar`);
  const errs = erros.filter(e => !/parse CSS/.test(e));
  ok(!errs.length, `${tag}: sem erros (${errs.slice(0, 3).join(' | ')})`);
  console.log(falhas.length ? falhas.length + ' FALHAS' : 'TUDO OK'); process.exit(falhas.length ? 1 : 0);
})();
