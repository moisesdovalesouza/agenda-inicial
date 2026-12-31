"""Revisão de qualidade (31/12): modo Todas as agendas, Registro futuro no computador e Arquivos no celular.
- Pendências com Todas as agendas ligado: cada linha (dia que passou e período) leva o selo da agenda (antes, sem selo:
  não dava para saber de qual agenda era a pendência);
- Hoje: o evento de vários dias que continua ("continua até") também leva o selo;
- barra lateral (e Menu do celular): as listas levam o nome da agenda ao lado (antes, duas "Lista geral" iguais);
- Registro futuro no computador: registro com dois selos ou mais leva os selos para a linha de baixo (antes, o nome do
  projeto ficava com uma palavra por linha na coluna do mês);
- Arquivos no celular: o texto não fala mais da pasta Agenda Inicial (o celular não tem pasta), e sim da nuvem;
- 1440 px e 390 px (iPhone), claro e escuro, sem erros no console.
Uso: python3 -m http.server 8765 na raiz do repositório e python3 testes/teste_revisao_todas.py
Capturas em testes/saida/."""
import os, asyncio
from playwright.async_api import async_playwright
URL = os.environ.get('AGENDA_URL', 'http://localhost:8765/index.html')
SAIDA = os.environ.get('SAIDA', os.path.join(os.path.dirname(__file__), 'saida'))
INIT = "localStorage.setItem('agendaInicial.conta','teste');"
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
falhas = []
def ok(c, m):
    print(('OK  ' if c else 'FALHA ') + m)
    if not c: falhas.append(m)
MONTA = """(() => {
  const q = { select(){ return this; }, gt(){ return this; }, order(){ return this; }, limit(){ return this; }, in(){ return this; }, eq(){ return this; }, range(){ return this; }, like(){ return this; }, not(){ return this; },
    upsert(){ return Promise.resolve({ error: null }); }, then(res){ return Promise.resolve({ data: [], error: null }).then(res); } };
  CLOUD.sb = { from(){ return Object.create(q); } }; CLOUD.user = { id: 'u', email: 't@x.com' }; CLOUD.busy = true;
  AMB.lista = [{ id: 'amb1', nome: 'Cagece' }];
  const t = today();
  const amb = DEFAULT(); amb.entries = [
    { id: 'c1', type: 'event', text: 'Reunião na Cagece', date: t, month: t.slice(0,7), time: '09:00', status: 'open', parent: '', createdAt: 1 },
    { id: 'c2', type: 'task', text: 'Relatório Cagece atrasado', date: addDays(t, -2), month: t.slice(0,7), time: '', status: 'open', parent: '', createdAt: 2 } ];
  localStorage.setItem(lsKey('amb1'), JSON.stringify(amb));
  const p = addEntry({ type: 'projeto', text: 'Mudança do escritório para o centro', inicio: addDays(t, -3), date: addDays(t, 40) });
  addEntry({ type: 'task', text: 'Contratar transportadora', date: addDays(t, 35), parent: p.id, dataPropria: true });
  addEntry({ type: 'task', text: 'Revisar contrato da semana', janela: { tipo: 'semana', de: t, ate: addDays(t, 4) }, month: t.slice(0,7) });
  addEntry({ type: 'event', text: 'Viagem a Sobral', date: addDays(t, -1), dataFim: addDays(t, 1) });
  window.__p = p.id; save(false);
})()"""
async def roda(b, cel, esquema):
    nome = ('cel' if cel else 'pc') + ' ' + esquema; arq = nome.replace(' ', '-')
    kw = dict(viewport={'width': 390, 'height': 844}, user_agent=UA, is_mobile=True, has_touch=True) if cel else dict(viewport={'width': 1440, 'height': 900})
    c = await b.new_context(color_scheme=esquema, **kw); await c.add_init_script(INIT)
    pg = await c.new_page(); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e))); pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' else None)
    await pg.goto(URL); await pg.wait_for_timeout(900)
    # Arquivos no celular, antes do modo (o texto depende só do aparelho)
    await pg.evaluate("go('arquivos')"); await pg.wait_for_timeout(300)
    s = await pg.evaluate("document.querySelector('.page .sub').textContent")
    if cel:
        ok('pasta' not in s and 'nuvem' in s, f'{nome}: Arquivos no celular fala da nuvem, não da pasta ({s[:70]}…)')
        bn = await pg.evaluate("(document.querySelector('.page .banner b') || {}).textContent || ''")
        ok('pasta' not in bn, f'{nome}: aviso de Arquivos no celular sem falar da pasta ({bn})')
    else:
        ok('pasta Agenda Inicial' in s, f'{nome}: Arquivos no computador continua falando da pasta')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-todas-arquivos-{arq}.png'))
    await pg.evaluate(MONTA); await pg.evaluate("ACT['todas-on']()"); await pg.evaluate("go('hoje')"); await pg.wait_for_timeout(500)
    # Hoje: continuação do evento com selo
    sel = await pg.evaluate("[...document.querySelectorAll('.entry.cont')].map(x => (x.querySelector('.agselo') || {}).textContent || '')")
    ok(sel == ['Pessoal'], f'{nome}: evento que continua leva o selo da agenda {sel}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-todas-hoje-{arq}.png'), full_page=True)
    # Listas com o nome da agenda
    if cel: await pg.evaluate("go('menu')"); await pg.wait_for_timeout(300)
    ls = await pg.evaluate("[...document.querySelectorAll('" + ('#main' if cel else '.side') + " [data-act=\"go-list\"]')].map(a => a.textContent.trim().replace(/\\s+\\d+$/, ''))")
    ok(len(ls) == 2 and len(set(ls)) == 2 and any('Pessoal' in x for x in ls) and any('Cagece' in x for x in ls), f'{nome}: listas do menu com o nome da agenda {ls}')
    if cel: await pg.screenshot(path=os.path.join(SAIDA, f'revisao-todas-menu-{arq}.png'))
    # Pendências com selo
    await pg.evaluate("go('pendencias')"); await pg.wait_for_timeout(350)
    pr = await pg.evaluate("[...document.querySelectorAll('.prow, .jrow')].map(x => [x.querySelector('.tt').textContent.trim().slice(0, 30), (x.querySelector('.agselo') || {}).textContent || ''])")
    ok(any('Relatório Cagece' in t and s == 'Cagece' for t, s in pr), f'{nome}: pendência de dia que passou com o selo da agenda {pr}')
    ok(any('Revisar contrato' in t and s == 'Pessoal' for t, s in pr), f'{nome}: pendência de período com o selo da agenda')
    al = await pg.evaluate("(() => { const r = document.querySelector('.prow .tt'), s = r.querySelector('.agselo'); const a = r.getBoundingClientRect(), b = s.getBoundingClientRect(); return b.right <= a.right + 1 && b.top >= a.top - 1; })()")
    ok(al, f'{nome}: selo dentro da coluna do texto')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-todas-pendencias-{arq}.png'), full_page=True)
    # Registro futuro: projeto com três selos não espreme o nome
    await pg.evaluate("go('futuro')"); await pg.wait_for_timeout(400)
    f = await pg.evaluate("(() => { const li = [...document.querySelectorAll('.fcell li.entry')].find(x => x.textContent.includes('Mudança')); const tx = li.querySelector('.txt').getBoundingClientRect(), me = li.querySelector('.meta').getBoundingClientRect(); return { abaixo: me.top >= tx.bottom - 1, linhas: Math.round(tx.height / 24), larg: Math.round(tx.width) }; })()")
    ok(f['abaixo'] and f['linhas'] <= 2, f'{nome}: projeto com três selos no Registro futuro leva os selos para baixo {f}')
    await pg.screenshot(path=os.path.join(SAIDA, f'revisao-todas-futuro-{arq}.png'), full_page=True)
    ok(not erros, f'{nome}: sem erros no console {erros[:3]}')
    await c.close()
async def main():
    os.makedirs(SAIDA, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for cel in (False, True):
            for esquema in ('light', 'dark'): await roda(b, cel, esquema)
        await b.close()
    print('\n' + ('TUDO CERTO' if not falhas else f'{len(falhas)} FALHA(S)'))
    raise SystemExit(1 if falhas else 0)
asyncio.run(main())
