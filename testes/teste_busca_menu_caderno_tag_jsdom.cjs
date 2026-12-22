// 1.67.0: busca em tudo, menu recolhível, ? de atalhos nos campos, virar caderno e projeto a partir de tag, no jsdom (sem navegador).
// Uso: npm i jsdom@24 numa pasta e NODE_PATH=<pasta>/node_modules node testes/teste_busca_menu_caderno_tag_jsdom.cjs (CEL=1 para o celular, TEMA=dark para o escuro).
const fs = require('fs'), path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8').replace(/<script[^>]*src="https?:[^"]*"[^>]*><\/script>/g, '');
const vc = new VirtualConsole(), erros = [];
vc.on('jsdomError', e => erros.push('JSDOM ' + (e.message || e)));
vc.on('error', (...a) => erros.push('ERR ' + a.join(' ')));
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost:8765/index.html', virtualConsole: vc,
  beforeParse(w){
    w.matchMedia = q => ({ matches: false, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} });
    w.IntersectionObserver = class { observe(){} unobserve(){} disconnect(){} };
    w.ResizeObserver = class { observe(){} unobserve(){} disconnect(){} };
    w.scrollTo = () => {}; w.Element.prototype.animate = function(){ const a = { finished: Promise.resolve(), cancel(){}, finish(){}, play(){}, pause(){} }; setTimeout(() => { if (a.onfinish) a.onfinish(); }, 0); return a; }; w.Element.prototype.scrollIntoView = function(){};
    // jsdom não faz layout: campos de 400 px de largura para o ? aparecer
    Object.defineProperty(w.HTMLElement.prototype, 'offsetWidth', { get(){ return this.matches && this.matches('input, textarea, .txt, [data-li-edit], .notas-vista') ? 400 : 0; } });
    Object.defineProperty(w.HTMLElement.prototype, 'offsetHeight', { get(){ return this.tagName === 'TEXTAREA' ? 120 : 28; } });
    w.localStorage.setItem('agendaInicial.conta', 'teste');
    if (process.env.CEL) Object.defineProperty(w.navigator, 'userAgent', { value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148 Safari/604.1' });
  } });
const w = dom.window, ev = s => w.eval(s), $ = s => w.document.querySelector(s), $$ = s => [...w.document.querySelectorAll(s)];
const falhas = []; const ok = (c, m) => { console.log((c ? 'OK  ' : 'FALHA ') + m); if (!c) falhas.push(m); };
const click = el => el.dispatchEvent(new w.MouseEvent('click', { bubbles: true }));
const tecla = (el, key, o = {}) => el.dispatchEvent(new w.KeyboardEvent('keydown', Object.assign({ key, bubbles: true, cancelable: true }, o)));
const digita = (el, v) => { el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
w.confirm = () => true;
(async () => {
  await sleep(1200);
  const CEL = ev('CEL'), tag = CEL ? 'cel' : 'pc';
  if (process.env.TEMA) ev(`S.settings.theme = '${process.env.TEMA}'`);
  ev(`(() => {
    cloudSchedule = () => {};
    const d = today();
    const a = addEntry({ text: 'Petição inicial do **Otacílio** contra o Digio #consignado', type: 'task', date: d });
    addEntry({ text: 'Conferir a procuração e os documentos pessoais', type: 'task', parent: a.id });
    window.__a = a.id;
    const longo = 'Audiência de conciliação da Maria de Fátima: ' + 'levar cópia da inicial, extratos, comprovantes e a planilha de cálculo atualizada. '.repeat(7);
    const b = addEntry({ text: longo, type: 'event', date: d, time: '14:00' });
    const b1 = addEntry({ text: 'Separar os extratos de 2024', type: 'task', parent: b.id });
    const b2 = addEntry({ text: 'Revisar a planilha', type: 'task', parent: b.id }); b2.status = 'done';
    addEntry({ text: 'Juros desde a citação', type: 'note', parent: b2.id });
    const b3 = addEntry({ text: 'Ligar para a cliente na véspera', type: 'task', parent: b.id, date: addDays(d, 1) }); b3.dataPropria = true;
    window.__b = b.id; window.__b3 = b3.id;
    addEntry({ text: 'Réplica do Veranir #consignado', type: 'task', date: addDays(d, 3) });
    addEntry({ text: 'Rever cálculo #consignado', type: 'task', month: addDays(d, 40).slice(0, 7), date: null });
    S.lists.push({ id: 'l1', title: 'Compras do escritório', items: [{ id: 'i1', text: 'Toner da impressora', done: false, level: 0 }, { id: 'i2', text: 'Pastas #consignado', done: false, level: 0 }] });
    S.files.push({ id: 'c1', kind: 'caderno', title: 'Teses do consignado', name: 'Teses.md', path: 'cadernos/Teses.md', md: '# Teses\\n\\nRepetição do indébito em dobro. #consignado\\n', addedAt: Date.now(), updatedAt: Date.now(), entries: [] });
    S.files.push({ id: 'f1', kind: 'arquivo', name: 'extrato-otacilio.pdf', title: 'Extrato do Otacílio', path: 'arquivos/extrato.pdf', addedAt: Date.now(), entries: [], tags: ['consignado'] });
    (S.days[d] = S.days[d] || {}).notes = 'Telefonema do Otacílio sobre o desconto no benefício.';
    ui.date = d; go('hoje');
  })()`);
  await sleep(200);

  /* 1. Busca */
  ok(!!$('#side .sbusca') || (CEL && ev('ui.sideHtml').includes('sbusca')), `${tag}: botão Buscar no menu`);
  tecla(w.document.body, 'k', { ctrlKey: true }); await sleep(50);
  ok(!!$('#bgp') && w.document.activeElement === $('#bg-q'), `${tag}: Ctrl+K abre a busca com o cursor no campo`);
  digita($('#bg-q'), 'otacilio'); await sleep(150);
  const grupos = $$('#bg-res .bgh').map(h => h.dataset.g);
  ok(['registro', 'arquivo', 'dia'].every(g => grupos.includes(g)), `${tag}: sem acento acha registro, arquivo e anotação do dia (${grupos})`);
  ok(!!$('#bg-res .bgit mark'), `${tag}: o termo aparece realçado`);
  digita($('#bg-q'), 'repeticao indebito'); await sleep(150);
  ok($$('#bg-res .bgit[data-tipo="caderno"]').length === 1, `${tag}: acha dentro do texto do caderno, com duas palavras`);
  digita($('#bg-q'), 'toner'); await sleep(150);
  ok($$('#bg-res .bgit[data-tipo="lista"]').length === 1 && /Toner/.test($('#bg-res .bgit[data-tipo="lista"] .bgs').textContent), `${tag}: acha item de lista e mostra o item`);
  digita($('#bg-q'), 'procuracao'); await sleep(150);
  ok(/dentro de/.test(($('#bg-res .bgit[data-tipo="registro"] .bgs') || {}).textContent || ''), `${tag}: subregistro mostra de qual registro é`);
  tecla($('#bg-q'), 'Enter'); await sleep(150);
  ok(!$('#bgp') && ev('ui.view') === 'hoje', `${tag}: Enter abre o registro no dia`);
  ok(!/[·|]/.test(ev(`bgResultadosHtml(bgBuscar('consignado'), bgTermos('consignado'), false)`).replace(/<[^>]+>/g, '')), `${tag}: resultados sem "·" nem "|"`);
  ev(`bgAbrirPainel()`); digita($('#bg-q'), 'consignado'); await sleep(150);
  ok($$('#bg-fil button').length === 6 && $$('#bg-res .bgh').length >= 4, `${tag}: filtros e grupos (${$$('#bg-res .bgh').map(h => h.dataset.g)})`);
  tecla($('#bg-q'), 'ArrowDown'); tecla($('#bg-q'), 'ArrowDown'); await sleep(20);
  ok($$('#bg-res [data-i].on').length === 1 && $('#bg-res [data-i].on').dataset.i === '2', `${tag}: setas escolhem o resultado`);
  tecla($('#bg-q'), 'Enter', { ctrlKey: true }); await sleep(150);
  ok(ev('ui.view') === 'busca' && !!$('#bgp-q') && $('#bgp-q').value === 'consignado', `${tag}: Ctrl+Enter abre a página Busca`);
  ok($$('#bgp-res .bgit').length >= 6, `${tag}: página mostra tudo (${$$('#bgp-res .bgit').length})`);
  ev(`bgAbrirPainel()`); tecla($('#bg-q'), 'Escape'); await sleep(20);
  ok(!$('#bgp'), `${tag}: Esc fecha`);

  /* 2. Menu recolhível */
  if (!CEL){
    ev(`go('hoje')`); await sleep(50);
    ok(!w.document.documentElement.classList.contains('side-mini') && !!$('#side .sidetog'), `${tag}: menu aberto com o botão de recolher`);
    tecla(w.document.body, '\\', { ctrlKey: true }); await sleep(50);
    ok(w.document.documentElement.classList.contains('side-mini') && w.localStorage.getItem('agendaInicial.menuRecolhido') === '1', `${tag}: Ctrl+\\ recolhe e guarda no aparelho`);
    ok($$('#side .nav a[title]').length >= 6 && $('#side .nav a[data-v="hoje"]').title.startsWith('Hoje'), `${tag}: ícones com o nome ao passar o mouse`);
    ok(!!$('#side [data-act="side-listas"]') && !$('#side [data-act="go-list"]'), `${tag}: listas viram um ícone só`);
    click($('#side [data-act="side-listas"]')); await sleep(30);
    ok(!!$('#fmenu.listamenu') && /Compras do escritório/.test($('#fmenu').textContent), `${tag}: o ícone abre a janelinha das listas`);
    click($('#fmenu [data-act="lista-ir"]')); await sleep(50);
    ok(ev('ui.view') === 'lista', `${tag}: escolher a lista abre a lista`);
    click($('#side .sidetog')); await sleep(50);
    ok(!w.document.documentElement.classList.contains('side-mini'), `${tag}: botão abre o menu de novo`);
  } else ok(!ev('sideMini()'), `${tag}: no celular o menu não recolhe`);

  /* 3. ? de atalhos */
  ev(`go('hoje')`); await sleep(80);
  if (!CEL){
    const kq = $('.qlog .kq');
    ok(!!kq && kq.textContent === '?' && kq.tabIndex === -1 && $('#qtext').classList.contains('kq-campo'), `${tag}: ? no fim do registro rápido, fora do Tab`);
    ok(!$('.qlog .dica'), `${tag}: o ⓘ antigo saiu do registro rápido`);
    kq.dispatchEvent(new w.MouseEvent('mouseover', { bubbles: true })); await sleep(20);
    ok(!!$('#kqcard') && /Ctrl\+B/.test($('#kqcard').textContent) && /14h/.test($('#kqcard').textContent), `${tag}: passar o mouse mostra os atalhos do campo`);
    ok(!/[·|]/.test($('#kqcard').textContent), `${tag}: cartão sem "·" nem "|"`);
    click($('#kqcard [data-act="kq-dica"]')); await sleep(20);
    ok(!!$('#kqcard .kqdica'), `${tag}: Mais dicas abre as dicas antigas`);
    tecla(w.document.body, 'Escape'); await sleep(20);
    ok(!$('#kqcard'), `${tag}: Esc fecha o cartão`);
    kq.dispatchEvent(new w.MouseEvent('mousedown', { bubbles: true, cancelable: true })); await sleep(20);
    ok(!!$('#kqcard'), `${tag}: clicar também mostra`);
    w.document.body.dispatchEvent(new w.MouseEvent('mousedown', { bubbles: true })); await sleep(20);
    ok(!$('#kqcard'), `${tag}: clicar fora fecha`);
    const li = $(`#main .entry[data-id="${ev('__a')}"]`);
    click(li.querySelector('[data-act="e-edit"]')); await sleep(20);
    li.querySelector('.t').dispatchEvent(new w.FocusEvent('focusin', { bubbles: true })); await sleep(50);   // o jsdom não foca span editável
    ok(!!li.querySelector('.kq[data-k="registro"]'), `${tag}: editando o registro, aparece o ? com Tab e Alt`);
    li.querySelector('.t').blur(); await sleep(200);
    ev(`ui.listId = 'l1'; ui.view = 'lista'; render()`); await sleep(50);
    ok(!!$('.qlog .kq[data-k="listaNova"]') && $$('.check .kq').length === 0, `${tag}: lista tem ? no campo novo e não em cada item`);
    const it = $('.check [data-li-edit]'); it.focus(); await sleep(30);
    ok(!!$('.check .kq[data-k="listaItem"]'), `${tag}: item em edição ganha o ?`);
    ev(`go('config')`); await sleep(50);
    ok(!!$('#atalhos') && /Ctrl\+K/.test($('#atalhos').textContent), `${tag}: Configurações tem Atalhos de teclado`);
  } else {
    ok($$('.kq').length === 0, `${tag}: sem ? no celular`);
  }

  /* 4. Virar caderno */
  ev(`go('hoje')`); await sleep(80);
  ok(ev(`tamRegistro(byId(__b)) >= 600 && !podeVirarCaderno(byId(__a))`), `${tag}: só o registro longo passa de 600`);
  const lb = () => $(`#main .entry[data-id="${ev('__b')}"]`);
  ok(!!lb().querySelector(':scope > .meta [data-act="e-caderno"]') && $$('#main [data-act="e-caderno"]:not(.sec)').length === 1, `${tag}: botão Virar caderno só no registro de cima`);
  ok(!!lb().querySelector(':scope > .acts button.sec[data-act="e-caderno"]'), `${tag}: Virar caderno também no ⋯`);
  click(lb().querySelector('.meta [data-act="e-caderno"]')); await sleep(50);
  ok(!!$('.cadvm') && $$('.cadvm input[name="cadv"]').length === 2 && /1 item fica|Um item fica/.test($('.cadvm').textContent), `${tag}: janela pergunta levar ou copiar e avisa o item com data própria`);
  const md = ev(`cadMd(byId(__b))`);
  ok(/- \[ \] Separar os extratos/.test(md) && /- \[x\] Revisar a planilha/.test(md) && /\n {6}- Juros desde a citação/.test(md), `${tag}: caderno leva as tarefas com caixinha e a nota dentro`);
  ok(/\d\d\/\d\d: Ligar para a cliente/.test(md) && /14:00/.test(md), `${tag}: data própria e horário entram no texto`);
  const nAntes = ev('S.entries.length');
  click($('[data-act="cadv-ok"]')); await sleep(250);
  const f = ev(`JSON.stringify(notebooks().find(f => (f.entries || []).includes(__b)) || null)`);
  ok(f !== 'null' && JSON.parse(f).md.includes('Separar os extratos'), `${tag}: caderno criado e ligado ao registro`);
  ok(ev('S.entries.length') === nAntes - 3 && !!ev('byId(__b3)') && ev('byId(__b3).parent') === ev('__b'), `${tag}: levou 3 itens e deixou o de data própria (${nAntes} para ${ev('S.entries.length')})`);
  ok(!!$('#toast [data-k="desfazer"]'), `${tag}: aviso com Abrir e Desfazer`);
  click($('#toast [data-k="desfazer"]')); await sleep(150);
  ok(ev('S.entries.length') === nAntes && !ev(`notebooks().some(f => (f.entries || []).includes(__b))`), `${tag}: Desfazer devolve os itens e tira o caderno`);
  ev(`S.settings.cadernoLimite = 1000; render()`); await sleep(30);
  ok(!$(`#main .entry[data-id="${ev('__b')}"] [data-act="e-caderno"]`), `${tag}: com limite 1000 o botão some`);
  ev(`S.settings.cadernoLimite = 600; render()`);

  /* 5. Projeto a partir de tag */
  ev(`ui.tag = 'consignado'; ui.view = 'tag'; render()`); await sleep(50);
  const bt = $('[data-act="pj-tag"]');
  ok(!!bt, `${tag}: página da tag tem Criar projeto`);
  click(bt); await sleep(50);
  ok($('#pj-nome').value === 'Consignado' && $$('.projm [data-levar]').length === 5, `${tag}: janela preenchida, com 5 tipos para levar (${$$('.projm [data-levar]').map(c => c.dataset.levar)})`);
  ok(/2 registros abertos viram passos/.test($('.projm .levar').textContent), `${tag}: conta os registros abertos que viram passos`);
  click($('[data-act="pj-ok"]')); await sleep(150);
  const p = JSON.parse(ev(`JSON.stringify(S.entries.find(e => e.type === 'projeto'))`));
  ok(!!p && ev('ui.view') === 'projeto', `${tag}: projeto criado e aberto`);
  ok(ev(`kids('${p.id}').length`) === 2 && ev(`!!byId(__a) && byId(__a).parent === '${p.id}' && byId(__a).date === today()`), `${tag}: registros viraram passos e ficaram no dia`);
  ok(p.vinculos.length === 4 && ['futuro', 'caderno', 'lista', 'arquivo'].every(t => p.vinculos.some(v => v.t === t)) && (p.tags || []).includes('consignado'), `${tag}: caderno, lista, arquivo e futuro viraram vínculos, e o projeto leva a tag`);

  const errs = erros.filter(e => !/parse CSS/.test(e));   // o @page com @bottom-right já existia e o jsdom não entende
  ok(!errs.length, `${tag}: sem erros (${errs.slice(0, 3).join(' | ')})`);
  console.log(falhas.length ? `${falhas.length} FALHA(S)` : 'TUDO OK');
  process.exit(falhas.length ? 1 : 0);
})().catch(e => { console.log('ERRO', e.stack); process.exit(1); });
