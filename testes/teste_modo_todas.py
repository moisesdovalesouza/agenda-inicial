"""Modo "Todas as agendas" (1.40.0): todas as telas juntam as agendas, com o selo de cada uma.
Agenda aberta: pessoal. Outra: o ambiente "amb1", já guardado neste aparelho (cópia local).
Confere: aparece em Hoje/Calendário/Pendências com o selo; concluir e editar vão para a agenda certa;
criar escolhendo a agenda; subitem vai para a agenda do registro de cima; sair do modo volta ao normal.
Uso: python3 -m http.server 8765 na raiz e python3 testes/teste_modo_todas.py"""
import os, asyncio, tempfile
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SH = os.environ.get('SHOTS', tempfile.gettempdir()) + '/'
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
MONTA = """(() => {
  window.__up = [];
  const q = { select(){ return this; }, gt(){ return this; }, order(){ return this; }, limit(){ return this; }, in(){ return this; }, eq(){ return this; }, range(){ return this; }, like(){ return this; }, not(){ return this; },
    upsert(rows){ window.__up.push(...rows); return Promise.resolve({ error: null }); }, then(res){ return Promise.resolve({ data: [], error: null }).then(res); } };
  CLOUD.sb = { from(){ return Object.create(q); } }; CLOUD.user = { id: 'u', email: 't@x.com' }; CLOUD.busy = true;
  AMB.lista = [{ id: 'amb1', nome: 'Cagece' }];
  const t = today();
  const amb = DEFAULT(); amb.entries = [
    { id: 'c1', type: 'event', text: 'Reunião na Cagece', date: t, month: t.slice(0,7), time: '09:00', status: 'open', parent: '', createdAt: 1 },
    { id: 'c2', type: 'task', text: 'Relatório Cagece atrasado', date: addDays(t, -2), month: t.slice(0,7), time: '', status: 'open', parent: '', createdAt: 2 },
    { id: 'c3', type: 'task', text: 'Parecer Cagece', date: addDays(t, 2), month: t.slice(0,7), time: '', status: 'open', parent: '', createdAt: 3 } ];
  amb.lists = [{ id: 'lc', title: 'Material Cagece', items: [], notes: '' }];
  localStorage.setItem(lsKey('amb1'), JSON.stringify(amb));
  addEntry({ type: 'task', text: 'Tarefa pessoal', date: t }); save(false);
})()"""
async def caso(b, largura, tema):
    cel = largura < 600; tag = f'{"cel" if cel else "pc"}-{tema}'
    ctx = await b.new_context(viewport={'width': largura, 'height': 844 if cel else 900}, user_agent=IPH if cel else None, color_scheme=tema, is_mobile=cel, has_touch=cel)
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate(MONTA); await pg.evaluate("ACT['todas-on']()"); await pg.wait_for_timeout(500)
    txt = await pg.inner_text('#main')
    ok('Reunião na Cagece' in txt and 'Tarefa pessoal' in txt, f'{tag}: Hoje junta pessoal e Cagece')
    ok(await pg.locator('.entry[data-id="c1"] .agselo', has_text='Cagece').count() == 1, f'{tag}: selo da agenda no registro')
    ok(await pg.evaluate("pendencias().some(e => e.id === 'c2')"), f'{tag}: pendências juntam as agendas')
    await pg.screenshot(path=SH + f'modo-todas-{tag}.png', full_page=True)
    # concluir registro da Cagece pelo símbolo
    await pg.evaluate("ACT['e-bullet']($('.entry[data-id=\"c1\"] .bul'), { target: $('.entry[data-id=\"c1\"] .bul') })"); await pg.wait_for_timeout(300)
    amb = await pg.evaluate("JSON.parse(localStorage.getItem(lsKey('amb1')))")
    ok(any(e['id'] == 'c1' and e['status'] == 'done' for e in amb['entries']), f'{tag}: concluir grava na agenda da Cagece')
    ok(await pg.evaluate("!JSON.parse(localStorage.getItem(lsKey(''))).entries.some(e => e.id === 'c1')"), f'{tag}: nada da Cagece entra na pessoal')
    ok(any(r['id'] == 'amb1~c1' for r in await pg.evaluate("window.__up")), f'{tag}: mudança da Cagece vai para a nuvem dela')
    # criar escolhendo a agenda
    if cel: await pg.evaluate("ACT['m-novo']()"); await pg.wait_for_timeout(400)
    ok(await pg.locator('.qag [data-act="q-ag"]').count() == 2, f'{tag}: escolha da agenda ao criar')
    await pg.locator('.qag [data-act="q-ag"][data-id="amb1"]').click()
    await pg.fill('#qtext', 'Novo na Cagece'); await pg.press('#qtext', 'Enter'); await pg.wait_for_timeout(400)
    ok(await pg.evaluate("JSON.parse(localStorage.getItem(lsKey('amb1'))).entries.some(e => e.text === 'Novo na Cagece')"), f'{tag}: novo registro vai para a agenda escolhida')
    await pg.evaluate("closeModal(); typeof fecharFolha === 'function' && fecharFolha()")
    # subitem de registro da Cagece fica na Cagece
    await pg.evaluate("const p = byId('c3'); addEntry({ type: 'task', text: 'Passo do parecer', parent: 'c3' }); save(false)")
    ok(await pg.evaluate("JSON.parse(localStorage.getItem(lsKey('amb1'))).entries.some(e => e.text === 'Passo do parecer' && e.parent === 'c3')"), f'{tag}: subitem fica na agenda do registro de cima')
    # migrar registro da Cagece: a cópia fica na Cagece
    await pg.evaluate("migrateTo(byId('c2'), today()); save(false)")
    ok(await pg.evaluate("JSON.parse(localStorage.getItem(lsKey('amb1'))).entries.filter(e => e.text === 'Relatório Cagece atrasado').length === 2"), f'{tag}: migrar mantém original e cópia na Cagece')
    # listas juntas
    ok(await pg.evaluate("S.lists.some(l => l.id === 'lc')"), f'{tag}: listas da Cagece no modo')
    # a nuvem muda a agenda aberta no meio (novo, alterado, apagado) e logo depois a pessoa salva algo: nada se perde
    await pg.evaluate("""(() => { const t = today(); const p = S.entries.find(e => e.text === 'Tarefa pessoal');
      applyRow({ tipo: 'registro', id: 'nv1', excluido: false, dados: { id: 'nv1', type: 'task', text: 'Veio do celular', date: t, status: 'open', parent: '' } });
      applyRow({ tipo: 'registro', id: p.id, excluido: false, dados: Object.assign({}, clean(p), { text: 'Tarefa pessoal (editada no celular)' }) });
      byId('c3').prio = true; save(false); })()""")
    real = await pg.evaluate("JSON.parse(localStorage.getItem(lsKey(''))).entries.map(e => e.text)")
    ok('Veio do celular' in real, f'{tag}: registro que chegou da nuvem não some ao salvar')
    ok('Tarefa pessoal (editada no celular)' in real and 'Tarefa pessoal' not in real, f'{tag}: alteração vinda da nuvem não é desfeita')
    await pg.evaluate("applyRow({ tipo: 'registro', id: 'nv1', excluido: true, dados: {} }); byId('c3').prio = false; save(false)")
    ok('Veio do celular' not in await pg.evaluate("JSON.parse(localStorage.getItem(lsKey(''))).entries.map(e => e.text)") and not await pg.evaluate("S.entries.some(e => e.id === 'nv1')"), f'{tag}: exclusão vinda da nuvem não volta')
    # sair do modo
    await pg.evaluate("ACT['amb-ir']({ dataset: { id: '' }, closest: () => null })"); await pg.wait_for_timeout(400)
    ok(await pg.evaluate("!TODAS.on && !S.entries.some(e => e.id === 'c1') && S.entries.some(e => e.text.startsWith('Tarefa pessoal'))"), f'{tag}: escolher a pessoal sai do modo')
    ok(not erros, f'{tag}: sem erros {erros[:2]}')
    await ctx.close()
PREVIA = """(() => {
  window.__up = []; window.__f = [];
  const t = today(), linhas = [{ tipo: 'registro', id: 'amb2~p1', excluido: false, dados: { id: 'p1', type: 'task', text: 'Tarefa do ambiente novo', date: t, status: 'open', parent: '' } }];
  const q = { select(){ return this; }, gt(){ return this; }, order(){ return this; }, limit(){ return this; }, in(){ return this; }, eq(){ return this; }, range(){ return this; },
    like(c, v){ window.__f.push(v); return this; }, not(){ return this; },
    upsert(rows){ window.__up.push(...rows); return Promise.resolve({ error: null }); }, then(res){ return Promise.resolve({ data: window.__f.includes('amb2~%') ? linhas : [], error: null }).then(res); } };
  CLOUD.sb = { from(){ window.__f = []; return Object.create(q); } }; CLOUD.user = { id: 'u', email: 't@x.com' }; CLOUD.busy = true; CLOUD.via = 'direto';
  AMB.lista = [{ id: 'amb2', nome: 'Ambiente novo' }];
})()"""
async def caso_previa(b):
    ctx = await b.new_context(viewport={'width': 1280, 'height': 900})
    await ctx.add_init_script("localStorage.setItem('agendaInicial.conta','teste');")
    pg = await ctx.new_page(); erros = []; pg.on('pageerror', lambda e: erros.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate(PREVIA); await pg.evaluate("ACT['todas-on']()"); await pg.wait_for_timeout(800); await pg.evaluate("render()"); await pg.wait_for_timeout(300)
    ok('Tarefa do ambiente novo' in await pg.inner_text('#main'), 'prévia: ambiente ainda não aberto aparece pela cópia da nuvem')
    await pg.evaluate("ACT['e-bullet']($('.entry[data-id=\"p1\"] .bul'), { target: $('.entry[data-id=\"p1\"] .bul') })"); await pg.wait_for_timeout(300)
    ok(any(r['id'] == 'amb2~p1' and r['dados'].get('status') == 'done' for r in await pg.evaluate("window.__up")), 'prévia: concluir vai direto para a nuvem do ambiente')
    ok(await pg.evaluate("!localStorage.getItem(lsKey('amb2'))"), 'prévia: a agenda do ambiente não é criada sem abrir')
    ok(not erros, f'prévia: sem erros {erros[:2]}')
    await ctx.close()
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for l, t in [(1280, 'light'), (1280, 'dark'), (390, 'light'), (390, 'dark')]: await caso(b, l, t)
        await caso_previa(b)
        await b.close()
    print('\n' + ('TUDO OK' if not falhas else f'{len(falhas)} FALHA(S)'))
asyncio.run(main())
