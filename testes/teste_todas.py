"""Todas as agendas: agenda de ambiente ainda não aberta neste aparelho aparece pela cópia da nuvem (prévia).
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_todas.py
A nuvem é simulada (cliente falso do Supabase); nada sai do aparelho. Capturas em testes/saida/."""
import os, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SAIDA = os.environ.get('SAIDA', os.path.join(os.path.dirname(__file__), 'saida'))
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
# Cliente falso: devolve as linhas do ambiente "amb1" e registra os filtros pedidos.
MONTA = """(() => {
  const t = today();
  const linhas = [
    { tipo: 'registro', id: 'amb1~r1', excluido: false, dados: { id: 'r1', type: 'event', text: 'Reunião da equipe', date: t, time: '09:00', status: 'open' } },
    { tipo: 'registro', id: 'amb1~r2', excluido: false, dados: { id: 'r2', type: 'task', text: 'Enviar relatório', date: addDays(t, 2), status: 'open' } },
    { tipo: 'lista', id: 'amb1~l1', excluido: false, dados: { id: 'l1', title: 'Material', items: [{ id: 'i', text: 'Papel', done: false }] } },
    { tipo: 'caderno', id: 'amb1~c1', excluido: false, dados: { id: 'c1', kind: 'caderno', title: 'Atas', md: '# longo', addedAt: 1 } },
  ];
  window.__filtros = []; window.__up = [];
  const q = { _f: [], in(){ return this; }, eq(){ return this; }, order(){ return this; }, range(){ return this; },
    select(){ return this; }, like(c, v){ window.__filtros.push('like ' + v); return this; }, not(c, o, v){ window.__filtros.push('not ' + v); return this; },
    upsert(rows){ window.__up.push(...rows); return Promise.resolve({ error: null }); },
    then(res){ return Promise.resolve({ data: window.__filtros.some(f => f === 'like amb1~%') ? linhas : [], error: null }).then(res); } };
  CLOUD.sb = { from(){ window.__filtros = []; return Object.create(q); } };
  CLOUD.user = { id: 'u-teste', email: 'teste@exemplo.com' }; CLOUD.busy = true;   // sem sincronização de verdade no teste
  AMB.lista = [{ id: 'amb1', nome: 'Equipe Teste' }];
  addEntry({ type: 'task', text: 'Tarefa pessoal', date: t, status: 'open' }); save(false);
  go('todas');
})()"""
async def roda(pg, nome, erros):
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.evaluate(MONTA); await pg.wait_for_timeout(600)
    txt = await pg.inner_text('#main')
    ok('Reunião da equipe' in txt, f'{nome}: evento de hoje do ambiente aparece')
    ok('Enviar relatório' in txt, f'{nome}: próximos 7 dias do ambiente aparecem')
    ok('Tarefa pessoal' in txt, f'{nome}: a agenda pessoal continua')
    ok('Material' in txt and 'Atas' in txt, f'{nome}: listas e cadernos do ambiente aparecem')
    ok('cópia da nuvem' in txt, f'{nome}: aviso de cópia só para consulta')
    ok(await pg.locator('.banner [data-act="amb-ir"][data-id="amb1"]').count() == 1, f'{nome}: botão Abrir o ambiente')
    p = await pg.evaluate("JSON.parse(localStorage.getItem('agendaInicial.previa@amb1'))")
    ok(p and len(p['entries']) == 2 and all('md' not in f for f in p['files']), f'{nome}: prévia guardada sem o texto dos cadernos')
    ok(await pg.evaluate("!localStorage.getItem(lsKey('amb1'))"), f'{nome}: a agenda do ambiente não é criada sem abrir')
    # editar e criar em qualquer agenda
    await pg.locator('.trow[data-eid="r2"] [data-act="todas-bul"]').click(); await pg.wait_for_timeout(400)
    up = await pg.evaluate("window.__up")
    ok(any(r['id']=='amb1~r2' and r['dados'].get('status')=='done' for r in up), f'{nome}: concluir na Todas vai para a nuvem do ambiente')
    ok(await pg.evaluate("previaLer('amb1').entries.find(e=>e.id==='r2').status")=='done', f'{nome}: cópia do ambiente atualizada')
    await pg.locator('.trow[data-eid="r1"] .tt').click(); await pg.wait_for_timeout(400)
    ok(await pg.locator('#te-texto').count()==1, f'{nome}: abrir edita ali mesmo')
    await pg.fill('#te-texto', 'Reunião da equipe (sala 2)'); await pg.locator('[data-act="te-salvar"]').click(); await pg.wait_for_timeout(400)
    ok('Reunião da equipe (sala 2)' in await pg.inner_text('#main'), f'{nome}: texto editado aparece')
    ok(any(r['id']=='amb1~r1' and 'sala 2' in r['dados'].get('text','') for r in await pg.evaluate("window.__up")), f'{nome}: edição enviada ao ambiente')
    # criar escolhendo a agenda
    if 'cel' in nome:
        await pg.evaluate("ACT['m-novo']()"); await pg.wait_for_timeout(500)
    ok(await pg.locator('.qag [data-act="q-ag"]').count()==2, f'{nome}: escolha da agenda (pessoal e ambiente) ao criar')
    await pg.locator('.qag [data-act="q-ag"][data-id="amb1"]').click()
    await pg.fill('#qtext', 'Novo no ambiente'); await pg.press('#qtext', 'Enter'); await pg.wait_for_timeout(500)
    ok(await pg.evaluate("previaLer('amb1').entries.some(e=>e.text==='Novo no ambiente') && !S.entries.some(e=>e.text==='Novo no ambiente')"), f'{nome}: novo registro criado na agenda escolhida')
    ok(await pg.evaluate("localStorage.getItem('agendaInicial.ultimaAgenda')")=='amb1', f'{nome}: lembra a última agenda escolhida')
    await pg.evaluate("closeModal(); fecharFolha(); ui.qAg=''; render(false)"); await pg.wait_for_timeout(400)
    # mudar de agenda
    await pg.locator('.trow[data-eid="r1"] .tt').click(); await pg.wait_for_timeout(400)
    await pg.select_option('#te-ag', ''); await pg.locator('[data-act="te-salvar"]').click(); await pg.wait_for_timeout(400)
    ok(await pg.evaluate("S.entries.some(e=>e.id==='r1') && !previaLer('amb1').entries.some(e=>e.id==='r1')"), f'{nome}: registro levado do ambiente para a pessoal')
    ok(any(r['id']=='amb1~r1' and r['excluido'] for r in await pg.evaluate("window.__up")), f'{nome}: saída registrada na nuvem do ambiente')
    await pg.screenshot(path=f"{SAIDA}/todas-edit-{nome.replace(' ','-')}.png")
    ok(not erros, f'{nome}: sem erros {erros[:2]}')
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for tema in ('light', 'dark'):
            for cel in (False, True):
                opts = dict(pw.devices['iPhone 13']) if cel else {'viewport': {'width': 1440, 'height': 900}}
                ctx = await b.new_context(**opts, color_scheme=tema)
                await ctx.add_init_script(INIT)
                pg = await ctx.new_page(); erros = []
                pg.on('pageerror', lambda e: erros.append(str(e)))
                pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
                nome = f"{'cel' if cel else 'pc'} {tema}"
                await roda(pg, nome, erros)
                await pg.screenshot(path=f"{SAIDA}/todas-{'cel' if cel else 'pc'}-{tema}.png", full_page=False)
                await ctx.close()
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
