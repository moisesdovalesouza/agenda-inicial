// 24/12/2026: agenda Estudos (cronograma do Concurso Inicial). Banco falso no lugar do Supabase.
// Uso: NODE_PATH=<pasta com jsdom@24>/node_modules node testes/teste_estudos_jsdom.cjs
const fs = require('fs'), path = require('path'); const { JSDOM, VirtualConsole } = require('jsdom');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8').replace(/<script[^>]*src="https?:[^"]*"[^>]*><\/script>/g, '');
const vc = new VirtualConsole(), erros = []; vc.on('jsdomError', e => erros.push(String(e.message || e)));
const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost:8765/index.html', virtualConsole: vc, beforeParse(w){
  w.matchMedia = q => ({ matches: false, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} });
  w.IntersectionObserver = w.ResizeObserver = class { observe(){} unobserve(){} disconnect(){} }; w.scrollTo = () => {};
  w.Element.prototype.animate = function(){ return { finished: Promise.resolve(), cancel(){}, finish(){} }; }; w.Element.prototype.scrollIntoView = function(){};
  w.localStorage.setItem('agendaInicial.conta', 'teste');
} });
const falhas = []; const ok = (c, m) => { console.log((c ? 'OK  ' : 'FALHA ') + m); if (!c) falhas.push(m); };
const z = ms => new Promise(r => setTimeout(r, ms));
setTimeout(async () => {
  const w = dom.window, hoje = w.eval('today()');
  const T = {
    concurso_plano: [{ id: 7, trilha_id: 2, nome: 'Advogado Cagece', hora: '19:30:00', ativo: true, na_agenda: false }],
    concurso_plano_bloco: [{ id: 11, plano_id: 7, data: hoje, ordem: 0, tipo: 'estudo', disciplina_id: 5, minutos_previstos: 120, minutos_feitos: 70, hora: '19:30:00', concluido_em: null },
      { id: 12, plano_id: 7, data: w.eval(`addDays('${hoje}', 1)`), ordem: 0, tipo: 'estudo', disciplina_id: 6, minutos_previstos: 120, minutos_feitos: 0, hora: '19:30:00', concluido_em: null }],
    concurso_plano_bloco_assunto: [{ bloco_id: 11, assunto_id: 101, ordem: 0, visto: true }, { bloco_id: 11, assunto_id: 102, ordem: 1, visto: false }, { bloco_id: 12, assunto_id: 103, ordem: 0, visto: false }],
    concurso_disciplina: [{ id: 5, nome: 'Direito Administrativo' }, { id: 6, nome: 'Direito Civil' }],
    concurso_assunto: [{ id: 101, nome: 'Licitações e contratos das estatais' }, { id: 102, nome: 'Serviços públicos, concessões e PPPs' }, { id: 103, nome: 'Obrigações e contratos' }],
    agendainicial_itens: [] };
  const log = [];
  const consulta = tab => { const f = []; let op = 'select', val = null;
    const casa = r => f.every(([k, t, v]) => t === 'eq' ? String(r[k]) === String(v) : t === 'in' ? v.map(String).includes(String(r[k])) : t === 'gte' ? r[k] >= v : t === 'lte' ? r[k] <= v : t === 'gt' ? r[k] > v : true);
    const roda = () => { T[tab] ||= []; let data;
      if (op === 'update'){ data = T[tab].filter(casa); data.forEach(r => Object.assign(r, val)); log.push([tab, 'update', val, f.slice()]); }
      else if (op === 'upsert' || op === 'insert'){ data = []; }
      else data = T[tab].filter(casa);
      return { data, error: null }; };
    const q = { select(){ return q; }, update(v){ op = 'update'; val = v; return q; }, upsert(){ op = 'upsert'; return q; }, insert(){ op = 'insert'; return q; },
      eq(k, v){ f.push([k, 'eq', v]); return q; }, in(k, v){ f.push([k, 'in', v]); return q; }, gte(k, v){ f.push([k, 'gte', v]); return q; }, lte(k, v){ f.push([k, 'lte', v]); return q; }, gt(k, v){ f.push([k, 'gt', v]); return q; },
      order(){ return q; }, limit(){ return q; }, range(){ return q; }, single(){ return q; }, maybeSingle(){ return q; }, then(a, b){ return Promise.resolve(roda()).then(a, b); } };
    return q; };
  const fake = { from: consulta, rpc: async () => ({ data: null, error: { message: 'sem rpc no teste' } }), auth: { getSession: async () => ({ data: { session: { access_token: 'x', user: { id: 'eu' } } } }), onAuthStateChange(){}, signOut: async () => ({}) }, channel(){ return { on(){ return this; }, subscribe(){ return this; } }; }, removeChannel(){} };
  w.eval('CLOUD').sb = fake; w.eval('CLOUD').user = { id: 'eu', email: 'teste@exemplo.com' }; w.eval('CLOUD').via = 'direto';
  await w.eval('estPuxar()');
  ok(!w.eval('EST.plano') && !w.eval('escListaTodas().some(x => x.id === "estudos")'), 'com a opção desligada no Concurso, a Agenda não mostra Estudos');
  T.concurso_plano[0].na_agenda = true; w.eval('EST.carregado = false');
  await w.eval('estPuxar()');
  ok(w.eval('EST.plano && EST.plano.id') === 7, 'lê o plano ativo do Concurso');
  ok(w.eval('escListaTodas().some(x => x.id === "estudos")'), 'a agenda Estudos entra na lista de agendas');
  w.eval("trocarAmbiente(escAgenda('estudos'))"); await z(300);
  await w.eval('escBuscarAgendas(true)'); w.eval('render()'); await z(200);
  const doc = w.document, linhas = [...doc.querySelectorAll('.entry.estudo')];
  ok(linhas.length >= 3, `blocos e assuntos aparecem na Agenda (${linhas.length} linhas)`);
  const bloco = linhas.find(li => li.textContent.includes('Estudar Direito Administrativo'));
  ok(!!bloco && bloco.textContent.includes('1h10 de 2h') && bloco.textContent.includes('19:30'), 'o bloco do dia mostra horário e horas feitas');
  const subs = linhas.filter(li => li.textContent.includes('Licitações') || li.textContent.includes('Serviços públicos'));
  ok(subs.length === 2 && subs.every(li => +li.style.getPropertyValue('--d') === 1), 'os assuntos entram como subregistros do bloco');
  ok(!JSON.stringify(w.eval('S').entries.filter(e => !e.termo)).includes('Licitações') && !w.localStorage.getItem(w.eval('lsKey()')).includes('Licitações'), 'nada do Concurso é gravado nos itens da Agenda');
  bloco.querySelector('[data-act="e-bullet"]').click(); await z(300);
  const u1 = log.filter(x => x[0] === 'concurso_plano_bloco' && x[1] === 'update').pop();
  ok(u1 && u1[2].concluido_em && u1[3].some(([k, , v]) => k === 'id' && v === 11), 'marcar o bloco na Agenda fecha o bloco no Concurso');
  const b2 = [...doc.querySelectorAll('.entry.estudo')].find(li => li.textContent.includes('Estudar Direito Administrativo'));
  ok(b2 && b2.textContent.includes('2h de 2h'), 'depois de reler, o bloco aparece fechado com as horas cheias');
  b2.querySelector('[data-act="e-bullet"]').click(); await z(300);
  const u2 = log.filter(x => x[0] === 'concurso_plano_bloco' && x[1] === 'update').pop();
  ok(u2 && u2[2].concluido_em === null, 'marcar de novo reabre o bloco no Concurso');
  const s2 = [...doc.querySelectorAll('.entry.estudo')].find(li => li.textContent.includes('Serviços públicos'));
  s2.querySelector('[data-act="e-bullet"]').click(); await z(300);
  const u3 = log.filter(x => x[0] === 'concurso_plano_bloco_assunto').pop();
  ok(u3 && u3[2].visto === true && u3[3].some(([k, , v]) => k === 'assunto_id' && v === 102), 'marcar o assunto na Agenda grava visto no Concurso');
  // mudança feita no Concurso (fechar as horas) aparece na Agenda na releitura
  T.concurso_plano_bloco[0].minutos_feitos = 120; T.concurso_plano_bloco[0].concluido_em = new Date().toISOString();
  await w.eval('escBuscarAgendas(true)'); w.eval('render()'); await z(200);
  const b3 = [...doc.querySelectorAll('.entry.estudo')].find(li => li.textContent.includes('Estudar Direito Administrativo'));
  ok(b3 && w.eval(`byId('${b3.dataset.id}').status`) === 'done', 'fechar as horas no Concurso marca o item como feito na Agenda');
  const sep = [...doc.querySelectorAll('.entry.estudo')].map(li => li.querySelector('.txt').textContent + li.querySelector('.meta').textContent).join(' ');
  ok(!/[·|]/.test(sep), 'sem separadores proibidos nas linhas de estudo');
  const errs = erros.filter(e => !/parse CSS|Not implemented/.test(e)); ok(!errs.length, `sem erros (${errs.slice(0, 3).join(' | ')})`);
  console.log(falhas.length ? `${falhas.length} FALHA(S)` : 'TUDO OK'); process.exit(falhas.length ? 1 : 0);
}, 1500);
