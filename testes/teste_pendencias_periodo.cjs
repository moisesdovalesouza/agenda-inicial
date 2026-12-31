/* Teste de lógica do banco de pendências e dos períodos (1.64.0), sem navegador.
   Lê as funções direto do index.html e roda em node:vm com o "hoje" fixo.
   Uso: node testes/teste_pendencias_periodo.cjs */
const fs = require('fs'), vm = require('vm'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const corte = (ini, fim) => { const a = html.indexOf(ini), b = html.indexOf(fim, a + 1); if (a < 0 || b < 0) throw new Error('Trecho não achado: ' + ini); return html.slice(a, b); };
const util = corte('const pad = n =>', 'const weekNo').replace('const today = () => ymd(new Date());', 'const today = () => HOJE;');
const banco = corte('/* ---------------- Banco de pendências', '/* ---------------- Pendências ----------------');
const mover = corte('function moverData(e, d){', '\n');
const ctx = {
  HOJE: '2026-12-17', console,
  S: { entries: [], settings: {} }, ui: {}, CEL: false, I: new Proxy({}, { get: () => '' }), TODAS: { on: false },
  esc: s => String(s ?? ''), seloAgenda: () => '', semFmt: s => s, comTags: s => s, fmtTexto: s => s, bulletSvg: () => '', toast: () => {},
  moveFiles: () => {}, completeEntry: e => { e.status = 'done'; e.doneAt = ctx.HOJE; },
};
vm.createContext(ctx);
vm.runInContext(`${util}
const byId = id => S.entries.find(e => e.id === id);
const cmpPrio = (a, b) => (b.prio ? 1 : 0) - (a.prio ? 1 : 0);
const kids = id => S.entries.filter(e => e.parent === id);
function subtree(e){ const out = []; (function w(x){ for (const k of kids(x.id)){ out.push(k); w(k); } })(e); return out; }
${mover}
${banco}
globalThis.F = { janelaDe, janelaRotulo, janelaLinha, jnGrupo, bancoPendencias, porNaJanela, agendarPendencia, concluirPendencia, faixaPeriodo, jnRow, janelaRapida, qdPaineis, projPlanHtml, segundaDe, fimDoMes, janelaAviso };`, ctx);
const F = ctx.F;
let n = 0, id = 0; const ok = (nome, fn) => { fn(); n++; console.log('ok  ' + nome); };
const novo = o => { const e = Object.assign({ id: 'e' + (++id), type: 'task', text: 'Item ' + id, status: 'open', date: null, month: null, createdAt: Date.now() - 3 * 864e5 }, o); ctx.S.entries.push(e); return e; };
const limpar = () => { ctx.S.entries.length = 0; };

ok('semana começa na segunda e vai até sexta', () => {
  assert.strictEqual(F.segundaDe('2026-12-17'), '2026-12-14');
  assert.strictEqual(F.segundaDe('2026-12-20'), '2026-12-14');
  const j = F.janelaRapida('semana:1');
  assert.deepStrictEqual(JSON.parse(JSON.stringify(j)), { tipo: 'semana', de: '2026-12-21', ate: '2026-12-25' });
  assert.strictEqual(F.fimDoMes('2027-02'), '2027-02-28');
});
ok('janelaDe: mês do Registro futuro, semana, intervalo, sem data; dia, projeto e termo ficam de fora', () => {
  assert.strictEqual(F.janelaDe(novo({ month: '2026-12' })).ate, '2026-12-31');
  assert.strictEqual(F.janelaDe(novo({ janela: { tipo: 'aberto' } })).tipo, 'aberto');
  assert.strictEqual(F.janelaDe(novo({ date: '2026-12-17', month: '2026-12' })), null);
  assert.strictEqual(F.janelaDe(novo({ type: 'projeto', month: '2026-12' })), null);
  assert.strictEqual(F.janelaDe(novo({ termo: 'x', month: '2026-12' })), null);
  limpar();
});
ok('rótulos dos períodos', () => {
  assert.strictEqual(F.janelaRotulo({ tipo: 'mes', de: '2026-12-01', ate: '2026-12-31' }), 'Este mês');
  assert.strictEqual(F.janelaRotulo({ tipo: 'mes', de: '2027-01-01', ate: '2027-01-31' }), 'Janeiro 2027');
  assert.strictEqual(F.janelaRotulo({ tipo: 'semana', de: '2026-12-14', ate: '2026-12-18' }), 'Esta semana');
  assert.strictEqual(F.janelaRotulo({ tipo: 'semana', de: '2026-12-21', ate: '2026-12-25' }), 'Próxima semana');
  assert.strictEqual(F.janelaRotulo({ tipo: 'semana', de: '2026-12-28', ate: '2027-01-01' }), 'Semana de 28/12');
  assert.strictEqual(F.janelaRotulo({ tipo: 'intervalo', de: '2026-12-16', ate: '2026-12-22' }), 'De 16 a 22/12');
  assert.strictEqual(F.janelaRotulo({ tipo: 'intervalo', de: '2026-12-30', ate: '2027-01-05' }), 'De 30/12 a 05/01');
});
ok('grupos do banco e ordem (o último dia primeiro)', () => {
  limpar();
  const mes = novo({ month: '2026-12' });
  const sem = novo({ janela: { tipo: 'semana', de: '2026-12-14', ate: '2026-12-18' }, month: '2026-12' });
  const hoje = novo({ janela: { tipo: 'intervalo', de: '2026-12-10', ate: '2026-12-17' }, month: '2026-12' });
  const adi = novo({ janela: { tipo: 'semana', de: '2026-12-21', ate: '2026-12-25' }, month: '2026-12' });
  const jan = novo({ month: '2027-01' });
  const aberto = novo({ janela: { tipo: 'aberto' } });
  const atras = novo({ month: '2026-11' });
  novo({ month: '2026-12', status: 'done' }); novo({ type: 'note', month: '2026-12' }); novo({ date: '2026-12-17', month: '2026-12' });
  const b = F.bancoPendencias();
  assert.strictEqual(JSON.stringify(b.periodo.map(e => e.id)), JSON.stringify([hoje.id, sem.id, mes.id]));
  assert.strictEqual(JSON.stringify(b.adiante.map(e => e.id)), JSON.stringify([adi.id, jan.id]));
  assert.strictEqual(JSON.stringify(b.semData.map(e => e.id)), JSON.stringify([aberto.id]));
  assert.strictEqual(JSON.stringify(b.atras.map(e => e.id)), JSON.stringify([atras.id]));
  assert.strictEqual(F.janelaLinha(hoje, 'periodo').txt, 'Último dia: hoje');
  assert.ok(F.janelaLinha(hoje, 'periodo').forte);
  assert.strictEqual(F.janelaLinha(sem, 'periodo').txt, 'Último dia: sex 18/12');
  assert.strictEqual(F.janelaLinha(mes, 'periodo').txt, 'Dezembro: até 31/12');
  assert.strictEqual(F.janelaLinha(adi, 'adiante').txt, 'Próxima semana: 21 a 25/12');
  assert.strictEqual(F.janelaLinha(aberto, 'semData').txt, 'Há 3 dias');
  assert.strictEqual(F.janelaLinha(atras, 'atras').txt, 'Era para Novembro 2026');
});
ok('faixa do Hoje: só no dia de hoje, com contagem e o resto sem data', () => {
  const f = F.faixaPeriodo('2026-12-17');
  assert.ok(f.includes('Neste período: 3'));
  assert.strictEqual((f.match(/class="jrow/g) || []).length, 3);
  assert.ok(f.includes('Mais 1 sem data em Pendências.'));
  assert.strictEqual(F.faixaPeriodo('2026-12-18'), '');
  assert.ok(!/[·|]/.test(f.replace(/<[^>]+>/g, '')), 'sem separadores proibidos');
});
ok('pôr no período tira o dia e leva os itens de dentro sem data própria', () => {
  limpar();
  const pai = novo({ date: '2026-12-17', month: '2026-12', time: '09:00' });
  const filho = novo({ parent: pai.id, date: '2026-12-17', month: '2026-12' });
  const fixo = novo({ parent: pai.id, date: '2026-12-19', month: '2026-12', dataPropria: true });
  F.porNaJanela(pai, { tipo: 'semana', de: '2026-12-21', ate: '2026-12-25' });
  assert.strictEqual(pai.date, null); assert.strictEqual(pai.time, ''); assert.strictEqual(pai.month, '2026-12');
  assert.strictEqual(pai.janela.ate, '2026-12-25');
  assert.strictEqual(filho.date, null);
  assert.strictEqual(fixo.date, '2026-12-19');
  F.porNaJanela(pai, { tipo: 'mes', de: '2027-01-01', ate: '2027-01-31' });
  assert.strictEqual(pai.janela, undefined); assert.strictEqual(pai.month, '2027-01');
  F.porNaJanela(pai, { tipo: 'aberto' });
  assert.strictEqual(pai.month, null); assert.strictEqual(F.jnGrupo(pai), 'semData');
});
ok('agendar para um dia sai do banco; concluir fica feito hoje', () => {
  limpar();
  const a = novo({ janela: { tipo: 'aberto' } });
  F.agendarPendencia(a, '2026-12-22');
  assert.strictEqual(a.date, '2026-12-22'); assert.strictEqual(a.janela, undefined); assert.strictEqual(F.jnGrupo(a), '');
  const b = novo({ month: '2026-12' });
  F.concluirPendencia(b);
  assert.strictEqual(b.status, 'done'); assert.strictEqual(b.date, '2026-12-17');
  assert.strictEqual(F.bancoPendencias().periodo.length, 0);
});
ok('passo de projeto: período, data própria e bloco Planejamento', () => {
  limpar();
  const p = novo({ type: 'projeto', text: 'Mudança', date: '2026-12-30', month: '2026-12' });
  const passo = novo({ parent: p.id, date: '2026-12-30', month: '2026-12' });
  F.porNaJanela(passo, { tipo: 'semana', de: '2026-12-14', ate: '2026-12-18' });
  assert.strictEqual(passo.dataPropria, true);
  const h = F.projPlanHtml(p);
  assert.ok(h.includes('<h2>Planejamento</h2>'));
  assert.ok(h.includes('Neste período: 1'));
  assert.ok(!h.includes('pctx'), 'o passo direto não repete o nome do projeto');
  F.agendarPendencia(passo, '2026-12-30');
  assert.strictEqual(passo.dataPropria, undefined, 'na mesma data do projeto volta a seguir o projeto');
  F.porNaJanela(passo, { tipo: 'aberto' }); F.agendarPendencia(passo, '2026-12-22');
  assert.strictEqual(passo.dataPropria, true);
});
ok('Quando: painéis de mês e semana já marcados no período atual', () => {
  const h = F.qdPaineis({ tipo: 'semana', de: '2026-12-21', ate: '2026-12-25' });
  assert.ok(/value="2026-12-21" checked/.test(h));
  assert.ok(h.includes('Esta semana') && h.includes('Próxima semana'));
  assert.ok(h.includes('21 a 25/12'));
  assert.ok(/data-qk="semana" >/.test(h) || /data-qk="semana" ></.test(h) || !/data-qk="semana" hidden/.test(h));
  assert.ok(/data-qk="mes" hidden/.test(h));
  assert.strictEqual(F.janelaAviso({ tipo: 'aberto' }), 'Foi para Pendências, sem data.');
});
ok('textos: Prazo final no lugar de Dia D e sem separadores proibidos nos novos textos', () => {
  assert.ok(!html.includes('Dia D'), 'ainda há "Dia D" no app');
  assert.ok(html.includes('Prazo final <small class="muted">opcional</small>'));
  assert.ok(html.includes('Tirar o prazo final'));
  const textos = banco.match(/>[^<>{}$`]{3,}</g) || [];
  for (const t of textos) assert.ok(!/[·|]| \/ /.test(t), 'separador em: ' + t);
});
console.log(`\n${n} verificações passaram.`);
