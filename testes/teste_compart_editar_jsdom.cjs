// 1.64.0: compartilhar com pode ver ou pode editar, projeto com o que está ligado, editar junto, citações no caderno e pergunta ao anexar, no jsdom (sem navegador).
// Uso: npm i jsdom@24 numa pasta e NODE_PATH=<pasta>/node_modules node testes/teste_compart_editar_jsdom.cjs (CEL=1 para o celular, ESCURO=1 para o tema escuro).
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
    w.matchMedia = q => ({ matches: !!process.env.ESCURO && /dark/.test(q), media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} });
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
const marca = (el, v = true) => { el.checked = v; el.dispatchEvent(new w.Event('change', { bubbles: true })); el.dispatchEvent(new w.Event('input', { bubbles: true })); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const HTML = fs.readFileSync(require('path').join(__dirname, '..', 'index.html'), 'utf8');
const css = (sel, prop) => { const e = sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); const re = new RegExp('(?:^|[}\\n,])\\s*' + e + '\\s*(?:,[^{]*)?\\{([^}]*)\\}', 'g'); let m, v = ''; while ((m = re.exec(HTML))){ const x = m[1].match(new RegExp('(?:^|;)\\s*' + prop + '\\s*:\\s*([^;]+)')); if (x) v = x[1].trim(); } return v; };
w.confirm = () => true;
(async () => {
  await sleep(1200);
  w.__libsrc = k => fs.readFileSync(require('path').join(__dirname, '..', ev('LIBS')[k]), 'utf8');
  ev(`lib = k => _libs[k] || (_libs[k] = Promise.resolve().then(() => { (0, eval)(__libsrc(k)); }))`);
  const CEL = ev('CEL'), tag = (CEL ? 'cel' : 'pc') + (process.env.ESCURO ? '-escuro' : '-claro');
  // ---------- nuvem falsa: guarda o que vai para o banco e responde como a 0012 (ou como o banco antigo, sem perm) ----------
  ev(`(() => {
    CLOUD.user = { id: 'eu-0000', email: 'eu@x.com' }; cloudSchedule = () => {};
    const joao = { id: 'jo-1', nome: 'João Pereira', email: 'joao@x.com' }, ana = { id: 'an-1', nome: 'Ana Lima', email: 'ana@x.com' };
    PES.lista = [Object.assign({ ambientes: [{ id: 'amb-1', funcao: 'colaborador' }] }, ana), Object.assign({ ambientes: [{ id: 'amb-1', funcao: 'coordenador' }] }, joao)]; PES.em = Date.now();
    window.__db = {}; window.__ch = []; window.__sem0012 = false; let n = 0;
    partilhaRpc = async (acao, d) => { __ch.push({ acao, d: JSON.parse(JSON.stringify(d || {})) });
      if (acao === 'caixa') return { agora: new Date().toISOString(), itens: [], edicoes: window.__edicoes || [] };
      if (acao === 'enviar'){ const r = []; for (const para of [].concat(d.para)){ const pes = PES.lista.find(x => x.id === para);
        const ex = Object.values(__db).find(x => !x.recebido && x.tipo === d.tipo && x.origem_id === d.origem_id && x.pessoa.id === para);
        const x = ex || { id: 'e' + (++n), recebido: false, tipo: d.tipo, modo: 'compartilhado', estado: 'aceito', origem_id: d.origem_id, pessoa: { id: pes.id, nome: pes.nome }, perm: 'ver' };
        if (d.perm) x.perm = d.perm; x.item = d.item; __db[x.id] = x; const y = JSON.parse(JSON.stringify(x)); if (__sem0012) delete y.perm; r.push(y); } return { enviados: r }; }
      if (acao === 'editar'){ const p = PART.itens[d.id]; return Object.assign({}, p, { item: d.item, editado_por: { id: 'eu-0000', nome: 'Eu Mesmo' }, editado_em: new Date().toISOString() }); }
      if (acao === 'editando') return window.__ocupado ? { ok: false, por: { id: 'jo-1', nome: 'João Pereira' } } : { ok: true };
      if (acao === 'soltar' || acao === 'edicoes_aplicadas') return { ok: true };
      if (acao === 'cancelar'){ const p = __db[d.id]; p.estado = 'cancelado'; return JSON.parse(JSON.stringify(p)); }
      return []; };
    toast = (m) => { (window.__toasts = window.__toasts || []).push(m); };
  })()`);
  await sleep(100);

  // ---------- 1. foto do colega no menu: retrato 24 x 30 e as linhas alinhadas ----------
  ok(css('.mfoto', 'width') === '24px' && css('.mfoto', 'height') === '30px', `${tag}: foto do colega no menu em retrato 24 x 30 (${css('.mfoto', 'width')} x ${css('.mfoto', 'height')})`);
  ok(/24px/.test(css('.pick.pes', 'grid-template-columns')) && /24px/.test(css('.compja', 'grid-template-columns')), `${tag}: a coluna da foto tem a largura da foto (${css('.pick.pes', 'grid-template-columns')} e ${css('.compja', 'grid-template-columns')})`);

  // ---------- 2. lista: Pode ver ou Pode editar ----------
  ev(`S.lists.push({ id: 'L1', title: 'Documentos da licitação', items: [{ id: 'i1', text: 'Edital', done: false, level: 0 }, { id: 'i2', text: 'Termo de referência', done: false, level: 0 }], notes: '' }); compModal('lista', 'L1');`);
  await sleep(80);
  const modos = $$('#modal input[name="comp-modo"]').map(i => i.value);
  ok(JSON.stringify(modos) === '["ver","editar"]' && $('#modal input[value="ver"]').checked, `${tag}: lista oferece pode ver (marcado) e pode editar (${modos})`);
  ok($$('#modal .pick.pes .mfoto').length === 2, `${tag}: os 2 colegas com foto`);
  click($('#modal input[value="editar"]')); marca($('#modal input[value="editar"]'));
  marca($('#modal [data-comp="an-1"]')); await sleep(30);
  ok(!$('#modal [data-act="comp-ok"]').disabled, `${tag}: botão Compartilhar liberado`);
  click($('#modal [data-act="comp-ok"]')); await sleep(150);
  let env = ev('JSON.stringify(__ch.filter(c => c.acao === "enviar").pop().d)'); env = JSON.parse(env);
  ok(env.perm === 'editar' && env.tipo === 'lista' && env.item.itens[0].id === 'i1', `${tag}: envia com pode editar e com o id de cada item`);
  ok(ev(`S.lists.find(l => l.id === 'L1').compart.perms['an-1']`) === 'editar', `${tag}: guarda que a Ana pode editar`);
  ok((ev('JSON.stringify(window.__toasts)') || '').includes('podendo editar'), `${tag}: aviso diz que foi podendo editar`);
  // trocar a permissão na linha da pessoa
  ev(`compModal('lista', 'L1')`); await sleep(80);
  const sel = $('#modal select.compperm[data-p="an-1"]');
  ok(sel && sel.value === 'editar', `${tag}: na lista de com quem está, a Ana aparece com pode editar`);
  sel.value = 'ver'; sel.dispatchEvent(new w.Event('change', { bubbles: true })); await sleep(150);
  env = JSON.parse(ev('JSON.stringify(__ch.filter(c => c.acao === "enviar").pop().d)'));
  ok(env.perm === 'ver' && JSON.stringify(env.para) === '["an-1"]', `${tag}: trocar para pode ver manda a mudança só da Ana`);
  ev('closeModal()');

  // ---------- 3. banco sem a 0012: cai para pode ver e avisa ----------
  ev(`__sem0012 = true; __toasts = []; S.lists.push({ id: 'L2', title: 'Outra', items: [{ id: 'k1', text: 'x', done: false, level: 0 }] }); compModal('lista', 'L2')`); await sleep(60);
  marca($('#modal input[value="editar"]')); marca($('#modal [data-comp="jo-1"]')); click($('#modal [data-act="comp-ok"]')); await sleep(150);
  ok(ev(`S.lists.find(l => l.id === 'L2').compart.perms['jo-1']`) === 'ver' && ev('COMP_EDITAR.ok') === false, `${tag}: sem a mudança do banco, fica pode ver`);
  ok(ev('JSON.stringify(__toasts)').includes('ainda não está ligada no servidor'), `${tag}: e avisa que a edição em conjunto ainda não está ligada`);
  ev(`__sem0012 = false; COMP_EDITAR.ok = null`);

  // ---------- 4. projeto: 3 escolhas e levar junto o que está ligado ----------
  ev(`(() => { const pj = addEntry({ text: 'Licitação da sede', type: 'projeto', date: today(), month: today().slice(0, 7) });
    S.files.push({ id: 'C1', kind: 'caderno', title: 'Notas da licitação', name: 'Notas.md', path: 'Notas.md', md: '# Notas\\n', addedAt: Date.now() });
    pj.vinculos = [{ t: 'caderno', id: 'C1' }, { t: 'lista', id: 'L1' }]; pj.desc = 'Reforma da sede';
    addEntry({ text: 'Pedir o orçamento', type: 'task', parent: pj.id, date: pj.date, month: pj.month });
    window.__pj = pj.id; ui.date = today(); __ch.length = 0; __toasts = [];
  })()`);
  ev(`ui.projId = __pj; go('projeto')`); await sleep(100);
  ok(!!$(`#main [data-act="comp-modal"][data-tipo="registro_leitura"][data-id="${ev('__pj')}"]`), `${tag}: a página do projeto tem o botão Compartilhar`);
  ev(`compModal('registro_leitura', __pj)`); await sleep(80);
  ok(JSON.stringify($$('#modal input[name="comp-modo"]').map(i => i.value)) === '["ver","editar","fazer"]', `${tag}: projeto oferece pode ver, pode editar e para a pessoa fazer`);
  const junto = $('#modal #comp-junto');
  ok(junto && junto.checked && /\(2\)/.test(junto.closest('label').textContent), `${tag}: levar junto o que está ligado, marcado, com 2 itens (${junto && junto.closest('label').textContent.trim().slice(0, 90)})`);
  marca($('#modal input[value="editar"]')); marca($('#modal [data-comp="jo-1"]')); click($('#modal [data-act="comp-ok"]')); await sleep(250);
  const tipos = JSON.parse(ev('JSON.stringify(__ch.filter(c => c.acao === "enviar").map(c => c.d.tipo + ":" + c.d.perm))'));
  ok(JSON.stringify(tipos) === '["registro_leitura:editar","caderno:editar","lista:editar"]', `${tag}: vai o projeto e junto o caderno e a lista, todos podendo editar (${tipos})`);
  const pjItem = JSON.parse(ev('JSON.stringify(__ch.find(c => c.d.tipo === "registro_leitura").d.item)'));
  ok(pjItem.projeto && pjItem.projeto.desc === 'Reforma da sede' && pjItem.projeto.vinc.length === 2 && pjItem.subitens[0].id, `${tag}: o projeto leva descrição, o que está ligado e o id dos itens`);
  ok(ev('JSON.stringify(__toasts)').includes('mais 2 itens ligados'), `${tag}: aviso conta os itens ligados`);

  // ---------- 5. quem recebe: lista que pode editar ----------
  ev(`(() => { __ch.length = 0;
    PART.itens.rl = { id: 'rl', recebido: true, tipo: 'lista', estado: 'aceito', perm: 'editar', pessoa: { id: 'jo-1', nome: 'João Pereira' }, atualizado_em: new Date().toISOString(),
      editado_por: { id: 'an-1', nome: 'Ana Lima' }, editado_em: new Date(Date.now() - 120000).toISOString(),
      item: { nome: 'Provas', itens: [{ id: 'p1', t: 'Procuração', d: false, n: 0 }, { id: 'p2', t: 'RG', d: false, n: 0 }] } };
    PART.itens.rv = { id: 'rv', recebido: true, tipo: 'lista', estado: 'aceito', perm: 'ver', pessoa: { id: 'jo-1', nome: 'João Pereira' }, atualizado_em: new Date().toISOString(), item: { nome: 'Só ver', itens: [{ id: 'q1', t: 'Um', d: false, n: 0 }] } };
    ui.partId = 'rl'; ui.view = 'compart'; render();
  })()`); await sleep(80);
  ok($$('#main .check.ced').length === 2 && $('#main #ce-novo'), `${tag}: lista que pode editar: itens editáveis e campo de novo item`);
  ok(/pode editar/.test($('#main .compde').textContent) && !/·/.test($('#main .compde').textContent), `${tag}: linha de cima diz pode editar, sem ponto do meio (${$('#main .compde').textContent.trim()})`);
  ok(/Última mudança de Ana/.test(($('#main .ceult') || {}).textContent || ''), `${tag}: mostra quem mudou por último`);
  const cx = $('#main .check.ced[data-ci="p1"] input'); click(cx); await sleep(60);
  let ed = JSON.parse(ev('JSON.stringify(__ch.filter(c => c.acao === "editar").pop().d)'));
  ok(ed.id === 'rl' && JSON.stringify(ed.ops) === '[{"op":"set","id":"p1","d":true}]' && ed.item.itens[0].d === true, `${tag}: marcar manda a mudança e a lista inteira`);
  const tx = $('#main .check.ced[data-ci="p2"] .txt'); tx.textContent = 'RG e CPF'; tx.dispatchEvent(new w.FocusEvent('focusout', { bubbles: true })); await sleep(60);
  ed = JSON.parse(ev('JSON.stringify(__ch.filter(c => c.acao === "editar").pop().d)'));
  ok(JSON.stringify(ed.ops) === '[{"op":"txt","id":"p2","t":"RG e CPF"}]', `${tag}: corrigir o texto manda só o texto`);
  $('#main #ce-novo').value = 'Comprovante de endereço'; click($('#main [data-act="ce-add"]')); await sleep(60);
  ed = JSON.parse(ev('JSON.stringify(__ch.filter(c => c.acao === "editar").pop().d)'));
  ok(ed.ops[0].op === 'add' && ed.ops[0].t === 'Comprovante de endereço' && ed.ops[0].apos === 'p2' && ev('PART.itens.rl.item.itens.length') === 3, `${tag}: acrescentar entra no fim da lista`);
  click($('#main .check.ced[data-ci="p1"] [data-act="ce-del"]')); await sleep(60);
  ok(ev('PART.itens.rl.item.itens.length') === 2 && ev('__ch.filter(c => c.acao === "editar").pop().d.ops[0].op') === 'del', `${tag}: tirar um item`);
  ev(`ui.partId = 'rv'; render()`); await sleep(60);
  ok(!$$('#main .check.ced').length && $$('#main .check.ler').length === 1 && !$('#main #ce-novo') && /só leitura/.test($('#main .compde').textContent), `${tag}: lista só para ver continua só leitura`);

  // ---------- 6. quem recebe: caderno, uma pessoa por vez ----------
  ev(`(() => { __ch.length = 0; window.__ocupado = true;
    PART.itens.rc = { id: 'rc', recebido: true, tipo: 'caderno', estado: 'aceito', perm: 'editar', pessoa: { id: 'jo-1', nome: 'João Pereira' }, atualizado_em: new Date().toISOString(), item: { nome: 'Notas TAM', md: '# TAM\\n\\nTexto\\n' } };
    ui.partId = 'rc'; render(); })()`); await sleep(120);
  ok(!!$('#main [data-act="ce-editar"]') && !$('#main #compdoc').isContentEditable, `${tag}: caderno abre para ler, com o botão Editar`);
  click($('#main [data-act="ce-editar"]')); await sleep(120);
  ok(!ev('CE.lock') && $('#main .ceaviso') && /João Pereira está editando/.test($('#main .ceaviso').textContent), `${tag}: se outra pessoa está editando, avisa e não abre`);
  ok($('#main [data-act="ce-editar"]').disabled, `${tag}: e o Editar fica desligado enquanto isso`);
  ev(`__ocupado = false; PART.itens.rc.editando = null; render()`); await sleep(80);
  click($('#main [data-act="ce-editar"]')); await sleep(200);
  ok(ev('CE.lock') === 'rc' && $('#main #compdoc').getAttribute('contenteditable') === 'true' && $('#main [data-act="ce-fim"]'), `${tag}: pega a vez, o texto fica editável e aparece Concluir edição`);
  $('#main #compdoc').innerHTML = '<h1>TAM</h1><p>Texto revisado</p>';
  click($('#main [data-act="ce-fim"]')); await sleep(400);
  const acs = JSON.parse(ev('JSON.stringify(__ch.map(c => c.acao))'));
  ed = (JSON.parse(ev('JSON.stringify(__ch.filter(c => c.acao === "editar").pop() || {})')).d || {});
  ok(acs.includes('editar') && acs[acs.length - 1] === 'soltar' && /Texto revisado/.test((ed.ops || [{}])[0].md || ''), `${tag}: concluir salva o caderno e solta a vez (${acs})`);
  ok(!ev('CE.lock') && $('#main #compdoc').getAttribute('contenteditable') !== 'true', `${tag}: e volta a ser só leitura`);

  // ---------- 7. dona: junta as mudanças no original ----------
  ev(`(() => { __ch.length = 0; S.lists.find(l => l.id === 'L1').items.forEach(i => { i.done = false; });
    window.__edicoes = [
      { id: 'ed1', tipo: 'lista', origem_id: 'L1', ops: [{ op: 'set', id: 'i1', d: true }, { op: 'txt', id: 'i2', t: 'Termo de referência assinado' }, { op: 'add', id: 'i3', t: 'Ata', n: 0, apos: 'i2' }], autor: { id: 'an-1', nome: 'Ana Lima' } },
      { id: 'ed2', tipo: 'registro_leitura', origem_id: __pj, ops: [{ op: 'st', id: S.entries.find(e => e.parent === __pj).id, st: 'done' }], autor: { id: 'jo-1', nome: 'João' } },
      { id: 'ed3', tipo: 'caderno', origem_id: 'C1', ops: [{ op: 'md', md: '# Notas\\n\\nRevisado pelo João\\n' }], autor: { id: 'jo-1', nome: 'João' } },
      { id: 'ed4', tipo: 'lista', origem_id: 'NAO-EXISTE', ops: [{ op: 'set', id: 'x', d: true }] } ];
    ui.view = 'hoje'; PART.desde = ''; })()`);
  await ev('partilhasPuxar()'); await sleep(100);
  const L1 = JSON.parse(ev(`JSON.stringify(S.lists.find(l => l.id === 'L1').items.map(i => [i.id, i.text, i.done]))`));
  ok(JSON.stringify(L1) === JSON.stringify([['i1', 'Edital', true], ['i2', 'Termo de referência assinado', false], ['i3', 'Ata', false]]), `${tag}: a lista original recebe marcar, corrigir e acrescentar (${JSON.stringify(L1)})`);
  ok(ev(`S.entries.find(e => e.parent === __pj).status`) === 'done', `${tag}: o item do projeto fica concluído no original`);
  ok(/Revisado pelo João/.test(ev(`nbById('C1').md`)), `${tag}: o caderno original recebe o texto novo`);
  const ap = JSON.parse(ev('JSON.stringify(__ch.find(c => c.acao === "edicoes_aplicadas") || {})'));
  ok(ap.d && JSON.stringify(ap.d.ids) === '["ed1","ed2","ed3","ed4"]', `${tag}: avisa o banco que juntou (e descarta o que não existe mais)`);
  ev('window.__edicoes = []');

  // ---------- 8. dona: caderno travado enquanto um colega edita ----------
  ev(`(() => { const p = Object.values(PART.itens).find(x => !x.recebido && x.tipo === 'caderno' && x.origem_id === 'C1'); p.editando = { id: 'jo-1', nome: 'João Pereira' }; nbOpen('C1'); })()`); await sleep(300);
  const nb = $('#main #nbdoc');
  ok(nb && nb.getAttribute('contenteditable') !== 'true' && /João Pereira está editando/.test($('#main').textContent), `${tag}: a dona vê o caderno só para ler enquanto o João edita`);
  ev(`(() => { Object.values(PART.itens).find(x => !x.recebido && x.tipo === 'caderno' && x.origem_id === 'C1').editando = null; nbOpen('C1'); })()`); await sleep(300);
  ok($('#main #nbdoc') && $('#main #nbdoc').getAttribute('contenteditable') === 'true', `${tag}: livre de novo, volta a editar`);

  // ---------- 9. caderno: citações como no WhatsApp ----------
  const bt = $$('#main [data-act="nb-cmd"]').map(b => b.dataset.cmd);
  ok(['cita', 'aviso', 'tarefa', 'linha'].every(c => bt.includes(c)), `${tag}: barra do caderno com citação, aviso, tarefa e linha (${bt.filter(c => ['cita','aviso','tarefa','linha'].includes(c))})`);
  const h1 = await ev(`mdToHtml('> Texto citado\\n\\n> [!WARNING]\\n> Atenção ao prazo\\n\\n- [ ] Ligar para o cliente\\n- [x] Juntar procuração\\n\\n---\\n')`);
  const tmp = w.document.createElement('div'); tmp.innerHTML = h1;
  ok(tmp.querySelector('blockquote:not(.aviso)') && tmp.querySelector('blockquote.aviso') && tmp.querySelectorAll('li.tarefa').length === 2 && tmp.querySelector('li.tarefa.feito') && tmp.querySelector('hr'), `${tag}: citação, aviso, tarefas e linha aparecem no caderno`);
  const md2 = await ev(`htmlToMd(${JSON.stringify(h1)})`);
  ok(/^> Texto citado/m.test(md2) && /> \[!WARNING\]/.test(md2) && /- \[ \] Ligar/.test(md2) && /- \[x\] Juntar/.test(md2), `${tag}: e voltam iguais ao salvar (${JSON.stringify(md2).slice(0, 140)})`);
  ok(css('#nbdoc blockquote', 'border-left') || css('.nb-doc blockquote', 'border-left') || css('blockquote', 'border-left'), `${tag}: citação com a faixa na esquerda`);
  // citar um trecho selecionado
  ev(`(() => { const d = document.querySelector('#nbdoc'); d.innerHTML = '<p>O réu não compareceu à audiência.</p><p>Fim</p>'; const t = d.firstChild.firstChild; const r = document.createRange(); r.setStart(t, 2); r.setEnd(t, 21); const s = getSelection(); s.removeAllRanges(); s.addRange(r); nbCitar(); })()`); await sleep(60);
  ok(/réu não compareceu/.test(($('#main #nbdoc blockquote') || {}).textContent || ''), `${tag}: citar o trecho selecionado vira citação (${($('#main #nbdoc') || {}).innerHTML && $('#main #nbdoc').innerHTML.slice(0, 160)})`);
  // citar em outro caderno, a partir de um caderno compartilhado (só leitura)
  ok(ev(`typeof nbCitarEm`) === 'function' && ev(`typeof nbCitarEmEscolher`) === 'function', `${tag}: citar em um caderno existe`);
  ev(`(() => { S.files.push({ id: 'C2', kind: 'caderno', title: 'Destino', name: 'Destino.md', path: 'Destino.md', md: '# Destino\\n', addedAt: Date.now() }); })()`);
  await ev(`nbCitarEm('C2', 'Trecho trazido de outro caderno', 'Notas TAM')`); await sleep(100);
  ok(/> .*Trecho trazido de outro caderno/.test(ev(`nbById('C2').md`) || ''), `${tag}: citar em um caderno grava a citação no destino (${JSON.stringify(ev("nbById('C2').md")).slice(0, 160)})`);

  // ---------- 10. pergunta ao anexar ----------
  ev(`(() => { S.files.push({ id: 'F1', name: 'contrato_social.pdf', path: 'contrato_social.pdf', size: 1000, date: today(), addedAt: Date.now(), entries: [] }); anexoPerguntar([S.files.find(f => f.id === 'F1')]); })()`); await sleep(60);
  const q = $('#anexoq');
  ok(q && !q.hidden && /foi salvo\. Quer editar as informações do arquivo agora\?/.test(q.textContent) && q.querySelector('[data-act="anx-editar"]') && q.querySelector('[data-act="anx-depois"]'), `${tag}: pergunta ao anexar, com Editar agora e Depois (${q && q.textContent.trim()})`);
  click(q.querySelector('[data-act="anx-editar"]')); await sleep(80);
  ok(q.hidden && $('#modal #fe-titulo') && $('#modal #fe-desc') && $('#modal #fe-reg') && $('#modal #fe-cad') && $('#modal #fe-tags'), `${tag}: Editar agora abre a ficha com título, descrição, ligações e tags`);
  $('#modal #fe-titulo').value = 'Contrato social da empresa'; $('#modal #fe-desc').value = 'Veio do cliente por e-mail';
  $('#modal #fe-cad').value = 'C1'; $('#modal #fe-tags').value = 'empresa, #documentos';
  click($('#modal [data-act="fe-salvar"]')); await sleep(80);
  const f1 = JSON.parse(ev(`JSON.stringify(S.files.find(f => f.id === 'F1'))`));
  ok(f1.title === 'Contrato social da empresa' && f1.desc === 'Veio do cliente por e-mail' && JSON.stringify(f1.cadernos) === '["C1"]' && JSON.stringify(f1.tags) === '["empresa","documentos"]', `${tag}: salvar grava título, descrição, caderno e tags`);
  // vários de uma vez: um por vez, com Pular
  ev(`(() => { S.files.push({ id: 'F2', name: 'a.pdf', path: 'a.pdf', addedAt: Date.now(), entries: [] }, { id: 'F3', name: 'b.pdf', path: 'b.pdf', addedAt: Date.now(), entries: [] }); anexoPerguntar(S.files.filter(f => f.id === 'F2' || f.id === 'F3')); })()`); await sleep(40);
  ok(/2 arquivos foram salvos/.test($('#anexoq').textContent), `${tag}: com 2 arquivos, a pergunta fala dos 2`);
  click($('#anexoq [data-act="anx-editar"]')); await sleep(60);
  ok(/Arquivo 1 de 2/.test($('#modal').textContent) && $('#modal [data-act="fe-pular"]'), `${tag}: abre o 1 de 2, com Pular`);
  click($('#modal [data-act="fe-pular"]')); await sleep(60);
  ok(/Arquivo 2 de 2/.test($('#modal').textContent) && $('#modal [data-act="fe-salvar"]').textContent === 'Salvar', `${tag}: Pular vai para o 2 de 2`);
  ev('closeModal()');
  // desligado nas configurações: não pergunta
  ev(`S.settings.perguntarAnexo = false; document.querySelector('#anexoq').hidden = true; anexoPerguntar([S.files.find(f => f.id === 'F1')])`); await sleep(30);
  ok($('#anexoq').hidden, `${tag}: com "Ao anexar" desligado, não pergunta`);
  ev(`S.settings.perguntarAnexo = true`);

  // ---------- 11. sininho: aviso de edição agrupado ----------
  ev(`(() => { NT.itens = [{ id: 'n1', tipo: 'editou', titulo: 'Ana editou a lista Provas', texto: 'RG e CPF', de: { id: 'an-1', nome: 'Ana Lima' }, criado_em: new Date().toISOString(), lida: false, dados: { vezes: 3, partilha: 'e1' } }]; })()`);
  const sino = ev(`(() => { try { return typeof ntPainel === 'function' ? ntPainel() : ''; } catch(e){ return 'ERRO ' + e.message; } })()`) || '';
  const btn = $('[data-act="nt-abrir"], [data-act="sino"], #sino, [data-act="notif"]');
  if (btn) { click(btn); await sleep(80); }
  const txtSino = (w.document.body.textContent || '') + sino;
  ok(/3 mudanças/.test(txtSino), `${tag}: no sininho, o aviso diz 3 mudanças`);

  const errs = erros.filter(e => !/Could not parse CSS stylesheet/.test(e));   // o jsdom não lê parte do CSS novo; acontece igual na versão publicada
  ok(!errs.length, `${tag}: sem erros de script (${errs.slice(0, 3).join(' | ')})`);
  console.log(falhas.length ? falhas.length + ' FALHAS' : 'TUDO OK');
  process.exit(falhas.length ? 1 : 0);
})().catch(e => { console.log('ERRO', e.stack); process.exit(2); });
