// 1.62.0: guardar na agenda um anexo recebido no chat (leitor e cartão do chat), no jsdom (sem navegador).
// Uso: NODE_PATH=<pasta com jsdom@24>/node_modules node testes/teste_guardar_anexo_jsdom.cjs (CEL=1 para o celular). SAIDA=<pasta> grava o HTML das telas.
const fs = require('fs'), path = require('path');
const SALVA = (f, h) => process.env.SAIDA && fs.writeFileSync(path.join(process.env.SAIDA, f), h);
const { JSDOM, VirtualConsole } = require('jsdom');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8').replace(/<script[^>]*src="https?:[^"]*"[^>]*><\/script>/g, '');
const vc = new VirtualConsole(), erros = [];
vc.on('jsdomError', e => erros.push('JSDOM ' + (e.message || e))); vc.on('error', (...a) => erros.push('ERR ' + a.join(' ')));
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost:8765/index.html', virtualConsole: vc,
  beforeParse(w){
    w.matchMedia = q => ({ matches: false, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} });
    w.IntersectionObserver = class { observe(){} unobserve(){} disconnect(){} };
    w.ResizeObserver = class { observe(){} unobserve(){} disconnect(){} };
    w.scrollTo = () => {}; w.Element.prototype.animate = function(){ const a = { finished: Promise.resolve(), cancel(){}, finish(){}, play(){}, pause(){} }; setTimeout(() => { if (a.onfinish) a.onfinish(); }, 0); return a; }; w.Element.prototype.scrollIntoView = function(){};
    w.localStorage.setItem('agendaInicial.conta', 'teste');
    if (process.env.CEL) Object.defineProperty(w.navigator, 'userAgent', { value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148 Safari/604.1' });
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
  ev(`(() => {
    CLOUD.user = { id: 'eu-0000', email: 'eu@x.com' }; cloudSchedule = () => {};
    S.settings.nuvemProv = 'gdrive'; NUV.pronto = { gdrive: true }; nuvemConectadas = async () => {}; window.__fila = []; nuvemFila = (f, b) => __fila.push([f.name, b.size]);
    window.__buscas = 0;
    window.fetch = async u => { __buscas++; return { ok: true, blob: async () => new Blob(['%PDF-1.4 teste'], { type: 'application/pdf' }) }; };
    const e = addEntry({ text: 'Audiência TAM', type: 'event', date: today(), time: '14:00', month: today().slice(0, 7) });
    const p = addEntry({ type: 'projeto', text: 'Reforma da sala', date: today(), vinculos: [] });
    const l = { id: uid(), title: 'Documentos do caso', items: [], notes: '', createdAt: Date.now() }; S.lists.push(l);
    window.__ids = { e: e.id, p: p.id, l: l.id }; go('hoje');
  })()`);
  await sleep(200);
  // cartão de arquivo no chat
  const msg = { id: 'm1', arq: { nome: 'Contrato assinado.pdf', tipo: 'application/pdf', url: 'https://canny-clam-396.convex.cloud/api/storage/abc', tamanho: 120000 } };
  const box = w.document.createElement('div'); box.className = 'chat-teste'; box.innerHTML = ev(`chatArquivoHtml(${JSON.stringify(msg)})`); w.document.body.appendChild(box);
  const g = box.querySelector('[data-ca="guardar"]');
  ok(!!g && g.title.startsWith('Guardar na agenda'), `${tag}: cartão do arquivo no chat tem o botão Guardar na agenda`);
  SALVA(`ga_cartao_${tag}.html`, box.innerHTML);
  const img = { id: 'm2', arq: { nome: 'foto.jpg', tipo: 'image/jpeg', url: 'https://canny-clam-396.convex.cloud/api/storage/img', tamanho: 9000 } };
  const box2 = w.document.createElement('div'); box2.innerHTML = ev(`chatArquivoHtml(${JSON.stringify(img)})`);
  ok(!!box2.querySelector('.chat-imgw [data-ca="guardar"]'), `${tag}: imagem no chat também tem o botão`);
  SALVA(`ga_imagem_${tag}.html`, box2.innerHTML);
  // 1. só em Arquivos, pelo cartão
  ev('chatClique')({ target: g, preventDefault(){} });
  await sleep(50);
  ok(!$('#modal').hidden && /Guardar na agenda/.test($('#modalbox h3').textContent), `${tag}: abre a janela Guardar na agenda`);
  ok($$('#modalbox input[name="ga-tipo"]').length === 5, `${tag}: opções Só em Arquivos, Registro, Projeto, Caderno, Lista`);
  ok(/Google Drive/.test($('#modalbox p').textContent), `${tag}: diz onde o arquivo fica (${$('#modalbox p').textContent})`);
  SALVA(`ga_janela_${tag}.html`, $('#modalbox').innerHTML);
  click($('#modalbox [data-act="ga-ok"]'));
  await sleep(150);
  const rec = ev(`JSON.stringify(S.files.find(f => f.deChat === 'https://canny-clam-396.convex.cloud/api/storage/abc'))`);
  ok(!!rec && JSON.parse(rec).name === 'Contrato assinado.pdf', `${tag}: arquivo entra em Arquivos (${rec})`);
  ok(ev('__fila.length') === 1, `${tag}: sobe para a nuvem`);
  ok($('#modal').hidden, `${tag}: janela fecha`);
  // 2. de novo pelo leitor: já guardado, só anexa a um registro, sem baixar outra vez
  ev(`openViewer([chatItemDe({ u: 'https://canny-clam-396.convex.cloud/api/storage/abc', n: 'Contrato assinado.pdf', t: 'application/pdf' })], 0)`);
  await sleep(100);
  const vb = $('#vbar [data-act="v-guardar"]');
  ok(!!vb && vb.classList.contains('ok') && /Guardado/.test(vb.textContent), `${tag}: no leitor, botão mostra que já está guardado`);
  SALVA(`ga_leitor_${tag}.html`, $('#vbar').outerHTML);
  const antes = ev('__buscas');
  click(vb); await sleep(50);
  ok(!$$('#modalbox input[name="ga-tipo"]').some(i => i.value === ''), `${tag}: já guardado, a janela só oferece anexar`);
  ok($('#modalbox input[value="registro"]').checked && !!$('#ga-alvo'), `${tag}: começa em Registro com a lista de registros`);
  SALVA(`ga_janela_anexar_${tag}.html`, $('#modalbox').innerHTML);
  $('#ga-alvo').value = ev('__ids.e');
  click($('#modalbox [data-act="ga-ok"]')); await sleep(100);
  ok(ev(`filesOf(__ids.e).some(f => f.deChat)`), `${tag}: anexado ao registro`);
  ok(ev('S.files.filter(f => f.deChat).length') === 1, `${tag}: não duplicou o arquivo`);
  ok(ev('__buscas') === antes, `${tag}: não baixou de novo`);
  // 3. projeto
  click(vb); await sleep(50);
  const rp = $('#modalbox input[value="projeto"]'); rp.checked = true; muda(rp); await sleep(30);
  if ($('#ga-alvo')) $('#ga-alvo').value = ev('__ids.p');
  ok(!!$('#ga-alvo') && $('#ga-alvo').textContent.includes('Reforma da sala'), `${tag}: lista os projetos`);
  click($('#modalbox [data-act="ga-ok"]')); await sleep(100);
  ok(ev(`byId(__ids.p).vinculos.some(v => v.t === 'arquivo' && v.id === S.files.find(f => f.deChat).id)`), `${tag}: vinculado ao projeto`);
  // 4. lista
  click(vb); await sleep(50);
  const rl = $('#modalbox input[value="lista"]'); rl.checked = true; muda(rl); await sleep(30);
  $('#ga-alvo').value = ev('__ids.l');
  click($('#modalbox [data-act="ga-ok"]')); await sleep(100);
  ok(ev(`(l => l.items.length === 1 && l.items[0].arq === S.files.find(f => f.deChat).id)(S.lists.find(x => x.id === __ids.l))`), `${tag}: virou item da lista citando o arquivo`);
  ev(`closeViewer(); ui.listId = __ids.l; go('lista')`); await sleep(100);
  ok(!!$('#main .check .meta .fchip[data-act="nb-anexo"]'), `${tag}: item da lista mostra o arquivo para abrir`);
  SALVA(`ga_lista_${tag}.html`, ($('#main .check') || {}).outerHTML || '');
  // 5. caderno, com outro anexo (baixa e anexa)
  ev(`(() => { const nb = { id: uid(), kind: 'caderno', title: 'Anotações TAM', name: 'Anotações TAM.html', addedAt: Date.now() }; S.files.push(nb); window.__nb = nb.id; })()`);
  ev(`gaAbrir(chatItemDe({ u: 'https://canny-clam-396.convex.cloud/api/storage/xyz', n: 'Ata', t: 'application/pdf' }))`); await sleep(50);
  const rc = $('#modalbox input[value="caderno"]'); rc.checked = true; muda(rc); await sleep(30);
  ok(!!$('#ga-alvo') && [...$('#ga-alvo').options].some(o => o.value === ev('__nb')), `${tag}: lista os cadernos`);
  $('#ga-alvo').value = ev('__nb');
  click($('#modalbox [data-act="ga-ok"]')); await sleep(150);
  ok(ev(`(f => !!f && f.name === 'Ata.pdf' && (f.cadernos || []).includes(__nb))(S.files.find(f => f.deChat && f.deChat.endsWith('xyz')))`), `${tag}: guardado com extensão e anexado ao caderno`);
  // 6. sem nuvem no celular: explica e não deixa guardar
  if (CEL){ ev(`S.settings.nuvemProv = ''; gaAbrir(chatItemDe({ u: 'https://x.convex.cloud/api/storage/q', n: 'q.pdf', t: 'application/pdf' }))`); await sleep(50);
    ok(/conecte uma nuvem/.test($('#modalbox p').textContent) && $('#modalbox [data-act="ga-ok"]').disabled, `${tag}: sem nuvem, explica e não deixa guardar`); }
  const errs = erros.filter(e => !/parse CSS|Could not load|Not implemented|NetworkError/i.test(e));
  ok(!errs.length, `${tag}: sem erros (${errs.slice(0, 3).join(' | ')})`);
  console.log(falhas.length ? `\n${falhas.length} FALHA(S)` : '\nTUDO OK'); process.exit(falhas.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
